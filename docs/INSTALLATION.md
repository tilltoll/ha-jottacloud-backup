# Installation & Setup Guide (English)

🇬🇧 **English** | 🇩🇪 **[Deutsch](INSTALLATION.de.md)** | 🇪🇸 **[Español](INSTALLATION.es.md)** | 🇫🇷 **[Français](INSTALLATION.fr.md)** | 🇮🇹 **[Italiano](INSTALLATION.it.md)** | 🇳🇴 **[Norsk](INSTALLATION.nb.md)** | 🇵🇱 **[Polski](INSTALLATION.pl.md)** | 🇸🇪 **[Svenska](INSTALLATION.sv.md)** | 🇫🇮 **[Suomi](INSTALLATION.fi.md)** | 🏠 **[Back to README](../README.md)**

This guide walks you step by step through installing, configuring, and verifying the **Jottacloud Backup** integration in Home Assistant.

---

## Prerequisites

- **Home Assistant `2025.1.0` or newer** (with the native Backup system enabled).
- An active **Jottacloud** account (`https://www.jottacloud.com`).
- Optional (recommended): **HACS** (Home Assistant Community Store) installed in your Home Assistant instance.

---

## Step 1: Install the Integration

### Option A: Install via HACS (Recommended)

#### One-Click Link
Click the badge below to open the repository directly in HACS:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

#### Manual HACS Custom Repository
1. Open **HACS** in your Home Assistant sidebar.
2. Click the three-dot menu (`⋮`) in the top right corner and select **Custom repositories**.
3. Enter the repository URL:
   ```text
   https://github.com/tilltoll/ha-jottacloud-backup
   ```
4. Select **Integration** as the category and click **Add**.
5. Search for **Jottacloud Backup** in HACS, open it, and click **Download**.
6. **Restart Home Assistant** (`Settings → System → Restart`).

---

### Option B: Manual Installation (Without HACS)

1. Download the latest release archive from the [GitHub Releases page](https://github.com/tilltoll/ha-jottacloud-backup/releases) (or clone the repository).
2. Copy the `custom_components/jottacloud` folder into your Home Assistant `config/custom_components/` directory so the structure looks like this:
   ```text
   <HA-config>/
   └── custom_components/
       └── jottacloud/
           ├── __init__.py
           ├── api.py
           ├── backup.py
           ├── config_flow.py
           ├── const.py
           ├── manifest.json
           ├── strings.json
           └── translations/
               ├── de.json
               └── en.json
   ```
3. **Restart Home Assistant**.

---

## Step 2: Generate a Jottacloud Personal Login Token

1. Log in to your Jottacloud account in a web browser and open the security page:
   **https://www.jottacloud.com/web/secure**
2. Locate the **Personal Login Token** section.
3. Click **Generate** to create a new token.
4. Copy the complete token string to your clipboard.

> **Security & Multi-Instance Note:**  
> The Personal Login Token is used once to obtain OAuth2 `access_token` and `refresh_token` credentials and is **not** stored by Home Assistant. Because Jottacloud rotates refresh tokens on every refresh, always generate a **separate** Personal Login Token for each Home Assistant instance.

---

## Step 3: Add the Integration in Home Assistant

1. Go to **Settings → Devices & Services**.
2. Click **+ Add Integration** in the bottom right.
3. Search for **Jottacloud** and select it.
4. Fill out the configuration form:
   - **Personal Login Token**: Paste the token generated in Step 2.
   - **Backup folder path**: Target mountpoint and subfolder in Jottacloud (default: `Archive/HomeAssistant`).
     - Examples: `Archive/HomeAssistant`, `Archive/HomeAssistant/MainHouse`, `Sync/HomeAssistant`.
     - Missing subfolders are created automatically.
   - **Jottacloud device**: Keep the default `Jotta` unless you explicitly want to store files under a different Jottacloud device.
   - **Permanently delete old backups**:
     - **Enabled (recommended)**: Old backups removed by retention policies are deleted immediately (`rm=true`), freeing Jottacloud storage right away.
     - **Disabled**: Deleted backups are moved to Jottacloud's trash (`dl=true`), where Jottacloud retains them for 30 days.
5. Click **Submit**.

Home Assistant validates the token, fetches your internal Jottacloud account identifier, ensures the target folder exists, and registers the Jottacloud Backup Agent.

---

## Step 4: Activate Jottacloud as a Backup Location

1. Open **Settings → System → Backups**.
2. Open **Backup settings** (or **Configure automatic backups**).
3. Under **Locations**, toggle **on** your newly created **Jottacloud (…)** entry.
4. Configure your desired backup schedule, retention count, and encryption key.
5. Run a manual backup (**Backup now**) to test the upload.

### Verifying the Upload
Open Jottacloud in your browser and navigate to your configured folder (e.g. `Archive → HomeAssistant`). For each Home Assistant backup you will see two files:
- `<backup_name>.tar` — the encrypted Home Assistant backup archive
- `<backup_name>.metadata.json` — the Home Assistant backup metadata sidecar

---

## Changing Options Later

To change the target folder, device, or deletion mode later:
1. Go to **Settings → Devices & Services → Jottacloud**.
2. Click **Configure** on your entry.
3. Update the settings and click **Submit**.

*(Note: Changing the folder path only affects future uploads and listings; existing backups in the old folder are not moved automatically.)*

---

## Re-Authentication

If your Jottacloud session is ever revoked or expires (for example, after revoking sessions in Jottacloud Account Security):
1. Home Assistant will display a **Reconfiguration required** prompt on the Jottacloud integration card.
2. Generate a fresh Personal Login Token at **https://www.jottacloud.com/web/secure**.
3. Click **Reconfigure**, paste the new token, and submit — your backup settings and existing remote backups remain untouched.

---

## Troubleshooting & Debug Logging

| Symptom | Likely Cause & Fix |
| :--- | :--- |
| **Invalid or expired Personal Login Token** | Make sure you copied the full token string without extra spaces, and that the single-use token has not already been used by another client. Generate a fresh token and try again. |
| **Session expires repeatedly (`invalid_grant`)** | Another client or HA instance is sharing the same OAuth session. Generate a separate Personal Login Token per instance. |
| **Could not access or create folder** | Verify the first path segment is a valid Jottacloud mountpoint (such as `Archive` or `Sync`) under the configured device (`Jotta`). |

To enable verbose debug logs for troubleshooting or bug reports, add the following to `configuration.yaml` and restart Home Assistant:

```yaml
logger:
  default: info
  logs:
    custom_components.jottacloud: debug
```
