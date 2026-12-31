import SwiftUI
import UIKit

struct DeckButton: Codable, Identifiable, Equatable {
    let id: String
    let slot: Int
    let label: String
    let subtitle: String
    let sfSymbol: String
    let neonColor: String
    let actionType: String
    let payload: String
    let isToggle: Bool

    var safeSymbol: String {
        if UIImage(systemName: sfSymbol) != nil {
            return sfSymbol
        }
        return "sparkles"
    }

    var accentColor: Color {
        Color(hex: neonColor)
    }
}

struct DeckPage: Codable, Identifiable, Equatable {
    let id: String
    let title: String
    let icon: String
    let accentColor: String
    let buttons: [DeckButton]

    var safeIcon: String {
        if UIImage(systemName: icon) != nil {
            return icon
        }
        return "square.grid.2x2.fill"
    }

    var accent: Color {
        Color(hex: accentColor)
    }
}

struct TelemetryState: Equatable {
    var cpu: Double = 0
    var ram: Double = 0
    var volume: Int = 65
    var muted: Bool = false
    var timestamp: String = "--:--"
}

struct DiscoveredServer: Codable, Identifiable, Equatable, Hashable {
    let app: String
    let version: String
    let name: String
    let ip: String
    let port: Int

    var id: String { "\(ip):\(port)" }
}

struct DeckSyncMessage: Codable {
    let type: String
    let serverName: String?
    let theme: String?
    let haneulSky: String?
    let gridCols: Int?
    let gridRows: Int?
    let pages: [DeckPage]?
}

struct TelemetryMessage: Codable {
    let type: String
    let cpu: Double
    let ram: Double
    let volume: Int
    let muted: Bool
    let timestamp: String
}

struct ActionAckMessage: Codable {
    let type: String
    let buttonId: String
    let ok: Bool
    let activeState: Bool?
    let message: String?
}

struct ThemeSyncMessage: Codable {
    let type: String
    let theme: String
    let haneulSky: String
}

extension Color {
    init(hex: String, alpha: Double = 1.0) {
        let cleaned = hex.trimmingCharacters(in: CharacterSet.alphanumerics.inverted)
        var int: UInt64 = 0
        Scanner(string: cleaned).scanHexInt64(&int)
        let r, g, b: UInt64
        switch cleaned.count {
        case 3:
            (r, g, b) = ((int >> 8) * 17, (int >> 4 & 0xF) * 17, (int & 0xF) * 17)
        case 6:
            (r, g, b) = (int >> 16, int >> 8 & 0xFF, int & 0xFF)
        case 8:
            let a = Double((int >> 24) & 0xFF) / 255.0
            (r, g, b) = (int >> 16 & 0xFF, int >> 8 & 0xFF, int & 0xFF)
            self.init(.sRGB, red: Double(r) / 255.0, green: Double(g) / 255.0, blue: Double(b) / 255.0, opacity: a)
            return
        default:
            (r, g, b) = (76, 155, 234)
        }
        self.init(.sRGB, red: Double(r) / 255.0, green: Double(g) / 255.0, blue: Double(b) / 255.0, opacity: alpha)
    }

    init(rgbInt: UInt32, alpha: Double = 1.0) {
        let r = Double((rgbInt >> 16) & 0xFF) / 255.0
        let g = Double((rgbInt >> 8) & 0xFF) / 255.0
        let b = Double(rgbInt & 0xFF) / 255.0
        self.init(.sRGB, red: r, green: g, blue: b, opacity: alpha)
    }
}

enum DemoPresets {
    static let pages: [DeckPage] = [
        DeckPage(
            id: "page_media",
            title: "미디어 & 시스템",
            icon: "play.circle.fill",
            accentColor: "#00F5D4",
            buttons: [
                DeckButton(id: "m_prev", slot: 0, label: "이전 곡", subtitle: "Media", sfSymbol: "backward.fill", neonColor: "#00F5D4", actionType: "media", payload: "prev_track", isToggle: false),
                DeckButton(id: "m_play", slot: 1, label: "재생/일시정지", subtitle: "Play/Pause", sfSymbol: "playpause.fill", neonColor: "#00F5D4", actionType: "media", payload: "play_pause", isToggle: false),
                DeckButton(id: "m_next", slot: 2, label: "다음 곡", subtitle: "Media", sfSymbol: "forward.fill", neonColor: "#00F5D4", actionType: "media", payload: "next_track", isToggle: false),
                DeckButton(id: "m_mute", slot: 3, label: "음소거", subtitle: "Mute", sfSymbol: "speaker.slash.fill", neonColor: "#FF5C5C", actionType: "media", payload: "volume_mute", isToggle: true),
                DeckButton(id: "m_voldown", slot: 4, label: "볼륨 -5%", subtitle: "Audio", sfSymbol: "speaker.wave.1.fill", neonColor: "#4C9BEA", actionType: "media", payload: "volume_down", isToggle: false),
                DeckButton(id: "m_volup", slot: 5, label: "볼륨 +5%", subtitle: "Audio", sfSymbol: "speaker.wave.3.fill", neonColor: "#00BBF9", actionType: "media", payload: "volume_up", isToggle: false),
                DeckButton(id: "m_snip", slot: 6, label: "영역 캡처", subtitle: "Win+Shift+S", sfSymbol: "camera.viewfinder", neonColor: "#00F5D4", actionType: "hotkey", payload: "win+shift+s", isToggle: false),
                DeckButton(id: "m_prtsc", slot: 7, label: "전체 캡처", subtitle: "Win+PrtSc", sfSymbol: "camera.fill", neonColor: "#00BBF9", actionType: "hotkey", payload: "win+printscreen", isToggle: false),
                DeckButton(id: "m_lock", slot: 8, label: "화면 잠금", subtitle: "Lock PC", sfSymbol: "lock.fill", neonColor: "#FEE440", actionType: "system", payload: "lock", isToggle: false),
                DeckButton(id: "m_desk", slot: 9, label: "바탕화면", subtitle: "Win+D", sfSymbol: "display", neonColor: "#4C9BEA", actionType: "hotkey", payload: "win+d", isToggle: false),
                DeckButton(id: "m_notif", slot: 10, label: "알림 센터", subtitle: "Win+N", sfSymbol: "bell.fill", neonColor: "#9B5DE5", actionType: "hotkey", payload: "win+n", isToggle: false),
                DeckButton(id: "m_set", slot: 11, label: "윈도우 설정", subtitle: "Settings", sfSymbol: "gearshape.fill", neonColor: "#4C9BEA", actionType: "url", payload: "ms-settings:", isToggle: false),
                DeckButton(id: "m_sound", slot: 12, label: "사운드 설정", subtitle: "Sound", sfSymbol: "slider.horizontal.3", neonColor: "#00BBF9", actionType: "url", payload: "ms-settings:sound", isToggle: false),
                DeckButton(id: "m_exp", slot: 13, label: "파일 탐색기", subtitle: "Win+E", sfSymbol: "folder.fill", neonColor: "#FEE440", actionType: "hotkey", payload: "win+e", isToggle: false),
                DeckButton(id: "m_moff", slot: 14, label: "모니터 끄기", subtitle: "Sleep", sfSymbol: "moon.stars.fill", neonColor: "#9B5DE5", actionType: "system", payload: "monitor_off", isToggle: false)
            ]
        ),
        DeckPage(
            id: "page_work",
            title: "윈도우 11 업무",
            icon: "rectangle.grid.2x2.fill",
            accentColor: "#00BBF9",
            buttons: [
                DeckButton(id: "w_dprev", slot: 0, label: "이전 데스크톱", subtitle: "Ctrl+Win+←", sfSymbol: "arrow.left.square.fill", neonColor: "#00BBF9", actionType: "hotkey", payload: "ctrl+win+left", isToggle: false),
                DeckButton(id: "w_dnext", slot: 1, label: "다음 데스크톱", subtitle: "Ctrl+Win+→", sfSymbol: "arrow.right.square.fill", neonColor: "#00BBF9", actionType: "hotkey", payload: "ctrl+win+right", isToggle: false),
                DeckButton(id: "w_dnew", slot: 2, label: "새 데스크톱", subtitle: "Ctrl+Win+D", sfSymbol: "plus.rectangle.on.rectangle", neonColor: "#4C9BEA", actionType: "hotkey", payload: "ctrl+win+d", isToggle: false),
                DeckButton(id: "w_taskv", slot: 3, label: "작업 보기", subtitle: "Win+Tab", sfSymbol: "rectangle.grid.2x2.fill", neonColor: "#00F5D4", actionType: "hotkey", payload: "win+tab", isToggle: false),
                DeckButton(id: "w_sleft", slot: 4, label: "왼쪽 스냅", subtitle: "Win+←", sfSymbol: "rectangle.lefthalf.filled", neonColor: "#4C9BEA", actionType: "hotkey", payload: "win+left", isToggle: false),
                DeckButton(id: "w_sright", slot: 5, label: "오른쪽 스냅", subtitle: "Win+→", sfSymbol: "rectangle.righthalf.filled", neonColor: "#4C9BEA", actionType: "hotkey", payload: "win+right", isToggle: false),
                DeckButton(id: "w_slay", slot: 6, label: "스냅 레이아웃", subtitle: "Win+Z", sfSymbol: "rectangle.split.2x1.fill", neonColor: "#9B5DE5", actionType: "hotkey", payload: "win+z", isToggle: false),
                DeckButton(id: "w_copy", slot: 7, label: "복사", subtitle: "Ctrl+C", sfSymbol: "doc.on.doc.fill", neonColor: "#38EF7D", actionType: "hotkey", payload: "ctrl+c", isToggle: false),
                DeckButton(id: "w_paste", slot: 8, label: "붙여넣기", subtitle: "Ctrl+V", sfSymbol: "doc.on.clipboard.fill", neonColor: "#38EF7D", actionType: "hotkey", payload: "ctrl+v", isToggle: false),
                DeckButton(id: "w_clip", slot: 9, label: "클립보드", subtitle: "Win+V", sfSymbol: "list.clipboard.fill", neonColor: "#FEE440", actionType: "hotkey", payload: "win+v", isToggle: false),
                DeckButton(id: "w_undo", slot: 10, label: "실행 취소", subtitle: "Ctrl+Z", sfSymbol: "arrow.uturn.backward", neonColor: "#F15BB5", actionType: "hotkey", payload: "ctrl+z", isToggle: false),
                DeckButton(id: "w_redo", slot: 11, label: "다시 실행", subtitle: "Ctrl+Y", sfSymbol: "arrow.uturn.forward", neonColor: "#F15BB5", actionType: "hotkey", payload: "ctrl+y", isToggle: false),
                DeckButton(id: "w_taskm", slot: 12, label: "작업 관리자", subtitle: "Ctrl+Shift+Esc", sfSymbol: "cpu", neonColor: "#FF5C5C", actionType: "hotkey", payload: "ctrl+shift+esc", isToggle: false),
                DeckButton(id: "w_term", slot: 13, label: "터미널", subtitle: "Windows Term", sfSymbol: "terminal.fill", neonColor: "#00F5D4", actionType: "app", payload: "wt.exe", isToggle: false),
                DeckButton(id: "w_emoji", slot: 14, label: "이모지 패널", subtitle: "Win+.", sfSymbol: "face.smiling.fill", neonColor: "#FEE440", actionType: "hotkey", payload: "win+period", isToggle: false)
            ]
        ),
        DeckPage(
            id: "page_apps",
            title: "앱 & AI 런처",
            icon: "sparkles",
            accentColor: "#9B5DE5",
            buttons: [
                DeckButton(id: "a_claude", slot: 0, label: "Claude", subtitle: "AI Web", sfSymbol: "sparkles", neonColor: "#F15BB5", actionType: "url", payload: "https://claude.ai", isToggle: false),
                DeckButton(id: "a_chatgpt", slot: 1, label: "ChatGPT", subtitle: "AI Web", sfSymbol: "bubble.left.and.bubble.right.fill", neonColor: "#00F5D4", actionType: "url", payload: "https://chatgpt.com", isToggle: false),
                DeckButton(id: "a_gemini", slot: 2, label: "Gemini", subtitle: "AI Web", sfSymbol: "wand.and.stars", neonColor: "#4C9BEA", actionType: "url", payload: "https://gemini.google.com", isToggle: false),
                DeckButton(id: "a_yt", slot: 3, label: "YouTube", subtitle: "Web", sfSymbol: "play.rectangle.fill", neonColor: "#FF5C5C", actionType: "url", payload: "https://www.youtube.com", isToggle: false),
                DeckButton(id: "a_naver", slot: 4, label: "Naver", subtitle: "Web", sfSymbol: "globe", neonColor: "#38EF7D", actionType: "url", payload: "https://www.naver.com", isToggle: false),
                DeckButton(id: "a_github", slot: 5, label: "GitHub", subtitle: "Dev", sfSymbol: "chevron.left.forwardslash.chevron.right", neonColor: "#9B5DE5", actionType: "url", payload: "https://github.com", isToggle: false),
                DeckButton(id: "a_note", slot: 6, label: "메모장", subtitle: "Notepad", sfSymbol: "note.text", neonColor: "#FEE440", actionType: "app", payload: "notepad.exe", isToggle: false),
                DeckButton(id: "a_calc", slot: 7, label: "계산기", subtitle: "Calculator", sfSymbol: "plus.slash.minus", neonColor: "#00BBF9", actionType: "app", payload: "calc.exe", isToggle: false),
                DeckButton(id: "a_paint", slot: 8, label: "그림판", subtitle: "Paint", sfSymbol: "paintbrush.fill", neonColor: "#F15BB5", actionType: "app", payload: "mspaint.exe", isToggle: false),
                DeckButton(id: "a_excel", slot: 9, label: "Excel", subtitle: "Office", sfSymbol: "tablecells.fill", neonColor: "#38EF7D", actionType: "app", payload: "excel.exe", isToggle: false),
                DeckButton(id: "a_down", slot: 10, label: "다운로드", subtitle: "Folder", sfSymbol: "arrow.down.circle.fill", neonColor: "#00BBF9", actionType: "folder", payload: "Downloads", isToggle: false),
                DeckButton(id: "a_docs", slot: 11, label: "문서 폴더", subtitle: "Folder", sfSymbol: "doc.fill", neonColor: "#4C9BEA", actionType: "folder", payload: "Documents", isToggle: false),
                DeckButton(id: "a_disc", slot: 12, label: "디스코드", subtitle: "Web App", sfSymbol: "headphones", neonColor: "#9B5DE5", actionType: "url", payload: "https://discord.com/app", isToggle: false),
                DeckButton(id: "a_spot", slot: 13, label: "스포티파이", subtitle: "Music", sfSymbol: "music.note", neonColor: "#38EF7D", actionType: "url", payload: "https://open.spotify.com", isToggle: false),
                DeckButton(id: "a_code", slot: 14, label: "VS Code", subtitle: "Editor", sfSymbol: "terminal.fill", neonColor: "#00BBF9", actionType: "app", payload: "code", isToggle: false)
            ]
        ),
        DeckPage(
            id: "page_stream",
            title: "방송 & 디스코드",
            icon: "video.fill",
            accentColor: "#F15BB5",
            buttons: [
                DeckButton(id: "s_mic", slot: 0, label: "디코 마이크", subtitle: "Ctrl+Shift+M", sfSymbol: "mic.slash.fill", neonColor: "#F15BB5", actionType: "hotkey", payload: "ctrl+shift+m", isToggle: true),
                DeckButton(id: "s_deaf", slot: 1, label: "디코 헤드셋", subtitle: "Ctrl+Shift+D", sfSymbol: "headphones", neonColor: "#9B5DE5", actionType: "hotkey", payload: "ctrl+shift+d", isToggle: true),
                DeckButton(id: "s_obs_s", slot: 2, label: "OBS 방송", subtitle: "Start/Stop", sfSymbol: "video.fill", neonColor: "#FF5C5C", actionType: "hotkey", payload: "ctrl+alt+shift+f1", isToggle: true),
                DeckButton(id: "s_obs_r", slot: 3, label: "OBS 녹화", subtitle: "Record", sfSymbol: "record.circle", neonColor: "#FF5C5C", actionType: "hotkey", payload: "ctrl+alt+shift+f2", isToggle: true),
                DeckButton(id: "s_sc1", slot: 4, label: "OBS 장면 1", subtitle: "Scene 1", sfSymbol: "number.1.circle.fill", neonColor: "#00F5D4", actionType: "hotkey", payload: "ctrl+alt+shift+f5", isToggle: false),
                DeckButton(id: "s_sc2", slot: 5, label: "OBS 장면 2", subtitle: "Scene 2", sfSymbol: "number.2.circle.fill", neonColor: "#00BBF9", actionType: "hotkey", payload: "ctrl+alt+shift+f6", isToggle: false),
                DeckButton(id: "s_sc3", slot: 6, label: "OBS 장면 3", subtitle: "Scene 3", sfSymbol: "number.3.circle.fill", neonColor: "#9B5DE5", actionType: "hotkey", payload: "ctrl+alt+shift+f7", isToggle: false),
                DeckButton(id: "s_gbar", slot: 7, label: "게임 바", subtitle: "Win+G", sfSymbol: "gamecontroller.fill", neonColor: "#38EF7D", actionType: "hotkey", payload: "win+g", isToggle: false),
                DeckButton(id: "s_grec", slot: 8, label: "게임 녹화", subtitle: "Win+Alt+R", sfSymbol: "record.circle", neonColor: "#F15BB5", actionType: "hotkey", payload: "win+alt+r", isToggle: true),
                DeckButton(id: "s_clip", slot: 9, label: "최근 30초", subtitle: "Win+Alt+G", sfSymbol: "film.fill", neonColor: "#FEE440", actionType: "hotkey", payload: "win+alt+g", isToggle: false),
                DeckButton(id: "s_mic_set", slot: 10, label: "마이크 설정", subtitle: "Privacy", sfSymbol: "mic.fill", neonColor: "#4C9BEA", actionType: "url", payload: "ms-settings:privacy-microphone", isToggle: false),
                DeckButton(id: "s_resmon", slot: 11, label: "리소스 모니터", subtitle: "System", sfSymbol: "bolt.fill", neonColor: "#00F5D4", actionType: "app", payload: "resmon.exe", isToggle: false),
                DeckButton(id: "s_mixer", slot: 12, label: "오디오 믹서", subtitle: "SndVol", sfSymbol: "slider.horizontal.3", neonColor: "#00BBF9", actionType: "app", payload: "sndvol.exe", isToggle: false),
                DeckButton(id: "s_night", slot: 13, label: "야간 모드", subtitle: "Night Light", sfSymbol: "sun.max.fill", neonColor: "#FEE440", actionType: "url", payload: "ms-settings:nightlight", isToggle: false),
                DeckButton(id: "s_tbar", slot: 14, label: "작업표시줄", subtitle: "Win+T", sfSymbol: "menubar.dock.rectangle", neonColor: "#9B5DE5", actionType: "hotkey", payload: "win+t", isToggle: false)
            ]
        )
    ]
}
