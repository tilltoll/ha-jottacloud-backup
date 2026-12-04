# Guía de instalación y configuración (Español)

🇬🇧 **[English](INSTALLATION.md)** | 🇩🇪 **[Deutsch](INSTALLATION.de.md)** | 🇪🇸 **Español** | 🇫🇷 **[Français](INSTALLATION.fr.md)** | 🇮🇹 **[Italiano](INSTALLATION.it.md)** | 🇳🇴 **[Norsk](INSTALLATION.nb.md)** | 🇵🇱 **[Polski](INSTALLATION.pl.md)** | 🇸🇪 **[Svenska](INSTALLATION.sv.md)** | 🇫🇮 **[Suomi](INSTALLATION.fi.md)** | 🏠 **[Volver al README](../README.es.md)**

Esta guía explica paso a paso cómo instalar, configurar y verificar la integración **Jottacloud Backup** en Home Assistant.

---

## Requisitos previos

- **Home Assistant `2025.1.0` o superior** (con el sistema nativo de copias de seguridad activo).
- Una cuenta activa de **Jottacloud** (`https://www.jottacloud.com`).
- Opcional (recomendado): **HACS** (Home Assistant Community Store) instalado en tu instancia.

---

## Paso 1: Instalar la integración

### Opción A: Instalación mediante HACS (recomendado)

[![Abrir repositorio en HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Haz clic en el botón superior o abre **HACS → Repositorios personalizados** (`⋮`).
2. Introduce la URL `https://github.com/tilltoll/ha-jottacloud-backup` y elige la categoría **Integración**.
3. Busca **Jottacloud Backup**, haz clic en **Descargar** y **reinicia Home Assistant** (`Ajustes → Sistema → Reiniciar`).

### Opción B: Instalación manual (sin HACS)

1. Descarga la última versión desde [GitHub Releases](https://github.com/tilltoll/ha-jottacloud-backup/releases).
2. Copia la carpeta `custom_components/jottacloud` dentro de `<HA-config>/custom_components/jottacloud`.
3. **Reinicia Home Assistant**.

---

## Paso 2: Generar un Personal Login Token en Jottacloud

1. Inicia sesión en Jottacloud y abre la página de seguridad: **https://www.jottacloud.com/web/secure**.
2. En la sección **Personal Login Token**, haz clic en **Generate**.
3. Copia la cadena completa del token.

> **Nota para múltiples instancias:**  
> El Personal Login Token se intercambia una única vez por tokens OAuth2 y no se guarda. Debido a la rotación de tokens de Jottacloud, genera siempre un **token independiente** para cada instancia de Home Assistant.

---

## Paso 3: Añadir la integración en Home Assistant

1. Ve a **Ajustes → Dispositivos y servicios → + Añadir integración**.
2. Busca **Jottacloud** y completa el formulario:
   - **Personal Login Token**: Pega el token generado en el Paso 2.
   - **Ruta de la carpeta de copias de seguridad**: Punto de montaje y subcarpeta (por defecto `Archive/HomeAssistant`, p. ej. `Archive/HomeAssistant/Casa` o `Sync/HomeAssistant`). Las subcarpetas que falten se crean automáticamente.
   - **Dispositivo de Jottacloud**: Mantén `Jotta` salvo que desees usar un dispositivo personalizado.
   - **Eliminar permanentemente las copias antiguas**: Activado = eliminación inmediata (`rm=true`); desactivado = papelera de Jottacloud (`dl=true`, 30 días).
3. Haz clic en **Enviar**.

---

## Paso 4: Activar Jottacloud en Copias de seguridad

1. Abre **Ajustes → Sistema → Copias de seguridad → Ajustes de copias de seguridad**.
2. En **Ubicaciones**, activa tu entrada **Jottacloud (…)**.
3. Ejecuta una copia manual (**Hacer copia ahora**) y comprueba en Jottacloud que aparecen los archivos `<nombre>.tar` y `<nombre>.metadata.json`.

---

## Reautenticación y solución de problemas

- Si una sesión caduca o se revoca, Home Assistant mostrará un aviso de **Reconfiguración necesaria**. Genera un nuevo token en `https://www.jottacloud.com/web/secure` y pégalo; tu configuración y copias existentes se conservarán.
- Para activar registros de depuración en `configuration.yaml`:

```yaml
logger:
  default: info
  logs:
    custom_components.jottacloud: debug
```
