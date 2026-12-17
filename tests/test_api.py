"""Unit tests for the Jottacloud async API client and security validations."""

from __future__ import annotations

import asyncio
import base64
from collections.abc import AsyncIterator
import hashlib
import json
import os
import sys
import time
import unittest
from typing import Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from tests.ha_stubs import install_stubs

install_stubs()

from custom_components.jottacloud.api import (  # noqa: E402
    JottacloudAuthError,
    JottacloudClient,
    JottacloudError,
    JottacloudNotFoundError,
    TokenBundle,
    _summarize_error_body,
    async_exchange_login_token,
    decode_personal_login_token,
    parse_folder_path,
    parse_jfs_folder_xml,
    validate_jottacloud_url,
    validate_single_segment,
)

TEST_TOKEN_URL = "https://id.jottacloud.com/auth/realms/jottacloud/protocol/openid-connect/token"


class _FakeStreamContent:
    """Fake aiohttp StreamReader."""

    def __init__(self, data: bytes) -> None:
        self._data = data

    async def iter_chunked(self, chunk_size: int) -> AsyncIterator[bytes]:
        for idx in range(0, len(self._data), chunk_size):
            yield self._data[idx : idx + chunk_size]


class _FakeResponse:
    """Fake aiohttp ClientResponse usable both as async context manager and directly."""

    def __init__(
        self,
        status: int = 200,
        body: str | bytes = "",
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status = status
        self._body = body.encode("utf-8") if isinstance(body, str) else body
        self.headers = dict(headers or {})
        self.content = _FakeStreamContent(self._body)
        self.released = False

    async def text(self) -> str:
        return self._body.decode("utf-8")

    async def json(self, content_type: Any = None) -> Any:
        return json.loads(self._body.decode("utf-8"))

    def release(self) -> None:
        self.released = True

    async def __aenter__(self) -> _FakeResponse:
        return self

    async def __aexit__(self, *args: Any) -> None:
        self.release()


class _AwaitableContextResponse:
    """Supports both `async with session.get(...)` and `resp = await session.get(...)`."""

    def __init__(self, resp_coro: Any) -> None:
        self._coro = resp_coro
        self._resp: _FakeResponse | None = None

    def __await__(self) -> Any:
        return self._coro.__await__()

    async def __aenter__(self) -> _FakeResponse:
        self._resp = await self._coro
        return self._resp

    async def __aexit__(self, *args: Any) -> None:
        if self._resp is not None:
            self._resp.release()


class _FakeSession:
    """Programmable fake aiohttp.ClientSession that records requests."""

    def __init__(self, handler: Any) -> None:
        self._handler = handler
        self.calls: list[dict[str, Any]] = []

    def _dispatch(
        self, method: str, url: str, **kwargs: Any
    ) -> _AwaitableContextResponse:
        async def _run() -> _FakeResponse:
            data = kwargs.get("data")
            body_bytes: bytes | None = None
            if hasattr(data, "__aiter__"):
                chunks: list[bytes] = []
                async for chunk in data:
                    chunks.append(chunk)
                body_bytes = b"".join(chunks)
            elif isinstance(data, bytes):
                body_bytes = data

            record = {
                "method": method,
                "url": url,
                "params": kwargs.get("params"),
                "json": kwargs.get("json"),
                "data": data if not hasattr(data, "__aiter__") else None,
                "body_bytes": body_bytes,
                "headers": kwargs.get("headers") or {},
                "allow_redirects": kwargs.get("allow_redirects"),
            }
            self.calls.append(record)
            return await self._handler(record)

        return _AwaitableContextResponse(_run())

    def get(self, url: str, **kwargs: Any) -> _AwaitableContextResponse:
        return self._dispatch("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> _AwaitableContextResponse:
        return self._dispatch("POST", url, **kwargs)

    def request(
        self, method: str, url: str, **kwargs: Any
    ) -> _AwaitableContextResponse:
        return self._dispatch(method, url, **kwargs)


class TestJottacloudApiHelpersAndSecurity(unittest.TestCase):
    """Tests for helper functions, SSRF protections, path traversal, and log redaction."""

    def test_decode_personal_login_token_raw_base64url(self) -> None:
        raw_payload = {
            "username": "user@example.com",
            "realm": "jottacloud",
            "well_known_link": "https://id.jottacloud.com/auth/realms/jottacloud/.well-known/openid-configuration",
            "auth_token": "secret-token-123",
        }
        encoded = (
            base64.urlsafe_b64encode(json.dumps(raw_payload).encode("utf-8"))
            .decode("ascii")
            .rstrip("=")
        )

        decoded = decode_personal_login_token(encoded)
        self.assertEqual(decoded.username, "user@example.com")
        self.assertEqual(decoded.auth_token, "secret-token-123")
        self.assertEqual(decoded.well_known_link, raw_payload["well_known_link"])
        self.assertEqual(decoded.realm, "jottacloud")

    def test_decode_personal_login_token_invalid(self) -> None:
        with self.assertRaises(JottacloudAuthError):
            decode_personal_login_token("not-valid-base64-or-json!!!")
        with self.assertRaises(JottacloudAuthError):
            decode_personal_login_token("")

    def test_validate_jottacloud_url_ssrf_protection(self) -> None:
        # Trusted Jottacloud hosts pass
        self.assertEqual(
            validate_jottacloud_url("https://id.jottacloud.com/token"),
            "https://id.jottacloud.com/token",
        )
        self.assertEqual(
            validate_jottacloud_url("https://001-up-s.jotta.cloud/files/v1/upload/abc"),
            "https://001-up-s.jotta.cloud/files/v1/upload/abc",
        )

        # Reject plain HTTP, untrusted domains, lookalike domains, IPs, embedded creds
        for bad_url in (
            "http://id.jottacloud.com/token",
            "https://evil.example.com/token",
            "https://notjottacloud.com/token",
            "https://127.0.0.1/token",
            "https://192.168.1.10/api",
            "https://user:pass@id.jottacloud.com/token",
        ):
            with self.assertRaises(JottacloudError, msg=f"Should reject {bad_url}"):
                validate_jottacloud_url(bad_url)

    def test_path_traversal_protection(self) -> None:
        self.assertEqual(
            parse_folder_path("Archive/HomeAssistant"), ("Archive", "HomeAssistant")
        )
        self.assertEqual(
            parse_folder_path("/Sync/HA/Tschuggen/"), ("Sync", "HA/Tschuggen")
        )
        self.assertEqual(parse_folder_path("Archive"), ("Archive", ""))
        self.assertEqual(parse_folder_path("   "), ("Archive", ""))

        for bad_path in (
            "Archive/../Secret",
            "../Archive",
            "Archive/./HomeAssistant",
            "Archive\\HomeAssistant",
        ):
            with self.assertRaises(JottacloudError, msg=f"Should reject {bad_path}"):
                parse_folder_path(bad_path)

        for bad_seg in (
            "..",
            ".",
            "Jotta/Sub",
            "Jotta\\Sub",
            "file\x00.tar",
            "file\x7f.tar",
            "file\x85.tar",
        ):
            with self.assertRaises(JottacloudError, msg=f"Should reject {bad_seg!r}"):
                validate_single_segment(bad_seg, field_name="test")

    def test_error_body_redaction(self) -> None:
        raw_allocate = json.dumps(
            {
                "name": "test.tar",
                "upload_id": "SECRET_JWT_ID",
                "upload_url": "https://001-up-s.jotta.cloud/files/v1/upload/SECRET_JWT_TOKEN",
                "access_token": "SECRET_ACCESS",
                "refresh_token": "SECRET_REFRESH",
                "nested": {
                    "access_token": "NESTED_SECRET_ACCESS",
                    "url": "https://001-up-s.jotta.cloud/files/v1/upload/NESTED_URL_SECRET",
                },
            }
        )
        summary = _summarize_error_body(raw_allocate)
        for secret in (
            "SECRET_JWT_ID",
            "SECRET_JWT_TOKEN",
            "SECRET_ACCESS",
            "SECRET_REFRESH",
            "NESTED_SECRET_ACCESS",
            "NESTED_URL_SECRET",
        ):
            self.assertNotIn(secret, summary)

        # Plain-text / HTML error containing JWT, Bearer token, and signed upload URL
        fake_jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
        plain_err = (
            f"Proxy error at https://001-up-s.jotta.cloud/files/v1/upload/RAW_UPLOAD_TOK "
            f"auth=Bearer MY_BEARER_SECRET jwt={fake_jwt}"
        )
        plain_summary = _summarize_error_body(plain_err)
        self.assertNotIn("RAW_UPLOAD_TOK", plain_summary)
        self.assertNotIn("MY_BEARER_SECRET", plain_summary)
        self.assertNotIn("SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c", plain_summary)

    def test_parse_jfs_folder_xml(self) -> None:
        xml_doc = """<?xml version="1.0" encoding="UTF-8"?>
        <folder name="HomeAssistant">
          <files>
            <file name="backup_1.tar">
              <currentRevision>
                <state>COMPLETED</state>
                <size>1024</size>
                <md5>abc123</md5>
                <mime>application/x-tar</mime>
                <created>2026-11-29T18:00:00Z</created>
                <modified>2026-11-29T18:00:00Z</modified>
              </currentRevision>
            </file>
            <file name="../traversal.tar">
              <currentRevision>
                <state>COMPLETED</state>
                <size>100</size>
                <md5>bad</md5>
              </currentRevision>
            </file>
            <file name="deleted_backup.tar" deleted="2026-11-29-T18:05:00Z">
              <currentRevision>
                <state>COMPLETED</state>
                <size>2048</size>
                <md5>def456</md5>
              </currentRevision>
            </file>
            <file name="incomplete_backup.tar">
              <latestRevision>
                <state>INCOMPLETE</state>
                <size>512</size>
              </latestRevision>
            </file>
          </files>
        </folder>
        """
        files = parse_jfs_folder_xml(xml_doc)
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].name, "backup_1.tar")
        self.assertEqual(files[0].size, 1024)
        self.assertEqual(files[0].md5, "abc123")


class TestJottacloudClientAsync(unittest.IsolatedAsyncioTestCase):
    """Async tests for OAuth token exchange, rotation, caching, upload, download, and delete."""

    async def test_exchange_login_token_flow_and_ssrf_block(self) -> None:
        raw_payload = {
            "username": "user@example.com",
            "well_known_link": "https://id.jottacloud.com/.well-known/openid-configuration",
            "auth_token": "personal-secret",
        }
        login_token = (
            base64.urlsafe_b64encode(json.dumps(raw_payload).encode("utf-8"))
            .decode("ascii")
            .rstrip("=")
        )

        async def handler(req: dict[str, Any]) -> _FakeResponse:
            if req["url"].endswith("openid-configuration"):
                return _FakeResponse(
                    200,
                    json.dumps({"token_endpoint": TEST_TOKEN_URL}),
                )
            if req["url"] == TEST_TOKEN_URL:
                self.assertEqual(req["data"]["grant_type"], "password")
                self.assertEqual(req["data"]["client_id"], "jottacli")
                self.assertFalse(req["allow_redirects"])
                return _FakeResponse(
                    200,
                    json.dumps(
                        {
                            "access_token": "acc_1",
                            "refresh_token": "ref_1",
                            "expires_in": 3600,
                        }
                    ),
                )
            if req["url"] == "https://api.jottacloud.com/account/v1/customer":
                return _FakeResponse(
                    200,
                    json.dumps(
                        {
                            "username": "internal-hash-99",
                            "email": "user@example.com",
                            "name": "Thomas",
                        }
                    ),
                )
            raise AssertionError(f"Unexpected call: {req}")

        session = _FakeSession(handler)
        tokens, customer = await async_exchange_login_token(session, login_token)  # type: ignore[arg-type]

        self.assertEqual(tokens.access_token, "acc_1")
        self.assertEqual(tokens.refresh_token, "ref_1")
        self.assertEqual(customer.username, "internal-hash-99")

        # Crafted login token pointing well_known_link to internal IP must fail before network I/O
        ssrf_payload = {
            "username": "u",
            "well_known_link": "http://192.168.1.1/steal",
            "auth_token": "secret",
        }
        ssrf_token = (
            base64.urlsafe_b64encode(json.dumps(ssrf_payload).encode("utf-8"))
            .decode("ascii")
            .rstrip("=")
        )
        calls_before = len(session.calls)
        with self.assertRaises(JottacloudAuthError):
            await async_exchange_login_token(session, ssrf_token)  # type: ignore[arg-type]
        self.assertEqual(len(session.calls), calls_before)

    async def test_concurrent_token_rotation_refreshes_once(self) -> None:
        refresh_count = 0
        persisted: list[TokenBundle] = []

        async def handler(req: dict[str, Any]) -> _FakeResponse:
            nonlocal refresh_count
            if req["url"] == TEST_TOKEN_URL:
                refresh_count += 1
                await asyncio.sleep(0.02)
                return _FakeResponse(
                    200,
                    json.dumps(
                        {
                            "access_token": f"acc_{refresh_count}",
                            "refresh_token": f"ref_{refresh_count}",
                            "expires_in": 3600,
                        }
                    ),
                )
            return _FakeResponse(200, "<folder><files></files></folder>")

        session = _FakeSession(handler)
        expired_tokens = TokenBundle(
            access_token="old_acc",
            refresh_token="old_ref",
            expires_at=time.time() - 10,
            token_endpoint=TEST_TOKEN_URL,
        )
        client = JottacloudClient(
            session,  # type: ignore[arg-type]
            jfs_username="jfs_user",
            tokens=expired_tokens,
            on_token_update=persisted.append,
        )

        await asyncio.gather(*(client.async_list_files() for _ in range(5)))

        self.assertEqual(refresh_count, 1)
        self.assertEqual(len(persisted), 1)
        self.assertEqual(persisted[0].refresh_token, "ref_1")
        self.assertEqual(client.tokens.access_token, "acc_1")

    async def test_upload_stream_folder_caching_dedup_and_resume(self) -> None:
        payload = b"HomeAssistantBackupArchiveData" * 100
        expected_md5 = hashlib.md5(payload).hexdigest()
        received_upload: dict[str, Any] = {}
        mkdir_calls = 0

        async def open_stream() -> AsyncIterator[bytes]:
            async def _gen() -> AsyncIterator[bytes]:
                for idx in range(0, len(payload), 256):
                    yield payload[idx : idx + 256]

            return _gen()

        async def handler_normal(req: dict[str, Any]) -> _FakeResponse:
            nonlocal mkdir_calls
            if req["params"] == {"mkDir": "true"}:
                mkdir_calls += 1
                return _FakeResponse(201, "")
            if req["url"].endswith("/files/v1/allocate"):
                self.assertEqual(req["json"]["bytes"], len(payload))
                self.assertEqual(req["json"]["md5"], expected_md5)
                self.assertEqual(
                    req["json"]["path"],
                    "/jfs/Jotta/Archive/HomeAssistant/Tschuggen/test.tar",
                )
                return _FakeResponse(
                    202,
                    json.dumps(
                        {
                            "state": "INCOMPLETE",
                            "upload_url": "https://001-up-s.jotta.cloud/files/v1/upload/u1",
                            "resume_pos": 0,
                        }
                    ),
                )
            if req["url"] == "https://001-up-s.jotta.cloud/files/v1/upload/u1":
                received_upload["bytes"] = req["body_bytes"]
                received_upload["headers"] = req["headers"]
                return _FakeResponse(200, "{}")
            raise AssertionError(f"Unexpected call: {req}")

        valid_tokens = TokenBundle("acc", "ref", time.time() + 3600, TEST_TOKEN_URL)
        session = _FakeSession(handler_normal)
        client = JottacloudClient(
            session,  # type: ignore[arg-type]
            jfs_username="u1",
            tokens=valid_tokens,
            folder_path="Archive/HomeAssistant/Tschuggen",
        )
        progress_values: list[int] = []
        await client.async_upload_stream(
            "test.tar",
            open_stream=open_stream,
            on_progress=lambda *, bytes_uploaded: progress_values.append(bytes_uploaded),
        )
        # Second upload on same client must NOT repeat mkDir calls (_folder_ensured=True)
        await client.async_upload_stream("test.tar", open_stream=open_stream)
        self.assertEqual(mkdir_calls, 2)  # Only once for HomeAssistant + Tschuggen!
        self.assertEqual(received_upload["bytes"], payload)
        self.assertEqual(progress_values[-1], len(payload))

        # Server-side deduplication (COMPLETED)
        upload_called = False

        async def handler_dedup(req: dict[str, Any]) -> _FakeResponse:
            nonlocal upload_called
            if req["params"] == {"mkDir": "true"}:
                return _FakeResponse(200, "")
            if req["url"].endswith("/files/v1/allocate"):
                return _FakeResponse(200, json.dumps({"state": "COMPLETED"}))
            upload_called = True
            return _FakeResponse(200, "{}")

        client_dedup = JottacloudClient(
            _FakeSession(handler_dedup),  # type: ignore[arg-type]
            jfs_username="u1",
            tokens=valid_tokens,
        )
        dedup_progress: list[int] = []
        await client_dedup.async_upload_stream(
            "test.tar",
            open_stream=open_stream,
            on_progress=lambda *, bytes_uploaded: dedup_progress.append(bytes_uploaded),
        )
        self.assertFalse(upload_called)
        self.assertEqual(dedup_progress, [len(payload)])

        # Resumed upload (resume_pos = 500)
        resume_pos = 500
        resumed_capture: dict[str, Any] = {}

        async def handler_resume(req: dict[str, Any]) -> _FakeResponse:
            if req["params"] == {"mkDir": "true"}:
                return _FakeResponse(200, "")
            if req["url"].endswith("/files/v1/allocate"):
                return _FakeResponse(
                    202,
                    json.dumps(
                        {
                            "state": "INCOMPLETE",
                            "upload_url": "https://upload.jottacloud.com/u/2",
                            "resume_pos": resume_pos,
                        }
                    ),
                )
            if req["url"] == "https://upload.jottacloud.com/u/2":
                resumed_capture["bytes"] = req["body_bytes"]
                resumed_capture["headers"] = req["headers"]
                return _FakeResponse(200, "{}")
            raise AssertionError(f"Unexpected call: {req}")

        client_resume = JottacloudClient(
            _FakeSession(handler_resume),  # type: ignore[arg-type]
            jfs_username="u1",
            tokens=valid_tokens,
        )
        await client_resume.async_upload_stream("test.tar", open_stream=open_stream)
        self.assertEqual(resumed_capture["bytes"], payload[resume_pos:])
        self.assertEqual(
            resumed_capture["headers"]["Range"],
            f"bytes={resume_pos}-{len(payload) - 1}",
        )

    async def test_download_max_bytes_and_delete(self) -> None:
        valid_tokens = TokenBundle("acc", "ref", time.time() + 3600, TEST_TOKEN_URL)

        async def handler(req: dict[str, Any]) -> _FakeResponse:
            if req["method"] == "GET" and req["params"] == {"mode": "bin"}:
                if req["url"].endswith("missing.tar"):
                    return _FakeResponse(404, "Not found")
                if req["url"].endswith("huge.metadata.json"):
                    return _FakeResponse(200, b"X" * 2048)
                return _FakeResponse(200, b"hello-backup-bytes")
            if req["method"] == "POST" and req["params"] in (
                {"rm": "true"},
                {"dl": "true"},
            ):
                return _FakeResponse(200, "")
            raise AssertionError(f"Unexpected call: {req}")

        session = _FakeSession(handler)
        client_hard = JottacloudClient(
            session,  # type: ignore[arg-type]
            jfs_username="u1",
            tokens=valid_tokens,
            hard_delete=True,
        )

        data = await client_hard.async_download_bytes("b1.tar")
        self.assertEqual(data, b"hello-backup-bytes")

        # Exceeding max_bytes aborts immediately
        with self.assertRaises(JottacloudError):
            await client_hard.async_download_bytes("huge.metadata.json", max_bytes=512)

        with self.assertRaises(JottacloudNotFoundError):
            await client_hard.async_download_bytes("missing.tar")

        await client_hard.async_delete_file("b1.tar")
        self.assertEqual(session.calls[-1]["params"], {"rm": "true"})

        client_trash = JottacloudClient(
            session,  # type: ignore[arg-type]
            jfs_username="u1",
            tokens=valid_tokens,
            hard_delete=False,
        )
        await client_trash.async_delete_file("b1.tar")
        self.assertEqual(session.calls[-1]["params"], {"dl": "true"})

    async def test_download_redirect_validation_and_bounded_response(self) -> None:
        valid_tokens = TokenBundle("acc_secret", "ref", time.time() + 3600, TEST_TOKEN_URL)

        async def handler(req: dict[str, Any]) -> _FakeResponse:
            self.assertFalse(req["allow_redirects"])
            if req["url"].endswith("cdn.tar"):
                return _FakeResponse(
                    302,
                    "",
                    headers={"Location": "https://001-dn-s.jotta.cloud/dl/signed123"},
                )
            if req["url"] == "https://001-dn-s.jotta.cloud/dl/signed123":
                # Cross-host redirect must NOT forward Authorization header
                self.assertNotIn("Authorization", req["headers"])
                return _FakeResponse(200, b"cdn-tar-payload")
            if req["url"].endswith("evil_redirect.tar"):
                return _FakeResponse(
                    302,
                    "",
                    headers={"Location": "https://evil.example.com/steal"},
                )
            if req["method"] == "POST" and req["params"] == {"mkDir": "true"}:
                # Oversized response body (> MAX_API_RESPONSE_BYTES = 256 KiB)
                return _FakeResponse(200, b"A" * (300 * 1024))
            raise AssertionError(f"Unexpected call: {req}")

        session = _FakeSession(handler)
        client = JottacloudClient(
            session,  # type: ignore[arg-type]
            jfs_username="u1",
            tokens=valid_tokens,
        )

        # Trusted Jottacloud CDN redirect succeeds without leaking Authorization
        cdn_bytes = await client.async_download_bytes("cdn.tar")
        self.assertEqual(cdn_bytes, b"cdn-tar-payload")

        # Untrusted redirect host is rejected before following
        with self.assertRaises(JottacloudError):
            await client.async_download_bytes("evil_redirect.tar")

        # Oversized API response triggers bounded read guard
        with self.assertRaises(JottacloudError):
            await client.async_ensure_folder(force=True)


if __name__ == "__main__":
    unittest.main()
