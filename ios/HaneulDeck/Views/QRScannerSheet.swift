import AVFoundation
import SwiftUI

struct QRScannerSheet: View {
    @EnvironmentObject var manager: DeckConnectionManager
    @Environment(\.dismiss) private var dismiss

    @State private var manualAddress: String = ""
    @State private var errorMessage: String? = nil
    @State private var showScanner: Bool = true

    var body: some View {
        let isHaneul = manager.theme == .haneul
        let tone = manager.currentSkyTone

        ZStack {
            BackdropView(theme: manager.theme, skyTone: tone, pageAccent: Color(rgbInt: 0x00BBF9))

            ScrollView {
                VStack(spacing: 14) {
                    HStack {
                        Text("Windows 11 PC 연결")
                            .font(.system(size: 19, weight: .bold))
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

                    // Camera QR scanner card
                    HStack(spacing: 14) {
                        if showScanner {
                            QRCodeCameraView { code in
                                if manager.parseAndConnect(raw: code) {
                                    HapticManager.shared.ackSuccess()
                                    dismiss()
                                } else {
                                    errorMessage = "올바른 하늘덱 QR 코드가 아닙니다: \(code)"
                                }
                            }
                            .frame(width: 168, height: 168)
                            .clipShape(RoundedRectangle(cornerRadius: 18, style: .continuous))
                            .overlay(
                                RoundedRectangle(cornerRadius: 18, style: .continuous)
                                    .stroke(isHaneul ? tone.line : Color(rgbInt: 0x00F5D4).opacity(0.7), lineWidth: 2)
                            )
                        }

                        VStack(alignment: .leading, spacing: 10) {
                            Text("PC 화면의 QR 코드 스캔")
                                .font(.system(size: 15, weight: .bold))
                                .foregroundColor(isHaneul ? tone.ink : .white)
                            Text("Windows 11의 하늘덱 앱에서 [📱 아이폰 연결 QR]을 누르고 카메라로 비춰주세요.")
                                .font(.system(size: 12))
                                .foregroundColor(isHaneul ? tone.inkDim : Color.white.opacity(0.7))

                            if let err = errorMessage {
                                Text(err)
                                    .font(.system(size: 11.5, weight: .semibold))
                                    .foregroundColor(isHaneul ? tone.coral : Color(rgbInt: 0xFF5C5C))
                            }

                            HStack(spacing: 8) {
                                TextField("예: 192.168.0.10:8765", text: $manualAddress)
                                    .textInputAutocapitalization(.never)
                                    .disableAutocorrection(true)
                                    .keyboardType(.URL)
                                    .padding(.horizontal, 12)
                                    .padding(.vertical, 8)
                                    .background(RoundedRectangle(cornerRadius: 12).fill(isHaneul ? tone.field : Color.white.opacity(0.10)))
                                    .foregroundColor(isHaneul ? tone.ink : .white)

                                Button("연결") {
                                    if manager.parseAndConnect(raw: manualAddress) {
                                        dismiss()
                                    } else {
                                        errorMessage = "PC IP 주소를 입력해 주세요."
                                    }
                                }
                                .font(.system(size: 13, weight: .bold))
                                .foregroundColor(isHaneul ? tone.activeInk : Color(rgbInt: 0x070913))
                                .padding(.horizontal, 14)
                                .padding(.vertical, 8)
                                .background(RoundedRectangle(cornerRadius: 12).fill(isHaneul ? tone.active : Color(rgbInt: 0x00F5D4)))
                            }
                        }
                    }
                    .padding(14)
                    .background(
                        RoundedRectangle(cornerRadius: 22, style: .continuous)
                            .fill(isHaneul ? tone.glass : Color(rgbInt: 0x11172B, alpha: 0.90))
                            .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).stroke(isHaneul ? tone.line : Color.white.opacity(0.14), lineWidth: 1))
                    )

                    // Auto-discovery section
                    VStack(alignment: .leading, spacing: 8) {
                        HStack {
                            Text("같은 Wi-Fi의 PC 자동 찾기")
                                .font(.system(size: 14, weight: .bold))
                                .foregroundColor(isHaneul ? tone.ink : .white)
                            Spacer()
                            Button(action: { manager.scanLocalNetwork() }) {
                                HStack(spacing: 5) {
                                    if manager.isScanning {
                                        ProgressView().scaleEffect(0.75)
                                    } else {
                                        Image(systemName: "arrow.clockwise")
                                    }
                                    Text(manager.isScanning ? "검색 중..." : "자동 PC 찾기")
                                }
                                .font(.system(size: 12, weight: .bold))
                                .foregroundColor(isHaneul ? tone.activeInk : Color(rgbInt: 0x070913))
                                .padding(.horizontal, 12)
                                .padding(.vertical, 6)
                                .background(Capsule().fill(isHaneul ? tone.active : Color(rgbInt: 0x00BBF9)))
                            }
                            .buttonStyle(.plain)
                            .disabled(manager.isScanning)
                        }

                        if manager.discoveredServers.isEmpty {
                            Text("감지된 PC가 없습니다. 위 버튼을 누르거나 IP 주소를 직접 입력하세요.")
                                .font(.system(size: 12))
                                .foregroundColor(isHaneul ? tone.inkDim : Color.white.opacity(0.6))
                                .padding(.vertical, 6)
                        } else {
                            ForEach(manager.discoveredServers) { server in
                                Button(action: {
                                    manager.connect(host: server.ip, port: server.port)
                                    dismiss()
                                }) {
                                    HStack {
                                        Image(systemName: "desktopcomputer")
                                            .foregroundColor(isHaneul ? tone.busy : Color(rgbInt: 0x00F5D4))
                                        VStack(alignment: .leading, spacing: 1) {
                                            Text(server.name)
                                                .font(.system(size: 13.5, weight: .bold))
                                                .foregroundColor(isHaneul ? tone.ink : .white)
                                            Text("\(server.ip):\(server.port)")
                                                .font(.system(size: 11))
                                                .foregroundColor(isHaneul ? tone.inkDim : Color.white.opacity(0.65))
                                        }
                                        Spacer()
                                        Text("연결")
                                            .font(.system(size: 12, weight: .bold))
                                            .foregroundColor(isHaneul ? tone.activeInk : Color(rgbInt: 0x070913))
                                            .padding(.horizontal, 12)
                                            .padding(.vertical, 5)
                                            .background(Capsule().fill(isHaneul ? tone.active : Color(rgbInt: 0x00F5D4)))
                                    }
                                    .padding(10)
                                    .background(RoundedRectangle(cornerRadius: 14).fill(isHaneul ? tone.field : Color.white.opacity(0.08)))
                                }
                                .buttonStyle(.plain)
                            }
                        }
                    }
                    .padding(14)
                    .background(
                        RoundedRectangle(cornerRadius: 22, style: .continuous)
                            .fill(isHaneul ? tone.glass : Color(rgbInt: 0x11172B, alpha: 0.90))
                            .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).stroke(isHaneul ? tone.line : Color.white.opacity(0.14), lineWidth: 1))
                    )
                }
                .padding(18)
            }
        }
        .onAppear {
            if !manager.savedHost.isEmpty {
                manualAddress = "\(manager.savedHost):\(manager.savedPort)"
            }
            manager.scanLocalNetwork()
        }
        .onDisappear {
            showScanner = false
        }
    }
}

private struct QRCodeCameraView: UIViewControllerRepresentable {
    let onDetect: (String) -> Void

    func makeUIViewController(context: Context) -> QRScannerController {
        let controller = QRScannerController()
        controller.onDetect = onDetect
        return controller
    }

    func updateUIViewController(_ uiViewController: QRScannerController, context: Context) {}
}

private final class QRScannerController: UIViewController, AVCaptureMetadataOutputObjectsDelegate {
    var onDetect: ((String) -> Void)?
    private var captureSession: AVCaptureSession?
    private var previewLayer: AVCaptureVideoPreviewLayer?
    private var didEmit = false

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = UIColor(red: 0.05, green: 0.08, blue: 0.16, alpha: 1.0)
        checkPermissionAndStart()
    }

    private func checkPermissionAndStart() {
        switch AVCaptureDevice.authorizationStatus(for: .video) {
        case .authorized:
            setupCamera()
        case .notDetermined:
            AVCaptureDevice.requestAccess(for: .video) { [weak self] granted in
                DispatchQueue.main.async {
                    if granted {
                        self?.setupCamera()
                    } else {
                        self?.showFallbackLabel("카메라 권한을 허용하거나\nIP를 직접 입력하세요")
                    }
                }
            }
        default:
            showFallbackLabel("설정에서 카메라 권한을\n허용해 주세요")
        }
    }

    private func showFallbackLabel(_ text: String) {
        let label = UILabel()
        label.text = text
        label.textColor = .white
        label.font = .systemFont(ofSize: 12, weight: .medium)
        label.textAlignment = .center
        label.numberOfLines = 0
        label.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(label)
        NSLayoutConstraint.activate([
            label.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            label.centerYAnchor.constraint(equalTo: view.centerYAnchor),
            label.leadingAnchor.constraint(greaterThanOrEqualTo: view.leadingAnchor, constant: 10),
            label.trailingAnchor.constraint(lessThanOrEqualTo: view.trailingAnchor, constant: -10)
        ])
    }

    private func setupCamera() {
        let session = AVCaptureSession()
        guard let device = AVCaptureDevice.default(for: .video),
              let input = try? AVCaptureDeviceInput(device: device),
              session.canAddInput(input) else {
            showFallbackLabel("카메라를 사용할 수\n없습니다")
            return
        }
        session.addInput(input)

        let output = AVCaptureMetadataOutput()
        if session.canAddOutput(output) {
            session.addOutput(output)
            output.setMetadataObjectsDelegate(self, queue: DispatchQueue.main)
            output.metadataObjectTypes = [.qr]
        }

        let preview = AVCaptureVideoPreviewLayer(session: session)
        preview.frame = view.bounds
        preview.videoGravity = .resizeAspectFill
        view.layer.addSublayer(preview)
        previewLayer = preview
        captureSession = session

        DispatchQueue.global(qos: .userInitiated).async {
            session.startRunning()
        }
    }

    override func viewDidLayoutSubviews() {
        super.viewDidLayoutSubviews()
        previewLayer?.frame = view.bounds
    }

    override func viewWillDisappear(_ animated: Bool) {
        super.viewWillDisappear(animated)
        if let session = captureSession, session.isRunning {
            DispatchQueue.global(qos: .utility).async {
                session.stopRunning()
            }
        }
    }

    func metadataOutput(_ output: AVCaptureMetadataOutput, didOutput metadataObjects: [AVMetadataObject], from connection: AVCaptureConnection) {
        guard !didEmit,
              let obj = metadataObjects.first as? AVMetadataMachineReadableCodeObject,
              obj.type == .qr,
              let value = obj.stringValue else { return }
        didEmit = true
        captureSession?.stopRunning()
        onDetect?(value)
    }
}
