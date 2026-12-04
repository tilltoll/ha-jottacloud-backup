<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/jottacloud/brand/dark_logo@2x.png">
    <source media="(prefers-color-scheme: light)" srcset="custom_components/jottacloud/brand/logo@2x.png">
    <img alt="Jottacloud Backup für Home Assistant" src="custom_components/jottacloud/brand/logo@2x.png" width="420">
  </picture>
</p>

# Jottacloud Backup für Home Assistant

🇬🇧 **[English](README.md)** | 🇩🇪 **Deutsch** | 🇪🇸 **[Español](README.es.md)** | 🇫🇷 **[Français](README.fr.md)** | 🇮🇹 **[Italiano](README.it.md)** | 🇳🇴 **[Norsk](README.nb.md)** | 🇵🇱 **[Polski](README.pl.md)** | 🇸🇪 **[Svenska](README.sv.md)** | 🇫🇮 **[Suomi](README.fi.md)**

[![HACS Custom](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/tilltoll/ha-jottacloud-backup)](https://github.com/tilltoll/ha-jottacloud-backup/releases)
[![Validate](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml/badge.svg)](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

Eine benutzerdefinierte Home-Assistant-Integration (HACS-kompatibel), die **Jottacloud** als natives Backup-Ziel (`BackupAgent`) direkt in **Einstellungen → System → Backups** einbindet.

---

## Funktionen

- **Natives Home Assistant Backup-Ziel**: Direkte Einbindung in das native Backup-System von Home Assistant (ab `2025.1`) – unterstützt Zeitpläne, Aufbewahrungsrichtlinien (Retention), Verschlüsselung, Upload-Fortschritt, Wiederherstellung (Download) und Löschen.
- **Moderne OAuth2 / OIDC-Authentifizierung**: Anmeldung über ein **Personal Login Token** (wie bei `jotta-cli` und `rclone`) inkl. automatischer **Refresh-Token-Rotation** und integriertem Reauth-Flow in Home Assistant bei abgelaufener Sitzung.
- **Speicherschonendes Streaming**: Große `.tar`-Backups werden direkt zu Jottacloud gestreamt, ohne sie im RAM oder temporär auf der Festplatte zwischenzuspeichern – inklusive MD5-Vorprüfung, serverseitiger Deduplizierung und Fortsetzen unterbrochener Uploads.
- **Keine externen Abhängigkeiten**: Nutzt ausschließlich Home Assistants `aiohttp`-Session und die Python-Standardbibliothek.
- **Frei konfigurierbarer Zielordner & Löschverhalten**: Standardmäßig `Archive/HomeAssistant` (Gerät `Jotta`), im Einrichtungs- oder Optionsdialog jederzeit anpassbar – wahlweise mit dauerhaftem Löschen (`rm=true`) oder Verschieben in den Jottacloud-Papierkorb (`dl=true`).
- **Mehrsprachige Oberfläche**: Verfügbar in 9 Sprachen (**Deutsch**, **Englisch**, **Spanisch**, **Französisch**, **Italienisch**, **Norwegisch**, **Polnisch**, **Schwedisch** und **Finnisch**: `de`, `en`, `es`, `fr`, `it`, `nb`, `pl`, `sv`, `fi`) – weitere Sprachen lassen sich einfach ergänzen!

---

## Schnellinstallation

[![In Home Assistant über HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Klicke oben auf **In HACS öffnen** (oder füge `https://github.com/tilltoll/ha-jottacloud-backup` manuell unter **HACS → Benutzerdefinierte Repositories** mit der Kategorie **Integration** hinzu).
2. Lade **Jottacloud Backup** herunter und starte Home Assistant neu.
3. Erstelle ein **Personal Login Token** unter **https://www.jottacloud.com/web/secure**.
4. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → Jottacloud** und füge dein Token ein.
5. Aktiviere den neuen Jottacloud-Speicherort unter **Einstellungen → System → Backups → Backup-Einstellungen**.

📖 Eine ausführliche Schritt-für-Schritt-Anleitung (inkl. manueller Installation, Multi-Instanz-Betrieb und Fehlerbehebung) findest du im **[Ausführlichen Installations-Guide (Deutsch)](docs/INSTALLATION.de.md)** (oder **[English Installation Guide](docs/INSTALLATION.md)**).

---

## Wichtiger Hinweis zur Refresh-Token-Rotation

Jottacloud setzt eine strikte **Refresh-Token-Rotation** mit automatischer Wiederverwendungs-Erkennung ein.

- Erstelle für **jede** Home-Assistant-Instanz ein **eigenes Personal Login Token**.
- Teile dasselbe Token bzw. dieselbe Sitzung nicht zwischen mehreren Home-Assistant-Instanzen oder Tools wie `rclone`.
- Wenn du mehrere Home-Assistant-Instanzen im selben Jottacloud-Konto sicherst, nutze getrennte Unterordner (z. B. `Archive/HomeAssistant/Zuhause` und `Archive/HomeAssistant/Ferienhaus`).

---

## Konfigurationsoptionen

| Option | Standard | Beschreibung |
| :--- | :--- | :--- |
| **Personal Login Token** | *(erforderlich)* | Einmaliges Token von `https://www.jottacloud.com/web/secure`. Wird einmalig gegen OAuth-Tokens getauscht und nicht gespeichert. |
| **Zielordner-Pfad** | `Archive/HomeAssistant` | Mountpoint und Unterordner in Jottacloud (z. B. `Archive/HomeAssistant` oder `Sync/HomeAssistant`). |
| **Jottacloud-Gerät** | `Jotta` | Jottacloud-Gerätename (`Jotta` beibehalten, sofern kein eigenes Backup-Gerät genutzt wird). |
| **Alte Backups endgültig löschen** | `true` | Aktiviert = gelöschte Backups werden endgültig entfernt (`rm=true`). Deaktiviert = Verschieben in den Jottacloud-Papierkorb (`dl=true`). |

---

## Mitwirken & weitere Sprachen

Beiträge und weitere Übersetzungen sind herzlich willkommen! Hinweise zum Hinzufügen neuer Sprachen und zum Ausführen der Tests findest du in [CONTRIBUTING.md](CONTRIBUTING.md):

```bash
python3 -m unittest discover -s tests -v
```

---

## Lizenz

Dieses Projekt steht unter der [Apache-Lizenz 2.0](LICENSE).
