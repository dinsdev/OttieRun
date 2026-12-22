import Metal
import UIKit

/// Renders fixed shots offscreen at the phone's native size, then saves stills and timings.
@MainActor
struct Benchmark {
    let renderer: Renderer
    let size: CGSize
    let say: (String) -> Void

    private func target(_ size: CGSize? = nil) -> MTLTexture {
        let size = size ?? self.size
        let d = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: Renderer.color, width: Int(size.width), height: Int(size.height), mipmapped: false)
        d.usage = [.renderTarget, .shaderRead]
        d.storageMode = .shared
        return renderer.device.makeTexture(descriptor: d)!
    }

    /// Draw one frame and return its GPU time.
    private func draw(_ texture: MTLTexture, time: Float) async -> Double {
        await withCheckedContinuation { next in
            let commands = renderer.queue.makeCommandBuffer()!
            renderer.encode(commands, to: texture, time: time)
            commands.addCompletedHandler { @Sendable done in
                next.resume(returning: (done.gpuEndTime - done.gpuStartTime) * 1000)
            }
            commands.commit()
        }
    }

    /// Back to back frames keep the GPU at full clock. The live view reports paced frames.
    private func milliseconds(_ texture: MTLTexture, frames: Int) async -> [Double] {
        var times: [Double] = []
        for i in 0..<frames {
            renderer.clock = Float(i) / 60
            let ms = await draw(texture, time: Float(i) / 60)
            if i >= frames / 4 { times.append(ms) }
        }
        return times.sorted()
    }

    /// Sixty frames a second without a display, to separate clock scaling from display waits.
    func paced() async {
        let texture = target()
        for (shot, coat) in [(Shot.chase, Coat.painted), (.chase, .combedM), (.face, .combedM)] {
            (renderer.shot, renderer.coat) = (shot, coat)
            let clock = ContinuousClock()
            var next = clock.now
            var windows: [String] = []
            for _ in 0..<4 {
                var times: [Double] = []
                for i in 0..<240 {
                    next += .microseconds(16_667)
                    try? await clock.sleep(until: next, tolerance: .zero)
                    renderer.clock = Float(i) / 60
                    times.append(await draw(texture, time: Float(i) / 60))
                }
                windows.append(String(format: "%.2f", times.sorted()[120]))
            }
            say("PACED \(shot.rawValue),\(coat.rawValue), median GPU ms per 4 s: \(windows.joined(separator: " "))")
        }
        say("PACED done")
    }

    /// Flat out frames straight after a long run show how much headroom is left.
    func burst(_ label: String) async {
        let t = await milliseconds(target(), frames: 240)
        say(String(format: "BURST %@, low power \(ProcessInfo.processInfo.isLowPowerModeEnabled), GPU median %.2f p95 %.2f, heat %d", label, t[t.count / 2],
                   t[t.count * 95 / 100], ProcessInfo.processInfo.thermalState.rawValue))
    }

    /// Every action in turn, at half size, for a movie.
    func reel() async throws {
        let folder = URL.documentsDirectory.appending(path: "reel")
        try? FileManager.default.removeItem(at: folder)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let texture = target()
        let shots: [String: Shot] = ["Idle": .face, "Ready": .portrait, "Tag": .portrait, "Run": .chase]
        var n = 0
        for clip in renderer.clips {
            renderer.clip = clip
            renderer.coat = .combedM
            renderer.shot = shots[clip.name] ?? .side
            let frames = clip.name == "Run" ? 120 : clip.last - clip.first + 1
            for i in stride(from: 0, to: frames, by: 2) {
                renderer.clock = Float(i) / 60
                _ = await draw(texture, time: 0)
                try save(texture, to: folder.appending(path: String(format: "%04d.jpg", n)), scale: 2)
                n += 1
            }
        }
        say("REEL done, \(n) frames")
    }

    /// Chosen frames in fixed views, to compare with the film renders.
    func frames() async throws {
        let folder = URL.documentsDirectory.appending(path: "frames")
        try? FileManager.default.removeItem(at: folder)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let texture = target()
        renderer.coat = .combedM
        let wanted: [(Shot, Int)] = [
            (.face, 60), (.portrait, 60), (.eyes, 60), (.eyes, 337), (.face, 445), (.side, 9),
            (.portrait, 337), (.side, 667), (.side, 770), (.portrait, 967), (.chase, 9), (.chase, 667),
        ]
        for (shot, frame) in wanted {
            renderer.shot = shot
            renderer.clip = renderer.clips.first { $0.first <= frame && frame <= $0.last }!
            renderer.clock = (Float(frame - renderer.clip.first) + 0.001) / 60
            _ = await draw(texture, time: 0)
            try save(texture, to: folder.appending(path: String(format: "%@ %04d.png", shot.rawValue, frame)))
        }
        say("FRAMES done")
    }

    /// The film's five stops at its own 9:16 shape, then the full screen, then timings along the run.
    func grove(timed: Bool, filmed: Bool) async throws {
        guard let world = renderer.world else { throw Problem(description: "Run export_grove_phone.py first") }
        let folder = URL.documentsDirectory.appending(path: "grove")
        try? FileManager.default.removeItem(at: folder)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        (renderer.shot, renderer.coat) = (.grove, .combedM)
        renderer.clip = renderer.clips.first { $0.name == "Run" }!
        world.fades = false
        defer { world.fades = true }
        let film = target(CGSize(width: 1080, height: 1920)), full = target()
        for (name, s) in [("Glade", 0), ("Approach", 16), ("First-arch", 28), ("Cathedral", 40), ("Daylight", 58)] as [(String, Float)] {
            renderer.hold = s
            renderer.clock = 0.15
            _ = await draw(film, time: 1)
            try save(film, to: folder.appending(path: "\(name).png"))
            _ = await draw(full, time: 1)
            try save(full, to: folder.appending(path: "\(name)-screen.png"))
        }
        renderer.hold = nil
        if filmed {
            // One whole run at 60 frames a second, however slowly it draws here.
            for i in 0..<480 {
                renderer.clock = Float(i) / 60
                _ = await draw(full, time: Float(i) / 60)
                try save(full, to: folder.appending(path: String(format: "%04d.jpg", i)), scale: 1.5)
            }
        }
        guard timed else { return say("GROVE done") }
        var times: [Double] = [], most = 0
        for i in 0..<480 {
            renderer.clock = Float(i) / 60
            times.append(await draw(full, time: Float(i) / 60))
            most = max(most, world.triangles)
        }
        times.sort()
        say(String(format: "GROVE \(renderer.device.name), GPU median %.2f p95 %.2f max %.2f ms, at most %d grove triangles",
                   times[240], times[456], times[479], most))
        say("GROVE done")
    }

    /// Stills only skips the timing, for checking the look in the simulator.
    func run(stillsOnly: Bool = false) async throws {
        let folder = URL.documentsDirectory.appending(path: "shots")
        try? FileManager.default.removeItem(at: folder)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let texture = target()
        var rows = ["shot,coat,gpu_median_ms,gpu_p95_ms"]
        say("BENCH \(renderer.device.name) \(texture.width)x\(texture.height) iOS \(UIDevice.current.systemVersion)")
        for shot in Shot.allCases where shot != .grove {
            for coat in Coat.allCases {
                (renderer.shot, renderer.coat) = (shot, coat)
                let t = await milliseconds(texture, frames: stillsOnly ? 4 : 160)
                let row = String(format: "%@,%@,%.2f,%.2f", shot.rawValue, coat.rawValue,
                                 t[t.count / 2], t[t.count * 95 / 100])
                rows.append(row)
                say("BENCH " + row)
                renderer.clock = 0
                _ = await draw(texture, time: 0)
                try save(texture, to: folder.appending(path: "\(shot.rawValue) \(coat.rawValue).png"))
            }
        }
        try rows.joined(separator: "\n").write(to: folder.appending(path: "timings.csv"), atomically: true, encoding: .utf8)
        say("BENCH heat \(ProcessInfo.processInfo.thermalState.rawValue)")
        say("BENCH done")
    }

    private func save(_ texture: MTLTexture, to url: URL, scale: CGFloat = 1) throws {
        let (w, h) = (texture.width, texture.height)
        var bytes = [UInt8](repeating: 0, count: w * h * 4)
        texture.getBytes(&bytes, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
        let info = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue
        guard let provider = CGDataProvider(data: Data(bytes) as CFData),
              let image = CGImage(width: w, height: h, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: w * 4,
                                  space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo(rawValue: info),
                                  provider: provider, decode: nil, shouldInterpolate: false, intent: .defaultIntent),
              let data = scale == 1 ? UIImage(cgImage: image).pngData() : shrunk(image, scale).jpegData(compressionQuality: 0.95)
        else { throw Problem(description: "Could not save \(url.lastPathComponent)") }
        try data.write(to: url)
    }

    private func shrunk(_ image: CGImage, _ scale: CGFloat) -> UIImage {
        let size = CGSize(width: CGFloat(image.width) / scale, height: CGFloat(image.height) / scale)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        return UIGraphicsImageRenderer(size: size, format: format).image { _ in
            UIImage(cgImage: image).draw(in: CGRect(origin: .zero, size: size))
        }
    }
}
