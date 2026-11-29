# Changelog

All notable changes to **Jottacloud Backup for Home Assistant** will be documented in this file.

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
