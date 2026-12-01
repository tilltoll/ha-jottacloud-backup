"""Config flow and options flow for the Jottacloud integration."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from . import JottacloudRuntimeData
from .api import (
    JottacloudAuthError,
    JottacloudClient,
    JottacloudConnectionError,
    JottacloudError,
    TokenBundle,
    async_exchange_login_token,
    parse_folder_path,
    validate_single_segment,
)
from .const import (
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
    DEFAULT_DEVICE,
    DEFAULT_FOLDER_PATH,
    DEFAULT_HARD_DELETE,
    DEFAULT_TOKEN_URL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def _validate_and_normalize_inputs(
    raw_folder: str, raw_device: str
) -> tuple[str | None, str | None, dict[str, str]]:
    """Validate folder path and device name, returning (folder_path, device, errors)."""
    errors: dict[str, str] = {}
    folder_path: str | None = None
    device: str | None = None

    if not raw_folder.strip().strip("/"):
        errors[CONF_FOLDER_PATH] = "invalid_folder_path"
    else:
        try:
            mountpoint, subpath = parse_folder_path(raw_folder)
            validate_single_segment(mountpoint, field_name="mountpoint")
            folder_path = f"{mountpoint}/{subpath}" if subpath else mountpoint
        except JottacloudError:
            errors[CONF_FOLDER_PATH] = "invalid_folder_path"

    candidate_device = raw_device.strip() or DEFAULT_DEVICE
    try:
        device = validate_single_segment(candidate_device, field_name="device")
    except JottacloudError:
        errors[CONF_DEVICE] = "invalid_device"

    return folder_path, device, errors


def _build_unique_id(jfs_username: str, device: str, folder_path: str) -> str:
    """Create a stable unique ID per Jottacloud account + target folder."""
    return f"{jfs_username}_{device}_{folder_path}".lower()


def _build_entry_title(account_label: str, folder_path: str) -> str:
    """Build a human-readable config entry title."""
    return f"Jottacloud ({account_label} – {folder_path})"


class JottacloudConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Jottacloud."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> JottacloudOptionsFlow:
        """Return the options flow handler."""
        return JottacloudOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial configuration step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            login_token = str(user_input.get(CONF_LOGIN_TOKEN, "")).strip()
            raw_folder = str(user_input.get(CONF_FOLDER_PATH, DEFAULT_FOLDER_PATH))
            raw_device = str(user_input.get(CONF_DEVICE, DEFAULT_DEVICE))
            hard_delete = bool(user_input.get(CONF_HARD_DELETE, DEFAULT_HARD_DELETE))

            folder_path, device, errors = _validate_and_normalize_inputs(
                raw_folder, raw_device
            )

            if not errors and folder_path is not None and device is not None:
                session = async_get_clientsession(self.hass)
                try:
                    tokens, customer = await async_exchange_login_token(
                        session, login_token
                    )
                    client = JottacloudClient(
                        session,
                        jfs_username=customer.username,
                        tokens=tokens,
                        device=device,
                        folder_path=folder_path,
                        hard_delete=hard_delete,
                    )
                    await client.async_ensure_folder()
                except JottacloudAuthError:
                    errors["base"] = "invalid_auth"
                except JottacloudConnectionError:
                    errors["base"] = "cannot_connect"
                except JottacloudError:
                    _LOGGER.exception("Failed to initialize Jottacloud target folder")
                    errors["base"] = "folder_error"
                except Exception:  # noqa: BLE001
                    _LOGGER.exception("Unexpected error during Jottacloud setup")
                    errors["base"] = "unknown"
                else:
                    unique_id = _build_unique_id(customer.username, device, folder_path)
                    await self.async_set_unique_id(unique_id)
                    self._abort_if_unique_id_configured()

                    account_label = (
                        customer.email or customer.name or customer.username
                    )
                    title = _build_entry_title(account_label, folder_path)

                    return self.async_create_entry(
                        title=title,
                        data={
                            CONF_JFS_USERNAME: customer.username,
                            CONF_ACCOUNT_EMAIL: customer.email,
                            CONF_ACCESS_TOKEN: client.tokens.access_token,
                            CONF_REFRESH_TOKEN: client.tokens.refresh_token,
                            CONF_TOKEN_EXPIRES_AT: client.tokens.expires_at,
                            CONF_TOKEN_ENDPOINT: client.tokens.token_endpoint,
                            CONF_DEVICE: device,
                            CONF_FOLDER_PATH: folder_path,
                            CONF_HARD_DELETE: hard_delete,
                        },
                    )

        defaults = user_input or {}
        schema = vol.Schema(
            {
                vol.Required(CONF_LOGIN_TOKEN): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
                vol.Required(
                    CONF_FOLDER_PATH,
                    default=defaults.get(CONF_FOLDER_PATH, DEFAULT_FOLDER_PATH),
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
                vol.Optional(
                    CONF_DEVICE,
                    default=defaults.get(CONF_DEVICE, DEFAULT_DEVICE),
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
                vol.Optional(
                    CONF_HARD_DELETE,
                    default=defaults.get(CONF_HARD_DELETE, DEFAULT_HARD_DELETE),
                ): BooleanSelector(),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
            description_placeholders={
                "token_url": "https://www.jottacloud.com/web/secure",
            },
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Handle re-authentication when the Jottacloud token was revoked or expired."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Prompt user for a fresh Personal Login Token."""
        errors: dict[str, str] = {}
        reauth_entry = self._get_reauth_entry()

        if user_input is not None:
            login_token = str(user_input.get(CONF_LOGIN_TOKEN, "")).strip()
            session = async_get_clientsession(self.hass)
            try:
                tokens, customer = await async_exchange_login_token(
                    session, login_token
                )
            except JottacloudAuthError:
                errors["base"] = "invalid_auth"
            except JottacloudConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error during Jottacloud reauth")
                errors["base"] = "unknown"
            else:
                expected_username = reauth_entry.data.get(CONF_JFS_USERNAME)
                if expected_username and customer.username != expected_username:
                    errors["base"] = "wrong_account"
                else:
                    return self.async_update_reload_and_abort(
                        reauth_entry,
                        data_updates={
                            CONF_JFS_USERNAME: customer.username,
                            CONF_ACCOUNT_EMAIL: customer.email,
                            CONF_ACCESS_TOKEN: tokens.access_token,
                            CONF_REFRESH_TOKEN: tokens.refresh_token,
                            CONF_TOKEN_EXPIRES_AT: tokens.expires_at,
                            CONF_TOKEN_ENDPOINT: tokens.token_endpoint,
                        },
                    )

        schema = vol.Schema(
            {
                vol.Required(CONF_LOGIN_TOKEN): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=schema,
            errors=errors,
            description_placeholders={
                "account": reauth_entry.data.get(
                    CONF_ACCOUNT_EMAIL,
                    reauth_entry.data.get(CONF_JFS_USERNAME, ""),
                ),
                "token_url": "https://www.jottacloud.com/web/secure",
            },
        )


class JottacloudOptionsFlow(OptionsFlow):
    """Handle options flow for Jottacloud."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage Jottacloud backup options."""
        errors: dict[str, str] = {}

        current_folder = str(
            self.config_entry.options.get(
                CONF_FOLDER_PATH,
                self.config_entry.data.get(CONF_FOLDER_PATH, DEFAULT_FOLDER_PATH),
            )
        )
        current_device = str(
            self.config_entry.options.get(
                CONF_DEVICE,
                self.config_entry.data.get(CONF_DEVICE, DEFAULT_DEVICE),
            )
        )
        current_hard_delete = bool(
            self.config_entry.options.get(
                CONF_HARD_DELETE,
                self.config_entry.data.get(CONF_HARD_DELETE, DEFAULT_HARD_DELETE),
            )
        )

        if user_input is not None:
            raw_folder = str(user_input.get(CONF_FOLDER_PATH, current_folder))
            raw_device = str(user_input.get(CONF_DEVICE, current_device))
            hard_delete = bool(user_input.get(CONF_HARD_DELETE, current_hard_delete))

            folder_path, device, errors = _validate_and_normalize_inputs(
                raw_folder, raw_device
            )

            if not errors and folder_path is not None and device is not None:
                mountpoint, subpath = parse_folder_path(folder_path)
                runtime = getattr(self.config_entry, "runtime_data", None)
                if isinstance(runtime, JottacloudRuntimeData):
                    client = runtime.client
                elif isinstance(runtime, JottacloudClient):
                    client = runtime
                else:
                    session = async_get_clientsession(self.hass)
                    tokens = TokenBundle(
                        access_token=str(
                            self.config_entry.data.get(CONF_ACCESS_TOKEN, "")
                        ),
                        refresh_token=str(
                            self.config_entry.data.get(CONF_REFRESH_TOKEN, "")
                        ),
                        expires_at=float(
                            self.config_entry.data.get(CONF_TOKEN_EXPIRES_AT, 0.0)
                        ),
                        token_endpoint=str(
                            self.config_entry.data.get(
                                CONF_TOKEN_ENDPOINT, DEFAULT_TOKEN_URL
                            )
                        ),
                    )

                    def _persist_tokens(new_tokens: TokenBundle) -> None:
                        self.hass.config_entries.async_update_entry(
                            self.config_entry,
                            data={
                                **self.config_entry.data,
                                CONF_ACCESS_TOKEN: new_tokens.access_token,
                                CONF_REFRESH_TOKEN: new_tokens.refresh_token,
                                CONF_TOKEN_EXPIRES_AT: new_tokens.expires_at,
                                CONF_TOKEN_ENDPOINT: new_tokens.token_endpoint,
                            },
                        )

                    client = JottacloudClient(
                        session,
                        jfs_username=str(self.config_entry.data[CONF_JFS_USERNAME]),
                        tokens=tokens,
                        device=device,
                        folder_path=folder_path,
                        hard_delete=hard_delete,
                        on_token_update=_persist_tokens,
                    )

                try:
                    await client.async_ensure_folder_path(device, mountpoint, subpath)
                except JottacloudAuthError:
                    self.config_entry.async_start_reauth(self.hass)
                    errors["base"] = "invalid_auth"
                except JottacloudConnectionError:
                    errors["base"] = "cannot_connect"
                except JottacloudError:
                    errors["base"] = "folder_error"
                else:
                    account_label = str(
                        self.config_entry.data.get(CONF_ACCOUNT_EMAIL)
                        or self.config_entry.data.get(CONF_JFS_USERNAME, "")
                    )
                    if account_label:
                        new_title = _build_entry_title(account_label, folder_path)
                        if new_title != self.config_entry.title:
                            self.hass.config_entries.async_update_entry(
                                self.config_entry,
                                title=new_title,
                            )

                    return self.async_create_entry(
                        data={
                            CONF_FOLDER_PATH: folder_path,
                            CONF_DEVICE: device,
                            CONF_HARD_DELETE: hard_delete,
                        }
                    )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_FOLDER_PATH,
                    default=current_folder,
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
                vol.Optional(
                    CONF_DEVICE,
                    default=current_device,
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
                vol.Optional(
                    CONF_HARD_DELETE,
                    default=current_hard_delete,
                ): BooleanSelector(),
            }
        )

        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            errors=errors,
        )
