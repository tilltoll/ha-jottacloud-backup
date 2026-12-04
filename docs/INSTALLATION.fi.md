# Asennus- ja käyttöopas (Suomi)

🇬🇧 **[English](INSTALLATION.md)** | 🇩🇪 **[Deutsch](INSTALLATION.de.md)** | 🇪🇸 **[Español](INSTALLATION.es.md)** | 🇫🇷 **[Français](INSTALLATION.fr.md)** | 🇮🇹 **[Italiano](INSTALLATION.it.md)** | 🇳🇴 **[Norsk](INSTALLATION.nb.md)** | 🇵🇱 **[Polski](INSTALLATION.pl.md)** | 🇸🇪 **[Svenska](INSTALLATION.sv.md)** | 🇫🇮 **Suomi** | 🏠 **[Takaisin README-sivulle](../README.fi.md)**

Tämä opas näyttää vaihe vaiheelta, kuinka **Jottacloud Backup** -integraatio asennetaan, määritetään ja tarkistetaan Home Assistantissa.

---

## Esivaatimukset

- **Home Assistant `2025.1.0` tai uudempi** (sisäänrakennetulla varmuuskopiointijärjestelmällä).
- Aktiivinen **Jottacloud**-tili (`https://www.jottacloud.com`).
- Valinnainen (suositeltu): **HACS** (Home Assistant Community Store).

---

## Vaihe 1: Asenna integraatio

### Vaihtoehto A: HACSin kautta (suositeltu)

[![Avaa HACSissa](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Napsauta yllä olevaa painiketta tai avaa **HACS → Mukautetut tietovarastot** (`⋮`) ja lisää `https://github.com/tilltoll/ha-jottacloud-backup` luokalla **Integraatio**.
2. Lataa **Jottacloud Backup** ja **käynnistä Home Assistant uudelleen** (`Asetukset → Järjestelmä → Käynnistä uudelleen`).

### Vaihtoehto B: Manuaalinen asennus

1. Lataa uusin versio sivulta [GitHub Releases](https://github.com/tilltoll/ha-jottacloud-backup/releases).
2. Kopioi `custom_components/jottacloud` hakemistoon `<HA-config>/custom_components/jottacloud` ja **käynnistä Home Assistant uudelleen**.

---

## Vaihe 2: Luo Personal Login Token Jottacloudissa

1. Kirjaudu Jottacloudiin ja avaa: **https://www.jottacloud.com/web/secure**.
2. Napsauta kohdassa **Personal Login Token** painiketta **Generate** ja kopioi koko merkkijono.
3. Luo aina **erillinen tunniste** jokaiselle Home Assistant -instanssille.

---

## Vaihe 3: Lisää integraatio Home Assistantissa

1. Siirry kohtaan **Asetukset → Laitteet ja palvelut → + Lisää integraatio → Jottacloud**.
2. Täytä lomake:
   - **Personal Login Token**: Liitä Vaiheessa 2 luotu tunniste.
   - **Varmuuskopiokansion polku**: Liitoskohta ja alikansio (oletus `Archive/HomeAssistant`, esim. `Archive/HomeAssistant/Koti` tai `Sync/HomeAssistant`).
   - **Jottacloud-laite**: Pidä oletusarvo `Jotta`, ellet käytä mukautettua laitetta.
   - **Poista vanhat varmuuskopiot pysyvästi**: Käytössä = välitön pysyvä poisto (`rm=true`); pois käytöstä = siirto Jottacloudin roskakoriin (`dl=true`, 30 päivää).

---

## Vaihe 4: Ota tallennuspaikka käyttöön ja tarkista

1. Avaa **Asetukset → Järjestelmä → Varmuuskopiot → Varmuuskopioinnin asetukset** ja ota **Jottacloud (…)** käyttöön kohdassa **Sijainnit**.
2. Integraation sivulla voit milloin tahansa painaa **Tarkista määritykset** -painiketta (*Diagnostiikka*-osiossa) varmistaaksesi yhteyden ja kansion käyttöoikeudet.
