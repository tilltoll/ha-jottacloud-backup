"""Unit tests for JottacloudBackupAgent, persistent cache, and integration setup."""

from __future__ import annotations

from collections.abc import AsyncIterator
import hashlib
import json
import os
import sys
import unittest
from typing import Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from tests.ha_stubs import install_stubs

install_stubs()

from homeassistant.components.backup import (  # noqa: E402
    AgentBackup,
    BackupAgentError,
    BackupNotFound,
)
from homeassistant.config_entries import ConfigEntry  # noqa: E402

from custom_components.jottacloud import (  # noqa: E402
    JottacloudRuntimeData,
    async_setup_entry,
    async_unload_entry,
)
from custom_components.jottacloud.api import (  # noqa: E402
    JottaFile,
    JottacloudAuthError,
    JottacloudNotFoundError,
)
from custom_components.jottacloud.backup import (  # noqa: E402
    JottacloudBackupAgent,
    async_get_backup_agents,
    async_register_backup_agents_listener,
)
from custom_components.jottacloud.const import (  # noqa: E402
    CONF_ACCESS_TOKEN,
    CONF_DEVICE,
    CONF_FOLDER_PATH,
    CONF_HARD_DELETE,
    CONF_JFS_USERNAME,
    CONF_REFRESH_TOKEN,
    CONF_TOKEN_ENDPOINT,
    CONF_TOKEN_EXPIRES_AT,
    DOMAIN,
    MAX_METADATA_BYTES,
)


class _InMemoryJottacloudClient:
    """In-memory stand-in for JottacloudClient."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.size_overrides: dict[str, int] = {}
        self.download_calls: list[str] = []
        self.fail_with_auth_error = False

    async def async_list_files(self) -> list[JottaFile]:
        if self.fail_with_auth_error:
            raise JottacloudAuthError("revoked")
        return [
            JottaFile(
                name=name,
                size=self.size_overrides.get(name, len(content)),
                md5=hashlib.md5(content).hexdigest(),
                state="COMPLETED",
            )
            for name, content in self.files.items()
        ]

    async def async_upload_stream(
        self,
        filename: str,
        *,
        open_stream: Any,
        on_progress: Any = None,
    ) -> None:
        if self.fail_with_auth_error:
            raise JottacloudAuthError("revoked")
        chunks: list[bytes] = []
        uploaded = 0
        stream = await open_stream()
        async for chunk in stream:
            chunks.append(chunk)
            uploaded += len(chunk)
            if on_progress is not None:
                on_progress(bytes_uploaded=uploaded)
        self.files[filename] = b"".join(chunks)

    async def async_upload_bytes(self, filename: str, data: bytes) -> None:
        if self.fail_with_auth_error:
            raise JottacloudAuthError("revoked")
        self.files[filename] = data

    async def async_download_bytes(
        self, filename: str, *, max_bytes: int = MAX_METADATA_BYTES
    ) -> bytes:
        self.download_calls.append(filename)
        if filename not in self.files:
            raise JottacloudNotFoundError(filename)
        content = self.files[filename]
        if len(content) > max_bytes:
            raise AssertionError("Should have skipped oversized metadata before download")
        return content

    async def async_download_stream(self, filename: str) -> AsyncIterator[bytes]:
        if filename not in self.files:
            raise JottacloudNotFoundError(filename)
        data = self.files[filename]

        async def _gen() -> AsyncIterator[bytes]:
            yield data

        return _gen()

    async def async_delete_file(self, filename: str) -> None:
        if filename not in self.files:
            raise JottacloudNotFoundError(filename)
        del self.files[filename]


class _FakeConfigEntries:
    def __init__(self, entries: list[ConfigEntry]) -> None:
        self._entries = entries
        self.reloaded: list[str] = []
        self.forwarded_platforms: list[Any] = []
        self.unloaded_platforms: list[Any] = []

    def async_loaded_entries(self, domain: str) -> list[ConfigEntry]:
        return list(self._entries) if domain == DOMAIN else []

    def async_update_entry(
        self,
        entry: ConfigEntry,
        *,
        data: dict[str, Any] | None = None,
        title: str | None = None,
    ) -> None:
        if data is not None:
            entry.data = dict(data)
        if title is not None:
            entry.title = title

    async def async_reload(self, entry_id: str) -> None:
        self.reloaded.append(entry_id)

    async def async_forward_entry_setups(
        self, entry: ConfigEntry, platforms: list[Any]
    ) -> None:
        self.forwarded_platforms.extend(platforms)

    async def async_unload_platforms(
        self, entry: ConfigEntry, platforms: list[Any]
    ) -> bool:
        self.unloaded_platforms.extend(platforms)
        return True


class _FakeHass:
    def __init__(self, entries: list[ConfigEntry], session: Any = None) -> None:
        self.data: dict[Any, Any] = {}
        self.config_entries = _FakeConfigEntries(entries)
        self.session = session


class TestJottacloudBackupAgent(unittest.IsolatedAsyncioTestCase):
    """Tests for JottacloudBackupAgent lifecycle, persistent cache, and edge cases."""

    async def test_upload_list_persistent_cache_download_delete(self) -> None:
        client = _InMemoryJottacloudClient()
        entry = ConfigEntry(entry_id="e1", title="Jottacloud (Archive/HomeAssistant)")
        entry.runtime_data = JottacloudRuntimeData(client=client)  # type: ignore[arg-type]
        hass = _FakeHass([entry])

        agents = await async_get_backup_agents(hass)  # type: ignore[arg-type]
        agent = agents[0]
        assert isinstance(agent, JottacloudBackupAgent)

        backup = AgentBackup(backup_id="abc123", name="Nightly Backup", size=14)
        tar_bytes = b"tar-file-bytes"

        async def open_stream() -> AsyncIterator[bytes]:
            async def _gen() -> AsyncIterator[bytes]:
                yield tar_bytes[:7]
                yield tar_bytes[7:]

            return _gen()

        progress: list[int] = []
        await agent.async_upload_backup(
            open_stream=open_stream,
            backup=backup,
            on_progress=lambda *, bytes_uploaded: progress.append(bytes_uploaded),
        )
        self.assertEqual(progress, [7, 14])

        # Add orphan, corrupted, oversized, invalid-id, and duplicate-id metadata files
        client.files["orphan.metadata.json"] = json.dumps(backup.as_dict()).encode()
        client.files["broken.tar"] = b"123"
        client.files["broken.metadata.json"] = b"{not-json"
        client.files["huge.tar"] = b"123"
        client.files["huge.metadata.json"] = b"{}"
        client.size_overrides["huge.metadata.json"] = MAX_METADATA_BYTES + 100

        invalid_id_meta = backup.as_dict()
        invalid_id_meta["backup_id"] = "../bad_id"
        client.files["badid.tar"] = b"123"
        client.files["badid.metadata.json"] = json.dumps(invalid_id_meta).encode()

        # Duplicate backup_id in zzz_dup sorts after Nightly_Backup_abc123 -> skipped!
        dup_meta = backup.as_dict()
        dup_meta["name"] = "Spoofed Duplicate"
        client.files["zzz_dup.tar"] = b"spoofed"
        client.files["zzz_dup.metadata.json"] = json.dumps(dup_meta).encode()

        listed = await agent.async_list_backups()
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0].backup_id, "abc123")
        self.assertEqual(listed[0].name, "Nightly Backup")
        self.assertNotIn("huge.metadata.json", client.download_calls)

        # Simulate Home Assistant calling async_get_backup_agents(hass) AGAIN:
        # Persistent cache on JottacloudRuntimeData must avoid re-downloading valid metadata!
        downloads_before = len(client.download_calls)
        fresh_agents = await async_get_backup_agents(hass)  # type: ignore[arg-type]
        fresh_agent = fresh_agents[0]
        listed_again = await fresh_agent.async_list_backups()
        self.assertEqual(len(listed_again), 1)
        self.assertNotIn(
            "Nightly_Backup_abc123.metadata.json",
            client.download_calls[downloads_before:],
        )

        # Get & Download via fresh agent instance (must resolve to Nightly_Backup, not zzz_dup)
        fetched = await fresh_agent.async_get_backup("abc123")
        self.assertEqual(fetched.name, "Nightly Backup")

        stream = await fresh_agent.async_download_backup("abc123")
        downloaded = b"".join([chunk async for chunk in stream])
        self.assertEqual(downloaded, tar_bytes)

        # Clean up synthetic duplicate fixture before verifying delete -> BackupNotFound
        del client.files["zzz_dup.tar"]
        del client.files["zzz_dup.metadata.json"]

        # Delete backup
        await fresh_agent.async_delete_backup("abc123")
        self.assertNotIn("Nightly_Backup_abc123.tar", client.files)
        self.assertNotIn("Nightly_Backup_abc123.metadata.json", client.files)
        with self.assertRaises(BackupNotFound):
            await fresh_agent.async_get_backup("abc123")

    async def test_auth_error_triggers_reauth(self) -> None:
        client = _InMemoryJottacloudClient()
        client.fail_with_auth_error = True
        entry = ConfigEntry(entry_id="e2", title="Jottacloud")
        entry.runtime_data = JottacloudRuntimeData(client=client)  # type: ignore[arg-type]
        hass = _FakeHass([entry])
        agent = JottacloudBackupAgent(hass, entry)  # type: ignore[arg-type]

        with self.assertRaises(BackupAgentError):
            await agent.async_list_backups()
        self.assertTrue(entry.reauth_started)

    async def test_listener_registration_and_removal(self) -> None:
        hass = _FakeHass([])
        called = 0

        def listener() -> None:
            nonlocal called
            called += 1

        remove = async_register_backup_agents_listener(hass, listener=listener)  # type: ignore[arg-type]
        from custom_components.jottacloud.const import DATA_BACKUP_AGENT_LISTENERS

        for cb in hass.data[DATA_BACKUP_AGENT_LISTENERS]:
            cb()
        self.assertEqual(called, 1)

        remove()
        self.assertEqual(hass.data[DATA_BACKUP_AGENT_LISTENERS], [])

    async def test_setup_entry_does_not_reload_on_token_rotation(self) -> None:
        from tests.test_api import TEST_TOKEN_URL, _FakeResponse, _FakeSession

        async def handler(req: dict[str, Any]) -> _FakeResponse:
            if req["url"].endswith("/account/v1/customer"):
                return _FakeResponse(
                    200,
                    json.dumps({"username": "u1", "email": "a@b.ch", "name": "Test"}),
                )
            raise AssertionError(f"Unexpected call: {req}")

        entry = ConfigEntry(
            entry_id="e_setup",
            title="Jottacloud",
            data={
                CONF_JFS_USERNAME: "u1",
                CONF_ACCESS_TOKEN: "acc_initial",
                CONF_REFRESH_TOKEN: "ref_initial",
                CONF_TOKEN_EXPIRES_AT: 9999999999.0,
                CONF_TOKEN_ENDPOINT: TEST_TOKEN_URL,
                CONF_DEVICE: "Jotta",
                CONF_FOLDER_PATH: "Archive/HomeAssistant",
                CONF_HARD_DELETE: True,
            },
        )
        hass = _FakeHass([entry], session=_FakeSession(handler))

        ok = await async_setup_entry(hass, entry)  # type: ignore[arg-type]
        self.assertTrue(ok)
        self.assertIsInstance(entry.runtime_data, JottacloudRuntimeData)
        # Only one state-change listener registered (no duplicate unload listener)
        self.assertEqual(len(entry._state_listeners), 1)

        # Simulate token-only update in entry.data -> should NOT reload
        entry.data[CONF_REFRESH_TOKEN] = "ref_rotated"
        await entry._update_listeners[0](hass, entry)
        self.assertEqual(hass.config_entries.reloaded, [])

        # Simulate user changing folder path in options -> SHOULD reload
        entry.options[CONF_FOLDER_PATH] = "Archive/HomeAssistant/New"
        await entry._update_listeners[0](hass, entry)
        self.assertEqual(hass.config_entries.reloaded, ["e_setup"])

        self.assertTrue(await async_unload_entry(hass, entry))  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
