"""Self-contained zero-expiry standalone iOS Home Screen app (PWA) for Haneul Deck (하늘덱).

Runs 100% offline over local Wi-Fi (zero CDN dependencies), auto-connects to the host PC
WebSocket (`ws://<host>/ws`), matches Haneul Tabs & Neon Glow 60fps animations, and includes
iOS 18 WebKit switch haptic feedback plus an optional synthesized tactile click sound.
"""

from __future__ import annotations

import json
from typing import Dict

MANIFEST_JSON: Dict[str, object] = {
    "name": "하늘덱 (Haneul Deck)",
    "short_name": "하늘덱",
    "start_url": "/",
    "display": "fullscreen",
    "orientation": "landscape",
    "background_color": "#2F78C4",
    "theme_color": "#111A33",
    "icons": [
        {
            "src": "/apple-touch-icon.png",
            "sizes": "256x256",
            "type": "image/png",
            "purpose": "any maskable",
        },
        {
            "src": "/icon-512.png",
            "sizes": "512x512",
            "type": "image/png",
            "purpose": "any maskable",
        },
    ],
}

# Crisp 24x24 inline SVG inner paths for every SF Symbol in presets.SF_SYMBOLS + page icons.
SVGS: Dict[str, str] = {
    "playpause.fill": '<path fill="currentColor" d="M3 6.2a1 1 0 0 1 1.54-.84l7 4.6a1 1 0 0 1 0 1.68l-7 4.6A1 1 0 0 1 3 15.4V6.2ZM14 6a1 1 0 0 1 2 0v12a1 1 0 1 1-2 0V6Zm5 0a1 1 0 0 1 2 0v12a1 1 0 1 1-2 0V6Z"/>',
    "play.circle.fill": '<path fill="currentColor" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm-1.8 6.4 5.7 3.6-5.7 3.6V8.4Z"/>',
    "backward.fill": '<path fill="currentColor" d="M11.6 6.2a1 1 0 0 1 .4.8v10a1 1 0 0 1-1.6.8l-7-5a1 1 0 0 1 0-1.6l7-5a1 1 0 0 1 1.2 0Zm9 0a1 1 0 0 1 .4.8v10a1 1 0 0 1-1.6.8l-7-5a1 1 0 0 1 0-1.6l7-5a1 1 0 0 1 1.2 0Z"/>',
    "forward.fill": '<path fill="currentColor" d="M4.4 6.2a1 1 0 0 0-.4.8v10a1 1 0 0 0 1.6.8l7-5a1 1 0 0 0 0-1.6l-7-5a1 1 0 0 0-1.2 0Zm9 0a1 1 0 0 0-.4.8v10a1 1 0 0 0 1.6.8l7-5a1 1 0 0 0 0-1.6l-7-5a1 1 0 0 0-1.2 0Z"/>',
    "speaker.wave.3.fill": '<path fill="currentColor" d="M4 9h4l5-4v14l-5-4H4V9Z"/><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M16 9a4 4 0 0 1 0 6m2.8-9a8 8 0 0 1 0 12"/>',
    "speaker.wave.1.fill": '<path fill="currentColor" d="M5 9h4l5-4v14l-5-4H5V9Z"/><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M17.2 9.2a4 4 0 0 1 0 5.6"/>',
    "speaker.slash.fill": '<path fill="currentColor" d="M4 9h4l5-4v14l-5-4H4V9Z"/><path fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" d="m16 9 5 6m0-6-5 6"/>',
    "camera.viewfinder": '<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M4 8V6a2 2 0 0 1 2-2h2m8 0h2a2 2 0 0 1 2 2v2M4 16v2a2 2 0 0 0 2 2h2m8 0h2a2 2 0 0 0 2-2v-2"/><circle cx="12" cy="12" r="3" fill="currentColor"/>',
    "camera.fill": '<path fill="currentColor" d="M8.5 5 7 7H4.5A2.5 2.5 0 0 0 2 9.5v8A2.5 2.5 0 0 0 4.5 20h15a2.5 2.5 0 0 0 2.5-2.5v-8A2.5 2.5 0 0 0 19.5 7H17l-1.5-2h-7Zm3.5 12a3.5 3.5 0 1 1 0-7 3.5 3.5 0 0 1 0 7Z"/>',
    "lock.fill": '<path fill="currentColor" d="M7 10V7.5a5 5 0 0 1 10 0V10h1.2A1.8 1.8 0 0 1 20 11.8v8.4a1.8 1.8 0 0 1-1.8 1.8H5.8A1.8 1.8 0 0 1 4 20.2v-8.4A1.8 1.8 0 0 1 5.8 10H7Zm2.2 0h5.6V7.5a2.8 2.8 0 1 0-5.6 0V10Z"/>',
    "display": '<rect x="2.5" y="4" width="19" height="13" rx="2.2" fill="none" stroke="currentColor" stroke-width="2"/><path fill="currentColor" d="M9 19h6v1.8H9zM11 17h2v2.5h-2z"/>',
    "bell.fill": '<path fill="currentColor" d="M12 3a6 6 0 0 0-6 6v4l-1.7 2.6a.8.8 0 0 0 .67 1.2h14.06a.8.8 0 0 0 .67-1.2L18 13V9a6 6 0 0 0-6-6Zm-2.2 15.2a2.2 2.2 0 0 0 4.4 0H9.8Z"/>',
    "gearshape.fill": '<path fill="currentColor" d="m10.4 2.5-.6 2.1a7.4 7.4 0 0 0-1.6.9l-2-.8-1.6 2.8 1.6 1.4a7.6 7.6 0 0 0 0 1.9l-1.6 1.4 1.6 2.8 2-.8c.5.4 1 .7 1.6.9l.6 2.1h3.2l.6-2.1c.6-.2 1.1-.5 1.6-.9l2 .8 1.6-2.8-1.6-1.4a7.6 7.6 0 0 0 0-1.9l1.6-1.4-1.6-2.8-2 .8a7.4 7.4 0 0 0-1.6-.9l-.6-2.1h-3.2ZM12 14.8a2.8 2.8 0 1 1 0-5.6 2.8 2.8 0 0 1 0 5.6Z"/>',
    "slider.horizontal.3": '<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M4 6h16M4 12h16M4 18h16"/><circle cx="9" cy="6" r="2.2" fill="currentColor"/><circle cx="15" cy="12" r="2.2" fill="currentColor"/><circle cx="8" cy="18" r="2.2" fill="currentColor"/>',
    "folder.fill": '<path fill="currentColor" d="M3 6.8A2.3 2.3 0 0 1 5.3 4.5h4l2 2.2h7.4A2.3 2.3 0 0 1 21 9v8.5a2.3 2.3 0 0 1-2.3 2.3H5.3A2.3 2.3 0 0 1 3 17.5V6.8Z"/>',
    "moon.stars.fill": '<path fill="currentColor" d="M14.8 3.2A8.5 8.5 0 1 0 20.8 15 6.8 6.8 0 0 1 14.8 3.2ZM18 4.2l.6 1.5 1.5.6-1.5.6L18 8.4l-.6-1.5-1.5-.6 1.5-.6.6-1.5Zm2.3 4.6.4 1 1 .4-1 .4-.4 1-.4-1-1-.4 1-.4.4-1Z"/>',
    "arrow.left.square.fill": '<path fill="currentColor" d="M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Zm7.4 5.2-3.9 3.8 3.9 3.8 1.4-1.4-1.5-1.4H16v-2h-3.7l1.5-1.4-1.4-1.4Z"/>',
    "arrow.right.square.fill": '<path fill="currentColor" d="M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Zm6.6 5.2-1.4 1.4 1.5 1.4H8v2h3.7l-1.5 1.4 1.4 1.4 3.9-3.8-3.9-3.8Z"/>',
    "plus.rectangle.on.rectangle": '<rect x="3" y="7" width="13" height="12" rx="2.2" fill="none" stroke="currentColor" stroke-width="2"/><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M8 7V5a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-3M9.5 10.5v5M7 13h5"/>',
    "rectangle.grid.2x2.fill": '<rect x="3" y="3" width="8" height="8" rx="2" fill="currentColor"/><rect x="13" y="3" width="8" height="8" rx="2" fill="currentColor"/><rect x="3" y="13" width="8" height="8" rx="2" fill="currentColor"/><rect x="13" y="13" width="8" height="8" rx="2" fill="currentColor"/>',
    "rectangle.lefthalf.filled": '<rect x="3" y="4.5" width="18" height="15" rx="2.5" fill="none" stroke="currentColor" stroke-width="2"/><path fill="currentColor" d="M5.5 4.5H12v15H5.5A2.5 2.5 0 0 1 3 17V7a2.5 2.5 0 0 1 2.5-2.5Z"/>',
    "rectangle.righthalf.filled": '<rect x="3" y="4.5" width="18" height="15" rx="2.5" fill="none" stroke="currentColor" stroke-width="2"/><path fill="currentColor" d="M12 4.5h6.5A2.5 2.5 0 0 1 21 7v10a2.5 2.5 0 0 1-2.5 2.5H12v-15Z"/>',
    "rectangle.split.2x1.fill": '<rect x="3" y="4.5" width="8" height="15" rx="2" fill="currentColor"/><rect x="13" y="4.5" width="8" height="15" rx="2" fill="currentColor"/>',
    "doc.on.doc.fill": '<rect x="8.5" y="7.5" width="11" height="13.5" rx="2" fill="currentColor"/><path fill="currentColor" opacity="0.65" d="M6.5 3h7.5a2 2 0 0 1 2 2v1h-6a3 3 0 0 0-3 3v8H6.5A2 2 0 0 1 4.5 15V5a2 2 0 0 1 2-2Z"/>',
    "doc.on.clipboard.fill": '<path fill="currentColor" d="M9 3.5h6a1.5 1.5 0 0 1 1.5 1.5h2A2 2 0 0 1 20.5 7v12a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h2A1.5 1.5 0 0 1 9 3.5Zm0 3v1.2h6V6.5H9Z"/>',
    "list.clipboard.fill": '<path fill="currentColor" d="M9 3.5h6a1.5 1.5 0 0 1 1.5 1.5h2A2 2 0 0 1 20.5 7v12a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h2A1.5 1.5 0 0 1 9 3.5Z"/><path fill="none" stroke="rgba(255,255,255,0.85)" stroke-width="1.8" stroke-linecap="round" d="M8 11.5h8M8 15h8M8 18h5"/>',
    "arrow.uturn.backward": '<path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="M9 5 4 9.5 9 14M4 9.5h10.5a5.5 5.5 0 0 1 0 11H11"/>',
    "arrow.uturn.forward": '<path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" d="m15 5 5 4.5-5 4.5M20 9.5H9.5a5.5 5.5 0 0 0 0 11H13"/>',
    "cpu": '<rect x="6" y="6" width="12" height="12" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><rect x="9.5" y="9.5" width="5" height="5" rx="1" fill="currentColor"/><path stroke="currentColor" stroke-width="1.8" stroke-linecap="round" d="M9 3v3m6-3v3M9 18v3m6-3v3M3 9h3m-3 6h3m12-6h3m-3 6h3"/>',
    "terminal.fill": '<rect x="2.5" y="4.5" width="19" height="15" rx="2.5" fill="currentColor"/><path fill="none" stroke="rgba(255,255,255,0.85)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="m7 9.5 3 2.5-3 2.5m5.5 0H17"/>',
    "face.smiling.fill": '<path fill="currentColor" d="M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19ZM8.5 9a1.2 1.2 0 1 1 0 2.4 1.2 1.2 0 0 1 0-2.4Zm7 0a1.2 1.2 0 1 1 0 2.4 1.2 1.2 0 0 1 0-2.4Zm-7.6 5.2a1 1 0 0 1 1.4-.2 4.6 4.6 0 0 0 5.4 0 1 1 0 1 1 1.2 1.6 6.6 6.6 0 0 1-7.8 0 1 1 0 0 1-.2-1.4Z"/>',
    "sparkles": '<path fill="currentColor" d="M12 2.5 14 8l5.5 2L14 12l-2 5.5L10 12 4.5 10 10 8l2-5.5Zm6.5 12.5.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8.8-2.2ZM5.5 15l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8L3 17.5l1.8-.7.7-1.8Z"/>',
    "bubble.left.and.bubble.right.fill": '<path fill="currentColor" d="M3 6.5A2.5 2.5 0 0 1 5.5 4h8A2.5 2.5 0 0 1 16 6.5v5a2.5 2.5 0 0 1-2.5 2.5H9l-3.6 2.8A.6.6 0 0 1 4.4 16V14A2.5 2.5 0 0 1 3 11.5v-5Zm14.5 2.5H19a2 2 0 0 1 2 2v4a2 2 0 0 1-1.5 1.9V19a.6.6 0 0 1-1 .45L15.7 17H11a2 2 0 0 1-1.8-1.2h4.3a4.5 4.5 0 0 0 4-4.5V9Z"/>',
    "wand.and.stars": '<path fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" d="m4.5 19.5 10-10"/><path fill="currentColor" d="m16.2 3.8.9 2.1 2.1.9-2.1.9-.9 2.1-.9-2.1-2.1-.9 2.1-.9.9-2.1Zm-8 1.4.6 1.4 1.4.6-1.4.6-.6 1.4-.6-1.4-1.4-.6 1.4-.6.6-1.4Zm10.8 7 .6 1.4 1.4.6-1.4.6-.6 1.4-.6-1.4-1.4-.6 1.4-.6.6-1.4Z"/>',
    "play.rectangle.fill": '<path fill="currentColor" d="M4.5 4.5h15A2.5 2.5 0 0 1 22 7v10a2.5 2.5 0 0 1-2.5 2.5h-15A2.5 2.5 0 0 1 2 17V7a2.5 2.5 0 0 1 2.5-2.5Zm5.5 4.1v6.8l5.6-3.4-5.6-3.4Z"/>',
    "globe": '<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.9"/><ellipse cx="12" cy="12" rx="4" ry="9" fill="none" stroke="currentColor" stroke-width="1.7"/><path stroke="currentColor" stroke-width="1.7" d="M3.5 9h17M3.5 15h17"/>',
    "chevron.left.forwardslash.chevron.right": '<path fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" d="m8 7-5 5 5 5m8-10 5 5-5 5m-2.5-12-3 14"/>',
    "note.text": '<rect x="4" y="3.5" width="16" height="17" rx="2.5" fill="none" stroke="currentColor" stroke-width="2"/><path stroke="currentColor" stroke-width="1.8" stroke-linecap="round" d="M8 8.5h8M8 12h8M8 15.5h5"/>',
    "plus.slash.minus": '<path fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" d="M6.5 4.5v5M4 7h5m11 10h-5m4.5-12-15 15"/>',
    "paintbrush.fill": '<path fill="currentColor" d="M19.8 3.6a1.8 1.8 0 0 0-2.5.1L9.6 12l2.4 2.4 7.8-8.3a1.8 1.8 0 0 0 0-2.5ZM8.6 13.3C6 13.5 5 15.6 4.7 17.5c-.2 1.2-.9 2-1.9 2.5 2.4.7 5.9.5 7.4-1.4a3.3 3.3 0 0 0-1.6-5.3Z"/>',
    "tablecells.fill": '<rect x="3" y="4" width="18" height="16" rx="2.2" fill="none" stroke="currentColor" stroke-width="2"/><path stroke="currentColor" stroke-width="1.8" d="M3 9.5h18M3 14.5h18M9.5 4v16M14.5 4v16"/>',
    "arrow.down.circle.fill": '<path fill="currentColor" d="M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19Zm1 5v5.6l2.4-2.4 1.4 1.4-4.8 4.8-4.8-4.8 1.4-1.4 2.4 2.4V7.5h2Z"/>',
    "doc.fill": '<path fill="currentColor" d="M7 2.8h6.8L19 8v11.2a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4.8a2 2 0 0 1 2-2Zm6.5 1.8v4.2h4.2l-4.2-4.2Z"/>',
    "headphones": '<path fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" d="M4.5 15v-2.5a7.5 7.5 0 0 1 15 0V15"/><rect x="3" y="13.5" width="4" height="6.5" rx="2" fill="currentColor"/><rect x="17" y="13.5" width="4" height="6.5" rx="2" fill="currentColor"/>',
    "music.note": '<path fill="currentColor" d="M17.5 3.2 9.5 5v9.8a3.2 3.2 0 1 0 2 3V8.9l6-1.3v5.4a3.2 3.2 0 1 0 2 3V3.2h-2Z"/>',
    "mic.fill": '<rect x="9" y="3" width="6" height="10.5" rx="3" fill="currentColor"/><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3.2M9 21h6"/>',
    "mic.slash.fill": '<rect x="9" y="3" width="6" height="10.5" rx="3" fill="currentColor"/><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3.2M9 21h6M4 4l16 16"/>',
    "video.fill": '<rect x="2.5" y="6" width="13.5" height="12" rx="2.5" fill="currentColor"/><path fill="currentColor" d="m17 10 4.5-2.6v9.2L17 14v-4Z"/>',
    "record.circle": '<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="4.5" fill="currentColor"/>',
    "number.1.circle.fill": '<path fill="currentColor" d="M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19Zm1 14h-2V9.8l-1.9 1.1-1-1.6 3.2-1.8H13v9Z"/>',
    "number.2.circle.fill": '<path fill="currentColor" d="M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19Zm-3.1 14v-1.6l3.6-3.4c.6-.5.8-.9.8-1.4 0-.7-.6-1.1-1.3-1.1-.8 0-1.3.4-1.5 1.1l-1.9-.6c.4-1.5 1.6-2.4 3.4-2.4 2 0 3.3 1.1 3.3 2.9 0 1.1-.5 1.9-1.6 2.9l-2 1.8h3.7v1.8H8.9Z"/>',
    "number.3.circle.fill": '<path fill="currentColor" d="M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19Zm3.1 11.4c0 1.8-1.5 2.9-3.6 2.9-1.9 0-3.2-.9-3.5-2.4l1.9-.5c.2.7.8 1.1 1.6 1.1.9 0 1.5-.4 1.5-1.1s-.6-1.1-1.6-1.1h-.8v-1.7h.8c.9 0 1.4-.4 1.4-1s-.5-1-1.3-1c-.7 0-1.3.4-1.4 1l-1.9-.5c.3-1.4 1.5-2.3 3.3-2.3 1.9 0 3.3 1 3.3 2.6 0 1-.5 1.7-1.4 2 1 .3 1.7 1.1 1.7 2Z"/>',
    "gamecontroller.fill": '<path fill="currentColor" d="M6.8 7h10.4a4.5 4.5 0 0 1 4.4 3.6l.8 4.4a3 3 0 0 1-5.1 2.6L15 15.3H9l-2.3 2.3A3 3 0 0 1 1.6 15l.8-4.4A4.5 4.5 0 0 1 6.8 7Zm1.4 2.5v1.6H6.6v1.6h1.6v1.6h1.6v-1.6h1.6v-1.6H9.8V9.5H8.2Zm8.3.9a1.1 1.1 0 1 0 0 2.2 1.1 1.1 0 0 0 0-2.2Zm-1.8 1.8a1.1 1.1 0 1 0 0 2.2 1.1 1.1 0 0 0 0-2.2Z"/>',
    "film.fill": '<rect x="3" y="4.5" width="18" height="15" rx="2.2" fill="none" stroke="currentColor" stroke-width="2"/><path stroke="currentColor" stroke-width="1.8" d="M7.5 4.5v15M16.5 4.5v15M3 9.5h4.5m9 0H21M3 14.5h4.5m9 0H21"/>',
    "bolt.fill": '<path fill="currentColor" d="M13.5 2.5 5 13h6l-1.2 8.5L19 10.8h-6.2l.7-8.3Z"/>',
    "sun.max.fill": '<circle cx="12" cy="12" r="4.5" fill="currentColor"/><path stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M12 2.5v2.3m0 14.4v2.3M2.5 12h2.3m14.4 0h2.3M5.3 5.3l1.6 1.6m10.2 10.2 1.6 1.6M18.7 5.3l-1.6 1.6M6.9 17.1l-1.6 1.6"/>',
    "cloud.fill": '<path fill="currentColor" d="M7.2 18.5h10.2a4.1 4.1 0 0 0 .7-8.1A5.8 5.8 0 0 0 6.8 9.2a4.7 4.7 0 0 0 .4 9.3Z"/>',
    "menubar.dock.rectangle": '<rect x="3" y="4.5" width="18" height="15" rx="2.4" fill="none" stroke="currentColor" stroke-width="2"/><rect x="6" y="14.5" width="12" height="2.4" rx="1.2" fill="currentColor"/>',
    "desktopcomputer": '<rect x="2.5" y="4" width="19" height="13" rx="2.2" fill="none" stroke="currentColor" stroke-width="2"/><path fill="currentColor" d="M8.5 19.5h7v1.7h-7zM11 17h2v2.8h-2z"/>',
}


def render_pwa_html() -> str:
    """Return the complete standalone zero-expiry iOS web app HTML."""
    from presets import APP_VERSION
    svgs_json = json.dumps(SVGS, ensure_ascii=False)
    return _HTML_TEMPLATE.replace("__SVGS_JSON__", svgs_json).replace("__APP_VERSION__", APP_VERSION)


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="하늘덱">
<meta name="theme-color" content="#111A33">
<link rel="manifest" href="/manifest.json">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<title>하늘덱 (Haneul Deck)</title>
<style>
:root {
  --ink: #111A33;
  --ink-dim: rgba(17, 26, 51, 0.70);
  --glass: rgba(255, 255, 255, 0.65);
  --bar: rgba(255, 255, 255, 0.56);
  --line: rgba(255, 255, 255, 0.62);
  --field: rgba(255, 255, 255, 0.74);
  --active: #111A33;
  --active-ink: #FFFFFF;
  --track: rgba(17, 26, 51, 0.20);
  --knob: #FFFFFF;
  --busy: #4C9BEA;
  --coral: #D9423F;
  --page-accent: #00F5D4;
  --key-radius: 22px;
}

* {
  box-sizing: border-box;
  -webkit-tap-highlight-color: transparent;
  user-select: none;
  -webkit-user-select: none;
  touch-action: manipulation;
}

html, body {
  margin: 0;
  padding: 0;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: #2F78C4;
  color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", sans-serif;
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
}

/* Hidden iOS 18 WebKit switch haptic trigger */
.hd-haptic-box {
  position: fixed;
  left: -9999px;
  top: -9999px;
  width: 1px;
  height: 1px;
  opacity: 0;
  pointer-events: none;
  overflow: hidden;
}

/* Animated Sky & Neon Backdrops */
#sky-canvas, #neon-bg {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 0;
}

#neon-bg {
  display: none;
  background: #070913;
  overflow: hidden;
}
body.theme-neon #sky-canvas { display: none; }
body.theme-neon #neon-bg { display: block; }

.neon-orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(85px);
  opacity: 0.26;
  animation: orbFloat 11s ease-in-out infinite alternate;
}
.neon-orb.a {
  width: 58vw; height: 58vw;
  left: -12vw; top: -18vw;
  background: var(--page-accent);
}
.neon-orb.b {
  width: 52vw; height: 52vw;
  right: -12vw; bottom: -18vw;
  background: #9B5DE5;
  animation-delay: -5.5s;
}
.neon-dots {
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  background-image: radial-gradient(rgba(255,255,255,0.06) 1px, transparent 1px);
  background-size: 28px 28px;
}
@keyframes orbFloat {
  0% { transform: translate(0, 0) scale(1); }
  100% { transform: translate(6vw, 5vh) scale(1.12); }
}

/* Main Safe-Area App Shell */
#app {
  position: relative;
  z-index: 1;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: max(8px, env(safe-area-inset-top))
           max(14px, env(safe-area-inset-right))
           max(8px, env(safe-area-inset-bottom))
           max(14px, env(safe-area-inset-left));
}

/* Install Guide Banner (auto-hidden inside standalone Home Screen app) */
#install-banner {
  display: none;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 6px 12px;
  border-radius: 999px;
  background: var(--bar);
  border: 1px solid var(--line);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  font-size: 11.5px;
  font-weight: 600;
  color: var(--ink);
  box-shadow: 0 4px 16px rgba(17, 26, 51, 0.14);
}
#install-banner.show { display: flex; }
#install-banner button {
  border: none;
  border-radius: 999px;
  background: var(--active);
  color: var(--active-ink);
  padding: 4px 10px;
  font-size: 11px;
  font-weight: 700;
  cursor: pointer;
  flex-shrink: 0;
}

/* Floating Telemetry HUD Bar */
#hud {
  display: flex;
  align-items: center;
  padding: 7px 14px;
  border-radius: 999px;
  background: var(--bar);
  border: 1px solid var(--line);
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
  box-shadow: 0 4px 14px rgba(17, 26, 51, 0.10);
  flex-shrink: 0;
}
#hud > * + * {
  margin-left: 11px;
}
#hud > .spacer {
  margin-left: 0;
}
body.theme-neon #hud {
  background: rgba(14, 20, 40, 0.85);
  border-color: color-mix(in srgb, var(--page-accent) 45%, transparent);
  box-shadow: 0 0 18px color-mix(in srgb, var(--page-accent) 18%, transparent);
}

.pill {
  display: inline-flex;
  align-items: center;
  padding: 5px 12px;
  border-radius: 999px;
  background: var(--field);
  color: var(--ink);
  font-size: 11.5px;
  font-weight: 700;
  border: none;
  white-space: nowrap;
}
.pill .status-dot {
  margin-right: 7px;
}
body.theme-neon .pill {
  background: rgba(255, 255, 255, 0.08);
  color: #FFFFFF;
}

.status-dot {
  width: 8px; height: 8px; border-radius: 50%;
  background: #4C9BEA;
  box-shadow: 0 0 6px #4C9BEA;
}
.status-dot.connected { background: #38EF7D; box-shadow: 0 0 7px #38EF7D; }
.status-dot.connecting { background: #FEE440; box-shadow: 0 0 7px #FEE440; }

.spacer { flex: 1; min-width: 2px; }

/* Ring Gauges */
.gauge {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 0 4px;
}
.gauge svg { width: 22px; height: 22px; transform: rotate(-90deg); }
.gauge-track { fill: none; stroke: var(--track); stroke-width: 3; }
body.theme-neon .gauge-track { stroke: rgba(255,255,255,0.14); }
.gauge-arc {
  fill: none;
  stroke-width: 3;
  stroke-linecap: round;
  transition: stroke-dashoffset 0.45s cubic-bezier(0.22, 1, 0.36, 1);
}
.gauge-meta { line-height: 1.05; }
.gauge-lbl { font-size: 8px; font-weight: 800; color: var(--ink-dim); }
body.theme-neon .gauge-lbl { color: rgba(255,255,255,0.58); }
.gauge-val { font-size: 10.5px; font-weight: 800; font-variant-numeric: tabular-nums; color: var(--ink); }
body.theme-neon .gauge-val { color: #FFFFFF; }

/* Volume Slider */
.vol-wrap {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--field);
}
body.theme-neon .vol-wrap { background: rgba(255,255,255,0.07); }
.vol-mute {
  width: 22px; height: 22px; border: none; background: transparent; padding: 0;
  color: var(--ink); display: flex; align-items: center; justify-content: center;
  cursor: pointer;
}
.vol-mute.muted { color: var(--coral); }
body.theme-neon .vol-mute { color: var(--page-accent); }
body.theme-neon .vol-mute.muted { color: #FF5C5C; }
.vol-track {
  position: relative;
  width: 104px;
  height: 24px;
  display: flex;
  align-items: center;
  touch-action: none;
  cursor: pointer;
}
.vol-rail {
  width: 100%; height: 6px; border-radius: 999px; background: var(--track);
  position: relative; overflow: hidden;
}
body.theme-neon .vol-rail { background: rgba(255,255,255,0.14); }
.vol-fill {
  position: absolute; left: 0; top: 0; bottom: 0; border-radius: 999px;
  background: var(--active);
  width: 65%;
}
body.theme-neon .vol-fill {
  background: var(--page-accent);
  box-shadow: 0 0 8px var(--page-accent);
}
.vol-knob {
  position: absolute;
  width: 14px; height: 14px; border-radius: 50%;
  background: var(--knob);
  box-shadow: 0 2px 6px rgba(0,0,0,0.25);
  transform: translateX(-50%);
  left: 65%;
  transition: width 0.16s, height 0.16s;
}
.vol-track.dragging .vol-knob { width: 18px; height: 18px; }
body.theme-neon .vol-knob { background: #FFFFFF; box-shadow: 0 0 10px var(--page-accent); }
.vol-pct {
  width: 30px; text-align: right; font-size: 10.5px; font-weight: 800;
  font-variant-numeric: tabular-nums; color: var(--ink);
}
body.theme-neon .vol-pct { color: #FFFFFF; }

.icon-btn {
  width: 28px; height: 28px; border-radius: 50%; border: none;
  background: var(--field); color: var(--ink);
  display: inline-flex; align-items: center; justify-content: center;
  cursor: pointer; padding: 0; font-size: 12px;
}
.icon-btn svg { width: 15px; height: 15px; }
body.theme-neon .icon-btn { background: rgba(255,255,255,0.08); color: #FFFFFF; }

.theme-btn {
  border: none; border-radius: 999px; padding: 6px 11px;
  background: var(--active); color: var(--active-ink);
  font-size: 11.5px; font-weight: 800; cursor: pointer;
  display: inline-flex; align-items: center; gap: 4px;
  white-space: nowrap;
}
body.theme-neon .theme-btn { background: var(--page-accent); color: #070913; }

/* Deck Pager & Grid */
#pager-viewport {
  flex: 1;
  min-height: 0;
  position: relative;
  overflow: hidden;
  border-radius: 20px;
}
#pager-track {
  height: 100%;
  display: flex;
  transition: transform 0.36s cubic-bezier(0.22, 1, 0.36, 1);
  will-change: transform;
}
.deck-page {
  flex: 0 0 100%;
  width: 100%;
  height: 100%;
  display: grid;
  gap: 9px;
  padding: 2px;
}
.deck-page.layout-large {
  gap: 12px;
  padding: 4px 6px;
  place-items: center;
  place-content: center;
}
.deck-page.layout-large .deck-key,
.deck-page.layout-large .key-empty {
  width: 100%;
  height: 100%;
  max-width: var(--sq-size, 100%);
  max-height: var(--sq-size, 100%);
  aspect-ratio: 1 / 1;
  border-radius: 22px;
  gap: 8px;
  padding: 10px;
}
.deck-page.layout-large .key-icon-wrap {
  width: calc(60px * var(--ui-scale, 1));
  height: calc(60px * var(--ui-scale, 1));
}
.deck-page.layout-large .key-icon-wrap svg {
  width: calc(36px * var(--ui-scale, 1));
  height: calc(36px * var(--ui-scale, 1));
}
.deck-page.layout-large .key-label {
  font-size: calc(15.5px * var(--ui-scale, 1));
}
.deck-page.layout-large .key-sub {
  font-size: calc(11.5px * var(--ui-scale, 1));
}

body.scale-normal { --ui-scale: 1; }
body.scale-large { --ui-scale: 1.24; }
body.scale-xl { --ui-scale: 1.44; }
body.scale-large .icon-btn,
body.scale-xl .icon-btn { width: 34px; height: 34px; font-size: 15px; }
body.scale-large .icon-btn svg,
body.scale-xl .icon-btn svg { width: 18px; height: 18px; }
body.scale-large .pill,
body.scale-xl .pill { font-size: 13px; padding: 6px 12px; }
body.scale-large .page-tab,
body.scale-xl .page-tab { font-size: 13.5px; padding: 7px 14px; }
body.scale-large .dash-w-main,
body.scale-xl .dash-w-main { font-size: 19px; }
body.scale-large .dash-w-sub,
body.scale-xl .dash-w-sub { font-size: 13.5px; }
body.scale-large .dash-bar-meta,
body.scale-xl .dash-bar-meta { font-size: 14.5px; }
body.scale-large .dash-m-btn,
body.scale-xl .dash-m-btn { height: 54px; font-size: 23px; }

/* Dual-Theme Tactile Animated Keys */
.deck-key {
  position: relative;
  border: 1px solid var(--line);
  border-radius: var(--key-radius);
  background: var(--glass);
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
  box-shadow: 0 3px 10px rgba(17, 26, 51, 0.10), inset 0 1px 0 rgba(255,255,255,0.42);
  color: var(--ink);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 6px;
  cursor: pointer;
  overflow: visible;
  transform: perspective(520px) scale(1) rotateX(0deg);
  transition:
    transform 0.34s cubic-bezier(0.34, 1.56, 0.64, 1),
    background 0.18s ease,
    border-color 0.18s ease,
    box-shadow 0.22s ease,
    color 0.16s ease;
}

.deck-key.pressed {
  transform: perspective(520px) scale(0.88) rotateX(5deg);
  transition: transform 0.08s ease-out, background 0.08s ease, box-shadow 0.10s ease;
}

/* Haneul Tabs signature Night-Sky active/pressed state */
body.theme-haneul .deck-key.pressed,
body.theme-haneul .deck-key.active {
  background: var(--active);
  color: var(--active-ink);
  border-color: rgba(255,255,255,0.34);
  box-shadow: 0 6px 18px rgba(17, 26, 51, 0.32);
}

/* Neon Glow key styling */
body.theme-neon .deck-key {
  border-radius: 18px;
  background: linear-gradient(145deg, rgba(21, 29, 54, 0.92), rgba(12, 17, 36, 0.95));
  border: 1.4px solid color-mix(in srgb, var(--btn-color) 72%, transparent);
  box-shadow: 0 0 12px color-mix(in srgb, var(--btn-color) 24%, transparent), inset 0 1px 0 rgba(255,255,255,0.08);
  color: #FFFFFF;
}
body.theme-neon .deck-key.active {
  background: linear-gradient(145deg, color-mix(in srgb, var(--btn-color) 36%, #151D36), rgba(12, 17, 36, 0.96));
  border-width: 2px;
  border-color: var(--btn-color);
  box-shadow: 0 0 20px color-mix(in srgb, var(--btn-color) 65%, transparent);
}
body.theme-neon .deck-key.pressed {
  border-width: 2.2px;
  border-color: var(--btn-color);
  box-shadow: 0 0 24px var(--btn-color);
}

.key-icon-wrap {
  width: calc(44px * var(--ui-scale, 1));
  height: calc(44px * var(--ui-scale, 1));
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: color-mix(in srgb, var(--btn-color) 18%, transparent);
  transition: background 0.16s ease, color 0.16s ease;
}
body.theme-haneul .deck-key.pressed .key-icon-wrap,
body.theme-haneul .deck-key.active .key-icon-wrap {
  background: transparent;
  color: var(--active-ink) !important;
}
body.theme-neon .key-icon-wrap {
  background: transparent;
  color: var(--btn-color);
}
body.theme-neon .deck-key.pressed .key-icon-wrap,
body.theme-neon .deck-key.active .key-icon-wrap {
  color: #FFFFFF !important;
}
.key-icon-wrap svg {
  width: calc(26px * var(--ui-scale, 1));
  height: calc(26px * var(--ui-scale, 1));
}
.key-custom-img {
  width: calc(38px * var(--ui-scale, 1));
  height: calc(38px * var(--ui-scale, 1));
  object-fit: contain;
  border-radius: 8px;
}
.key-custom-emoji {
  font-size: calc(28px * var(--ui-scale, 1));
  line-height: 1;
}

/* Deck Button Style Presets (Stream Deck / Minimal) */
body.style-streamdeck .deck-key {
  background: linear-gradient(160deg, #1b202b 0%, #0d1017 100%) !important;
  color: #f8fafc !important;
  border: 2px solid var(--btn-color, #4C9BEA) !important;
  border-radius: 16px !important;
  box-shadow: inset 0 2px 1px rgba(255,255,255,0.14), inset 0 -4px 8px rgba(0,0,0,0.65), 0 6px 16px rgba(0,0,0,0.42) !important;
}
body.style-streamdeck .deck-key.pressed {
  transform: scale(0.93) !important;
  box-shadow: inset 0 3px 10px rgba(0,0,0,0.8), 0 0 18px var(--btn-color, #4C9BEA) !important;
}
body.style-streamdeck .deck-key .key-label { color: #ffffff !important; }
body.style-streamdeck .deck-key .key-sub { color: rgba(255,255,255,0.68) !important; }
body.style-minimal .deck-key {
  background: rgba(255, 255, 255, 0.94) !important;
  color: #111A33 !important;
  border: 1.5px solid rgba(17, 26, 51, 0.12) !important;
  border-top: 4px solid var(--btn-color, #4C9BEA) !important;
  border-radius: 16px !important;
  box-shadow: 0 3px 10px rgba(17, 26, 51, 0.08) !important;
}
body.style-minimal .deck-key .key-label { color: #111A33 !important; }
body.style-minimal .deck-key .key-sub { color: #4A5673 !important; }

/* SCR01 / Device Font Families */
body.font-gothic, body.font-gothic button { font-family: -apple-system, BlinkMacSystemFont, "Noto Sans KR", "Malgun Gothic", sans-serif !important; }
body.font-serif, body.font-serif button { font-family: "Noto Serif KR", "Batang", Georgia, serif !important; }
body.font-mono, body.font-mono button { font-family: "JetBrains Mono", "Consolas", "Courier New", monospace !important; }
body.font-heavy, body.font-heavy button { font-family: "sans-serif-black", "Noto Sans KR", sans-serif !important; letter-spacing: -0.02em; }
body.font-heavy .key-label { font-weight: 900 !important; }
body.font-round, body.font-round button { font-family: "sans-serif-condensed", "Apple SD Gothic Neo", cursive, sans-serif !important; }

.key-label {
  font-size: calc(13.5px * var(--ui-scale, 1));
  font-weight: 800;
  line-height: 1.2;
  margin-top: 3px;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.key-sub {
  font-size: calc(10px * var(--ui-scale, 1));
  font-weight: 600;
  opacity: 0.68;
  margin-top: 2px;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.toggle-dot {
  position: absolute;
  top: 9px;
  right: 9px;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--track);
}
body.theme-neon .toggle-dot { background: rgba(255,255,255,0.2); }
.deck-key.active .toggle-dot {
  background: #00F5D4;
  box-shadow: 0 0 8px #00F5D4;
}
body.theme-neon .deck-key.active .toggle-dot {
  background: var(--btn-color);
  box-shadow: 0 0 8px var(--btn-color);
}

.key-empty {
  border-radius: var(--key-radius);
  border: 1px dashed rgba(255,255,255,0.35);
}
body.theme-neon .key-empty { border-radius: 18px; border-color: rgba(255,255,255,0.10); }

/* Expanding Shockwave / Sky-Halo Ripple */
.ripple-ring {
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  border-radius: inherit;
  border: 3px solid var(--busy);
  pointer-events: none;
  animation: rippleExpand 0.52s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}
body.theme-neon .ripple-ring {
  border-color: var(--btn-color);
  box-shadow: 0 0 12px var(--btn-color);
}
@keyframes rippleExpand {
  0% { transform: scale(0.90); opacity: 0.92; border-width: 3.5px; }
  100% { transform: scale(1.24); opacity: 0; border-width: 1px; }
}

/* Bottom Floating PillBar (Haneul Tabs signature sliding indicator) */
#pillbar-wrap {
  display: flex;
  justify-content: center;
  flex-shrink: 0;
}
#pillbar {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px;
  border-radius: 999px;
  background: var(--bar);
  border: 1px solid var(--line);
  backdrop-filter: blur(22px);
  -webkit-backdrop-filter: blur(22px);
}
body.theme-neon #pillbar {
  background: rgba(14, 20, 40, 0.85);
  border-color: rgba(255,255,255,0.14);
}
#pill-indicator {
  position: absolute;
  top: 4px;
  bottom: 4px;
  left: 0;
  width: 0;
  border-radius: 999px;
  background: var(--active);
  box-shadow: 0 2px 8px rgba(0,0,0,0.18);
  transition: transform 0.34s cubic-bezier(0.34, 1.35, 0.64, 1), width 0.30s cubic-bezier(0.22, 1, 0.36, 1);
  pointer-events: none;
}
body.theme-neon #pill-indicator {
  background: var(--page-accent);
  box-shadow: 0 0 14px color-mix(in srgb, var(--page-accent) 70%, transparent);
}
.page-tab {
  position: relative;
  z-index: 1;
  border: none;
  background: transparent;
  color: var(--ink);
  font-size: 12px;
  font-weight: 600;
  padding: 6px 14px;
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  cursor: pointer;
  white-space: nowrap;
  transition: color 0.2s ease;
}
body.theme-neon .page-tab { color: rgba(255,255,255,0.78); }
.page-tab svg { width: 13px; height: 13px; }
.page-tab.selected { color: var(--active-ink); font-weight: 800; }
body.theme-neon .page-tab.selected { color: #070913; }

/* Settings Modal */
#settings-modal {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 999;
  display: none;
  align-items: center;
  justify-content: center;
  background: rgba(7, 12, 34, 0.50);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  padding: 14px;
}
#settings-modal.open { display: flex; }
.modal-card {
  width: min(460px, 100%);
  max-height: 92vh;
  overflow-y: auto;
  border-radius: 24px;
  padding: 16px 18px;
  background: var(--glass);
  border: 1px solid var(--line);
  backdrop-filter: blur(26px);
  -webkit-backdrop-filter: blur(26px);
  color: var(--ink);
  box-shadow: 0 20px 50px rgba(7, 12, 34, 0.35);
}
.modal-head {
  display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px;
}
.modal-head h2 { margin: 0; font-size: 17px; }
.settings-sec {
  font-size: 11.5px; font-weight: 800; color: var(--ink-dim);
  margin: 10px 0 6px; letter-spacing: 0.02em;
}
.layout-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 6px;
}
.layout-chip {
  height: 44px; border-radius: 14px; border: 1.5px solid var(--line);
  background: var(--field); color: var(--ink);
  font-size: 12.5px; font-weight: 800; cursor: pointer;
  display: flex; align-items: center; justify-content: center; gap: 6px;
  transition: transform 0.14s, background 0.14s, border-color 0.14s;
}
.layout-chip.selected {
  background: var(--active); color: var(--active-ink);
  border-color: var(--active);
}
.sky-strip {
  width: 100%; height: 42px; border-radius: 14px; border: 1.5px solid rgba(255,255,255,0.45);
  color: #FFFFFF; font-size: 13px; font-weight: 800; text-align: left; padding: 0 14px;
  background: linear-gradient(90deg, #111A40, #FBD5B4, #5FA0DC, #F0AE78, #070C22);
  text-shadow: 0 1px 3px rgba(0,0,0,0.45);
  margin-bottom: 8px; cursor: pointer;
}
.sky-grid {
  display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 7px; margin-bottom: 4px;
}
.sky-tile {
  height: 40px; border-radius: 12px; border: 1.5px solid rgba(255,255,255,0.42);
  font-size: 12px; font-weight: 800; text-align: center; padding: 0 6px; cursor: pointer;
  color: #FFFFFF; text-shadow: 0 1px 3px rgba(0,0,0,0.35);
}
.sky-tile.day { color: #111A33; text-shadow: none; }
.sky-strip.selected, .sky-tile.selected {
  border: 2.5px solid var(--active);
  box-shadow: 0 0 0 2px rgba(255,255,255,0.45);
}

/* Haneul Dash (Desk Clock · Weather · PC Monitor · Media) */
#dash-view {
  display: none;
  flex: 1;
  min-height: 0;
  gap: 12px;
  padding: 2px;
  grid-template-columns: 1.15fr 1fr;
}
body.dash-mode #pager-viewport,
body.dash-mode #pillbar-wrap { display: none; }
body.dash-mode #dash-view { display: grid; }
.dash-card {
  border-radius: 24px;
  border: 1px solid var(--line);
  background: var(--glass);
  backdrop-filter: blur(24px);
  -webkit-backdrop-filter: blur(24px);
  box-shadow: 0 8px 24px rgba(17, 26, 51, 0.12), inset 0 1px 0 rgba(255,255,255,0.45);
  padding: 16px 20px;
  color: var(--ink);
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-height: 0;
  overflow: hidden;
}
.dash-hero {
  justify-content: space-between;
  align-items: center;
  text-align: center;
  padding: 18px 22px;
}
.dash-date {
  font-size: 14px; font-weight: 800; color: var(--ink-dim); letter-spacing: 0.03em;
}
.dash-clock-row {
  display: flex; align-items: baseline; justify-content: center; width: 100%; margin: 8px 0;
}
.dash-time {
  font-size: clamp(42px, 8.8vw, 68px);
  font-weight: 900;
  line-height: 1.0;
  letter-spacing: 0.08em;
  font-variant-numeric: tabular-nums;
}
.dash-sec {
  font-size: clamp(19px, 3.2vw, 26px);
  font-weight: 800;
  letter-spacing: 0.08em;
  margin-left: 16px;
  color: var(--ink-dim);
  font-variant-numeric: tabular-nums;
}
.dash-weather {
  display: flex; align-items: center; justify-content: center; width: 100%;
  padding: 11px 16px; border-radius: 16px;
  background: var(--field);
  text-align: left;
}
.dash-w-icon { font-size: 30px; line-height: 1; margin-right: 18px; flex-shrink: 0; }
.dash-w-main { font-size: 16px; font-weight: 800; }
.dash-w-sub { font-size: 11.5px; font-weight: 600; color: var(--ink-dim); margin-top: 3px; }
.dash-col {
  display: flex; flex-direction: column; min-height: 0;
}
.dash-col > * + * { margin-top: 10px; }
.dash-monitor { flex: 1.25; justify-content: space-between; }
.dash-sec-hdr {
  display: flex; align-items: center; justify-content: space-between;
  font-size: 11.5px; font-weight: 800; color: var(--ink-dim);
}
.dash-bar-row { display: flex; flex-direction: column; margin-top: 6px; }
.dash-bar-meta {
  display: flex; justify-content: space-between; font-size: 12px; font-weight: 800;
  font-variant-numeric: tabular-nums; margin-bottom: 4px;
}
.dash-bar-track {
  height: 8px; border-radius: 999px; background: var(--track); overflow: hidden;
}
.dash-bar-fill {
  height: 100%; border-radius: 999px; width: 0%;
  transition: width 0.45s cubic-bezier(0.22, 1, 0.36, 1);
}
.dash-net-row {
  display: flex; justify-content: space-between; margin-top: 6px;
  font-size: 11.5px; font-weight: 700; color: var(--ink-dim);
  font-variant-numeric: tabular-nums;
}
.dash-media {
  flex: 0.85; flex-direction: row; align-items: center; justify-content: space-between;
  padding: 12px 16px;
}
.dash-m-btn {
  flex: 1; height: 48px; border-radius: 16px; border: 1px solid var(--line);
  background: var(--field); color: var(--ink);
  font-size: 19px; font-weight: 800; cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center;
  transition: transform 0.14s, background 0.14s;
}
.dash-m-btn + .dash-m-btn { margin-left: 10px; }
.dash-m-btn:active { transform: scale(0.90); background: var(--active); color: var(--active-ink); }
.dash-m-btn.primary { background: var(--active); color: var(--active-ink); }
.city-grid {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin-bottom: 6px;
}
.city-chip {
  height: 36px; border-radius: 12px; border: 1.5px solid var(--line);
  background: var(--field); color: var(--ink);
  font-size: 12px; font-weight: 800; cursor: pointer;
}
.city-chip.selected {
  background: var(--active); color: var(--active-ink); border-color: var(--active);
}
#dash-toggle-btn.active {
  background: var(--active); color: var(--active-ink);
}

/* Toast */
#toast {
  position: fixed;
  left: 50%;
  bottom: 58px;
  transform: translateX(-50%) translateY(14px);
  padding: 7px 14px;
  border-radius: 999px;
  background: rgba(17, 26, 51, 0.88);
  color: #FFFFFF;
  font-size: 12px;
  font-weight: 700;
  opacity: 0;
  pointer-events: none;
  z-index: 50;
  transition: opacity 0.2s, transform 0.25s cubic-bezier(0.22, 1, 0.36, 1);
}
#toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }

@media (max-width: 780px) {
  #hud { gap: 6px; padding: 6px 10px; }
  .gauge { display: none; }
  .vol-track { width: 64px; }
  .clock-pill { display: none; }
}
@media (max-width: 560px) {
  .vol-pct { display: none; }
  .vol-track { width: 48px; }
}
</style>
</head>
<body class="theme-haneul">
<div class="hd-haptic-box" aria-hidden="true">
  <input type="checkbox" switch id="hd-haptic">
  <label for="hd-haptic" id="hd-haptic-lbl"></label>
</div>

<canvas id="sky-canvas"></canvas>
<div id="neon-bg">
  <div class="neon-orb a"></div>
  <div class="neon-orb b"></div>
  <div class="neon-dots"></div>
</div>

<div id="app">
  <div id="install-banner">
    <span>하단 <b>공유(⬆️) → 홈 화면에 추가</b>를 누르면 <b>7일 만료 없는 영구 전체화면 앱</b>으로 설치됩니다!</span>
    <button id="install-dismiss" type="button">닫기</button>
  </div>

  <header id="hud">
    <button class="icon-btn" id="settings-btn" type="button" aria-label="설정" title="설정">⚙️</button>
    <button class="icon-btn" id="dash-toggle-btn" type="button" aria-label="하늘대시 전환" title="하늘대시(시계·날씨·모니터) 전환">🌤</button>
    <div class="pill" id="conn-pill">
      <span class="status-dot connecting" id="status-dot"></span>
      <span id="status-text">연결 중...</span>
    </div>
    <div class="spacer"></div>

    <div class="gauge">
      <svg viewBox="0 0 24 24">
        <circle class="gauge-track" cx="12" cy="12" r="9.5"/>
        <circle class="gauge-arc" id="cpu-arc" cx="12" cy="12" r="9.5" stroke="#4C9BEA" stroke-dasharray="59.69" stroke-dashoffset="59.69"/>
      </svg>
      <div class="gauge-meta"><div class="gauge-lbl">CPU</div><div class="gauge-val" id="cpu-val">0%</div></div>
    </div>

    <div class="gauge">
      <svg viewBox="0 0 24 24">
        <circle class="gauge-track" cx="12" cy="12" r="9.5"/>
        <circle class="gauge-arc" id="ram-arc" cx="12" cy="12" r="9.5" stroke="#9B5DE5" stroke-dasharray="59.69" stroke-dashoffset="59.69"/>
      </svg>
      <div class="gauge-meta"><div class="gauge-lbl">RAM</div><div class="gauge-val" id="ram-val">0%</div></div>
    </div>

    <div class="vol-wrap">
      <button class="vol-mute" id="vol-mute" type="button" aria-label="음소거"></button>
      <div class="vol-track" id="vol-track">
        <div class="vol-rail"><div class="vol-fill" id="vol-fill"></div></div>
        <div class="vol-knob" id="vol-knob"></div>
      </div>
      <span class="vol-pct" id="vol-pct">65%</span>
    </div>

    <span class="pill clock-pill" id="clock-pill">--:--</span>
    <button class="icon-btn" id="bright-btn" type="button" aria-label="화면 밝기" style="display:none" title="화면 밝기 조절">☀️</button>
    <button class="icon-btn" id="home-btn" type="button" aria-label="Wi-Fi 화면" style="display:none" title="Wi-Fi 화면으로">📶</button>
    <button class="icon-btn" id="sound-btn" type="button" aria-label="터치음 전환"></button>
  </header>

  <main id="pager-viewport">
    <div id="pager-track"></div>
  </main>

  <section id="dash-view" aria-label="하늘대시">
    <div class="dash-card dash-hero">
      <div class="dash-date" id="dash-date">--월 --일 (-)</div>
      <div class="dash-clock-row">
        <span class="dash-time" id="dash-time">--:--</span>
        <span class="dash-sec" id="dash-sec">00</span>
      </div>
      <div class="dash-weather" id="dash-weather">
        <span class="dash-w-icon" id="dash-w-icon">🌤</span>
        <div>
          <div class="dash-w-main" id="dash-w-main">날씨 불러오는 중...</div>
          <div class="dash-w-sub" id="dash-w-sub">잠시만 기다려 주세요</div>
        </div>
      </div>
    </div>
    <div class="dash-col">
      <div class="dash-card dash-monitor">
        <div class="dash-sec-hdr">
          <span id="dash-pc-name">💻 Windows 11 PC</span>
          <span id="dash-uptime">가동 --</span>
        </div>
        <div class="dash-bar-row">
          <div class="dash-bar-meta"><span>CPU</span><span id="dash-cpu-txt">0%</span></div>
          <div class="dash-bar-track"><div class="dash-bar-fill" id="dash-cpu-bar" style="background:#4C9BEA"></div></div>
        </div>
        <div class="dash-bar-row">
          <div class="dash-bar-meta"><span>RAM</span><span id="dash-ram-txt">0%</span></div>
          <div class="dash-bar-track"><div class="dash-bar-fill" id="dash-ram-bar" style="background:#9B5DE5"></div></div>
        </div>
        <div class="dash-net-row">
          <span id="dash-net-down">↓ 0.0 Mbps</span>
          <span id="dash-net-up">↑ 0.0 Mbps</span>
        </div>
      </div>
      <div class="dash-card dash-media">
        <button class="dash-m-btn" id="dash-prev" type="button" aria-label="이전 곡">⏮</button>
        <button class="dash-m-btn primary" id="dash-play" type="button" aria-label="재생/일시정지">⏯</button>
        <button class="dash-m-btn" id="dash-next" type="button" aria-label="다음 곡">⏭</button>
        <button class="dash-m-btn" id="dash-back-deck" type="button" aria-label="덱으로">🎛</button>
      </div>
    </div>
  </section>

  <nav id="pillbar-wrap">
    <div id="pillbar">
      <div id="pill-indicator"></div>
    </div>
  </nav>
</div>

<div id="settings-modal">
  <div class="modal-card">
    <div class="modal-head">
      <h2>⚙️ 하늘덱 설정</h2>
      <button class="icon-btn" id="settings-close" type="button">✕</button>
    </div>
    <div class="settings-sec">버튼 배열 · 크기</div>
    <div class="layout-grid">
      <button class="layout-chip" data-grid="5x2" type="button">⬛ 5×2 큰 정사각형</button>
      <button class="layout-chip" data-grid="5x3" type="button">▦ 5×3 기본</button>
      <button class="layout-chip" data-grid="4x3" type="button">▦ 4×3 여유</button>
      <button class="layout-chip" data-grid="4x2" type="button">⬛ 4×2 초대형</button>
    </div>
    <div class="settings-sec">글씨 · 아이콘 크기</div>
    <div class="city-grid">
      <button class="city-chip" data-scale="normal" type="button">보통</button>
      <button class="city-chip" data-scale="large" type="button">크게</button>
      <button class="city-chip" data-scale="xl" type="button">아주 크게</button>
    </div>
    <div class="settings-sec">덱 버튼 디자인</div>
    <div class="city-grid">
      <button class="city-chip" data-style="haneul" type="button">☁ 하늘 유리</button>
      <button class="city-chip" data-style="streamdeck" type="button">⬛ 스트림덱</button>
      <button class="city-chip" data-style="minimal" type="button">⬜ 미니멀</button>
    </div>
    <div class="settings-sec">글씨체</div>
    <div class="city-grid">
      <button class="city-chip" data-font="gothic" type="button">고딕 (기본)</button>
      <button class="city-chip" data-font="serif" type="button">명조 (세리프)</button>
      <button class="city-chip" data-font="mono" type="button">고정폭 (모노)</button>
      <button class="city-chip" data-font="heavy" type="button">굵은 고딕</button>
      <button class="city-chip" data-font="round" type="button">둥근 / 필기</button>
    </div>
    <div class="settings-sec">하늘 배경 테마</div>
    <button class="sky-strip" data-sky="auto" type="button">☁ 지금 시각에 맞춰 (자동)</button>
    <div class="sky-grid">
      <button class="sky-tile" data-sky="dawn" style="background:linear-gradient(180deg,#5F7DB8,#93A3D0,#D9BFD0,#FBD5B4)" type="button">새벽</button>
      <button class="sky-tile day" data-sky="day" style="background:linear-gradient(180deg,#2F78C4,#5FA0DC,#A3CBEA,#E3EDF0)" type="button">낮</button>
      <button class="sky-tile" data-sky="dusk" style="background:linear-gradient(180deg,#3F5590,#6A719F,#B48F98,#F0AE78)" type="button">노을</button>
      <button class="sky-tile" data-sky="night" style="background:linear-gradient(180deg,#070C22,#111A40,#28305F,#565488)" type="button">밤</button>
    </div>
    <div class="settings-sec">🌤 하늘대시 날씨 도시</div>
    <div class="city-grid">
      <button class="city-chip" data-city="auto" type="button">📍 자동</button>
      <button class="city-chip" data-city="tokyo" type="button">도쿄</button>
      <button class="city-chip" data-city="osaka" type="button">오사카</button>
      <button class="city-chip" data-city="seoul" type="button">서울</button>
      <button class="city-chip" data-city="busan" type="button">부산</button>
      <button class="city-chip" data-city="fukuoka" type="button">후쿠오카</button>
    </div>
    <div class="settings-sec" id="ver-status-lbl">버전 정보 · 현재 v__APP_VERSION__</div>
    <div class="layout-grid">
      <button class="layout-chip" id="check-ver-btn" type="button">🔍 최신 버전 확인</button>
      <button class="layout-chip" id="reload-ui-btn" type="button">🔄 화면 새로고침</button>
    </div>
  </div>
</div>

<div id="toast"></div>

<script>
(() => {
  const SVGS = __SVGS_JSON__;
  const SKY_TONES = {
    dawn:  { top:[0x5F,0x7D,0xB8], high:[0x93,0xA3,0xD0], mid:[0xD9,0xBF,0xD0], low:[0xFB,0xD5,0xB4], cloud:[0xFF,0xF0,0xEA], glow:[0xFF,0xD9,0xA8], cloudAmount:0.52, glowAmount:0.60, stars:0.0, night:0.0 },
    day:   { top:[0x2F,0x78,0xC4], high:[0x5F,0xA0,0xDC], mid:[0xA3,0xCB,0xEA], low:[0xE3,0xED,0xF0], cloud:[0xFF,0xFF,0xFF], glow:[0xFF,0xFD,0xF2], cloudAmount:0.66, glowAmount:0.30, stars:0.0, night:0.0 },
    dusk:  { top:[0x3F,0x55,0x90], high:[0x6A,0x71,0x9F], mid:[0xB4,0x8F,0x98], low:[0xF0,0xAE,0x78], cloud:[0xFF,0xD9,0xBE], glow:[0xFF,0xB4,0x6E], cloudAmount:0.46, glowAmount:0.70, stars:0.0, night:0.15 },
    night: { top:[0x07,0x0C,0x22], high:[0x11,0x1A,0x40], mid:[0x28,0x30,0x5F], low:[0x56,0x54,0x88], cloud:[0x80,0x88,0xC0], glow:[0x9A,0x83,0xB8], cloudAmount:0.20, glowAmount:0.22, stars:1.0, night:1.0 }
  };

  function iconSvg(name) {
    const body = SVGS[name] || SVGS["sparkles"];
    return `<svg viewBox="0 0 24 24" aria-hidden="true">${body}</svg>`;
  }

  // State
  let state = {
    theme: localStorage.getItem("hd_theme") || "haneul",
    sky: localStorage.getItem("hd_sky") || "auto",
    soundOn: localStorage.getItem("hd_sound") !== "0",
    pages: [],
    gridCols: 5,
    gridRows: 3,
    pageIndex: 0,
    toggleStates: {},
    volume: 65,
    muted: false,
    connected: false,
    serverName: "하늘덱 PC"
  };

  // DOM refs
  const body = document.body;
  const statusDot = document.getElementById("status-dot");
  const statusText = document.getElementById("status-text");
  const cpuArc = document.getElementById("cpu-arc");
  const ramArc = document.getElementById("ram-arc");
  const cpuVal = document.getElementById("cpu-val");
  const ramVal = document.getElementById("ram-val");
  const volMute = document.getElementById("vol-mute");
  const volTrack = document.getElementById("vol-track");
  const volFill = document.getElementById("vol-fill");
  const volKnob = document.getElementById("vol-knob");
  const volPct = document.getElementById("vol-pct");
  const clockPill = document.getElementById("clock-pill");
  const soundBtn = document.getElementById("sound-btn");
  const pagerViewport = document.getElementById("pager-viewport");
  const pagerTrack = document.getElementById("pager-track");
  const pillbar = document.getElementById("pillbar");
  const pillIndicator = document.getElementById("pill-indicator");
  const toastEl = document.getElementById("toast");
  const hapticLbl = document.getElementById("hd-haptic-lbl");
  const installBanner = document.getElementById("install-banner");

  // Show Home Screen guide only when opened inside normal Safari browser (not standalone or Android APK)
  const isAndroidApp = Boolean(window.AndroidHaneulBridge);
  const isStandalone = isAndroidApp || Boolean(window.navigator.standalone) || window.matchMedia("(display-mode: standalone)").matches || window.matchMedia("(display-mode: fullscreen)").matches;
  if (!isStandalone && localStorage.getItem("hd_hide_install") !== "1") {
    installBanner.classList.add("show");
  }
  document.getElementById("install-dismiss").addEventListener("click", () => {
    installBanner.classList.remove("show");
    localStorage.setItem("hd_hide_install", "1");
  });

  // Android / Galaxy SCR01 brightness & Wi-Fi home switcher
  const brightBtn = document.getElementById("bright-btn");
  const homeBtn = document.getElementById("home-btn");
  if (isAndroidApp && brightBtn && window.AndroidHaneulBridge.setBrightness) {
    brightBtn.style.display = "inline-flex";
    const levels = [1.0, 0.7, 0.4, 0.15];
    const icons = ["☀️", "🌤", "🌙", "🌑"];
    const syncBrightIcon = (val) => {
      let idx = 0;
      let best = 9;
      levels.forEach((lv, i) => {
        const d = Math.abs(lv - val);
        if (d < best) { best = d; idx = i; }
      });
      brightBtn.textContent = icons[idx];
    };
    try {
      if (window.AndroidHaneulBridge.getBrightness) {
        syncBrightIcon(window.AndroidHaneulBridge.getBrightness());
      }
    } catch (_) {}
    brightBtn.addEventListener("click", () => {
      triggerHaptic();
      let cur = 0.85;
      try {
        if (window.AndroidHaneulBridge.getBrightness) cur = window.AndroidHaneulBridge.getBrightness();
      } catch (_) {}
      const nextIdx = levels.findIndex((lv) => lv < cur - 0.05);
      const idx = nextIdx === -1 ? 0 : nextIdx;
      const next = levels[idx];
      try { window.AndroidHaneulBridge.setBrightness(next); } catch (_) {}
      brightBtn.textContent = icons[idx];
      if (typeof showToast === "function") showToast(`화면 밝기 ${Math.round(next * 100)}%`);
    });
  }
  if (isAndroidApp && homeBtn && window.AndroidHaneulBridge.goHome) {
    homeBtn.style.display = "inline-flex";
    homeBtn.addEventListener("click", () => {
      triggerHaptic();
      try { window.AndroidHaneulBridge.goHome(); } catch (_) {}
    });
  }
  const connPill = document.getElementById("conn-pill");
  if (isAndroidApp && connPill && window.AndroidHaneulBridge.openIpPrompt) {
    connPill.style.cursor = "pointer";
    connPill.title = "터치하여 PC IP 직접 입력";
    connPill.addEventListener("click", () => {
      triggerHaptic();
      try { window.AndroidHaneulBridge.openIpPrompt(); } catch (_) {}
    });
  }

  // Haptics (Android native bridge + iOS 18 WebKit <input type="checkbox" switch> + Vibration API fallback) & Optional Micro-Click
  let audioCtx = null;
  let wakeLock = null;
  function unlockAudioAndWake() {
    try {
      if (!audioCtx) {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (AC) {
          audioCtx = new AC();
          // Silent zero-gain oscillator keeps mobile WebKit awake smoothly
          const osc = audioCtx.createOscillator();
          const gain = audioCtx.createGain();
          gain.gain.value = 0;
          osc.connect(gain);
          gain.connect(audioCtx.destination);
          osc.start();
        }
      }
      if (audioCtx && audioCtx.state === "suspended") {
        audioCtx.resume().catch(() => {});
      }
    } catch (_) {}
    if ("wakeLock" in navigator && !wakeLock) {
      navigator.wakeLock.request("screen").then((wl) => {
        wakeLock = wl;
        wl.addEventListener("release", () => { wakeLock = null; });
      }).catch(() => {});
    }
  }
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") unlockAudioAndWake();
  });

  function triggerHaptic() {
    try {
      if (window.AndroidHaneulBridge && window.AndroidHaneulBridge.vibrate) {
        window.AndroidHaneulBridge.vibrate(14);
      }
    } catch (_) {}
    try { hapticLbl.click(); } catch (_) {}
    try { if (navigator.vibrate) navigator.vibrate(10); } catch (_) {}
    if (state.soundOn && audioCtx && audioCtx.state === "running") {
      try {
        const now = audioCtx.currentTime;
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = "triangle";
        osc.frequency.setValueAtTime(165, now);
        osc.frequency.exponentialRampToValueAtTime(58, now + 0.032);
        gain.gain.setValueAtTime(0.08, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.036);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now);
        osc.stop(now + 0.04);
      } catch (_) {}
    }
  }

  function updateSoundBtn() {
    soundBtn.innerHTML = iconSvg(state.soundOn ? "speaker.wave.1.fill" : "speaker.slash.fill");
  }
  updateSoundBtn();
  soundBtn.addEventListener("click", () => {
    unlockAudioAndWake();
    state.soundOn = !state.soundOn;
    localStorage.setItem("hd_sound", state.soundOn ? "1" : "0");
    updateSoundBtn();
    triggerHaptic();
  });

  let toastTimer = null;
  function showToast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("show"), 2000);
  }

  // Exact Sky.cs interpolation
  const smooth = (x) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
  const lerp = (a, b, k) => a + (b - a) * k;
  const mixRgb = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];
  const rgbStr = (c, a = 1) => `rgba(${Math.round(c[0])},${Math.round(c[1])},${Math.round(c[2])},${a})`;

  function resolveSkyTone(mode) {
    if (SKY_TONES[mode]) return SKY_TONES[mode];
    const now = new Date();
    const h = now.getHours() + now.getMinutes() / 60 + now.getSeconds() / 3600;
    const t = [0, 5, 6.5, 9, 16, 18.3, 20.3, 24];
    const s = [SKY_TONES.night, SKY_TONES.night, SKY_TONES.dawn, SKY_TONES.day, SKY_TONES.day, SKY_TONES.dusk, SKY_TONES.night, SKY_TONES.night];
    for (let i = 0; i < t.length - 1; i++) {
      if (h <= t[i + 1]) {
        const k = smooth((h - t[i]) / (t[i + 1] - t[i]));
        const a = s[i], b = s[i + 1];
        if (a === b || k <= 0) return a;
        if (k >= 1) return b;
        return {
          top: mixRgb(a.top, b.top, k),
          high: mixRgb(a.high, b.high, k),
          mid: mixRgb(a.mid, b.mid, k),
          low: mixRgb(a.low, b.low, k),
          cloud: mixRgb(a.cloud, b.cloud, k),
          glow: mixRgb(a.glow, b.glow, k),
          cloudAmount: lerp(a.cloudAmount, b.cloudAmount, k),
          glowAmount: lerp(a.glowAmount, b.glowAmount, k),
          stars: Math.max(0, lerp(a.stars, b.stars, k) * 2 - 1),
          night: lerp(a.night, b.night, k)
        };
      }
    }
    return SKY_TONES.night;
  }

  function syncSettingsUI() {
    const curGrid = `${state.gridCols}x${state.gridRows}`;
    document.querySelectorAll("[data-grid]").forEach((el) => {
      el.classList.toggle("selected", el.dataset.grid === curGrid);
    });
    document.querySelectorAll("[data-sky]").forEach((el) => {
      el.classList.toggle("selected", el.dataset.sky === state.sky);
    });
  }

  function applyThemeVars() {
    state.theme = "haneul";
    body.classList.remove("theme-neon");
    body.classList.add("theme-haneul");

    const page = state.pages[state.pageIndex];
    const accent = page ? page.accentColor : "#4C9BEA";
    document.documentElement.style.setProperty("--page-accent", accent);

    const tone = resolveSkyTone(state.sky || "auto");
    const isNight = tone.night > 0.5;
    const root = document.documentElement.style;
    if (isNight) {
      root.setProperty("--ink", "#F3F5FC");
      root.setProperty("--ink-dim", "rgba(243,245,252,0.68)");
      root.setProperty("--glass", "rgba(47,57,102,0.65)");
      root.setProperty("--bar", "rgba(52,62,108,0.70)");
      root.setProperty("--line", "rgba(255,255,255,0.16)");
      root.setProperty("--field", "rgba(255,255,255,0.12)");
      root.setProperty("--active", "#F3F5FC");
      root.setProperty("--active-ink", "#111A33");
      root.setProperty("--track", "rgba(255,255,255,0.22)");
      root.setProperty("--knob", "#8E98C4");
      root.setProperty("--coral", "#E4574F");
      cpuArc.setAttribute("stroke", "#4C9BEA");
      ramArc.setAttribute("stroke", "#9B5DE5");
    } else {
      root.setProperty("--ink", "#111A33");
      root.setProperty("--ink-dim", "rgba(17,26,51,0.70)");
      root.setProperty("--glass", "rgba(255,255,255,0.65)");
      root.setProperty("--bar", "rgba(255,255,255,0.56)");
      root.setProperty("--line", "rgba(255,255,255,0.62)");
      root.setProperty("--field", "rgba(255,255,255,0.74)");
      root.setProperty("--active", "#111A33");
      root.setProperty("--active-ink", "#FFFFFF");
      root.setProperty("--track", "rgba(17,26,51,0.20)");
      root.setProperty("--knob", "#FFFFFF");
      root.setProperty("--coral", "#D9423F");
      cpuArc.setAttribute("stroke", "#4C9BEA");
      ramArc.setAttribute("stroke", "#9B5DE5");
    }

    const metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) metaTheme.setAttribute("content", rgbStr(tone.top, 1));
    syncSettingsUI();
    positionPillIndicator();
  }

  // Living Sky Canvas Renderer
  const canvas = document.getElementById("sky-canvas");
  const ctx = canvas.getContext("2d");
  const STARS = Array.from({ length: 56 }, (_, i) => {
    const f = (n) => n - Math.floor(n);
    const x = f(Math.sin(i * 12.9898) * 43758.5453);
    const y = f(Math.sin(i * 78.233) * 19341.231);
    const r = f(Math.sin(i * 39.425) * 28411.719);
    return { x, y: Math.pow(y, 1.35) * 0.82, r: 0.9 + Math.pow(r, 4) * 1.9, a: 0.35 + r * 0.65, phase: x * 6.283, spd: 0.8 + y * 1.6 };
  });

  function resizeCanvas() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(1, Math.floor(window.innerWidth * dpr));
    canvas.height = Math.max(1, Math.floor(window.innerHeight * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  resizeCanvas();
  window.addEventListener("resize", () => { resizeCanvas(); positionPillIndicator(); });

  function drawSky(ts) {
    if (state.theme === "haneul") {
      const w = window.innerWidth, h = window.innerHeight;
      const t = ts / 1000;
      const tone = resolveSkyTone(state.sky);

      const g = ctx.createLinearGradient(0, 0, 0, h);
      g.addColorStop(0.0, rgbStr(tone.top));
      g.addColorStop(0.36, rgbStr(tone.high));
      g.addColorStop(0.72, rgbStr(tone.mid));
      g.addColorStop(1.0, rgbStr(tone.low));
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, w, h);

      // Horizon radial glow at (0.70, 1.05)
      const rad = ctx.createRadialGradient(w * 0.70, h * 1.05, 10, w * 0.70, h * 1.05, Math.max(w, h) * 0.72);
      rad.addColorStop(0, rgbStr(tone.glow, tone.glowAmount * 0.85));
      rad.addColorStop(0.55, rgbStr(tone.glow, tone.glowAmount * 0.25));
      rad.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = rad;
      ctx.fillRect(0, 0, w, h);

      if (tone.stars > 0.04) {
        for (const s of STARS) {
          const tw = 0.60 + 0.40 * Math.sin(t * s.spd + s.phase);
          ctx.fillStyle = `rgba(255,255,255,${tone.stars * s.a * tw})`;
          ctx.beginPath();
          ctx.arc(s.x * w, s.y * h, s.r, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      if (tone.cloudAmount > 0.05) {
        const bands = [
          { rx: w * 0.36, ry: h * 0.20, period: 58, off: 0.10, y: h * 0.34, alpha: 0.36 },
          { rx: w * 0.32, ry: h * 0.17, period: 74, off: 0.60, y: h * 0.56, alpha: 0.30 },
          { rx: w * 0.44, ry: h * 0.23, period: 96, off: 0.35, y: h * 0.48, alpha: 0.24 }
        ];
        for (const b of bands) {
          const prog = ((t / b.period) + b.off) % 1;
          const cx = (prog - 0.5) * (w * 1.8) + w * 0.5;
          const cg = ctx.createRadialGradient(cx, b.y, b.ry * 0.1, cx, b.y, b.rx);
          cg.addColorStop(0, rgbStr(tone.cloud, tone.cloudAmount * b.alpha));
          cg.addColorStop(1, rgbStr(tone.cloud, 0));
          ctx.save();
          ctx.translate(cx, b.y);
          ctx.scale(1, b.ry / b.rx);
          ctx.beginPath();
          ctx.arc(0, 0, b.rx, 0, Math.PI * 2);
          ctx.restore();
          ctx.fillStyle = cg;
          ctx.fill();
        }
      }
    }
    requestAnimationFrame(drawSky);
  }
  requestAnimationFrame(drawSky);

  // Periodic auto-sky check every 30s
  setInterval(() => { if (state.theme === "haneul" && state.sky === "auto") applyThemeVars(); }, 30000);

  // Audio UI
  function updateAudioUI() {
    volMute.innerHTML = iconSvg(state.muted ? "speaker.slash.fill" : "speaker.wave.3.fill");
    volMute.classList.toggle("muted", state.muted);
    const pct = state.muted ? 0 : Math.max(0, Math.min(100, state.volume));
    volFill.style.width = `${pct}%`;
    volKnob.style.left = `${pct}%`;
    volPct.textContent = `${state.volume}%`;
  }
  updateAudioUI();

  volMute.addEventListener("click", () => {
    unlockAudioAndWake();
    triggerHaptic();
    state.muted = !state.muted;
    updateAudioUI();
    sendWs({ type: "toggle_mute" });
  });

  let draggingVol = false;
  let lastVolStep = -1;
  let volTimer = null;
  let pendingVol = null;
  function handleVolPointer(clientX) {
    const rect = volTrack.getBoundingClientRect();
    const frac = Math.max(0, Math.min(1, (clientX - rect.left) / Math.max(1, rect.width)));
    const vol = Math.round(frac * 100);
    const step = Math.floor(vol / 5);
    if (step !== lastVolStep) {
      lastVolStep = step;
      triggerHaptic();
    }
    if (state.muted && vol > 0) state.muted = false;
    state.volume = vol;
    updateAudioUI();
    pendingVol = vol;
    if (!volTimer) {
      volTimer = setTimeout(() => {
        if (pendingVol !== null) {
          sendWs({ type: "set_volume", volume: pendingVol });
          pendingVol = null;
        }
        volTimer = null;
      }, 40);
    }
  }
  volTrack.addEventListener("pointerdown", (e) => {
    unlockAudioAndWake();
    draggingVol = true;
    volTrack.classList.add("dragging");
    volTrack.setPointerCapture(e.pointerId);
    handleVolPointer(e.clientX);
  });
  volTrack.addEventListener("pointermove", (e) => { if (draggingVol) handleVolPointer(e.clientX); });
  volTrack.addEventListener("pointerup", () => { draggingVol = false; lastVolStep = -1; volTrack.classList.remove("dragging"); });
  volTrack.addEventListener("pointercancel", () => { draggingVol = false; lastVolStep = -1; volTrack.classList.remove("dragging"); });

  // Ripple helper
  function spawnRipple(el) {
    const ring = document.createElement("span");
    ring.className = "ripple-ring";
    el.appendChild(ring);
    setTimeout(() => ring.remove(), 560);
  }

  // Render Pages & PillBar
  const keyEls = new Map();
  function updateSquareSizing() {
    const cols = Math.max(2, state.gridCols);
    const rows = Math.max(2, state.gridRows);
    if (rows !== 2) return;
    const rect = pagerViewport.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const gap = 12;
    const padX = 12, padY = 8;
    const maxW = (rect.width - padX - gap * (cols - 1)) / cols;
    const maxH = (rect.height - padY - gap * (rows - 1)) / rows;
    const sq = Math.max(64, Math.floor(Math.min(maxW, maxH)));
    pagerTrack.querySelectorAll(".deck-page.layout-large").forEach((g) => {
      g.style.setProperty("--sq-size", `${sq}px`);
      g.style.gridTemplateColumns = `repeat(${cols}, ${sq}px)`;
      g.style.gridTemplateRows = `repeat(${rows}, ${sq}px)`;
    });
  }

  function renderDeck() {
    pagerTrack.innerHTML = "";
    keyEls.clear();
    const cols = Math.max(2, state.gridCols);
    const rows = Math.max(2, state.gridRows);
    const isLargeSq = rows === 2;

    state.pages.forEach((page) => {
      const grid = document.createElement("section");
      grid.className = isLargeSq ? "deck-page layout-large" : "deck-page";
      grid.style.gridTemplateColumns = `repeat(${cols}, 1fr)`;
      grid.style.gridTemplateRows = `repeat(${rows}, 1fr)`;

      const slotMap = new Map();
      (page.buttons || []).forEach((b) => slotMap.set(Number(b.slot), b));

      for (let slot = 0; slot < cols * rows; slot++) {
        const b = slotMap.get(slot);
        if (!b) {
          const empty = document.createElement("div");
          empty.className = "key-empty";
          grid.appendChild(empty);
          continue;
        }
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "deck-key";
        btn.style.setProperty("--btn-color", b.neonColor || "#4C9BEA");
        if (state.toggleStates[b.id]) btn.classList.add("active");

        let iconHtml = iconSvg(b.sfSymbol);
        if (b.customIcon && typeof b.customIcon === "string") {
          if (b.customIcon.startsWith("data:image/")) {
            iconHtml = `<img class="key-custom-img" src="${b.customIcon}" alt="">`;
          } else {
            iconHtml = `<span class="key-custom-emoji">${escapeHtml(b.customIcon)}</span>`;
          }
        }
        btn.innerHTML = `
          ${b.isToggle ? '<span class="toggle-dot"></span>' : ''}
          <div class="key-icon-wrap" style="color:${b.neonColor || '#4C9BEA'}">${iconHtml}</div>
          <div class="key-label">${escapeHtml(b.label || "")}</div>
          ${b.subtitle ? `<div class="key-sub">${escapeHtml(b.subtitle)}</div>` : ''}
        `;

        let downX = 0, downY = 0;
        btn.addEventListener("pointerdown", (e) => {
          unlockAudioAndWake();
          downX = e.clientX; downY = e.clientY;
          btn.classList.add("pressed");
          triggerHaptic();
          spawnRipple(btn);
        });
        const release = (e, shouldTrigger) => {
          btn.classList.remove("pressed");
          if (shouldTrigger && Math.abs(e.clientX - downX) < 38 && Math.abs(e.clientY - downY) < 38) {
            sendWs({ type: "trigger_action", buttonId: b.id });
          }
        };
        btn.addEventListener("pointerup", (e) => release(e, true));
        btn.addEventListener("pointercancel", (e) => release(e, false));
        btn.addEventListener("pointerleave", (e) => release(e, false));

        keyEls.set(b.id, btn);
        grid.appendChild(btn);
      }
      pagerTrack.appendChild(grid);
    });

    // Rebuild PillBar
    Array.from(pillbar.querySelectorAll(".page-tab")).forEach((n) => n.remove());
    state.pages.forEach((page, idx) => {
      const tab = document.createElement("button");
      tab.type = "button";
      tab.className = "page-tab" + (idx === state.pageIndex ? " selected" : "");
      tab.innerHTML = `${iconSvg(page.icon)}<span>${escapeHtml(page.title)}</span>`;
      tab.addEventListener("click", () => {
        unlockAudioAndWake();
        triggerHaptic();
        switchPage(idx);
      });
      pillbar.appendChild(tab);
    });

    if (state.pageIndex >= state.pages.length) state.pageIndex = Math.max(0, state.pages.length - 1);
    pagerTrack.style.transform = `translateX(-${state.pageIndex * 100}%)`;
    applyThemeVars();
    requestAnimationFrame(() => {
      positionPillIndicator();
      updateSquareSizing();
    });
  }

  window.addEventListener("resize", () => { updateSquareSizing(); });

  // Settings Modal (top-left gear button)
  const settingsBtn = document.getElementById("settings-btn");
  const settingsModal = document.getElementById("settings-modal");
  const settingsClose = document.getElementById("settings-close");
  settingsBtn.addEventListener("click", () => {
    unlockAudioAndWake();
    triggerHaptic();
    syncSettingsUI();
    settingsModal.classList.add("open");
  });
  settingsClose.addEventListener("click", () => settingsModal.classList.remove("open"));
  settingsModal.addEventListener("click", (e) => {
    if (e.target === settingsModal) settingsModal.classList.remove("open");
  });
  document.querySelectorAll("[data-grid]").forEach((el) => {
    el.addEventListener("click", () => {
      triggerHaptic();
      const [c, r] = el.dataset.grid.split("x").map(Number);
      state.gridCols = c;
      state.gridRows = r;
      renderDeck();
      sendWs({ type: "set_grid", gridCols: c, gridRows: r });
      showToast(`배열을 ${c}×${r}(으)로 변경했습니다`);
    });
  });
  document.querySelectorAll("[data-sky]").forEach((el) => {
    el.addEventListener("click", () => {
      triggerHaptic();
      state.theme = "haneul";
      state.sky = el.dataset.sky;
      localStorage.setItem("hd_theme", "haneul");
      localStorage.setItem("hd_sky", state.sky);
      applyThemeVars();
      sendWs({ type: "set_theme", theme: "haneul", haneulSky: state.sky });
    });
  });

  // Haneul Dash (Desk Clock · Weather · PC Monitor · Media)
  const dashToggleBtn = document.getElementById("dash-toggle-btn");
  const dashDate = document.getElementById("dash-date");
  const dashTime = document.getElementById("dash-time");
  const dashSec = document.getElementById("dash-sec");
  const dashWIcon = document.getElementById("dash-w-icon");
  const dashWMain = document.getElementById("dash-w-main");
  const dashWSub = document.getElementById("dash-w-sub");
  const dashPcName = document.getElementById("dash-pc-name");
  const dashUptime = document.getElementById("dash-uptime");
  const dashCpuTxt = document.getElementById("dash-cpu-txt");
  const dashCpuBar = document.getElementById("dash-cpu-bar");
  const dashRamTxt = document.getElementById("dash-ram-txt");
  const dashRamBar = document.getElementById("dash-ram-bar");
  const dashNetDown = document.getElementById("dash-net-down");
  const dashNetUp = document.getElementById("dash-net-up");

  state.dashMode = localStorage.getItem("hd_dash") === "1";
  state.weatherCity = localStorage.getItem("hd_city") || "auto";

  function syncCityChips() {
    document.querySelectorAll("[data-city]").forEach((el) => {
      el.classList.toggle("selected", el.dataset.city === state.weatherCity);
    });
  }
  syncCityChips();

  async function refreshWeather() {
    try {
      const resp = await fetch(`/api/weather?city=${encodeURIComponent(state.weatherCity)}`);
      if (!resp.ok) return;
      const w = await resp.json();
      dashWIcon.textContent = w.icon || "🌤";
      if (w.ok && typeof w.tempC === "number") {
        dashWMain.textContent = `${w.city} ${w.tempC}°C · ${w.label}`;
        const range = (typeof w.highC === "number" && typeof w.lowC === "number")
          ? `최고 ${w.highC}° / 최저 ${w.lowC}°`
          : "";
        dashWSub.textContent = `체감 ${w.feelsLikeC}°C${range ? " · " + range : ""}`;
      } else {
        dashWMain.textContent = `${w.city || "날씨"}`;
        dashWSub.textContent = w.label || "오프라인";
      }
    } catch (_) {}
  }

  function tickDashClock() {
    const d = new Date();
    const days = ["일", "월", "화", "수", "목", "금", "토"];
    dashTime.textContent = `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
    dashSec.textContent = String(d.getSeconds()).padStart(2, "0");
    dashDate.textContent = `${d.getMonth() + 1}월 ${d.getDate()}일 (${days[d.getDay()]})`;
  }
  tickDashClock();
  setInterval(tickDashClock, 1000);

  function setDashMode(on) {
    state.dashMode = Boolean(on);
    localStorage.setItem("hd_dash", state.dashMode ? "1" : "0");
    body.classList.toggle("dash-mode", state.dashMode);
    dashToggleBtn.classList.toggle("active", state.dashMode);
    dashToggleBtn.textContent = state.dashMode ? "🎛" : "🌤";
    if (state.dashMode) {
      tickDashClock();
      refreshWeather();
    } else {
      requestAnimationFrame(() => {
        positionPillIndicator();
        updateSquareSizing();
      });
    }
  }
  setDashMode(state.dashMode);
  setInterval(() => { if (state.dashMode) refreshWeather(); }, 600000);

  dashToggleBtn.addEventListener("click", () => {
    unlockAudioAndWake();
    triggerHaptic();
    setDashMode(!state.dashMode);
    showToast(state.dashMode ? "🌤 하늘대시 모드" : "🎛 스트림덱 모드");
  });
  document.getElementById("dash-back-deck").addEventListener("click", () => {
    triggerHaptic();
    setDashMode(false);
  });
  document.getElementById("dash-prev").addEventListener("click", () => {
    unlockAudioAndWake(); triggerHaptic(); sendWs({ type: "media_control", command: "prev_track" });
  });
  document.getElementById("dash-play").addEventListener("click", () => {
    unlockAudioAndWake(); triggerHaptic(); sendWs({ type: "media_control", command: "play_pause" });
  });
  document.getElementById("dash-next").addEventListener("click", () => {
    unlockAudioAndWake(); triggerHaptic(); sendWs({ type: "media_control", command: "next_track" });
  });
  document.querySelectorAll("[data-city]").forEach((el) => {
    el.addEventListener("click", () => {
      triggerHaptic();
      state.weatherCity = el.dataset.city;
      localStorage.setItem("hd_city", state.weatherCity);
      syncCityChips();
      refreshWeather();
      showToast(`날씨 도시: ${el.textContent.trim()}`);
    });
  });

  // UI text & icon scale (defaults to 'large' on Android/SCR01)
  state.uiScale = localStorage.getItem("hd_scale") || (isAndroidApp ? "large" : "normal");
  function applyUiScale(sc) {
    state.uiScale = (sc === "large" || sc === "xl") ? sc : "normal";
    localStorage.setItem("hd_scale", state.uiScale);
    body.classList.remove("scale-normal", "scale-large", "scale-xl");
    body.classList.add(`scale-${state.uiScale}`);
    document.querySelectorAll("[data-scale]").forEach((el) => {
      el.classList.toggle("selected", el.dataset.scale === state.uiScale);
    });
    requestAnimationFrame(() => {
      positionPillIndicator();
      updateSquareSizing();
    });
  }
  applyUiScale(state.uiScale);
  document.querySelectorAll("[data-scale]").forEach((el) => {
    el.addEventListener("click", () => {
      triggerHaptic();
      applyUiScale(el.dataset.scale);
      showToast(`글씨·아이콘 크기: ${el.textContent.trim()}`);
    });
  });

  // Deck button style (haneul / streamdeck / minimal)
  state.deckStyle = localStorage.getItem("hd_deck_style") || "haneul";
  function applyDeckStyle(st) {
    state.deckStyle = (st === "streamdeck" || st === "minimal") ? st : "haneul";
    localStorage.setItem("hd_deck_style", state.deckStyle);
    body.classList.remove("style-haneul", "style-streamdeck", "style-minimal");
    body.classList.add(`style-${state.deckStyle}`);
    document.querySelectorAll("[data-style]").forEach((el) => {
      el.classList.toggle("selected", el.dataset.style === state.deckStyle);
    });
  }
  applyDeckStyle(state.deckStyle);
  document.querySelectorAll("[data-style]").forEach((el) => {
    el.addEventListener("click", () => {
      triggerHaptic();
      applyDeckStyle(el.dataset.style);
      showToast(`버튼 디자인: ${el.textContent.trim()}`);
    });
  });

  // Font family (gothic / serif / mono / heavy / round)
  state.fontFamily = localStorage.getItem("hd_font") || "gothic";
  function applyFontFamily(fn) {
    const valid = ["gothic", "serif", "mono", "heavy", "round"];
    state.fontFamily = valid.includes(fn) ? fn : "gothic";
    localStorage.setItem("hd_font", state.fontFamily);
    body.classList.remove("font-gothic", "font-serif", "font-mono", "font-heavy", "font-round");
    body.classList.add(`font-${state.fontFamily}`);
    document.querySelectorAll("[data-font]").forEach((el) => {
      el.classList.toggle("selected", el.dataset.font === state.fontFamily);
    });
  }
  applyFontFamily(state.fontFamily);
  document.querySelectorAll("[data-font]").forEach((el) => {
    el.addEventListener("click", () => {
      triggerHaptic();
      applyFontFamily(el.dataset.font);
      showToast(`글씨체: ${el.textContent.trim()}`);
    });
  });

  const CLIENT_VERSION = "__APP_VERSION__";
  const verStatusLbl = document.getElementById("ver-status-lbl");
  document.getElementById("reload-ui-btn").addEventListener("click", () => {
    triggerHaptic();
    location.reload();
  });
  document.getElementById("check-ver-btn").addEventListener("click", async () => {
    triggerHaptic();
    verStatusLbl.textContent = `🔍 확인 중... (현재 v${CLIENT_VERSION})`;
    try {
      const resp = await fetch("/api/update-check");
      const info = await resp.json();
      if (!info.ok) {
        verStatusLbl.textContent = `⚠ 확인 실패 (현재 v${CLIENT_VERSION})`;
        return;
      }
      if (info.has_update) {
        verStatusLbl.textContent = `🎉 새 버전 v${info.latest} 있음! (PC에서 업데이트)`;
        showToast(`새 버전 v${info.latest}이 있습니다`);
      } else {
        verStatusLbl.textContent = `✅ 지금이 최신 버전입니다! (v${CLIENT_VERSION})`;
        showToast(`최신 버전입니다 (v${CLIENT_VERSION})`);
      }
    } catch (_) {
      verStatusLbl.textContent = `⚠ 버전 확인 실패 (현재 v${CLIENT_VERSION})`;
    }
  });

  function positionPillIndicator() {
    const tabs = pillbar.querySelectorAll(".page-tab");
    const activeTab = tabs[state.pageIndex];
    if (!activeTab) { pillIndicator.style.width = "0px"; return; }
    pillIndicator.style.width = `${activeTab.offsetWidth}px`;
    pillIndicator.style.transform = `translateX(${activeTab.offsetLeft}px)`;
  }

  function switchPage(idx) {
    if (!state.pages.length) return;
    state.pageIndex = Math.max(0, Math.min(state.pages.length - 1, idx));
    pagerTrack.style.transform = `translateX(-${state.pageIndex * 100}%)`;
    pillbar.querySelectorAll(".page-tab").forEach((t, i) => t.classList.toggle("selected", i === state.pageIndex));
    applyThemeVars();
  }

  // Horizontal swipe to switch pages
  let swipeStartX = null, swipeStartY = null;
  pagerViewport.addEventListener("touchstart", (e) => {
    if (e.touches.length === 1) {
      swipeStartX = e.touches[0].clientX;
      swipeStartY = e.touches[0].clientY;
    }
  }, { passive: true });
  pagerViewport.addEventListener("touchend", (e) => {
    if (swipeStartX === null) return;
    const dx = e.changedTouches[0].clientX - swipeStartX;
    const dy = e.changedTouches[0].clientY - swipeStartY;
    swipeStartX = null; swipeStartY = null;
    if (Math.abs(dx) > 56 && Math.abs(dx) > Math.abs(dy) * 1.4) {
      triggerHaptic();
      switchPage(state.pageIndex + (dx < 0 ? 1 : -1));
    }
  }, { passive: true });

  // WebSocket auto-connect & auto-reconnect
  let ws = null;
  let retryAttempt = 0;
  let pingTimer = null;

  function setConnStatus(mode, text) {
    state.connected = mode === "connected";
    statusDot.className = "status-dot " + mode;
    statusText.textContent = text;
  }

  function sendWs(obj) {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify(obj));
    }
  }

  function connectWs() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    const qs = isAndroidApp ? "?client=android" : "";
    const url = `${proto}//${location.host}/ws${qs}`;
    setConnStatus("connecting", "연결 중...");
    try {
      ws = new WebSocket(url);
    } catch (_) {
      scheduleReconnect();
      return;
    }

    ws.onopen = () => {
      retryAttempt = 0;
      clearInterval(pingTimer);
      pingTimer = setInterval(() => sendWs({ type: "ping" }), 10000);
    };

    ws.onmessage = (ev) => {
      let data;
      try { data = JSON.parse(ev.data); } catch (_) { return; }

      if (data.type === "deck_sync") {
        if (data.version && data.version !== CLIENT_VERSION) {
          location.reload();
          return;
        }
        state.serverName = data.serverName || "하늘덱 PC";
        setConnStatus("connected", state.serverName);
        dashPcName.textContent = `💻 ${state.serverName}`;
        if (data.gridCols >= 2) state.gridCols = data.gridCols;
        if (data.gridRows >= 2) state.gridRows = data.gridRows;
        if (Array.isArray(data.pages) && data.pages.length) state.pages = data.pages;
        if (data.theme) { state.theme = data.theme; localStorage.setItem("hd_theme", data.theme); }
        if (data.haneulSky) { state.sky = data.haneulSky; localStorage.setItem("hd_sky", data.haneulSky); }
        renderDeck();
      } else if (data.type === "telemetry") {
        const circ = 59.69;
        const cpu = Math.max(0, Math.min(100, Number(data.cpu) || 0));
        const ram = Math.max(0, Math.min(100, Number(data.ram) || 0));
        cpuArc.style.strokeDashoffset = `${circ * (1 - cpu / 100)}`;
        ramArc.style.strokeDashoffset = `${circ * (1 - ram / 100)}`;
        cpuVal.textContent = `${Math.round(cpu)}%`;
        ramVal.textContent = `${Math.round(ram)}%`;
        dashCpuTxt.textContent = `${Math.round(cpu)}%`;
        dashCpuBar.style.width = `${cpu}%`;
        const ramDetail = (data.ramTotalGb > 0) ? `${data.ramUsedGb} / ${data.ramTotalGb} GB (${Math.round(ram)}%)` : `${Math.round(ram)}%`;
        dashRamTxt.textContent = ramDetail;
        dashRamBar.style.width = `${ram}%`;
        if (typeof data.netDownMbps === "number") dashNetDown.textContent = `↓ ${data.netDownMbps.toFixed(1)} Mbps`;
        if (typeof data.netUpMbps === "number") dashNetUp.textContent = `↑ ${data.netUpMbps.toFixed(1)} Mbps`;
        if (data.uptime) dashUptime.textContent = `가동 ${data.uptime}`;
        if (typeof data.volume === "number" && !draggingVol) state.volume = data.volume;
        if (typeof data.muted === "boolean") state.muted = data.muted;
        updateAudioUI();
        if (data.timestamp) clockPill.textContent = String(data.timestamp).slice(0, 5);
      } else if (data.type === "action_ack") {
        const el = keyEls.get(data.buttonId);
        if (typeof data.activeState === "boolean") {
          state.toggleStates[data.buttonId] = data.activeState;
          if (el) el.classList.toggle("active", data.activeState);
        }
        if (el) spawnRipple(el);
        if (!data.ok && data.message) showToast(data.message);
      } else if (data.type === "theme_sync") {
        if (data.theme) { state.theme = data.theme; localStorage.setItem("hd_theme", data.theme); }
        if (data.haneulSky) { state.sky = data.haneulSky; localStorage.setItem("hd_sky", data.haneulSky); }
        applyThemeVars();
      }
    };

    ws.onclose = () => {
      clearInterval(pingTimer);
      setConnStatus("disconnected", "재연결 대기...");
      scheduleReconnect();
    };
    ws.onerror = () => {
      try { ws.close(); } catch (_) {}
    };
  }

  function scheduleReconnect() {
    if (isAndroidApp && retryAttempt >= 2 && window.AndroidHaneulBridge && window.AndroidHaneulBridge.retryConnect) {
      retryAttempt = 0;
      try { window.AndroidHaneulBridge.retryConnect(); } catch (_) {}
      return;
    }
    const delay = Math.min(10000, Math.pow(1.6, Math.min(retryAttempt++, 5)) * 800);
    setTimeout(connectWs, delay);
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  // Fallback clock before telemetry arrives
  setInterval(() => {
    if (clockPill.textContent === "--:--") {
      const d = new Date();
      clockPill.textContent = `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
    }
  }, 1000);

  applyThemeVars();
  connectWs();
})();
</script>
</body>
</html>
"""
