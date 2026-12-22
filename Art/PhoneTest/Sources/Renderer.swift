import Metal
import MetalKit
import simd

enum Coat: String, CaseIterable, Identifiable {
    case painted = "Paint", shells8 = "8", shells16 = "16"
    case combedS = "Comb S", combedM = "Comb M", combedL = "Comb L"
    var id: String { rawValue }
    var label: String {
        switch self {
        case .painted: "Paint only"
        case .shells8: "8 shells"
        case .shells16: "16 shells"
        case .combedS: "Combed, light"
        case .combedM: "Combed, medium"
        case .combedL: "Combed, full"
        }
    }
    var shells: Int {
        switch self {
        case .painted: 1
        case .shells8: 8
        case .shells16: 16
        case .combedS, .combedM, .combedL: 4
        }
    }
    /// Share of the exported full length hairs to draw.
    var hairs: Double {
        switch self {
        case .painted, .shells8, .shells16: 0
        case .combedS: 0.25
        case .combedM: 0.5
        case .combedL: 1
        }
    }
}

enum Shot: String, CaseIterable, Identifiable {
    case grove = "Grove"
    case chase = "Chase", side = "Side", portrait = "Front", face = "Face", eyes = "Eyes"
    var id: String { rawValue }
    /// The model is resolved for its size on screen, as it would be in the game.
    var level: String { distant ? "game" : "hero" }
    /// The two views from behind, at the height and distance of the game camera.
    var distant: Bool { self == .chase || self == .grove }
}

struct Uniforms {
    var viewProjection = matrix_identity_float4x4
    var eye = SIMD4<Float>()
    var sun = SIMD4<Float>()
    var ball = SIMD4<Float>()
    var iris = SIMD4<Float>()
    var motion = SIMD4<Float>()
    var key = SIMD4<Float>()
    var back = SIMD4<Float>()
    var glow = SIMD4<Float>()
    var high = SIMD4<Float>()
    var low = SIMD4<Float>()
    var head = SIMD4<Float>(0, 0, 0, 1)
    var gaze = SIMD4<Float>()
    var footL = SIMD4<Float>()
    var footR = SIMD4<Float>()
    var hips = SIMD4<Float>()
    var sunView = matrix_identity_float4x4
    var gloss = SIMD4<Float>(0.74, 0, 0, 0)
}

struct Clip: Decodable, Hashable, Identifiable {
    let name: String, first: Int, last: Int
    var id: String { name }
}

struct Actor: Decodable {
    let ball: [Float], iris: [Float]
    let irisRadius: Float, irisDepth: Float
    let bones: Int, targets: Int, frames: Int
    let head: Int, feet: [Int], feetAt: [[Float]], hips: Int, hipsAt: [Float]
    let gaze: [Int], blink: [[Int]]
    let clips: [Clip]
}

struct Bone {
    var real = simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), shift = SIMD3<Float>()
    func carry(_ p: [Float]) -> SIMD3<Float> { real.act(SIMD3(p[0], p[1], p[2])) + shift }
}

struct Pose {
    var bones: [Bone], shapes: [Float], travel: Float
}

struct Part {
    let vertices: MTLBuffer, indices: MTLBuffer, count: Int
    let rows: Int, skins: MTLBuffer, morphs: MTLBuffer, posed: MTLBuffer
}

struct Model {
    let fur: Part, bare: Part, eyes: Part, hairs: Part
}

struct Problem: Error, CustomStringConvertible {
    let description: String
}

@MainActor
final class Renderer {
    static let color = MTLPixelFormat.bgra8Unorm_srgb
    let device: MTLDevice
    let queue: MTLCommandQueue
    private var pipelines: [String: MTLRenderPipelineState] = [:]
    private let depth: MTLDepthStencilState
    private var models: [String: Model] = [:]
    private let strands: MTLTexture
    private let iris: MTLTexture
    private let film: MTLTexture
    private let shadow: MTLTexture
    private let actor: Actor
    private let track: [Float]
    private var posers: [String: MTLComputePipelineState] = [:]
    /// Missing until export_grove_phone.py has run.
    let world: World?

    var coat = Coat.combedM
    var shot = Shot.portrait
    var orbit: Float = 0
    var zoom: Float = 1
    var clips: [Clip] { actor.clips }
    var clip: Clip
    /// Seconds into the clip.
    var clock: Float = 0
    /// Holds the grove at one distance for a still. Ottie keeps running.
    var hold: Float?
    /// Meters along the grove. The run starts over at its end.
    var distance: Float { hold ?? (clock * World.speed).truncatingRemainder(dividingBy: world?.info.length ?? 64) }

    init() throws {
        guard let device = MTLCreateSystemDefaultDevice(),
              let queue = device.makeCommandQueue()
        else { throw Problem(description: "Metal is unavailable") }
        self.device = device
        self.queue = queue
        // Compiled at launch, so the build does not need Xcode's separate Metal toolchain.
        let source = try ["Shaders.metal", "World.metal"].map {
            try String(contentsOf: Self.asset($0, "txt"), encoding: .utf8)
        }.joined(separator: "\n")
        let library = try device.makeLibrary(source: source, options: nil)

        let passes: [(String, String, String, Bool)] = [
            ("solid", "solidVertex", "solidFragment", false),
            ("fur", "furVertex", "furFragment", true),
            ("hairs", "hairVertex", "hairFragment", false),
            ("eyes", "solidVertex", "eyeFragment", false),
            ("floor", "floorVertex", "floorFragment", false),
        ]
        for (name, vertex, fragment, coverage) in passes {
            let d = MTLRenderPipelineDescriptor()
            d.label = name
            d.vertexFunction = library.makeFunction(name: vertex)
            d.fragmentFunction = library.makeFunction(name: fragment)
            d.colorAttachments[0].pixelFormat = Self.color
            d.depthAttachmentPixelFormat = .depth32Float
            d.rasterSampleCount = 4
            d.isAlphaToCoverageEnabled = coverage
            pipelines[name] = try device.makeRenderPipelineState(descriptor: d)
        }
        let shade = MTLRenderPipelineDescriptor()
        shade.label = "shadow"
        shade.vertexFunction = library.makeFunction(name: "shadowVertex")
        shade.depthAttachmentPixelFormat = .depth32Float
        pipelines["shadow"] = try device.makeRenderPipelineState(descriptor: shade)
        let map = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: 1024, height: 1024, mipmapped: false)
        map.usage = [.renderTarget, .shaderRead]
        map.storageMode = .private
        shadow = device.makeTexture(descriptor: map)!

        let d = MTLDepthStencilDescriptor()
        d.depthCompareFunction = .lessEqual
        d.isDepthWriteEnabled = true
        depth = device.makeDepthStencilState(descriptor: d)!

        for name in ["poseVertices", "poseHairs"] {
            posers[name] = try device.makeComputePipelineState(function: library.makeFunction(name: name)!)
        }
        actor = try JSONDecoder().decode(Actor.self, from: Data(contentsOf: Self.asset("ottie", "json")))
        clip = actor.clips.first { $0.name == "Run" } ?? actor.clips[0]
        track = try Data(contentsOf: Self.asset("poses", "bin")).withUnsafeBytes { Array($0.bindMemory(to: Float.self)) }
        guard track.count == actor.frames * (actor.bones * 8 + actor.targets + 1) else {
            throw Problem(description: "poses.bin has a bad length")
        }
        iris = try MTKTextureLoader(device: device).newTexture(
            URL: Self.asset("iris", "png"),
            options: [.SRGB: true, .generateMipmaps: true, .origin: MTKTextureLoader.Origin.topLeft])
        strands = try Self.grow(device, queue, library)
        film = try Self.cube(device)
        world = try World(device, queue, library, color: Self.color)
        for level in ["hero", "game"] { models[level] = try Self.load(level, device) }
    }

    private static func asset(_ name: String, _ kind: String) throws -> URL {
        guard let url = Bundle.main.url(forResource: name, withExtension: kind)
                ?? Bundle.main.url(forResource: name, withExtension: kind, subdirectory: "assets")
        else { throw Problem(description: "Missing \(name).\(kind). Run export_ottie_phone.py.") }
        return url
    }

    private static func load(_ level: String, _ device: MTLDevice) throws -> Model {
        let data = try Data(contentsOf: asset(level, "bin"))
        let counts: [Int] = data.withUnsafeBytes { raw in
            (0..<12).map { Int(raw.load(fromByteOffset: $0 * 4, as: UInt32.self)) }
        }
        var offset = 48
        func buffer(_ bytes: Int) -> MTLBuffer {
            defer { offset += bytes }
            return data.withUnsafeBytes {
                device.makeBuffer(bytes: $0.baseAddress! + offset, length: bytes)!
            }
        }
        var parts: [Part] = []
        for i in 0..<4 {
            let rows = counts[i * 2], size = rows * (i == 3 ? 80 : 64)
            let vertices = buffer(size), indices = buffer(counts[i * 2 + 1] * 4)
            let skins = buffer(rows * 16), morphs = buffer(counts[8 + i] * 32)
            parts.append(Part(vertices: vertices, indices: indices, count: counts[i * 2 + 1], rows: rows,
                              skins: skins, morphs: morphs,
                              posed: device.makeBuffer(length: size, options: .storageModePrivate)!))
        }
        guard offset == data.count else { throw Problem(description: "\(level).bin has a bad length") }
        return Model(fur: parts[0], bare: parts[1], eyes: parts[2], hairs: parts[3])
    }

    private static func cube(_ device: MTLDevice) throws -> MTLTexture {
        let d = MTLTextureDescriptor()
        d.textureType = .type3D
        d.pixelFormat = .rgba8Unorm_srgb
        (d.width, d.height, d.depth) = (33, 33, 33)
        let texture = device.makeTexture(descriptor: d)!
        let data = try Data(contentsOf: asset("cube", "bin"))
        guard data.count == 33 * 33 * 33 * 4 else { throw Problem(description: "cube.bin has a bad length") }
        data.withUnsafeBytes {
            texture.replace(region: MTLRegionMake3D(0, 0, 0, 33, 33, 33), mipmapLevel: 0, slice: 0,
                            withBytes: $0.baseAddress!, bytesPerRow: 132, bytesPerImage: 132 * 33)
        }
        return texture
    }

    private static func grow(_ device: MTLDevice, _ queue: MTLCommandQueue, _ library: MTLLibrary) throws -> MTLTexture {
        let d = MTLTextureDescriptor()
        d.textureType = .type3D
        d.pixelFormat = .rg8Unorm
        (d.width, d.height, d.depth) = (128, 128, 128)
        d.mipmapLevelCount = 8
        d.usage = [.shaderRead, .shaderWrite]
        d.storageMode = .private
        let texture = device.makeTexture(descriptor: d)!
        let pipeline = try device.makeComputePipelineState(function: library.makeFunction(name: "growStrands")!)
        let commands = queue.makeCommandBuffer()!
        let encoder = commands.makeComputeCommandEncoder()!
        encoder.setComputePipelineState(pipeline)
        encoder.setTexture(texture, index: 0)
        encoder.dispatchThreadgroups(MTLSize(width: 16, height: 16, depth: 16),
                                     threadsPerThreadgroup: MTLSize(width: 8, height: 8, depth: 8))
        encoder.endEncoding()
        let blit = commands.makeBlitCommandEncoder()!
        blit.generateMipmaps(for: texture)
        blit.endEncoding()
        commands.commit()
        return texture
    }

    /// Blend the two nearest baked frames. Clips loop.
    private func pose(at seconds: Float) -> Pose {
        let length = clip.last - clip.first + 1
        let exact = max(0, seconds * 60)
        let whole = Int(exact), part = exact - Float(whole)
        let width = actor.bones * 8 + actor.targets + 1
        // Only Run and Idle meet their own first frame. The rest hold the last one for a moment.
        let loops = clip.name == "Run" || clip.name == "Idle"
        func start(_ i: Int) -> Int {
            let k = loops ? i % length : min(i % (length + 30), length - 1)
            return (clip.first - 1 + k) * width
        }
        let a = start(whole), b = start(whole + 1)
        let t = b >= a ? part : (loops ? part : 0)
        var bones: [Bone] = []
        for i in 0..<actor.bones {
            func read(_ o: Int) -> Bone {
                let k = o + i * 8
                return Bone(real: simd_quatf(ix: track[k], iy: track[k + 1], iz: track[k + 2], r: track[k + 3]),
                            shift: SIMD3(track[k + 4], track[k + 5], track[k + 6]))
            }
            let p = read(a), q = read(b)
            bones.append(Bone(real: simd_slerp(p.real, q.real, t), shift: simd_mix(p.shift, q.shift, SIMD3(repeating: t))))
        }
        let s = actor.bones * 8
        let shapes = (0..<actor.targets).map { track[a + s + $0] * (1 - t) + track[b + s + $0] * t }
        let step: Float = 8.0 / 60
        let from = track[a + width - 1], to = track[b + width - 1]
        let along = from + (to > from ? to - from : clip.name == "Run" ? step : 0) * t
        let laps = clip.name == "Run" ? Float(whole / length) * Float(length) * step : 0
        return Pose(bones: bones, shapes: shapes, travel: along + laps)
    }

    private func deform(_ commands: MTLCommandBuffer, _ model: Model, _ pose: Pose, hairs: Double) {
        let e = commands.makeComputeCommandEncoder()!
        // A dual quaternion per bone.
        let rows: [SIMD4<Float>] = pose.bones.flatMap { bone in
            let half = simd_quatf(real: 0, imag: bone.shift) * bone.real
            return [bone.real.vector, half.vector * 0.5]
        }
        e.setBytes(rows, length: rows.count * 16, index: 3)
        e.setBytes(pose.shapes, length: pose.shapes.count * 4, index: 4)
        func run(_ name: String, _ part: Part, _ rows: Int) {
            guard rows > 0 else { return }
            let state = posers[name]!
            e.setComputePipelineState(state)
            e.setBuffer(part.vertices, offset: 0, index: 0)
            e.setBuffer(part.skins, offset: 0, index: 1)
            e.setBuffer(part.morphs, offset: 0, index: 2)
            e.setBuffer(part.posed, offset: 0, index: 5)
            e.dispatchThreads(MTLSize(width: rows, height: 1, depth: 1),
                              threadsPerThreadgroup: MTLSize(width: state.threadExecutionWidth, height: 1, depth: 1))
        }
        for part in [model.fur, model.bare, model.eyes] { run("poseVertices", part, part.rows) }
        run("poseHairs", model.hairs, Int(Double(model.hairs.rows) * hairs))
        e.endEncoding()
    }

    private func uniforms(aspect: Float, time: Float, pose: Pose, before: Pose) -> Uniforms {
        // Position, target and vertical field of view. Chase matches the grove camera.
        let (eye, target, degrees): (SIMD3<Float>, SIMD3<Float>, Float) = switch shot {
        case .chase, .grove: ([0, 5.3, 2.89], [0, 0.0244, 2.382], 61.93)
        case .side: ([-3.6, -2.6, 0.95], [0, 0, 0.62], 36)
        case .portrait: ([1.341, -3.811, 1.05], [0.1, 0, 0.58], 36)
        case .face: ([-0.55, -2.6, 1.02], [0, 0, 0.86], 26)
        case .eyes: ([0.25, -1.9, 0.94], [0, -0.2, 0.86], 17)
        }
        let turn = shot == .grove ? 0 : orbit + (shot == .chase ? 0 : sin(time * 0.6) * 0.12)
        let spin = simd_quatf(angle: turn, axis: [0, 0, 1])
        var from = spin.act(eye - SIMD3(target.x, target.y, 0)) + SIMD3(target.x, target.y, 0)
        var aim = target
        let lane = world?.lane(at: distance) ?? 0
        if shot == .grove {
            // The camera follows 62.5% of each sidestep, as in the film scene.
            from.x -= 0.375 * lane
            aim.x -= 0.375 * lane
        }
        let fov = degrees / zoom * .pi / 180
        var u = Uniforms()
        u.viewProjection = perspective(fov, aspect, far: shot == .grove ? 320 : 40) * look(from, aim)
        u.eye = SIMD4(from, time)
        var sun = shot == .chase ? SIMD3<Float>(0.45, 0.55, 0.9) : SIMD3<Float>(-0.62, -0.95, 0.95)
        if shot == .grove, let world { sun = SIMD3(world.info.sun[0], world.info.sun[1], world.info.sun[2]) }
        u.sun = SIMD4(simd_normalize(sun), Float(coat.shells))
        u.ball = SIMD4(actor.ball[0], actor.ball[1], actor.ball[2], actor.irisRadius)
        u.iris = SIMD4(actor.iris[0], actor.irisDepth, actor.iris[1], 0)
        // Close views copy the film studio. Chase uses daylight and the grove its own light.
        if shot == .grove, let world {
            let light = world.light(x: lane, s: distance)
            let open = light.sun / SIMD3(1.545, 1.313, 0.865)
            u.key = SIMD4(open * SIMD3(1.91, 1.62, 1.07), 1)
            // The film scene has two soft lamps behind Ottie. They come in as sky light.
            u.high = SIMD4(light.sky * 1.15 + SIMD3(1.05, 0.92, 0.78), 0)
            u.low = SIMD4((light.sky + light.sun) * SIMD3(0.50, 0.34, 0.18) + SIMD3(0.80, 0.68, 0.56), 0)
            // A little rim light stays on in the shade, so Ottie never sinks into the trail.
            u.glow = SIMD4(open * SIMD3(9.0, 7.2, 4.4) + light.sky * 1.5 + SIMD3(2.4, 1.8, 1.0), 0)
        } else if shot == .chase {
            u.key = [3.0, 2.6, 2.15, 1]
            (u.high, u.low, u.glow) = ([0.86, 0.84, 0.86, 0], [0.74, 0.60, 0.48, 0], [13.0, 10.5, 8.4, 0])
        } else {
            u.key = [2.45, 2.12, 1.80, 1]
            (u.high, u.low, u.glow) = ([0.80, 0.75, 0.75, 0], [0.86, 0.75, 0.68, 0], [20.0, 16.6, 13.6, 0])
        }
        // Always from beyond Ottie, toward the camera.
        u.back = SIMD4(simd_normalize(shot == .chase ? SIMD3<Float>(-0.35, -0.85, 0.6) : SIMD3<Float>(0.2, 0.85, 0.5)), 0)
        if shot == .grove { u.back = SIMD4(simd_normalize(sun), 0) }
        // The combed hairs supply the length, so the shells under them sit lower.
        u.key.w = coat.hairs > 0 ? 0.6 : 1
        // Tips trail the body: wind from the run, and the bounce of the hips.
        let hips = pose.bones[actor.hips].carry(actor.hipsAt)
        let step = hips - before.bones[actor.hips].carry(actor.hipsAt)
        let speed = max(0, pose.travel - before.travel) * 60
        var lag = SIMD3<Float>(0, min(speed, 8) * 0.0005, 0) - step * 0.10
        lag *= min(1, 0.006 / max(simd_length(lag), 1e-6))
        u.motion = SIMD4(lag, 0.032)
        u.head = pose.bones[actor.head].real.inverse.vector
        let eyes = actor.gaze.map { pose.shapes[$0] }
        u.gaze = SIMD4((eyes[1] - eyes[0]) * 0.22, (eyes[3] - eyes[2]) * 0.15, pose.travel, speed)
        u.footL = SIMD4(pose.bones[actor.feet[0]].carry(actor.feetAt[0]) - [0, 0, actor.feetAt[0][2]], 0)
        u.footR = SIMD4(pose.bones[actor.feet[1]].carry(actor.feetAt[1]) - [0, 0, actor.feetAt[1][2]], 0)
        u.hips = SIMD4(hips, 0)
        let shut = actor.blink.map { row in
            min(1, row.enumerated().map { pose.shapes[$1] * Float($0 + 1) / 6 }.reduce(0, +) * 1.5)
        }
        (u.iris.w, u.hips.w) = (shut[0], shut[1])
        // Distant hairs are a pixel wide, so strong contrast would look wiry.
        u.gloss.x = shot.distant ? 0.92 : 0.74
        // A box two meters wide around the body, seen from the sun.
        let middle = hips + [0, 0, 0.15], from2 = middle + SIMD3(u.sun.x, u.sun.y, u.sun.z) * 2
        let box = simd_float4x4(diagonal: [1, 1, -0.25, 1])
        u.sunView = box * look(from2, middle)
        return u
    }

    /// Seconds since the first left footfall, and seconds from one step to the next.
    private var step: SIMD2<Float>? {
        guard clip.name == "Run" else { return nil }
        let frames = clip.last - clip.first + 1
        if landing == nil {
            let low = (0..<frames).map { i in
                let foot = pose(at: (Float(i) + 0.001) / 60).bones[actor.feet[0]]
                return foot.carry(actor.feetAt[0]).z - actor.feetAt[0][2]
            }
            let floor = low.min()! + 0.012
            landing = (0..<frames).first { low[$0] <= floor && low[($0 + frames - 1) % frames] > floor } ?? 0
        }
        return [clock - Float(landing!) / 60, Float(frames) / 120]
    }

    private var landing: Int?

    /// Draw one frame. The caller supplies the target and commits.
    /// The grove needs one more texture, because its glow reads the finished picture.
    func encode(_ commands: MTLCommandBuffer, to target: MTLTexture, time: Float) {
        func attachment(_ format: MTLPixelFormat) -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(
                pixelFormat: format, width: target.width, height: target.height, mipmapped: false)
            d.textureType = .type2DMultisample
            d.sampleCount = 4
            d.usage = .renderTarget
            d.storageMode = .memoryless
            return device.makeTexture(descriptor: d)!
        }
        if scratch?.0.width != target.width || scratch?.0.height != target.height {
            scratch = (attachment(Self.color), attachment(.depth32Float))
        }
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = scratch!.0
        let grove = shot == .grove ? world : nil
        pass.colorAttachments[0].resolveTexture = grove?.canvas(target) ?? target
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .multisampleResolve
        pass.colorAttachments[0].clearColor = MTLClearColor(red: 0.66, green: 0.62, blue: 0.60, alpha: 1)
        pass.depthAttachment.texture = scratch!.1
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.storeAction = .dontCare
        pass.depthAttachment.clearDepth = 1

        let model = models[shot.level]!
        let now = pose(at: clock), before = pose(at: max(0, clock - 1.0 / 60))
        deform(commands, model, now, hairs: coat.hairs)
        var u = uniforms(aspect: Float(target.width) / Float(target.height), time: time, pose: now, before: before)
        let under = MTLRenderPassDescriptor()
        under.depthAttachment.texture = shadow
        under.depthAttachment.loadAction = .clear
        under.depthAttachment.storeAction = .store
        under.depthAttachment.clearDepth = 1
        let s = commands.makeRenderCommandEncoder(descriptor: under)!
        s.setRenderPipelineState(pipelines["shadow"]!)
        s.setDepthStencilState(depth)
        s.setVertexBytes(&u, length: MemoryLayout<Uniforms>.stride, index: 1)
        for part in [model.fur, model.bare] {
            s.setVertexBuffer(part.posed, offset: 0, index: 0)
            s.drawIndexedPrimitives(type: .triangle, indexCount: part.count, indexType: .uint32,
                                    indexBuffer: part.indices, indexBufferOffset: 0)
        }
        s.endEncoding()

        let e = commands.makeRenderCommandEncoder(descriptor: pass)!
        e.setVertexTexture(shadow, index: 0)
        e.setFragmentTexture(shadow, index: 2)
        e.setDepthStencilState(depth)
        e.setFrontFacing(.counterClockwise)
        e.setVertexBytes(&u, length: MemoryLayout<Uniforms>.stride, index: 1)
        e.setFragmentBytes(&u, length: MemoryLayout<Uniforms>.stride, index: 1)
        func draw(_ name: String, _ part: Part, copies: Int = 1, share: Double = 1) {
            e.setRenderPipelineState(pipelines[name]!)
            e.setVertexBuffer(part.posed, offset: 0, index: 0)
            e.setVertexBuffer(part.vertices, offset: 0, index: 2)
            e.drawIndexedPrimitives(type: .triangle, indexCount: share < 1 ? Int(Double(part.count / 9) * share) * 9 : part.count, indexType: .uint32,
                                    indexBuffer: part.indices, indexBufferOffset: 0, instanceCount: copies)
        }
        e.setFragmentTexture(grove?.cube ?? film, index: 1)
        e.setCullMode(.back)
        draw("solid", model.bare)
        e.setFragmentTexture(iris, index: 0)
        draw("eyes", model.eyes)
        e.setFragmentTexture(strands, index: 0)
        draw("fur", model.fur, copies: coat.shells)
        e.setCullMode(.none)
        if coat.hairs > 0 { draw("hairs", model.hairs, share: coat.hairs) }
        if let grove {
            grove.draw(e, &u, s: distance, x: grove.lane(at: distance), step: step, shadow: shadow)
        } else {
            e.setRenderPipelineState(pipelines["floor"]!)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        }
        e.endEncoding()
        grove?.finish(commands, to: target, s: distance)
    }

    private var scratch: (MTLTexture, MTLTexture)?
}

private func perspective(_ fov: Float, _ aspect: Float, far: Float) -> simd_float4x4 {
    let near: Float = 0.1
    let y = 1 / tan(fov / 2), z = far / (near - far)
    return simd_float4x4(columns: ([y / aspect, 0, 0, 0], [0, y, 0, 0], [0, 0, z, -1], [0, 0, z * near, 0]))
}

private func look(_ eye: SIMD3<Float>, _ target: SIMD3<Float>) -> simd_float4x4 {
    let back = simd_normalize(eye - target)
    let right = simd_normalize(simd_cross([0, 0, 1], back))
    let up = simd_cross(back, right)
    return simd_float4x4(columns: (
        [right.x, up.x, back.x, 0], [right.y, up.y, back.y, 0], [right.z, up.z, back.z, 0],
        [-simd_dot(right, eye), -simd_dot(up, eye), -simd_dot(back, eye), 1]))
}
