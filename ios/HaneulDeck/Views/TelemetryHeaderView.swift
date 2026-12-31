import SwiftUI

struct TelemetryHeaderView: View {
    @EnvironmentObject var manager: DeckConnectionManager
    let pageAccent: Color
    let onOpenConnect: () -> Void
    let onOpenTheme: () -> Void

    @State private var lastHapticStep: Int = -1
    @State private var isDraggingVolume: Bool = false

    private var isHaneul: Bool { manager.theme == .haneul }
    private var tone: SkyTone { manager.currentSkyTone }

    var body: some View {
        HStack(spacing: 10) {
            connectionPill

            Spacer(minLength: 4)

            if isHaneul {
                compactGauge(label: "CPU", value: manager.telemetry.cpu, color: tone.busy)
                compactGauge(label: "RAM", value: manager.telemetry.ram, color: Color(rgbInt: 0x9B5DE5))
            } else {
                compactGauge(label: "CPU", value: manager.telemetry.cpu, color: Color(rgbInt: 0x00F5D4))
                compactGauge(label: "RAM", value: manager.telemetry.ram, color: Color(rgbInt: 0xF15BB5))
            }

            volumeControl

            clockPill

            themeButton
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 7)
        .background(headerBackground)
    }

    private var headerBackground: some View {
        Group {
            if isHaneul {
                Capsule(style: .continuous)
                    .fill(.ultraThinMaterial)
                    .overlay(Capsule(style: .continuous).fill(tone.bar))
                    .overlay(Capsule(style: .continuous).stroke(tone.line, lineWidth: 1))
                    .shadow(color: Color(rgbInt: 0x111A33, alpha: tone.isNight ? 0.25 : 0.08), radius: 8, y: 2)
            } else {
                Capsule(style: .continuous)
                    .fill(Color(rgbInt: 0x0E1428, alpha: 0.85))
                    .overlay(Capsule(style: .continuous).stroke(pageAccent.opacity(0.45), lineWidth: 1))
                    .shadow(color: pageAccent.opacity(0.18), radius: 10)
            }
        }
    }

    private var connectionPill: some View {
        Button(action: onOpenConnect) {
            HStack(spacing: 6) {
                Circle()
                    .fill(statusDotColor)
                    .frame(width: 8, height: 8)
                    .shadow(color: statusDotColor.opacity(0.85), radius: 4)

                Text(manager.status.displayText)
                    .font(.system(size: 11.5, weight: .semibold))
                    .foregroundColor(isHaneul ? tone.ink : .white)
                    .lineLimit(1)
            }
            .padding(.horizontal, 10)
            .padding(.vertical, 6)
            .background(
                Capsule()
                    .fill(isHaneul ? tone.field : Color.white.opacity(0.08))
            )
        }
        .buttonStyle(.plain)
    }

    private var statusDotColor: Color {
        switch manager.status {
        case .connected: return Color(rgbInt: 0x38EF7D)
        case .connecting: return Color(rgbInt: 0xFEE440)
        case .disconnected: return isHaneul ? tone.busy : Color(rgbInt: 0x00BBF9)
        }
    }

    private func compactGauge(label: String, value: Double, color: Color) -> some View {
        let clamped = max(0, min(100, value)) / 100.0
        return HStack(spacing: 5) {
            ZStack {
                Circle()
                    .stroke(isHaneul ? tone.track : Color.white.opacity(0.14), lineWidth: 3)
                Circle()
                    .trim(from: 0, to: clamped)
                    .stroke(color, style: StrokeStyle(lineWidth: 3, lineCap: .round))
                    .rotationEffect(.degrees(-90))
                    .animation(.spring(response: 0.45, dampingFraction: 0.8), value: clamped)
            }
            .frame(width: 22, height: 22)

            VStack(alignment: .leading, spacing: 0) {
                Text(label)
                    .font(.system(size: 8.5, weight: .bold))
                    .foregroundColor(isHaneul ? tone.inkDim : Color.white.opacity(0.55))
                Text("\(Int(round(value)))%")
                    .font(.system(size: 10.5, weight: .bold, design: .rounded))
                    .foregroundColor(isHaneul ? tone.ink : .white)
                    .monospacedDigit()
            }
        }
        .padding(.horizontal, 6)
    }

    private var volumeControl: some View {
        HStack(spacing: 6) {
            Button(action: { manager.toggleMute() }) {
                Image(systemName: manager.telemetry.muted ? "speaker.slash.fill" : "speaker.wave.2.fill")
                    .font(.system(size: 13, weight: .semibold))
                    .foregroundColor(
                        manager.telemetry.muted
                            ? (isHaneul ? tone.coral : Color(rgbInt: 0xFF5C5C))
                            : (isHaneul ? tone.ink : pageAccent)
                    )
                    .frame(width: 24, height: 24)
            }
            .buttonStyle(.plain)

            GeometryReader { geo in
                let w = max(1, geo.size.width)
                let fraction = CGFloat(manager.telemetry.muted ? 0 : manager.telemetry.volume) / 100.0
                let thumbX = w * fraction

                ZStack(alignment: .leading) {
                    Capsule()
                        .fill(isHaneul ? tone.track : Color.white.opacity(0.14))
                        .frame(height: 6)

                    Capsule()
                        .fill(
                            isHaneul
                                ? (tone.isNight ? tone.busy : tone.active)
                                : pageAccent
                        )
                        .frame(width: max(6, thumbX), height: 6)
                        .shadow(color: isHaneul ? .clear : pageAccent.opacity(0.7), radius: 5)

                    Circle()
                        .fill(isHaneul ? tone.knob : .white)
                        .frame(width: isDraggingVolume ? 18 : 14, height: isDraggingVolume ? 18 : 14)
                        .shadow(
                            color: isHaneul ? Color.black.opacity(0.22) : pageAccent.opacity(0.85),
                            radius: isDraggingVolume ? 8 : 4
                        )
                        .offset(x: max(0, min(w - 14, thumbX - 7)))
                }
                .frame(maxHeight: .infinity)
                .contentShape(Rectangle())
                .gesture(
                    DragGesture(minimumDistance: 0)
                        .onChanged { val in
                            isDraggingVolume = true
                            let pct = max(0.0, min(1.0, val.location.x / w))
                            let vol = Int(round(pct * 100))
                            let step = vol / 5
                            if step != lastHapticStep {
                                lastHapticStep = step
                                HapticManager.shared.sliderTick()
                            }
                            if manager.telemetry.muted && vol > 0 {
                                manager.telemetry.muted = false
                            }
                            manager.setVolume(vol)
                        }
                        .onEnded { _ in
                            isDraggingVolume = false
                            lastHapticStep = -1
                        }
                )
            }
            .frame(width: 112, height: 26)
            .animation(.spring(response: 0.22, dampingFraction: 0.72), value: isDraggingVolume)

            Text("\(manager.telemetry.volume)%")
                .font(.system(size: 10.5, weight: .bold, design: .rounded))
                .foregroundColor(isHaneul ? tone.ink : .white)
                .monospacedDigit()
                .frame(width: 32, alignment: .trailing)
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 3)
        .background(
            Capsule()
                .fill(isHaneul ? tone.field : Color.white.opacity(0.06))
        )
    }

    private var clockPill: some View {
        Text(manager.telemetry.timestamp == "--:--" ? currentClock() : String(manager.telemetry.timestamp.prefix(5)))
            .font(.system(size: 11.5, weight: .bold, design: .rounded))
            .foregroundColor(isHaneul ? tone.ink : .white)
            .monospacedDigit()
            .padding(.horizontal, 9)
            .padding(.vertical, 6)
            .background(
                Capsule()
                    .fill(isHaneul ? tone.field : Color.white.opacity(0.06))
            )
    }

    private var themeButton: some View {
        Button(action: onOpenTheme) {
            HStack(spacing: 4) {
                Image(systemName: manager.theme.iconName)
                    .font(.system(size: 11.5, weight: .semibold))
                Text(manager.theme.shortLabel)
                    .font(.system(size: 11.5, weight: .bold))
            }
            .foregroundColor(isHaneul ? tone.activeInk : Color(rgbInt: 0x070913))
            .padding(.horizontal, 10)
            .padding(.vertical, 6)
            .background(
                Capsule()
                    .fill(isHaneul ? tone.active : pageAccent)
            )
        }
        .buttonStyle(.plain)
    }

    private func currentClock() -> String {
        let fmt = DateFormatter()
        fmt.dateFormat = "HH:mm"
        return fmt.string(from: Date())
    }
}
