#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any
from urllib import request


SERVER_ID = os.environ["WINDROSE_SERVER_ID"].strip()
CONTAINER_NAME = os.environ["WINDROSE_CONTAINER_NAME"].strip()
WEBHOOK_URL = os.environ.get("WINDROSE_WEBHOOK_URL", "http://127.0.0.1:8787/windrose/events")
SERVER_DESCRIPTION_PATH = Path(os.environ["WINDROSE_SERVER_DESCRIPTION_PATH"])
LOG_PATH = Path(os.environ["WINDROSE_LOG_PATH"])
STATE_PATH = Path(os.environ["WINDROSE_BRIDGE_STATE_PATH"])
POLL_INTERVAL = float(os.environ.get("WINDROSE_BRIDGE_POLL_INTERVAL", "2"))

NAME_ACCOUNT_RE = re.compile(r"Name '([^']+)'\. AccountId '([^']+)'")
JOIN_RE = re.compile(r"Join succeeded: (.+)$")
LEAVE_RE = re.compile(
    r"OnAccountDisconnected\s+Account disconnected\..*AccountId ([A-F0-9]+)\..*FarewellReason '([^']*)'"
)


def load_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True), encoding="utf-8")
    tmp_path.replace(path)


def load_server_description() -> dict[str, Any]:
    payload = load_json(SERVER_DESCRIPTION_PATH, {})
    return payload.get("ServerDescription_Persistent", {}) or {}


def direct_access_string(desc: dict[str, Any]) -> str:
    if desc.get("UseDirectConnection"):
        address = str(desc.get("DirectConnectionServerAddress", "")).strip()
        port = desc.get("DirectConnectionServerPort")
        if address and isinstance(port, int) and port > 0:
            return f"{address}:{port}"
    invite = str(desc.get("InviteCode", "")).strip()
    if invite:
        return invite
    return ""


def build_payload(event_name: str, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    desc = load_server_description()
    payload = {
        "event": event_name,
        "serverId": SERVER_ID,
        "serverName": desc.get("ServerName", "Windrose"),
        "inviteCode": desc.get("InviteCode", ""),
        "access": direct_access_string(desc),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    if extra:
        payload.update(extra)
    return payload


def post_event(event_name: str, extra: dict[str, Any] | None = None) -> None:
    body = json.dumps(build_payload(event_name, extra)).encode("utf-8")
    req = request.Request(
        WEBHOOK_URL,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with request.urlopen(req, timeout=10) as resp:
        resp.read()


def try_post_event(event_name: str, extra: dict[str, Any] | None = None) -> bool:
    try:
        post_event(event_name, extra)
    except Exception as exc:  # noqa: BLE001
        print(f"post_event failed for {SERVER_ID}:{event_name}: {exc}", flush=True)
        return False
    return True


def docker_running() -> bool:
    result = subprocess.run(
        ["docker", "inspect", "--format", "{{.State.Running}}", CONTAINER_NAME],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0 and result.stdout.strip() == "true"


def load_state() -> dict[str, Any]:
    return load_json(
        STATE_PATH,
        {
            "initialized": False,
            "container_running": False,
            "offset": 0,
            "inode": None,
            "known_accounts": {},
        },
    )


def initialize_log_state(state: dict[str, Any]) -> None:
    if not LOG_PATH.exists():
        state["offset"] = 0
        state["inode"] = None
        return
    stat = LOG_PATH.stat()
    state["offset"] = stat.st_size
    state["inode"] = stat.st_ino


def read_new_lines(state: dict[str, Any]) -> list[str]:
    if not LOG_PATH.exists():
        state["offset"] = 0
        state["inode"] = None
        return []

    stat = LOG_PATH.stat()
    offset = int(state.get("offset", 0))
    inode = state.get("inode")

    # When the log file appears for the first time, rotates, or is truncated after
    # a restart, start from the end of the current file. This avoids replaying the
    # whole historical log backlog into Discord.
    if inode is None or inode != stat.st_ino or offset > stat.st_size:
        state["offset"] = stat.st_size
        state["inode"] = stat.st_ino
        return []

    with LOG_PATH.open("r", encoding="utf-8", errors="replace") as handle:
        handle.seek(offset)
        lines = handle.readlines()
        state["offset"] = handle.tell()
        state["inode"] = stat.st_ino
    return lines


def process_line(line: str, state: dict[str, Any]) -> None:
    account_match = NAME_ACCOUNT_RE.search(line)
    if account_match:
        player_name, account_id = account_match.groups()
        known_accounts = state.setdefault("known_accounts", {})
        known_accounts[account_id] = player_name

    join_match = JOIN_RE.search(line)
    if join_match:
        player_name = join_match.group(1).strip()
        if player_name:
            post_event("player.join", {"name": player_name})
        return

    leave_match = LEAVE_RE.search(line)
    if leave_match:
        account_id, farewell_reason = leave_match.groups()
        player_name = state.get("known_accounts", {}).get(account_id, account_id)
        post_event(
            "player.leave",
            {
                "name": player_name,
                "accountId": account_id,
                "farewellReason": farewell_reason or "Inconnue",
            },
        )


def main() -> int:
    state = load_state()
    running = docker_running()
    if not state.get("initialized"):
        initialize_log_state(state)
        state["container_running"] = False
        state["initialized"] = True
        if running and try_post_event("server.online"):
            state["container_running"] = True
        save_json(STATE_PATH, state)

    while True:
        running = docker_running()
        if running != state.get("container_running"):
            event_name = "server.online" if running else "server.offline"
            if try_post_event(event_name):
                state["container_running"] = running

        for line in read_new_lines(state):
            try:
                process_line(line.strip(), state)
            except Exception as exc:  # noqa: BLE001
                print(f"process_line failed for {SERVER_ID}: {exc}", flush=True)

        save_json(STATE_PATH, state)
        time.sleep(POLL_INTERVAL)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
