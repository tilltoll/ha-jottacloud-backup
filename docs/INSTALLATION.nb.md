# Installasjons- og oppsettsveiledning (Norsk)

🇬🇧 **[English](INSTALLATION.md)** | 🇩🇪 **[Deutsch](INSTALLATION.de.md)** | 🇪🇸 **[Español](INSTALLATION.es.md)** | 🇫🇷 **[Français](INSTALLATION.fr.md)** | 🇮🇹 **[Italiano](INSTALLATION.it.md)** | 🇳🇴 **Norsk** | 🇵🇱 **[Polski](INSTALLATION.pl.md)** | 🇸🇪 **[Svenska](INSTALLATION.sv.md)** | 🇫🇮 **[Suomi](INSTALLATION.fi.md)** | 🏠 **[Tilbake til README](../README.nb.md)**

Denne veiledningen viser trinn for trinn hvordan du installerer, konfigurerer og bekrefter integrasjonen **Jottacloud Backup** i Home Assistant.

---

## Forutsetninger

- **Home Assistant `2025.1.0` eller nyere** (med det innebygde sikkerhetskopisystemet).
- En aktiv **Jottacloud**-konto (`https://www.jottacloud.com`).
- Valgfritt (anbefales): **HACS** (Home Assistant Community Store).

---

## Trinn 1: Installer integrasjonen

### Alternativ A: Via HACS (anbefales)

[![Åpne i HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Klikk på knappen ovenfor eller åpne **HACS → Egendefinerte pakkebrønner** (`⋮`) og legg til `https://github.com/tilltoll/ha-jottacloud-backup` som **Integrasjon**.
2. Last ned **Jottacloud Backup** og **start Home Assistant på nytt** (`Innstillinger → System → Start på nytt`).

### Alternativ B: Manuell installasjon

1. Last ned siste versjon fra [GitHub Releases](https://github.com/tilltoll/ha-jottacloud-backup/releases).
2. Kopier `custom_components/jottacloud` til `<HA-config>/custom_components/jottacloud` og **start Home Assistant på nytt**.

---

## Trinn 2: Opprett en Personal Login Token hos Jottacloud

1. Logg inn på Jottacloud og åpne: **https://www.jottacloud.com/web/secure**.
2. Under **Personal Login Token**, klikk på **Generate** og kopier hele tokenstrengen.
3. Opprett alltid en **egen token** for hver Home Assistant-instans.

---

## Trinn 3: Legg til integrasjonen i Home Assistant

1. Gå til **Innstillinger → Enheter og tjenester → + Legg til integrasjon → Jottacloud**.
2. Fyll ut skjemaet:
   - **Personal Login Token**: Lim inn tokenet fra Trinn 2.
   - **Mappesti for sikkerhetskopier**: Monteringspunkt og undermappe (standard `Archive/HomeAssistant`, f.eks. `Archive/HomeAssistant/Hjemme` eller `Sync/HomeAssistant`).
   - **Jottacloud-enhet**: Behold `Jotta` med mindre du bruker en egen enhet.
   - **Slett eldre sikkerhetskopier permanent**: Aktivert = permanent sletting (`rm=true`); deaktivert = flytting til papirkurven i Jottacloud (`dl=true`, 30 dager).

---

## Trinn 4: Aktiver lagringsstedet og bekreft

1. Åpne **Innstillinger → System → Sikkerhetskopier → Innstillinger for sikkerhetskopiering** og aktiver **Jottacloud (…)** under **Steder**.
2. På integrasjonssiden kan du når som helst trykke på knappen **Bekreft konfigurasjon** (under *Diagnostikk*) for å teste tilkobling og mappetilgang.
