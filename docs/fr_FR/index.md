# Plugin Bose Smart Soundbar

Ce plugin pilote en local les barres de son Bose de la gamme « Smart » (Smart Soundbar 600, 900, Ultra, et en principe les autres produits compatibles avec l'application Bose) : alimentation, volume, sourdine, source, lecture, mode audio, graves/aigus et autres réglages. Il remonte aussi les informations de lecture (titre, artiste, album, pochette) en temps réel.

## Fonctionnement

La barre expose une API WebSocket sur le port 8082 (celle de l'application Bose). Elle refuse toute commande qui n'est pas accompagnée d'un jeton signé par Bose. Le démon du plugin se connecte donc à **votre compte Bose** (via la bibliothèque [pybose](https://github.com/cavefire/pybose)) pour obtenir ce jeton, le garde sur disque et le renouvelle avant expiration. Toutes les commandes et les informations passent ensuite en local, directement entre Jeedom et la barre.

Le plugin s'abonne aux notifications de la barre : un changement fait à la télécommande ou depuis l'application Bose remonte immédiatement dans Jeedom.

## Prérequis

- Jeedom 4.2 ou plus récent, sous Debian 11 ou plus. Si le Python du système est antérieur à 3.10 (Debian 11), l'installation des dépendances télécharge un Python 3.11 réservé au plugin, sans toucher au Python du système.
- La barre installée avec l'application Bose, et le compte Bose (e-mail + mot de passe) qui la possède.
- Une adresse IP fixe pour la barre (réservation DHCP dans la box).

## Installation et configuration

1. Installez et activez le plugin, puis lancez l'installation des dépendances.
2. Dans la configuration du plugin, saisissez l'e-mail et le mot de passe du compte Bose (le mot de passe est stocké chiffré).
3. Démarrez le démon.
4. Dans *Plugins → Multimédia → Bose Smart Soundbar*, ajoutez un équipement et saisissez l'adresse IP de la barre.

Après la première connexion, le modèle, le numéro de série et le firmware s'affichent sur la page de l'équipement. Les listes des sources et des modes audio se remplissent avec ce que la barre déclare.

## Commandes

| Infos | Actions |
|---|---|
| Connectée, Alimentation, État alimentation | Allumer, Éteindre |
| Volume, Sourdine | Régler le volume, Volume +, Volume -, Sourdine on/off |
| Statut lecture, Source, Titre, Artiste, Album, Pochette | Lecture, Pause, Suivant, Précédent |
| Mode audio, Format audio | Source TV, Choisir la source, Choisir le mode audio |
| Graves, Aigus, Canal central, Caisson de basses, Surround, Hauteur | Régler … (un curseur par réglage) |
| Nom, Firmware | Rafraîchir |

Les réglages audio non pris en charge par un modèle sont simplement ignorés.

## Dépannage

- **« Connexion au compte Bose impossible »** : vérifiez l'e-mail et le mot de passe. Après un échec, le démon attend 10 minutes avant de réessayer, pour ne pas bloquer le compte.
- **La barre reste « non connectée »** : vérifiez que Jeedom joint `https://<ip>:8082` (même réseau, pas d'isolation Wi-Fi).
- Passez le log du plugin en *Debug* pour voir tous les messages échangés avec la barre (le jeton y est masqué).
