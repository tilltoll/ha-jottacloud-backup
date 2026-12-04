# Installations- und Einrichtungsanleitung (Deutsch)

🇬🇧 **[English](INSTALLATION.md)** | 🇩🇪 **Deutsch** | 🇪🇸 **[Español](INSTALLATION.es.md)** | 🇫🇷 **[Français](INSTALLATION.fr.md)** | 🇮🇹 **[Italiano](INSTALLATION.it.md)** | 🇳🇴 **[Norsk](INSTALLATION.nb.md)** | 🇵🇱 **[Polski](INSTALLATION.pl.md)** | 🇸🇪 **[Svenska](INSTALLATION.sv.md)** | 🇫🇮 **[Suomi](INSTALLATION.fi.md)** | 🏠 **[Zurück zur README](../README.de.md)**

Diese Anleitung führt dich Schritt für Schritt durch die Installation, Einrichtung und Überprüfung der Integration **Jottacloud Backup** in Home Assistant.

---

## Voraussetzungen

- **Home Assistant `2025.1.0` oder neuer** (mit aktiviertem nativem Backup-System).
- Ein aktives **Jottacloud**-Konto (`https://www.jottacloud.com`).
- Optional (empfohlen): **HACS** (Home Assistant Community Store) in deiner Home-Assistant-Instanz.

---

## Schritt 1: Integration installieren

### Option A: Installation über HACS (empfohlen)

#### 1-Klick-Link
Klicke auf den folgenden Button, um das Repository direkt in HACS zu öffnen:

[![In Home Assistant über HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

#### Manuelles Hinzufügen in HACS
1. Öffne **HACS** in der Seitenleiste von Home Assistant.
2. Klicke oben rechts auf das Drei-Punkte-Menü (`⋮`) und wähle **Benutzerdefinierte Repositories**.
3. Gib folgende Repository-URL ein:
   ```text
   https://github.com/tilltoll/ha-jottacloud-backup
   ```
4. Wähle als Kategorie **Integration** und klicke auf **Hinzufügen**.
5. Suche in HACS nach **Jottacloud Backup**, öffne den Eintrag und klicke auf **Herunterladen**.
6. **Starte Home Assistant neu** (`Einstellungen → System → Neu starten`).

---

### Option B: Manuelle Installation (ohne HACS)

1. Lade das aktuelle Release-Archiv von der [GitHub-Releases-Seite](https://github.com/tilltoll/ha-jottacloud-backup/releases) herunter (oder klone das Repository).
2. Kopiere den Ordner `custom_components/jottacloud` in das Verzeichnis `config/custom_components/` deiner Home-Assistant-Instanz, sodass folgende Struktur entsteht:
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
3. **Starte Home Assistant neu**.

---

## Schritt 2: Personal Login Token bei Jottacloud erstellen

1. Melde dich im Browser bei Jottacloud an und öffne die Sicherheitseinstellungen:
   **https://www.jottacloud.com/web/secure**
2. Scrolle zum Abschnitt **Personal Login Token**.
3. Klicke auf **Generate** (Erstellen), um ein neues Token zu erzeugen.
4. Kopiere die vollständige Zeichenfolge in die Zwischenablage.

> **Hinweis zu Sicherheit & mehreren Instanzen:**  
> Das Personal Login Token wird nur einmalig gegen OAuth2-Tokens (`access_token` und `refresh_token`) eingetauscht und **nicht** gespeichert. Da Jottacloud Refresh-Tokens bei jeder Erneuerung rotiert, erstelle für **jede** Home-Assistant-Instanz immer ein **eigenes** Personal Login Token.

---

## Schritt 3: Integration in Home Assistant hinzufügen

1. Öffne **Einstellungen → Geräte & Dienste**.
2. Klicke unten rechts auf **+ Integration hinzufügen**.
3. Suche nach **Jottacloud** und wähle die Integration aus.
4. Fülle das Formular aus:
   - **Personal Login Token**: Das in Schritt 2 erzeugte Token einfügen.
   - **Zielordner-Pfad**: Ziel-Mountpoint und Unterordner in Jottacloud (Standard: `Archive/HomeAssistant`).
     - Beispiele: `Archive/HomeAssistant`, `Archive/HomeAssistant/Tschuggen`, `Sync/HomeAssistant`.
     - Fehlende Unterordner werden automatisch erstellt.
   - **Jottacloud-Gerät**: Standardwert `Jotta` beibehalten, sofern kein benutzerdefiniertes Backup-Gerät genutzt werden soll.
   - **Alte Backups endgültig löschen**:
     - **Aktiviert (empfohlen)**: Alte Backups werden bei der Aufbewahrungsbereinigung direkt dauerhaft gelöscht (`rm=true`) und geben sofort Speicherplatz frei.
     - **Deaktiviert**: Gelöschte Backups landen zunächst im Jottacloud-Papierkorb (`dl=true`), wo sie 30 Tage aufbewahrt werden.
5. Klicke auf **Absenden**.

Home Assistant prüft das Token, ruft deine interne Jottacloud-Kennung ab, legt den Zielordner bei Bedarf an und registriert den Jottacloud Backup-Agenten.

---

## Schritt 4: Jottacloud als Backup-Speicherort aktivieren

1. Öffne **Einstellungen → System → Backups**.
2. Öffne die **Backup-Einstellungen** (bzw. **Automatische Backups konfigurieren**).
3. Aktiviere unter **Speicherorte** deinen neuen Eintrag **Jottacloud (…)**.
4. Stelle deinen gewünschten Zeitplan, die Anzahl aufzubewahrender Backups und deinen Verschlüsselungsschlüssel ein.
5. Starte zum Test ein manuelles Backup (**Jetzt sichern**).

### Upload überprüfen
Öffne Jottacloud im Browser und navigiere zum konfigurierten Ordner (z. B. `Archive → HomeAssistant`). Pro Home-Assistant-Backup werden zwei Dateien gespeichert:
- `<backup_name>.tar` – das verschlüsselte Backup-Archiv
- `<backup_name>.metadata.json` – die zugehörige Home-Assistant-Metadatendatei

---

## Optionen nachträglich ändern

Zielordner, Gerät oder Löschverhalten lassen sich jederzeit anpassen:
1. Öffne **Einstellungen → Geräte & Dienste → Jottacloud**.
2. Klicke beim gewünschten Eintrag auf **Konfigurieren**.
3. Passe die Werte an und bestätige mit **Absenden**.

*(Hinweis: Eine Änderung des Zielordners gilt für zukünftige Backups und Auflistungen; vorhandene Backups im alten Ordner werden nicht automatisch verschoben.)*

---

## Erneute Anmeldung (Re-Authentifizierung)

Falls eine Jottacloud-Sitzung widerrufen wurde oder abgelaufen ist (z. B. nach dem Abmelden aktiver Sitzungen im Jottacloud-Konto):
1. Home Assistant zeigt auf der Jottacloud-Integrationskarte den Hinweis **Neu konfigurieren erforderlich** an.
2. Erstelle unter **https://www.jottacloud.com/web/secure** ein neues Personal Login Token.
3. Klicke auf **Neu konfigurieren**, füge das neue Token ein und bestätige – deine Backup-Einstellungen und vorhandenen Backups bleiben vollständig erhalten.

---

## Fehlerbehebung & Debug-Logging

| Symptom | Mögliche Ursache & Lösung |
| :--- | :--- |
| **Ungültiges oder abgelaufenes Personal Login Token** | Prüfe, ob das Token vollständig ohne Leerzeichen kopiert wurde und noch nicht von einem anderen Client eingelöst wurde. Erstelle ggf. ein neues Token. |
| **Sitzung läuft wiederholt ab (`invalid_grant`)** | Ein anderer Client oder eine zweite HA-Instanz teilt sich dieselbe OAuth-Sitzung. Erstelle pro Instanz ein eigenes Personal Login Token. |
| **Zielordner konnte nicht erstellt/geöffnet werden** | Prüfe, ob der erste Teil des Pfads ein gültiger Mountpoint (z. B. `Archive` oder `Sync`) unter dem angegebenen Gerät (`Jotta`) ist. |

Für ausführliche Debug-Logs (z. B. für einen Fehlerbericht) ergänze folgenden Abschnitt in deiner `configuration.yaml` und starte Home Assistant neu:

```yaml
logger:
  default: info
  logs:
    custom_components.jottacloud: debug
```
