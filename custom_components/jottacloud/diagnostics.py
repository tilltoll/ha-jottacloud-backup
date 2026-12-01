"""Diagnostics support for the Jottacloud integration."""

from __future__ import annotations

import time
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import JottacloudConfigEntry, JottacloudRuntimeData
from .const import (
    CONF_ACCESS_TOKEN,
    CONF_ACCOUNT_EMAIL,
    CONF_JFS_USERNAME,
    CONF_LOGIN_TOKEN,
    CONF_REFRESH_TOKEN,
)

TO_REDACT = {
    CONF_ACCESS_TOKEN,
    CONF_REFRESH_TOKEN,
    CONF_LOGIN_TOKEN,
    CONF_JFS_USERNAME,
    CONF_ACCOUNT_EMAIL,
    "unique_id",
    "title",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: JottacloudConfigEntry,
) -> dict[str, Any]:
    """Return redacted diagnostics for a Jottacloud config entry."""
    runtime = getattr(entry, "runtime_data", None)
    runtime_info: dict[str, Any] = {}

    if isinstance(runtime, JottacloudRuntimeData):
        client = runtime.client
        runtime_info = {
            "device": client.device,
            "mountpoint": client.mountpoint,
            "subpath": client.subpath,
            "hard_delete": client.hard_delete,
            "token_valid": client.tokens.expires_at > time.time(),
            "token_expires_in_seconds": max(
                0, int(client.tokens.expires_at - time.time())
            ),
            "cached_metadata_files": len(runtime.metadata_cache),
            "cached_backups": len(runtime.backups_by_id),
        }

    entry_dict = {
        "entry_id": entry.entry_id,
        "title": entry.title,
        "unique_id": getattr(entry, "unique_id", None),
        "data": dict(entry.data),
        "options": dict(entry.options),
    }

    return {
        "entry": async_redact_data(entry_dict, TO_REDACT),
        "runtime": runtime_info,
    }
