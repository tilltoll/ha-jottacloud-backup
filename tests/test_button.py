"""Unit tests for the Jottacloud Verify Configuration diagnostic button."""

from __future__ import annotations

import os
import sys
import time
import unittest
from typing import Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from tests.ha_stubs import install_stubs

install_stubs()

from homeassistant.config_entries import ConfigEntry  # noqa: E402
from homeassistant.exceptions import HomeAssistantError  # noqa: E402

from custom_components.jottacloud import JottacloudRuntimeData  # noqa: E402
from custom_components.jottacloud.api import (  # noqa: E402
    CustomerInfo,
    JottaFile,
    JottacloudAuthError,
    JottacloudClient,
    JottacloudConnectionError,
    JottacloudError,
    TokenBundle,
)
from custom_components.jottacloud.button import (  # noqa: E402
    JottacloudVerifyConfigurationButton,
    async_setup_entry as async_setup_button_entry,
)
from tests.test_api import TEST_TOKEN_URL, _FakeResponse, _FakeSession  # noqa: E402
from tests.test_backup import _FakeHass  # noqa: E402


class _FakeServices:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    async def async_call(
        self, domain: str, service: str, service_data: dict[str, Any]
    ) -> None:
        self.calls.append((domain, service, service_data))


class TestJottacloudVerifyButton(unittest.IsolatedAsyncioTestCase):
    """Tests for JottacloudVerifyConfigurationButton."""

    def _create_button(self) -> tuple[JottacloudVerifyConfigurationButton, JottacloudClient, ConfigEntry, _FakeHass, _FakeServices]:
        async def noop_handler(req: dict[str, Any]) -> _FakeResponse:
            return _FakeResponse(200, "{}")

        client = JottacloudClient(
            _FakeSession(noop_handler),  # type: ignore[arg-type]
            jfs_username="jfs_1",
            tokens=TokenBundle("acc", "ref", time.time() + 3600, TEST_TOKEN_URL),
            folder_path="Archive/HomeAssistant/Tschuggen",
        )
        entry = ConfigEntry(
            entry_id="entry_btn",
            title="Jottacloud (user@example.com – Archive/HomeAssistant/Tschuggen)",
        )
        entry.runtime_data = JottacloudRuntimeData(client=client)
        hass = _FakeHass([entry])
        services = _FakeServices()
        hass.services = services  # type: ignore[attr-defined]

        added: list[JottacloudVerifyConfigurationButton] = []
        asyncio_coro = async_setup_button_entry(hass, entry, added.extend)  # type: ignore[arg-type]
        # Run synchronous entity registration via helper in caller or directly
        self._pending_setup = asyncio_coro
        self._added_holder = added
        return client, entry, hass, services  # type: ignore[return-value]

    async def test_press_success_verifies_auth_folder_list_and_notifies(self) -> None:
        client, entry, hass, services = self._create_button()  # type: ignore[misc]
        await self._pending_setup
        self.assertEqual(len(self._added_holder), 1)
        button = self._added_holder[0]
        button.hass = hass

        ensure_forced: list[bool] = []

        async def fake_validate() -> CustomerInfo:
            return CustomerInfo(
                username="jfs_1", email="user@example.com", name="Thomas"
            )

        async def fake_ensure(*, force: bool = False) -> None:
            ensure_forced.append(force)

        async def fake_list() -> list[JottaFile]:
            return [
                JottaFile("b1.tar", 100, "m1", "COMPLETED"),
                JottaFile("b1.metadata.json", 50, "m2", "COMPLETED"),
                JottaFile("b2.tar", 200, "m3", "COMPLETED"),
            ]

        client.async_validate_connection = fake_validate  # type: ignore[method-assign]
        client.async_ensure_folder = fake_ensure  # type: ignore[method-assign]
        client.async_list_files = fake_list  # type: ignore[method-assign]

        await button.async_press()

        self.assertEqual(ensure_forced, [True])
        attrs = button.extra_state_attributes
        self.assertEqual(attrs["last_verification_status"], "ok")
        self.assertEqual(attrs["backups_found"], 2)
        self.assertEqual(attrs["target_path"], "Jotta/Archive/HomeAssistant/Tschuggen")
        self.assertIsNone(attrs["last_error"])

        self.assertEqual(len(services.calls), 1)
        domain, svc, payload = services.calls[0]
        self.assertEqual((domain, svc), ("persistent_notification", "create"))
        self.assertIn("2", payload["message"])
        self.assertNotIn("user@example.com", payload["message"])
        self.assertNotIn("user@example.com", payload["title"])

    async def test_press_auth_error_starts_reauth_and_raises_translated_error(self) -> None:
        client, entry, hass, _ = self._create_button()  # type: ignore[misc]
        await self._pending_setup
        button = self._added_holder[0]
        button.hass = hass

        async def fail_auth() -> CustomerInfo:
            raise JottacloudAuthError("token revoked")

        client.async_validate_connection = fail_auth  # type: ignore[method-assign]

        with self.assertRaises(HomeAssistantError) as ctx:
            await button.async_press()

        self.assertEqual(ctx.exception.translation_key, "verify_auth_failed")
        self.assertTrue(entry.reauth_started)
        self.assertEqual(
            button.extra_state_attributes["last_verification_status"], "error"
        )

    async def test_press_connection_and_folder_errors_raise_translated_errors(self) -> None:
        client, _, hass, _ = self._create_button()  # type: ignore[misc]
        await self._pending_setup
        button = self._added_holder[0]
        button.hass = hass

        async def fail_conn() -> CustomerInfo:
            raise JottacloudConnectionError("DNS timeout")

        client.async_validate_connection = fail_conn  # type: ignore[method-assign]

        with self.assertRaises(HomeAssistantError) as ctx_conn:
            await button.async_press()
        self.assertEqual(ctx_conn.exception.translation_key, "verify_connection_failed")
        self.assertEqual(
            ctx_conn.exception.translation_placeholders["error"], "DNS timeout"
        )

        async def ok_validate() -> CustomerInfo:
            return CustomerInfo("jfs_1", "u@e.com", "T")

        async def fail_folder(*, force: bool = False) -> None:
            raise JottacloudError("invalid mountpoint")

        client.async_validate_connection = ok_validate  # type: ignore[method-assign]
        client.async_ensure_folder = fail_folder  # type: ignore[method-assign]

        with self.assertRaises(HomeAssistantError) as ctx_folder:
            await button.async_press()
        self.assertEqual(ctx_folder.exception.translation_key, "verify_folder_failed")
        self.assertEqual(
            ctx_folder.exception.translation_placeholders["path"],
            "Jotta/Archive/HomeAssistant/Tschuggen",
        )


if __name__ == "__main__":
    unittest.main()
