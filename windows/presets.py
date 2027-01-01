"""Default presets, SF Symbols catalog, neon colors, and Haneul Tabs sky tones."""

from __future__ import annotations

import copy
import datetime
from typing import Any, Dict, List, Tuple

APP_NAME = "HaneulDeck"
APP_DISPLAY_NAME = "하늘덱 (Haneul Deck)"
APP_VERSION = "1.6.0"
DEFAULT_HTTP_PORT = 8765
DEFAULT_UDP_PORT = 8766

VALID_THEMES = ("haneul", "neon")
VALID_SKY_MODES = ("auto", "dawn", "day", "dusk", "night")
VALID_UI_APPEARANCES = ("system", "light", "dark")

UI_APPEARANCE_LABELS: Dict[str, str] = {
    "system": "🖥️ 시스템",
    "light": "☀️ 밝게",
    "dark": "🌙 어둡게",
}

SKY_LABELS: Dict[str, str] = {
    "auto": "지금 시각에 맞춰",
    "dawn": "새벽",
    "day": "낮",
    "dusk": "노을",
    "night": "밤",
}

ACTION_TYPE_LABELS: Dict[str, str] = {
    "hotkey": "단축키 (Hotkey)",
    "media": "미디어 (Media)",
    "system": "시스템 (System)",
    "app": "프로그램 실행 (App)",
    "folder": "폴더 열기 (Folder)",
    "url": "웹사이트 / URI (URL)",
}

# Exact SkyTone colors ported from hairuhi/haneul-tabs/src/Sky.cs
SKY_TONES: Dict[str, Dict[str, Any]] = {
    "dawn": {
        "top": "#5F7DB8",
        "high": "#93A3D0",
        "mid": "#D9BFD0",
        "low": "#FBD5B4",
        "cloud": "#FFF0EA",
        "glow": "#FFD9A8",
        "cloudAmount": 0.52,
        "glowAmount": 0.60,
        "stars": 0.0,
        "night": 0.0,
    },
    "day": {
        "top": "#2F78C4",
        "high": "#5FA0DC",
        "mid": "#A3CBEA",
        "low": "#E3EDF0",
        "cloud": "#FFFFFF",
        "glow": "#FFFDF2",
        "cloudAmount": 0.66,
        "glowAmount": 0.30,
        "stars": 0.0,
        "night": 0.0,
    },
    "dusk": {
        "top": "#3F5590",
        "high": "#6A719F",
        "mid": "#B48F98",
        "low": "#F0AE78",
        "cloud": "#FFD9BE",
        "glow": "#FFB46E",
        "cloudAmount": 0.46,
        "glowAmount": 0.70,
        "stars": 0.0,
        "night": 0.15,
    },
    "night": {
        "top": "#070C22",
        "high": "#111A40",
        "mid": "#28305F",
        "low": "#565488",
        "cloud": "#8088C0",
        "glow": "#9A83B8",
        "cloudAmount": 0.20,
        "glowAmount": 0.22,
        "stars": 1.0,
        "night": 1.0,
    },
}

NEON_COLORS: List[Tuple[str, str]] = [
    ("민트 시안", "#00F5D4"),
    ("스카이 블루", "#00BBF9"),
    ("하늘 액센트", "#4C9BEA"),
    ("로열 블루", "#3B6EF5"),
    ("인디고", "#6C5CE7"),
    ("일렉트릭 퍼플", "#9B5DE5"),
    ("라벤더", "#C77DFF"),
    ("네온 마젠타", "#F15BB5"),
    ("로즈 핑크", "#FF6B9D"),
    ("코랄 레드", "#FF5C5C"),
    ("선셋 오렌지", "#FF8C42"),
    ("앰버 골드", "#FEE440"),
    ("라임 그린", "#38EF7D"),
    ("에메랄드", "#2EC4B6"),
    ("스노우 화이트", "#F1F5F9"),
    ("슬레이트 그레이", "#64748B"),
]

# Curated iOS 16-safe SF Symbols with visual emoji glyph & Korean label
SF_SYMBOL_META: Dict[str, Tuple[str, str]] = {
    "playpause.fill": ("⏯", "재생 / 일시정지"),
    "backward.fill": ("⏮", "이전 곡"),
    "forward.fill": ("⏭", "다음 곡"),
    "speaker.wave.3.fill": ("🔊", "볼륨 크게"),
    "speaker.wave.1.fill": ("🔉", "볼륨 작게"),
    "speaker.slash.fill": ("🔇", "음소거"),
    "camera.viewfinder": ("✂️", "영역 캡처"),
    "camera.fill": ("📷", "스크린샷 / 카메라"),
    "lock.fill": ("🔒", "화면 잠금"),
    "display": ("🖥️", "모니터 / 디스플레이"),
    "bell.fill": ("🔔", "알림"),
    "gearshape.fill": ("⚙️", "설정"),
    "slider.horizontal.3": ("🎛️", "사운드 / 조절"),
    "folder.fill": ("📁", "폴더"),
    "moon.stars.fill": ("🌙", "절전 / 야간"),
    "arrow.left.square.fill": ("◀", "이전 화면"),
    "arrow.right.square.fill": ("▶", "다음 화면"),
    "plus.rectangle.on.rectangle": ("➕", "새 창 / 탭"),
    "rectangle.grid.2x2.fill": ("⊞", "작업 보기 / 격자"),
    "rectangle.lefthalf.filled": ("◧", "창 왼쪽 정렬"),
    "rectangle.righthalf.filled": ("◨", "창 오른쪽 정렬"),
    "rectangle.split.2x1.fill": ("⧉", "화면 분할"),
    "doc.on.doc.fill": ("📋", "복사"),
    "doc.on.clipboard.fill": ("📌", "붙여넣기"),
    "list.clipboard.fill": ("📑", "클립보드 기록"),
    "arrow.uturn.backward": ("↩️", "실행 취소"),
    "arrow.uturn.forward": ("↪️", "다시 실행"),
    "cpu": ("📊", "작업 관리자 / CPU"),
    "terminal.fill": ("⌨️", "터미널"),
    "face.smiling.fill": ("😀", "이모지"),
    "sparkles": ("✨", "반짝임 / AI"),
    "bubble.left.and.bubble.right.fill": ("💬", "채팅 / 메신저"),
    "wand.and.stars": ("🪄", "매크로 / 마법봉"),
    "play.rectangle.fill": ("▶️", "유튜브 / 영상"),
    "globe": ("🌐", "웹 브라우저"),
    "chevron.left.forwardslash.chevron.right": ("💻", "코드 / 개발"),
    "note.text": ("📝", "메모장"),
    "plus.slash.minus": ("🧮", "계산기"),
    "paintbrush.fill": ("🎨", "그림판 / 디자인"),
    "tablecells.fill": ("📈", "엑셀 / 표"),
    "arrow.down.circle.fill": ("⬇️", "다운로드"),
    "doc.fill": ("📄", "문서"),
    "headphones": ("🎧", "헤드셋 / 오디오"),
    "music.note": ("🎵", "음악"),
    "mic.fill": ("🎙️", "마이크 켜기"),
    "mic.slash.fill": ("🎤", "마이크 끄기"),
    "video.fill": ("📹", "비디오 / 캠"),
    "record.circle": ("⏺", "녹화 / 녹음"),
    "number.1.circle.fill": ("1️⃣", "숫자 1"),
    "number.2.circle.fill": ("2️⃣", "숫자 2"),
    "number.3.circle.fill": ("3️⃣", "숫자 3"),
    "gamecontroller.fill": ("🎮", "게임"),
    "film.fill": ("🎬", "영화 / 편집"),
    "bolt.fill": ("⚡", "빠른 실행"),
    "sun.max.fill": ("☀️", "밝기 / 낮"),
    "cloud.fill": ("☁️", "구름 / 하늘"),
    "menubar.dock.rectangle": ("🪟", "바탕화면 / 창"),
    "desktopcomputer": ("🖥", "데스크톱 PC"),
}

SF_SYMBOLS: List[str] = list(SF_SYMBOL_META.keys())

ACTION_PAYLOAD_HINTS: Dict[str, str] = {
    "hotkey": "실행 값 — 아래에서 고르거나 [⌨️ 키 녹화]로 직접 누르세요",
    "media": "실행 값 — 아래 미디어 동작 목록에서 선택하세요",
    "system": "실행 값 — 아래 Windows 시스템 동작 목록에서 선택하세요",
    "app": "실행 값 — 프로그램 경로 또는 이름 (예: notepad.exe, calc.exe)",
    "folder": "실행 값 — 폴더 경로 또는 아래 자주 쓰는 폴더 선택",
    "url": "실행 값 — 열 웹사이트 주소 (예: https://youtube.com)",
}

ACTION_PAYLOAD_PRESETS: Dict[str, List[Tuple[str, str]]] = {
    "system": [
        ("🔒 화면 잠금 (Win+L)", "lock"),
        ("🖥️ 모니터 화면 끄기", "monitor_off"),
        ("🌙 PC 절전 모드", "sleep"),
        ("📊 작업 관리자 열기", "task_manager"),
        ("🗑️ 휴지통 비우기", "empty_recycle_bin"),
        ("⚙️ Windows 설정 열기", "settings"),
        ("🔊 사운드 설정 열기", "sound_settings"),
        ("📶 블루투스 설정 열기", "bluetooth_settings"),
    ],
    "media": [
        ("⏮ 이전 곡", "prev_track"),
        ("⏯ 재생 / 일시정지", "play_pause"),
        ("⏭ 다음 곡", "next_track"),
        ("🔇 음소거 토글", "volume_mute"),
        ("🔉 볼륨 -5%", "volume_down"),
        ("🔊 볼륨 +5%", "volume_up"),
    ],
    "hotkey": [
        ("✂️ 영역 캡처 (Win+Shift+S)", "win+shift+s"),
        ("🖥️ 바탕화면 보기 (Win+D)", "win+d"),
        ("📋 복사 (Ctrl+C)", "ctrl+c"),
        ("📌 붙여넣기 (Ctrl+V)", "ctrl+v"),
        ("↩️ 실행 취소 (Ctrl+Z)", "ctrl+z"),
        ("↪️ 다시 실행 (Ctrl+Y)", "ctrl+y"),
        ("📑 클립보드 기록 (Win+V)", "win+v"),
        ("📊 작업 관리자 (Ctrl+Shift+Esc)", "ctrl+shift+esc"),
        ("📁 파일 탐색기 (Win+E)", "win+e"),
        ("😀 이모지 창 (Win+.)", "win+."),
        ("◀ 이전 데스크톱 (Ctrl+Win+←)", "ctrl+win+left"),
        ("▶ 다음 데스크톱 (Ctrl+Win+→)", "ctrl+win+right"),
        ("🎙️ 디스코드 마이크 음소거 (Ctrl+Shift+M)", "ctrl+shift+m"),
        ("🎧 디스코드 헤드셋 음소거 (Ctrl+Shift+D)", "ctrl+shift+d"),
        ("❌ 현재 창 닫기 (Alt+F4)", "alt+f4"),
        ("➕ 새 브라우저 탭 (Ctrl+T)", "ctrl+t"),
        ("🔄 창 전환 (Alt+Tab)", "alt+tab"),
        ("🔎 Windows 검색 (Win+S)", "win+s"),
    ],
    "folder": [
        ("⬇️ 다운로드 폴더", "Downloads"),
        ("📄 문서 폴더", "Documents"),
        ("🖥️ 바탕 화면", "Desktop"),
        ("🖼️ 사진 폴더", "Pictures"),
    ],
    "app": [
        ("📝 메모장", "notepad.exe"),
        ("🧮 계산기", "calc.exe"),
        ("🎨 그림판", "mspaint.exe"),
        ("⌨️ Windows 터미널", "wt.exe"),
        ("✂️ 캡처 도구", "SnippingTool.exe"),
    ],
    "url": [
        ("▶️ YouTube", "https://www.youtube.com"),
        ("🌐 Google", "https://www.google.com"),
        ("✨ ChatGPT", "https://chatgpt.com"),
        ("✨ Gemini", "https://gemini.google.com"),
        ("💻 GitHub", "https://github.com"),
    ],
}

QUICK_PAYLOAD_PRESETS: List[Tuple[str, str, str]] = [
    (label, atype, payload)
    for atype in ("media", "system", "hotkey", "folder")
    for label, payload in ACTION_PAYLOAD_PRESETS[atype]
]


def _btn(
    btn_id: str,
    slot: int,
    label: str,
    subtitle: str,
    sf_symbol: str,
    neon_color: str,
    action_type: str,
    payload: str,
    is_toggle: bool = False,
) -> Dict[str, Any]:
    return {
        "id": btn_id,
        "slot": slot,
        "label": label,
        "subtitle": subtitle,
        "sfSymbol": sf_symbol,
        "neonColor": neon_color,
        "actionType": action_type,
        "payload": payload,
        "isToggle": is_toggle,
    }


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgb_to_hex(rgb: Tuple[float, float, float]) -> str:
    r = max(0, min(255, int(round(rgb[0]))))
    g = max(0, min(255, int(round(rgb[1]))))
    b = max(0, min(255, int(round(rgb[2]))))
    return f"#{r:02X}{g:02X}{b:02X}"


def _smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def _mix_hex(a: str, b: str, k: float) -> str:
    ra, ga, ba = _hex_to_rgb(a)
    rb, gb, bb = _hex_to_rgb(b)
    return _rgb_to_hex((ra + (rb - ra) * k, ga + (gb - ga) * k, ba + (bb - ba) * k))


def resolve_sky_tone(mode: str, hour: float | None = None) -> Dict[str, Any]:
    """Return the active SkyTone dictionary matching hairuhi/haneul-tabs/src/Sky.cs."""
    if mode in SKY_TONES:
        return dict(SKY_TONES[mode])
    if hour is None:
        now = datetime.datetime.now()
        hour = now.hour + now.minute / 60.0 + now.second / 3600.0
    hour = hour % 24.0
    marks = [0.0, 5.0, 6.5, 9.0, 16.0, 18.3, 20.3, 24.0]
    tones = [
        SKY_TONES["night"],
        SKY_TONES["night"],
        SKY_TONES["dawn"],
        SKY_TONES["day"],
        SKY_TONES["day"],
        SKY_TONES["dusk"],
        SKY_TONES["night"],
        SKY_TONES["night"],
    ]
    for i in range(len(marks) - 1):
        if hour <= marks[i + 1]:
            span = marks[i + 1] - marks[i]
            k = _smoothstep((hour - marks[i]) / span) if span > 0 else 0.0
            a, b = tones[i], tones[i + 1]
            if a is b or k <= 0.0:
                return dict(a)
            if k >= 1.0:
                return dict(b)
            return {
                "top": _mix_hex(a["top"], b["top"], k),
                "high": _mix_hex(a["high"], b["high"], k),
                "mid": _mix_hex(a["mid"], b["mid"], k),
                "low": _mix_hex(a["low"], b["low"], k),
                "cloud": _mix_hex(a["cloud"], b["cloud"], k),
                "glow": _mix_hex(a["glow"], b["glow"], k),
                "cloudAmount": a["cloudAmount"] + (b["cloudAmount"] - a["cloudAmount"]) * k,
                "glowAmount": a["glowAmount"] + (b["glowAmount"] - a["glowAmount"]) * k,
                "stars": max(0.0, (a["stars"] + (b["stars"] - a["stars"]) * k) * 2.0 - 1.0),
                "night": a["night"] + (b["night"] - a["night"]) * k,
            }
    return dict(SKY_TONES["night"])


DEFAULT_CONFIG: Dict[str, Any] = {
    "version": APP_VERSION,
    "theme": "haneul",
    "haneulSky": "auto",
    "gridCols": 5,
    "gridRows": 3,
    "pages": [
        {
            "id": "page_media",
            "title": "미디어 & 시스템",
            "icon": "play.circle.fill",
            "accentColor": "#00F5D4",
            "buttons": [
                _btn("m_prev", 0, "이전 곡", "Media", "backward.fill", "#00F5D4", "media", "prev_track"),
                _btn("m_play", 1, "재생/일시정지", "Play/Pause", "playpause.fill", "#00F5D4", "media", "play_pause"),
                _btn("m_next", 2, "다음 곡", "Media", "forward.fill", "#00F5D4", "media", "next_track"),
                _btn("m_mute", 3, "음소거", "Mute", "speaker.slash.fill", "#FF5C5C", "media", "volume_mute", True),
                _btn("m_voldown", 4, "볼륨 -5%", "Audio", "speaker.wave.1.fill", "#4C9BEA", "media", "volume_down"),
                _btn("m_volup", 5, "볼륨 +5%", "Audio", "speaker.wave.3.fill", "#00BBF9", "media", "volume_up"),
                _btn("m_snip", 6, "영역 캡처", "Win+Shift+S", "camera.viewfinder", "#00F5D4", "hotkey", "win+shift+s"),
                _btn("m_prtsc", 7, "전체 캡처", "Win+PrtSc", "camera.fill", "#00BBF9", "hotkey", "win+printscreen"),
                _btn("m_lock", 8, "화면 잠금", "Lock PC", "lock.fill", "#FEE440", "system", "lock"),
                _btn("m_desk", 9, "바탕화면", "Win+D", "display", "#4C9BEA", "hotkey", "win+d"),
                _btn("m_notif", 10, "알림 센터", "Win+N", "bell.fill", "#9B5DE5", "hotkey", "win+n"),
                _btn("m_set", 11, "윈도우 설정", "Settings", "gearshape.fill", "#4C9BEA", "url", "ms-settings:"),
                _btn("m_sound", 12, "사운드 설정", "Sound", "slider.horizontal.3", "#00BBF9", "url", "ms-settings:sound"),
                _btn("m_exp", 13, "파일 탐색기", "Win+E", "folder.fill", "#FEE440", "hotkey", "win+e"),
                _btn("m_moff", 14, "모니터 끄기", "Sleep", "moon.stars.fill", "#9B5DE5", "system", "monitor_off"),
            ],
        },
        {
            "id": "page_work",
            "title": "윈도우 11 업무",
            "icon": "rectangle.grid.2x2.fill",
            "accentColor": "#00BBF9",
            "buttons": [
                _btn("w_dprev", 0, "이전 데스크톱", "Ctrl+Win+←", "arrow.left.square.fill", "#00BBF9", "hotkey", "ctrl+win+left"),
                _btn("w_dnext", 1, "다음 데스크톱", "Ctrl+Win+→", "arrow.right.square.fill", "#00BBF9", "hotkey", "ctrl+win+right"),
                _btn("w_dnew", 2, "새 데스크톱", "Ctrl+Win+D", "plus.rectangle.on.rectangle", "#4C9BEA", "hotkey", "ctrl+win+d"),
                _btn("w_taskv", 3, "작업 보기", "Win+Tab", "rectangle.grid.2x2.fill", "#00F5D4", "hotkey", "win+tab"),
                _btn("w_sleft", 4, "왼쪽 스냅", "Win+←", "rectangle.lefthalf.filled", "#4C9BEA", "hotkey", "win+left"),
                _btn("w_sright", 5, "오른쪽 스냅", "Win+→", "rectangle.righthalf.filled", "#4C9BEA", "hotkey", "win+right"),
                _btn("w_slay", 6, "스냅 레이아웃", "Win+Z", "rectangle.split.2x1.fill", "#9B5DE5", "hotkey", "win+z"),
                _btn("w_copy", 7, "복사", "Ctrl+C", "doc.on.doc.fill", "#38EF7D", "hotkey", "ctrl+c"),
                _btn("w_paste", 8, "붙여넣기", "Ctrl+V", "doc.on.clipboard.fill", "#38EF7D", "hotkey", "ctrl+v"),
                _btn("w_clip", 9, "클립보드", "Win+V", "list.clipboard.fill", "#FEE440", "hotkey", "win+v"),
                _btn("w_undo", 10, "실행 취소", "Ctrl+Z", "arrow.uturn.backward", "#F15BB5", "hotkey", "ctrl+z"),
                _btn("w_redo", 11, "다시 실행", "Ctrl+Y", "arrow.uturn.forward", "#F15BB5", "hotkey", "ctrl+y"),
                _btn("w_taskm", 12, "작업 관리자", "Ctrl+Shift+Esc", "cpu", "#FF5C5C", "hotkey", "ctrl+shift+esc"),
                _btn("w_term", 13, "터미널", "Windows Term", "terminal.fill", "#00F5D4", "app", "wt.exe"),
                _btn("w_emoji", 14, "이모지 패널", "Win+.", "face.smiling.fill", "#FEE440", "hotkey", "win+period"),
            ],
        },
        {
            "id": "page_apps",
            "title": "앱 & AI 런처",
            "icon": "sparkles",
            "accentColor": "#9B5DE5",
            "buttons": [
                _btn("a_claude", 0, "Claude", "AI Web", "sparkles", "#F15BB5", "url", "https://claude.ai"),
                _btn("a_chatgpt", 1, "ChatGPT", "AI Web", "bubble.left.and.bubble.right.fill", "#00F5D4", "url", "https://chatgpt.com"),
                _btn("a_gemini", 2, "Gemini", "AI Web", "wand.and.stars", "#4C9BEA", "url", "https://gemini.google.com"),
                _btn("a_yt", 3, "YouTube", "Web", "play.rectangle.fill", "#FF5C5C", "url", "https://www.youtube.com"),
                _btn("a_naver", 4, "Naver", "Web", "globe", "#38EF7D", "url", "https://www.naver.com"),
                _btn("a_github", 5, "GitHub", "Dev", "chevron.left.forwardslash.chevron.right", "#9B5DE5", "url", "https://github.com"),
                _btn("a_note", 6, "메모장", "Notepad", "note.text", "#FEE440", "app", "notepad.exe"),
                _btn("a_calc", 7, "계산기", "Calculator", "plus.slash.minus", "#00BBF9", "app", "calc.exe"),
                _btn("a_paint", 8, "그림판", "Paint", "paintbrush.fill", "#F15BB5", "app", "mspaint.exe"),
                _btn("a_excel", 9, "Excel", "Office", "tablecells.fill", "#38EF7D", "app", "excel.exe"),
                _btn("a_down", 10, "다운로드", "Folder", "arrow.down.circle.fill", "#00BBF9", "folder", "Downloads"),
                _btn("a_docs", 11, "문서 폴더", "Folder", "doc.fill", "#4C9BEA", "folder", "Documents"),
                _btn("a_disc", 12, "디스코드", "Web App", "headphones", "#9B5DE5", "url", "https://discord.com/app"),
                _btn("a_spot", 13, "스포티파이", "Music", "music.note", "#38EF7D", "url", "https://open.spotify.com"),
                _btn("a_code", 14, "VS Code", "Editor", "terminal.fill", "#00BBF9", "app", "code"),
            ],
        },
        {
            "id": "page_stream",
            "title": "방송 & 디스코드",
            "icon": "video.fill",
            "accentColor": "#F15BB5",
            "buttons": [
                _btn("s_mic", 0, "디코 마이크", "Ctrl+Shift+M", "mic.slash.fill", "#F15BB5", "hotkey", "ctrl+shift+m", True),
                _btn("s_deaf", 1, "디코 헤드셋", "Ctrl+Shift+D", "headphones", "#9B5DE5", "hotkey", "ctrl+shift+d", True),
                _btn("s_obs_s", 2, "OBS 방송", "Start/Stop", "video.fill", "#FF5C5C", "hotkey", "ctrl+alt+shift+f1", True),
                _btn("s_obs_r", 3, "OBS 녹화", "Record", "record.circle", "#FF5C5C", "hotkey", "ctrl+alt+shift+f2", True),
                _btn("s_sc1", 4, "OBS 장면 1", "Scene 1", "number.1.circle.fill", "#00F5D4", "hotkey", "ctrl+alt+shift+f5"),
                _btn("s_sc2", 5, "OBS 장면 2", "Scene 2", "number.2.circle.fill", "#00BBF9", "hotkey", "ctrl+alt+shift+f6"),
                _btn("s_sc3", 6, "OBS 장면 3", "Scene 3", "number.3.circle.fill", "#9B5DE5", "hotkey", "ctrl+alt+shift+f7"),
                _btn("s_gbar", 7, "게임 바", "Win+G", "gamecontroller.fill", "#38EF7D", "hotkey", "win+g"),
                _btn("s_grec", 8, "게임 녹화", "Win+Alt+R", "record.circle", "#F15BB5", "hotkey", "win+alt+r", True),
                _btn("s_clip", 9, "최근 30초", "Win+Alt+G", "film.fill", "#FEE440", "hotkey", "win+alt+g"),
                _btn("s_mic_set", 10, "마이크 설정", "Privacy", "mic.fill", "#4C9BEA", "url", "ms-settings:privacy-microphone"),
                _btn("s_resmon", 11, "리소스 모니터", "System", "bolt.fill", "#00F5D4", "app", "resmon.exe"),
                _btn("s_mixer", 12, "오디오 믹서", "SndVol", "slider.horizontal.3", "#00BBF9", "app", "sndvol.exe"),
                _btn("s_night", 13, "야간 모드", "Night Light", "sun.max.fill", "#FEE440", "url", "ms-settings:nightlight"),
                _btn("s_tbar", 14, "작업표시줄", "Win+T", "menubar.dock.rectangle", "#9B5DE5", "hotkey", "win+t"),
            ],
        },
    ],
}


def get_default_config() -> Dict[str, Any]:
    """Return a deep copy of the default configuration."""
    return copy.deepcopy(DEFAULT_CONFIG)
