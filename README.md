# Windrose-discord-bot

`Windrose-discord-bot` connecte un ou plusieurs serveurs Windrose a un seul bot Discord.

Le projet est volontairement centre sur une base stable :

- serveur Windrose vanilla compatible
- statut serveur
- connexions joueur
- deconnexions joueur
- routage multi-serveurs vers Discord

## Ce que le projet fait aujourd'hui

- recoit des evenements via HTTP sur le bot
- publie ces evenements dans les bons salons Discord
- permet de suivre plusieurs serveurs avec un seul bot
- expose `/sync_structure` pour creer ou resynchroniser la structure Discord
- expose `/server_blueprint` pour verifier la structure et les serveurs suivis
- expose `/verifier_serveur` pour controler l'etat d'un serveur et la version du jeu

## Architecture

- `discord_bot/`
  - bot Discord
  - webhook HTTP
  - routage multi-serveurs
- `bridge/`
  - bridge hote a lancer une fois par serveur Windrose
- `config/`
  - exemple de configuration multi-serveurs
- `docs/`
  - installation et fonctionnalites

## Demarrage rapide

1. configurez le bot Discord dans `.env`
2. copiez `config/servers.example.json`
3. lancez le bot
4. installez un bridge pour chaque serveur Windrose

## Exemple multi-serveurs

Le meme bot peut suivre :

- un serveur `prod`
- un serveur `dev`
- un serveur `event`

Chaque serveur peut :

- publier dans son propre salon
- avoir son propre label
- activer ou couper certains evenements
- verifier et redemarrer la mise a jour du jeu via un agent de controle

## Documentation

- [Installation](docs/INSTALL.md)
- [Fonctionnalites](docs/FEATURES.md)

## Configuration des serveurs

Le bot lit un fichier JSON de configuration via :

```env
BOT_SERVERS_CONFIG=/app/config/servers.json
```

Exemple minimal :

```json
{
  "defaults": {
    "event_channel": "admin-log"
  },
  "servers": [
    {
      "id": "dev",
      "label": "DEV",
      "enabled": true,
      "event_channel": "admin-log"
    },
    {
      "id": "prod",
      "label": "PROD",
      "enabled": true,
      "event_channel": "etat-du-serveur"
    }
  ]
}
```

Le nom du serveur Discord, les salons et les labels restent personnalisables par l'admin.

## Variables d'environnement utiles

- `DISCORD_TOKEN`
- `DISCORD_GUILD_ID`
- `BOT_SERVERS_CONFIG`
- `BOT_WEBHOOK_BIND`
- `BOT_WEBHOOK_PORT`
- `ENABLE_WEBHOOK_SERVER`
- `ENABLE_STRUCTURE_COMMANDS`

## Portee actuelle

Cette version publique ne cherche pas a :

- modifier l'inventaire d'un joueur
- injecter du loot
- installer des mods cote serveur
- faire du reverse engineering runtime

Le but est d'avoir une integration Discord propre, stable et partageable.
