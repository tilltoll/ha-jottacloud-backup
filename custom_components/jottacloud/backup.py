"""Backup platform for the Jottacloud integration."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable, Coroutine
import json
import logging
from typing import Any

from homeassistant.components.backup import (
    AgentBackup,
    BackupAgent,
    BackupAgentError,
    BackupNotFound,
    suggested_filename,
)
from homeassistant.core import HomeAssistant, callback

from . import JottacloudConfigEntry, JottacloudRuntimeData
from .api import (
    JottaFile,
    JottacloudAuthError,
    JottacloudClient,
    JottacloudError,
    JottacloudNotFoundError,
)
from .const import (
    DATA_BACKUP_AGENT_LISTENERS,
    DOMAIN,
    MAX_METADATA_BYTES,
    METADATA_DOWNLOAD_CONCURRENCY,
)

_LOGGER = logging.getLogger(__name__)

METADATA_SUFFIX = ".metadata.json"
MAX_BACKUP_ID_LENGTH = 128


def _is_valid_backup_id(backup_id: Any) -> bool:
    """Validate that a backup_id from remote metadata is a safe non-empty identifier."""
    if not isinstance(backup_id, str):
        return False
    cleaned = backup_id.strip()
    if not cleaned or len(cleaned) > MAX_BACKUP_ID_LENGTH:
        return False
    if "/" in cleaned or "\\" in cleaned or cleaned in (".", ".."):
        return False
    return all(ch.isprintable() for ch in cleaned)


def _suggested_filenames(backup: AgentBackup) -> tuple[str, str]:
    """Return (tar_filename, metadata_filename) for an AgentBackup."""
    tar_name = suggested_filename(backup)
    if tar_name.endswith(".tar"):
        base_name = tar_name[:-4]
    else:
        base_name = tar_name
    return tar_name, f"{base_name}{METADATA_SUFFIX}"


async def async_get_backup_agents(
    hass: HomeAssistant,
) -> list[BackupAgent]:
    """Return a list of active Jottacloud backup agents."""
    entries: list[JottacloudConfigEntry] = hass.config_entries.async_loaded_entries(
        DOMAIN
    )
    return [JottacloudBackupAgent(hass, entry) for entry in entries]


@callback
def async_register_backup_agents_listener(
    hass: HomeAssistant,
    *,
    listener: Callable[[], None],
    **kwargs: Any,
) -> Callable[[], None]:
    """Register a listener to be called when Jottacloud backup agents change."""
    hass.data.setdefault(DATA_BACKUP_AGENT_LISTENERS, []).append(listener)

    @callback
    def remove_listener() -> None:
        """Remove the registered listener."""
        listeners = hass.data.get(DATA_BACKUP_AGENT_LISTENERS)
        if listeners and listener in listeners:
            listeners.remove(listener)

    return remove_listener


class JottacloudBackupAgent(BackupAgent):
    """Home Assistant BackupAgent backed by Jottacloud."""

    domain = DOMAIN

    def __init__(self, hass: HomeAssistant, entry: JottacloudConfigEntry) -> None:
        """Initialize the Jottacloud backup agent using persistent runtime caches."""
        super().__init__()
        self._hass = hass
        self._entry = entry
        runtime = entry.runtime_data
        if isinstance(runtime, JottacloudRuntimeData):
            self._client: JottacloudClient = runtime.client
            self._metadata_cache: dict[str, tuple[str, AgentBackup]] = (
                runtime.metadata_cache
            )
            self._backups_by_id: dict[str, tuple[AgentBackup, str, str]] = (
                runtime.backups_by_id
            )
        else:
            # Fallback for isolated unit-test stubs setting client directly
            self._client = runtime
            self._metadata_cache = {}
            self._backups_by_id = {}

        self.name = entry.title
        self.unique_id = entry.entry_id

    def _handle_api_error(self, err: Exception, action: str) -> BackupAgentError:
        """Translate Jottacloud API errors and start reauth when needed."""
        if isinstance(err, JottacloudAuthError):
            _LOGGER.error(
                "Jottacloud authentication failed while %s: %s", action, err
            )
            self._entry.async_start_reauth(self._hass)
            return BackupAgentError(
                f"Jottacloud authentication failed while {action}: {err}"
            )
        _LOGGER.error("Jottacloud error while %s: %s", action, err)
        return BackupAgentError(f"Jottacloud error while {action}: {err}")

    async def _async_fetch_single_metadata(
        self,
        semaphore: asyncio.Semaphore,
        jotta_file: JottaFile,
        tar_name: str,
    ) -> tuple[AgentBackup, str, str] | None:
        """Fetch or reuse cached metadata for a single backup archive."""
        meta_name = jotta_file.name

        if jotta_file.size > MAX_METADATA_BYTES:
            _LOGGER.warning(
                "Skipping oversized metadata file '%s' (%s bytes > %s bytes)",
                meta_name,
                jotta_file.size,
                MAX_METADATA_BYTES,
            )
            return None

        cached = self._metadata_cache.get(meta_name)
        if cached is not None and jotta_file.md5 and cached[0] == jotta_file.md5:
            return cached[1], tar_name, meta_name

        async with semaphore:
            try:
                raw_bytes = await self._client.async_download_bytes(
                    meta_name,
                    max_bytes=MAX_METADATA_BYTES,
                )
                meta_dict = json.loads(raw_bytes.decode("utf-8"))
                agent_backup = AgentBackup.from_dict(meta_dict)
            except JottacloudNotFoundError:
                return None
            except JottacloudError as err:
                raise self._handle_api_error(
                    err, f"reading metadata '{meta_name}'"
                ) from err
            except (
                UnicodeDecodeError,
                json.JSONDecodeError,
                KeyError,
                TypeError,
                ValueError,
            ) as err:
                _LOGGER.warning(
                    "Skipping corrupted backup metadata file '%s' on Jottacloud: %s",
                    meta_name,
                    err,
                )
                return None

        if jotta_file.md5:
            self._metadata_cache[meta_name] = (jotta_file.md5, agent_backup)
        return agent_backup, tar_name, meta_name

    async def _async_refresh_backups(self) -> dict[str, tuple[AgentBackup, str, str]]:
        """List files on Jottacloud and resolve valid backup entries concurrently."""
        try:
            files = await self._client.async_list_files()
        except JottacloudError as err:
            raise self._handle_api_error(err, "listing backups") from err

        existing_names = {f.name for f in files}
        candidates: list[tuple[JottaFile, str]] = []
        active_meta_names: set[str] = set()

        for jotta_file in files:
            if not jotta_file.name.endswith(METADATA_SUFFIX):
                continue

            meta_name = jotta_file.name
            tar_name = f"{meta_name[:-len(METADATA_SUFFIX)]}.tar"
            if tar_name not in existing_names:
                _LOGGER.debug(
                    "Ignoring metadata file '%s' because archive '%s' is missing",
                    meta_name,
                    tar_name,
                )
                continue

            active_meta_names.add(meta_name)
            candidates.append((jotta_file, tar_name))

        candidates.sort(key=lambda pair: pair[0].name)
        semaphore = asyncio.Semaphore(METADATA_DOWNLOAD_CONCURRENCY)
        results = await asyncio.gather(
            *(
                self._async_fetch_single_metadata(semaphore, jotta_file, tar_name)
                for jotta_file, tar_name in candidates
            )
        )

        resolved: dict[str, tuple[AgentBackup, str, str]] = {}
        for item in results:
            if item is not None:
                agent_backup, tar_name, meta_name = item
                if not _is_valid_backup_id(agent_backup.backup_id):
                    _LOGGER.warning(
                        "Skipping metadata file '%s' with invalid backup_id",
                        meta_name,
                    )
                    continue
                if agent_backup.backup_id in resolved:
                    existing_meta = resolved[agent_backup.backup_id][2]
                    _LOGGER.warning(
                        "Duplicate backup_id '%s' in '%s' (already mapped to '%s'); skipping duplicate",
                        agent_backup.backup_id,
                        meta_name,
                        existing_meta,
                    )
                    continue
                resolved[agent_backup.backup_id] = (agent_backup, tar_name, meta_name)

        # Prune deleted metadata files from persistent cache
        for stale_name in list(self._metadata_cache):
            if stale_name not in active_meta_names:
                del self._metadata_cache[stale_name]

        self._backups_by_id.clear()
        self._backups_by_id.update(resolved)
        return self._backups_by_id

    async def _async_resolve_backup(
        self, backup_id: str
    ) -> tuple[AgentBackup, str, str]:
        """Resolve a backup_id to (AgentBackup, tar_filename, metadata_filename)."""
        entry = self._backups_by_id.get(backup_id)
        if entry is None:
            await self._async_refresh_backups()
            entry = self._backups_by_id.get(backup_id)
        if entry is None:
            raise BackupNotFound(f"Backup {backup_id} not found on Jottacloud")
        return entry

    async def async_download_backup(
        self,
        backup_id: str,
        **kwargs: Any,
    ) -> AsyncIterator[bytes]:
        """Download a backup archive stream from Jottacloud."""
        _, tar_name, _ = await self._async_resolve_backup(backup_id)
        try:
            return await self._client.async_download_stream(tar_name)
        except JottacloudNotFoundError as err:
            self._backups_by_id.pop(backup_id, None)
            raise BackupNotFound(
                f"Backup {backup_id} not found on Jottacloud"
            ) from err
        except JottacloudError as err:
            raise self._handle_api_error(
                err, f"downloading backup {backup_id}"
            ) from err

    async def async_upload_backup(
        self,
        *,
        open_stream: Callable[[], Coroutine[Any, Any, AsyncIterator[bytes]]],
        backup: AgentBackup,
        on_progress: Callable[..., None] | None = None,
        **kwargs: Any,
    ) -> None:
        """Upload a backup archive and its metadata sidecar to Jottacloud."""
        tar_name, meta_name = _suggested_filenames(backup)
        meta_bytes = json.dumps(backup.as_dict(), indent=2).encode("utf-8")

        try:
            await self._client.async_upload_stream(
                tar_name,
                open_stream=open_stream,
                on_progress=on_progress,
            )
            await self._client.async_upload_bytes(meta_name, meta_bytes)
        except JottacloudError as err:
            raise self._handle_api_error(
                err, f"uploading backup {backup.backup_id}"
            ) from err

        self._backups_by_id[backup.backup_id] = (backup, tar_name, meta_name)

    async def async_delete_backup(
        self,
        backup_id: str,
        **kwargs: Any,
    ) -> None:
        """Delete a backup archive and its metadata sidecar from Jottacloud."""
        _, tar_name, meta_name = await self._async_resolve_backup(backup_id)

        try:
            try:
                await self._client.async_delete_file(meta_name)
            except JottacloudNotFoundError:
                _LOGGER.debug(
                    "Metadata file '%s' already missing during delete", meta_name
                )

            try:
                await self._client.async_delete_file(tar_name)
            except JottacloudNotFoundError:
                _LOGGER.debug(
                    "Archive file '%s' already missing during delete", tar_name
                )
        except JottacloudError as err:
            raise self._handle_api_error(err, f"deleting backup {backup_id}") from err

        self._backups_by_id.pop(backup_id, None)
        self._metadata_cache.pop(meta_name, None)

    async def async_list_backups(self, **kwargs: Any) -> list[AgentBackup]:
        """List all backups stored on Jottacloud."""
        resolved = await self._async_refresh_backups()
        return [item[0] for item in resolved.values()]

    async def async_get_backup(
        self,
        backup_id: str,
        **kwargs: Any,
    ) -> AgentBackup:
        """Return metadata for a specific backup."""
        agent_backup, _, _ = await self._async_resolve_backup(backup_id)
        return agent_backup
