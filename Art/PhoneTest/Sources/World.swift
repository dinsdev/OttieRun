import Metal
import MetalKit
import simd

/// The prelit grove from export_grove_phone.py, drawn past Ottie in 16 m pieces.
@MainActor
final class World {
    struct Piece: Decodable {
        let low: [Float], high: [Float]
        let vertices: Int, at: Int, solid: Int, small: Int
    }

    struct Map: Decodable {
        let size: [Int], across: Float, from: Float, along: Float
    }

    struct Info: Decodable {
        let chunks: [Piece], images: [String: [Int]]
        let sun: [Float], map: Map
        let moves: [[Float]], cross: Float, length: Float
        let beams: [[[[Float]]]]
    }

    struct Chunk {
        var low = SIMD4<Float>(), size = SIMD4<Float>(), shift = SIMD4<Float>(), map = SIMD4<Float>()
    }

    /// What the trail map says about the light on Ottie.
    struct Light {
        var sun = SIMD3<Float>(), sky = SIMD3<Float>()
    }

    static let speed: Float = 8
    let info: Info
    let cube: MTLTexture
    private let device: MTLDevice
    private let data: MTLBuffer
    private let beams: MTLBuffer, beamIndex: MTLBuffer, beamCount: Int
    private var textures: [MTLTexture] = []
    private var pipelines: [String: MTLRenderPipelineState] = [:]
    private let solid: MTLDepthStencilState, clear: MTLDepthStencilState
    private let all: [Float16], direct: [Float16]
    private var screens: [MTLTexture] = []
    private(set) var triangles = 0

    init?(_ device: MTLDevice, _ queue: MTLCommandQueue, _ library: MTLLibrary, color: MTLPixelFormat) throws {
        guard let folder = Bundle.main.url(forResource: "grove", withExtension: nil) else { return nil }
        self.device = device
        info = try JSONDecoder().decode(Info.self, from: Data(contentsOf: folder.appending(path: "world.json")))
        func bytes(_ name: String) throws -> Data { try Data(contentsOf: folder.appending(path: name + ".bin")) }
        let world = try bytes("world")
        data = world.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress!, length: world.count)! }

        let commands = queue.makeCommandBuffer()!
        let blit = commands.makeBlitCommandEncoder()!
        for name in ["earth", "relief", "soil", "moss", "bark", "felt"] {
            guard let size = info.images[name] else { throw Problem(description: "Missing \(name) in world.json") }
            let format: MTLPixelFormat = name == "earth" ? .rgba8Unorm_srgb : size[2] == 4 ? .rgba8Unorm : .r8Unorm
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: size[0], height: size[1], mipmapped: true)
            let t = device.makeTexture(descriptor: d)!
            try bytes(name).withUnsafeBytes {
                t.replace(region: MTLRegionMake2D(0, 0, size[0], size[1]), mipmapLevel: 0,
                          withBytes: $0.baseAddress!, bytesPerRow: size[0] * size[2])
            }
            blit.generateMipmaps(for: t)
            textures.append(t)
        }
        blit.endEncoding()
        let (w, h) = (info.map.size[0], info.map.size[1])
        var maps: [[Float16]] = []
        for name in ["trail-all", "trail-sun"] {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba16Float, width: w, height: h, mipmapped: false)
            let t = device.makeTexture(descriptor: d)!
            let raw = try bytes(name)
            raw.withUnsafeBytes {
                t.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0, withBytes: $0.baseAddress!, bytesPerRow: w * 8)
                maps.append(Array($0.bindMemory(to: Float16.self)))
            }
            textures.append(t)
        }
        (all, direct) = (maps[0], maps[1])

        // Ottie's shaders read their color transform from a cube, so give them the grove's.
        let d = MTLTextureDescriptor()
        d.textureType = .type3D
        d.pixelFormat = .rgba16Float
        (d.width, d.height, d.depth) = (33, 33, 33)
        d.usage = [.shaderRead, .shaderWrite]
        d.storageMode = .private
        cube = device.makeTexture(descriptor: d)!
        let compute = commands.makeComputeCommandEncoder()!
        compute.setComputePipelineState(try device.makeComputePipelineState(function: library.makeFunction(name: "groveCube")!))
        compute.setTexture(cube, index: 0)
        compute.dispatchThreads(MTLSize(width: 33, height: 33, depth: 33), threadsPerThreadgroup: MTLSize(width: 8, height: 8, depth: 1))
        compute.endEncoding()
        commands.commit()

        var rows: [Float] = [], index: [UInt32] = []
        for sheet in info.beams {
            let start = UInt32(rows.count / 4), wide = UInt32(sheet[0].count)
            rows += sheet.flatMap { $0.flatMap { $0 } }
            for i in 0..<UInt32(sheet.count - 1) {
                for j in 0..<(wide - 1) {
                    let a = start + i * wide + j
                    index += [a, a + 1, a + wide + 1, a, a + wide + 1, a + wide]
                }
            }
        }
        beams = device.makeBuffer(bytes: rows, length: rows.count * 4)!
        beamIndex = device.makeBuffer(bytes: index, length: index.count * 4)!
        beamCount = index.count

        for (name, vertex, adds) in [("world", "world", false), ("sky", "sky", false), ("beam", "beam", true),
                                     ("mote", "mote", true), ("dust", "dust", true)] {
            let p = MTLRenderPipelineDescriptor()
            p.label = name
            p.vertexFunction = library.makeFunction(name: vertex + "Vertex")
            p.fragmentFunction = library.makeFunction(name: name + "Fragment")
            p.colorAttachments[0].pixelFormat = color
            p.depthAttachmentPixelFormat = .depth32Float
            p.rasterSampleCount = 4
            if adds {
                p.colorAttachments[0].isBlendingEnabled = true
                p.colorAttachments[0].destinationRGBBlendFactor = name == "dust" ? .oneMinusSourceAlpha : .one
                if name == "dust" { p.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha }
            }
            pipelines[name] = try device.makeRenderPipelineState(descriptor: p)
        }
        for name in ["bright", "blur", "finish"] {
            let p = MTLRenderPipelineDescriptor()
            p.label = name
            p.vertexFunction = library.makeFunction(name: "screenVertex")
            p.fragmentFunction = library.makeFunction(name: name + "Fragment")
            p.colorAttachments[0].pixelFormat = color
            pipelines[name] = try device.makeRenderPipelineState(descriptor: p)
        }
        let s = MTLDepthStencilDescriptor()
        s.depthCompareFunction = .lessEqual
        s.isDepthWriteEnabled = true
        solid = device.makeDepthStencilState(descriptor: s)!
        s.isDepthWriteEnabled = false
        clear = device.makeDepthStencilState(descriptor: s)!
    }

    /// Ottie's place across the trail, as in the film's camera pass.
    func lane(at s: Float) -> Float {
        var x: Float = 0
        for move in info.moves {
            let t = min(max((s - move[0]) / info.cross, 0), 1)
            x += (move[1] - x) * t * t * (3 - 2 * t)
        }
        return x
    }

    /// Average the trail light under Ottie, so shade falls on him as he runs through it.
    func light(x: Float, s: Float) -> Light {
        let (w, h) = (info.map.size[0], info.map.size[1])
        var out = Light(), n: Float = 0
        for i in -4...4 {
            for j in -4...4 {
                let u = 0.5 + (x + Float(i) * 0.09) / info.map.across
                let v = (s + 0.35 + Float(j) * 0.10 - info.map.from) / info.map.along
                let a = min(max(Int(u * Float(w)), 0), w - 1), b = min(max(Int(v * Float(h)), 0), h - 1)
                let k = (b * w + a) * 4
                let sun = SIMD3(Float(direct[k]), Float(direct[k + 1]), Float(direct[k + 2]))
                out.sun += sun
                out.sky += SIMD3(Float(all[k]), Float(all[k + 1]), Float(all[k + 2])) - sun
                n += 1
            }
        }
        out.sun /= n; out.sky = simd_max(out.sky / n, SIMD3(repeating: 0))
        return out
    }

    /// One texture the size of the screen and two small ones for the glow.
    func canvas(_ target: MTLTexture) -> MTLTexture {
        if screens.first?.width != target.width || screens.first?.height != target.height {
            screens = [1, 4, 4].map { k in
                let d = MTLTextureDescriptor.texture2DDescriptor(
                    pixelFormat: target.pixelFormat, width: target.width / k, height: target.height / k, mipmapped: false)
                d.usage = [.renderTarget, .shaderRead]
                d.storageMode = .private
                return device.makeTexture(descriptor: d)!
            }
        }
        return screens[0]
    }

    func draw(_ e: MTLRenderCommandEncoder, _ u: inout Uniforms, s: Float, x: Float, step: SIMD2<Float>?, shadow: MTLTexture) {
        var chunk = Chunk()
        chunk.shift = [-x, s, 0, s]
        chunk.map = [info.map.across, info.map.from, info.map.along, 0]
        e.setCullMode(.none)
        e.setDepthStencilState(solid)
        e.setRenderPipelineState(pipelines["world"]!)
        e.setFragmentTextures(textures, range: 0..<8)
        e.setFragmentTexture(shadow, index: 8)
        triangles = 0
        // Near pieces first, so they hide what lies behind them.
        for piece in info.chunks.sorted(by: { $0.high[1] > $1.high[1] }) {
            let nearest = -piece.high[1] - s, farthest = -piece.low[1] - s
            guard farthest > -5.5 else { continue }
            chunk.low = [piece.low[0], piece.low[1], piece.low[2], 0]
            chunk.size = SIMD4(piece.high[0], piece.high[1], piece.high[2], 0) - chunk.low
            e.setVertexBuffer(data, offset: piece.at, index: 0)
            e.setVertexBytes(&chunk, length: MemoryLayout<Chunk>.stride, index: 2)
            e.setFragmentBytes(&chunk, length: MemoryLayout<Chunk>.stride, index: 2)
            // Fine blades thin out with distance, where they are smaller than a pixel.
            let share = min(1, max(0.12, 1 - (nearest - 14) / 45))
            let count = piece.solid + Int(Float(piece.small / 3) * share) * 3
            e.drawIndexedPrimitives(type: .triangle, indexCount: count, indexType: .uint32,
                                    indexBuffer: data, indexBufferOffset: piece.at + piece.vertices * 28)
            triangles += count / 3
        }
        var back = u.viewProjection.inverse
        e.setRenderPipelineState(pipelines["sky"]!)
        e.setVertexBytes(&back, length: 64, index: 2)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        e.setDepthStencilState(clear)
        e.setVertexBytes(&chunk, length: MemoryLayout<Chunk>.stride, index: 2)
        e.setRenderPipelineState(pipelines["beam"]!)
        e.setVertexBuffer(beams, offset: 0, index: 0)
        e.drawIndexedPrimitives(type: .triangle, indexCount: beamCount, indexType: .uint32, indexBuffer: beamIndex, indexBufferOffset: 0)
        e.setRenderPipelineState(pipelines["mote"]!)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: 70)
        if let step {
            let light = light(x: x, s: s)
            var dust = [SIMD4(light.sun + light.sky, 0), SIMD4(step.x, step.y, Self.speed, 0)]
            e.setRenderPipelineState(pipelines["dust"]!)
            e.setVertexBytes(&dust, length: 32, index: 2)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: 30)
        }
    }

    /// Off while saving stills and movies, which do not loop.
    var fades = true

    /// Glow, a gentle vignette and the fade that hides the end of the loop.
    func finish(_ commands: MTLCommandBuffer, to target: MTLTexture, s: Float) {
        func pass(_ name: String, _ to: MTLTexture, _ from: [MTLTexture], _ value: SIMD2<Float> = .zero) {
            let d = MTLRenderPassDescriptor()
            d.colorAttachments[0].texture = to
            d.colorAttachments[0].loadAction = .dontCare
            d.colorAttachments[0].storeAction = .store
            let e = commands.makeRenderCommandEncoder(descriptor: d)!
            var value = value
            e.setRenderPipelineState(pipelines[name]!)
            e.setFragmentTextures(from, range: 0..<from.count)
            e.setFragmentBytes(&value, length: 8, index: 0)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
            e.endEncoding()
        }
        pass("bright", screens[1], [screens[0]])
        for reach: Float in [1, 2.6] {
            pass("blur", screens[2], [screens[1]], [reach, 0])
            pass("blur", screens[1], [screens[2]], [0, reach])
        }
        let gone = !fades ? 0 : max(1 - s / 2.4, 1 - (info.length - s) / 2.4, 0)
        pass("finish", target, [screens[0], screens[1]], [gone * gone * (3 - 2 * gone), 0])
    }
}
