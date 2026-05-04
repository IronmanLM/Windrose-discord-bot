# Installation

## 1. Bot Discord

### Prerequis

- Python 3.11+ ou Docker
- un bot Discord
- un serveur Discord

### Variables d'environnement

Copiez `.env.example` vers `.env` puis remplissez :

- `DISCORD_TOKEN`
- `DISCORD_GUILD_ID`
- `BOT_SERVERS_CONFIG`
- `CONTROL_API_BASE_URL`
- `CONTROL_API_TOKEN`

### Configuration serveurs

Copiez `config/servers.example.json` vers votre fichier cible, par exemple :

```bash
mkdir -p config
cp config/servers.example.json config/servers.json
```

Puis pointez le bot dessus :

```env
BOT_SERVERS_CONFIG=/app/config/servers.json
```

### Lancement local

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python /home/mikael/windrose/discord_bot/main.py
```

### Lancement Docker

```bash
docker build -t windrose-discord-bot:latest /home/mikael/windrose
docker run -d \
  --name discord-bot \
  --add-host host.docker.internal:host-gateway \
  --env-file /home/mikael/windrose/.env \
  -v /home/mikael/windrose/config:/app/config:ro \
  windrose-discord-bot:latest
```

## 2. Bridge serveur

Un bridge = un serveur Windrose.

### Fichiers a installer

- `bridge/windrose_log_bridge.py`
- `bridge/windrose-log-bridge@.service`

### Exemple de fichier d'instance

Fichier :

- `/etc/windrose-discord-bot/dev.env`

Contenu :

```env
WINDROSE_SERVER_ID=dev
WINDROSE_CONTAINER_NAME=windrose-new
WINDROSE_WEBHOOK_URL=http://127.0.0.1:8787/windrose/events
WINDROSE_SERVER_DESCRIPTION_PATH=/srv/path/to/ServerDescription.json
WINDROSE_LOG_PATH=/srv/path/to/R5.log
WINDROSE_BRIDGE_STATE_PATH=/var/lib/windrose-discord-bot/dev-state.json
WINDROSE_BRIDGE_POLL_INTERVAL=2
```

### Activation

```bash
install -D -m 0755 bridge/windrose_log_bridge.py /usr/local/lib/windrose-discord-bot/windrose_log_bridge.py
install -D -m 0644 bridge/windrose-log-bridge@.service /etc/systemd/system/windrose-log-bridge@.service
mkdir -p /etc/windrose-discord-bot
mkdir -p /var/lib/windrose-discord-bot
systemctl daemon-reload
systemctl enable --now windrose-log-bridge@dev
```

## 3. Plusieurs serveurs

Le meme bot peut gerer plusieurs serveurs.

Exemple :

- `dev`
- `prod`
- `event`

Il suffit :

- d'ajouter ces serveurs dans `servers.json`
- de creer un fichier d'env bridge par serveur
- d'activer une instance systemd par serveur

Exemple :

```bash
systemctl enable --now windrose-log-bridge@dev
systemctl enable --now windrose-log-bridge@prod
systemctl enable --now windrose-log-bridge@event
```

## 4. Agent de controle

La commande `/verifier_serveur` passe par un agent de controle cote hote.

### Fichiers a installer

- `control/windrose_control_agent.py`
- `control/windrose-control-agent.service`

### Variables d'environnement de l'agent

Fichier :

- `/etc/windrose-discord-bot/control.env`

Exemple :

```env
WINDROSE_CONTROL_TOKEN=change_me
WINDROSE_CONTROL_CONFIG=/etc/windrose-discord-bot/control.json
WINDROSE_CONTROL_BIND=0.0.0.0
WINDROSE_CONTROL_PORT=8791
WINDROSE_CONTROL_TIMEOUT_SECONDS=180
WINDROSE_CONTROL_POLL_INTERVAL_SECONDS=5
```

### Configuration docker

Exemple :

```json
{
  "servers": [
    {
      "id": "prod",
      "control": {
        "backend": "docker",
        "container_name": "windrose-enligne2",
        "app_id": 4129620,
        "appmanifest_path": "/home/steam/windrose/WindowsServer/steamapps/appmanifest_4129620.acf"
      }
    }
  ]
}
```

### Configuration hors Docker

Exemple :

```json
{
  "servers": [
    {
      "id": "prod",
      "control": {
        "backend": "command",
        "running_command": "/usr/local/bin/windrose-status prod",
        "installed_build_command": "/usr/local/bin/windrose-build-installed prod",
        "latest_build_command": "/usr/local/bin/windrose-build-latest prod",
        "update_command": "/usr/local/bin/windrose-update prod",
        "restart_command": "/usr/local/bin/windrose-restart prod"
      }
    }
  ]
}
```

### Activation

```bash
install -D -m 0755 control/windrose_control_agent.py /usr/local/lib/windrose-discord-bot/windrose_control_agent.py
install -D -m 0644 control/windrose-control-agent.service /etc/systemd/system/windrose-control-agent.service
systemctl daemon-reload
systemctl enable --now windrose-control-agent.service
```
