# Guida all'installazione e configurazione (Italiano)

🇬🇧 **[English](INSTALLATION.md)** | 🇩🇪 **[Deutsch](INSTALLATION.de.md)** | 🇪🇸 **[Español](INSTALLATION.es.md)** | 🇫🇷 **[Français](INSTALLATION.fr.md)** | 🇮🇹 **Italiano** | 🇳🇴 **[Norsk](INSTALLATION.nb.md)** | 🇵🇱 **[Polski](INSTALLATION.pl.md)** | 🇸🇪 **[Svenska](INSTALLATION.sv.md)** | 🇫🇮 **[Suomi](INSTALLATION.fi.md)** | 🏠 **[Torna al README](../README.it.md)**

Questa guida illustra passo dopo passo come installare, configurare e verificare l'integrazione **Jottacloud Backup** in Home Assistant.

---

## Prerequisiti

- **Home Assistant `2025.1.0` o successivo** (con il sistema di backup nativo abilitato).
- Un account **Jottacloud** attivo (`https://www.jottacloud.com`).
- Facoltativo (consigliato): **HACS** (Home Assistant Community Store).

---

## Passaggio 1: Installare l'integrazione

### Opzione A: Tramite HACS (consigliato)

[![Apri il repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Fai clic sul pulsante sopra oppure apri **HACS → Repository personalizzati** (`⋮`), aggiungi `https://github.com/tilltoll/ha-jottacloud-backup` come **Integrazione**.
2. Scarica **Jottacloud Backup** e **riavvia Home Assistant** (`Impostazioni → Sistema → Riavvia`).

### Opzione B: Installazione manuale

1. Scarica l'ultima versione da [GitHub Releases](https://github.com/tilltoll/ha-jottacloud-backup/releases).
2. Copia la cartella `custom_components/jottacloud` in `<HA-config>/custom_components/jottacloud` e **riavvia Home Assistant**.

---

## Passaggio 2: Generare un Personal Login Token su Jottacloud

1. Accedi a Jottacloud e apri: **https://www.jottacloud.com/web/secure**.
2. Nella sezione **Personal Login Token**, fai clic su **Generate** e copia l'intero token.
3. Genera sempre un **token separato** per ciascuna istanza di Home Assistant.

---

## Passaggio 3: Configurare l'integrazione in Home Assistant

1. Vai su **Impostazioni → Dispositivi e servizi → + Aggiungi integrazione → Jottacloud**.
2. Compila i campi:
   - **Personal Login Token**: Incolla il token del Passaggio 2.
   - **Percorso della cartella di backup**: Punto di mount e sottocartella (predefinito `Archive/HomeAssistant`, ad es. `Archive/HomeAssistant/Casa` o `Sync/HomeAssistant`).
   - **Dispositivo Jottacloud**: Mantieni `Jotta` salvo esigenze specifiche.
   - **Elimina definitivamente i vecchi backup**: Attivo = eliminazione immediata (`rm=true`); disattivo = spostamento nel cestino di Jottacloud (`dl=true`, 30 giorni).

---

## Passaggio 4: Attivare la posizione di backup e verificare

1. Apri **Impostazioni → Sistema → Backup → Impostazioni di backup** e attiva **Jottacloud (…)** sotto **Posizioni**.
2. Nella scheda dell'integrazione Jottacloud puoi premere il pulsante **Verifica configurazione** (sotto *Diagnostica*) in qualsiasi momento per verificare autenticazione e accesso alla cartella.
