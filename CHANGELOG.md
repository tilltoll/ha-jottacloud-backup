# Changelog

All notable changes to **Jottacloud Backup for Home Assistant** will be documented in this file.

## [1.5.0] - 2026-12-18

### Security / Privacy
- Use neutral config entry titles (`Jottacloud (<folder_path>)`, or `Jottacloud (<device>/<folder_path>)` for custom devices) instead of including the Jottacloud account email address or personal name, keeping account PII out of Home Assistant device and entity names (readable by non-admin users). The account email continues to be shown only inside the admin re-authentication dialog.

### Changed
- Raise minimum supported Home Assistant version in `hacs.json` and documentation from `2025.1.0` to `2025.4.0` to match the required Backup Agent and ConfigEntry APIs (`async_on_state_change`, `async_loaded_entries`, and `BackupNotFound`).

## [1.4.1] - 2026-12-17

### Security
- Enforce `allow_redirects=False` on all API/JFS calls and validate download redirect `Location` targets against trusted Jottacloud domains while stripping cross-host `Authorization` headers (`VULN-01`).
- Enforce bounded streaming byte limits (`_async_read_bounded_text`) on all JSON, OIDC, XML, and error responses before decoding into memory (`VULN-02`).
- Make JSON secret redaction recursive, scrub JWT/Bearer/upload-URL tokens from plain-text errors, and omit account email addresses from global persistent notifications (`VULN-04`).
- Validate `backup_id` format and prevent duplicate `backup_id` collisions across remote `.metadata.json` files (`VULN-05`).
- Reject all non-printable Unicode/ASCII characters (`DEL` / C1 control characters) in path and segment validators (`VULN-06`).
- Declare least-privilege `permissions: contents: read` and `persist-credentials: false` in the GitHub Actions workflow template (`VULN-03`).

## [1.4.0] - 2026-12-04

### Added
- Added **Italian** (`it`), **Swedish** (`sv`), **Norwegian Bokmål** (`nb`), and **Finnish** (`fi`) Home Assistant UI translations (`custom_components/jottacloud/translations/{it,sv,nb,fi}.json`).
- Added localized READMEs (`README.{it,sv,nb,fi}.md`) and installation guides (`docs/INSTALLATION.{it,sv,nb,fi}.md`), bringing total language coverage to 9 languages.

## [1.3.1] - 2026-12-04

### Fixed
- Remove single quotes around `{path}` placeholder in `verify_folder_failed` translation strings to satisfy Hassfest translation validation.

## [1.3.0] - 2026-12-04

### Added
- Add diagnostic **Verify configuration** button entity (`button.py`, `icons.json`) that actively verifies Jottacloud OAuth authentication, target folder write access (`mkDir` uncached), and JFS directory listing, with live status attributes, translated error toasts across all 5 languages (`en`, `de`, `es`, `fr`, `pl`), and a confirmation notification.

## [1.2.1] - 2026-12-01

### Changed
- Enable automated HACS, Hassfest, and unit-test GitHub Actions validation workflow and prepare HACS Default Store submission.

## [1.2.0] - 2026-12-01

### Added
- Added **Spanish** (`es`), **French** (`fr`), and **Polish** (`pl`) Home Assistant UI translations (`custom_components/jottacloud/translations/{es,fr,pl}.json`).
- Added localized READMEs (`README.es.md`, `README.fr.md`, `README.pl.md`) and installation guides (`docs/INSTALLATION.es.md`, `docs/INSTALLATION.fr.md`, `docs/INSTALLATION.pl.md`) with cross-language switcher bars.

## [1.1.0] - 2026-12-01

### Security
- Enforce strict HTTPS and Jottacloud domain allowlist (`*.jottacloud.com`, `*.jotta.cloud`, no raw IPs, no redirects) for OIDC discovery, token endpoints, and upload URLs.
- Reject path traversal segments (`.`, `..`), slashes in device/filenames, and control characters across JFS and allocation paths.
- Use `defusedxml` for parsing Jottacloud XML directory responses and enforce maximum XML and `.metadata.json` payload sizes (`1 MiB` metadata cap).
- Sanitize and redact HTTP error responses (`upload_url`, `upload_id`, OAuth tokens) before logging or raising exceptions.
- Add `diagnostics.py` with `async_redact_data` for safe troubleshooting dumps.

### Performance
- Persist metadata and backup ID caches on `entry.runtime_data` (`JottacloudRuntimeData`) across `async_get_backup_agents` invocations.
- Download uncached `.metadata.json` files concurrently (`asyncio.Semaphore(5)`).
- Cache folder existence checks (`_folder_ensured`) per client session to eliminate redundant `mkDir` round-trips on every upload (with automatic 404 recovery).
- Increase streaming `CHUNK_SIZE` to `256 KiB` and proactive `TOKEN_REFRESH_MARGIN_SECONDS` to `300 s`.

### Fixed & Improved
- Update config entry title automatically when changing `folder_path` in the Options Flow and trigger Home Assistant re-authentication if options validation encounters an expired session.
- Remove duplicate backup listener callback on entry unload and replace production `assert` with explicit exception handling.
- Expand unit test suite to cover security validations, cache persistence, `config_flow.py`, and `diagnostics.py`.

## [1.0.2] - 2026-11-29

### Added
- Custom integration brand assets in `custom_components/jottacloud/brand/` (`icon.png`, `icon@2x.png`, `logo.png`, `logo@2x.png`, `dark_logo.png`, `dark_logo@2x.png`) natively supported by Home Assistant `2026.3+`.
- Light/dark-aware logo header in `README.md` and `README.de.md`.

## [1.0.1] - 2026-11-29

### Fixed
- Accept HTTP `202 Accepted` (and all `2xx` responses) from Jottacloud's `/files/v1/allocate`, upload, folder creation, and delete endpoints so backup uploads proceed cleanly.

## [1.0.0] - 2026-11-29

### Added
- Native Home Assistant `BackupAgent` integration (`custom_components/jottacloud`) supporting upload, download, list, get, and delete directly in **Settings → System → Backups**.
- Modern Jottacloud OAuth2 / OIDC authentication via **Personal Login Token** with concurrency-safe **Refresh Token Rotation** and automatic Home Assistant re-authentication flow.
- Memory-efficient streaming upload via `/files/v1/allocate` with MD5 pre-pass, server-side deduplication support, resumable uploads, and upload progress reporting.
- Configurable target folder path (default `Archive/HomeAssistant`), device (`Jotta`), and hard-delete vs. trash deletion mode via Config Flow and Options Flow.
- Full **English** and **German** UI translations (`en`, `de`) and bilingual documentation (`README.md`, `README.de.md`, `docs/INSTALLATION.md`, `docs/INSTALLATION.de.md`).
- HACS metadata (`hacs.json`), GitHub Actions CI workflows (unit tests, HACS validation, Hassfest), and unit test suite.
