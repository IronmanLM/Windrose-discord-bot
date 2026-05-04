# Fonctionnalites

## Vue d'ensemble

`Windrose-discord-bot` se compose de deux briques :

- un bot Discord qui recoit des evenements et les publie dans les bons salons ;
- un ou plusieurs bridges hote qui surveillent chaque serveur Windrose et envoient les evenements au bot.

Le serveur de jeu peut rester vanilla. Aucun mod n'est requis pour la base :

- serveur en ligne
- serveur hors ligne
- connexion joueur
- deconnexion joueur

## Fonctionnalites du bot

### Webhook d'evenements

Role :

- recoit les evenements HTTP sur `/windrose/events`
- route ces evenements vers le bon serveur logique
- publie le message dans le salon configure

Activation :

- `ENABLE_WEBHOOK_SERVER=true`

Desactivation :

- `ENABLE_WEBHOOK_SERVER=false`

### Synchronisation de structure Discord

Role :

- cree ou met a jour les roles, categories et salons de reference
- expose les commandes `/sync_structure` et `/server_blueprint`

Activation :

- `ENABLE_STRUCTURE_COMMANDS=true`

Desactivation :

- `ENABLE_STRUCTURE_COMMANDS=false`

### Commande de verification serveur

Role :

- permet a un membre de demander un controle du serveur ;
- verifie si le conteneur est en ligne ;
- compare la version du jeu installee a la derniere version du jeu disponible ;
- publie le resultat dans le salon du serveur ;
- si le serveur n'est pas a jour, declenche une mise a jour via redemarrage.

Activation :

- activer `control.enabled` pour le serveur dans `servers.json`
- definir `CONTROL_API_BASE_URL`
- definir `CONTROL_API_TOKEN`
- configurer un agent de controle cote hote

Desactivation :

- mettre `control.enabled` a `false`
- ou couper l'agent de controle

## Fonctionnalites par serveur

Chaque serveur defini dans `servers.json` peut :

- etre active ou desactive ;
- publier dans son propre salon ;
- activer ou couper chaque type d'evenement.

Exemple :

```json
{
  "id": "dev",
  "label": "DEV",
  "enabled": true,
  "event_channel": "admin-log",
  "events": {
    "server.online": true,
    "server.offline": true,
    "player.join": true,
    "player.leave": false
  }
}
```

Dans cet exemple :

- le serveur `dev` est actif ;
- tous ses messages vont dans `#admin-log` ;
- les deconnexions joueur sont coupees.

## Fonctionnalites du bridge

### Surveillance conteneur Docker

Role :

- detecte si le conteneur Windrose est monte ou tombe ;
- envoie `server.online` et `server.offline`

### Surveillance du `R5.log`

Role :

- lit les nouvelles lignes sans reparcourir tout le log ;
- detecte `Join succeeded`
- detecte `OnAccountDisconnected`

## Ce que le projet ne fait pas

Cette version publique ne fait pas :

- liaison Discord en jeu ;
- recompenses ou loot ;
- actions admin sur inventaire ;
- modding UE4SS ;
- reverse engineering runtime.
