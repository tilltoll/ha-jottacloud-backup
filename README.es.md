<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/jottacloud/brand/dark_logo@2x.png">
    <source media="(prefers-color-scheme: light)" srcset="custom_components/jottacloud/brand/logo@2x.png">
    <img alt="Jottacloud Backup para Home Assistant" src="custom_components/jottacloud/brand/logo@2x.png" width="420">
  </picture>
</p>

# Jottacloud Backup para Home Assistant

🇬🇧 **[English](README.md)** | 🇩🇪 **[Deutsch](README.de.md)** | 🇪🇸 **Español** | 🇫🇷 **[Français](README.fr.md)** | 🇮🇹 **[Italiano](README.it.md)** | 🇳🇴 **[Norsk](README.nb.md)** | 🇵🇱 **[Polski](README.pl.md)** | 🇸🇪 **[Svenska](README.sv.md)** | 🇫🇮 **[Suomi](README.fi.md)**

[![HACS Custom](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/tilltoll/ha-jottacloud-backup)](https://github.com/tilltoll/ha-jottacloud-backup/releases)
[![Validate](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml/badge.svg)](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

Integración personalizada para Home Assistant (compatible con HACS) que añade **Jottacloud** como destino nativo de copias de seguridad (`BackupAgent`) directamente en **Ajustes → Sistema → Copias de seguridad**.

---

## Características

- **Ubicación nativa de copias de seguridad en Home Assistant**: Se integra directamente con el sistema de copias de seguridad de Home Assistant (`2025.1+`): admite copias programadas, políticas de retención, cifrado, progreso de subida, descarga/restauración y eliminación.
- **Autenticación moderna OAuth2 / OIDC**: Utiliza el **Personal Login Token** de Jottacloud (el mismo flujo que `jotta-cli` y `rclone`) con **rotación automática del Refresh Token** y flujo integrado de reautenticación en Home Assistant.
- **Transmisión eficiente en memoria**: Sube archivos `.tar` grandes directamente a Jottacloud sin almacenarlos en RAM ni en archivos temporales, incluyendo cálculo previo de MD5, deduplicación en el servidor y reanudación de subidas.
- **Sin dependencias externas**: Usa únicamente la sesión `aiohttp` integrada de Home Assistant y la biblioteca estándar de Python.
- **Ruta de destino y borrado configurables**: Por defecto `Archive/HomeAssistant` (dispositivo `Jotta`), configurable durante la instalación o en las opciones, con borrado permanente (`rm=true`) o envío a la papelera de Jottacloud (`dl=true`).
- **Interfaz multilingüe**: Disponible en **inglés, alemán, español, francés y polaco** (`en`, `de`, `es`, `fr`, `pl`).

---

## Instalación rápida

[![Abrir repositorio en HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Haz clic en el botón **Open in HACS** de arriba (o añade `https://github.com/tilltoll/ha-jottacloud-backup` manualmente en **HACS → Repositorios personalizados** con la categoría **Integración**).
2. Descarga **Jottacloud Backup** y reinicia Home Assistant.
3. Genera un **Personal Login Token** en **https://www.jottacloud.com/web/secure**.
4. Ve a **Ajustes → Dispositivos y servicios → Añadir integración → Jottacloud** y pega tu token.
5. Activa la nueva ubicación de Jottacloud en **Ajustes → Sistema → Copias de seguridad → Ajustes de copias de seguridad**.

📖 Para instrucciones paso a paso, instalación manual, consejos para múltiples instancias y solución de problemas, consulta la **[Guía completa de instalación y configuración (Español)](docs/INSTALLATION.es.md)**.

---

## Nota importante sobre la rotación de tokens

Jottacloud aplica una estricta **rotación de Refresh Tokens** con detección de reutilización.

- Genera siempre un **Personal Login Token exclusivo** para cada instancia de Home Assistant.
- No compartas nunca el mismo token/sesión entre varias instancias de Home Assistant ni con herramientas como `rclone`.
- Si realizas copias de seguridad de varias instancias en la misma cuenta de Jottacloud, utiliza subcarpetas separadas (por ejemplo `Archive/HomeAssistant/Casa` y `Archive/HomeAssistant/Apartamento`).

---

## Opciones de configuración

| Opción | Valor predeterminado | Descripción |
| :--- | :--- | :--- |
| **Personal Login Token** | *(obligatorio)* | Token de un solo uso generado en `https://www.jottacloud.com/web/secure`. Se intercambia una sola vez por tokens OAuth y nunca se almacena. |
| **Ruta de la carpeta de copias** | `Archive/HomeAssistant` | Punto de montaje y subcarpeta en Jottacloud (p. ej. `Archive/HomeAssistant` o `Sync/HomeAssistant`). |
| **Dispositivo de Jottacloud** | `Jotta` | Espacio de nombres del dispositivo en Jottacloud (mantén `Jotta` salvo que uses un dispositivo personalizado). |
| **Eliminar permanentemente copias antiguas** | `true` | Activado = las copias eliminadas se borran permanentemente (`rm=true`). Desactivado = se mueven a la papelera de Jottacloud (`dl=true`). |

---

## Contribuir y pruebas

¡Las contribuciones y nuevas traducciones son bienvenidas! Consulta [CONTRIBUTING.md](CONTRIBUTING.md) para más detalles o ejecuta las pruebas unitarias:

```bash
python3 -m unittest discover -s tests -v
```

---

## Licencia

Este proyecto está publicado bajo la [Licencia Apache 2.0](LICENSE).
