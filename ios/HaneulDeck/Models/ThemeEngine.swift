import SwiftUI

enum DeckTheme: String, CaseIterable, Identifiable {
    case haneul = "haneul"
    case neon = "neon"

    var id: String { rawValue }

    var displayName: String {
        switch self {
        case .haneul: return "하늘탭"
        case .neon: return "네온 글로우"
        }
    }

    var shortLabel: String {
        switch self {
        case .haneul: return "하늘"
        case .neon: return "네온"
        }
    }

    var iconName: String {
        switch self {
        case .haneul: return "cloud.sun.fill"
        case .neon: return "bolt.fill"
        }
    }
}

enum HaneulSkyMode: String, CaseIterable, Identifiable {
    case auto = "auto"
    case dawn = "dawn"
    case day = "day"
    case dusk = "dusk"
    case night = "night"

    var id: String { rawValue }

    var displayName: String {
        switch self {
        case .auto: return "지금 시각에 맞춰"
        case .dawn: return "새벽"
        case .day: return "낮"
        case .dusk: return "노을"
        case .night: return "밤"
        }
    }
}

struct RGBTriple: Equatable {
    let r: Double
    let g: Double
    let b: Double

    static func hex(_ value: UInt32) -> RGBTriple {
        RGBTriple(
            r: Double((value >> 16) & 0xFF) / 255.0,
            g: Double((value >> 8) & 0xFF) / 255.0,
            b: Double(value & 0xFF) / 255.0
        )
    }

    var color: Color {
        Color(.sRGB, red: r, green: g, blue: b, opacity: 1.0)
    }

    func opacity(_ alpha: Double) -> Color {
        Color(.sRGB, red: r, green: g, blue: b, opacity: alpha)
    }

    static func mix(_ a: RGBTriple, _ b: RGBTriple, _ k: Double) -> RGBTriple {
        let t = max(0.0, min(1.0, k))
        return RGBTriple(
            r: a.r + (b.r - a.r) * t,
            g: a.g + (b.g - a.g) * t,
            b: a.b + (b.b - a.b) * t
        )
    }
}

/// Exact Swift port of hairuhi/haneul-tabs/src/Sky.cs and src/Look.cs.
struct SkyTone: Equatable {
    let top: RGBTriple
    let high: RGBTriple
    let mid: RGBTriple
    let low: RGBTriple
    let cloud: RGBTriple
    let glow: RGBTriple
    let cloudAmount: Double
    let glowAmount: Double
    let stars: Double
    let night: Double

    var isNight: Bool { night > 0.5 }

    static let nightTone = SkyTone(
        top: .hex(0x070C22), high: .hex(0x111A40), mid: .hex(0x28305F), low: .hex(0x565488),
        cloud: .hex(0x8088C0), glow: .hex(0x9A83B8),
        cloudAmount: 0.20, glowAmount: 0.22, stars: 1.0, night: 1.0
    )

    static let dawnTone = SkyTone(
        top: .hex(0x5F7DB8), high: .hex(0x93A3D0), mid: .hex(0xD9BFD0), low: .hex(0xFBD5B4),
        cloud: .hex(0xFFF0EA), glow: .hex(0xFFD9A8),
        cloudAmount: 0.52, glowAmount: 0.60, stars: 0.0, night: 0.0
    )

    static let dayTone = SkyTone(
        top: .hex(0x2F78C4), high: .hex(0x5FA0DC), mid: .hex(0xA3CBEA), low: .hex(0xE3EDF0),
        cloud: .hex(0xFFFFFF), glow: .hex(0xFFFDF2),
        cloudAmount: 0.66, glowAmount: 0.30, stars: 0.0, night: 0.0
    )

    static let duskTone = SkyTone(
        top: .hex(0x3F5590), high: .hex(0x6A719F), mid: .hex(0xB48F98), low: .hex(0xF0AE78),
        cloud: .hex(0xFFD9BE), glow: .hex(0xFFB46E),
        cloudAmount: 0.46, glowAmount: 0.70, stars: 0.0, night: 0.15
    )

    static func named(_ mode: HaneulSkyMode, date: Date = Date()) -> SkyTone {
        switch mode {
        case .dawn: return dawnTone
        case .day: return dayTone
        case .dusk: return duskTone
        case .night: return nightTone
        case .auto:
            let cal = Calendar.current
            let comps = cal.dateComponents([.hour, .minute, .second], from: date)
            let hour = Double(comps.hour ?? 12) + Double(comps.minute ?? 0) / 60.0 + Double(comps.second ?? 0) / 3600.0
            return at(hour: hour)
        }
    }

    static func at(hour: Double) -> SkyTone {
        let h = hour.truncatingRemainder(dividingBy: 24.0)
        let wrapped = h < 0 ? h + 24.0 : h
        let t: [Double] = [0, 5, 6.5, 9, 16, 18.3, 20.3, 24]
        let s: [SkyTone] = [nightTone, nightTone, dawnTone, dayTone, dayTone, duskTone, nightTone, nightTone]
        for i in 0..<(t.count - 1) {
            if wrapped <= t[i + 1] {
                let raw = (wrapped - t[i]) / (t[i + 1] - t[i])
                let clamped = max(0.0, min(1.0, raw))
                let smooth = clamped * clamped * (3.0 - 2.0 * clamped)
                return blend(s[i], s[i + 1], k: smooth)
            }
        }
        return nightTone
    }

    static func blend(_ a: SkyTone, _ b: SkyTone, k: Double) -> SkyTone {
        if a == b || k <= 0 { return a }
        if k >= 1 { return b }
        return SkyTone(
            top: .mix(a.top, b.top, k),
            high: .mix(a.high, b.high, k),
            mid: .mix(a.mid, b.mid, k),
            low: .mix(a.low, b.low, k),
            cloud: .mix(a.cloud, b.cloud, k),
            glow: .mix(a.glow, b.glow, k),
            cloudAmount: a.cloudAmount + (b.cloudAmount - a.cloudAmount) * k,
            glowAmount: a.glowAmount + (b.glowAmount - a.glowAmount) * k,
            stars: max(0.0, (a.stars + (b.stars - a.stars) * k) * 2.0 - 1.0),
            night: a.night + (b.night - a.night) * k
        )
    }

    var verticalGradientStops: [Gradient.Stop] {
        [
            .init(color: top.color, location: 0.0),
            .init(color: high.color, location: 0.36),
            .init(color: mid.color, location: 0.72),
            .init(color: low.color, location: 1.0)
        ]
    }

    // Look.cs surface & ink tokens
    var ink: Color { isNight ? Color(rgbInt: 0xF3F5FC) : Color(rgbInt: 0x111A33) }
    var inkDim: Color { isNight ? Color(rgbInt: 0xF3F5FC, alpha: 0.68) : Color(rgbInt: 0x111A33, alpha: 0.70) }
    var glass: Color { isNight ? Color(rgbInt: 0x2F3966, alpha: 0.65) : Color(rgbInt: 0xFFFFFF, alpha: 0.65) }
    var bar: Color { isNight ? Color(rgbInt: 0x343E6C, alpha: 0.70) : Color(rgbInt: 0xFFFFFF, alpha: 0.56) }
    var line: Color { isNight ? Color(rgbInt: 0xFFFFFF, alpha: 0.16) : Color(rgbInt: 0xFFFFFF, alpha: 0.62) }
    var field: Color { isNight ? Color(rgbInt: 0xFFFFFF, alpha: 0.12) : Color(rgbInt: 0xFFFFFF, alpha: 0.74) }
    var active: Color { isNight ? Color(rgbInt: 0xF3F5FC) : Color(rgbInt: 0x111A33) }
    var activeInk: Color { isNight ? Color(rgbInt: 0x111A33) : Color(rgbInt: 0xFFFFFF) }
    var track: Color { isNight ? Color(rgbInt: 0xFFFFFF, alpha: 0.22) : Color(rgbInt: 0x111A33, alpha: 0.20) }
    var knob: Color { isNight ? Color(rgbInt: 0x8E98C4) : Color(rgbInt: 0xFFFFFF) }
    var busy: Color { Color(rgbInt: 0x4C9BEA) }
    var coral: Color { isNight ? Color(rgbInt: 0xE4574F) : Color(rgbInt: 0xD9423F) }
}
