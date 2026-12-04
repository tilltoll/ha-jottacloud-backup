<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/jottacloud/brand/dark_logo@2x.png">
    <source media="(prefers-color-scheme: light)" srcset="custom_components/jottacloud/brand/logo@2x.png">
    <img alt="Jottacloud Backup per Home Assistant" src="custom_components/jottacloud/brand/logo@2x.png" width="420">
  </picture>
</p>

# Jottacloud Backup per Home Assistant

🇬🇧 **[English](README.md)** | 🇩🇪 **[Deutsch](README.de.md)** | 🇪🇸 **[Español](README.es.md)** | 🇫🇷 **[Français](README.fr.md)** | 🇮🇹 **Italiano** | 🇳🇴 **[Norsk](README.nb.md)** | 🇵🇱 **[Polski](README.pl.md)** | 🇸🇪 **[Svenska](README.sv.md)** | 🇫🇮 **[Suomi](README.fi.md)**

[![HACS Custom](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/tilltoll/ha-jottacloud-backup)](https://github.com/tilltoll/ha-jottacloud-backup/releases)
[![Validate](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml/badge.svg)](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

Integrazione personalizzata per Home Assistant (compatibile con HACS) che aggiunge **Jottacloud** come posizione di archiviazione nativa per i backup (`BackupAgent`) direttamente in **Impostazioni → Sistema → Backup**.

---

## Funzionalità

- **Posizione di backup nativa in Home Assistant**: Integrazione diretta con il sistema di backup di Home Assistant (`2025.1+`) — supporta pianificazioni, conservazione, crittografia, stato di avanzamento, ripristino/download ed eliminazione.
- **Autenticazione moderna OAuth2 / OIDC**: Utilizza il **Personal Login Token** di Jottacloud (come `jotta-cli` e `rclone`) con **rotazione automatica del Refresh Token** e flusso di riautenticazione integrato in Home Assistant.
- **Streaming efficiente in memoria**: Carica grandi archivi `.tar` direttamente su Jottacloud senza buffering in RAM o su disco, con pre-calcolo MD5, deduplicazione lato server e ripresa del caricamento.
- **Pulsante diagnostico "Verifica configurazione"**: Consente di verificare in tempo reale autenticazione, accesso in scrittura alla cartella e conteggio dei backup su Jottacloud.
- **Zero dipendenze esterne**: Usa solo la sessione `aiohttp` integrata in Home Assistant e la libreria standard Python.
- **Interfaccia multilingue**: Disponibile in 9 lingue (`en`, `de`, `es`, `fr`, `it`, `nb`, `pl`, `sv`, `fi`).

---

## Installazione rapida

[![Apri il repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Fai clic sul pulsante **Open in HACS** qui sopra (oppure aggiungi manualmente `https://github.com/tilltoll/ha-jottacloud-backup` in **HACS → Repository personalizzati** come **Integrazione**).
2. Scarica **Jottacloud Backup** e riavvia Home Assistant.
3. Genera un **Personal Login Token** su **https://www.jottacloud.com/web/secure**.
4. Vai su **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Jottacloud** e incolla il token.
5. Attiva la posizione Jottacloud in **Impostazioni → Sistema → Backup → Impostazioni di backup**.

📖 Per le istruzioni dettagliate passo-passo, l'installazione manuale e la risoluzione dei problemi, consulta la **[Guida completa all'installazione e configurazione (Italiano)](docs/INSTALLATION.it.md)**.

---

## Nota importante sulla rotazione dei token

Jottacloud applica una rigorosa **rotazione dei Refresh Token** con rilevamento del riutilizzo.

- Genera sempre un **Personal Login Token dedicato** per ciascuna istanza di Home Assistant.
- Non condividere mai la stessa sessione/token tra più istanze di Home Assistant o strumenti come `rclone`.
- Se esegui il backup di più istanze sullo stesso account Jottacloud, usa sottocartelle separate (ad es. `Archive/HomeAssistant/Casa` e `Archive/HomeAssistant/Baita`).

---

## Licenza

Questo progetto è distribuito con [Licenza Apache 2.0](LICENSE).
