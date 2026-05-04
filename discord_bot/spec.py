from __future__ import annotations


GUILD_SPEC = {
    "name": "La Flotte du Vent",
    "roles": [
        {
            "name": "Admin",
            "colour": 0xE74C3C,
            "permissions": {
                "administrator": True,
            },
            "hoist": True,
            "mentionable": False,
        },
        {
            "name": "Moderateur",
            "colour": 0xF39C12,
            "permissions": {
                "manage_guild": True,
                "manage_channels": True,
                "manage_roles": True,
                "manage_messages": True,
                "kick_members": True,
                "ban_members": True,
                "mute_members": True,
                "deafen_members": True,
                "move_members": True,
                "moderate_members": True,
                "view_audit_log": True,
            },
            "hoist": True,
            "mentionable": False,
        },
        {
            "name": "Capitaine",
            "colour": 0x3498DB,
            "permissions": {},
            "hoist": True,
            "mentionable": True,
        },
        {
            "name": "Joueur",
            "colour": 0x2ECC71,
            "permissions": {},
            "hoist": False,
            "mentionable": True,
        },
        {
            "name": "Testeur",
            "colour": 0x9B59B6,
            "permissions": {},
            "hoist": False,
            "mentionable": True,
        },
        {
            "name": "Dev Mod",
            "colour": 0x1ABC9C,
            "permissions": {},
            "hoist": False,
            "mentionable": True,
        },
        {
            "name": "Bot",
            "colour": 0x95A5A6,
            "permissions": {},
            "hoist": False,
            "mentionable": False,
        },
    ],
    "categories": [
        {
            "name": "Infos",
            "overwrites": {
                "@everyone": {
                    "view_channel": True,
                }
            },
            "channels": [
                {
                    "name": "bienvenue",
                    "type": "text",
                    "topic": "Accueil et presentation rapide du serveur Discord.",
                },
                {
                    "name": "regles",
                    "type": "text",
                    "topic": "Regles du Discord et du serveur de jeu.",
                },
                {
                    "name": "annonces",
                    "type": "text",
                    "topic": "Annonces officielles uniquement.",
                    "overwrites": {
                        "@everyone": {
                            "send_messages": False,
                        },
                        "Admin": {
                            "send_messages": True,
                        },
                        "Moderateur": {
                            "send_messages": True,
                        },
                    },
                },
                {
                    "name": "etat-du-serveur",
                    "type": "text",
                    "topic": "Journal automatique du serveur et des webhooks.",
                    "overwrites": {
                        "@everyone": {
                            "send_messages": False,
                        },
                        "Admin": {
                            "send_messages": True,
                        },
                        "Moderateur": {
                            "send_messages": True,
                        },
                        "Bot": {
                            "send_messages": True,
                        },
                    },
                },
            ],
        },
        {
            "name": "Communaute",
            "overwrites": {
                "@everyone": {
                    "view_channel": True,
                }
            },
            "channels": [
                {
                    "name": "general",
                    "type": "text",
                    "topic": "Discussion generale autour de Windrose et de la communaute.",
                },
                {
                    "name": "recrutement-equipage",
                    "type": "text",
                    "topic": "Trouver des joueurs, equipages ou compagnons d'aventure.",
                },
                {
                    "name": "captures-et-recits",
                    "type": "text",
                    "topic": "Captures, aventures, histoires et builds.",
                },
            ],
        },
        {
            "name": "Serveur",
            "overwrites": {
                "@everyone": {
                    "view_channel": True,
                }
            },
            "channels": [
                {
                    "name": "infos-flotte-du-vent",
                    "type": "text",
                    "topic": "Nom, code d'invitation et informations pratiques du serveur.",
                },
                {
                    "name": "support-connexion",
                    "type": "text",
                    "topic": "Aide a la connexion et au diagnostic des problemes.",
                },
                {
                    "name": "suggestions-serveur",
                    "type": "text",
                    "topic": "Retours, suggestions et idees d'amelioration.",
                },
            ],
        },
        {
            "name": "Mods",
            "overwrites": {
                "@everyone": {
                    "view_channel": True,
                }
            },
            "channels": [
                {
                    "name": "mods-discussion",
                    "type": "text",
                    "topic": "Discussion autour des mods, outils et experiences.",
                },
                {
                    "name": "mods-release",
                    "type": "text",
                    "topic": "Publications propres des mods et outils.",
                },
                {
                    "name": "mods-dev",
                    "type": "text",
                    "topic": "Travail technique de developpement de mods.",
                    "overwrites": {
                        "@everyone": {
                            "view_channel": False,
                        },
                        "Admin": {
                            "view_channel": True,
                            "send_messages": True,
                        },
                        "Moderateur": {
                            "view_channel": True,
                            "send_messages": True,
                        },
                        "Dev Mod": {
                            "view_channel": True,
                            "send_messages": True,
                        },
                    },
                },
            ],
        },
        {
            "name": "Vocal",
            "overwrites": {
                "@everyone": {
                    "view_channel": True,
                    "connect": True,
                    "speak": True,
                }
            },
            "channels": [
                {
                    "name": "General",
                    "type": "voice",
                },
                {
                    "name": "Equipage 1",
                    "type": "voice",
                },
                {
                    "name": "Equipage 2",
                    "type": "voice",
                },
            ],
        },
        {
            "name": "Admin",
            "overwrites": {
                "@everyone": {
                    "view_channel": False,
                },
                "Admin": {
                    "view_channel": True,
                    "send_messages": True,
                    "connect": True,
                    "speak": True,
                },
                "Moderateur": {
                    "view_channel": True,
                    "send_messages": True,
                },
                "Bot": {
                    "view_channel": True,
                    "send_messages": True,
                },
            },
            "channels": [
                {
                    "name": "admin-log",
                    "type": "text",
                    "topic": "Historique prive des changements et incidents.",
                },
                {
                    "name": "admin-serveur",
                    "type": "text",
                    "topic": "Operations serveur, maintenance et configuration.",
                },
                {
                    "name": "admin-modding",
                    "type": "text",
                    "topic": "Suivi technique des addons et essais.",
                },
                {
                    "name": "webhook-debug",
                    "type": "text",
                    "topic": "Debug des integrations et webhooks.",
                },
            ],
        },
    ],
}
