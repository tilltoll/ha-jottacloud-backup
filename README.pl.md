<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/jottacloud/brand/dark_logo@2x.png">
    <source media="(prefers-color-scheme: light)" srcset="custom_components/jottacloud/brand/logo@2x.png">
    <img alt="Jottacloud Backup dla Home Assistant" src="custom_components/jottacloud/brand/logo@2x.png" width="420">
  </picture>
</p>

# Jottacloud Backup dla Home Assistant

🇬🇧 **[English](README.md)** | 🇩🇪 **[Deutsch](README.de.md)** | 🇪🇸 **[Español](README.es.md)** | 🇫🇷 **[Français](README.fr.md)** | 🇮🇹 **[Italiano](README.it.md)** | 🇳🇴 **[Norsk](README.nb.md)** | 🇵🇱 **Polski** | 🇸🇪 **[Svenska](README.sv.md)** | 🇫🇮 **[Suomi](README.fi.md)**

[![HACS Custom](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/tilltoll/ha-jottacloud-backup)](https://github.com/tilltoll/ha-jottacloud-backup/releases)
[![Validate](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml/badge.svg)](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

Niestandardowa integracja Home Assistant (zgodna z HACS), która dodaje **Jottacloud** jako natywną lokalizację kopii zapasowych (`BackupAgent`) bezpośrednio w **Ustawienia → System → Kopie zapasowe**.

---

## Funkcje

- **Natywna lokalizacja kopii zapasowych Home Assistant**: Bezpośrednia integracja z wbudowanym systemem kopii zapasowych Home Assistant (`2025.1+`) — obsługa harmonogramów, polityki retencji, szyfrowania, postępu wysyłania, pobierania/przywracania oraz usuwania.
- **Nowoczesne uwierzytelnianie OAuth2 / OIDC**: Wykorzystuje **Personal Login Token** Jottacloud (tak jak `jotta-cli` i `rclone`) z automatyczną **rotacją Refresh Tokenów** oraz wbudowanym ponownym uwierzytelnianiem w Home Assistant.
- **Strumieniowanie oszczędzające pamięć**: Przesyła duże archiwa `.tar` bezpośrednio do Jottacloud bez buforowania w pamięci RAM ani na dysku, z wstępnym obliczaniem MD5, deduplikacją po stronie serwera oraz wznawianiem wysyłania.
- **Brak zewnętrznych zależności**: Korzysta wyłącznie z wbudowanej sesji `aiohttp` Home Assistant oraz biblioteki standardowej Pythona.
- **Konfigurowalna ścieżka docelowa i tryb usuwania**: Domyślnie `Archive/HomeAssistant` (urządzenie `Jotta`), z możliwością zmiany podczas konfiguracji lub w opcjach integracji oraz wyborem trwałego usuwania (`rm=true`) lub kosza Jottacloud (`dl=true`).
- **Wielojęzyczny interfejs**: Dostępny w języku **angielskim, niemieckim, hiszpańskim, francuskim i polskim** (`en`, `de`, `es`, `fr`, `pl`).

---

## Szybka instalacja

[![Otwórz repozytorium w HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Kliknij powyższy przycisk **Open in HACS** (lub dodaj `https://github.com/tilltoll/ha-jottacloud-backup` ręcznie w **HACS → Niestandardowe repozytoria** jako kategorię **Integracja**).
2. Pobierz **Jottacloud Backup** i uruchom ponownie Home Assistant.
3. Wygeneruj **Personal Login Token** na stronie **https://www.jottacloud.com/web/secure**.
4. Przejdź do **Ustawienia → Urządzenia oraz usługi → Dodaj integrację → Jottacloud** i wklej swój token.
5. Włącz nową lokalizację Jottacloud w **Ustawienia → System → Kopie zapasowe → Ustawienia kopii zapasowych**.

📖 Szczegółowe instrukcje krok po kroku, instalację ręczną, wskazówki dla wielu instancji oraz rozwiązywanie problemów znajdziesz w **[Pełnej instrukcji instalacji i konfiguracji (Polski)](docs/INSTALLATION.pl.md)**.

---

## Ważna uwaga dotycząca rotacji tokenów

Jottacloud stosuje rygorystyczną **rotację Refresh Tokenów** z wykrywaniem ponownego użycia.

- Zawsze generuj **osobny Personal Login Token** dla każdej instancji Home Assistant.
- Nigdy nie współdziel tej samej sesji/tokenu pomiędzy wieloma instancjami Home Assistant lub narzędziami takimi jak `rclone`.
- Jeśli tworzysz kopie zapasowe wielu instancji Home Assistant na tym samym koncie Jottacloud, używaj osobnych podfolderów (np. `Archive/HomeAssistant/Dom` oraz `Archive/HomeAssistant/Domek`).

---

## Opcje konfiguracji

| Opcja | Domyślnie | Opis |
| :--- | :--- | :--- |
| **Personal Login Token** | *(wymagane)* | Jednorazowy token ze strony `https://www.jottacloud.com/web/secure`. Wymieniany jednorazowo na tokeny OAuth i nigdy niezapisywany. |
| **Ścieżka folderu kopii zapasowych** | `Archive/HomeAssistant` | Punkt montowania i podfolder w Jottacloud (np. `Archive/HomeAssistant` lub `Sync/HomeAssistant`). |
| **Urządzenie Jottacloud** | `Jotta` | Nazwa urządzenia Jottacloud (pozostaw `Jotta`, chyba że używasz niestandardowego urządzenia). |
| **Trwale usuwaj stare kopie zapasowe** | `true` | Włączone = usuwane kopie są trwale kasowane (`rm=true`). Wyłączone = trafiają do kosza Jottacloud (`dl=true`). |

---

## Współpraca i testy

Zgłoszenia i kolejne tłumaczenia są mile widziane! Zobacz [CONTRIBUTING.md](CONTRIBUTING.md) lub uruchom testy jednostkowe:

```bash
python3 -m unittest discover -s tests -v
```

---

## Licencja

Projekt udostępniany na licencji [Apache License 2.0](LICENSE).
