<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/jottacloud/brand/dark_logo@2x.png">
    <source media="(prefers-color-scheme: light)" srcset="custom_components/jottacloud/brand/logo@2x.png">
    <img alt="Jottacloud Backup for Home Assistant" src="custom_components/jottacloud/brand/logo@2x.png" width="420">
  </picture>
</p>

# Jottacloud Backup for Home Assistant

🇬🇧 **English** | 🇩🇪 **[Deutsch](README.de.md)** | 🇪🇸 **[Español](README.es.md)** | 🇫🇷 **[Français](README.fr.md)** | 🇮🇹 **[Italiano](README.it.md)** | 🇳🇴 **[Norsk](README.nb.md)** | 🇵🇱 **[Polski](README.pl.md)** | 🇸🇪 **[Svenska](README.sv.md)** | 🇫🇮 **[Suomi](README.fi.md)**

[![HACS Custom](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/tilltoll/ha-jottacloud-backup)](https://github.com/tilltoll/ha-jottacloud-backup/releases)
[![Validate](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml/badge.svg)](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

A custom Home Assistant integration (HACS-compatible) that adds **Jottacloud** as a native backup storage location (`BackupAgent`) directly in **Settings → System → Backups**.

---

## Features

- **Native Home Assistant Backup Location**: Integrates directly with Home Assistant's built-in backup system (HA `2025.1+`) — supports scheduled backups, retention policies, encryption, upload progress, download/restore, and deletion.
- **Modern OAuth2 / OIDC Authentication**: Uses Jottacloud's **Personal Login Token** (same flow as `jotta-cli` and `rclone`) with automatic **Refresh Token Rotation** and built-in Home Assistant re-authentication if a session is revoked.
- **Memory-Efficient Streaming**: Streams large `.tar` archives directly to Jottacloud without buffering into RAM or temporary disk storage, including MD5 pre-allocation, server-side deduplication, and resumable uploads.
- **Zero External Dependencies**: Uses only Home Assistant's built-in `aiohttp` session and the Python standard library.
- **Configurable Target Path & Retention Behavior**: Defaults to `Archive/HomeAssistant` (device `Jotta`), freely configurable during setup or in the integration options, with selectable permanent deletion (`rm=true`) or Jottacloud trash (`dl=true`).
- **Multilingual UI**: Available in **English**, **German**, **Spanish**, **French**, **Italian**, **Norwegian**, **Polish**, **Swedish**, and **Finnish** (`en`, `de`, `es`, `fr`, `it`, `nb`, `pl`, `sv`, `fi`) — community translations are welcome!

---

## Quick Installation

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Click the **Open in HACS** button above (or add `https://github.com/tilltoll/ha-jottacloud-backup` manually under **HACS → Custom repositories** as category **Integration**).
2. Download **Jottacloud Backup** and restart Home Assistant.
3. Generate a **Personal Login Token** at **https://www.jottacloud.com/web/secure**.
4. Go to **Settings → Devices & Services → Add Integration → Jottacloud** and paste your token.
5. Enable the new Jottacloud location under **Settings → System → Backups → Backup settings**.

📖 For detailed step-by-step instructions, manual installation, multi-instance tips, and troubleshooting, see the **[Full Installation & Setup Guide (English)](docs/INSTALLATION.md)** (or **[Deutsche Installationsanleitung](docs/INSTALLATION.de.md)**).

---

## Important Note on Refresh Token Rotation

Jottacloud enforces strict **Refresh Token Rotation** with reuse detection.

- Always generate a **dedicated Personal Login Token** for each Home Assistant instance.
- Never share the same OAuth session/token between multiple Home Assistant instances or tools like `rclone`.
- If you back up multiple Home Assistant instances to the same Jottacloud account, use separate subfolders (for example `Archive/HomeAssistant/Home` and `Archive/HomeAssistant/Cabin`).

---

## Configuration Options

| Option | Default | Description |
| :--- | :--- | :--- |
| **Personal Login Token** | *(required)* | Single-use token from `https://www.jottacloud.com/web/secure`. Exchanged once for OAuth tokens and never stored. |
| **Backup folder path** | `Archive/HomeAssistant` | Mountpoint and subfolder on Jottacloud (e.g. `Archive/HomeAssistant` or `Sync/HomeAssistant`). |
| **Jottacloud device** | `Jotta` | Jottacloud device namespace (keep `Jotta` unless targeting a custom backup device). |
| **Permanently delete old backups** | `true` | When enabled, deleted backups are permanently removed (`rm=true`). When disabled, they are moved to Jottacloud's trash (`dl=true`). |

---

## Contributing & Translations

Contributions and additional UI translations are very welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for instructions on adding new languages or running the unit test suite:

```bash
python3 -m unittest discover -s tests -v
```

---

## License

This project is licensed under the [Apache License 2.0](LICENSE).
