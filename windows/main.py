"""Entry point for Haneul Deck (하늘덱) Windows 11 host application."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from pathlib import Path

# Ensure sibling modules resolve cleanly when launched from any cwd
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from config_store import ConfigStore  # noqa: E402
from engine import DeckEngine  # noqa: E402
from presets import APP_DISPLAY_NAME, DEFAULT_HTTP_PORT, DEFAULT_UDP_PORT  # noqa: E402
from server import HaneulDeckServer, get_primary_lan_ip  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=APP_DISPLAY_NAME)
    parser.add_argument("--headless", action="store_true", help="GUI 없이 백그라운드 서버만 실행합니다")
    parser.add_argument("--port", type=int, default=DEFAULT_HTTP_PORT, help="HTTP/WebSocket 포트 (기본 8765)")
    parser.add_argument("--udp-port", type=int, default=DEFAULT_UDP_PORT, help="UDP 자동 탐색 포트 (기본 8766)")
    args = parser.parse_args()

    store = ConfigStore()
    engine = DeckEngine()

    if args.headless:
        server = HaneulDeckServer(store=store, engine=engine, http_port=args.port, udp_port=args.udp_port)
        server.start_background()
        ip = get_primary_lan_ip()
        print(f"{APP_DISPLAY_NAME} 헤드리스 서버 실행 중: http://{ip}:{server.bound_port}")
        print(f"연결 URI: {server.pairing_uri(ip)}")
        stopped = False

        def _stop(*_a: object) -> None:
            nonlocal stopped
            stopped = True

        signal.signal(signal.SIGINT, _stop)
        signal.signal(signal.SIGTERM, _stop)
        try:
            while not stopped:
                time.sleep(0.5)
        finally:
            server.stop()
        return 0

    from gui import HaneulDeckGUI  # noqa: E402

    app = HaneulDeckGUI(store=store, engine=engine, http_port=args.port, udp_port=args.udp_port)
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
