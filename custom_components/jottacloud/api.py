"""Async API client for Jottacloud (OIDC + JFS + Allocate Upload)."""

from __future__ import annotations

import asyncio
import base64
from collections.abc import AsyncIterator, Callable, Coroutine
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import ipaddress
import json
import logging
import re
import time
from typing import Any
from urllib.parse import quote, urljoin, urlparse

try:
    from defusedxml import ElementTree as ET  # type: ignore[import-untyped]
except ImportError:  # pragma: no cover - fallback for bare stdlib test runner
    import xml.etree.ElementTree as ET  # noqa: S405

import aiohttp

from .const import (
    ALLOWED_URL_HOST_SUFFIXES,
    API_BASE_URL,
    CHUNK_SIZE,
    DEFAULT_DEVICE,
    DEFAULT_MOUNTPOINT,
    DEFAULT_TOKEN_URL,
    JFS_BASE_URL,
    MAX_API_RESPONSE_BYTES,
    MAX_DOWNLOAD_REDIRECTS,
    MAX_METADATA_BYTES,
    MAX_XML_BYTES,
    OAUTH_CLIENT_ID,
    OAUTH_SCOPE,
    TOKEN_REFRESH_MARGIN_SECONDS,
)

_LOGGER = logging.getLogger(__name__)

# Timeouts: normal API calls vs large streaming uploads/downloads
_DEFAULT_TIMEOUT = aiohttp.ClientTimeout(total=60, sock_connect=20, sock_read=60)
_STREAM_TIMEOUT = aiohttp.ClientTimeout(total=None, sock_connect=30, sock_read=300)

_SENSITIVE_JSON_KEYS = frozenset(
    {
        "access_token",
        "refresh_token",
        "id_token",
        "auth_token",
        "login_token",
        "password",
        "secret",
        "token",
        "upload_url",
        "upload_id",
    }
)
_MAX_ERROR_SNIPPET = 200
_JWT_OR_BEARER_RE = re.compile(
    r"(?:Bearer\s+[A-Za-z0-9._~+/-]+=*|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}(?:\.[A-Za-z0-9_-]*)?)",
    re.IGNORECASE,
)
_UPLOAD_URL_TOKEN_RE = re.compile(
    r"(https?://[^\s\"'<>]+/files/v1/upload/)[^\s\"'<>]+",
    re.IGNORECASE,
)


class JottacloudError(Exception):
    """Base exception for Jottacloud API errors."""


class JottacloudAuthError(JottacloudError):
    """Authentication or token refresh error (requires re-authentication)."""


class JottacloudConnectionError(JottacloudError):
    """Network or temporary server error communicating with Jottacloud."""


class JottacloudNotFoundError(JottacloudError):
    """Requested file or folder was not found on Jottacloud."""


@dataclass
class LoginTokenPayload:
    """Decoded Jottacloud Personal Login Token."""

    username: str
    auth_token: str
    well_known_link: str
    realm: str = ""


@dataclass
class TokenBundle:
    """OAuth2 access/refresh token state."""

    access_token: str
    refresh_token: str
    expires_at: float
    token_endpoint: str


@dataclass
class CustomerInfo:
    """Account details returned by /account/v1/customer."""

    username: str
    email: str
    name: str


@dataclass
class JottaFile:
    """Representation of a completed file in a Jottacloud folder."""

    name: str
    size: int
    md5: str
    state: str
    mime: str = ""
    created: str = ""
    modified: str = ""


def validate_jottacloud_url(
    url: str,
    *,
    purpose: str = "API",
    allowed_suffixes: tuple[str, ...] = ALLOWED_URL_HOST_SUFFIXES,
) -> str:
    """Validate that a dynamic URL uses HTTPS and points to a trusted Jottacloud host."""
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise JottacloudError(f"Untrusted or non-HTTPS {purpose} URL rejected")

    if parsed.username or parsed.password:
        raise JottacloudError(f"Credentials in {purpose} URL are not allowed")

    host = parsed.hostname.lower().rstrip(".")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise JottacloudError(f"Direct IP address in {purpose} URL is not allowed")

    if not any(
        host == suffix or host.endswith(f".{suffix}") for suffix in allowed_suffixes
    ):
        raise JottacloudError(
            f"Untrusted host '{host}' in {purpose} URL (expected {', '.join(allowed_suffixes)})"
        )

    return cleaned


def validate_single_segment(value: str, *, field_name: str) -> str:
    """Ensure a single path segment (device or filename) has no traversal or separators."""
    cleaned = value.strip()
    if not cleaned:
        raise JottacloudError(f"{field_name} must not be empty")
    if cleaned in (".", ".."):
        raise JottacloudError(f"Invalid {field_name}: '{cleaned}'")
    if "/" in cleaned or "\\" in cleaned:
        raise JottacloudError(f"{field_name} must not contain path separators")
    if any(not ch.isprintable() for ch in cleaned):
        raise JottacloudError(f"{field_name} contains invalid control characters")
    return cleaned


def parse_folder_path(folder_path: str) -> tuple[str, str]:
    """Split a configured folder path like 'Archive/HomeAssistant' into (mountpoint, subpath).

    Rejects '.' and '..' path traversal segments, backslashes, and control characters.
    """
    if "\\" in folder_path or any(not ch.isprintable() for ch in folder_path):
        raise JottacloudError("Folder path contains invalid characters")

    cleaned = folder_path.strip().strip("/")
    if not cleaned:
        return DEFAULT_MOUNTPOINT, ""

    parts = [segment.strip() for segment in cleaned.split("/") if segment.strip()]
    if not parts:
        return DEFAULT_MOUNTPOINT, ""

    for segment in parts:
        if segment in (".", ".."):
            raise JottacloudError("Folder path must not contain '.' or '..' segments")

    mountpoint = parts[0]
    subpath = "/".join(parts[1:])
    return mountpoint, subpath


def _scrub_text_secrets(text: str) -> str:
    """Scrub bearer tokens, JWTs, and signed upload URLs from free-form text."""
    scrubbed = _UPLOAD_URL_TOKEN_RE.sub(r"\1***REDACTED***", text)
    return _JWT_OR_BEARER_RE.sub("***REDACTED***", scrubbed)


def _redact_json_value(value: Any) -> Any:
    """Recursively redact sensitive keys and token patterns inside parsed JSON."""
    if isinstance(value, dict):
        return {
            k: (
                "***REDACTED***"
                if str(k).lower() in _SENSITIVE_JSON_KEYS
                else _redact_json_value(v)
            )
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_redact_json_value(item) for item in value]
    if isinstance(value, str):
        return _scrub_text_secrets(value)
    return value


def sanitize_error_text(body_text: str, *, max_length: int = _MAX_ERROR_SNIPPET) -> str:
    """Create a short, recursively redacted error summary safe for logs and UI state."""
    stripped = body_text.strip()
    if not stripped:
        return "empty response"

    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        snippet = _scrub_text_secrets(" ".join(stripped.split()))
        if len(snippet) > max_length:
            return f"{snippet[:max_length]}…"
        return snippet

    if isinstance(parsed, dict):
        parts: list[str] = []
        for key in ("error", "error_description", "message", "code", "state"):
            val = parsed.get(key)
            if isinstance(val, (str, int)) and str(val).strip():
                parts.append(f"{key}={_scrub_text_secrets(str(val))}")
        if parts:
            summary = ", ".join(parts)
            return (
                f"{summary[:max_length]}…"
                if len(summary) > max_length
                else summary
            )

        redacted = _redact_json_value(parsed)
        dumped = json.dumps(redacted)
        return (
            f"{dumped[:max_length]}…"
            if len(dumped) > max_length
            else dumped
        )

    return "unexpected error payload"


def _summarize_error_body(body_text: str) -> str:
    """Backward-compatible alias for sanitize_error_text."""
    return sanitize_error_text(body_text, max_length=_MAX_ERROR_SNIPPET)


async def _async_read_bounded_text(
    resp: aiohttp.ClientResponse,
    *,
    max_bytes: int = MAX_API_RESPONSE_BYTES,
) -> str:
    """Read an HTTP response body as UTF-8 text while enforcing a strict byte ceiling."""
    headers = getattr(resp, "headers", None)
    if headers is not None:
        raw_cl = headers.get("Content-Length")
        if raw_cl is not None:
            try:
                if int(raw_cl) > max_bytes:
                    raise JottacloudError(
                        f"Jottacloud response Content-Length exceeds {max_bytes} bytes"
                    )
            except ValueError:
                pass

    content = getattr(resp, "content", None)
    iter_chunked = getattr(content, "iter_chunked", None)
    if callable(iter_chunked):
        chunks: list[bytes] = []
        total = 0
        async for chunk in iter_chunked(65536):
            if not chunk:
                continue
            total += len(chunk)
            if total > max_bytes:
                raise JottacloudError(
                    f"Jottacloud response exceeded maximum allowed size ({max_bytes} bytes)"
                )
            chunks.append(chunk)
        return b"".join(chunks).decode("utf-8", errors="replace")

    text = await resp.text()
    if len(text.encode("utf-8", errors="ignore")) > max_bytes:
        raise JottacloudError(
            f"Jottacloud response exceeded maximum allowed size ({max_bytes} bytes)"
        )
    return text


def decode_personal_login_token(login_token_b64: str) -> LoginTokenPayload:
    """Decode a Jottacloud Personal Login Token (base64url JSON without padding)."""
    raw = login_token_b64.strip()
    if not raw:
        raise JottacloudAuthError("Personal login token is empty")

    # Jottacloud uses raw URL-safe base64 without '=' padding; pad safely
    padding = "=" * (-len(raw) % 4)
    try:
        decoded_bytes = base64.urlsafe_b64decode(raw + padding)
        data = json.loads(decoded_bytes.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as err:
        raise JottacloudAuthError("Invalid personal login token format") from err

    if not isinstance(data, dict):
        raise JottacloudAuthError("Personal login token payload is not a JSON object")

    username = data.get("username")
    auth_token = data.get("auth_token")
    well_known_link = data.get("well_known_link", "")
    realm = data.get("realm", "")

    if not username or not auth_token:
        raise JottacloudAuthError(
            "Personal login token is missing required fields (username / auth_token)"
        )

    return LoginTokenPayload(
        username=str(username),
        auth_token=str(auth_token),
        well_known_link=str(well_known_link),
        realm=str(realm),
    )


def _encode_url_segments(segments: list[str]) -> str:
    """URL-encode each validated path segment individually and join with '/'."""
    encoded: list[str] = []
    for seg in segments:
        if not seg:
            continue
        if seg in (".", "..") or "/" in seg or "\\" in seg:
            raise JottacloudError("Invalid path segment in JFS URL")
        encoded.append(quote(seg, safe=""))
    return "/".join(encoded)


def _is_truthy_flag(value: str | None) -> bool:
    """Interpret JFS XML flag attributes such as deleted='...'."""
    if value is None:
        return False
    stripped = value.strip().lower()
    return stripped not in ("", "0", "false", "no")


def parse_jfs_folder_xml(xml_text: str) -> list[JottaFile]:
    """Parse a JFS folder XML response safely and return active completed files."""
    if len(xml_text.encode("utf-8", errors="ignore")) > MAX_XML_BYTES:
        raise JottacloudError("Jottacloud folder XML exceeds maximum allowed size")

    try:
        root = ET.fromstring(xml_text)
    except Exception as err:  # defusedxml may raise DefusedXmlException or ParseError
        raise JottacloudError(f"Failed to parse Jottacloud XML response: {err}") from err

    file_elements = root.findall("./files/file")
    if not file_elements:
        # Fallback in case an endpoint returns <file> directly under root
        file_elements = root.findall("./file")

    files: list[JottaFile] = []
    for elem in file_elements:
        raw_name = elem.attrib.get("name")
        if not raw_name:
            continue
        try:
            name = validate_single_segment(raw_name, field_name="remote filename")
        except JottacloudError:
            _LOGGER.warning("Skipping remote Jottacloud entry with unsafe filename")
            continue

        if _is_truthy_flag(elem.attrib.get("deleted")):
            continue

        rev = elem.find("currentRevision")
        if rev is None:
            continue

        state = (rev.findtext("state") or "").strip().upper()
        if state != "COMPLETED":
            continue

        size_text = (rev.findtext("size") or "0").strip()
        try:
            size = max(0, int(size_text))
        except ValueError:
            size = 0

        files.append(
            JottaFile(
                name=name,
                size=size,
                md5=(rev.findtext("md5") or "").strip(),
                state=state,
                mime=(rev.findtext("mime") or "").strip(),
                created=(rev.findtext("created") or "").strip(),
                modified=(rev.findtext("modified") or "").strip(),
            )
        )

    return files


async def async_exchange_login_token(
    session: aiohttp.ClientSession,
    login_token_b64: str,
) -> tuple[TokenBundle, CustomerInfo]:
    """Exchange a Jottacloud Personal Login Token for OAuth2 tokens and customer info."""
    payload = decode_personal_login_token(login_token_b64)

    token_endpoint = DEFAULT_TOKEN_URL
    if payload.well_known_link:
        try:
            validated_wk_url = validate_jottacloud_url(
                payload.well_known_link,
                purpose="OIDC discovery",
            )
        except JottacloudError as err:
            raise JottacloudAuthError(str(err)) from err

        try:
            async with session.get(
                validated_wk_url,
                allow_redirects=False,
                timeout=_DEFAULT_TIMEOUT,
            ) as resp:
                if resp.status == 200:
                    wk_text = await _async_read_bounded_text(resp)
                    try:
                        wk_data = json.loads(wk_text)
                    except json.JSONDecodeError as err:
                        raise JottacloudError(
                            "Invalid JSON from OIDC discovery endpoint"
                        ) from err
                    if isinstance(wk_data, dict) and wk_data.get("token_endpoint"):
                        try:
                            token_endpoint = validate_jottacloud_url(
                                str(wk_data["token_endpoint"]),
                                purpose="OIDC token",
                            )
                        except JottacloudError as err:
                            raise JottacloudAuthError(str(err)) from err
                else:
                    _LOGGER.debug(
                        "OIDC well-known endpoint returned HTTP %s, falling back to default",
                        resp.status,
                    )
        except aiohttp.ClientError as err:
            raise JottacloudConnectionError(
                f"Failed to contact Jottacloud OIDC discovery endpoint: {err}"
            ) from err

    form_data = {
        "client_id": OAUTH_CLIENT_ID,
        "grant_type": "password",
        "username": payload.username,
        "password": payload.auth_token,
        "scope": OAUTH_SCOPE,
    }

    try:
        async with session.post(
            token_endpoint,
            data=form_data,
            allow_redirects=False,
            timeout=_DEFAULT_TIMEOUT,
        ) as resp:
            body_text = await _async_read_bounded_text(resp)
            if resp.status in (400, 401, 403):
                raise JottacloudAuthError(
                    f"Jottacloud rejected the personal login token "
                    f"(HTTP {resp.status}: {_summarize_error_body(body_text)})"
                )
            if resp.status != 200:
                raise JottacloudConnectionError(
                    f"Unexpected HTTP {resp.status} during Jottacloud token exchange "
                    f"({_summarize_error_body(body_text)})"
                )
            token_json = json.loads(body_text)
    except aiohttp.ClientError as err:
        raise JottacloudConnectionError(
            f"Network error during Jottacloud token exchange: {err}"
        ) from err
    except json.JSONDecodeError as err:
        raise JottacloudError("Invalid JSON response during token exchange") from err

    access_token = token_json.get("access_token")
    refresh_token = token_json.get("refresh_token")
    try:
        expires_in = float(token_json.get("expires_in", 3600))
    except (TypeError, ValueError):
        expires_in = 3600.0
    if not access_token or not refresh_token:
        raise JottacloudAuthError(
            "Token exchange response missing access_token or refresh_token"
        )

    tokens = TokenBundle(
        access_token=str(access_token),
        refresh_token=str(refresh_token),
        expires_at=time.time() + expires_in,
        token_endpoint=token_endpoint,
    )

    customer = await _async_fetch_customer_info(session, tokens.access_token)
    return tokens, customer


async def _async_fetch_customer_info(
    session: aiohttp.ClientSession,
    access_token: str,
) -> CustomerInfo:
    """Fetch internal JFS username and account metadata from /account/v1/customer."""
    url = f"{API_BASE_URL}/account/v1/customer"
    headers = {"Authorization": f"Bearer {access_token}"}
    try:
        async with session.get(
            url,
            headers=headers,
            allow_redirects=False,
            timeout=_DEFAULT_TIMEOUT,
        ) as resp:
            body_text = await _async_read_bounded_text(resp)
            if resp.status in (401, 403):
                raise JottacloudAuthError(
                    f"Unauthorized fetching Jottacloud customer info (HTTP {resp.status})"
                )
            if resp.status != 200:
                raise JottacloudConnectionError(
                    f"Failed to fetch Jottacloud customer info "
                    f"(HTTP {resp.status}: {_summarize_error_body(body_text)})"
                )
            data = json.loads(body_text)
    except aiohttp.ClientError as err:
        raise JottacloudConnectionError(
            f"Network error fetching Jottacloud customer info: {err}"
        ) from err
    except json.JSONDecodeError as err:
        raise JottacloudError(
            "Invalid JSON response from customer info endpoint"
        ) from err

    username = data.get("username")
    if not username:
        raise JottacloudError("Jottacloud customer info response missing username")

    clean_username = validate_single_segment(str(username), field_name="JFS username")
    return CustomerInfo(
        username=clean_username,
        email=str(data.get("email") or ""),
        name=str(data.get("name") or ""),
    )


class JottacloudClient:
    """Asynchronous Jottacloud API client with safe refresh-token rotation."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        *,
        jfs_username: str,
        tokens: TokenBundle,
        device: str = DEFAULT_DEVICE,
        folder_path: str = "Archive/HomeAssistant",
        hard_delete: bool = True,
        on_token_update: Callable[[TokenBundle], None] | None = None,
    ) -> None:
        """Initialize the Jottacloud API client."""
        self._session = session
        self._jfs_username = validate_single_segment(
            jfs_username, field_name="JFS username"
        )
        validated_endpoint = validate_jottacloud_url(
            tokens.token_endpoint or DEFAULT_TOKEN_URL,
            purpose="OIDC token",
        )
        self._tokens = TokenBundle(
            access_token=tokens.access_token,
            refresh_token=tokens.refresh_token,
            expires_at=tokens.expires_at,
            token_endpoint=validated_endpoint,
        )
        raw_device = device.strip() or DEFAULT_DEVICE
        self._device = validate_single_segment(raw_device, field_name="device")
        self._mountpoint, self._subpath = parse_folder_path(folder_path)
        self._hard_delete = hard_delete
        self._on_token_update = on_token_update
        self._token_lock = asyncio.Lock()
        self._folder_ensured = False

    @property
    def device(self) -> str:
        """Return configured Jottacloud device name."""
        return self._device

    @property
    def mountpoint(self) -> str:
        """Return configured Jottacloud mountpoint (e.g. Archive, Sync)."""
        return self._mountpoint

    @property
    def subpath(self) -> str:
        """Return configured subfolder path inside mountpoint."""
        return self._subpath

    @property
    def hard_delete(self) -> bool:
        """Return whether deletions permanently remove files."""
        return self._hard_delete

    @property
    def tokens(self) -> TokenBundle:
        """Return current OAuth token bundle."""
        return self._tokens

    def _folder_segments(self, filename: str | None = None) -> list[str]:
        """Build validated unescaped path segments inside the JFS namespace."""
        segments = [self._device, self._mountpoint]
        if self._subpath:
            segments.extend(seg for seg in self._subpath.split("/") if seg)
        if filename is not None:
            segments.append(validate_single_segment(filename, field_name="filename"))
        return segments

    def _jfs_url(
        self,
        filename: str | None = None,
        *,
        extra_segments: list[str] | None = None,
    ) -> str:
        """Build the full JFS URL for a folder or file."""
        if extra_segments is not None:
            segments = [self._jfs_username, *extra_segments]
        else:
            segments = [self._jfs_username, *self._folder_segments(filename)]
        return f"{JFS_BASE_URL}/{_encode_url_segments(segments)}"

    def _allocate_path(self, filename: str) -> str:
        """Build the unescaped allocate path (/jfs/<device>/<mountpoint>/.../<filename>)."""
        segments = self._folder_segments(filename)
        return "/jfs/" + "/".join(segments)

    async def _async_get_access_token(
        self,
        *,
        force_refresh: bool = False,
        failed_token: str | None = None,
    ) -> str:
        """Return a valid access token, refreshing with lock and token-rotation persistence."""
        now = time.time()
        if (
            not force_refresh
            and self._tokens.access_token
            and now < self._tokens.expires_at - TOKEN_REFRESH_MARGIN_SECONDS
        ):
            return self._tokens.access_token

        async with self._token_lock:
            now = time.time()
            # Double-check inside lock so concurrent callers do not rotate twice
            if (
                not force_refresh
                and self._tokens.access_token
                and now < self._tokens.expires_at - TOKEN_REFRESH_MARGIN_SECONDS
            ):
                return self._tokens.access_token

            if (
                force_refresh
                and failed_token is not None
                and self._tokens.access_token != failed_token
                and now < self._tokens.expires_at - TOKEN_REFRESH_MARGIN_SECONDS
            ):
                return self._tokens.access_token

            form_data = {
                "client_id": OAUTH_CLIENT_ID,
                "grant_type": "refresh_token",
                "refresh_token": self._tokens.refresh_token,
            }
            try:
                async with self._session.post(
                    self._tokens.token_endpoint,
                    data=form_data,
                    allow_redirects=False,
                    timeout=_DEFAULT_TIMEOUT,
                ) as resp:
                    body_text = await _async_read_bounded_text(resp)
                    if resp.status in (400, 401, 403):
                        raise JottacloudAuthError(
                            f"Jottacloud token refresh failed "
                            f"(HTTP {resp.status}: {_summarize_error_body(body_text)})"
                        )
                    if resp.status != 200:
                        raise JottacloudConnectionError(
                            f"Unexpected HTTP {resp.status} refreshing Jottacloud token "
                            f"({_summarize_error_body(body_text)})"
                        )
                    token_json = json.loads(body_text)
            except aiohttp.ClientError as err:
                raise JottacloudConnectionError(
                    f"Network error refreshing Jottacloud token: {err}"
                ) from err
            except json.JSONDecodeError as err:
                raise JottacloudError(
                    "Invalid JSON response during token refresh"
                ) from err

            new_access = token_json.get("access_token")
            new_refresh = token_json.get("refresh_token") or self._tokens.refresh_token
            try:
                expires_in = float(token_json.get("expires_in", 3600))
            except (TypeError, ValueError):
                expires_in = 3600.0
            if not new_access:
                raise JottacloudAuthError("Token refresh response missing access_token")

            self._tokens = TokenBundle(
                access_token=str(new_access),
                refresh_token=str(new_refresh),
                expires_at=time.time() + expires_in,
                token_endpoint=self._tokens.token_endpoint,
            )

            # Persist rotated refresh token BEFORE releasing lock
            if self._on_token_update is not None:
                self._on_token_update(self._tokens)

            return self._tokens.access_token

    async def _async_request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, str] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        timeout: aiohttp.ClientTimeout = _DEFAULT_TIMEOUT,
        max_bytes: int = MAX_API_RESPONSE_BYTES,
    ) -> tuple[int, str]:
        """Execute an authenticated HTTP request with one automatic retry on 401."""
        for attempt in range(2):
            token = await self._async_get_access_token()
            req_headers = {"Authorization": f"Bearer {token}"}
            if headers:
                req_headers.update(headers)

            try:
                async with self._session.request(
                    method,
                    url,
                    params=params,
                    json=json_body,
                    headers=req_headers,
                    allow_redirects=False,
                    timeout=timeout,
                ) as resp:
                    text = await _async_read_bounded_text(resp, max_bytes=max_bytes)
                    if resp.status == 401 and attempt == 0:
                        await self._async_get_access_token(
                            force_refresh=True,
                            failed_token=token,
                        )
                        continue
                    return resp.status, text
            except aiohttp.ClientError as err:
                raise JottacloudConnectionError(
                    f"Network error during {method} request to Jottacloud: {err}"
                ) from err

        raise JottacloudAuthError("Authentication failed after token refresh retry")

    async def async_validate_connection(self) -> CustomerInfo:
        """Verify credentials and refresh token if needed."""
        token = await self._async_get_access_token()
        try:
            return await _async_fetch_customer_info(self._session, token)
        except JottacloudAuthError:
            token = await self._async_get_access_token(
                force_refresh=True,
                failed_token=token,
            )
            return await _async_fetch_customer_info(self._session, token)

    async def async_ensure_folder(self, *, force: bool = False) -> None:
        """Ensure the configured backup folder exists (cached after first success)."""
        if self._folder_ensured and not force:
            return
        await self.async_ensure_folder_path(
            self._device, self._mountpoint, self._subpath
        )
        self._folder_ensured = True

    async def async_ensure_folder_path(
        self, device: str, mountpoint: str, subpath: str
    ) -> None:
        """Ensure a specific device/mountpoint/subpath folder exists on Jottacloud."""
        clean_device = validate_single_segment(
            device.strip() or DEFAULT_DEVICE, field_name="device"
        )
        clean_mountpoint = validate_single_segment(mountpoint, field_name="mountpoint")
        if not subpath:
            return

        prefix = [clean_device, clean_mountpoint]
        for segment in (seg for seg in subpath.split("/") if seg):
            clean_seg = validate_single_segment(segment, field_name="folder segment")
            prefix.append(clean_seg)
            url = self._jfs_url(extra_segments=prefix)
            status, body = await self._async_request(
                "POST", url, params={"mkDir": "true"}
            )
            if 200 <= status < 300:
                continue
            if status in (401, 403):
                raise JottacloudAuthError(
                    f"Unauthorized creating folder on Jottacloud (HTTP {status})"
                )
            raise JottacloudError(
                f"Failed to create Jottacloud folder '{'/'.join(prefix)}' "
                f"(HTTP {status}: {_summarize_error_body(body)})"
            )

    async def async_list_files(self) -> list[JottaFile]:
        """List all completed non-deleted files in the backup folder."""
        url = self._jfs_url()
        status, body = await self._async_request(
            "GET", url, max_bytes=MAX_XML_BYTES
        )
        if status == 404:
            self._folder_ensured = False
            return []
        if status in (401, 403):
            raise JottacloudAuthError(
                f"Unauthorized listing Jottacloud folder (HTTP {status})"
            )
        if status != 200:
            raise JottacloudError(
                f"Failed to list Jottacloud folder "
                f"(HTTP {status}: {_summarize_error_body(body)})"
            )
        return parse_jfs_folder_xml(body)

    async def async_upload_bytes(self, filename: str, data: bytes) -> None:
        """Upload an in-memory bytes payload (e.g. backup metadata JSON)."""

        async def _open_bytes_stream() -> AsyncIterator[bytes]:
            async def _gen() -> AsyncIterator[bytes]:
                if data:
                    yield data

            return _gen()

        await self.async_upload_stream(
            filename,
            open_stream=_open_bytes_stream,
            size=len(data),
            md5_hex=hashlib.md5(data).hexdigest(),
        )

    async def async_upload_stream(
        self,
        filename: str,
        *,
        open_stream: Callable[[], Coroutine[Any, Any, AsyncIterator[bytes]]],
        size: int | None = None,
        md5_hex: str | None = None,
        on_progress: Callable[..., None] | None = None,
    ) -> None:
        """Allocate and stream-upload a file to Jottacloud without buffering to RAM/disk."""
        clean_filename = validate_single_segment(filename, field_name="filename")

        if md5_hex is None or size is None:
            hasher = hashlib.md5()
            computed_size = 0
            stream = await open_stream()
            async for chunk in stream:
                hasher.update(chunk)
                computed_size += len(chunk)
            md5_hex = hasher.hexdigest()
            size = computed_size

        await self.async_ensure_folder()

        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        allocate_payload = {
            "bytes": size,
            "created": now_iso,
            "md5": md5_hex,
            "modified": now_iso,
            "path": self._allocate_path(clean_filename),
        }

        status, body = await self._async_request(
            "POST",
            f"{API_BASE_URL}/files/v1/allocate",
            json_body=allocate_payload,
        )
        if status == 404:
            # Folder may have been deleted externally; re-ensure once and retry allocate
            await self.async_ensure_folder(force=True)
            status, body = await self._async_request(
                "POST",
                f"{API_BASE_URL}/files/v1/allocate",
                json_body=allocate_payload,
            )

        if status in (401, 403):
            raise JottacloudAuthError(
                f"Unauthorized allocating upload on Jottacloud (HTTP {status})"
            )
        if not (200 <= status < 300):
            raise JottacloudError(
                f"Jottacloud file allocation failed for '{clean_filename}' "
                f"(HTTP {status}: {_summarize_error_body(body)})"
            )

        try:
            alloc = json.loads(body)
        except json.JSONDecodeError as err:
            raise JottacloudError(
                "Invalid JSON response from /files/v1/allocate"
            ) from err

        if not isinstance(alloc, dict):
            raise JottacloudError("Unexpected payload type from /files/v1/allocate")

        state = str(alloc.get("state", "")).upper()
        if state == "COMPLETED":
            if on_progress is not None:
                on_progress(bytes_uploaded=size)
            return

        raw_upload_url = alloc.get("upload_url")
        if not raw_upload_url:
            raise JottacloudError(
                f"Jottacloud allocate response missing upload_url (state={state})"
            )
        upload_url = validate_jottacloud_url(
            str(raw_upload_url),
            purpose="file upload",
        )

        try:
            resume_pos = int(alloc.get("resume_pos") or 0)
        except (TypeError, ValueError):
            resume_pos = 0
        if resume_pos < 0 or resume_pos > size:
            resume_pos = 0
        remaining_bytes = size - resume_pos

        if on_progress is not None and resume_pos > 0:
            on_progress(bytes_uploaded=resume_pos)

        async def _upload_body_generator() -> AsyncIterator[bytes]:
            skipped = 0
            uploaded = resume_pos
            stream = await open_stream()
            async for chunk in stream:
                if not chunk:
                    continue
                if skipped < resume_pos:
                    need_skip = resume_pos - skipped
                    if len(chunk) <= need_skip:
                        skipped += len(chunk)
                        continue
                    chunk = chunk[need_skip:]
                    skipped = resume_pos

                yield chunk
                uploaded += len(chunk)
                if on_progress is not None:
                    on_progress(bytes_uploaded=uploaded)

        for attempt in range(2):
            token = await self._async_get_access_token()
            headers: dict[str, str] = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/octet-stream",
                "Content-Length": str(remaining_bytes),
            }
            if resume_pos > 0 and size > 0:
                headers["Range"] = f"bytes={resume_pos}-{size - 1}"

            data_payload: bytes | AsyncIterator[bytes]
            if remaining_bytes == 0:
                data_payload = b""
            else:
                data_payload = _upload_body_generator()

            try:
                async with self._session.post(
                    upload_url,
                    data=data_payload,
                    headers=headers,
                    allow_redirects=False,
                    timeout=_STREAM_TIMEOUT,
                ) as resp:
                    resp_text = await _async_read_bounded_text(resp)
                    if resp.status == 401 and attempt == 0:
                        await self._async_get_access_token(
                            force_refresh=True,
                            failed_token=token,
                        )
                        continue
                    if resp.status in (401, 403):
                        raise JottacloudAuthError(
                            f"Unauthorized uploading '{clean_filename}' to Jottacloud "
                            f"(HTTP {resp.status})"
                        )
                    if not (200 <= resp.status < 300):
                        raise JottacloudError(
                            f"Jottacloud upload failed for '{clean_filename}' "
                            f"(HTTP {resp.status}: {_summarize_error_body(resp_text)})"
                        )
                    return
            except aiohttp.ClientError as err:
                raise JottacloudConnectionError(
                    f"Network error uploading '{clean_filename}' to Jottacloud: {err}"
                ) from err

    async def async_download_bytes(
        self,
        filename: str,
        *,
        max_bytes: int = MAX_METADATA_BYTES,
    ) -> bytes:
        """Download a bounded small file completely into bytes (e.g. metadata JSON)."""
        chunks: list[bytes] = []
        total = 0
        stream = await self.async_download_stream(filename)
        try:
            async for chunk in stream:
                total += len(chunk)
                if total > max_bytes:
                    raise JottacloudError(
                        f"File '{filename}' exceeds maximum allowed in-memory size "
                        f"({max_bytes} bytes)"
                    )
                chunks.append(chunk)
        finally:
            aclose = getattr(stream, "aclose", None)
            if callable(aclose):
                await aclose()
        return b"".join(chunks)

    async def async_download_stream(self, filename: str) -> AsyncIterator[bytes]:
        """Download a file as an asynchronous byte stream with validated redirect checks."""
        clean_filename = validate_single_segment(filename, field_name="filename")
        initial_url = self._jfs_url(clean_filename)
        initial_host = urlparse(initial_url).hostname
        resp: aiohttp.ClientResponse | None = None

        for attempt in range(2):
            token = await self._async_get_access_token()
            current_url = initial_url
            current_params: dict[str, str] | None = {"mode": "bin"}
            send_auth = True
            redirect_hops = 0

            while True:
                headers = {"Authorization": f"Bearer {token}"} if send_auth else {}
                try:
                    resp = await self._session.get(
                        current_url,
                        params=current_params,
                        headers=headers,
                        allow_redirects=False,
                        timeout=_STREAM_TIMEOUT,
                    )
                except aiohttp.ClientError as err:
                    raise JottacloudConnectionError(
                        f"Network error downloading '{clean_filename}' from Jottacloud: {err}"
                    ) from err

                if resp.status in (301, 302, 303, 307, 308):
                    resp_headers = getattr(resp, "headers", None) or {}
                    raw_location = resp_headers.get("Location")
                    resp.release()
                    resp = None
                    if not raw_location:
                        raise JottacloudError(
                            f"Redirect without Location header while downloading '{clean_filename}'"
                        )
                    redirect_hops += 1
                    if redirect_hops > MAX_DOWNLOAD_REDIRECTS:
                        raise JottacloudError(
                            f"Too many redirects while downloading '{clean_filename}'"
                        )
                    resolved_url = validate_jottacloud_url(
                        urljoin(current_url, str(raw_location)),
                        purpose="file download redirect",
                    )
                    current_url = resolved_url
                    current_params = None
                    send_auth = urlparse(resolved_url).hostname == initial_host
                    continue
                break

            if resp is not None and resp.status == 401 and attempt == 0:
                resp.release()
                resp = None
                await self._async_get_access_token(
                    force_refresh=True,
                    failed_token=token,
                )
                continue

            if resp is not None and resp.status == 404:
                resp.release()
                raise JottacloudNotFoundError(
                    f"File '{clean_filename}' not found on Jottacloud"
                )

            if resp is not None and resp.status in (401, 403):
                resp.release()
                raise JottacloudAuthError(
                    f"Unauthorized downloading '{clean_filename}' (HTTP {resp.status})"
                )

            if resp is not None and resp.status != 200:
                body = await _async_read_bounded_text(resp)
                resp.release()
                raise JottacloudError(
                    f"Failed to download '{clean_filename}' from Jottacloud "
                    f"(HTTP {resp.status}: {_summarize_error_body(body)})"
                )
            break

        if resp is None:
            raise JottacloudConnectionError(
                f"Failed to open download stream for '{clean_filename}'"
            )
        active_resp = resp

        async def _stream_generator() -> AsyncIterator[bytes]:
            try:
                async for chunk in active_resp.content.iter_chunked(CHUNK_SIZE):
                    if chunk:
                        yield chunk
            except aiohttp.ClientError as err:
                raise JottacloudConnectionError(
                    f"Stream interrupted while downloading '{clean_filename}': {err}"
                ) from err
            finally:
                active_resp.release()

        return _stream_generator()

    async def async_delete_file(self, filename: str) -> None:
        """Delete a file on Jottacloud (hard delete with rm=true or trash with dl=true)."""
        clean_filename = validate_single_segment(filename, field_name="filename")
        url = self._jfs_url(clean_filename)
        params = {"rm": "true"} if self._hard_delete else {"dl": "true"}
        status, body = await self._async_request("POST", url, params=params)
        if status == 404:
            raise JottacloudNotFoundError(
                f"File '{clean_filename}' not found on Jottacloud"
            )
        if status in (401, 403):
            raise JottacloudAuthError(
                f"Unauthorized deleting '{clean_filename}' on Jottacloud (HTTP {status})"
            )
        if not (200 <= status < 300):
            raise JottacloudError(
                f"Failed to delete '{clean_filename}' on Jottacloud "
                f"(HTTP {status}: {_summarize_error_body(body)})"
            )
