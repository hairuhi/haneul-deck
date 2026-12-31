import SwiftUI

private struct RippleWave: Identifiable {
    let id = UUID()
    var expand = false
}

struct DeckKeyButtonView: View {
    let button: DeckButton
    let theme: DeckTheme
    let skyTone: SkyTone
    let isActive: Bool
    let ackToken: Int
    let onTap: () -> Void

    @State private var isPressed: Bool = false
    @State private var ripples: [RippleWave] = []
    @State private var glowSurge: Bool = false

    private var cornerRadius: CGFloat {
        theme == .haneul ? 22 : 18
    }

    var body: some View {
        ZStack {
            if theme == .haneul {
                haneulCard
            } else {
                neonCard
            }

            // Expanding ripple rings on press & ACK
            ForEach(ripples) { wave in
                RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                    .stroke(
                        theme == .haneul
                            ? (skyTone.isNight ? Color.white.opacity(0.75) : skyTone.busy.opacity(0.85))
                            : button.accentColor,
                        lineWidth: wave.expand ? 1.5 : 4.0
                    )
                    .scaleEffect(wave.expand ? 1.24 : 0.90)
                    .opacity(wave.expand ? 0.0 : 0.92)
                    .allowsHitTesting(false)
            }

            // Key content
            keyContent
        }
        .scaleEffect(isPressed ? 0.88 : 1.0)
        .rotation3DEffect(
            .degrees(isPressed ? 4.5 : 0.0),
            axis: (x: 1, y: 0, z: 0),
            perspective: 0.7
        )
        .animation(.spring(response: 0.22, dampingFraction: 0.50), value: isPressed)
        .animation(.spring(response: 0.28, dampingFraction: 0.72), value: isActive)
        .contentShape(RoundedRectangle(cornerRadius: cornerRadius, style: .continuous))
        .gesture(
            DragGesture(minimumDistance: 0)
                .onChanged { _ in
                    if !isPressed {
                        isPressed = true
                        HapticManager.shared.pressDown()
                        triggerRipple(withGlowSurge: true)
                    }
                }
                .onEnded { value in
                    isPressed = false
                    // Only trigger if finger released reasonably close to button
                    if abs(value.translation.width) < 60 && abs(value.translation.height) < 60 {
                        onTap()
                    }
                }
        )
        .onChange(of: ackToken) { _ in
            triggerRipple(withGlowSurge: true)
        }
    }

    private var haneulCard: some View {
        let highlighted = isPressed || isActive
        return RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
            .fill(.ultraThinMaterial)
            .overlay(
                RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                    .fill(highlighted ? skyTone.active : skyTone.glass)
            )
            .overlay(
                // Subtle top specular sheen for milky glass feel
                RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                    .fill(
                        LinearGradient(
                            colors: highlighted
                                ? [Color.white.opacity(0.18), Color.clear]
                                : [Color.white.opacity(skyTone.isNight ? 0.14 : 0.38), Color.clear],
                            startPoint: .topLeading,
                            endPoint: .bottomTrailing
                        )
                    )
            )
            .overlay(
                RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                    .stroke(
                        highlighted
                            ? (skyTone.isNight ? button.accentColor.opacity(0.85) : Color.white.opacity(0.32))
                            : skyTone.line,
                        lineWidth: highlighted ? 1.5 : 1.0
                    )
            )
            .shadow(
                color: highlighted
                    ? Color(rgbInt: 0x111A33, alpha: 0.30)
                    : Color(rgbInt: 0x111A33, alpha: skyTone.isNight ? 0.28 : 0.10),
                radius: highlighted ? 12 : 6,
                x: 0,
                y: highlighted ? 4 : 3
            )
    }

    private var neonCard: some View {
        let accent = button.accentColor
        let lit = isPressed || isActive || glowSurge
        return RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
            .fill(
                LinearGradient(
                    colors: [
                        isActive ? accent.opacity(0.34) : Color(rgbInt: 0x151D36, alpha: 0.92),
                        Color(rgbInt: 0x0C1124, alpha: 0.94)
                    ],
                    startPoint: .topLeading,
                    endPoint: .bottomTrailing
                )
            )
            .overlay(
                RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                    .fill(
                        LinearGradient(
                            colors: [Color.white.opacity(lit ? 0.16 : 0.06), Color.clear],
                            startPoint: .top,
                            endPoint: .center
                        )
                    )
            )
            .overlay(
                RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                    .stroke(
                        LinearGradient(
                            colors: [accent.opacity(lit ? 1.0 : 0.72), accent.opacity(lit ? 0.85 : 0.28)],
                            startPoint: .topLeading,
                            endPoint: .bottomTrailing
                        ),
                        lineWidth: lit ? 2.2 : 1.3
                    )
            )
            .shadow(
                color: accent.opacity(lit ? 0.70 : 0.24),
                radius: lit ? 16 : 6,
                x: 0,
                y: 0
            )
    }

    private var keyContent: some View {
        let highlighted = isPressed || isActive
        let iconColor: Color = theme == .haneul
            ? (highlighted ? skyTone.activeInk : skyTone.ink)
            : (highlighted ? .white : button.accentColor)
        let titleColor: Color = theme == .haneul
            ? (highlighted ? skyTone.activeInk : skyTone.ink)
            : .white
        let subColor: Color = theme == .haneul
            ? (highlighted ? skyTone.activeInk.opacity(0.72) : skyTone.inkDim)
            : Color.white.opacity(0.62)

        return VStack(spacing: 4) {
            ZStack {
                if theme == .haneul && !highlighted {
                    Circle()
                        .fill(button.accentColor.opacity(skyTone.isNight ? 0.24 : 0.16))
                        .frame(width: 38, height: 38)
                }
                Image(systemName: button.safeSymbol)
                    .font(.system(size: 21, weight: .semibold))
                    .foregroundColor(iconColor)
            }

            Text(button.label)
                .font(.system(size: 12, weight: .semibold))
                .foregroundColor(titleColor)
                .lineLimit(1)
                .minimumScaleFactor(0.72)

            if !button.subtitle.isEmpty {
                Text(button.subtitle)
                    .font(.system(size: 9.5, weight: .medium))
                    .foregroundColor(subColor)
                    .lineLimit(1)
                    .minimumScaleFactor(0.75)
            }
        }
        .padding(.horizontal, 6)
        .padding(.vertical, 6)
        .overlay(alignment: .topTrailing) {
            if button.isToggle {
                Circle()
                    .fill(isActive
                        ? (theme == .haneul ? (skyTone.isNight ? skyTone.busy : Color(rgbInt: 0x00F5D4)) : button.accentColor)
                        : (theme == .haneul ? skyTone.track : Color.white.opacity(0.18)))
                    .frame(width: 7, height: 7)
                    .shadow(color: isActive ? button.accentColor.opacity(0.9) : .clear, radius: 5)
                    .padding(10)
            }
        }
    }

    private func triggerRipple(withGlowSurge: Bool) {
        let wave = RippleWave()
        ripples.append(wave)
        let waveId = wave.id

        withAnimation(.easeOut(duration: 0.52)) {
            if let idx = ripples.firstIndex(where: { $0.id == waveId }) {
                ripples[idx].expand = true
            }
        }
        if withGlowSurge {
            withAnimation(.easeOut(duration: 0.14)) { glowSurge = true }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.24) {
                withAnimation(.easeOut(duration: 0.35)) { glowSurge = false }
            }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.58) {
            ripples.removeAll { $0.id == waveId }
        }
    }
}
