"""Constants for the Jottacloud integration."""

from __future__ import annotations

from collections.abc import Callable
from typing import Final

from homeassistant.util.hass_dict import HassKey

DOMAIN: Final = "jottacloud"

# Jottacloud API endpoints & trusted host suffixes
API_BASE_URL: Final = "https://api.jottacloud.com"
JFS_BASE_URL: Final = "https://jfs.jottacloud.com/jfs"
DEFAULT_TOKEN_URL: Final = (
    "https://id.jottacloud.com/auth/realms/jottacloud/protocol/openid-connect/token"
)
ALLOWED_URL_HOST_SUFFIXES: Final[tuple[str, ...]] = (
    "jottacloud.com",
    "jotta.cloud",
)
OAUTH_CLIENT_ID: Final = "jottacli"
OAUTH_SCOPE: Final = "openid offline_access"

# Configuration keys
CONF_LOGIN_TOKEN: Final = "login_token"
CONF_ACCESS_TOKEN: Final = "access_token"
CONF_REFRESH_TOKEN: Final = "refresh_token"
CONF_TOKEN_EXPIRES_AT: Final = "token_expires_at"
CONF_TOKEN_ENDPOINT: Final = "token_endpoint"
CONF_JFS_USERNAME: Final = "jfs_username"
CONF_ACCOUNT_EMAIL: Final = "account_email"
CONF_DEVICE: Final = "device"
CONF_FOLDER_PATH: Final = "folder_path"
CONF_HARD_DELETE: Final = "hard_delete"

# Defaults
DEFAULT_DEVICE: Final = "Jotta"
DEFAULT_MOUNTPOINT: Final = "Archive"
DEFAULT_FOLDER_PATH: Final = "Archive/HomeAssistant"
DEFAULT_HARD_DELETE: Final = True

# Streaming, concurrency & safety limits
CHUNK_SIZE: Final = 256 * 1024  # 256 KiB
TOKEN_REFRESH_MARGIN_SECONDS: Final = 300  # 5 minutes
METADATA_DOWNLOAD_CONCURRENCY: Final = 5
MAX_METADATA_BYTES: Final = 1024 * 1024  # 1 MiB cap for .metadata.json
MAX_XML_BYTES: Final = 10 * 1024 * 1024  # 10 MiB cap for folder XML
MAX_API_RESPONSE_BYTES: Final = 256 * 1024  # 256 KiB cap for JSON/error responses
MAX_DOWNLOAD_REDIRECTS: Final = 3

# Backup agent listener registry key
DATA_BACKUP_AGENT_LISTENERS: HassKey[list[Callable[[], None]]] = HassKey(
    f"{DOMAIN}.backup_agent_listeners"
)
