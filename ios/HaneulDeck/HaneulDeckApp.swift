import SwiftUI
import UIKit

@main
struct HaneulDeckApp: App {
    @Environment(\.scenePhase) private var scenePhase
    @StateObject private var manager = DeckConnectionManager()

    var body: some Scene {
        WindowGroup {
            MainDeckView()
                .environmentObject(manager)
                .preferredColorScheme(manager.theme == .neon || manager.currentSkyTone.isNight ? .dark : .light)
                .statusBarHidden(true)
                .onAppear {
                    UIApplication.shared.isIdleTimerDisabled = true
                    HapticManager.shared.prepare()
                    manager.start()
                }
                .onChange(of: scenePhase) { phase in
                    if phase == .active {
                        UIApplication.shared.isIdleTimerDisabled = true
                        manager.ensureConnected()
                    }
                }
        }
    }
}
