<p align="center"><img src="plugin_info/boseSoundbar_icon.png" width="120" alt="Icône du plugin"></p>

# Jeedom – Bose Smart Soundbar

[![Licence GPL v3](https://img.shields.io/badge/licence-GPL%20v3-blue.svg)](LICENSE)
![Jeedom 4.2+](https://img.shields.io/badge/Jeedom-4.2%2B-green.svg)
![Debian 11+](https://img.shields.io/badge/Debian-11%2B-red.svg)

Plugin Jeedom gratuit pour piloter en local les barres de son **Bose Smart Soundbar** (600, 900, Ultra) : alimentation, volume, sourdine, sources, lecture, mode audio, réglages audio, et informations de lecture (titre, artiste, pochette) en temps réel.

📖 **Documentation : https://abarthau.github.io/Jeedom-smart-soundbar/fr_FR/**

## Fonctionnement

La barre n'accepte les commandes locales qu'avec un jeton du compte Bose : le démon s'authentifie avec votre compte (via [pybose](https://github.com/cavefire/pybose)), puis dialogue directement avec la barre sur le réseau local (WebSocket `wss://<ip>:8082`). Il s'abonne aux notifications de la barre : les changements faits à la télécommande ou dans l'application Bose remontent instantanément.

Le mot de passe et les jetons sont stockés chiffrés dans la configuration de Jeedom et masqués dans les logs.

## Installation


Comptez 5 minutes. Il n'y a **aucune dépendance** à installer.

### Étape 1 – Autoriser les sources GitHub (une seule fois)

Menu **Réglages → Système → Configuration**, onglet **Mises à jour/Market**, section **GitHub** : cochez **Activer GitHub** (le token est inutile, le dépôt est public), puis **Sauvegarder**.

<p align="center"><img src="docs/images/capture-install-1-github.png" alt="Activer GitHub dans la configuration de Jeedom"></p>

### Étape 2 – Ajouter le plugin

Menu **Plugins → Gestion des plugins**, bouton **Plugins**, source **GitHub** :

| Champ | Valeur |
|---|---|
| ID logique du plugin | `boseSoundbar` |
| Utilisateur ou organisation | `abarthau` |
| Nom du dépôt | `Jeedom-smart-soundbar` |
| Branche | `main` (stable) ou `beta` |

Ensuite : activer le plugin, installer les dépendances, saisir l'e-mail et le mot de passe du compte Bose, démarrer le démon, puis ajouter un équipement avec l'adresse IP de la barre. Détails dans la [documentation](https://abarthau.github.io/Jeedom-smart-soundbar/fr_FR/).

## Signaler un problème

Ouvrez une [issue](https://github.com/abarthau/Jeedom-smart-soundbar/issues) en indiquant le modèle de la barre, la version de Debian, et l'extrait du log `boseSoundbard` en mode Debug.

## Structure du dépôt

```
plugin_info/      info.json, installation, page de configuration, icône
core/class/       classe PHP du plugin (équipements, commandes, démon)
core/php/         point d'entrée des messages du démon
desktop/          page de gestion des équipements
resources/        démon Python (boseSoundbard) et installation des dépendances
docs/             documentation (publiée par GitHub Pages)
```

Branches : `main` = stable, `beta` = versions en test.

## Licence et mentions

Ce plugin est distribué sous licence [GNU GPL v3 ou ultérieure](LICENSE). Il s'appuie sur [pybose](https://github.com/cavefire/pybose), lui aussi sous GPL-3.0.

Plugin communautaire, indépendant : il n'est ni développé, ni soutenu, ni approuvé par Bose Corporation. « Bose » et « Smart Soundbar » sont des marques de Bose Corporation.
