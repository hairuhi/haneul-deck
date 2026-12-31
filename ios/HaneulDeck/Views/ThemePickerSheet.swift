import SwiftUI

/// Theme picker modal modeled directly after Haneul Tabs' "하늘" card in docs/settings-ko.png.
struct ThemePickerSheet: View {
    @EnvironmentObject var manager: DeckConnectionManager
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        let tone = manager.currentSkyTone
        let isHaneul = manager.theme == .haneul

        ZStack {
            BackdropView(theme: manager.theme, skyTone: tone, pageAccent: Color(rgbInt: 0x00F5D4))

            VStack(spacing: 16) {
                HStack {
                    Text("테마 & 하늘")
                        .font(.system(size: 20, weight: .bold))
                        .foregroundColor(isHaneul ? tone.ink : .white)
                    Spacer()
                    Button(action: { dismiss() }) {
                        Image(systemName: "xmark")
                            .font(.system(size: 14, weight: .bold))
                            .foregroundColor(isHaneul ? tone.ink : .white)
                            .frame(width: 34, height: 34)
                            .background(Circle().fill(isHaneul ? tone.field : Color.white.opacity(0.12)))
                    }
                    .buttonStyle(.plain)
                }

                // Haneul Tabs sky card
                VStack(alignment: .leading, spacing: 10) {
                    HStack {
                        Image(systemName: "cloud.sun.fill")
                            .foregroundColor(isHaneul ? tone.busy : Color(rgbInt: 0x4C9BEA))
                        Text("하늘탭 (Haneul Tabs) 디자인")
                            .font(.system(size: 15, weight: .bold))
                            .foregroundColor(isHaneul ? tone.ink : .white)
                    }

                    // Panoramic "지금 시각에 맞춰" strip
                    skyTileButton(
                        title: "지금 시각에 맞춰",
                        mode: .auto,
                        isSelected: manager.theme == .haneul && manager.haneulSky == .auto,
                        height: 52
                    ) {
                        LinearGradient(
                            colors: [
                                SkyTone.nightTone.high.color,
                                SkyTone.dawnTone.low.color,
                                SkyTone.dayTone.high.color,
                                SkyTone.duskTone.low.color,
                                SkyTone.nightTone.top.color
                            ],
                            startPoint: .leading,
                            endPoint: .trailing
                        )
                    }

                    // 2x2 sky presets: 새벽 / 낮 / 노을 / 밤
                    HStack(spacing: 10) {
                        skyPresetTile(.dawn)
                        skyPresetTile(.day)
                    }
                    HStack(spacing: 10) {
                        skyPresetTile(.dusk)
                        skyPresetTile(.night)
                    }
                }
                .padding(16)
                .background(
                    RoundedRectangle(cornerRadius: 24, style: .continuous)
                        .fill(isHaneul ? tone.glass : Color(rgbInt: 0x11172B, alpha: 0.90))
                        .overlay(
                            RoundedRectangle(cornerRadius: 24, style: .continuous)
                                .stroke(isHaneul ? tone.line : Color.white.opacity(0.14), lineWidth: 1)
                        )
                )

                // Default Neon Glow card
                Button(action: {
                    manager.setTheme(theme: .neon)
                }) {
                    HStack(spacing: 12) {
                        ZStack {
                            RoundedRectangle(cornerRadius: 12)
                                .fill(Color(rgbInt: 0x070913))
                                .overlay(
                                    RoundedRectangle(cornerRadius: 12)
                                        .stroke(
                                            LinearGradient(
                                                colors: [Color(rgbInt: 0x00F5D4), Color(rgbInt: 0x9B5DE5), Color(rgbInt: 0xF15BB5)],
                                                startPoint: .topLeading,
                                                endPoint: .bottomTrailing
                                            ),
                                            lineWidth: 2
                                        )
                                )
                            Image(systemName: "bolt.fill")
                                .foregroundColor(Color(rgbInt: 0x00F5D4))
                                .font(.system(size: 16, weight: .bold))
                        }
                        .frame(width: 44, height: 44)

                        VStack(alignment: .leading, spacing: 2) {
                            Text("네온 글로우 (디폴트)")
                                .font(.system(size: 15, weight: .bold))
                                .foregroundColor(isHaneul ? tone.ink : .white)
                            Text("어두운 배경 · 네온 파동 리플 · 탄성 바운스")
                                .font(.system(size: 12))
                                .foregroundColor(isHaneul ? tone.inkDim : Color.white.opacity(0.65))
                        }

                        Spacer()

                        if manager.theme == .neon {
                            Image(systemName: "checkmark.circle.fill")
                                .font(.system(size: 22))
                                .foregroundColor(Color(rgbInt: 0x00F5D4))
                        }
                    }
                    .padding(14)
                    .background(
                        RoundedRectangle(cornerRadius: 22, style: .continuous)
                            .fill(isHaneul ? tone.glass : Color(rgbInt: 0x151D36, alpha: 0.94))
                            .overlay(
                                RoundedRectangle(cornerRadius: 22, style: .continuous)
                                    .stroke(
                                        manager.theme == .neon
                                            ? Color(rgbInt: 0x00F5D4)
                                            : (isHaneul ? tone.line : Color.white.opacity(0.14)),
                                        lineWidth: manager.theme == .neon ? 2 : 1
                                    )
                            )
                    )
                }
                .buttonStyle(.plain)

                Spacer(minLength: 0)
            }
            .padding(22)
        }
    }

    private func skyPresetTile(_ mode: HaneulSkyMode) -> some View {
        let previewTone = SkyTone.named(mode)
        return skyTileButton(
            title: mode.displayName,
            mode: mode,
            isSelected: manager.theme == .haneul && manager.haneulSky == mode,
            height: 46
        ) {
            LinearGradient(
                gradient: Gradient(stops: previewTone.verticalGradientStops),
                startPoint: .top,
                endPoint: .bottom
            )
        }
    }

    private func skyTileButton<BG: View>(
        title: String,
        mode: HaneulSkyMode,
        isSelected: Bool,
        height: CGFloat,
        @ViewBuilder background: () -> BG
    ) -> some View {
        Button(action: {
            manager.setTheme(theme: .haneul, sky: mode)
        }) {
            ZStack(alignment: .leading) {
                background()
                Text(title)
                    .font(.system(size: 13.5, weight: .bold))
                    .foregroundColor(mode == .day ? Color(rgbInt: 0x111A33) : .white)
                    .shadow(color: Color.black.opacity(mode == .day ? 0.08 : 0.35), radius: 2, y: 1)
                    .padding(.horizontal, 14)
            }
            .frame(maxWidth: .infinity)
            .frame(height: height)
            .clipShape(RoundedRectangle(cornerRadius: 14, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: 14, style: .continuous)
                    .stroke(
                        isSelected
                            ? (manager.currentSkyTone.isNight ? Color.white : Color(rgbInt: 0x111A33))
                            : Color.white.opacity(0.35),
                        lineWidth: isSelected ? 2.5 : 1
                    )
            )
        }
        .buttonStyle(.plain)
    }
}
