# Installations- och konfigurationsguide (Svenska)

🇬🇧 **[English](INSTALLATION.md)** | 🇩🇪 **[Deutsch](INSTALLATION.de.md)** | 🇪🇸 **[Español](INSTALLATION.es.md)** | 🇫🇷 **[Français](INSTALLATION.fr.md)** | 🇮🇹 **[Italiano](INSTALLATION.it.md)** | 🇳🇴 **[Norsk](INSTALLATION.nb.md)** | 🇵🇱 **[Polski](INSTALLATION.pl.md)** | 🇸🇪 **Svenska** | 🇫🇮 **[Suomi](INSTALLATION.fi.md)** | 🏠 **[Tillbaka till README](../README.sv.md)**

Denna guide visar steg för steg hur du installerar, konfigurerar och verifierar integrationen **Jottacloud Backup** i Home Assistant.

---

## Förutsättningar

- **Home Assistant `2025.1.0` eller senare** (med det inbyggda säkerhetskopieringssystemet).
- Ett aktivt **Jottacloud**-konto (`https://www.jottacloud.com`).
- Valfritt (rekommenderas): **HACS** (Home Assistant Community Store).

---

## Steg 1: Installera integrationen

### Alternativ A: Via HACS (rekommenderas)

[![Öppna i HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Klicka på knappen ovan eller öppna **HACS → Anpassade arkiv** (`⋮`) och lägg till `https://github.com/tilltoll/ha-jottacloud-backup` som **Integration**.
2. Ladda ner **Jottacloud Backup** och **starta om Home Assistant** (`Inställningar → System → Starta om`).

### Alternativ B: Manuell installation

1. Ladda ner senaste versionen från [GitHub Releases](https://github.com/tilltoll/ha-jottacloud-backup/releases).
2. Kopiera `custom_components/jottacloud` till `<HA-config>/custom_components/jottacloud` och **starta om Home Assistant**.

---

## Steg 2: Skapa en Personal Login Token hos Jottacloud

1. Logga in på Jottacloud och öppna: **https://www.jottacloud.com/web/secure**.
2. Under **Personal Login Token**, klicka på **Generate** och kopiera hela tokensträngen.
3. Skapa alltid en **separat token** för varje Home Assistant-instans.

---

## Steg 3: Lägg till integrationen i Home Assistant

1. Gå till **Inställningar → Enheter och tjänster → + Lägg till integration → Jottacloud**.
2. Fyll i formuläret:
   - **Personal Login Token**: Klistra in token från Steg 2.
   - **Sökväg till säkerhetskopieringsmapp**: Monteringspunkt och undermapp (standard `Archive/HomeAssistant`, t.ex. `Archive/HomeAssistant/Hem` eller `Sync/HomeAssistant`).
   - **Jottacloud-enhet**: Behåll `Jotta` om du inte använder en anpassad enhet.
   - **Ta bort äldre säkerhetskopior permanent**: Aktiverat = permanent radering (`rm=true`); inaktiverat = flytt till Jottaclouds papperskorg (`dl=true`, 30 dagar).

---

## Steg 4: Aktivera lagringsplatsen och verifiera

1. Öppna **Inställningar → System → Säkerhetskopior → Inställningar för säkerhetskopiering** och aktivera **Jottacloud (…)** under **Platser**.
2. På integrationssidan kan du när som helst trycka på knappen **Verifiera konfiguration** (under *Diagnostik*) för att kontrollera anslutning och mappåtkomst.
