"""Self-update checker and Windows .exe in-place updater via GitHub Releases."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

from presets import APP_VERSION

GITHUB_LATEST_API = "https://api.github.com/repos/hairuhi/haneul-deck/releases/latest"
GITHUB_RELEASES_URL = "https://github.com/hairuhi/haneul-deck/releases/latest"


def _parse_version(ver: str) -> Tuple[int, ...]:
    cleaned = ver.strip().lstrip("vV")
    parts = []
    for p in cleaned.split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def is_newer_version(latest: str, current: str = APP_VERSION) -> bool:
    return _parse_version(latest) > _parse_version(current)


def check_for_update(current_version: str = APP_VERSION) -> Dict[str, Any]:
    ts = int(time.time())
    try:
        req = urllib.request.Request(
            f"{GITHUB_LATEST_API}?t={ts}",
            headers={
                "Accept": "application/vnd.github+json",
                "Cache-Control": "no-cache",
                "User-Agent": f"HaneulDeck/{current_version}",
            },
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        tag = str(data.get("tag_name") or "").strip()
        latest_ver = tag.lstrip("vV") or current_version
        release_url = str(data.get("html_url") or GITHUB_RELEASES_URL)
        notes = str(data.get("body") or "").strip()

        exe_url: Optional[str] = None
        for asset in data.get("assets") or []:
            if str(asset.get("name", "")).lower() == "haneuldeck.exe":
                exe_url = str(asset.get("browser_download_url") or "")
                break
    except Exception:
        # Fallback: follow GitHub's /releases/latest redirect (no API rate limit)
        req = urllib.request.Request(
            GITHUB_RELEASES_URL,
            headers={"User-Agent": f"HaneulDeck/{current_version}"},
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            final_url = resp.geturl()
        tag = final_url.rstrip("/").split("/")[-1]
        if not tag.startswith(("v", "V")):
            raise RuntimeError("최신 릴리스 태그를 확인할 수 없습니다.")
        latest_ver = tag.lstrip("vV")
        release_url = final_url
        exe_url = f"https://github.com/hairuhi/haneul-deck/releases/download/{tag}/HaneulDeck.exe"
        notes = ""

    return {
        "has_update": is_newer_version(latest_ver, current_version),
        "current": current_version,
        "latest": latest_ver,
        "tag": tag or f"v{latest_ver}",
        "exe_url": exe_url,
        "release_url": release_url,
        "notes": notes,
    }


def download_and_launch_updater(
    exe_url: str,
    log: Callable[[str], None],
) -> bool:
    """Download new HaneulDeck.exe and schedule a PowerShell script to swap and restart.

    Returns True if the caller should immediately quit so the swap can proceed.
    """
    if not exe_url:
        raise RuntimeError("릴리스에서 HaneulDeck.exe 다운로드 주소를 찾지 못했습니다.")

    is_frozen_win = sys.platform == "win32" and getattr(sys, "frozen", False)
    current_exe = Path(sys.executable).resolve() if is_frozen_win else None
    tmp_dir = Path(tempfile.gettempdir())
    staged_exe = (
        current_exe.with_name("HaneulDeck_update.exe")
        if current_exe is not None
        else tmp_dir / "HaneulDeck_update.exe"
    )

    log("⬇ 최신 HaneulDeck.exe 다운로드 중...")
    req = urllib.request.Request(exe_url, headers={"User-Agent": f"HaneulDeck/{APP_VERSION}"})
    try:
        with urllib.request.urlopen(req, timeout=90) as resp, open(staged_exe, "wb") as out:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                out.write(chunk)
    except PermissionError:
        staged_exe = tmp_dir / "HaneulDeck_update.exe"
        with urllib.request.urlopen(req, timeout=90) as resp, open(staged_exe, "wb") as out:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                out.write(chunk)

    if not staged_exe.exists() or staged_exe.stat().st_size < 1_000_000:
        raise RuntimeError("다운로드된 파일이 올바르지 않습니다.")
    log(f"✓ 다운로드 완료 ({staged_exe.stat().st_size // (1024 * 1024)} MB)")

    if not is_frozen_win or current_exe is None:
        log(f"ℹ 개발 모드입니다. 파일 저장 위치: {staged_exe}")
        return False

    pid = os.getpid()
    ps_path = tmp_dir / "haneuldeck_apply_update.ps1"
    staged_esc = str(staged_exe).replace("'", "''")
    target_esc = str(current_exe).replace("'", "''")
    ps_content = (
        f"$staged = '{staged_esc}'\n"
        f"$target = '{target_esc}'\n"
        f"$oldPid = {pid}\n"
        "Start-Sleep -Milliseconds 1200\n"
        "for ($i = 0; $i -lt 25; $i++) {\n"
        "  if ($i -eq 4) { try { Stop-Process -Id $oldPid -Force -ErrorAction SilentlyContinue } catch {} }\n"
        "  try {\n"
        "    Move-Item -LiteralPath $staged -Destination $target -Force -ErrorAction Stop\n"
        "    break\n"
        "  } catch {\n"
        "    Start-Sleep -Milliseconds 500\n"
        "  }\n"
        "}\n"
        "Get-ChildItem Env: | Where-Object { $_.Name -like '_PYI*' -or $_.Name -like '_MEI*' } | ForEach-Object { Remove-Item \"Env:$($_.Name)\" -ErrorAction SilentlyContinue }\n"
        "Start-Process -FilePath 'explorer.exe' -ArgumentList $target\n"
        "Remove-Item -LiteralPath $PSCommandPath -Force -ErrorAction SilentlyContinue\n"
    )
    ps_path.write_text(ps_content, encoding="utf-8-sig")

    clean_env = {}
    for k, v in os.environ.items():
        ku = k.upper()
        if ku.startswith(("_MEI", "_PYI", "PYINSTALLER", "TCL_LIBRARY", "TK_LIBRARY")):
            continue
        if ku == "PATH":
            v = ";".join(p for p in v.split(";") if "_MEI" not in p.upper())
        clean_env[k] = v
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-WindowStyle",
            "Hidden",
            "-File",
            str(ps_path),
        ],
        creationflags=flags,
        env=clean_env,
        close_fds=True,
    )
    log("🔄 앱을 재시작하여 업데이트를 적용합니다...")
    return True
