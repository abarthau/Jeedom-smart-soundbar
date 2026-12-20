# Jeedom – Bose Smart Soundbar

Plugin Jeedom pour piloter en local les barres de son **Bose Smart Soundbar** (600, 900, Ultra) : alimentation, volume, sourdine, sources, lecture, mode audio, réglages audio, et informations de lecture en temps réel.

La barre n'accepte les commandes locales qu'avec un jeton du compte Bose : le démon s'authentifie une fois avec votre compte (via [pybose](https://github.com/cavefire/pybose)), puis dialogue directement avec la barre sur le réseau local (WebSocket `wss://<ip>:8082`).

Documentation : [docs/fr_FR/index.md](docs/fr_FR/index.md)

## Structure

```
plugin_info/      info.json, installation, page de configuration
core/class/       classe PHP du plugin (équipements, commandes, démon)
core/php/         point d'entrée des messages du démon
desktop/          page de gestion des équipements
resources/        démon Python (boseSoundbard) et installation des dépendances
docs/             documentation
```

## Licence

Ce plugin est distribué sous licence [GNU GPL v3 ou ultérieure](LICENSE). Il s'appuie sur [pybose](https://github.com/cavefire/pybose), lui aussi sous GPL-3.0.

## Installation manuelle (sans le Market)

Copiez le dépôt dans `/var/www/html/plugins/boseSoundbar` (le dossier doit porter l'ID du plugin), puis activez-le depuis *Plugins → Gestion des plugins*.

```bash
cd /var/www/html/plugins
git clone <url-du-depot> boseSoundbar
chown -R www-data:www-data boseSoundbar
```
