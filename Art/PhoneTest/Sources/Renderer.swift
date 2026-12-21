import Metal
import MetalKit
import simd

enum Coat: String, CaseIterable, Identifiable {
    case painted = "Paint", shells8 = "8", shells16 = "16"
    case combedS = "Comb S", combedM = "Comb M", combedL = "Comb L"
    var id: String { rawValue }
    var shells: Int {
        switch self {
        case .painted: 1
        case .shells8: 8
        case .shells16: 16
        case .combedS, .combedM, .combedL: 6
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
    case chase = "Chase", portrait = "Portrait", face = "Face", eyes = "Eyes"
    var id: String { rawValue }
    /// The model is resolved for its size on screen, as it would be in the game.
    var level: String { self == .chase ? "game" : "hero" }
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
}

struct EyeShape: Decodable {
    let ball: [Float], iris: [Float]
    let irisRadius: Float, irisDepth: Float
}

struct Part {
    let vertices: MTLBuffer, indices: MTLBuffer, count: Int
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
    private let shape: EyeShape

    var coat = Coat.combedM
    var shot = Shot.portrait
    var orbit: Float = 0
    var zoom: Float = 1

    init() throws {
        guard let device = MTLCreateSystemDefaultDevice(),
              let queue = device.makeCommandQueue()
        else { throw Problem(description: "Metal is unavailable") }
        self.device = device
        self.queue = queue
        // Compiled at launch, so the build does not need Xcode's separate Metal toolchain.
        let source = try String(contentsOf: Self.asset("Shaders.metal", "txt"), encoding: .utf8)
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
        let d = MTLDepthStencilDescriptor()
        d.depthCompareFunction = .lessEqual
        d.isDepthWriteEnabled = true
        depth = device.makeDepthStencilState(descriptor: d)!

        shape = try JSONDecoder().decode(EyeShape.self, from: Data(contentsOf: Self.asset("eyes", "json")))
        iris = try MTKTextureLoader(device: device).newTexture(
            URL: Self.asset("iris", "png"),
            options: [.SRGB: true, .generateMipmaps: true, .origin: MTKTextureLoader.Origin.topLeft])
        strands = try Self.grow(device, queue, library)
        film = try Self.cube(device)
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
            (0..<8).map { Int(raw.load(fromByteOffset: $0 * 4, as: UInt32.self)) }
        }
        var offset = 32
        func buffer(_ bytes: Int) -> MTLBuffer {
            defer { offset += bytes }
            return data.withUnsafeBytes {
                device.makeBuffer(bytes: $0.baseAddress! + offset, length: bytes)!
            }
        }
        var parts: [Part] = []
        for i in 0..<4 {
            let vertices = buffer(counts[i * 2] * (i == 3 ? 80 : 64)), indices = buffer(counts[i * 2 + 1] * 4)
            parts.append(Part(vertices: vertices, indices: indices, count: counts[i * 2 + 1]))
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

    private func uniforms(aspect: Float, time: Float) -> Uniforms {
        // Position, target and vertical field of view. Chase matches the grove camera.
        let (eye, target, degrees): (SIMD3<Float>, SIMD3<Float>, Float) = switch shot {
        case .chase: ([0, 5.3, 2.89], [0, 0.0244, 2.382], 61.93)
        case .portrait: ([1.341, -3.811, 1.05], [0.1, 0, 0.58], 36)
        case .face: ([-0.55, -2.6, 1.02], [0, 0, 0.86], 26)
        case .eyes: ([0.25, -1.9, 0.94], [0, -0.2, 0.86], 17)
        }
        let turn = orbit + (shot == .chase ? 0 : sin(time * 0.6) * 0.12)
        let spin = simd_quatf(angle: turn, axis: [0, 0, 1])
        let from = spin.act(eye - SIMD3(target.x, target.y, 0)) + SIMD3(target.x, target.y, 0)
        let fov = degrees / zoom * .pi / 180
        var u = Uniforms()
        u.viewProjection = perspective(fov, aspect) * look(from, target)
        u.eye = SIMD4(from, time)
        let sun = shot == .chase ? SIMD3<Float>(0.45, 0.55, 0.9) : SIMD3<Float>(-0.62, -0.95, 0.95)
        u.sun = SIMD4(simd_normalize(sun), Float(coat.shells))
        u.ball = SIMD4(shape.ball[0], shape.ball[1], shape.ball[2], shape.irisRadius)
        u.iris = SIMD4(shape.iris[0], shape.irisDepth, shape.iris[1], 0)
        // Close views copy the film studio. Chase uses daylight.
        if shot == .chase {
            u.key = [2.5, 2.25, 1.9, 1]
            (u.high, u.low, u.glow) = ([0.62, 0.70, 0.82, 0], [0.42, 0.33, 0.24, 0], [3.0, 2.6, 2.1, 0])
        } else {
            u.key = [2.6, 2.25, 1.95, 1]
            (u.high, u.low, u.glow) = ([0.74, 0.70, 0.72, 0], [0.80, 0.70, 0.64, 0], [9.0, 7.6, 6.2, 0])
        }
        u.back = SIMD4(simd_normalize(SIMD3<Float>(0.2, 0.85, 0.5)), 0)
        // The combed hairs supply the length, so the shells under them sit lower.
        u.key.w = coat.hairs > 0 ? 0.6 : 1
        // Tips trail a soft sway, standing in for the bounce of a run.
        let sway = SIMD3<Float>(sin(time * 5.1), cos(time * 4.3), sin(time * 9.2) * 0.7) * 0.004
        u.motion = SIMD4(sway, 0.032)
        return u
    }

    /// Draw one frame. The caller supplies the target and commits.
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
        pass.colorAttachments[0].resolveTexture = target
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .multisampleResolve
        pass.colorAttachments[0].clearColor = MTLClearColor(red: 0.66, green: 0.62, blue: 0.60, alpha: 1)
        pass.depthAttachment.texture = scratch!.1
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.storeAction = .dontCare
        pass.depthAttachment.clearDepth = 1

        let model = models[shot.level]!
        var u = uniforms(aspect: Float(target.width) / Float(target.height), time: time)
        let e = commands.makeRenderCommandEncoder(descriptor: pass)!
        e.setDepthStencilState(depth)
        e.setFrontFacing(.counterClockwise)
        e.setVertexBytes(&u, length: MemoryLayout<Uniforms>.stride, index: 1)
        e.setFragmentBytes(&u, length: MemoryLayout<Uniforms>.stride, index: 1)
        func draw(_ name: String, _ part: Part, copies: Int = 1, share: Double = 1) {
            e.setRenderPipelineState(pipelines[name]!)
            e.setVertexBuffer(part.vertices, offset: 0, index: 0)
            e.drawIndexedPrimitives(type: .triangle, indexCount: share < 1 ? Int(Double(part.count / 9) * share) * 9 : part.count, indexType: .uint32,
                                    indexBuffer: part.indices, indexBufferOffset: 0, instanceCount: copies)
        }
        e.setFragmentTexture(film, index: 1)
        e.setCullMode(.back)
        draw("solid", model.bare)
        e.setFragmentTexture(iris, index: 0)
        draw("eyes", model.eyes)
        e.setFragmentTexture(strands, index: 0)
        draw("fur", model.fur, copies: coat.shells)
        e.setCullMode(.none)
        if coat.hairs > 0 { draw("hairs", model.hairs, share: coat.hairs) }
        e.setRenderPipelineState(pipelines["floor"]!)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        e.endEncoding()
    }

    private var scratch: (MTLTexture, MTLTexture)?
}

private func perspective(_ fov: Float, _ aspect: Float) -> simd_float4x4 {
    let near: Float = 0.1, far: Float = 40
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
