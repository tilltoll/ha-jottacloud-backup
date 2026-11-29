"""Lightweight stubs for aiohttp and homeassistant when running tests standalone."""

from __future__ import annotations

from dataclasses import dataclass, field
import sys
import types
from typing import Any, Generic, TypeVar

_T = TypeVar("_T")


def install_stubs() -> None:
    """Install minimal module stubs if aiohttp/homeassistant are not installed."""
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

        class ConfigEntryAuthFailed(Exception):
            pass

        class ConfigEntryNotReady(Exception):
            pass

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
            ) -> None:
                self.entry_id = entry_id
                self.title = title
                self.data = dict(data or {})
                self.options = dict(options or {})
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

        ce_mod.ConfigEntry = ConfigEntry  # type: ignore[attr-defined]
        sys.modules["homeassistant.config_entries"] = ce_mod

        # homeassistant.helpers.aiohttp_client
        helpers_mod = types.ModuleType("homeassistant.helpers")
        aiohttp_client_mod = types.ModuleType("homeassistant.helpers.aiohttp_client")

        def async_get_clientsession(hass: Any) -> Any:
            return getattr(hass, "session", None)

        aiohttp_client_mod.async_get_clientsession = async_get_clientsession  # type: ignore[attr-defined]
        sys.modules["homeassistant.helpers"] = helpers_mod
        sys.modules["homeassistant.helpers.aiohttp_client"] = aiohttp_client_mod

        # homeassistant.components.backup
        components_mod = types.ModuleType("homeassistant.components")
        backup_mod = types.ModuleType("homeassistant.components.backup")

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
