import Metal
import UIKit

/// Renders fixed shots offscreen at the phone's native size, then saves stills and timings.
@MainActor
struct Benchmark {
    let renderer: Renderer
    let size: CGSize
    let say: (String) -> Void

    private func target() -> MTLTexture {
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

    /// Stills only skips the timing, for checking the look in the simulator.
    func run(stillsOnly: Bool = false) async throws {
        let folder = URL.documentsDirectory.appending(path: "shots")
        try? FileManager.default.removeItem(at: folder)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let texture = target()
        var rows = ["shot,coat,gpu_median_ms,gpu_p95_ms"]
        say("BENCH \(renderer.device.name) \(texture.width)x\(texture.height) iOS \(UIDevice.current.systemVersion)")
        for shot in Shot.allCases {
            for coat in Coat.allCases {
                (renderer.shot, renderer.coat) = (shot, coat)
                let t = await milliseconds(texture, frames: stillsOnly ? 4 : 160)
                let row = String(format: "%@,%@,%.2f,%.2f", shot.rawValue, coat.rawValue,
                                 t[t.count / 2], t[t.count * 95 / 100])
                rows.append(row)
                say("BENCH " + row)
                _ = await draw(texture, time: 0)
                try save(texture, to: folder.appending(path: "\(shot.rawValue) \(coat.rawValue).png"))
            }
        }
        try rows.joined(separator: "\n").write(to: folder.appending(path: "timings.csv"), atomically: true, encoding: .utf8)
        say("BENCH heat \(ProcessInfo.processInfo.thermalState.rawValue)")
        say("BENCH done")
    }

    private func save(_ texture: MTLTexture, to url: URL) throws {
        let (w, h) = (texture.width, texture.height)
        var bytes = [UInt8](repeating: 0, count: w * h * 4)
        texture.getBytes(&bytes, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
        let info = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue
        guard let provider = CGDataProvider(data: Data(bytes) as CFData),
              let image = CGImage(width: w, height: h, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: w * 4,
                                  space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo(rawValue: info),
                                  provider: provider, decode: nil, shouldInterpolate: false, intent: .defaultIntent),
              let png = UIImage(cgImage: image).pngData()
        else { throw Problem(description: "Could not save \(url.lastPathComponent)") }
        try png.write(to: url)
    }
}
