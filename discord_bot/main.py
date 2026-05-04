from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Any

import discord
from aiohttp import web
from discord.ext import commands
from dotenv import load_dotenv

from spec import GUILD_SPEC


LOG = logging.getLogger("windrose-discord-bot")
load_dotenv()

WEBHOOK_BIND = os.environ.get("BOT_WEBHOOK_BIND", "0.0.0.0")
WEBHOOK_PORT = int(os.environ.get("BOT_WEBHOOK_PORT", "8787"))
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVERS_CONFIG_PATH = os.environ.get("BOT_SERVERS_CONFIG", os.path.join(ROOT_DIR, "config", "servers.json"))
ENABLE_WEBHOOK_SERVER = os.environ.get("ENABLE_WEBHOOK_SERVER", "true").lower() in {"1", "true", "yes", "on"}
ENABLE_STRUCTURE_COMMANDS = os.environ.get("ENABLE_STRUCTURE_COMMANDS", "true").lower() in {
    "1",
    "true",
    "yes",
    "on",
}
KNOWN_EVENT_NAMES = {
    "server.online",
    "server.offline",
    "player.join",
    "player.leave",
}


def bullet(label: str, value: Any) -> str:
    return f"- **{label}** : {value}"


def load_servers_config() -> dict[str, Any]:
    config_path = SERVERS_CONFIG_PATH
    if not os.path.exists(config_path):
        example_path = os.path.join(ROOT_DIR, "config", "servers.example.json")
        if os.path.exists(example_path):
            config_path = example_path

    try:
        with open(config_path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except FileNotFoundError as exc:
        raise RuntimeError(
            f"Configuration serveurs introuvable: {SERVERS_CONFIG_PATH}. "
            "Creez ce fichier a partir de config/servers.example.json."
        ) from exc
    except ValueError as exc:
        raise RuntimeError(f"Configuration serveurs invalide: {config_path}") from exc

    defaults = payload.get("defaults", {}) if isinstance(payload, dict) else {}
    servers = payload.get("servers", []) if isinstance(payload, dict) else []
    if not isinstance(defaults, dict) or not isinstance(servers, list):
        raise RuntimeError(f"Configuration serveurs invalide dans {config_path}")

    server_map: dict[str, dict[str, Any]] = {}
    for raw_server in servers:
        if not isinstance(raw_server, dict):
            continue
        server_id = str(raw_server.get("id", "")).strip()
        if not server_id:
            continue
        server_map[server_id] = raw_server

    if not server_map:
        raise RuntimeError(f"Aucun serveur configure dans {config_path}")

    return {
        "defaults": defaults,
        "servers": server_map,
    }


SERVER_CONFIG = load_servers_config()


def build_permissions(flags: dict[str, bool]) -> discord.Permissions:
    permissions = discord.Permissions.none()
    permissions.update(**flags)
    return permissions


def build_overwrites(
    guild: discord.Guild,
    role_map: dict[str, discord.Role],
    overwrites_spec: dict[str, dict[str, bool]] | None,
) -> dict[discord.abc.Snowflake, discord.PermissionOverwrite]:
    overwrites: dict[discord.abc.Snowflake, discord.PermissionOverwrite] = {}
    if not overwrites_spec:
        return overwrites

    for target_name, flags in overwrites_spec.items():
        if target_name == "@everyone":
            target = guild.default_role
        else:
            target = role_map.get(target_name)
            if target is None:
                raise RuntimeError(f"Role introuvable pour overwrite: {target_name}")
        overwrites[target] = discord.PermissionOverwrite(**flags)
    return overwrites


def get_text_channel(category: discord.CategoryChannel, name: str) -> discord.TextChannel | None:
    for channel in category.text_channels:
        if channel.name == name:
            return channel
    return None


def get_voice_channel(category: discord.CategoryChannel, name: str) -> discord.VoiceChannel | None:
    for channel in category.voice_channels:
        if channel.name == name:
            return channel
    return None


def normalize_event(event: dict[str, Any]) -> tuple[str | None, str]:
    raw_name = str(event.get("event", "")).strip()
    server_id = str(event.get("serverId", "")).strip() or None
    if raw_name in KNOWN_EVENT_NAMES:
        return server_id, raw_name

    prefix, sep, suffix = raw_name.partition(".")
    if sep and suffix in KNOWN_EVENT_NAMES and not server_id:
        return prefix, suffix

    return server_id, raw_name


def resolve_server_config(server_id: str | None) -> tuple[str, dict[str, Any]]:
    servers = SERVER_CONFIG["servers"]
    if server_id and server_id in servers:
        return server_id, servers[server_id]
    if len(servers) == 1:
        only_id = next(iter(servers))
        return only_id, servers[only_id]
    raise RuntimeError(f"Serveur introuvable pour l'evenement: {server_id or 'n/a'}")


def is_event_enabled(server_cfg: dict[str, Any], event_name: str) -> bool:
    if not bool(server_cfg.get("enabled", True)):
        return False
    server_events = server_cfg.get("events", {})
    defaults_events = SERVER_CONFIG.get("defaults", {}).get("events", {})

    if isinstance(server_events, dict) and event_name in server_events:
        return bool(server_events[event_name])
    if isinstance(defaults_events, dict) and event_name in defaults_events:
        return bool(defaults_events[event_name])
    return True


def resolve_channel_name(server_cfg: dict[str, Any], event_name: str) -> str:
    channels = server_cfg.get("channels", {})
    if isinstance(channels, dict) and event_name in channels:
        return str(channels[event_name])

    event_channel = str(server_cfg.get("event_channel", "")).strip()
    if event_channel:
        return event_channel

    default_channel = str(SERVER_CONFIG.get("defaults", {}).get("event_channel", "")).strip()
    if default_channel:
        return default_channel

    raise RuntimeError(f"Aucun salon configure pour l'evenement {event_name}")


def server_label(server_id: str, server_cfg: dict[str, Any]) -> str:
    return str(server_cfg.get("label", "")).strip() or server_id.upper()


def format_event_message(event_name: str, event: dict[str, Any], server_id: str, server_cfg: dict[str, Any]) -> str:
    label = server_label(server_id, server_cfg)
    server_name = str(event.get("serverName", "Windrose")).strip() or "Windrose"
    player_name = str(event.get("name", "Inconnu")).strip() or "Inconnu"
    farewell_reason = str(event.get("farewellReason", "")).strip()
    player_count = event.get("playerCount")
    max_players = event.get("maxPlayerCount")

    if event_name == "server.online":
        return "\n".join(
            [
                f"**[{label}] Serveur en ligne**",
                bullet("Serveur", server_name),
            ]
        )

    if event_name == "server.offline":
        return "\n".join(
            [
                f"**[{label}] Serveur hors ligne**",
                bullet("Serveur", server_name),
            ]
        )

    if event_name == "player.join":
        details = [
            f"**[{label}] Connexion joueur**",
            bullet("Joueur", player_name),
            bullet("Serveur", server_name),
        ]
        if player_count is not None and max_players is not None:
            details.append(bullet("Population", f"`{player_count}/{max_players}`"))
        return "\n".join(details)

    if event_name == "player.leave":
        details = [
            f"**[{label}] Deconnexion joueur**",
            bullet("Joueur", player_name),
            bullet("Serveur", server_name),
        ]
        if farewell_reason:
            details.append(bullet("Raison", farewell_reason))
        if player_count is not None and max_players is not None:
            details.append(bullet("Population", f"`{player_count}/{max_players}`"))
        return "\n".join(details)

    return json.dumps(event, ensure_ascii=False)


async def send_event_to_channel(guild: discord.Guild, channel_name: str, message: str) -> None:
    channel = discord.utils.get(guild.text_channels, name=channel_name)
    if channel is None:
        raise RuntimeError(f"Salon introuvable: {channel_name}")
    LOG.info("Publication Discord vers #%s", channel_name)
    await channel.send(message)


class WindroseDiscordBot(commands.Bot):
    def __init__(self, guild_id: int, command_prefix: str) -> None:
        intents = discord.Intents.default()
        intents.guilds = True
        intents.message_content = False
        super().__init__(command_prefix=command_prefix, intents=intents)
        self.guild_id = guild_id
        self.webhook_runner: web.AppRunner | None = None

    async def setup_hook(self) -> None:
        guild_obj = discord.Object(id=self.guild_id)
        self.tree.copy_global_to(guild=guild_obj)
        synced = await self.tree.sync(guild=guild_obj)
        LOG.info("Synced %s command(s) to guild %s", len(synced), self.guild_id)
        if ENABLE_WEBHOOK_SERVER:
            await self.start_webhook_server()

    async def close(self) -> None:
        if self.webhook_runner is not None:
            await self.webhook_runner.cleanup()
            self.webhook_runner = None
        await super().close()

    async def start_webhook_server(self) -> None:
        app = web.Application()
        app["bot"] = self
        app.router.add_post("/windrose/events", handle_windrose_event)
        app.router.add_get("/healthz", handle_healthz)
        self.webhook_runner = web.AppRunner(app)
        await self.webhook_runner.setup()
        site = web.TCPSite(self.webhook_runner, WEBHOOK_BIND, WEBHOOK_PORT)
        await site.start()
        LOG.info("Webhook listener actif sur %s:%s", WEBHOOK_BIND, WEBHOOK_PORT)


bot = WindroseDiscordBot(
    guild_id=int(os.environ["DISCORD_GUILD_ID"]),
    command_prefix=os.environ.get("COMMAND_PREFIX", "!"),
)


@bot.event
async def on_ready() -> None:
    LOG.info("Bot connecte en tant que %s (%s)", bot.user, bot.user.id if bot.user else "n/a")


async def handle_healthz(request: web.Request) -> web.Response:
    return web.json_response({"ok": True})


async def dispatch_windrose_event(bot_obj: WindroseDiscordBot, event: dict[str, Any]) -> None:
    server_id, event_name = normalize_event(event)
    resolved_server_id, server_cfg = resolve_server_config(server_id)

    if event_name not in KNOWN_EVENT_NAMES:
        LOG.info("Evenement ignore: %s", event_name)
        return

    if not is_event_enabled(server_cfg, event_name):
        LOG.info("Evenement desactive pour %s: %s", resolved_server_id, event_name)
        return

    guild = bot_obj.get_guild(bot_obj.guild_id)
    if guild is None:
        guild = await bot_obj.fetch_guild(bot_obj.guild_id)

    channel_name = resolve_channel_name(server_cfg, event_name)
    message = format_event_message(event_name, event, resolved_server_id, server_cfg)
    await send_event_to_channel(guild, channel_name, message)


async def handle_windrose_event(request: web.Request) -> web.Response:
    bot_obj: WindroseDiscordBot = request.app["bot"]
    try:
        event = await request.json()
    except Exception:
        return web.json_response({"ok": False, "error": "invalid json"}, status=400)

    if not isinstance(event, dict):
        return web.json_response({"ok": False, "error": "invalid payload"}, status=400)

    try:
        await dispatch_windrose_event(bot_obj, event)
    except Exception as exc:  # noqa: BLE001
        LOG.exception("Erreur traitement webhook Windrose")
        return web.json_response({"ok": False, "error": str(exc)}, status=500)

    return web.json_response({"ok": True})


async def ensure_roles(guild: discord.Guild) -> tuple[dict[str, discord.Role], list[str]]:
    role_map: dict[str, discord.Role] = {role.name: role for role in guild.roles}
    warnings: list[str] = []

    for role_spec in GUILD_SPEC["roles"]:
        role = role_map.get(role_spec["name"])
        permissions = build_permissions(role_spec["permissions"])
        colour = discord.Colour(role_spec["colour"])

        if role is None:
            role = await guild.create_role(
                name=role_spec["name"],
                permissions=permissions,
                colour=colour,
                hoist=role_spec["hoist"],
                mentionable=role_spec["mentionable"],
                reason="Synchronisation de la structure Discord",
            )
        else:
            await role.edit(
                permissions=permissions,
                colour=colour,
                hoist=role_spec["hoist"],
                mentionable=role_spec["mentionable"],
                reason="Synchronisation de la structure Discord",
            )
        role_map[role.name] = role

    return role_map, warnings


async def ensure_category(
    guild: discord.Guild,
    role_map: dict[str, discord.Role],
    category_spec: dict[str, Any],
) -> discord.CategoryChannel:
    overwrites = build_overwrites(guild, role_map, category_spec.get("overwrites"))
    category = discord.utils.get(guild.categories, name=category_spec["name"])

    if category is None:
        category = await guild.create_category(
            name=category_spec["name"],
            overwrites=overwrites,
            reason="Synchronisation de la structure Discord",
        )
    else:
        await category.edit(
            overwrites=overwrites,
            reason="Synchronisation de la structure Discord",
        )
    return category


async def ensure_channel(
    guild: discord.Guild,
    category: discord.CategoryChannel,
    role_map: dict[str, discord.Role],
    channel_spec: dict[str, Any],
) -> None:
    overwrites = build_overwrites(guild, role_map, channel_spec.get("overwrites"))

    if channel_spec["type"] == "text":
        channel = get_text_channel(category, channel_spec["name"])
        if channel is None:
            await guild.create_text_channel(
                name=channel_spec["name"],
                category=category,
                topic=channel_spec.get("topic"),
                overwrites=overwrites,
                reason="Synchronisation de la structure Discord",
            )
            return

        await channel.edit(
            category=category,
            topic=channel_spec.get("topic"),
            overwrites=overwrites,
            reason="Synchronisation de la structure Discord",
        )
        return

    if channel_spec["type"] == "voice":
        channel = get_voice_channel(category, channel_spec["name"])
        if channel is None:
            await guild.create_voice_channel(
                name=channel_spec["name"],
                category=category,
                overwrites=overwrites,
                reason="Synchronisation de la structure Discord",
            )
            return

        await channel.edit(
            category=category,
            overwrites=overwrites,
            reason="Synchronisation de la structure Discord",
        )
        return

    raise RuntimeError(f"Type de salon inconnu: {channel_spec['type']}")


async def sync_guild_structure(guild: discord.Guild) -> list[str]:
    changes: list[str] = []

    if guild.name != GUILD_SPEC["name"]:
        await guild.edit(name=GUILD_SPEC["name"], reason="Alignement du nom du serveur")
        changes.append(f"Nom du serveur ajuste sur {GUILD_SPEC['name']}")

    role_map, role_warnings = await ensure_roles(guild)
    changes.append("Roles verifies ou crees")
    changes.extend(role_warnings)

    for category_spec in GUILD_SPEC["categories"]:
        category = await ensure_category(guild, role_map, category_spec)
        changes.append(f"Categorie verifiee: {category.name}")
        for channel_spec in category_spec["channels"]:
            await ensure_channel(guild, category, role_map, channel_spec)
            changes.append(f"Salon verifie: {category.name}/{channel_spec['name']}")

    return changes


def is_admin(interaction: discord.Interaction) -> bool:
    if not interaction.user or not isinstance(interaction.user, discord.Member):
        return False
    return interaction.user.guild_permissions.administrator


@bot.tree.command(
    name="sync_structure",
    description="Cree ou met a jour les roles, salons et permissions du Discord.",
    guild=discord.Object(id=int(os.environ["DISCORD_GUILD_ID"])),
)
async def sync_structure(interaction: discord.Interaction) -> None:
    if not ENABLE_STRUCTURE_COMMANDS:
        await interaction.response.send_message(
            "La synchronisation de structure est desactivee sur cette instance.",
            ephemeral=True,
        )
        return

    if not is_admin(interaction):
        await interaction.response.send_message(
            "Vous devez etre administrateur pour lancer cette synchronisation.",
            ephemeral=True,
        )
        return

    if interaction.guild is None:
        await interaction.response.send_message(
            "Cette commande doit etre lancee depuis le serveur cible.",
            ephemeral=True,
        )
        return

    await interaction.response.defer(ephemeral=True, thinking=True)
    changes = await sync_guild_structure(interaction.guild)
    await interaction.followup.send(
        "Synchronisation terminee.\n- " + "\n- ".join(changes),
        ephemeral=True,
    )


@bot.tree.command(
    name="server_blueprint",
    description="Affiche le plan de structure et les serveurs suivis par le bot.",
    guild=discord.Object(id=int(os.environ["DISCORD_GUILD_ID"])),
)
async def server_blueprint(interaction: discord.Interaction) -> None:
    lines = [f"Structure cible: {GUILD_SPEC['name']}", "", "Roles:"]
    lines.extend(f"- {role['name']}" for role in GUILD_SPEC["roles"])
    lines.append("")
    lines.append("Categories et salons:")
    for category in GUILD_SPEC["categories"]:
        lines.append(f"- {category['name']}")
        for channel in category["channels"]:
            lines.append(f"  - {channel['type']}: {channel['name']}")

    lines.append("")
    lines.append("Serveurs suivis:")
    defaults_channel = SERVER_CONFIG.get("defaults", {}).get("event_channel", "n/a")
    for server_id, server_cfg in SERVER_CONFIG["servers"].items():
        channel_name = str(server_cfg.get("event_channel", defaults_channel))
        label = server_label(server_id, server_cfg)
        lines.append(f"- {server_id} ({label}) -> #{channel_name}")

    await interaction.response.send_message("\n".join(lines), ephemeral=True)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    await bot.start(os.environ["DISCORD_TOKEN"])


if __name__ == "__main__":
    asyncio.run(main())
