"""Async aiohttp HTTP/WebSocket server and UDP LAN auto-discovery beacon for Haneul Deck."""

from __future__ import annotations

import asyncio
import json
import socket
import sys
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

from aiohttp import WSMsgType, web

from config_store import ConfigStore
from engine import DeckEngine
from presets import APP_NAME, APP_VERSION, DEFAULT_HTTP_PORT, DEFAULT_UDP_PORT
import web_client


def resource_path(rel_path: str) -> Path:
    """Resolve asset paths safely both from source and inside a PyInstaller bundle."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    candidate = base / rel_path
    if candidate.exists():
        return candidate
    return Path(__file__).resolve().parent / rel_path


def get_primary_lan_ip() -> str:
    """Detect the primary LAN IPv4 address without sending external packets."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(0.2)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    try:
        hostname = socket.gethostname()
        for ip in socket.gethostbyname_ex(hostname)[2]:
            if not ip.startswith("127.") and "." in ip:
                return ip
    except Exception:
        pass
    return "127.0.0.1"


def get_all_lan_ips() -> List[str]:
    """Return a deduplicated list of local IPv4 addresses."""
    primary = get_primary_lan_ip()
    ips: List[str] = [primary] if primary != "127.0.0.1" else []
    try:
        hostname = socket.gethostname()
        for ip in socket.gethostbyname_ex(hostname)[2]:
            if ip.startswith("127.") or ip in ips:
                continue
            if ip.startswith(("192.168.", "10.", "172.")):
                ips.append(ip)
    except Exception:
        pass
    if not ips:
        ips.append(primary)
    return ips


class HaneulDeckServer:
    """Background asyncio server handling HTTP info, WebSocket control, and UDP beacons."""

    def __init__(
        self,
        store: ConfigStore,
        engine: Optional[DeckEngine] = None,
        host: str = "0.0.0.0",
        http_port: int = DEFAULT_HTTP_PORT,
        udp_port: int = DEFAULT_UDP_PORT,
        enable_udp: bool = True,
        on_clients_changed: Optional[Callable[[int], None]] = None,
        on_theme_changed: Optional[Callable[[str, str], None]] = None,
        on_action_executed: Optional[Callable[[str, bool], None]] = None,
        on_grid_changed: Optional[Callable[[int, int], None]] = None,
    ) -> None:
        self.store = store
        self.engine = engine or DeckEngine()
        self.host = host
        self.http_port = http_port
        self.udp_port = udp_port
        self.enable_udp = enable_udp
        self.on_clients_changed = on_clients_changed
        self.on_theme_changed = on_theme_changed
        self.on_action_executed = on_action_executed
        self.on_grid_changed = on_grid_changed

        self.server_name = socket.gethostname() or "Windows-PC"
        self.clients: Set[web.WebSocketResponse] = set()
        self.client_kinds: Dict[web.WebSocketResponse, str] = {}
        self.bound_port: int = http_port

        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._runner: Optional[web.AppRunner] = None
        self._site: Optional[web.TCPSite] = None
        self._stop_event: Optional[asyncio.Event] = None
        self._ready_event = threading.Event()
        self._startup_error: Optional[BaseException] = None

    @property
    def client_count(self) -> int:
        return len(self.clients)

    def get_client_summary(self) -> Dict[str, int]:
        counts = {"total": len(self.clients), "iphone": 0, "android": 0, "web": 0}
        for ws in list(self.clients):
            kind = self.client_kinds.get(ws, "web")
            if kind in counts:
                counts[kind] += 1
            else:
                counts["web"] += 1
        return counts

    def info_payload(self) -> Dict[str, Any]:
        return {
            "app": APP_NAME,
            "version": APP_VERSION,
            "name": self.server_name,
            "ip": get_primary_lan_ip(),
            "port": self.bound_port,
        }

    def pairing_uri(self, ip: Optional[str] = None) -> str:
        target_ip = ip or get_primary_lan_ip()
        return f"http://{target_ip}:{self.bound_port}"

    def build_deck_sync_payload(self) -> Dict[str, Any]:
        cfg = self.store.get()
        return {
            "type": "deck_sync",
            "version": APP_VERSION,
            "serverName": self.server_name,
            "theme": cfg.get("theme", "haneul"),
            "haneulSky": cfg.get("haneulSky", "auto"),
            "gridCols": cfg.get("gridCols", 5),
            "gridRows": cfg.get("gridRows", 3),
            "pages": cfg.get("pages", []),
        }

    def build_theme_sync_payload(self, theme: str, haneul_sky: str) -> Dict[str, Any]:
        return {
            "type": "theme_sync",
            "theme": theme,
            "haneulSky": haneul_sky,
        }

    def create_app(self) -> web.Application:
        app = web.Application()
        app.router.add_get("/", self._handle_index)
        app.router.add_get("/manifest.json", self._handle_manifest)
        app.router.add_get("/apple-touch-icon.png", self._handle_icon)
        app.router.add_get("/icon-512.png", self._handle_icon)
        app.router.add_get("/favicon.ico", self._handle_icon)
        app.router.add_get("/api/info", self._handle_info)
        app.router.add_get("/api/weather", self._handle_weather)
        app.router.add_get("/api/update-check", self._handle_update_check)
        app.router.add_get("/ws", self._handle_ws)
        return app

    async def _handle_index(self, _request: web.Request) -> web.Response:
        return web.Response(
            text=web_client.render_pwa_html(),
            content_type="text/html",
            charset="utf-8",
            headers={"Cache-Control": "no-store"},
        )

    async def _handle_manifest(self, _request: web.Request) -> web.Response:
        return web.json_response(web_client.MANIFEST_JSON)

    async def _handle_icon(self, _request: web.Request) -> web.Response:
        icon_file = resource_path("assets/icon.png")
        if icon_file.exists():
            return web.Response(body=icon_file.read_bytes(), content_type="image/png")
        return web.Response(status=404, text="icon not found")

    async def _handle_info(self, _request: web.Request) -> web.Response:
        return web.json_response(self.info_payload())

    async def _handle_weather(self, request: web.Request) -> web.Response:
        import weather
        city = request.query.get("city", "auto")
        data = await asyncio.to_thread(weather.get_weather, city)
        return web.json_response(data)

    async def _handle_update_check(self, _request: web.Request) -> web.Response:
        import updater
        try:
            info = await asyncio.to_thread(updater.check_for_update, APP_VERSION)
            return web.json_response({"ok": True, **info})
        except Exception as exc:
            return web.json_response({"ok": False, "current": APP_VERSION, "error": str(exc)})

    async def _handle_ws(self, request: web.Request) -> web.WebSocketResponse:
        ws = web.WebSocketResponse(heartbeat=25.0)
        await ws.prepare(request)
        q_client = (request.query.get("client") or "").lower()
        ua = (request.headers.get("User-Agent") or "").lower()
        if q_client == "android" or "android" in ua:
            kind = "android"
        elif q_client == "iphone" or any(k in ua for k in ("iphone", "ipad", "ipod", "cfnetwork", "darwin")):
            kind = "iphone"
        else:
            kind = "web"
        self.clients.add(ws)
        self.client_kinds[ws] = kind
        self._notify_clients()

        try:
            await ws.send_json(self.build_deck_sync_payload())
            await ws.send_json(self.engine.sample_telemetry())

            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                    except json.JSONDecodeError:
                        continue
                    await self._dispatch_message(ws, data)
                elif msg.type in (WSMsgType.ERROR, WSMsgType.CLOSE):
                    break
        finally:
            self.clients.discard(ws)
            self.client_kinds.pop(ws, None)
            self._notify_clients()

        return ws

    async def _dispatch_message(self, ws: web.WebSocketResponse, data: Dict[str, Any]) -> None:
        msg_type = str(data.get("type", ""))

        if msg_type == "ping":
            await ws.send_json({"type": "pong"})
            return

        if msg_type == "trigger_action":
            button_id = str(data.get("buttonId", ""))
            btn = self.store.find_button(button_id)
            if btn is None:
                await ws.send_json(
                    {
                        "type": "action_ack",
                        "buttonId": button_id,
                        "ok": False,
                        "activeState": False,
                        "message": "버튼을 찾을 수 없습니다",
                    }
                )
                return

            ok, active_state, message = await asyncio.to_thread(self.engine.execute_button, btn)
            await ws.send_json(
                {
                    "type": "action_ack",
                    "buttonId": button_id,
                    "ok": ok,
                    "activeState": active_state,
                    "message": message,
                }
            )
            if self.on_action_executed:
                try:
                    self.on_action_executed(message, ok)
                except Exception:
                    pass
            if btn.get("actionType") == "media":
                await self._broadcast_json(self.engine.sample_telemetry())
            return

        if msg_type == "set_volume":
            try:
                vol = int(data.get("volume", 50))
            except (TypeError, ValueError):
                vol = 50
            await asyncio.to_thread(self.engine.audio.set_volume, vol)
            await self._broadcast_json(self.engine.sample_telemetry())
            return

        if msg_type == "toggle_mute":
            await asyncio.to_thread(self.engine.audio.toggle_mute)
            await self._broadcast_json(self.engine.sample_telemetry())
            return

        if msg_type == "media_control":
            cmd = str(data.get("command", "")).strip()
            if cmd:
                await asyncio.to_thread(self.engine.media_control, cmd)
                await self._broadcast_json(self.engine.sample_telemetry())
            return

        if msg_type == "set_theme":
            theme_req = data.get("theme")
            sky_req = data.get("haneulSky")
            theme, haneul_sky = self.store.update_theme(
                theme=str(theme_req) if theme_req is not None else None,
                haneul_sky=str(sky_req) if sky_req is not None else None,
            )
            await self._broadcast_json(self.build_theme_sync_payload(theme, haneul_sky))
            if self.on_theme_changed:
                try:
                    self.on_theme_changed(theme, haneul_sky)
                except Exception:
                    pass
            return

        if msg_type == "set_grid":
            try:
                cols = int(data.get("gridCols", 5))
                rows = int(data.get("gridRows", 3))
            except (TypeError, ValueError):
                return
            cols, rows = self.store.update_grid(cols, rows)
            await self._broadcast_json(self.build_deck_sync_payload())
            if self.on_grid_changed:
                try:
                    self.on_grid_changed(cols, rows)
                except Exception:
                    pass
            return

    def _notify_clients(self) -> None:
        if self.on_clients_changed:
            try:
                self.on_clients_changed(len(self.clients))
            except Exception:
                pass

    async def _broadcast_json(self, payload: Dict[str, Any]) -> None:
        if not self.clients:
            return
        raw = json.dumps(payload, ensure_ascii=False)
        stale: List[web.WebSocketResponse] = []
        for ws in list(self.clients):
            try:
                if ws.closed:
                    stale.append(ws)
                else:
                    await ws.send_str(raw)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.clients.discard(ws)

    def broadcast_deck_sync(self) -> None:
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(
                self._broadcast_json(self.build_deck_sync_payload()),
                self._loop,
            )

    def broadcast_theme_sync(self, theme: str, haneul_sky: str) -> None:
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(
                self._broadcast_json(self.build_theme_sync_payload(theme, haneul_sky)),
                self._loop,
            )

    async def _telemetry_loop(self, stop_event: asyncio.Event) -> None:
        while not stop_event.is_set():
            if self.clients:
                await self._broadcast_json(self.engine.sample_telemetry())
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=1.0)
            except asyncio.TimeoutError:
                pass

    async def _udp_beacon_loop(self, stop_event: asyncio.Event) -> None:
        while not stop_event.is_set():
            base_info = self.info_payload()
            for ip in get_all_lan_ips():
                parts = ip.split(".")
                if len(parts) != 4 or ip == "127.0.0.1":
                    continue
                per_nic = dict(base_info)
                per_nic["ip"] = ip
                payload = json.dumps(per_nic, ensure_ascii=False).encode("utf-8")
                subnet_bcast = f"{parts[0]}.{parts[1]}.{parts[2]}.255"
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                try:
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                    sock.bind((ip, 0))
                    for target in (subnet_bcast, "255.255.255.255"):
                        try:
                            sock.sendto(payload, (target, self.udp_port))
                        except Exception:
                            pass
                except Exception:
                    pass
                finally:
                    try:
                        sock.close()
                    except Exception:
                        pass
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=2.0)
            except asyncio.TimeoutError:
                pass

    async def _run_async(self) -> None:
        self._stop_event = asyncio.Event()
        app = self.create_app()
        self._runner = web.AppRunner(app, access_log=None)
        await self._runner.setup()
        self._site = web.TCPSite(self._runner, self.host, self.http_port)
        await self._site.start()

        # Resolve actual bound port (important when http_port == 0 in tests)
        try:
            sockets = getattr(self._site._server, "sockets", None)  # type: ignore[attr-defined]
            if sockets:
                self.bound_port = int(sockets[0].getsockname()[1])
        except Exception:
            self.bound_port = self.http_port

        self._ready_event.set()

        tasks = [asyncio.create_task(self._telemetry_loop(self._stop_event))]
        if self.enable_udp:
            tasks.append(asyncio.create_task(self._udp_beacon_loop(self._stop_event)))

        await self._stop_event.wait()

        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

        for ws in list(self.clients):
            try:
                await ws.close()
            except Exception:
                pass
        self.clients.clear()

        if self._runner:
            await self._runner.cleanup()

    def start_background(self, timeout: float = 5.0) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._ready_event.clear()
        self._startup_error = None

        def _worker() -> None:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self._loop = loop
            try:
                loop.run_until_complete(self._run_async())
            except BaseException as exc:
                self._startup_error = exc
                self._ready_event.set()
            finally:
                try:
                    loop.close()
                except Exception:
                    pass

        self._thread = threading.Thread(target=_worker, name="HaneulDeckServer", daemon=True)
        self._thread.start()
        if not self._ready_event.wait(timeout=timeout):
            raise TimeoutError("Haneul Deck server failed to start within timeout")
        if self._startup_error is not None:
            raise self._startup_error

    def stop(self, timeout: float = 5.0) -> None:
        if self._loop and self._stop_event and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._stop_event.set)
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout)
