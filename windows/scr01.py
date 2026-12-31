"""1-click USB ADB setup, APK installation, port reverse, and launcher for Galaxy 5G Mobile Wi-Fi (SCR01)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable, List, Optional, Tuple

ANDROID_PACKAGE = "com.hairuhi.haneuldeck"
ANDROID_ACTIVITY = "com.hairuhi.haneuldeck/.MainActivity"
PLATFORM_TOOLS_URL = "https://dl.google.com/android/repository/platform-tools-latest-windows.zip"
APK_RELEASE_URL = "https://github.com/hairuhi/haneul-deck/releases/latest/download/HaneulDeck.apk"


def get_app_data_dir() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        d = Path(base) / "HaneulDeck"
    else:
        d = Path.home() / ".local" / "share" / "haneul-deck"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _creation_flags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0


def find_adb() -> Optional[Path]:
    which = shutil.which("adb")
    if which:
        return Path(which)
    exe_name = "adb.exe" if sys.platform == "win32" else "adb"
    local = get_app_data_dir() / "platform-tools" / exe_name
    if local.exists():
        return local
    return None


def ensure_adb(log: Callable[[str], None]) -> Path:
    existing = find_adb()
    if existing:
        log(f"✓ ADB 확인됨: {existing}")
        return existing

    if sys.platform != "win32":
        raise RuntimeError("Linux/macOS에서는 시스템에 adb를 먼저 설치해 주세요.")

    data_dir = get_app_data_dir()
    zip_path = data_dir / "platform-tools.zip"
    log("⬇ Google 공식 ADB(platform-tools) 다운로드 중...")
    urllib.request.urlretrieve(PLATFORM_TOOLS_URL, zip_path)
    log("📦 ADB 압축 해제 중...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(data_dir)
    try:
        zip_path.unlink()
    except OSError:
        pass

    adb_path = data_dir / "platform-tools" / "adb.exe"
    if not adb_path.exists():
        raise RuntimeError("platform-tools 압축 해제 후 adb.exe를 찾지 못했습니다.")
    log(f"✓ ADB 준비 완료: {adb_path}")
    return adb_path


def find_local_apk() -> Optional[Path]:
    candidates: List[Path] = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / "HaneulDeck.apk")
    candidates.append(Path(__file__).resolve().parent.parent / "android" / "app" / "build" / "outputs" / "apk" / "release" / "app-release.apk")
    candidates.append(get_app_data_dir() / "HaneulDeck.apk")
    for c in candidates:
        if c.exists():
            return c
    return None


def ensure_apk(log: Callable[[str], None], force_download: bool = False) -> Path:
    if not force_download:
        local = find_local_apk()
        if local:
            log(f"✓ APK 확인됨: {local.name}")
            return local

    dest = get_app_data_dir() / "HaneulDeck.apk"
    log("⬇ 최신 HaneulDeck.apk 다운로드 중...")
    urllib.request.urlretrieve(APK_RELEASE_URL, dest)
    if not dest.exists() or dest.stat().st_size < 10_000:
        raise RuntimeError("HaneulDeck.apk 다운로드에 실패했습니다.")
    log(f"✓ APK 준비 완료 ({dest.stat().st_size // 1024} KB)")
    return dest


def _run_adb(adb: Path, args: List[str], timeout: float = 30.0) -> Tuple[int, str, str]:
    proc = subprocess.run(
        [str(adb), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        creationflags=_creation_flags(),
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def connect_and_launch_scr01(
    port: int,
    log: Callable[[str], None],
    force_reinstall: bool = False,
) -> None:
    """Detect SCR01 over USB, install HaneulDeck.apk if needed, reverse port, and launch."""
    adb = ensure_adb(log)
    rc, out, err = _run_adb(adb, ["devices"])
    if rc != 0:
        raise RuntimeError(f"adb devices 실패: {err or out}")

    devices: List[Tuple[str, str]] = []
    for line in out.splitlines()[1:]:
        parts = line.strip().split()
        if len(parts) >= 2:
            devices.append((parts[0], parts[1]))

    if not devices:
        raise RuntimeError(
            "연결된 기기가 없습니다.\n"
            "• SCR01에서 [메뉴(≡) → 단말기 정보 → 상태 → IMEI 10번 터치 → USB 디버깅]이 켜져 있는지 확인하세요.\n"
            "• 데이터 전송이 되는 USB-C 케이블로 PC에 꽂아 주세요."
        )

    serial, state = devices[0]
    if state == "unauthorized":
        raise RuntimeError(
            "SCR01 화면에 뜬 [USB 디버깅 허용] 팝업에서 '허용'을 눌러 주세요!"
        )
    if state != "device":
        raise RuntimeError(f"기기 상태가 올바르지 않습니다 ({serial}: {state}).")

    log(f"✓ 기기 연결 확인: {serial}")

    # Install or update APK if missing, outdated, or reinstall requested
    _, pkg_out, _ = _run_adb(adb, ["-s", serial, "shell", "pm", "list", "packages", ANDROID_PACKAGE])
    installed_vc = 0
    if ANDROID_PACKAGE in pkg_out:
        _, dump_out, _ = _run_adb(adb, ["-s", serial, "shell", "dumpsys", "package", ANDROID_PACKAGE])
        for line in dump_out.splitlines():
            if "versionCode=" in line:
                try:
                    installed_vc = int(line.split("versionCode=", 1)[1].split()[0])
                except ValueError:
                    pass
                break

    if force_reinstall or ANDROID_PACKAGE not in pkg_out or installed_vc < 6:
        apk = ensure_apk(log, force_download=True if (force_reinstall or installed_vc < 6) else False)
        log("📲 SCR01에 하늘덱 앱 설치/업데이트 중...")
        irc, iout, ierr = _run_adb(adb, ["-s", serial, "install", "-r", str(apk)], timeout=90.0)
        if irc != 0 or "Success" not in iout:
            combined = f"{ierr}\n{iout}"
            if "INSTALL_FAILED_UPDATE_INCOMPATIBLE" in combined:
                log("⚠ 서명이 다른 구버전 앱이 있어 기존 앱을 제거한 뒤 다시 설치합니다...")
                _run_adb(adb, ["-s", serial, "uninstall", ANDROID_PACKAGE], timeout=30.0)
                irc, iout, ierr = _run_adb(adb, ["-s", serial, "install", str(apk)], timeout=90.0)
            if irc != 0 or "Success" not in iout:
                raise RuntimeError(f"APK 설치 실패: {ierr or iout}")
        log("✓ 하늘덱 앱 설치 완료!")
    else:
        log("✓ 하늘덱 앱이 최신 버전입니다.")

    # Grant overlay permission so the floating "☁ 하늘덱" return pill works over SCR01 Wi-Fi UI
    _run_adb(adb, ["-s", serial, "shell", "appops", "set", ANDROID_PACKAGE, "SYSTEM_ALERT_WINDOW", "allow"])

    # Reverse USB port so SCR01 http://127.0.0.1:8765 -> PC server port
    log(f"🔌 USB 포트 연결 중 (SCR01 8765 ↔ PC {port})...")
    rrc, rout, rerr = _run_adb(adb, ["-s", serial, "reverse", "tcp:8765", f"tcp:{port}"])
    if rrc != 0:
        raise RuntimeError(f"adb reverse 실패: {rerr or rout}")

    # Pass all PC LAN/Wi-Fi URLs so SCR01 can seamlessly fall back to Wi-Fi when USB is unplugged
    from server import get_all_lan_ips
    pc_urls = ",".join(f"http://{ip}:{port}/" for ip in get_all_lan_ips() if ip != "127.0.0.1")

    # Launch Haneul Deck directly over the locked router UI
    log("🚀 SCR01 화면에 하늘덱 실행 중...")
    start_args = ["-s", serial, "shell", "am", "start", "-n", ANDROID_ACTIVITY]
    if pc_urls:
        start_args.extend(["--es", "pc_urls", pc_urls])
    lrc, lout, lerr = _run_adb(adb, start_args)
    if lrc != 0:
        raise RuntimeError(f"앱 실행 실패: {lerr or lout}")

    log("✅ 완료! 지금 SCR01 화면에 하늘덱이 표시됩니다.")


def open_scr01_wifi_settings(log: Callable[[str], None]) -> None:
    adb = ensure_adb(log)
    rc, out, err = _run_adb(adb, ["shell", "am", "start", "-a", "android.settings.WIFI_SETTINGS"])
    if rc != 0:
        raise RuntimeError(f"Wi-Fi 설정 열기 실패: {err or out}")
    log("📶 SCR01 화면에 숨겨진 Android Wi-Fi 설정을 열었습니다.")
