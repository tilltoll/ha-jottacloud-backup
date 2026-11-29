"""Backup platform for the Jottacloud integration."""

from __future__ import annotations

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

from . import JottacloudConfigEntry
from .api import (
    JottacloudAuthError,
    JottacloudClient,
    JottacloudError,
    JottacloudNotFoundError,
)
from .const import DATA_BACKUP_AGENT_LISTENERS, DOMAIN

_LOGGER = logging.getLogger(__name__)

METADATA_SUFFIX = ".metadata.json"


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
        """Initialize the Jottacloud backup agent."""
        super().__init__()
        self._hass = hass
        self._entry = entry
        self._client: JottacloudClient = entry.runtime_data
        self.name = entry.title
        self.unique_id = entry.entry_id

        # Cache parsed metadata by (metadata_filename -> (md5, AgentBackup))
        self._metadata_cache: dict[str, tuple[str, AgentBackup]] = {}
        # Map backup_id -> (AgentBackup, tar_filename, metadata_filename)
        self._backups_by_id: dict[str, tuple[AgentBackup, str, str]] = {}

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

    async def _async_refresh_backups(self) -> dict[str, tuple[AgentBackup, str, str]]:
        """List files on Jottacloud and resolve valid backup entries."""
        try:
            files = await self._client.async_list_files()
        except JottacloudError as err:
            raise self._handle_api_error(err, "listing backups") from err

        existing_names = {f.name for f in files}
        active_meta_names: set[str] = set()
        resolved: dict[str, tuple[AgentBackup, str, str]] = {}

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

            cached = self._metadata_cache.get(meta_name)
            if cached is not None and jotta_file.md5 and cached[0] == jotta_file.md5:
                agent_backup = cached[1]
            else:
                try:
                    raw_bytes = await self._client.async_download_bytes(meta_name)
                    meta_dict = json.loads(raw_bytes.decode("utf-8"))
                    agent_backup = AgentBackup.from_dict(meta_dict)
                except JottacloudNotFoundError:
                    continue
                except JottacloudError as err:
                    raise self._handle_api_error(
                        err, f"reading metadata '{meta_name}'"
                    ) from err
                except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as err:
                    _LOGGER.warning(
                        "Skipping corrupted backup metadata file '%s' on Jottacloud: %s",
                        meta_name,
                        err,
                    )
                    continue

                if jotta_file.md5:
                    self._metadata_cache[meta_name] = (jotta_file.md5, agent_backup)

            resolved[agent_backup.backup_id] = (agent_backup, tar_name, meta_name)

        # Prune deleted metadata files from cache
        for stale_name in list(self._metadata_cache):
            if stale_name not in active_meta_names:
                del self._metadata_cache[stale_name]

        self._backups_by_id = resolved
        return resolved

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
            raise BackupNotFound(f"Backup {backup_id} not found on Jottacloud") from err
        except JottacloudError as err:
            raise self._handle_api_error(err, f"downloading backup {backup_id}") from err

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
                _LOGGER.debug("Metadata file '%s' already missing during delete", meta_name)

            try:
                await self._client.async_delete_file(tar_name)
            except JottacloudNotFoundError:
                _LOGGER.debug("Archive file '%s' already missing during delete", tar_name)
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
