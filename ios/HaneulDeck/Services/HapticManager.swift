import UIKit

final class HapticManager {
    static let shared = HapticManager()

    private let lightImpact = UIImpactFeedbackGenerator(style: .light)
    private let mediumImpact = UIImpactFeedbackGenerator(style: .medium)
    private let heavyImpact = UIImpactFeedbackGenerator(style: .heavy)
    private let selectionGen = UISelectionFeedbackGenerator()
    private let noticeGen = UINotificationFeedbackGenerator()

    private init() {}

    func prepare() {
        lightImpact.prepare()
        mediumImpact.prepare()
        heavyImpact.prepare()
        selectionGen.prepare()
        noticeGen.prepare()
    }

    func pressDown() {
        mediumImpact.impactOccurred(intensity: 0.9)
        mediumImpact.prepare()
    }

    func pageSwitch() {
        lightImpact.impactOccurred(intensity: 0.65)
        lightImpact.prepare()
    }

    func sliderTick() {
        selectionGen.selectionChanged()
        selectionGen.prepare()
    }

    func ackSuccess() {
        lightImpact.impactOccurred(intensity: 0.55)
    }

    func ackError() {
        noticeGen.notificationOccurred(.warning)
    }
}
