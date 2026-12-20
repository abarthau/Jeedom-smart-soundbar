<p align="center"><img src="plugin_info/boseSoundbar_icon.png" width="120" alt="Icône du plugin"></p>

<h1 align="center">Jeedom – Bose Smart Soundbar</h1>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-GPL%20v3-blue.svg" alt="Licence GPL v3"></a>
  <img src="https://img.shields.io/badge/Jeedom-4.2%2B-green.svg" alt="Jeedom 4.2+">
  <img src="https://img.shields.io/badge/Debian-11%2B-red.svg" alt="Debian 11+">
  <a href="https://github.com/abarthau/Jeedom-smart-soundbar/releases"><img src="https://img.shields.io/github/v/tag/abarthau/Jeedom-smart-soundbar?label=version" alt="Version"></a>
</p>

<p align="center">
  Plugin Jeedom <b>gratuit</b> pour piloter <b>en local</b> les barres de son Bose Smart Soundbar<br>
  et suivre leur état en temps réel.<br>
  📖 <a href="https://abarthau.github.io/Jeedom-smart-soundbar/fr_FR/">Documentation complète</a>
</p>

---

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Comment ça marche](#comment-ça-marche)
- [Prérequis](#prérequis)
- [Installation depuis GitHub (hors Market)](#installation-depuis-github-hors-market)
- [Mettre à jour, changer de branche](#mettre-à-jour-changer-de-branche)
- [Dépannage rapide](#dépannage-rapide)
- [Signaler un problème](#signaler-un-problème)
- [Pour les développeurs](#pour-les-développeurs)
- [Licence et mentions](#licence-et-mentions)

## Fonctionnalités

<img src="docs/images/widget.svg" width="280" align="right" alt="Aperçu du widget télécommande">

- **Marche / arrêt**, passage rapide sur l'entrée **TV**
- **Volume** (curseur, +/−) et **sourdine**
- **Lecture** : lecture, pause, précédent, suivant
- **Source** (Spotify, Bluetooth, TV…) et **mode audio** (Dialogue…)
- **Réglages audio** : graves, aigus, centre, caisson, surround, hauteur
- **Infos en temps réel** : titre, artiste, album, pochette, format audio
- **Widget télécommande** prêt à l'emploi sur le dashboard et en mobile
- Toutes les commandes sont utilisables dans les **scénarios**

Modèles : Smart Soundbar **600** (testé), 900 et Ultra (même protocole, non testés).

<br clear="right">

## Comment ça marche

<p align="center"><img src="docs/images/architecture.svg" alt="Schéma : Jeedom dialogue en local avec la barre, le compte Bose ne sert qu'au jeton"></p>

La barre n'accepte les commandes locales qu'accompagnées d'un jeton de votre compte Bose. Le démon du plugin :

1. se connecte une fois à votre compte Bose (via [pybose](https://github.com/cavefire/pybose)) pour obtenir ce jeton, puis le renouvelle tout seul ;
2. ouvre une connexion **directe** et permanente avec la barre sur votre réseau (WebSocket `wss://<ip>:8082`) ;
3. reçoit les notifications de la barre : un changement fait à la télécommande Bose, dans l'application ou par la TV apparaît **immédiatement** dans Jeedom.

🔒 Le mot de passe et les jetons sont stockés **chiffrés** dans la configuration Jeedom et **masqués** dans les logs. Aucune commande ne passe par le cloud.

## Prérequis

| | |
|---|---|
| **Jeedom** | 4.2 ou plus récent |
| **Système** | Debian 11 (bullseye) ou plus récent. Sur Debian 11, un Python 3.11 dédié est installé automatiquement avec les dépendances. |
| **Barre de son** | Configurée avec l'application Bose, sur le même réseau que Jeedom |
| **Compte Bose** | L'e-mail et le mot de passe utilisés dans l'application Bose |
| **Réseau** | Une adresse IP fixe pour la barre (réservation DHCP dans votre box) recommandée |

## Installation depuis GitHub (hors Market)

Tant que le plugin n'est pas sur le Market, Jeedom sait l'installer directement depuis ce dépôt. Comptez 10 minutes, dont la majorité pour l'installation des dépendances.

> 💡 Une fois le plugin publié sur le Market, il suffira de chercher « Bose Smart Soundbar » dans *Plugins → Gestion des plugins → Market*.

### Étape 1 – Autoriser les sources GitHub (une seule fois)

Menu **Réglages → Système → Configuration**, onglet **Mises à jour/Market** :

1. dans le cadre *Configuration des dépôts*, ouvrez l'onglet **Github** ;
2. cochez **Activer Github**. Laissez les autres champs vides : le token ne sert que pour un dépôt privé, et les champs « core Jeedom » ne concernent pas les plugins ;
3. cliquez sur **Sauvegarder**.

<p align="center"><img src="docs/images/capture-install-1-github.png" alt="Onglet Github de la configuration des dépôts, case Activer Github cochée"></p>

### Étape 2 – Ajouter le plugin

Menu **Plugins → Gestion des plugins** :

1. cliquez sur le bouton **Plugins** en haut de la page : la fenêtre *Ajouter un plugin* s'ouvre ;
2. dans **Type de source**, choisissez **Github** ;
3. renseignez les champs **exactement** comme ci-dessous (attention aux majuscules) et laissez le token vide ;
4. cliquez sur **Sauvegarder**. Jeedom télécharge alors le plugin.

| Champ | Valeur |
|---|---|
| ID logique du plugin | `boseSoundbar` |
| Utilisateur ou organisation du dépôt | `abarthau` |
| Nom du dépôt | `Jeedom-smart-soundbar` |
| Branche | `main` (stable), ou `beta` pour tester les nouveautés |

<p align="center"><img src="docs/images/capture-install-2-source.png" alt="Fenêtre Ajouter un plugin, source Github, champs remplis"></p>

> ℹ️ Jeedom affiche un avertissement rouge : l'équipe Jeedom n'assure pas l'assistance des plugins installés hors Market, et une installation hors Market peut faire perdre l'assistance officielle (selon votre offre Jeedom). Pour ce plugin, le support se fait sur [les issues GitHub](https://github.com/abarthau/Jeedom-smart-soundbar/issues).

> ⚠️ L'ID logique doit être `boseSoundbar` (B majuscule, sans espace). Une autre valeur installe le plugin dans un mauvais dossier et il ne fonctionnera pas.

Si le plugin n'apparaît pas tout de suite, actualisez la page (F5).

### Étape 3 – Activer et configurer

Cliquez sur la tuile **Bose Smart Soundbar** dans *Gestion des plugins*, puis, **dans cet ordre** :

1. cadre **État** : cliquez sur **Activer** (le statut passe à *Actif*) ;
2. cadre **Configuration** : saisissez l'**adresse e-mail** et le **mot de passe** de votre compte Bose, puis cliquez sur **Sauvegarder** en haut à droite du cadre ;
3. cadre **Dépendances** : cliquez sur **Relancer** et attendez le statut **OK** (5 à 15 minutes, surtout sur Debian 11) ;
4. cadre **Démon** : cliquez sur ▶ **(Re)Démarrer** et vérifiez que *Statut* et *Configuration* sont **OK**. Laissez la *gestion automatique* activée.

<p align="center"><img src="docs/images/configuration-plugin.png" alt="Page de configuration du plugin : plugin actif, dépendances et démon OK"></p>
<p align="center"><i>Le résultat attendu : plugin actif, dépendances et démon au vert.</i></p>

Les champs *Port interne du démon* (55121) et *Rafraîchissement complet* (300 s) peuvent rester à leur valeur par défaut.

### Étape 4 – Créer l'équipement

Menu **Plugins → Multimédia → Bose Smart Soundbar** :

1. cliquez sur **Ajouter** et donnez un nom (par exemple « Barre de son ») ;

<p align="center"><img src="docs/images/capture-install-4-ajouter.png" width="560" alt="Page du plugin : bouton Ajouter et équipement Barre de son"></p>

2. choisissez l'**objet parent**, cochez *Activer* et *Visible*, puis saisissez l'**adresse IP** de la barre ;
3. cliquez sur **Sauvegarder** en haut à droite.

<p align="center"><img src="docs/images/capture-install-4-equipement.png" alt="Page de l'équipement : adresse IP, widget télécommande et informations de la barre"></p>

Quelques secondes plus tard, le cadre *Informations* affiche le modèle, le nom Bose, le numéro de série, le firmware et l'identifiant de la barre : la connexion fonctionne. Le widget apparaît sur le dashboard. Décochez *Widget télécommande* si vous préférez l'affichage standard de Jeedom.

> 🔎 **Trouver l'adresse IP de la barre** : les informations de l'appareil dans l'application Bose, ou la liste des appareils connectés de votre box.

## Mettre à jour, changer de branche

- **Mettre à jour** : *Réglages → Système → Centre de mise à jour*, puis **Vérifier les mises à jour** et mettre à jour *Bose Smart Soundbar*. Relancez ensuite le démon si Jeedom ne le fait pas.
- **Changer de branche** (`main` ↔ `beta`) : dans *Gestion des plugins*, ouvrez le plugin et modifiez la branche dans le cadre de la source GitHub, sauvegardez, puis lancez la mise à jour.
- **Passer à la version Market** plus tard : supprimez le plugin installé depuis GitHub, puis installez-le depuis le Market. Recréez ensuite vos équipements, car leurs identifiants changent.

## Dépannage rapide

| Symptôme | Que faire |
|---|---|
| Dépendances en erreur | Consultez le log `boseSoundbar_update`. Vérifiez l'accès Internet de Jeedom et relancez l'installation. |
| Démon NOK | Vérifiez l'e-mail et le mot de passe Bose, puis le log `boseSoundbard` (passez-le en *Debug* dans *Configuration → Logs*). |
| « Connexion au compte Bose impossible » | Testez le compte dans l'application Bose. Après un échec, le plugin attend 10 minutes avant de réessayer, pour ne pas faire bloquer le compte. |
| Équipement « non connecté » | Vérifiez l'IP et que la barre répond au ping depuis Jeedom. Le port 8082 ne doit pas être filtré. |
| Rien ne se met à jour | Cliquez sur la commande *Rafraîchir*, puis redémarrez le démon. |

Plus de détails dans la [documentation](https://abarthau.github.io/Jeedom-smart-soundbar/fr_FR/).

## Signaler un problème

Ouvrez une [issue](https://github.com/abarthau/Jeedom-smart-soundbar/issues) en indiquant :

- le modèle de la barre et sa version de firmware ;
- la version de Jeedom et de Debian ;
- l'extrait du log `boseSoundbard` en mode *Debug* (les jetons y sont déjà masqués).

## Pour les développeurs

```
plugin_info/      info.json, installation, page de configuration, icône
core/class/       classe PHP du plugin (équipements, commandes, démon)
core/php/         point d'entrée des messages du démon
core/template/    widget télécommande
desktop/          page de gestion des équipements
resources/        démon Python (boseSoundbard) et installation des dépendances
docs/             documentation et illustrations (publiées par GitHub Pages)
```

Branches : `main` = stable, `beta` = versions en test. Les contributions sont les bienvenues : proposez vos modifications sur `beta`.

## Licence et mentions

Ce plugin est distribué sous licence [GNU GPL v3 ou ultérieure](LICENSE). Il s'appuie sur [pybose](https://github.com/cavefire/pybose), lui aussi sous GPL-3.0.

Plugin communautaire et indépendant : il n'est ni développé, ni soutenu, ni approuvé par Bose Corporation. « Bose » et « Smart Soundbar » sont des marques de Bose Corporation.
