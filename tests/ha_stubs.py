"""Lightweight stubs for aiohttp, voluptuous, and homeassistant when running tests standalone."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
import sys
import types
from typing import Any, Generic, TypeVar

_T = TypeVar("_T")

REDACTED = "**REDACTED**"


class AbortFlow(Exception):
    """Stub AbortFlow exception mimicking Home Assistant's data_entry_flow."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def install_stubs() -> None:
    """Install minimal module stubs if aiohttp/voluptuous/homeassistant are not installed."""
    if "voluptuous" not in sys.modules:
        vol_mod = types.ModuleType("voluptuous")

        class _Marker:
            def __init__(self, key: str, default: Any = None) -> None:
                self.schema = key
                self.default = default

        class Schema:
            def __init__(self, schema: Any) -> None:
                self.schema = schema

            def __call__(self, data: Any) -> Any:
                return data

        vol_mod.Schema = Schema  # type: ignore[attr-defined]
        vol_mod.Required = _Marker  # type: ignore[attr-defined]
        vol_mod.Optional = _Marker  # type: ignore[attr-defined]
        sys.modules["voluptuous"] = vol_mod

    if "aiohttp" not in sys.modules:
        aiohttp_mod = types.ModuleType("aiohttp")

        class ClientError(Exception):
            """Stub aiohttp.ClientError."""

        class ClientTimeout:
            """Stub aiohttp.ClientTimeout."""

            def __init__(
                self,
                total: float | None = None,
                sock_connect: float | None = None,
                sock_read: float | None = None,
            ) -> None:
                self.total = total
                self.sock_connect = sock_connect
                self.sock_read = sock_read

        class ClientSession:
            """Stub aiohttp.ClientSession."""

        class ClientResponse:
            """Stub aiohttp.ClientResponse."""

        aiohttp_mod.ClientError = ClientError  # type: ignore[attr-defined]
        aiohttp_mod.ClientTimeout = ClientTimeout  # type: ignore[attr-defined]
        aiohttp_mod.ClientSession = ClientSession  # type: ignore[attr-defined]
        aiohttp_mod.ClientResponse = ClientResponse  # type: ignore[attr-defined]
        sys.modules["aiohttp"] = aiohttp_mod

    if "homeassistant" not in sys.modules:
        ha_mod = types.ModuleType("homeassistant")
        sys.modules["homeassistant"] = ha_mod

        # homeassistant.util.hass_dict
        util_mod = types.ModuleType("homeassistant.util")
        hass_dict_mod = types.ModuleType("homeassistant.util.hass_dict")

        class HassKey(Generic[_T]):
            def __init__(self, key: str) -> None:
                self.key = key

            def __hash__(self) -> int:
                return hash(self.key)

            def __eq__(self, other: object) -> bool:
                return isinstance(other, HassKey) and self.key == other.key

        hass_dict_mod.HassKey = HassKey  # type: ignore[attr-defined]
        sys.modules["homeassistant.util"] = util_mod
        sys.modules["homeassistant.util.hass_dict"] = hass_dict_mod

        # homeassistant.const
        const_mod = types.ModuleType("homeassistant.const")

        class Platform:
            BUTTON = "button"

        class EntityCategory:
            DIAGNOSTIC = "diagnostic"

        const_mod.Platform = Platform  # type: ignore[attr-defined]
        const_mod.EntityCategory = EntityCategory  # type: ignore[attr-defined]
        sys.modules["homeassistant.const"] = const_mod

        # homeassistant.core
        core_mod = types.ModuleType("homeassistant.core")

        class HomeAssistant:
            pass

        def callback(func: Any) -> Any:
            return func

        core_mod.HomeAssistant = HomeAssistant  # type: ignore[attr-defined]
        core_mod.callback = callback  # type: ignore[attr-defined]
        sys.modules["homeassistant.core"] = core_mod

        # homeassistant.exceptions
        exc_mod = types.ModuleType("homeassistant.exceptions")

        class HomeAssistantError(Exception):
            def __init__(
                self,
                *args: Any,
                translation_domain: str | None = None,
                translation_key: str | None = None,
                translation_placeholders: dict[str, str] | None = None,
            ) -> None:
                super().__init__(*args)
                self.translation_domain = translation_domain
                self.translation_key = translation_key
                self.translation_placeholders = translation_placeholders or {}

        class ConfigEntryAuthFailed(HomeAssistantError):
            pass

        class ConfigEntryNotReady(HomeAssistantError):
            pass

        exc_mod.HomeAssistantError = HomeAssistantError  # type: ignore[attr-defined]
        exc_mod.ConfigEntryAuthFailed = ConfigEntryAuthFailed  # type: ignore[attr-defined]
        exc_mod.ConfigEntryNotReady = ConfigEntryNotReady  # type: ignore[attr-defined]
        sys.modules["homeassistant.exceptions"] = exc_mod

        # homeassistant.config_entries
        ce_mod = types.ModuleType("homeassistant.config_entries")

        class ConfigEntry(Generic[_T]):
            def __init__(
                self,
                *,
                entry_id: str = "entry_1",
                title: str = "Jottacloud",
                data: dict[str, Any] | None = None,
                options: dict[str, Any] | None = None,
                unique_id: str | None = None,
            ) -> None:
                self.entry_id = entry_id
                self.title = title
                self.data = dict(data or {})
                self.options = dict(options or {})
                self.unique_id = unique_id
                self.runtime_data: Any = None
                self._unload_callbacks: list[Any] = []
                self._update_listeners: list[Any] = []
                self._state_listeners: list[Any] = []
                self.reauth_started = False

            def async_on_unload(self, cb: Any) -> None:
                self._unload_callbacks.append(cb)

            def add_update_listener(self, cb: Any) -> Any:
                self._update_listeners.append(cb)
                return lambda: self._update_listeners.remove(cb)

            def async_on_state_change(self, cb: Any) -> Any:
                self._state_listeners.append(cb)
                return lambda: self._state_listeners.remove(cb)

            def async_start_reauth(self, hass: Any) -> None:
                self.reauth_started = True

        class ConfigFlow:
            def __init_subclass__(cls, domain: str | None = None, **kwargs: Any) -> None:
                super().__init_subclass__(**kwargs)
                cls.domain = domain

            def __init__(self) -> None:
                self.hass: Any = None
                self.context: dict[str, Any] = {}
                self._unique_id: str | None = None
                self._reauth_entry: ConfigEntry | None = None

            async def async_set_unique_id(self, unique_id: str) -> None:
                self._unique_id = unique_id

            def _abort_if_unique_id_configured(self) -> None:
                if self.hass is None:
                    return
                for existing in self.hass.config_entries.async_loaded_entries("jottacloud"):
                    if existing.unique_id and existing.unique_id == self._unique_id:
                        raise AbortFlow("already_configured")

            def _get_reauth_entry(self) -> ConfigEntry:
                assert self._reauth_entry is not None
                return self._reauth_entry

            def async_show_form(
                self,
                *,
                step_id: str,
                data_schema: Any = None,
                errors: dict[str, str] | None = None,
                description_placeholders: dict[str, str] | None = None,
            ) -> dict[str, Any]:
                return {
                    "type": "form",
                    "step_id": step_id,
                    "data_schema": data_schema,
                    "errors": errors or {},
                    "description_placeholders": description_placeholders or {},
                }

            def async_create_entry(
                self, *, title: str, data: dict[str, Any]
            ) -> dict[str, Any]:
                return {
                    "type": "create_entry",
                    "title": title,
                    "data": data,
                    "unique_id": self._unique_id,
                }

            def async_update_reload_and_abort(
                self,
                entry: ConfigEntry,
                *,
                data_updates: dict[str, Any],
            ) -> dict[str, Any]:
                entry.data.update(data_updates)
                if self.hass is not None:
                    self.hass.config_entries.reloaded.append(entry.entry_id)
                return {
                    "type": "abort",
                    "reason": "reauth_successful",
                }

        class OptionsFlow:
            def __init__(self) -> None:
                self.hass: Any = None
                self.config_entry: Any = None

            def async_show_form(
                self,
                *,
                step_id: str,
                data_schema: Any = None,
                errors: dict[str, str] | None = None,
            ) -> dict[str, Any]:
                return {
                    "type": "form",
                    "step_id": step_id,
                    "data_schema": data_schema,
                    "errors": errors or {},
                }

            def async_create_entry(
                self, *, title: str = "", data: dict[str, Any]
            ) -> dict[str, Any]:
                return {
                    "type": "create_entry",
                    "title": title,
                    "data": data,
                }

        ce_mod.ConfigEntry = ConfigEntry  # type: ignore[attr-defined]
        ce_mod.ConfigFlow = ConfigFlow  # type: ignore[attr-defined]
        ce_mod.ConfigFlowResult = dict[str, Any]  # type: ignore[attr-defined]
        ce_mod.OptionsFlow = OptionsFlow  # type: ignore[attr-defined]
        sys.modules["homeassistant.config_entries"] = ce_mod

        # homeassistant.helpers.aiohttp_client & selector
        helpers_mod = types.ModuleType("homeassistant.helpers")
        aiohttp_client_mod = types.ModuleType("homeassistant.helpers.aiohttp_client")
        selector_mod = types.ModuleType("homeassistant.helpers.selector")

        def async_get_clientsession(hass: Any) -> Any:
            return getattr(hass, "session", None)

        class TextSelectorType:
            PASSWORD = "password"
            TEXT = "text"

        class TextSelectorConfig:
            def __init__(self, *, type: str = "text") -> None:
                self.type = type

        class TextSelector:
            def __init__(self, config: TextSelectorConfig | None = None) -> None:
                self.config = config

        class BooleanSelector:
            pass

        aiohttp_client_mod.async_get_clientsession = async_get_clientsession  # type: ignore[attr-defined]
        selector_mod.BooleanSelector = BooleanSelector  # type: ignore[attr-defined]
        selector_mod.TextSelector = TextSelector  # type: ignore[attr-defined]
        selector_mod.TextSelectorConfig = TextSelectorConfig  # type: ignore[attr-defined]
        selector_mod.TextSelectorType = TextSelectorType  # type: ignore[attr-defined]

        device_registry_mod = types.ModuleType("homeassistant.helpers.device_registry")
        entity_platform_mod = types.ModuleType("homeassistant.helpers.entity_platform")

        class DeviceEntryType:
            SERVICE = "service"

        class DeviceInfo(dict):
            def __init__(self, **kwargs: Any) -> None:
                super().__init__(**kwargs)

        device_registry_mod.DeviceEntryType = DeviceEntryType  # type: ignore[attr-defined]
        device_registry_mod.DeviceInfo = DeviceInfo  # type: ignore[attr-defined]
        entity_platform_mod.AddEntitiesCallback = Any  # type: ignore[attr-defined]

        sys.modules["homeassistant.helpers"] = helpers_mod
        sys.modules["homeassistant.helpers.aiohttp_client"] = aiohttp_client_mod
        sys.modules["homeassistant.helpers.selector"] = selector_mod
        sys.modules["homeassistant.helpers.device_registry"] = device_registry_mod
        sys.modules["homeassistant.helpers.entity_platform"] = entity_platform_mod

        # homeassistant.components.backup, button & diagnostics
        components_mod = types.ModuleType("homeassistant.components")
        backup_mod = types.ModuleType("homeassistant.components.backup")
        button_mod = types.ModuleType("homeassistant.components.button")
        diagnostics_mod = types.ModuleType("homeassistant.components.diagnostics")

        class ButtonEntity:
            hass: Any = None
            _attr_has_entity_name: bool = False
            _attr_translation_key: str | None = None
            _attr_entity_category: Any = None
            _attr_unique_id: str | None = None
            _attr_device_info: Any = None
            _attr_extra_state_attributes: dict[str, Any] = {}
            state_writes: int = 0

            @property
            def extra_state_attributes(self) -> dict[str, Any]:
                return self._attr_extra_state_attributes

            def async_write_ha_state(self) -> None:
                self.state_writes += 1

        button_mod.ButtonEntity = ButtonEntity  # type: ignore[attr-defined]
        sys.modules["homeassistant.components.button"] = button_mod

        def async_redact_data(data: Any, to_redact: Iterable[Any]) -> Any:
            redact_set = set(to_redact)
            if isinstance(data, dict):
                return {
                    k: (
                        REDACTED
                        if k in redact_set and v is not None
                        else async_redact_data(v, redact_set)
                    )
                    for k, v in data.items()
                }
            if isinstance(data, list):
                return [async_redact_data(item, redact_set) for item in data]
            return data

        diagnostics_mod.async_redact_data = async_redact_data  # type: ignore[attr-defined]
        diagnostics_mod.REDACTED = REDACTED  # type: ignore[attr-defined]

        class BackupAgentError(Exception):
            pass

        class BackupNotFound(BackupAgentError):
            pass

        @dataclass
        class AgentBackup:
            backup_id: str
            name: str
            date: str = "2026-11-29T18:00:00+00:00"
            size: int = 0
            protected: bool = True
            homeassistant_included: bool = True
            homeassistant_version: str = "2026.10.1"
            database_included: bool = True
            addons: list[Any] = field(default_factory=list)
            folders: list[str] = field(default_factory=list)
            extra_metadata: dict[str, Any] = field(default_factory=dict)

            def as_dict(self) -> dict[str, Any]:
                return {
                    "backup_id": self.backup_id,
                    "name": self.name,
                    "date": self.date,
                    "size": self.size,
                    "protected": self.protected,
                    "homeassistant_included": self.homeassistant_included,
                    "homeassistant_version": self.homeassistant_version,
                    "database_included": self.database_included,
                    "addons": self.addons,
                    "folders": self.folders,
                    "extra_metadata": self.extra_metadata,
                }

            @classmethod
            def from_dict(cls, data: dict[str, Any]) -> AgentBackup:
                return cls(
                    backup_id=data["backup_id"],
                    name=data["name"],
                    date=data.get("date", ""),
                    size=int(data.get("size", 0)),
                    protected=bool(data.get("protected", False)),
                    homeassistant_included=bool(data.get("homeassistant_included", True)),
                    homeassistant_version=str(data.get("homeassistant_version", "")),
                    database_included=bool(data.get("database_included", True)),
                    addons=list(data.get("addons", [])),
                    folders=list(data.get("folders", [])),
                    extra_metadata=dict(data.get("extra_metadata", {})),
                )

        class BackupAgent:
            domain: str
            name: str
            unique_id: str

        def suggested_filename(backup: AgentBackup) -> str:
            safe_name = backup.name.replace(" ", "_")
            return f"{safe_name}_{backup.backup_id}.tar"

        backup_mod.AgentBackup = AgentBackup  # type: ignore[attr-defined]
        backup_mod.BackupAgent = BackupAgent  # type: ignore[attr-defined]
        backup_mod.BackupAgentError = BackupAgentError  # type: ignore[attr-defined]
        backup_mod.BackupNotFound = BackupNotFound  # type: ignore[attr-defined]
        backup_mod.suggested_filename = suggested_filename  # type: ignore[attr-defined]
        sys.modules["homeassistant.components"] = components_mod
        sys.modules["homeassistant.components.backup"] = backup_mod
        sys.modules["homeassistant.components.diagnostics"] = diagnostics_mod
