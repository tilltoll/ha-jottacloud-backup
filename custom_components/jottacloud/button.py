"""Button platform for the Jottacloud integration."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import JottacloudConfigEntry
from .api import (
    JottacloudAuthError,
    JottacloudClient,
    JottacloudConnectionError,
    JottacloudError,
    sanitize_error_text,
)
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JottacloudConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Jottacloud diagnostic button entities."""
    async_add_entities([JottacloudVerifyConfigurationButton(entry)])


class JottacloudVerifyConfigurationButton(ButtonEntity):
    """Button entity that actively verifies Jottacloud API connectivity and folder access."""

    _attr_has_entity_name = True
    _attr_translation_key = "verify_configuration"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry: JottacloudConfigEntry) -> None:
        """Initialize the verification button."""
        self._entry = entry
        self._client: JottacloudClient = entry.runtime_data.client
        self._attr_unique_id = f"{entry.entry_id}_verify_configuration"
        self._attr_device_info = DeviceInfo(
            entry_type=DeviceEntryType.SERVICE,
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="Jottacloud",
            name=entry.title,
            configuration_url="https://www.jottacloud.com/web",
        )
        self._attr_extra_state_attributes: dict[str, Any] = {
            "target_path": self._format_target_path(),
            "last_verification_status": None,
            "last_verified_at": None,
            "backups_found": None,
            "last_error": None,
        }

    def _format_target_path(self) -> str:
        """Return the full configured Jottacloud path."""
        folder = f"{self._client.mountpoint}/{self._client.subpath}".rstrip("/")
        return f"{self._client.device}/{folder}"

    async def async_press(self) -> None:
        """Verify authentication, folder write access, and directory listing on Jottacloud."""
        target_path = self._format_target_path()
        now_iso = datetime.now(timezone.utc).isoformat()

        try:
            await self._client.async_validate_connection()
            await self._client.async_ensure_folder(force=True)
            files = await self._client.async_list_files()
        except JottacloudAuthError as err:
            safe_err = sanitize_error_text(str(err), max_length=120)
            self._record_failure(now_iso, target_path, safe_err)
            self._entry.async_start_reauth(self.hass)
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="verify_auth_failed",
            ) from err
        except JottacloudConnectionError as err:
            safe_err = sanitize_error_text(str(err), max_length=120)
            self._record_failure(now_iso, target_path, safe_err)
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="verify_connection_failed",
                translation_placeholders={"error": safe_err},
            ) from err
        except JottacloudError as err:
            safe_err = sanitize_error_text(str(err), max_length=120)
            self._record_failure(now_iso, target_path, safe_err)
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="verify_folder_failed",
                translation_placeholders={
                    "path": target_path,
                    "error": safe_err,
                },
            ) from err

        tar_count = sum(1 for f in files if f.name.endswith(".tar"))
        self._attr_extra_state_attributes = {
            "target_path": target_path,
            "last_verification_status": "ok",
            "last_verified_at": now_iso,
            "backups_found": tar_count,
            "last_error": None,
        }
        self.async_write_ha_state()

        _LOGGER.info(
            "Jottacloud configuration verified for %s (%s backup archives found)",
            target_path,
            tar_count,
        )

        if self.hass is not None and hasattr(self.hass, "services"):
            await self.hass.services.async_call(
                "persistent_notification",
                "create",
                {
                    "title": "Jottacloud Backup",
                    "message": (
                        f"Configuration verified successfully.\n\n"
                        f"- **Target path:** `{target_path}`\n"
                        f"- **Backup archives found:** {tar_count}"
                    ),
                    "notification_id": f"{DOMAIN}_verify_{self._entry.entry_id}",
                },
            )

    def _record_failure(self, now_iso: str, target_path: str, error_text: str) -> None:
        """Update state attributes when verification fails."""
        self._attr_extra_state_attributes = {
            "target_path": target_path,
            "last_verification_status": "error",
            "last_verified_at": now_iso,
            "backups_found": None,
            "last_error": error_text,
        }
        self.async_write_ha_state()
