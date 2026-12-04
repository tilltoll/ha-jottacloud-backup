# Instrukcja instalacji i konfiguracji (Polski)

🇬🇧 **[English](INSTALLATION.md)** | 🇩🇪 **[Deutsch](INSTALLATION.de.md)** | 🇪🇸 **[Español](INSTALLATION.es.md)** | 🇫🇷 **[Français](INSTALLATION.fr.md)** | 🇮🇹 **[Italiano](INSTALLATION.it.md)** | 🇳🇴 **[Norsk](INSTALLATION.nb.md)** | 🇵🇱 **Polski** | 🇸🇪 **[Svenska](INSTALLATION.sv.md)** | 🇫🇮 **[Suomi](INSTALLATION.fi.md)** | 🏠 **[Powrót do README](../README.pl.md)**

Ta instrukcja krok po kroku przeprowadzi Cię przez instalację, konfigurację oraz weryfikację integracji **Jottacloud Backup** w Home Assistant.

---

## Wymagania wstępne

- **Home Assistant `2025.1.0` lub nowszy** (z włączonym natywnym systemem kopii zapasowych).
- Aktywne konto **Jottacloud** (`https://www.jottacloud.com`).
- Opcjonalnie (zalecane): zainstalowany **HACS** (Home Assistant Community Store).

---

## Krok 1: Instalacja integracji

### Opcja A: Instalacja przez HACS (zalecana)

[![Otwórz repozytorium w HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Kliknij powyższy przycisk lub otwórz **HACS → Niestandardowe repozytoria** (`⋮`).
2. Wpisz adres `https://github.com/tilltoll/ha-jottacloud-backup` i wybierz kategorię **Integracja**.
3. Wyszukaj **Jottacloud Backup**, kliknij **Pobierz**, a następnie **uruchom ponownie Home Assistant** (`Ustawienia → System → Uruchom ponownie`).

### Opcja B: Instalacja ręczna (bez HACS)

1. Pobierz najnowszą wersję ze strony [GitHub Releases](https://github.com/tilltoll/ha-jottacloud-backup/releases).
2. Skopiuj folder `custom_components/jottacloud` do katalogu `<HA-config>/custom_components/jottacloud`.
3. **Uruchom ponownie Home Assistant**.

---

## Krok 2: Wygenerowanie Personal Login Token w Jottacloud

1. Zaloguj się do Jottacloud i otwórz stronę bezpieczeństwa: **https://www.jottacloud.com/web/secure**.
2. W sekcji **Personal Login Token** kliknij **Generate**.
3. Skopiuj cały wygenerowany ciąg znaków do schowka.

> **Uwaga dla wielu instancji:**  
> Personal Login Token służy jednorazowo do uzyskania tokenów OAuth2 i nie jest zapisywany. Ze względu na rotację tokenów w Jottacloud zawsze generuj **osobny token** dla każdej instancji Home Assistant.

---

## Krok 3: Dodanie integracji w Home Assistant

1. Przejdź do **Ustawienia → Urządzenia oraz usługi → + Dodaj integrację**.
2. Wyszukaj **Jottacloud** i uzupełnij formularz:
   - **Personal Login Token**: Wklej token wygenerowany w Kroku 2.
   - **Ścieżka folderu kopii zapasowych**: Punkt montowania i podfolder (domyślnie `Archive/HomeAssistant`, np. `Archive/HomeAssistant/Dom` lub `Sync/HomeAssistant`). Brakujące podfoldery zostaną utworzone automatycznie.
   - **Urządzenie Jottacloud**: Pozostaw `Jotta`, chyba że korzystasz z własnego urządzenia.
   - **Trwale usuwaj stare kopie zapasowe**: Włączone = natychmiastowe trwałe usuwanie (`rm=true`); wyłączone = przenoszenie do kosza Jottacloud (`dl=true`, 30 dni).
3. Kliknij **Zatwierdź**.

---

## Krok 4: Aktywacja Jottacloud jako lokalizacji kopii zapasowych

1. Otwórz **Ustawienia → System → Kopie zapasowe → Ustawienia kopii zapasowych**.
2. W sekcji **Lokalizacje** włącz nowo dodany wpis **Jottacloud (…)**.
3. Uruchom ręczną kopię testową (**Utwórz kopię teraz**) i sprawdź w Jottacloud, czy pojawiły się pliki `<nazwa>.tar` oraz `<nazwa>.metadata.json`.

---

## Ponowne uwierzytelnienie i rozwiązywanie problemów

- Jeśli sesja wygaśnie lub zostanie unieważniona, Home Assistant wyświetli komunikat o konieczności **ponownej konfiguracji**. Wygeneruj nowy token na `https://www.jottacloud.com/web/secure` i wklej go — Twoje ustawienia oraz istniejące kopie zapasowe pozostaną nienaruszone.
- Aby włączyć szczegółowe logi debugowania w `configuration.yaml`:

```yaml
logger:
  default: info
  logs:
    custom_components.jottacloud: debug
```
