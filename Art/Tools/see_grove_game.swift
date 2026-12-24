// Finds which leaves and faces of the grove can ever be seen, and how large they get.
//
//   swift Art/Tools/see_grove_game.swift .work/grove-game
//
// For each NAME.see (points and triangles from pack_grove_game.py) it draws the piece
// alone from every camera spot on the approach, with each face in its own color, and
// counts the pixels. Nothing else is drawn, so the result holds whatever stands before
// it. NAME.seen gets four numbers for each face: the most pixels it covers within
// 14 m, from 14 to 40 m, beyond 40 m, and in the look back before the first run.

import Foundation
import Metal
import simd

let source = """
#include <metal_stdlib>
using namespace metal;
struct Out { float4 position [[position]]; };
vertex Out see(uint id [[vertex_id]], const device packed_float3 *mesh [[buffer(0)]], constant float4x4 &view [[buffer(1)]]) {
    return { view * float4(float3(mesh[id]), 1) };
}
fragment uint mark(uint face [[primitive_id]]) { return face + 1; }
kernel void tally(texture2d<uint> seen [[texture(0)]], device atomic_uint *counts [[buffer(0)]], uint2 at [[thread_position_in_grid]]) {
    uint face = seen.read(at).r;
    if (face) atomic_fetch_add_explicit(&counts[face - 1], 1, memory_order_relaxed);
}
kernel void most(device atomic_uint *counts [[buffer(0)]], device uint *best [[buffer(1)]], constant uint &band [[buffer(2)]], uint i [[thread_position_in_grid]]) {
    uint n = atomic_exchange_explicit(&counts[i], 0, memory_order_relaxed);
    best[i * 4 + band] = max(best[i * 4 + band], n);
}
"""

let device = MTLCreateSystemDefaultDevice()!
let queue = device.makeCommandQueue()!
let library = try device.makeLibrary(source: source, options: nil)
// One iPhone 17 Pro screen height, and wide enough for a 9:16 phone.
let (wide, tall) = (1536, 2624)
let pipe = MTLRenderPipelineDescriptor()
pipe.vertexFunction = library.makeFunction(name: "see")
pipe.fragmentFunction = library.makeFunction(name: "mark")
pipe.colorAttachments[0].pixelFormat = .r32Uint
pipe.depthAttachmentPixelFormat = .depth32Float
let draw = try device.makeRenderPipelineState(descriptor: pipe)
let tally = try device.makeComputePipelineState(function: library.makeFunction(name: "tally")!)
let most = try device.makeComputePipelineState(function: library.makeFunction(name: "most")!)
func canvas(_ format: MTLPixelFormat) -> MTLTexture {
    let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: wide, height: tall, mipmapped: false)
    (d.usage, d.storageMode) = ([.renderTarget, .shaderRead], .private)
    return device.makeTexture(descriptor: d)!
}
let (color, depth) = (canvas(.r32Uint), canvas(.depth32Float))
let test = MTLDepthStencilDescriptor()
(test.depthCompareFunction, test.isDepthWriteEnabled) = (.less, true)
let nearest = device.makeDepthStencilState(descriptor: test)!

/// Blender's axes. Travel is -Y and up is +Z.
func look(from eye: SIMD3<Float>, yaw: Float, pitch: Float, degrees: Float) -> simd_float4x4 {
    let way = SIMD3<Float>(sin(yaw) * cos(pitch), -cos(yaw) * cos(pitch), sin(pitch))
    let side = simd_normalize(simd_cross(way, [0, 0, 1])), up = simd_cross(side, way)
    let turn = simd_float4x4(rows: [SIMD4(side, -simd_dot(side, eye)), SIMD4(up, -simd_dot(up, eye)),
                                    SIMD4(-way, simd_dot(way, eye)), [0, 0, 0, 1]])
    let f = 1 / tan(degrees * .pi / 360), near: Float = 0.1, far: Float = 400
    return simd_float4x4(rows: [[f * Float(tall) / Float(wide), 0, 0, 0], [0, f, 0, 0],
                                [0, 0, far / (near - far), near * far / (near - far)], [0, 0, -1, 0]]) * turn
}

struct View { let matrix: simd_float4x4, band: UInt32 }

func views(start: Float, hazard: Bool, back: Bool) -> [View] {
    var all: [View] = []
    var away: Float = 116
    while away > -17 {
        for x: Float in [-1.25, 0, 1.25] {
            for lane: Float in hazard ? [-2, 0, 2] : [0] {
                // From the trail, and as high as the camera gets while he runs on a big log.
                for up: Float in [2.89, 3.10] {
                    let eye = SIMD3<Float>(x - lane, start + away, up)
                    all.append(View(matrix: look(from: eye, yaw: 0, pitch: -5.5 * .pi / 180, degrees: 61.93), band: away < 14 ? 0 : away < 40 ? 1 : 2))
                    // The tag looks down a little more.
                    if away < 30, x == 0 { all.append(View(matrix: look(from: eye, yaw: 0, pitch: -9.5 * .pi / 180, degrees: 61.93), band: away < 14 ? 0 : 1)) }
                }
            }
        }
        away -= away > 40 ? 6 : away > 14 ? 2 : 0.7
    }
    guard back else { return all }
    // The opening swings from Ottie's face to his back. He stands at the start of a glade,
    // with this piece somewhere behind or beside him.
    for behind: Float in [-16, 0, 16, 32, 48, 64] {
        for step in 0...30 {
            let t = Float(step) / 30, s = t * t * (3 - 2 * t), side = sin(s * .pi)
            let turn = (25 + (180 - 25) * s) * .pi / 180
            let away = (4.2 + (5.3 - 4.2) * s) * (1 - 0.25 * side)
            let eye = SIMD3<Float>(-sin(turn) * away, start - behind - cos(turn) * away, 1.0 + 1.89 * s)
            let pitch = -(2 + 3.5 * s + 13 * side) * .pi / 180
            // Once around while he waits, then again as he sets off at 8 m/s and can change lanes.
            for (run, x) in [(Float(0), Float(0)), (9.6 * t, -1.25 * s), (9.6 * t, 0), (9.6 * t, 1.25 * s)] {
                all.append(View(matrix: look(from: eye + [x, -run, 0], yaw: .pi - turn, pitch: pitch, degrees: 46 + 15.93 * s), band: 3))
            }
        }
    }
    return all
}

let folder = URL(fileURLWithPath: CommandLine.arguments[1])
let files = try FileManager.default.contentsOfDirectory(at: folder, includingPropertiesForKeys: nil).filter { $0.pathExtension == "see" }
for file in files.sorted(by: { $0.path < $1.path }) {
    let data = try Data(contentsOf: file)
    let head = data.withUnsafeBytes { Array($0.bindMemory(to: UInt32.self)[0..<4]) }
    let start = data.withUnsafeBytes { $0.load(fromByteOffset: 8, as: Float.self) }
    let (points, faces, flags) = (Int(head[0]), Int(head[1]), head[3])
    let mesh = data.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress! + 16, length: points * 12)! }
    let index = data.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress! + 16 + points * 12, length: faces * 12)! }
    let counts = device.makeBuffer(length: faces * 4)!, best = device.makeBuffer(length: faces * 16)!
    memset(counts.contents(), 0, faces * 4)
    memset(best.contents(), 0, faces * 16)
    let all = views(start: start, hazard: flags & 1 != 0, back: flags & 2 != 0)
    for view in all {
        let commands = queue.makeCommandBuffer()!
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = color
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.depthAttachment.texture = depth
        pass.depthAttachment.loadAction = .clear
        let e = commands.makeRenderCommandEncoder(descriptor: pass)!
        e.setRenderPipelineState(draw)
        e.setDepthStencilState(nearest)
        e.setVertexBuffer(mesh, offset: 0, index: 0)
        var matrix = view.matrix, band = view.band
        e.setVertexBytes(&matrix, length: 64, index: 1)
        e.drawIndexedPrimitives(type: .triangle, indexCount: faces * 3, indexType: .uint32, indexBuffer: index, indexBufferOffset: 0)
        e.endEncoding()
        let c = commands.makeComputeCommandEncoder()!
        c.setComputePipelineState(tally)
        c.setTexture(color, index: 0)
        c.setBuffer(counts, offset: 0, index: 0)
        c.dispatchThreads(MTLSize(width: wide, height: tall, depth: 1), threadsPerThreadgroup: MTLSize(width: 16, height: 16, depth: 1))
        c.memoryBarrier(scope: .buffers)
        c.setComputePipelineState(most)
        c.setBuffer(best, offset: 0, index: 1)
        c.setBytes(&band, length: 4, index: 2)
        c.dispatchThreads(MTLSize(width: faces, height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: 64, height: 1, depth: 1))
        c.endEncoding()
        commands.commit()
        commands.waitUntilCompleted()
        if let error = commands.error { fatalError("\(error)") }
    }
    try Data(bytes: best.contents(), count: faces * 16).write(to: file.deletingPathExtension().appendingPathExtension("seen"))
    let rows = best.contents().bindMemory(to: UInt32.self, capacity: faces * 4)
    let shares = (0..<4).map { band in (0..<faces).reduce(0) { $0 + (rows[$1 * 4 + band] > 0 ? 1 : 0) } }
    print("\(file.lastPathComponent): \(faces) faces, \(all.count) views, seen near \(shares[0]), middle \(shares[1]), far \(shares[2]), looking back \(shares[3])")
}
