import MetalKit
import SwiftUI

func say(_ line: String) {
    print(line)
    fflush(stdout)
}

@MainActor @Observable
final class Stage: NSObject, MTKViewDelegate {
    let renderer: Renderer
    var coat = Coat.combedM { didSet { renderer.coat = coat; reset() } }
    var shot = Shot.portrait { didSet { renderer.shot = shot; renderer.orbit = 0; renderer.zoom = 1; reset() } }
    var clip: Clip { didSet { renderer.clip = clip; begun = CACurrentMediaTime(); reset() } }
    var reading = "Measuring"
    @ObservationIgnored private var begun = CACurrentMediaTime()
    @ObservationIgnored var soak: Double?
    @ObservationIgnored private var paused = false
    @ObservationIgnored private var intervals: [Double] = []
    @ObservationIgnored private var gpu: [Double] = []
    @ObservationIgnored private var last = 0.0
    @ObservationIgnored private var skip = 20
    @ObservationIgnored private var unseen = 0
    @ObservationIgnored private let started = CACurrentMediaTime()
    @ObservationIgnored private var minute = 0

    init(_ renderer: Renderer) {
        self.renderer = renderer
        clip = renderer.clip
        if renderer.world != nil { shot = .grove; renderer.shot = .grove }
    }

    var shots: [Shot] { Shot.allCases.filter { $0 != .grove || renderer.world != nil } }

    private func reset() {
        intervals = []; gpu = []; skip = 20; unseen = 0; last = 0
    }

    func mtkView(_ view: MTKView, drawableSizeWillChange size: CGSize) {}

    func draw(in view: MTKView) {
        guard !paused, let drawable = view.currentDrawable, let commands = renderer.queue.makeCommandBuffer() else { return }
        let now = CACurrentMediaTime()
        renderer.clock = Float(now - begun)
        renderer.encode(commands, to: drawable.texture, time: Float(now - started))
        #if targetEnvironment(simulator)
        presented(now)  // The simulator cannot report when a frame reached the screen.
        #else
        drawable.addPresentedHandler { @Sendable [weak self] shown in
            let time = shown.presentedTime
            Task { @MainActor in self?.presented(time) }
        }
        #endif
        commands.addCompletedHandler { @Sendable [weak self] done in
            let ms = (done.gpuEndTime - done.gpuStartTime) * 1000
            Task { @MainActor in self?.gpu.append(ms) }
        }
        commands.present(drawable)
        commands.commit()
    }

    private func presented(_ time: Double) {
        // A frame that never reached the screen reports zero. Its gap belongs to the next one shown.
        guard time > 0 else { unseen += 1; return }
        defer { last = time }
        if skip > 0 { skip -= 1; gpu = []; unseen = 0; return }
        guard last > 0 else { return }
        intervals.append((time - last) * 1000)
        let window = soak == nil ? 120 : 1800
        guard intervals.count >= window, !gpu.isEmpty else { return }
        let i = intervals.sorted(), g = gpu.sorted()
        let late = i.filter { $0 > 20 }.count
        let fps = 1000 * Double(i.count) / i.reduce(0, +)
        reading = String(format: "%.0f fps   GPU %.1f ms   late %d/%d", fps, g[g.count / 2], late, i.count)
        if let soak {
            minute += 1
            say(String(format: "SOAK %.1f min, %.1f fps shown, frame median %.2f p95 %.2f longest %.0f, late %d of %d, never shown %d, GPU median %.2f p95 %.2f, heat %d, %@ %@",
                       (CACurrentMediaTime() - started) / 60, fps, i[i.count / 2], i[i.count * 95 / 100], i[i.count - 1],
                       late, i.count, unseen,
                       g[g.count / 2], g[g.count * 95 / 100], ProcessInfo.processInfo.thermalState.rawValue,
                       shot.rawValue, coat.rawValue))
            if CACurrentMediaTime() - started > soak * 60 {
                self.soak = nil
                paused = true
                Task {
                    let size = CGSize(width: 1206, height: 2622)
                    await Benchmark(renderer: renderer, size: size, say: say).burst("after the run")
                    say("SOAK done")
                    paused = false
                }
            }
        }
        intervals = []; gpu = []; unseen = 0
    }
}

struct Canvas: UIViewRepresentable {
    let stage: Stage
    func makeUIView(context: Context) -> MTKView {
        let view = MTKView(frame: .zero, device: stage.renderer.device)
        view.colorPixelFormat = Renderer.color
        view.framebufferOnly = true
        view.preferredFramesPerSecond = 60
        view.delegate = stage
        return view
    }
    func updateUIView(_ view: MTKView, context: Context) {}
}

struct StageView: View {
    @Bindable var stage: Stage
    @State private var start: Float = 0
    @State private var pinch: Float = 1
    @State private var controls = !ProcessInfo.processInfo.arguments.contains("clean")

    var body: some View {
        Canvas(stage: stage)
            .ignoresSafeArea()
            .gesture(DragGesture()
                .onChanged { stage.renderer.orbit = start - Float($0.translation.width) / 120 }
                .onEnded { _ in start = stage.renderer.orbit })
            .simultaneousGesture(MagnifyGesture()
                .onChanged { stage.renderer.zoom = min(4, max(0.6, pinch * Float($0.magnification))) }
                .onEnded { _ in pinch = stage.renderer.zoom })
            .onTapGesture { withAnimation(.snappy) { controls.toggle() } }
            .overlay(alignment: .top) {
                // The space above him is empty in every view.
                if controls {
                    VStack(spacing: 10) {
                        Text(stage.reading).font(.footnote.monospacedDigit())
                        HStack {
                            Picker("Action", selection: $stage.clip) {
                                ForEach(stage.renderer.clips) { Text($0.name).tag($0) }
                            }
                            Spacer()
                            Picker("Coat", selection: $stage.coat) {
                                ForEach(Coat.allCases) { Text($0.label).tag($0) }
                            }
                        }
                        .pickerStyle(.menu)
                        Picker("Camera", selection: $stage.shot) {
                            ForEach(stage.shots) { Text($0.rawValue).tag($0) }
                        }
                        .pickerStyle(.segmented)
                    }
                    .padding()
                    .background(.regularMaterial, in: .rect(cornerRadius: 20))
                    .padding(.horizontal)
                    .transition(.opacity)
                }
            }
            .accessibilityAction(named: "Show or hide controls") { controls.toggle() }
            .onChange(of: stage.shot) { start = 0; pinch = 1 }
    }
}

@main
struct OttiePhoneApp: App {
    @State private var stage: Stage?
    @State private var message = "Loading Ottie"
    private let arguments = ProcessInfo.processInfo.arguments

    var body: some Scene {
        WindowGroup {
            Group {
                if let stage { StageView(stage: stage) } else { Text(message).padding() }
            }
            .task { await begin() }
        }
    }

    private func begin() async {
        UIApplication.shared.isIdleTimerDisabled = true
        do {
            let renderer = try Renderer()
            if arguments.contains("bench") || arguments.contains("stills") {
                message = "Measuring. Keep the phone unlocked."
                let screen = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first?.screen
                let size = screen?.nativeBounds.size ?? CGSize(width: 1206, height: 2622)
                try await Benchmark(renderer: renderer, size: size, say: say).run(stillsOnly: arguments.contains("stills"))
                message = "Finished"
            }
            if arguments.contains("grove") {
                message = "Drawing the grove"
                try await Benchmark(renderer: renderer, size: CGSize(width: 1206, height: 2622), say: say).grove(
                    timed: arguments.contains("timed"), filmed: arguments.contains("filmed"))
                message = "Finished"
            }
            if arguments.contains("frames") {
                message = "Drawing the comparison frames"
                try await Benchmark(renderer: renderer, size: CGSize(width: 1206, height: 2622), say: say).frames()
                message = "Finished"
            }
            if arguments.contains("reel") {
                message = "Drawing the reel"
                try await Benchmark(renderer: renderer, size: CGSize(width: 1206, height: 2622), say: say).reel()
                message = "Finished"
            }
            if arguments.contains("paced") {
                message = "Measuring at 60 frames a second"
                await Benchmark(renderer: renderer, size: CGSize(width: 1206, height: 2622), say: say).paced()
            }
            if arguments.contains("soak") {
                (renderer.shot, renderer.coat) = (.chase, .combedM)
                await Benchmark(renderer: renderer, size: CGSize(width: 1206, height: 2622), say: say).burst("before the run")
            }
            let stage = Stage(renderer)
            if let i = arguments.firstIndex(of: "soak"), let minutes = Double(arguments[i + 1]) {
                stage.soak = minutes
                stage.shot = Shot(rawValue: arguments[i + 2]) ?? .chase
                stage.coat = Coat(rawValue: arguments[i + 3]) ?? .combedM
                if arguments.count > i + 4, let clip = renderer.clips.first(where: { $0.name == arguments[i + 4] }) {
                    stage.clip = clip
                }
            }
            self.stage = stage
        } catch {
            message = "\(error)"
            say("FAILED \(error)")
        }
    }
}
