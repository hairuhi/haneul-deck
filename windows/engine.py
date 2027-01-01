"""Windows 11 native action executor, CoreAudio controller, and telemetry provider.

Automatically falls back to a clean simulation mode on Linux/macOS so automated tests
can verify the entire WebSocket protocol without Windows hardware.
"""

from __future__ import annotations

import ctypes
import datetime
import os
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import psutil  # type: ignore
except ImportError:
    psutil = None  # type: ignore

IS_WINDOWS = sys.platform == "win32"

# Win32 SendInput constants
INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002

VK_MAP: Dict[str, int] = {
    "ctrl": 0x11,
    "control": 0x11,
    "alt": 0x12,
    "shift": 0x10,
    "win": 0x5B,
    "lwin": 0x5B,
    "rwin": 0x5C,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
    "tab": 0x09,
    "esc": 0x1B,
    "escape": 0x1B,
    "enter": 0x0D,
    "return": 0x0D,
    "space": 0x20,
    "backspace": 0x08,
    "delete": 0x2E,
    "del": 0x2E,
    "insert": 0x2D,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pagedown": 0x22,
    "printscreen": 0x2C,
    "prtsc": 0x2C,
    "snapshot": 0x2C,
    "period": 0xBE,
    ".": 0xBE,
    ",": 0xBC,
    "-": 0xBD,
    "=": 0xBB,
    "/": 0xBF,
    ";": 0xBA,
}

# Letters A-Z and digits 0-9
for _ch in range(ord("a"), ord("z") + 1):
    VK_MAP[chr(_ch)] = _ch - 32
for _d in range(ord("0"), ord("9") + 1):
    VK_MAP[chr(_d)] = _d
for _f in range(1, 13):
    VK_MAP[f"f{_f}"] = 0x6F + _f

MEDIA_VK_MAP: Dict[str, int] = {
    "play_pause": 0xB3,
    "next_track": 0xB0,
    "prev_track": 0xB1,
    "stop": 0xB2,
    "volume_mute": 0xAD,
    "volume_down": 0xAE,
    "volume_up": 0xAF,
}

EXTENDED_VKS = {
    0x5B, 0x5C,  # LWIN, RWIN
    0x25, 0x26, 0x27, 0x28,  # arrows
    0x2C, 0x2D, 0x2E, 0x24, 0x23, 0x21, 0x22,  # snapshot, ins, del, home, end, pgup, pgdn
    0xAD, 0xAE, 0xAF, 0xB0, 0xB1, 0xB2, 0xB3,  # media keys
}

if IS_WINDOWS:
    ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32

    class _KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", ctypes.c_ushort),
            ("wScan", ctypes.c_ushort),
            ("dwFlags", ctypes.c_uint32),
            ("time", ctypes.c_uint32),
            ("dwExtraInfo", ULONG_PTR),
        ]

    class _MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", ctypes.c_long),
            ("dy", ctypes.c_long),
            ("mouseData", ctypes.c_uint32),
            ("dwFlags", ctypes.c_uint32),
            ("time", ctypes.c_uint32),
            ("dwExtraInfo", ULONG_PTR),
        ]

    class _HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", ctypes.c_uint32),
            ("wParamL", ctypes.c_ushort),
            ("wParamH", ctypes.c_ushort),
        ]

    class _INPUT_UNION(ctypes.Union):
        _fields_ = [
            ("ki", _KEYBDINPUT),
            ("mi", _MOUSEINPUT),
            ("hi", _HARDWAREINPUT),
        ]

    class _INPUT(ctypes.Structure):
        _fields_ = [
            ("type", ctypes.c_uint32),
            ("union", _INPUT_UNION),
        ]


def _make_key_input(vk: int, key_up: bool = False) -> Any:
    flags = 0
    if vk in EXTENDED_VKS:
        flags |= KEYEVENTF_EXTENDEDKEY
    if key_up:
        flags |= KEYEVENTF_KEYUP
    inp = _INPUT()
    inp.type = INPUT_KEYBOARD
    inp.union.ki = _KEYBDINPUT(wVk=vk, wScan=0, dwFlags=flags, time=0, dwExtraInfo=0)
    return inp


def _send_vk_combo(vks: List[int]) -> None:
    if not IS_WINDOWS or not vks:
        return
    user32 = ctypes.windll.user32
    down_events = [_make_key_input(vk, False) for vk in vks]
    up_events = [_make_key_input(vk, True) for vk in reversed(vks)]
    events = down_events + up_events
    arr = (_INPUT * len(events))(*events)
    user32.SendInput(len(events), ctypes.byref(arr), ctypes.sizeof(_INPUT))


def _resolve_folder(folder_spec: str) -> Path:
    spec = folder_spec.strip()
    lower = spec.lower()
    if lower == "downloads":
        return Path.home() / "Downloads"
    if lower == "documents":
        return Path.home() / "Documents"
    if lower == "desktop":
        return Path.home() / "Desktop"
    if lower == "pictures":
        return Path.home() / "Pictures"
    if lower == "music":
        return Path.home() / "Music"
    if lower == "videos":
        return Path.home() / "Videos"
    return Path(os.path.expandvars(spec)).expanduser()


class AudioController:
    """Thread-safe Windows CoreAudio master volume controller with safe mock fallback."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._mock_volume = 65
        self._mock_muted = False

    def _get_endpoint(self) -> Any:
        if not IS_WINDOWS:
            return None
        try:
            import comtypes  # type: ignore
            from ctypes import POINTER, cast
            from comtypes import CLSCTX_ALL  # type: ignore
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume  # type: ignore

            try:
                comtypes.CoInitialize()
            except Exception:
                pass

            devices = AudioUtilities.GetSpeakers()
            if devices is None:
                return None

            # Support newer pycaw (EndpointVolume property) and classic Activate API
            if hasattr(devices, "EndpointVolume"):
                return devices.EndpointVolume

            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            return cast(interface, POINTER(IAudioEndpointVolume))
        except Exception:
            return None

    def get_volume_state(self) -> Tuple[int, bool]:
        with self._lock:
            ep = self._get_endpoint()
            if ep is not None:
                try:
                    scalar = float(ep.GetMasterVolumeLevelScalar())
                    muted = bool(ep.GetMute())
                    vol = max(0, min(100, int(round(scalar * 100.0))))
                    self._mock_volume = vol
                    self._mock_muted = muted
                    return vol, muted
                except Exception:
                    pass
            return self._mock_volume, self._mock_muted

    def set_volume(self, volume: int) -> Tuple[int, bool]:
        clamped = max(0, min(100, int(volume)))
        with self._lock:
            self._mock_volume = clamped
            ep = self._get_endpoint()
            if ep is not None:
                try:
                    ep.SetMasterVolumeLevelScalar(clamped / 100.0, None)
                    muted = bool(ep.GetMute())
                    self._mock_muted = muted
                    return clamped, muted
                except Exception:
                    pass
            return clamped, self._mock_muted

    def adjust_volume(self, delta: int) -> Tuple[int, bool]:
        vol, _ = self.get_volume_state()
        return self.set_volume(vol + delta)

    def toggle_mute(self) -> Tuple[int, bool]:
        with self._lock:
            ep = self._get_endpoint()
            if ep is not None:
                try:
                    new_muted = not bool(ep.GetMute())
                    ep.SetMute(1 if new_muted else 0, None)
                    scalar = float(ep.GetMasterVolumeLevelScalar())
                    vol = max(0, min(100, int(round(scalar * 100.0))))
                    self._mock_volume = vol
                    self._mock_muted = new_muted
                    return vol, new_muted
                except Exception:
                    pass
            self._mock_muted = not self._mock_muted
            if IS_WINDOWS:
                try:
                    _send_vk_combo([MEDIA_VK_MAP["volume_mute"]])
                except Exception:
                    pass
            return self._mock_volume, self._mock_muted


class DeckEngine:
    """Executes button actions and samples system telemetry."""

    def __init__(self) -> None:
        self.audio = AudioController()
        self._toggle_states: Dict[str, bool] = {}
        self._state_lock = threading.Lock()
        self.executed_actions: List[Tuple[str, str, str]] = []
        self._last_net_io: Optional[Tuple[float, int, int]] = None
        if psutil is not None:
            try:
                psutil.cpu_percent(interval=None)
                nio = psutil.net_io_counters()
                if nio is not None:
                    self._last_net_io = (time.monotonic(), int(nio.bytes_recv), int(nio.bytes_sent))
            except Exception:
                pass

    def get_toggle_state(self, button_id: str) -> bool:
        with self._state_lock:
            return self._toggle_states.get(button_id, False)

    def set_toggle_state(self, button_id: str, state: bool) -> None:
        with self._state_lock:
            self._toggle_states[button_id] = state

    def media_control(self, cmd: str) -> Tuple[bool, str, bool]:
        return self._exec_media(cmd, cmd)

    def sample_telemetry(self) -> Dict[str, Any]:
        cpu = 0.0
        ram = 0.0
        ram_used_gb = 0.0
        ram_total_gb = 0.0
        net_down_mbps = 0.0
        net_up_mbps = 0.0
        uptime_str = ""
        if psutil is not None:
            try:
                cpu = round(float(psutil.cpu_percent(interval=None)), 1)
                vm = psutil.virtual_memory()
                ram = round(float(vm.percent), 1)
                ram_used_gb = round(vm.used / (1024 ** 3), 1)
                ram_total_gb = round(vm.total / (1024 ** 3), 1)
            except Exception:
                pass
            try:
                nio = psutil.net_io_counters()
                now_m = time.monotonic()
                if nio is not None:
                    if self._last_net_io is not None:
                        dt = max(0.2, now_m - self._last_net_io[0])
                        d_recv = max(0, int(nio.bytes_recv) - self._last_net_io[1])
                        d_sent = max(0, int(nio.bytes_sent) - self._last_net_io[2])
                        net_down_mbps = round((d_recv * 8.0) / (dt * 1_000_000.0), 1)
                        net_up_mbps = round((d_sent * 8.0) / (dt * 1_000_000.0), 1)
                    self._last_net_io = (now_m, int(nio.bytes_recv), int(nio.bytes_sent))
            except Exception:
                pass
            try:
                up_sec = max(0, int(time.time() - psutil.boot_time()))
                hrs, rem = divmod(up_sec, 3600)
                mins = rem // 60
                uptime_str = f"{hrs}시간 {mins}분" if hrs > 0 else f"{mins}분"
            except Exception:
                pass
        volume, muted = self.audio.get_volume_state()
        now_dt = datetime.datetime.now()
        weekdays = ["월", "화", "수", "목", "금", "토", "일"]
        date_str = f"{now_dt.month}월 {now_dt.day}일 ({weekdays[now_dt.weekday()]})"
        return {
            "type": "telemetry",
            "cpu": cpu,
            "ram": ram,
            "ramUsedGb": ram_used_gb,
            "ramTotalGb": ram_total_gb,
            "netDownMbps": net_down_mbps,
            "netUpMbps": net_up_mbps,
            "uptime": uptime_str,
            "volume": volume,
            "muted": muted,
            "dateStr": date_str,
            "timestamp": now_dt.strftime("%H:%M:%S"),
        }

    def execute_button(self, button: Dict[str, Any]) -> Tuple[bool, bool, str]:
        """Execute a button dict and return (ok, active_state, message)."""
        btn_id = str(button.get("id", ""))
        label = str(button.get("label", "")) or "버튼"
        action_type = str(button.get("actionType", "hotkey")).lower()
        payload = str(button.get("payload", "")).strip()
        is_toggle = bool(button.get("isToggle", False))

        self.executed_actions.append((btn_id, action_type, payload))

        if not payload:
            return False, False, f"{label}: 실행 값이 비어 있습니다"

        ok = True
        msg = label
        active_state = False

        try:
            if action_type == "hotkey":
                ok, msg = self._exec_hotkey(payload, label)
            elif action_type == "media":
                ok, msg, active_state = self._exec_media(payload, label)
                if payload == "volume_mute":
                    self.set_toggle_state(btn_id, active_state)
                    return ok, active_state, msg
            elif action_type == "system":
                ok, msg = self._exec_system(payload, label)
            elif action_type == "app":
                ok, msg = self._exec_app(payload, label)
            elif action_type == "folder":
                ok, msg = self._exec_folder(payload, label)
            elif action_type == "url":
                ok, msg = self._exec_url(payload, label)
            else:
                ok, msg = False, f"알 수 없는 동작 유형: {action_type}"
        except Exception as exc:
            ok, msg = False, f"{label} 실패: {exc}"

        if ok and is_toggle:
            active_state = not self.get_toggle_state(btn_id)
            self.set_toggle_state(btn_id, active_state)
        else:
            active_state = self.get_toggle_state(btn_id)

        return ok, active_state, msg

    def _exec_hotkey(self, payload: str, label: str) -> Tuple[bool, str]:
        tokens = [t.strip().lower() for t in payload.replace(" ", "").split("+") if t.strip()]
        vks: List[int] = []
        for tok in tokens:
            vk = VK_MAP.get(tok)
            if vk is None:
                return False, f"지원하지 않는 키: {tok}"
            vks.append(vk)
        if not IS_WINDOWS:
            return True, f"{label} (시뮬레이션: {payload})"
        _send_vk_combo(vks)
        return True, label

    def _exec_media(self, payload: str, label: str) -> Tuple[bool, str, bool]:
        key = payload.strip().lower()
        if key == "volume_mute":
            _, muted = self.audio.toggle_mute()
            return True, "음소거 켜짐" if muted else "음소거 해제", muted
        if key == "volume_down":
            vol, muted = self.audio.adjust_volume(-5)
            return True, f"볼륨 {vol}%", muted
        if key == "volume_up":
            vol, muted = self.audio.adjust_volume(5)
            return True, f"볼륨 {vol}%", muted
        vk = MEDIA_VK_MAP.get(key)
        if vk is None:
            return False, f"알 수 없는 미디어 키: {payload}", False
        if IS_WINDOWS:
            _send_vk_combo([vk])
        return True, label, False

    def _exec_system(self, payload: str, label: str) -> Tuple[bool, str]:
        cmd = payload.strip().lower()
        valid_cmds = {
            "lock": "화면 잠금",
            "monitor_off": "모니터 끄기",
            "sleep": "PC 절전 모드",
            "task_manager": "작업 관리자 열기",
            "empty_recycle_bin": "휴지통 비우기",
            "settings": "Windows 설정 열기",
            "sound_settings": "사운드 설정 열기",
            "bluetooth_settings": "블루투스 설정 열기",
        }
        if cmd not in valid_cmds:
            return False, f"알 수 없는 시스템 동작: {payload}"
        if not IS_WINDOWS:
            return True, f"{valid_cmds[cmd]} (시뮬레이션: {cmd})"
        if cmd == "lock":
            ctypes.windll.user32.LockWorkStation()
            return True, "화면 잠금"
        if cmd == "monitor_off":
            # Delay briefly so button release completes cleanly before sleeping display
            def _sleep_monitor() -> None:
                time.sleep(0.25)
                ctypes.windll.user32.SendMessageW(0xFFFF, 0x0112, 0xF170, 2)

            threading.Thread(target=_sleep_monitor, daemon=True).start()
            return True, "모니터 끄기"
        if cmd == "sleep":
            def _sleep_pc() -> None:
                time.sleep(0.25)
                ctypes.windll.powrprof.SetSuspendState(0, 1, 0)

            threading.Thread(target=_sleep_pc, daemon=True).start()
            return True, "PC 절전 모드"
        if cmd == "task_manager":
            subprocess.Popen(["taskmgr.exe"], shell=False)
            return True, "작업 관리자 열기"
        if cmd == "empty_recycle_bin":
            # SHERB_NOCONFIRMATION (1) | SHERB_NOPROGRESSUI (2) | SHERB_NOSOUND (4) = 7
            ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 7)
            return True, "휴지통 비우기"
        if cmd == "settings":
            os.startfile("ms-settings:")  # type: ignore[attr-defined]
            return True, "Windows 설정 열기"
        if cmd == "sound_settings":
            os.startfile("ms-settings:sound")  # type: ignore[attr-defined]
            return True, "사운드 설정 열기"
        if cmd == "bluetooth_settings":
            os.startfile("ms-settings:bluetooth")  # type: ignore[attr-defined]
            return True, "블루투스 설정 열기"
        return False, f"알 수 없는 시스템 동작: {payload}"

    def _exec_app(self, payload: str, label: str) -> Tuple[bool, str]:
        if not IS_WINDOWS:
            return True, f"{label} (시뮬레이션 실행: {payload})"
        expanded = os.path.expandvars(payload)
        try:
            os.startfile(expanded)  # type: ignore[attr-defined]
            return True, f"{label} 실행"
        except Exception:
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.Popen(expanded, shell=True, creationflags=creationflags)
            return True, f"{label} 실행"

    def _exec_folder(self, payload: str, label: str) -> Tuple[bool, str]:
        target = _resolve_folder(payload)
        if not IS_WINDOWS:
            return True, f"{label} (시뮬레이션 폴더: {target})"
        if not target.exists():
            return False, f"폴더를 찾을 수 없습니다: {target}"
        os.startfile(str(target))  # type: ignore[attr-defined]
        return True, f"{label} 열기"

    def _exec_url(self, payload: str, label: str) -> Tuple[bool, str]:
        if not IS_WINDOWS:
            return True, f"{label} (시뮬레이션 URL: {payload})"
        if payload.lower().startswith("ms-settings:"):
            os.startfile(payload)  # type: ignore[attr-defined]
        else:
            webbrowser.open(payload)
        return True, f"{label} 열기"
