import Combine
import Foundation
import Network
import SwiftUI

enum ConnectionStatus: Equatable {
    case disconnected
    case connecting
    case connected(serverName: String)

    var isConnected: Bool {
        if case .connected = self { return true }
        return false
    }

    var displayText: String {
        switch self {
        case .disconnected: return "데모 모드 · PC 연결"
        case .connecting: return "연결 중..."
        case .connected(let name): return name
        }
    }
}

final class DeckConnectionManager: NSObject, ObservableObject, URLSessionWebSocketDelegate {
    @Published var status: ConnectionStatus = .disconnected
    @Published var pages: [DeckPage] = DemoPresets.pages
    @Published var gridCols: Int = 5
    @Published var gridRows: Int = 3
    @Published var telemetry = TelemetryState()
    @Published var toggleStates: [String: Bool] = [:]
    @Published var ackPulseToken: [String: Int] = [:]
    @Published var discoveredServers: [DiscoveredServer] = []
    @Published var isScanning: Bool = false
    @Published var statusBanner: String? = nil

    @Published var theme: DeckTheme = .haneul
    @Published var haneulSky: HaneulSkyMode = .auto
    @Published var currentSkyTone: SkyTone = SkyTone.named(.auto)

    @Published var savedHost: String = ""
    @Published var savedPort: Int = 8765

    private let hostKey = "haneuldeck_last_host"
    private let portKey = "haneuldeck_last_port"
    private let themeKey = "haneuldeck_theme"
    private let skyKey = "haneuldeck_sky"

    private var session: URLSession?
    private var webSocketTask: URLSessionWebSocketTask?
    private var pingTimer: Timer?
    private var skyClockTimer: Timer?
    private var reconnectWorkItem: DispatchWorkItem?
    private var reconnectAttempt: Int = 0
    private var volumeSendWorkItem: DispatchWorkItem?
    private var pendingVolume: Int?
    private var udpListener: NWListener?
    private var intentionallyDisconnected = false

    override init() {
        super.init()
        let defaults = UserDefaults.standard
        savedHost = defaults.string(forKey: hostKey) ?? ""
        let storedPort = defaults.integer(forKey: portKey)
        savedPort = storedPort > 0 ? storedPort : 8765

        if let t = defaults.string(forKey: themeKey), let parsed = DeckTheme(rawValue: t) {
            theme = parsed
        }
        if let s = defaults.string(forKey: skyKey), let parsed = HaneulSkyMode(rawValue: s) {
            haneulSky = parsed
        }
        currentSkyTone = SkyTone.named(haneulSky)

        let cfg = URLSessionConfiguration.default
        cfg.timeoutIntervalForRequest = 8
        cfg.waitsForConnectivity = false
        session = URLSession(configuration: cfg, delegate: self, delegateQueue: OperationQueue.main)
    }

    deinit {
        stopTimers()
        udpListener?.cancel()
        webSocketTask?.cancel(with: .goingAway, reason: nil)
    }

    func start() {
        startUDPListener()
        startSkyClockTimer()
        if !savedHost.isEmpty {
            connect(host: savedHost, port: savedPort)
        }
    }

    func ensureConnected() {
        refreshSkyTone()
        if !status.isConnected && !savedHost.isEmpty && !intentionallyDisconnected {
            connect(host: savedHost, port: savedPort)
        }
    }

    func refreshSkyTone() {
        let next = SkyTone.named(haneulSky)
        if next != currentSkyTone {
            withAnimation(.easeInOut(duration: 0.9)) {
                currentSkyTone = next
            }
        }
    }

    private func startSkyClockTimer() {
        skyClockTimer?.invalidate()
        skyClockTimer = Timer.scheduledTimer(withTimeInterval: 30.0, repeats: true) { [weak self] _ in
            guard let self = self, self.haneulSky == .auto else { return }
            self.refreshSkyTone()
        }
    }

    // MARK: - Pairing & Connection

    func parseAndConnect(raw: String) -> Bool {
        let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return false }

        if let url = URL(string: trimmed), let scheme = url.scheme?.lowercased(),
           (scheme == "haneuldeck" || scheme == "neondeck") {
            if let comps = URLComponents(url: url, resolvingAgainstBaseURL: false),
               let host = comps.queryItems?.first(where: { $0.name == "host" })?.value {
                let portVal = Int(comps.queryItems?.first(where: { $0.name == "port" })?.value ?? "") ?? 8765
                connect(host: host, port: portVal)
                return true
            }
        }

        if trimmed.lowercased().hasPrefix("ws://") || trimmed.lowercased().hasPrefix("http://"),
           let url = URL(string: trimmed), let host = url.host {
            connect(host: host, port: url.port ?? 8765)
            return true
        }

        let parts = trimmed.split(separator: ":")
        let host = String(parts[0]).trimmingCharacters(in: .whitespaces)
        let port = parts.count > 1 ? (Int(parts[1]) ?? 8765) : 8765
        guard !host.isEmpty else { return false }
        connect(host: host, port: port)
        return true
    }

    func connect(host: String, port: Int) {
        let cleanHost = host.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !cleanHost.isEmpty else { return }

        intentionallyDisconnected = false
        reconnectWorkItem?.cancel()
        webSocketTask?.cancel(with: .normalClosure, reason: nil)

        savedHost = cleanHost
        savedPort = port
        UserDefaults.standard.set(cleanHost, forKey: hostKey)
        UserDefaults.standard.set(port, forKey: portKey)

        guard let wsURL = URL(string: "ws://\(cleanHost):\(port)/ws") else {
            status = .disconnected
            return
        }

        status = .connecting
        let task = session?.webSocketTask(with: wsURL)
        webSocketTask = task
        task?.resume()
        listen(on: task)
        startPingTimer()
    }

    func disconnect() {
        intentionallyDisconnected = true
        reconnectWorkItem?.cancel()
        stopTimers()
        webSocketTask?.cancel(with: .goingAway, reason: nil)
        webSocketTask = nil
        status = .disconnected
    }

    private func scheduleReconnect() {
        guard !intentionallyDisconnected, !savedHost.isEmpty else { return }
        reconnectWorkItem?.cancel()
        let delay = min(15.0, pow(1.6, Double(min(reconnectAttempt, 6))))
        reconnectAttempt += 1
        let item = DispatchWorkItem { [weak self] in
            guard let self = self, !self.intentionallyDisconnected else { return }
            self.connect(host: self.savedHost, port: self.savedPort)
        }
        reconnectWorkItem = item
        DispatchQueue.main.asyncAfter(deadline: .now() + delay, execute: item)
    }

    private func startPingTimer() {
        pingTimer?.invalidate()
        pingTimer = Timer.scheduledTimer(withTimeInterval: 10.0, repeats: true) { [weak self] _ in
            self?.sendJSON(["type": "ping"])
        }
    }

    private func stopTimers() {
        pingTimer?.invalidate()
        pingTimer = nil
    }

    // MARK: - URLSessionWebSocketDelegate

    func urlSession(_ session: URLSession, webSocketTask: URLSessionWebSocketTask, didOpenWithProtocol protocol: String?) {
        reconnectAttempt = 0
        if case .disconnected = status {
            status = .connecting
        }
    }

    func urlSession(_ session: URLSession, webSocketTask: URLSessionWebSocketTask, didCloseWith closeCode: URLSessionWebSocketTask.CloseCode, reason: Data?) {
        guard webSocketTask === self.webSocketTask else { return }
        status = .disconnected
        stopTimers()
        scheduleReconnect()
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: Error?) {
        guard task === self.webSocketTask, error != nil else { return }
        status = .disconnected
        stopTimers()
        scheduleReconnect()
    }

    private func listen(on task: URLSessionWebSocketTask?) {
        guard let task = task else { return }
        task.receive { [weak self] result in
            guard let self = self, task === self.webSocketTask else { return }
            switch result {
            case .success(let message):
                if case .string(let text) = message {
                    self.handleIncomingText(text)
                }
                self.listen(on: task)
            case .failure:
                DispatchQueue.main.async {
                    self.status = .disconnected
                    self.stopTimers()
                    self.scheduleReconnect()
                }
            }
        }
    }

    private func handleIncomingText(_ text: String) {
        guard let data = text.data(using: .utf8),
              let envelope = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let type = envelope["type"] as? String else { return }

        let decoder = JSONDecoder()

        switch type {
        case "deck_sync":
            if let sync = try? decoder.decode(DeckSyncMessage.self, from: data) {
                withAnimation(.spring(response: 0.35, dampingFraction: 0.82)) {
                    status = .connected(serverName: sync.serverName ?? savedHost)
                    if let cols = sync.gridCols, cols >= 2 { gridCols = cols }
                    if let rows = sync.gridRows, rows >= 2 { gridRows = rows }
                    if let newPages = sync.pages, !newPages.isEmpty { pages = newPages }
                }
                applyThemeLocally(
                    themeRaw: sync.theme,
                    skyRaw: sync.haneulSky,
                    persist: true
                )
            }

        case "telemetry":
            if let t = try? decoder.decode(TelemetryMessage.self, from: data) {
                withAnimation(.spring(response: 0.38, dampingFraction: 0.82)) {
                    telemetry = TelemetryState(
                        cpu: t.cpu,
                        ram: t.ram,
                        volume: t.volume,
                        muted: t.muted,
                        timestamp: t.timestamp
                    )
                }
            }

        case "action_ack":
            if let ack = try? decoder.decode(ActionAckMessage.self, from: data) {
                if let active = ack.activeState {
                    toggleStates[ack.buttonId] = active
                }
                ackPulseToken[ack.buttonId, default: 0] += 1
                if ack.ok {
                    HapticManager.shared.ackSuccess()
                } else {
                    HapticManager.shared.ackError()
                    if let msg = ack.message { showBanner(msg) }
                }
            }

        case "theme_sync":
            if let sync = try? decoder.decode(ThemeSyncMessage.self, from: data) {
                applyThemeLocally(themeRaw: sync.theme, skyRaw: sync.haneulSky, persist: true)
            }

        default:
            break
        }
    }

    // MARK: - Outgoing Actions

    private func sendJSON(_ payload: [String: Any]) {
        guard let task = webSocketTask,
              let data = try? JSONSerialization.data(withJSONObject: payload),
              let text = String(data: data, encoding: .utf8) else { return }
        task.send(.string(text)) { _ in }
    }

    func triggerButton(_ button: DeckButton) {
        if status.isConnected {
            sendJSON([
                "type": "trigger_action",
                "buttonId": button.id
            ])
        } else {
            // Smooth offline demo feedback
            if button.isToggle {
                toggleStates[button.id] = !(toggleStates[button.id] ?? false)
            }
            if button.payload == "volume_mute" {
                telemetry.muted.toggle()
            } else if button.payload == "volume_down" {
                telemetry.volume = max(0, telemetry.volume - 5)
            } else if button.payload == "volume_up" {
                telemetry.volume = min(100, telemetry.volume + 5)
            }
            ackPulseToken[button.id, default: 0] += 1
        }
    }

    func setVolume(_ vol: Int) {
        let clamped = max(0, min(100, vol))
        telemetry.volume = clamped
        guard status.isConnected else { return }
        pendingVolume = clamped
        if volumeSendWorkItem == nil {
            let item = DispatchWorkItem { [weak self] in
                guard let self = self else { return }
                if let latest = self.pendingVolume {
                    self.sendJSON(["type": "set_volume", "volume": latest])
                    self.pendingVolume = nil
                }
                self.volumeSendWorkItem = nil
            }
            volumeSendWorkItem = item
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.04, execute: item)
        }
    }

    func toggleMute() {
        HapticManager.shared.pressDown()
        telemetry.muted.toggle()
        if status.isConnected {
            sendJSON(["type": "toggle_mute"])
        }
    }

    func setTheme(theme newTheme: DeckTheme, sky newSky: HaneulSkyMode? = nil) {
        let targetSky = newSky ?? haneulSky
        HapticManager.shared.pageSwitch()
        applyThemeLocally(themeRaw: newTheme.rawValue, skyRaw: targetSky.rawValue, persist: true)
        if status.isConnected {
            sendJSON([
                "type": "set_theme",
                "theme": newTheme.rawValue,
                "haneulSky": targetSky.rawValue
            ])
        }
    }

    private func applyThemeLocally(themeRaw: String?, skyRaw: String?, persist: Bool) {
        withAnimation(.easeInOut(duration: 0.45)) {
            if let t = themeRaw, let parsed = DeckTheme(rawValue: t) {
                theme = parsed
                if persist { UserDefaults.standard.set(parsed.rawValue, forKey: themeKey) }
            }
            if let s = skyRaw, let parsed = HaneulSkyMode(rawValue: s) {
                haneulSky = parsed
                if persist { UserDefaults.standard.set(parsed.rawValue, forKey: skyKey) }
            }
            currentSkyTone = SkyTone.named(haneulSky)
        }
    }

    private func showBanner(_ text: String) {
        statusBanner = text
        DispatchQueue.main.asyncAfter(deadline: .now() + 2.2) { [weak self] in
            if self?.statusBanner == text {
                self?.statusBanner = nil
            }
        }
    }

    // MARK: - UDP Discovery & LAN /24 HTTP Scan

    private func startUDPListener() {
        do {
            let params = NWParameters.udp
            params.allowLocalEndpointReuse = true
            guard let port = NWEndpoint.Port(rawValue: 8766) else { return }
            let listener = try NWListener(using: params, on: port)
            listener.newConnectionHandler = { [weak self] conn in
                conn.start(queue: .global(qos: .utility))
                conn.receiveMessage { data, _, _, _ in
                    if let data = data,
                       let server = try? JSONDecoder().decode(DiscoveredServer.self, from: data),
                       server.app == "HaneulDeck" {
                        DispatchQueue.main.async {
                            self?.addDiscovered(server)
                        }
                    }
                    conn.cancel()
                }
            }
            listener.start(queue: .global(qos: .utility))
            udpListener = listener
        } catch {
            // Router or OS may block UDP bind; HTTP scan remains available
        }
    }

    private func addDiscovered(_ server: DiscoveredServer) {
        if !discoveredServers.contains(where: { $0.id == server.id }) {
            discoveredServers.append(server)
        }
    }

    func scanLocalNetwork() {
        guard !isScanning else { return }
        isScanning = true
        guard let prefix = localIPv4Prefix() else {
            isScanning = false
            return
        }

        let probeConfig = URLSessionConfiguration.ephemeral
        probeConfig.timeoutIntervalForRequest = 0.55
        probeConfig.timeoutIntervalForResource = 0.75
        let probeSession = URLSession(configuration: probeConfig)
        let group = DispatchGroup()

        for hostOctet in 1...254 {
            let ip = "\(prefix).\(hostOctet)"
            guard let url = URL(string: "http://\(ip):8765/api/info") else { continue }
            group.enter()
            let task = probeSession.dataTask(with: url) { [weak self] data, _, _ in
                defer { group.leave() }
                guard let data = data,
                      let info = try? JSONDecoder().decode(DiscoveredServer.self, from: data),
                      info.app == "HaneulDeck" else { return }
                DispatchQueue.main.async {
                    self?.addDiscovered(info)
                }
            }
            task.resume()
        }

        group.notify(queue: .main) { [weak self] in
            self?.isScanning = false
            probeSession.invalidateAndCancel()
        }
    }

    private func localIPv4Prefix() -> String? {
        var ifaddr: UnsafeMutablePointer<ifaddrs>?
        guard getifaddrs(&ifaddr) == 0, let firstAddr = ifaddr else { return nil }
        defer { freeifaddrs(ifaddr) }

        var ptr: UnsafeMutablePointer<ifaddrs>? = firstAddr
        while let current = ptr {
            let flags = Int32(current.pointee.ifa_flags)
            let addr = current.pointee.ifa_addr
            if (flags & (IFF_UP | IFF_RUNNING | IFF_LOOPBACK)) == (IFF_UP | IFF_RUNNING),
               addr?.pointee.sa_family == UInt8(AF_INET) {
                let name = String(cString: current.pointee.ifa_name)
                if name == "en0" || name.hasPrefix("en") {
                    var hostname = [CChar](repeating: 0, count: Int(NI_MAXHOST))
                    if getnameinfo(addr, socklen_t(addr!.pointee.sa_len), &hostname, socklen_t(hostname.count), nil, 0, NI_NUMERICHOST) == 0 {
                        let ip = String(cString: hostname)
                        let parts = ip.split(separator: ".")
                        if parts.count == 4 {
                            return "\(parts[0]).\(parts[1]).\(parts[2])"
                        }
                    }
                }
            }
            ptr = current.pointee.ifa_next
        }
        return nil
    }
}
