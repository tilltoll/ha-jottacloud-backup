# Guide d'installation et de configuration (Français)

🇬🇧 **[English](INSTALLATION.md)** | 🇩🇪 **[Deutsch](INSTALLATION.de.md)** | 🇪🇸 **[Español](INSTALLATION.es.md)** | 🇫🇷 **Français** | 🇮🇹 **[Italiano](INSTALLATION.it.md)** | 🇳🇴 **[Norsk](INSTALLATION.nb.md)** | 🇵🇱 **[Polski](INSTALLATION.pl.md)** | 🇸🇪 **[Svenska](INSTALLATION.sv.md)** | 🇫🇮 **[Suomi](INSTALLATION.fi.md)** | 🏠 **[Retour au README](../README.fr.md)**

Ce guide vous accompagne étape par étape dans l'installation, la configuration et la vérification de l'intégration **Jottacloud Backup** dans Home Assistant.

---

## Prérequis

- **Home Assistant `2025.1.0` ou supérieur** (avec le système de sauvegarde natif activé).
- Un compte **Jottacloud** actif (`https://www.jottacloud.com`).
- Optionnel (recommandé) : **HACS** (Home Assistant Community Store) installé sur votre instance.

---

## Étape 1 : Installer l'intégration

### Option A : Installation via HACS (recommandé)

[![Ouvrir le dépôt dans HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=tilltoll&repository=ha-jottacloud-backup&category=integration)

1. Cliquez sur le bouton ci-dessus ou ouvrez **HACS → Dépôts personnalisés** (`⋮`).
2. Saisissez l'URL `https://github.com/tilltoll/ha-jottacloud-backup` et choisissez la catégorie **Intégration**.
3. Recherchez **Jottacloud Backup**, cliquez sur **Télécharger**, puis **redémarrez Home Assistant** (`Paramètres → Système → Redémarrer`).

### Option B : Installation manuelle (sans HACS)

1. Téléchargez la dernière version depuis [GitHub Releases](https://github.com/tilltoll/ha-jottacloud-backup/releases).
2. Copiez le dossier `custom_components/jottacloud` dans `<HA-config>/custom_components/jottacloud`.
3. **Redémarrez Home Assistant**.

---

## Étape 2 : Générer un Personal Login Token sur Jottacloud

1. Connectez-vous à Jottacloud et ouvrez la page de sécurité : **https://www.jottacloud.com/web/secure**.
2. Dans la section **Personal Login Token**, cliquez sur **Generate**.
3. Copiez l'intégralité du jeton dans le presse-papiers.

> **Remarque multi-instances :**  
> Le Personal Login Token n'est utilisé qu'une seule fois pour obtenir des jetons OAuth2 et n'est pas enregistré. En raison de la rotation des jetons chez Jottacloud, générez toujours un **jeton distinct** pour chaque instance Home Assistant.

---

## Étape 3 : Ajouter l'intégration dans Home Assistant

1. Ouvrez **Paramètres → Appareils et services → + Ajouter une intégration**.
2. Recherchez **Jottacloud** et remplissez le formulaire :
   - **Personal Login Token** : Collez le jeton généré à l'étape 2.
   - **Chemin du dossier de sauvegarde** : Point de montage et sous-dossier (par défaut `Archive/HomeAssistant`, p. ex. `Archive/HomeAssistant/Maison` ou `Sync/HomeAssistant`). Les sous-dossiers manquants sont créés automatiquement.
   - **Appareil Jottacloud** : Conservez `Jotta` sauf besoin particulier.
   - **Supprimer définitivement les anciennes sauvegardes** : Activé = suppression immédiate (`rm=true`) ; désactivé = envoi dans la corbeille Jottacloud (`dl=true`, 30 jours).
3. Cliquez sur **Valider**.

---

## Étape 4 : Activer Jottacloud comme emplacement de sauvegarde

1. Ouvrez **Paramètres → Système → Sauvegardes → Paramètres de sauvegarde**.
2. Sous **Emplacements**, activez votre entrée **Jottacloud (…)**.
3. Lancez une sauvegarde manuelle (**Sauvegarder maintenant**) et vérifiez dans Jottacloud la présence des fichiers `<nom>.tar` et `<nom>.metadata.json`.

---

## Réauthentification et dépannage

- Si une session expire ou est révoquée, Home Assistant affichera une demande de **Reconfiguration**. Générez un nouveau jeton sur `https://www.jottacloud.com/web/secure` et collez-le ; vos options et sauvegardes existantes sont conservées.
- Pour activer les journaux de débogage dans `configuration.yaml` :

```yaml
logger:
  default: info
  logs:
    custom_components.jottacloud: debug
```
