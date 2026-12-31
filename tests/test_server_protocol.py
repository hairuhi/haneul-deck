"""Automated protocol and theme synchronization tests for Haneul Deck server."""

from __future__ import annotations

import asyncio
import json
import sys
import tempfile
from pathlib import Path

import aiohttp

ROOT = Path(__file__).resolve().parent.parent
WINDOWS_DIR = ROOT / "windows"
if str(WINDOWS_DIR) not in sys.path:
    sys.path.insert(0, str(WINDOWS_DIR))

from config_store import ConfigStore  # noqa: E402
from engine import DeckEngine  # noqa: E402
from presets import APP_NAME, SF_SYMBOLS, SKY_TONES, resolve_sky_tone  # noqa: E402
from server import HaneulDeckServer  # noqa: E402
import web_client  # noqa: E402


def test_zero_expiry_pwa_endpoints_and_icons() -> None:
    missing = [sym for sym in SF_SYMBOLS if sym not in web_client.SVGS]
    assert not missing, f"Missing inline SVGs for SF Symbols: {missing}"

    async def _run() -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ConfigStore(path=Path(tmp) / "config.json")
            server = HaneulDeckServer(
                store=store,
                engine=DeckEngine(),
                host="127.0.0.1",
                http_port=0,
                enable_udp=False,
            )
            server.start_background()
            try:
                assert server.pairing_uri("192.168.0.10").startswith("http://192.168.0.10:")
                base_url = f"http://127.0.0.1:{server.bound_port}"
                async with aiohttp.ClientSession() as session:
                    async with session.get(f"{base_url}/") as resp:
                        assert resp.status == 200
                        assert "text/html" in resp.headers.get("Content-Type", "")
                        html = await resp.text()
                        assert "apple-mobile-web-app-capable" in html
                        assert "하늘덱" in html
                        assert "switch" in html

                    async with session.get(f"{base_url}/manifest.json") as resp:
                        assert resp.status == 200
                        manifest = await resp.json()
                        assert manifest["display"] == "fullscreen"

                    async with session.get(f"{base_url}/apple-touch-icon.png") as resp:
                        assert resp.status == 200
                        raw = await resp.read()
                        assert raw.startswith(b"\x89PNG")
            finally:
                server.stop()

    asyncio.run(_run())


def test_sky_tone_interpolation() -> None:
    dawn = resolve_sky_tone("dawn")
    assert dawn["top"] == SKY_TONES["dawn"]["top"]
    night_auto = resolve_sky_tone("auto", hour=2.0)
    assert night_auto["night"] == 1.0
    assert night_auto["stars"] == 1.0
    day_auto = resolve_sky_tone("auto", hour=12.0)
    assert day_auto["night"] == 0.0
    dusk_mid = resolve_sky_tone("auto", hour=17.15)
    assert 0.0 < dusk_mid["night"] < 0.2


def test_http_info_and_websocket_protocol() -> None:
    async def _run() -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            store = ConfigStore(path=cfg_path)
            engine = DeckEngine()
            server = HaneulDeckServer(
                store=store,
                engine=engine,
                host="127.0.0.1",
                http_port=0,
                enable_udp=False,
            )
            server.start_background()
            try:
                base_url = f"http://127.0.0.1:{server.bound_port}"
                ws_url = f"ws://127.0.0.1:{server.bound_port}/ws"

                async with aiohttp.ClientSession() as session:
                    # 1. Verify /api/info
                    async with session.get(f"{base_url}/api/info") as resp:
                        assert resp.status == 200
                        info = await resp.json()
                        assert info["app"] == APP_NAME
                        assert info["port"] == server.bound_port
                        assert "name" in info and "ip" in info

                    # 2. Connect WebSocket
                    async with session.ws_connect(ws_url) as ws:
                        # Expect deck_sync immediately
                        deck_sync = await ws.receive_json(timeout=3.0)
                        assert deck_sync["type"] == "deck_sync"
                        assert deck_sync["theme"] == "haneul"
                        assert deck_sync["haneulSky"] == "auto"
                        assert deck_sync["gridCols"] == 5
                        assert deck_sync["gridRows"] == 3
                        assert len(deck_sync["pages"]) == 4

                        # Expect telemetry immediately
                        telem = await ws.receive_json(timeout=3.0)
                        assert telem["type"] == "telemetry"
                        assert "cpu" in telem and "ram" in telem
                        assert "volume" in telem and "muted" in telem

                        # 3. Ping / pong
                        await ws.send_json({"type": "ping"})
                        msg = await _recv_type(ws, "pong")
                        assert msg["type"] == "pong"

                        # 4. Trigger toggle button (Discord mic mute)
                        await ws.send_json({"type": "trigger_action", "buttonId": "s_mic"})
                        ack1 = await _recv_type(ws, "action_ack")
                        assert ack1["buttonId"] == "s_mic"
                        assert ack1["ok"] is True
                        assert ack1["activeState"] is True

                        await ws.send_json({"type": "trigger_action", "buttonId": "s_mic"})
                        ack2 = await _recv_type(ws, "action_ack")
                        assert ack2["buttonId"] == "s_mic"
                        assert ack2["ok"] is True
                        assert ack2["activeState"] is False

                        # 5. Missing button returns ok=False
                        await ws.send_json({"type": "trigger_action", "buttonId": "does_not_exist"})
                        ack_missing = await _recv_type(ws, "action_ack")
                        assert ack_missing["ok"] is False

                        # 6. Volume control
                        await ws.send_json({"type": "set_volume", "volume": 42})
                        telem_vol = await _recv_type(ws, "telemetry")
                        assert telem_vol["volume"] == 42

                        # 7. Toggle mute
                        await ws.send_json({"type": "toggle_mute"})
                        telem_mute = await _recv_type(ws, "telemetry")
                        assert telem_mute["muted"] is True

                        # 8. Dual-theme sync (haneul -> neon -> haneul dusk)
                        await ws.send_json({"type": "set_theme", "theme": "neon", "haneulSky": "night"})
                        ts1 = await _recv_type(ws, "theme_sync")
                        assert ts1["theme"] == "neon"
                        assert ts1["haneulSky"] == "night"
                        assert store.get()["theme"] == "neon"

                        await ws.send_json({"type": "set_theme", "theme": "haneul", "haneulSky": "dusk"})
                        ts2 = await _recv_type(ws, "theme_sync")
                        assert ts2["theme"] == "haneul"
                        assert ts2["haneulSky"] == "dusk"
                        saved = json.loads(cfg_path.read_text(encoding="utf-8"))
                        assert saved["theme"] == "haneul"
                        assert saved["haneulSky"] == "dusk"
            finally:
                server.stop()

    asyncio.run(_run())


async def _recv_type(ws: aiohttp.ClientWebSocketResponse, expected_type: str) -> dict:
    for _ in range(10):
        data = await ws.receive_json(timeout=3.0)
        if data.get("type") == expected_type:
            return data
    raise AssertionError(f"Did not receive message type={expected_type}")
