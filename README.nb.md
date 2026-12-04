<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/jottacloud/brand/dark_logo@2x.png">
    <source media="(prefers-color-scheme: light)" srcset="custom_components/jottacloud/brand/logo@2x.png">
    <img alt="Jottacloud Backup for Home Assistant" src="custom_components/jottacloud/brand/logo@2x.png" width="420">
  </picture>
</p>

# Jottacloud Backup for Home Assistant

🇬🇧 **[English](README.md)** | 🇩🇪 **[Deutsch](README.de.md)** | 🇪🇸 **[Español](README.es.md)** | 🇫🇷 **[Français](README.fr.md)** | 🇮🇹 **[Italiano](README.it.md)** | 🇳🇴 **Norsk** | 🇵🇱 **[Polski](README.pl.md)** | 🇸🇪 **[Svenska](README.sv.md)** | 🇫🇮 **[Suomi](README.fi.md)**

[![HACS Custom](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/tilltoll/ha-jottacloud-backup)](https://github.com/tilltoll/ha-jottacloud-backup/releases)
[![Validate](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml/badge.svg)](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

En egendefinert Home Assistant-integrasjon (HACS-kompatibel) som legger til **Jottacloud** som et innebygd lagringssted for sikkerhetskopier (`BackupAgent`) direkte under **Innstillinger → System → Sikkerhetskopier**.

---

## Funksjoner

- **Innebygd lagringssted i Home Assistant**: Integreres direkte med Home Assistants innebygde sikkerhetskopisystem (`2025.1+`) — støtter tidsplaner, oppbevaringsregler, kryptering, opplastingsfremdrift, gjenoppretting og sletting.
- **Moderne OAuth2 / OIDC-autentisering**: Bruker Jottaclouds **Personal Login Token** (samme flyt som `jotta-cli` og `rclone`) med automatisk **Refresh Token-rotasjon** og innebygd ny autentisering i Home Assistant.
- **Minneeffektiv strømming**: Strømmer store `.tar`-arkiver direkte til Jottacloud uten bufring i RAM eller på disk, med MD5-forhåndssjekk, deduplisering på serversiden og gjenopptak av opplasting.
- **Diagnostisk knapp «Bekreft konfigurasjon»**: Tester autentisering, skrivetilgang til målmappen og teller eksisterende sikkerhetskopier direkte mot Jottacloud-API-et.
- **Ingen eksterne avhengigheter**: Bruker kun Home Assistants innebygde `aiohttp`-økt og Pythons standardbibliotek.
- **Flerspråklig grensesnitt**: Tilgjengelig på 9 språk (`en`, `de`, `es`, `fr`, `it`, `nb`, `pl`, `sv`, `fi`).

---

## Hurtiginstallasjon

[![Åpne i HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Klikk på **Open in HACS** ovenfor (eller legg til `https://github.com/tilltoll/ha-jottacloud-backup` manuelt under **HACS → Egendefinerte pakkebrønner** som kategorien **Integrasjon**).
2. Last ned **Jottacloud Backup** og start Home Assistant på nytt.
3. Opprett en **Personal Login Token** på **https://www.jottacloud.com/web/secure**.
4. Gå til **Innstillinger → Enheter og tjenester → Legg til integrasjon → Jottacloud** og lim inn tokenet.
5. Aktiver Jottacloud som lagringssted under **Innstillinger → System → Sikkerhetskopier → Innstillinger for sikkerhetskopiering**.

📖 For trinnvise instruksjoner, manuell installasjon og feilsøking, se **[Fullstendig installasjons- og oppsettsveiledning (Norsk)](docs/INSTALLATION.nb.md)**.

---

## Viktig om Refresh Token-rotasjon

Jottacloud håndhever streng **Refresh Token-rotasjon** med gjenbruksdeteksjon.

- Opprett alltid en **egen Personal Login Token** for hver Home Assistant-instans.
- Del aldri samme økt/token mellom flere Home Assistant-instanser eller verktøy som `rclone`.
- Bruk egne undermapper dersom du sikkerhetskopierer flere instanser til samme konto (f.eks. `Archive/HomeAssistant/Hjemme` og `Archive/HomeAssistant/Hytta`).

---

## Lisens

Dette prosjektet er lisensiert under [Apache License 2.0](LICENSE).
