<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/jottacloud/brand/dark_logo@2x.png">
    <source media="(prefers-color-scheme: light)" srcset="custom_components/jottacloud/brand/logo@2x.png">
    <img alt="Jottacloud Backup för Home Assistant" src="custom_components/jottacloud/brand/logo@2x.png" width="420">
  </picture>
</p>

# Jottacloud Backup för Home Assistant

🇬🇧 **[English](README.md)** | 🇩🇪 **[Deutsch](README.de.md)** | 🇪🇸 **[Español](README.es.md)** | 🇫🇷 **[Français](README.fr.md)** | 🇮🇹 **[Italiano](README.it.md)** | 🇳🇴 **[Norsk](README.nb.md)** | 🇵🇱 **[Polski](README.pl.md)** | 🇸🇪 **Svenska** | 🇫🇮 **[Suomi](README.fi.md)**

[![HACS Custom](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/tilltoll/ha-jottacloud-backup)](https://github.com/tilltoll/ha-jottacloud-backup/releases)
[![Validate](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml/badge.svg)](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

En anpassad Home Assistant-integration (HACS-kompatibel) som lägger till **Jottacloud** som en inbyggd lagringsplats för säkerhetskopior (`BackupAgent`) direkt i **Inställningar → System → Säkerhetskopior**.

---

## Funktioner

- **Inbyggd lagringsplats i Home Assistant**: Integreras direkt med Home Assistants inbyggda säkerhetskopieringssystem (`2025.1+`) — stöder scheman, rensningsregler, kryptering, uppladdningsförlopp, återställning och borttagning.
- **Modern OAuth2 / OIDC-autentisering**: Använder Jottaclouds **Personal Login Token** (samma flöde som `jotta-cli` och `rclone`) med automatisk **Refresh Token-rotation** och inbyggd omautentisering i Home Assistant.
- **Minnessnål strömning**: Strömmar stora `.tar`-arkiv direkt till Jottacloud utan mellanlagring i RAM eller på disk, med MD5-förkontroll, deduplicering på serversidan och återupptagning av uppladdning.
- **Diagnostikknapp "Verifiera konfiguration"**: Kontrollerar autentisering, skrivåtkomst till målmappen och antalet säkerhetskopior direkt mot Jottaclouds API.
- **Inga externa beroenden**: Använder endast Home Assistants inbyggda `aiohttp`-session och Pythons standardbibliotek.
- **Flerspråkigt gränssnitt**: Tillgängligt på 9 språk (`en`, `de`, `es`, `fr`, `it`, `nb`, `pl`, `sv`, `fi`).

---

## Snabbinstallation

[![Öppna i HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Klicka på **Open in HACS** ovan (eller lägg till `https://github.com/tilltoll/ha-jottacloud-backup` manuellt under **HACS → Anpassade arkiv** som kategorin **Integration**).
2. Ladda ner **Jottacloud Backup** och starta om Home Assistant.
3. Skapa en **Personal Login Token** på **https://www.jottacloud.com/web/secure**.
4. Gå till **Inställningar → Enheter och tjänster → Lägg till integration → Jottacloud** och klistra in din token.
5. Aktivera Jottacloud som lagringsplats under **Inställningar → System → Säkerhetskopior → Inställningar för säkerhetskopiering**.

📖 För steg-för-steg-instruktioner, manuell installation och felsökning, se **[Fullständig installations- och konfigurationsguide (Svenska)](docs/INSTALLATION.sv.md)**.

---

## Viktigt om Refresh Token-rotation

Jottacloud tillämpar strikt **Refresh Token-rotation** med detektering av återanvändning.

- Skapa alltid en **separat Personal Login Token** för varje Home Assistant-instans.
- Dela aldrig samma session/token mellan flera instanser eller verktyg som `rclone`.
- Använd separata undermappar om du säkerhetskopierar flera instanser till samma konto (t.ex. `Archive/HomeAssistant/Hem` och `Archive/HomeAssistant/Stuga`).

---

## Licens

Detta projekt är licensierat under [Apache License 2.0](LICENSE).
