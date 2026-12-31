import SwiftUI

struct BackdropView: View {
    let theme: DeckTheme
    let skyTone: SkyTone
    let pageAccent: Color

    var body: some View {
        ZStack {
            if theme == .haneul {
                HaneulSkyBackdrop(tone: skyTone)
            } else {
                NeonCyberBackdrop(accent: pageAccent)
            }
        }
        .ignoresSafeArea()
    }
}

private struct HaneulSkyBackdrop: View {
    let tone: SkyTone

    private struct StarSpec: Identifiable {
        let id: Int
        let x: Double
        let y: Double
        let radius: Double
        let baseOpacity: Double
        let phase: Double
        let speed: Double
    }

    private static let stars: [StarSpec] = (0..<56).map { i in
        let s1 = sin(Double(i) * 12.9898) * 43758.5453
        let s2 = sin(Double(i) * 78.233) * 19341.231
        let s3 = sin(Double(i) * 39.425) * 28411.719
        let rx = s1 - floor(s1)
        let ry = s2 - floor(s2)
        let rr = s3 - floor(s3)
        return StarSpec(
            id: i,
            x: rx,
            y: pow(ry, 1.35) * 0.82,
            radius: 0.9 + pow(rr, 4.0) * 1.9,
            baseOpacity: 0.35 + rr * 0.65,
            phase: rx * 6.283,
            speed: 0.8 + ry * 1.6
        )
    }

    var body: some View {
        TimelineView(.animation(minimumInterval: 1.0 / 30.0)) { context in
            let t = context.date.timeIntervalSinceReferenceDate
            GeometryReader { geo in
                let w = geo.size.width
                let h = geo.size.height

                ZStack {
                    // 4-stop SkyTone vertical gradient (Sky.cs)
                    LinearGradient(
                        gradient: Gradient(stops: tone.verticalGradientStops),
                        startPoint: .top,
                        endPoint: .bottom
                    )

                    // Horizon radial glow centered near (0.70, 1.05)
                    RadialGradient(
                        gradient: Gradient(colors: [
                            tone.glow.opacity(tone.glowAmount * 0.85),
                            tone.glow.opacity(tone.glowAmount * 0.25),
                            .clear
                        ]),
                        center: UnitPoint(x: 0.70, y: 1.05),
                        startRadius: 10,
                        endRadius: max(w, h) * 0.72
                    )

                    // Twinkling stars when night tone is visible
                    if tone.stars > 0.04 {
                        Canvas { ctx, size in
                            for star in Self.stars {
                                let twinkle = 0.60 + 0.40 * sin(t * star.speed + star.phase)
                                let alpha = tone.stars * star.baseOpacity * twinkle
                                let rect = CGRect(
                                    x: star.x * size.width - star.radius,
                                    y: star.y * size.height - star.radius,
                                    width: star.radius * 2,
                                    height: star.radius * 2
                                )
                                ctx.fill(
                                    Path(ellipseIn: rect),
                                    with: .color(.white.opacity(alpha))
                                )
                            }
                        }
                    }

                    // Drifting soft cloud wisps (seamless horizontal drift)
                    if tone.cloudAmount > 0.05 {
                        CloudBand(
                            width: w * 0.72,
                            height: h * 0.42,
                            x: driftingX(t: t, period: 58, span: w * 1.6, offset: 0.10),
                            y: h * 0.34,
                            color: tone.cloud.opacity(tone.cloudAmount * 0.42)
                        )
                        CloudBand(
                            width: w * 0.64,
                            height: h * 0.36,
                            x: driftingX(t: t, period: 74, span: w * 1.6, offset: 0.60),
                            y: h * 0.56,
                            color: tone.cloud.opacity(tone.cloudAmount * 0.34)
                        )
                        CloudBand(
                            width: w * 0.88,
                            height: h * 0.48,
                            x: driftingX(t: t, period: 96, span: w * 1.8, offset: 0.35),
                            y: h * 0.48,
                            color: tone.cloud.opacity(tone.cloudAmount * 0.28)
                        )
                    }
                }
            }
        }
    }

    private func driftingX(t: TimeInterval, period: Double, span: Double, offset: Double) -> Double {
        let progress = (t / period + offset).truncatingRemainder(dividingBy: 1.0)
        return (progress - 0.5) * span
    }
}

private struct CloudBand: View {
    let width: CGFloat
    let height: CGFloat
    let x: CGFloat
    let y: CGFloat
    let color: Color

    var body: some View {
        Ellipse()
            .fill(color)
            .frame(width: width, height: height)
            .blur(radius: 48)
            .position(x: x, y: y)
            .allowsHitTesting(false)
    }
}

private struct NeonCyberBackdrop: View {
    let accent: Color

    var body: some View {
        TimelineView(.animation(minimumInterval: 1.0 / 30.0)) { context in
            let t = context.date.timeIntervalSinceReferenceDate
            GeometryReader { geo in
                let w = geo.size.width
                let h = geo.size.height

                ZStack {
                    Color(rgbInt: 0x070913)

                    // Breathing neon glow orbs
                    Circle()
                        .fill(accent.opacity(0.24))
                        .frame(width: w * 0.58, height: w * 0.58)
                        .blur(radius: 95)
                        .position(
                            x: w * (0.24 + 0.08 * sin(t * 0.35)),
                            y: h * (0.28 + 0.09 * cos(t * 0.28))
                        )

                    Circle()
                        .fill(Color(rgbInt: 0x9B5DE5, alpha: 0.22))
                        .frame(width: w * 0.52, height: w * 0.52)
                        .blur(radius: 90)
                        .position(
                            x: w * (0.78 + 0.07 * cos(t * 0.31)),
                            y: h * (0.76 + 0.08 * sin(t * 0.25))
                        )

                    // Subtle cyber dot matrix
                    Canvas { ctx, size in
                        let step: CGFloat = 28
                        let dotColor = Color.white.opacity(0.05)
                        var y: CGFloat = 14
                        while y < size.height {
                            var x: CGFloat = 14
                            while x < size.width {
                                ctx.fill(
                                    Path(ellipseIn: CGRect(x: x, y: y, width: 1.5, height: 1.5)),
                                    with: .color(dotColor)
                                )
                                x += step
                            }
                            y += step
                        }
                    }
                }
            }
        }
    }
}
