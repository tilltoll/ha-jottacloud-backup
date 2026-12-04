"""The Jottacloud integration."""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    JottacloudAuthError,
    JottacloudClient,
    JottacloudConnectionError,
    JottacloudError,
    TokenBundle,
)
from .const import (
    CONF_ACCESS_TOKEN,
    CONF_DEVICE,
    CONF_FOLDER_PATH,
    CONF_HARD_DELETE,
    CONF_JFS_USERNAME,
    CONF_REFRESH_TOKEN,
    CONF_TOKEN_ENDPOINT,
    CONF_TOKEN_EXPIRES_AT,
    DATA_BACKUP_AGENT_LISTENERS,
    DEFAULT_DEVICE,
    DEFAULT_FOLDER_PATH,
    DEFAULT_HARD_DELETE,
    DEFAULT_TOKEN_URL,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.BUTTON]


@dataclass
class JottacloudRuntimeData:
    """Persistent runtime state shared across BackupAgent invocations."""

    client: JottacloudClient
    # metadata_filename -> (md5, AgentBackup)
    metadata_cache: dict[str, tuple[str, Any]] = field(default_factory=dict)
    # backup_id -> (AgentBackup, tar_filename, metadata_filename)
    backups_by_id: dict[str, tuple[Any, str, str]] = field(default_factory=dict)


JottacloudConfigEntry = ConfigEntry[JottacloudRuntimeData]


def _get_effective_settings(entry: ConfigEntry) -> tuple[str, str, bool]:
    """Return effective (folder_path, device, hard_delete) from options or data."""
    folder_path = str(
        entry.options.get(
            CONF_FOLDER_PATH,
            entry.data.get(CONF_FOLDER_PATH, DEFAULT_FOLDER_PATH),
        )
    )
    device = str(
        entry.options.get(
            CONF_DEVICE,
            entry.data.get(CONF_DEVICE, DEFAULT_DEVICE),
        )
    )
    hard_delete = bool(
        entry.options.get(
            CONF_HARD_DELETE,
            entry.data.get(CONF_HARD_DELETE, DEFAULT_HARD_DELETE),
        )
    )
    return folder_path, device, hard_delete


async def async_setup_entry(hass: HomeAssistant, entry: JottacloudConfigEntry) -> bool:
    """Set up Jottacloud from a config entry."""
    session = async_get_clientsession(hass)
    folder_path, device, hard_delete = _get_effective_settings(entry)

    tokens = TokenBundle(
        access_token=str(entry.data.get(CONF_ACCESS_TOKEN, "")),
        refresh_token=str(entry.data.get(CONF_REFRESH_TOKEN, "")),
        expires_at=float(entry.data.get(CONF_TOKEN_EXPIRES_AT, 0.0)),
        token_endpoint=str(entry.data.get(CONF_TOKEN_ENDPOINT, DEFAULT_TOKEN_URL)),
    )

    @callback
    def _on_token_update(new_tokens: TokenBundle) -> None:
        """Persist rotated OAuth tokens immediately into the config entry."""
        updated_data = {
            **entry.data,
            CONF_ACCESS_TOKEN: new_tokens.access_token,
            CONF_REFRESH_TOKEN: new_tokens.refresh_token,
            CONF_TOKEN_EXPIRES_AT: new_tokens.expires_at,
            CONF_TOKEN_ENDPOINT: new_tokens.token_endpoint,
        }
        hass.config_entries.async_update_entry(entry, data=updated_data)

    try:
        client = JottacloudClient(
            session,
            jfs_username=str(entry.data[CONF_JFS_USERNAME]),
            tokens=tokens,
            device=device,
            folder_path=folder_path,
            hard_delete=hard_delete,
            on_token_update=_on_token_update,
        )
        await client.async_validate_connection()
    except JottacloudAuthError as err:
        raise ConfigEntryAuthFailed(
            "Jottacloud authentication expired or revoked; please re-authenticate"
        ) from err
    except (JottacloudConnectionError, JottacloudError) as err:
        raise ConfigEntryNotReady(
            f"Unable to connect to Jottacloud: {err}"
        ) from err

    entry.runtime_data = JottacloudRuntimeData(client=client)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    applied_settings = (folder_path, device, hard_delete)

    async def _async_options_updated(
        hass: HomeAssistant, updated_entry: ConfigEntry
    ) -> None:
        """Reload only when user-facing options changed, never on token rotation."""
        if _get_effective_settings(updated_entry) != applied_settings:
            await hass.config_entries.async_reload(updated_entry.entry_id)

    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    @callback
    def _async_notify_backup_listeners() -> None:
        for listener in list(hass.data.get(DATA_BACKUP_AGENT_LISTENERS, [])):
            listener()

    entry.async_on_unload(entry.async_on_state_change(_async_notify_backup_listeners))

    _LOGGER.debug(
        "Jottacloud backup agent initialized for %s (%s/%s)",
        entry.title,
        client.device,
        f"{client.mountpoint}/{client.subpath}".rstrip("/"),
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: JottacloudConfigEntry) -> bool:
    """Unload a Jottacloud config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
