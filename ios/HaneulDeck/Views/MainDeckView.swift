import SwiftUI

struct MainDeckView: View {
    @EnvironmentObject var manager: DeckConnectionManager
    @State private var currentPageIndex: Int = 0
    @State private var showConnectSheet: Bool = false
    @State private var showThemeSheet: Bool = false
    @Namespace private var pillNamespace

    private var currentAccent: Color {
        guard manager.pages.indices.contains(currentPageIndex) else {
            return Color(rgbInt: 0x00F5D4)
        }
        return manager.pages[currentPageIndex].accent
    }

    var body: some View {
        ZStack {
            BackdropView(
                theme: manager.theme,
                skyTone: manager.currentSkyTone,
                pageAccent: currentAccent
            )

            VStack(spacing: 8) {
                TelemetryHeaderView(
                    pageAccent: currentAccent,
                    onOpenConnect: { showConnectSheet = true },
                    onOpenTheme: { showThemeSheet = true }
                )

                // Swipeable multi-page deck matrix
                TabView(selection: $currentPageIndex) {
                    ForEach(Array(manager.pages.enumerated()), id: \.element.id) { idx, page in
                        pageGrid(page: page)
                            .tag(idx)
                    }
                }
                .tabViewStyle(.page(indexDisplayMode: .never))
                .onChange(of: currentPageIndex) { _ in
                    HapticManager.shared.pageSwitch()
                }

                // Bottom floating PillBar (authentic Look.cs sliding capsule!)
                pillBar
            }
            .padding(.horizontal, 14)
            .padding(.vertical, 8)

            // Transient error/status toast
            if let msg = manager.statusBanner {
                VStack {
                    Spacer()
                    Text(msg)
                        .font(.system(size: 12.5, weight: .bold))
                        .foregroundColor(.white)
                        .padding(.horizontal, 16)
                        .padding(.vertical, 8)
                        .background(Capsule().fill(Color.black.opacity(0.75)))
                        .padding(.bottom, 54)
                }
                .transition(.move(edge: .bottom).combined(with: .opacity))
            }
        }
        .sheet(isPresented: $showConnectSheet) {
            QRScannerSheet()
                .environmentObject(manager)
        }
        .sheet(isPresented: $showThemeSheet) {
            ThemePickerSheet()
                .environmentObject(manager)
        }
        .onChange(of: manager.pages.count) { count in
            if currentPageIndex >= count && count > 0 {
                currentPageIndex = count - 1
            }
        }
    }

    private func pageGrid(page: DeckPage) -> some View {
        let cols = max(2, manager.gridCols)
        let rows = max(2, manager.gridRows)
        let slotMap: [Int: DeckButton] = Dictionary(
            uniqueKeysWithValues: page.buttons.map { ($0.slot, $0) }
        )

        return GeometryReader { geo in
            let spacing: CGFloat = 9
            let totalH = geo.size.height
            let totalW = geo.size.width
            let cellW = max(40, (totalW - spacing * CGFloat(cols - 1)) / CGFloat(cols))
            let cellH = max(40, (totalH - spacing * CGFloat(rows - 1)) / CGFloat(rows))

            VStack(spacing: spacing) {
                ForEach(0..<rows, id: \.self) { r in
                    HStack(spacing: spacing) {
                        ForEach(0..<cols, id: \.self) { c in
                            let slot = r * cols + c
                            if let btn = slotMap[slot] {
                                DeckKeyButtonView(
                                    button: btn,
                                    theme: manager.theme,
                                    skyTone: manager.currentSkyTone,
                                    isActive: manager.toggleStates[btn.id] ?? false,
                                    ackToken: manager.ackPulseToken[btn.id] ?? 0,
                                    onTap: { manager.triggerButton(btn) }
                                )
                                .frame(width: cellW, height: cellH)
                            } else {
                                emptySlotPlaceholder
                                    .frame(width: cellW, height: cellH)
                            }
                        }
                    }
                }
            }
        }
        .padding(.vertical, 2)
    }

    private var emptySlotPlaceholder: some View {
        RoundedRectangle(cornerRadius: manager.theme == .haneul ? 22 : 18, style: .continuous)
            .strokeBorder(
                manager.theme == .haneul ? manager.currentSkyTone.line.opacity(0.45) : Color.white.opacity(0.08),
                style: StrokeStyle(lineWidth: 1, dash: [5, 5])
            )
    }

    private var pillBar: some View {
        let isHaneul = manager.theme == .haneul
        let tone = manager.currentSkyTone

        return HStack(spacing: 4) {
            ForEach(Array(manager.pages.enumerated()), id: \.element.id) { idx, page in
                let selected = idx == currentPageIndex
                Button(action: {
                    withAnimation(.spring(response: 0.34, dampingFraction: 0.72)) {
                        currentPageIndex = idx
                    }
                }) {
                    HStack(spacing: 6) {
                        Image(systemName: page.safeIcon)
                            .font(.system(size: 12, weight: .semibold))
                        Text(page.title)
                            .font(.system(size: 12, weight: selected ? .bold : .medium))
                            .lineLimit(1)
                    }
                    .foregroundColor(
                        isHaneul
                            ? (selected ? tone.activeInk : tone.ink)
                            : (selected ? Color(rgbInt: 0x070913) : Color.white.opacity(0.78))
                    )
                    .padding(.horizontal, 14)
                    .padding(.vertical, 7)
                    .background(
                        ZStack {
                            if selected {
                                Capsule(style: .continuous)
                                    .fill(isHaneul ? tone.active : page.accent)
                                    .matchedGeometryEffect(id: "active_page_pill", in: pillNamespace)
                                    .shadow(
                                        color: isHaneul ? Color.black.opacity(0.18) : page.accent.opacity(0.65),
                                        radius: isHaneul ? 4 : 10
                                    )
                            }
                        }
                    )
                }
                .buttonStyle(.plain)
            }
        }
        .padding(4)
        .background(
            Capsule(style: .continuous)
                .fill(.ultraThinMaterial)
                .overlay(
                    Capsule(style: .continuous)
                        .fill(isHaneul ? tone.bar : Color(rgbInt: 0x0E1428, alpha: 0.85))
                )
                .overlay(
                    Capsule(style: .continuous)
                        .stroke(isHaneul ? tone.line : Color.white.opacity(0.14), lineWidth: 1)
                )
        )
    }
}
