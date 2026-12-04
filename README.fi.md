<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/jottacloud/brand/dark_logo@2x.png">
    <source media="(prefers-color-scheme: light)" srcset="custom_components/jottacloud/brand/logo@2x.png">
    <img alt="Jottacloud Backup Home Assistantille" src="custom_components/jottacloud/brand/logo@2x.png" width="420">
  </picture>
</p>

# Jottacloud Backup Home Assistantille

🇬🇧 **[English](README.md)** | 🇩🇪 **[Deutsch](README.de.md)** | 🇪🇸 **[Español](README.es.md)** | 🇫🇷 **[Français](README.fr.md)** | 🇮🇹 **[Italiano](README.it.md)** | 🇳🇴 **[Norsk](README.nb.md)** | 🇵🇱 **[Polski](README.pl.md)** | 🇸🇪 **[Svenska](README.sv.md)** | 🇫🇮 **Suomi**

[![HACS Custom](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/tilltoll/ha-jottacloud-backup)](https://github.com/tilltoll/ha-jottacloud-backup/releases)
[![Validate](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml/badge.svg)](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

Mukautettu Home Assistant -integraatio (HACS-yhteensopiva), joka lisää **Jottacloudin** natiiviksi varmuuskopioiden tallennuspaikaksi (`BackupAgent`) suoraan kohtaan **Asetukset → Järjestelmä → Varmuuskopiot**.

---

## Ominaisuudet

- **Natiivi Home Assistant -tallennuspaikka**: Integroituu suoraan Home Assistantin sisäänrakennettuun varmuuskopiointiin (`2025.1+`) — tukee ajastuksia, säilytyskäytäntöjä, salausta, lähetyksen edistymistä, palautusta ja poistamista.
- **Moderni OAuth2 / OIDC-todennus**: Käyttää Jottacloudin **Personal Login Token** -tunnistetta (kuten `jotta-cli` ja `rclone`) automaattisella **Refresh Token -kierrolla** ja sisäänrakennetulla uudelleentodennuksella.
- **Muistitehokas suoratoisto**: Lähettää suuret `.tar`-arkistot suoraan Jottacloudiin ilman välimuistia RAM-muistissa tai levyllä, sisältäen MD5-esitarkistuksen, palvelinpuolen deduplikaation ja keskeytyneiden lähetysten jatkamisen.
- **Diagnostiikkapainike "Tarkista määritykset"**: Tarkistaa todennuksen, kohdekansion kirjoitusoikeudet ja olemassa olevien varmuuskopioiden määrän suoraan Jottacloud-rajapinnasta.
- **Ei ulkoisia riippuvuuksia**: Käyttää vain Home Assistantin `aiohttp`-istuntoa ja Pythonin standardikirjastoa.
- **Monikielinen käyttöliittymä**: Saatavilla 9 kielellä (`en`, `de`, `es`, `fr`, `it`, `nb`, `pl`, `sv`, `fi`).

---

## Pika-asennus

[![Avaa HACSissa](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Napsauta yllä olevaa **Open in HACS** -painiketta (tai lisää `https://github.com/tilltoll/ha-jottacloud-backup` manuaalisesti kohtaan **HACS → Mukautetut tietovarastot** luokalla **Integraatio**).
2. Lataa **Jottacloud Backup** ja käynnistä Home Assistant uudelleen.
3. Luo **Personal Login Token** osoitteessa **https://www.jottacloud.com/web/secure**.
4. Siirry kohtaan **Asetukset → Laitteet ja palvelut → Lisää integraatio → Jottacloud** ja liitä tunniste.
5. Ota Jottacloud käyttöön tallennuspaikkana kohdassa **Asetukset → Järjestelmä → Varmuuskopiot → Varmuuskopioinnin asetukset**.

📖 Vaiheittaiset ohjeet, manuaalisen asennuksen ja vianmäärityksen löydät **[Täydellisestä asennus- ja käyttöoppaasta (Suomi)](docs/INSTALLATION.fi.md)**.

---

## Tärkeää Refresh Token -kierrosta

Jottacloud käyttää tiukkaa **Refresh Token -kiertoa**, joka tunnistaa tunnisteiden uudelleenkäytön.

- Luo aina **oma erillinen Personal Login Token** jokaiselle Home Assistant -instanssille.
- Älä koskaan jaa samaa istuntoa/tunnistetta useiden instanssien tai `rclone`-työkalun kesken.
- Jos varmuuskopioit useita instansseja samalle tilille, käytä erillisiä alikansioita (esim. `Archive/HomeAssistant/Koti` ja `Archive/HomeAssistant/Mokki`).

---

## Lisenssi

Tämä projekti on lisensoitu [Apache License 2.0](LICENSE) -lisenssillä.
