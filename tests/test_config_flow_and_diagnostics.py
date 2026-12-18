"""Unit tests for Jottacloud config flow, options flow, reauth, and diagnostics."""

from __future__ import annotations

import base64
import json
import os
import sys
import time
import unittest
from typing import Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from tests.ha_stubs import REDACTED, AbortFlow, install_stubs

install_stubs()

from homeassistant.config_entries import ConfigEntry  # noqa: E402

from custom_components.jottacloud import JottacloudRuntimeData  # noqa: E402
from custom_components.jottacloud.api import (  # noqa: E402
    JottacloudAuthError,
    JottacloudClient,
    TokenBundle,
)
from custom_components.jottacloud.config_flow import JottacloudConfigFlow  # noqa: E402
from custom_components.jottacloud.const import (  # noqa: E402
    CONF_ACCESS_TOKEN,
    CONF_ACCOUNT_EMAIL,
    CONF_DEVICE,
    CONF_FOLDER_PATH,
    CONF_HARD_DELETE,
    CONF_JFS_USERNAME,
    CONF_LOGIN_TOKEN,
    CONF_REFRESH_TOKEN,
    CONF_TOKEN_ENDPOINT,
    CONF_TOKEN_EXPIRES_AT,
)
from custom_components.jottacloud.diagnostics import (  # noqa: E402
    async_get_config_entry_diagnostics,
)
from tests.test_api import TEST_TOKEN_URL, _FakeResponse, _FakeSession  # noqa: E402
from tests.test_backup import _FakeHass  # noqa: E402


def _make_login_token(username: str = "user@example.com") -> str:
    payload = {
        "username": username,
        "well_known_link": "https://id.jottacloud.com/.well-known/openid-configuration",
        "auth_token": "secret-token",
    }
    return (
        base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8"))
        .decode("ascii")
        .rstrip("=")
    )


class TestConfigFlowAndDiagnostics(unittest.IsolatedAsyncioTestCase):
    """Tests for setup, duplicate detection, path validation, reauth, options, and diagnostics."""

    def _make_oauth_session(self, jfs_username: str = "jfs_123") -> _FakeSession:
        async def handler(req: dict[str, Any]) -> _FakeResponse:
            if req["url"].endswith("openid-configuration"):
                return _FakeResponse(
                    200, json.dumps({"token_endpoint": TEST_TOKEN_URL})
                )
            if req["url"] == TEST_TOKEN_URL:
                return _FakeResponse(
                    200,
                    json.dumps(
                        {
                            "access_token": "acc_live",
                            "refresh_token": "ref_live",
                            "expires_in": 3600,
                        }
                    ),
                )
            if req["url"].endswith("/account/v1/customer"):
                return _FakeResponse(
                    200,
                    json.dumps(
                        {
                            "username": jfs_username,
                            "email": "user@example.com",
                            "name": "Thomas",
                        }
                    ),
                )
            if req["params"] == {"mkDir": "true"}:
                return _FakeResponse(201, "")
            raise AssertionError(f"Unexpected call: {req}")

        return _FakeSession(handler)

    async def test_user_flow_success_and_duplicate_abort(self) -> None:
        session = self._make_oauth_session()
        hass = _FakeHass([], session=session)

        flow = JottacloudConfigFlow()
        flow.hass = hass

        # Initial form
        form = await flow.async_step_user(None)
        self.assertEqual(form["type"], "form")

        # Valid submission
        result = await flow.async_step_user(
            {
                CONF_LOGIN_TOKEN: _make_login_token(),
                CONF_FOLDER_PATH: "/Archive/HomeAssistant/Tschuggen/",
                CONF_DEVICE: "Jotta",
                CONF_HARD_DELETE: True,
            }
        )
        self.assertEqual(result["type"], "create_entry")
        self.assertEqual(
            result["title"],
            "Jottacloud (Archive/HomeAssistant/Tschuggen)",
        )
        self.assertNotIn("user@example.com", result["title"])
        self.assertNotIn("Thomas", result["title"])
        self.assertNotIn(CONF_LOGIN_TOKEN, result["data"])
        self.assertEqual(result["data"][CONF_ACCESS_TOKEN], "acc_live")

        # Register entry and verify duplicate unique_id aborts
        existing = ConfigEntry(
            entry_id="e1",
            title=result["title"],
            data=result["data"],
            unique_id=result["unique_id"],
        )
        hass_dup = _FakeHass([existing], session=session)
        flow2 = JottacloudConfigFlow()
        flow2.hass = hass_dup
        with self.assertRaises(AbortFlow) as ctx:
            await flow2.async_step_user(
                {
                    CONF_LOGIN_TOKEN: _make_login_token(),
                    CONF_FOLDER_PATH: "Archive/HomeAssistant/Tschuggen",
                    CONF_DEVICE: "Jotta",
                }
            )
        self.assertEqual(ctx.exception.reason, "already_configured")

    async def test_user_flow_rejects_traversal_and_invalid_device(self) -> None:
        hass = _FakeHass([], session=self._make_oauth_session())
        flow = JottacloudConfigFlow()
        flow.hass = hass

        res = await flow.async_step_user(
            {
                CONF_LOGIN_TOKEN: _make_login_token(),
                CONF_FOLDER_PATH: "Archive/../Secret",
                CONF_DEVICE: "Jotta/Sub",
            }
        )
        self.assertEqual(res["type"], "form")
        self.assertEqual(res["errors"][CONF_FOLDER_PATH], "invalid_folder_path")
        self.assertEqual(res["errors"][CONF_DEVICE], "invalid_device")

    async def test_reauth_flow_wrong_and_right_account(self) -> None:
        entry = ConfigEntry(
            entry_id="e_reauth",
            title="Jottacloud",
            data={
                CONF_JFS_USERNAME: "jfs_expected",
                CONF_ACCOUNT_EMAIL: "user@example.com",
                CONF_ACCESS_TOKEN: "old",
                CONF_REFRESH_TOKEN: "old_ref",
            },
        )

        # Wrong account must show wrong_account error
        flow_wrong = JottacloudConfigFlow()
        flow_wrong.hass = _FakeHass([entry], session=self._make_oauth_session("jfs_other"))
        flow_wrong._reauth_entry = entry
        res_wrong = await flow_wrong.async_step_reauth_confirm(
            {CONF_LOGIN_TOKEN: _make_login_token()}
        )
        self.assertEqual(res_wrong["errors"]["base"], "wrong_account")

        # Matching account updates tokens and reloads
        hass_ok = _FakeHass([entry], session=self._make_oauth_session("jfs_expected"))
        flow_ok = JottacloudConfigFlow()
        flow_ok.hass = hass_ok
        flow_ok._reauth_entry = entry
        res_ok = await flow_ok.async_step_reauth_confirm(
            {CONF_LOGIN_TOKEN: _make_login_token()}
        )
        self.assertEqual(res_ok["type"], "abort")
        self.assertEqual(res_ok["reason"], "reauth_successful")
        self.assertEqual(entry.data[CONF_ACCESS_TOKEN], "acc_live")
        self.assertEqual(hass_ok.config_entries.reloaded, ["e_reauth"])

    async def test_options_flow_updates_title_and_triggers_reauth_on_auth_error(self) -> None:
        session = self._make_oauth_session()
        client = JottacloudClient(
            session,  # type: ignore[arg-type]
            jfs_username="jfs_123",
            tokens=TokenBundle("acc", "ref", time.time() + 3600, TEST_TOKEN_URL),
            folder_path="Archive/HomeAssistant",
        )
        entry = ConfigEntry(
            entry_id="e_opt",
            title="Jottacloud (Archive/HomeAssistant)",
            data={
                CONF_JFS_USERNAME: "jfs_123",
                CONF_ACCOUNT_EMAIL: "user@example.com",
                CONF_FOLDER_PATH: "Archive/HomeAssistant",
                CONF_DEVICE: "Jotta",
                CONF_HARD_DELETE: True,
            },
        )
        entry.runtime_data = JottacloudRuntimeData(client=client)
        hass = _FakeHass([entry], session=session)

        opt_flow = JottacloudConfigFlow.async_get_options_flow(entry)
        opt_flow.hass = hass
        opt_flow.config_entry = entry

        res = await opt_flow.async_step_init(
            {
                CONF_FOLDER_PATH: "Archive/HomeAssistant/Leo",
                CONF_DEVICE: "Jotta",
                CONF_HARD_DELETE: False,
            }
        )
        self.assertEqual(res["type"], "create_entry")
        self.assertEqual(
            entry.title,
            "Jottacloud (Archive/HomeAssistant/Leo)",
        )
        self.assertNotIn("user@example.com", entry.title)
        self.assertFalse(res["data"][CONF_HARD_DELETE])

        # Custom non-default device is included cleanly without PII
        res_dev = await opt_flow.async_step_init(
            {
                CONF_FOLDER_PATH: "Archive/HomeAssistant/Leo",
                CONF_DEVICE: "CustomDevice",
                CONF_HARD_DELETE: False,
            }
        )
        self.assertEqual(res_dev["type"], "create_entry")
        self.assertEqual(
            entry.title,
            "Jottacloud (CustomDevice/Archive/HomeAssistant/Leo)",
        )

        # Simulate auth error during options save -> should trigger reauth
        async def fail_mkdir(*args: Any, **kwargs: Any) -> None:
            raise JottacloudAuthError("expired")

        client.async_ensure_folder_path = fail_mkdir  # type: ignore[method-assign]
        res_err = await opt_flow.async_step_init(
            {
                CONF_FOLDER_PATH: "Archive/HomeAssistant/Another",
                CONF_DEVICE: "Jotta",
                CONF_HARD_DELETE: True,
            }
        )
        self.assertEqual(res_err["errors"]["base"], "invalid_auth")
        self.assertTrue(entry.reauth_started)

    async def test_diagnostics_redacts_secrets(self) -> None:
        session = self._make_oauth_session()
        client = JottacloudClient(
            session,  # type: ignore[arg-type]
            jfs_username="jfs_secret_id",
            tokens=TokenBundle(
                "secret_access_token",
                "secret_refresh_token",
                time.time() + 1800,
                TEST_TOKEN_URL,
            ),
            folder_path="Archive/HomeAssistant/Tschuggen",
        )
        entry = ConfigEntry(
            entry_id="e_diag",
            title="Jottacloud (secret@example.com – Archive/HomeAssistant/Tschuggen)",
            unique_id="jfs_secret_id_jotta_archive/homeassistant/tschuggen",
            data={
                CONF_JFS_USERNAME: "jfs_secret_id",
                CONF_ACCOUNT_EMAIL: "secret@example.com",
                CONF_ACCESS_TOKEN: "secret_access_token",
                CONF_REFRESH_TOKEN: "secret_refresh_token",
                CONF_TOKEN_EXPIRES_AT: time.time() + 1800,
                CONF_TOKEN_ENDPOINT: TEST_TOKEN_URL,
                CONF_FOLDER_PATH: "Archive/HomeAssistant/Tschuggen",
            },
        )
        entry.runtime_data = JottacloudRuntimeData(client=client)
        hass = _FakeHass([entry], session=session)

        diag = await async_get_config_entry_diagnostics(hass, entry)  # type: ignore[arg-type]
        serialized = json.dumps(diag)

        self.assertNotIn("secret_access_token", serialized)
        self.assertNotIn("secret_refresh_token", serialized)
        self.assertNotIn("secret@example.com", serialized)
        self.assertNotIn("jfs_secret_id", serialized)
        self.assertEqual(diag["entry"]["data"][CONF_ACCESS_TOKEN], REDACTED)
        self.assertEqual(diag["runtime"]["subpath"], "HomeAssistant/Tschuggen")
        self.assertTrue(diag["runtime"]["token_valid"])


if __name__ == "__main__":
    unittest.main()
