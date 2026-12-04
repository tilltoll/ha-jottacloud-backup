<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/jottacloud/brand/dark_logo@2x.png">
    <source media="(prefers-color-scheme: light)" srcset="custom_components/jottacloud/brand/logo@2x.png">
    <img alt="Jottacloud Backup pour Home Assistant" src="custom_components/jottacloud/brand/logo@2x.png" width="420">
  </picture>
</p>

# Jottacloud Backup pour Home Assistant

🇬🇧 **[English](README.md)** | 🇩🇪 **[Deutsch](README.de.md)** | 🇪🇸 **[Español](README.es.md)** | 🇫🇷 **Français** | 🇮🇹 **[Italiano](README.it.md)** | 🇳🇴 **[Norsk](README.nb.md)** | 🇵🇱 **[Polski](README.pl.md)** | 🇸🇪 **[Svenska](README.sv.md)** | 🇫🇮 **[Suomi](README.fi.md)**

[![HACS Custom](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/tilltoll/ha-jottacloud-backup)](https://github.com/tilltoll/ha-jottacloud-backup/releases)
[![Validate](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml/badge.svg)](https://github.com/tilltoll/ha-jottacloud-backup/actions/workflows/validate.yaml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

Intégration personnalisée pour Home Assistant (compatible HACS) qui ajoute **Jottacloud** comme emplacement de sauvegarde natif (`BackupAgent`) directement dans **Paramètres → Système → Sauvegardes**.

---

## Fonctionnalités

- **Emplacement de sauvegarde natif Home Assistant** : S'intègre directement au système de sauvegarde de Home Assistant (`2025.1+`) — prend en charge les sauvegardes planifiées, la rétention, le chiffrement, la progression de téléversement, la restauration et la suppression.
- **Authentification moderne OAuth2 / OIDC** : Utilise le **Personal Login Token** de Jottacloud (comme `jotta-cli` et `rclone`) avec **rotation automatique du Refresh Token** et flux de réauthentification intégré dans Home Assistant.
- **Flux continu économe en mémoire** : Transfère les archives `.tar` volumineuses directement vers Jottacloud sans mise en mémoire tampon en RAM ou sur disque, avec pré-calcul MD5, déduplication côté serveur et reprise de téléversement.
- **Aucune dépendance externe** : Utilise uniquement la session `aiohttp` intégrée à Home Assistant et la bibliothèque standard Python.
- **Dossier cible et suppression configurables** : Par défaut `Archive/HomeAssistant` (appareil `Jotta`), modifiable à l'installation ou dans les options, avec suppression définitive (`rm=true`) ou mise à la corbeille Jottacloud (`dl=true`).
- **Interface multilingue** : Disponible en **anglais, allemand, espagnol, français et polonais** (`en`, `de`, `es`, `fr`, `pl`).

---

## Installation rapide

[![Ouvrir le dépôt dans HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Cliquez sur le bouton **Open in HACS** ci-dessus (ou ajoutez manuellement `https://github.com/tilltoll/ha-jottacloud-backup` dans **HACS → Dépôts personnalisés** avec la catégorie **Intégration**).
2. Téléchargez **Jottacloud Backup** et redémarrez Home Assistant.
3. Générez un **Personal Login Token** sur **https://www.jottacloud.com/web/secure**.
4. Allez dans **Paramètres → Appareils et services → Ajouter une intégration → Jottacloud** et collez votre jeton.
5. Activez le nouvel emplacement Jottacloud dans **Paramètres → Système → Sauvegardes → Paramètres de sauvegarde**.

📖 Pour les instructions détaillées étape par étape, l'installation manuelle, le mode multi-instances et le dépannage, consultez le **[Guide complet d'installation et de configuration (Français)](docs/INSTALLATION.fr.md)**.

---

## Remarque importante sur la rotation des jetons

Jottacloud applique une **rotation stricte des Refresh Tokens** avec détection de réutilisation.

- Générez toujours un **Personal Login Token dédié** pour chaque instance Home Assistant.
- Ne partagez jamais la même session/le même jeton entre plusieurs instances Home Assistant ou des outils comme `rclone`.
- Si vous sauvegardez plusieurs instances Home Assistant sur le même compte Jottacloud, utilisez des sous-dossiers distincts (par exemple `Archive/HomeAssistant/Maison` et `Archive/HomeAssistant/Chalet`).

---

## Options de configuration

| Option | Par défaut | Description |
| :--- | :--- | :--- |
| **Personal Login Token** | *(requis)* | Jeton à usage unique généré sur `https://www.jottacloud.com/web/secure`. Échangé une seule fois contre des jetons OAuth et jamais stocké. |
| **Chemin du dossier de sauvegarde** | `Archive/HomeAssistant` | Point de montage et sous-dossier sur Jottacloud (p. ex. `Archive/HomeAssistant` ou `Sync/HomeAssistant`). |
| **Appareil Jottacloud** | `Jotta` | Nom d'appareil Jottacloud (conservez `Jotta` sauf besoin spécifique). |
| **Supprimer définitivement les anciennes sauvegardes** | `true` | Activé = suppression définitive (`rm=true`). Désactivé = déplacement vers la corbeille Jottacloud (`dl=true`). |

---

## Contribuer et tests

Les contributions et nouvelles traductions sont les bienvenues ! Consultez [CONTRIBUTING.md](CONTRIBUTING.md) ou lancez les tests unitaires :

```bash
python3 -m unittest discover -s tests -v
```

---

## Licence

Ce projet est distribué sous [Licence Apache 2.0](LICENSE).
