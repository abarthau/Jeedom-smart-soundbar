# Plugin Bose Smart Soundbar

Ce plugin pilote en local les barres de son Bose de la gamme « Smart » : alimentation, volume, sourdine, source, lecture, mode audio, graves/aigus et autres réglages. Il remonte aussi les informations de lecture (titre, artiste, album, pochette) en temps réel.

> Plugin communautaire, indépendant : il n'est ni développé, ni soutenu, ni approuvé par Bose Corporation. « Bose » et « Smart Soundbar » sont des marques de Bose Corporation.

## Modèles compatibles

| Modèle | Statut |
|---|---|
| Bose Smart Soundbar 600 | Testé |
| Bose Smart Soundbar 900, Smart Ultra Soundbar, Smart Soundbar (2024) | Même API, non testé |
| Autres produits gérés par l'application Bose (enceintes Home Speaker, Portable Smart Speaker…) | Probablement compatibles, non testés |

Les anciens produits **SoundTouch** utilisent une autre API et ne sont **pas** compatibles. Si vous testez un autre modèle, un retour sur le forum ou dans les [issues GitHub](https://github.com/abarthau/Jeedom-smart-soundbar/issues) est le bienvenu.

## Fonctionnement

La barre expose une API WebSocket sur le port 8082 (celle de l'application Bose). Elle refuse toute commande qui n'est pas accompagnée d'un jeton signé par Bose. Le démon du plugin se connecte donc à **votre compte Bose** (via la bibliothèque [pybose](https://github.com/cavefire/pybose)) pour obtenir ce jeton, puis le renouvelle avant expiration. Toutes les commandes et les informations passent ensuite en local, directement entre Jeedom et la barre.

Le plugin s'abonne aux notifications de la barre : un changement fait à la télécommande ou depuis l'application Bose remonte immédiatement dans Jeedom.

## Confidentialité et sécurité

- L'e-mail et le mot de passe ne sont envoyés qu'aux serveurs d'authentification de Bose, pour obtenir le jeton.
- Le mot de passe et les jetons sont stockés **chiffrés** dans la configuration de Jeedom, jamais dans un fichier.
- Les logs masquent le mot de passe et les jetons, même en mode Debug.
- Une fois le jeton obtenu, aucune donnée ne transite par Internet : le pilotage est local.

## Prérequis

- Jeedom 4.2 ou plus récent, sous Debian 11 ou plus. Si le Python du système est antérieur à 3.10 (Debian 11), l'installation des dépendances télécharge un Python 3.11 réservé au plugin, sans toucher au Python du système.
- La barre installée avec l'application Bose, et le compte Bose (e-mail + mot de passe) qui la possède.
- Une adresse IP fixe pour la barre (réservation DHCP dans la box).
- Jeedom et la barre sur le même réseau local (port TCP 8082 joignable).

## Installation et configuration

1. Installez et activez le plugin, puis lancez l'installation des dépendances.
2. Dans la configuration du plugin, saisissez l'e-mail et le mot de passe du compte Bose.
3. Démarrez le démon.
4. Dans *Plugins → Multimédia → Bose Smart Soundbar*, ajoutez un équipement et saisissez l'adresse IP de la barre.

![Page de configuration du plugin : plugin actif, dépendances et démon OK](../images/configuration-plugin.png)

*Le résultat attendu : plugin actif, dépendances et démon au vert.*

Après la première connexion, le modèle, le numéro de série et le firmware s'affichent sur la page de l'équipement :

![Page de l'équipement : adresse IP, widget télécommande et informations de la barre](../images/capture-install-4-equipement.png)

Les listes des sources et des modes audio se remplissent avec ce que la barre déclare.

Options de la configuration du plugin :

- **Port interne du démon** (55121 par défaut) : à changer seulement en cas de conflit avec un autre plugin.
- **Rafraîchissement complet** (300 s par défaut) : les changements arrivent en temps réel ; ce délai sert de filet de sécurité.

## Widget télécommande

Par défaut, l'équipement s'affiche sur le dashboard sous forme de télécommande :

- bouton marche/arrêt (vert allumé, rouge éteint), source en cours avec un voyant de connexion, bouton *Source TV* ;
- pochette, titre, artiste et album du morceau en cours ;
- précédent, lecture/pause, suivant ;
- sourdine, volume -/+, curseur de volume ;
- listes de choix de la source et du mode audio.

Tout se met à jour en temps réel. Le widget s'adapte aux thèmes clair et sombre de Jeedom. Pour revenir au widget standard de Jeedom (une tuile par commande), décochez **Widget télécommande** sur la page de l'équipement.

## Commandes

| Infos | Actions |
|---|---|
| Connectée, Alimentation, État alimentation | Allumer, Éteindre |
| Volume, Sourdine | Régler le volume, Volume +, Volume -, Sourdine on/off |
| Statut lecture, Source, Titre, Artiste, Album, Pochette | Lecture, Pause, Suivant, Précédent |
| Mode audio, Format audio | Source TV, Choisir la source, Choisir le mode audio |
| Graves, Aigus, Canal central, Caisson de basses, Surround, Hauteur | Régler … (un curseur par réglage) |
| Nom, Firmware | Rafraîchir |

Les réglages audio non pris en charge par un modèle sont simplement ignorés. Les commandes de réglage audio sont masquées par défaut : affichez celles qui vous intéressent dans l'onglet *Commandes*.

Exemple de scénario : quand la TV s'allume, allumer la barre, choisir *Source TV* et régler le volume à 30.

## Dépannage

- **Les dépendances ne s'installent pas** : consultez le log `boseSoundbar_update`. L'installation télécharge des paquets depuis Internet (PyPI et, sous Debian 11, un Python 3.11) : Jeedom doit avoir accès à Internet.
- **Le démon ne démarre pas** : vérifiez que les dépendances sont OK et que l'e-mail et le mot de passe sont renseignés, puis consultez le log `boseSoundbard`.
- **« Connexion au compte Bose impossible »** : vérifiez l'e-mail et le mot de passe en vous connectant à l'application Bose. Après un échec, le démon attend 10 minutes avant de réessayer, pour ne pas bloquer le compte.
- **La barre reste « non connectée »** : vérifiez que Jeedom joint `https://<ip>:8082` (même réseau, pas d'isolation Wi-Fi) et que l'adresse IP de la barre n'a pas changé.
- **Une info reste vide** : passez le log en *Debug* ; il montre tous les messages échangés avec la barre. Joignez l'extrait correspondant à votre demande d'aide.

## Support

Posez vos questions sur le [forum Jeedom](https://community.jeedom.com) (catégorie *Plugins → Multimédia*), ou ouvrez une [issue GitHub](https://github.com/abarthau/Jeedom-smart-soundbar/issues) pour un bug, avec le log `boseSoundbard` en mode Debug.
