#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


CONTROL_TOKEN = os.environ["WINDROSE_CONTROL_TOKEN"].strip()
CONTROL_CONFIG_PATH = Path(os.environ.get("WINDROSE_CONTROL_CONFIG", "/etc/windrose-discord-bot/control.json"))
CONTROL_BIND = os.environ.get("WINDROSE_CONTROL_BIND", "0.0.0.0")
CONTROL_PORT = int(os.environ.get("WINDROSE_CONTROL_PORT", "8791"))
CONTROL_TIMEOUT_SECONDS = int(os.environ.get("WINDROSE_CONTROL_TIMEOUT_SECONDS", "180"))
CONTROL_POLL_INTERVAL_SECONDS = int(os.environ.get("WINDROSE_CONTROL_POLL_INTERVAL_SECONDS", "5"))
BUILD_RE = re.compile(r'"buildid"\s+"(?P<buildid>\d+)"')


def load_config() -> dict[str, dict[str, Any]]:
    with CONTROL_CONFIG_PATH.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    servers = payload.get("servers", [])
    result: dict[str, dict[str, Any]] = {}
    for server in servers:
        if isinstance(server, dict):
            server_id = str(server.get("id", "")).strip()
            if server_id:
                result[server_id] = server
    if not result:
        raise RuntimeError("Aucun serveur configure dans control.json")
    return result


SERVER_CONFIG = load_config()


def run_shell(command: str) -> str:
    proc = subprocess.run(
        command,
        shell=True,
        check=False,
        capture_output=True,
        text=True,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        raise RuntimeError(output.strip() or f"Echec commande: {command}")
    return output


def read_build_id(text: str) -> str | None:
    matches = BUILD_RE.findall(text)
    return matches[-1] if matches else None


def docker_run(container_name: str, inner_command: str) -> str:
    return run_shell(f"docker exec {container_name} sh -lc {json.dumps(inner_command)}")


def docker_running(container_name: str) -> bool:
    output = run_shell(f"docker inspect --format '{{{{.State.Running}}}}' {container_name}")
    return output.strip() == "true"


def control_backend(server_cfg: dict[str, Any]) -> str:
    control = server_cfg.get("control", {})
    backend = str(control.get("backend", "docker")).strip().lower()
    if backend not in {"docker", "command"}:
        raise RuntimeError(f"Backend de controle inconnu: {backend}")
    return backend


def docker_check(server_id: str, server_cfg: dict[str, Any]) -> dict[str, Any]:
    control = server_cfg["control"]
    container_name = str(control["container_name"])
    app_id = int(control.get("app_id", 4129620))
    appmanifest_path = str(control["appmanifest_path"])

    running = docker_running(container_name)
    installed_build = read_build_id(docker_run(container_name, f"grep -n 'buildid' {appmanifest_path} | sed -n '1p'"))
    latest_build = read_build_id(
        docker_run(
            container_name,
            f"/home/steam/steamcmd/steamcmd.sh +login anonymous +app_info_update 1 +app_info_print {app_id} +quit",
        )
    )
    up_to_date = bool(installed_build and latest_build and installed_build == latest_build)
    action_taken = None

    final_running = running
    final_installed_build = installed_build
    final_up_to_date = up_to_date
    final_check_timed_out = False

    if not up_to_date:
        run_shell(f"docker restart {container_name}")
        action_taken = "restart_for_update"
        deadline = time.monotonic() + CONTROL_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            final_running = docker_running(container_name)
            if final_running:
                final_installed_build = read_build_id(
                    docker_run(container_name, f"grep -n 'buildid' {appmanifest_path} | sed -n '1p'")
                )
                final_up_to_date = bool(latest_build and final_installed_build == latest_build)
                if final_up_to_date:
                    break
            time.sleep(CONTROL_POLL_INTERVAL_SECONDS)
        else:
            final_check_timed_out = True

    return {
        "serverId": server_id,
        "running": running,
        "installedBuildId": installed_build,
        "latestBuildId": latest_build,
        "upToDate": up_to_date,
        "actionTaken": action_taken,
        "finalRunning": final_running,
        "finalInstalledBuildId": final_installed_build,
        "finalUpToDate": final_up_to_date,
        "finalCheckTimedOut": final_check_timed_out,
    }


def command_check(server_id: str, server_cfg: dict[str, Any]) -> dict[str, Any]:
    control = server_cfg["control"]
    running_command = str(control["running_command"])
    installed_build_command = str(control["installed_build_command"])
    latest_build_command = str(control["latest_build_command"])
    update_command = str(control["update_command"])
    restart_command = str(control["restart_command"])

    running = run_shell(running_command).strip().lower() in {"1", "true", "yes", "up"}
    installed_build = read_build_id(run_shell(installed_build_command)) or run_shell(installed_build_command).strip()
    latest_build = read_build_id(run_shell(latest_build_command)) or run_shell(latest_build_command).strip()
    up_to_date = bool(installed_build and latest_build and installed_build == latest_build)
    action_taken = None

    final_running = running
    final_installed_build = installed_build
    final_up_to_date = up_to_date
    final_check_timed_out = False

    if not up_to_date:
        run_shell(update_command)
        run_shell(restart_command)
        action_taken = "update_command_then_restart"
        deadline = time.monotonic() + CONTROL_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            final_running = run_shell(running_command).strip().lower() in {"1", "true", "yes", "up"}
            if final_running:
                final_installed_build = (
                    read_build_id(run_shell(installed_build_command)) or run_shell(installed_build_command).strip()
                )
                final_up_to_date = bool(latest_build and final_installed_build == latest_build)
                if final_up_to_date:
                    break
            time.sleep(CONTROL_POLL_INTERVAL_SECONDS)
        else:
            final_check_timed_out = True

    return {
        "serverId": server_id,
        "running": running,
        "installedBuildId": installed_build,
        "latestBuildId": latest_build,
        "upToDate": up_to_date,
        "actionTaken": action_taken,
        "finalRunning": final_running,
        "finalInstalledBuildId": final_installed_build,
        "finalUpToDate": final_up_to_date,
        "finalCheckTimedOut": final_check_timed_out,
    }


def check_server(server_id: str) -> dict[str, Any]:
    server_cfg = SERVER_CONFIG.get(server_id)
    if server_cfg is None:
        raise KeyError(server_id)
    backend = control_backend(server_cfg)
    if backend == "docker":
        return docker_check(server_id, server_cfg)
    return command_check(server_id, server_cfg)


class Handler(BaseHTTPRequestHandler):
    server_version = "WindroseControlAgent/1.0"

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self) -> bool:
        return self.headers.get("Authorization", "") == f"Bearer {CONTROL_TOKEN}"

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/healthz":
            self._send_json(HTTPStatus.OK, {"ok": True})
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if not self._authorized():
            self._send_json(HTTPStatus.UNAUTHORIZED, {"ok": False, "error": "unauthorized"})
            return

        parsed = urlparse(self.path)
        parts = [part for part in parsed.path.split("/") if part]
        if len(parts) == 3 and parts[0] == "servers" and parts[2] == "check":
            server_id = parts[1]
            try:
                payload = check_server(server_id)
            except KeyError:
                self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "unknown server"})
            except Exception as exc:  # noqa: BLE001
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})
            else:
                self._send_json(HTTPStatus.OK, {"ok": True, **payload})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not found"})


def main() -> int:
    httpd = ThreadingHTTPServer((CONTROL_BIND, CONTROL_PORT), Handler)
    httpd.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
