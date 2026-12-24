// Makes a picture four times larger on the Mac itself, with Apple's video scaler.
// swiftc -O Art/Tools/sharpen_picture.swift -o .work/sharpen && .work/sharpen in.png out.png
// macOS downloads the scaler's model the first time.
import Foundation
import VideoToolbox
import CoreImage
import CoreVideo
import ImageIO
import UniformTypeIdentifiers
let args = CommandLine.arguments
let c = CIContext(options: [.workingColorSpace: NSNull()])
let src = CIImage(contentsOf: URL(fileURLWithPath: args[1]), options: [.colorSpace: NSNull()])!
let w = Int(src.extent.width), h = Int(src.extent.height)
let factor = 4
guard let cfg = VTSuperResolutionScalerConfiguration(frameWidth: w, frameHeight: h, scaleFactor: factor, inputType: .image, usePrecomputedFlow: false, qualityPrioritization: .normal, revision: .revision1) else { print("nil config"); exit(1) }
if cfg.configurationModelStatus != .ready {
  let s = DispatchSemaphore(value: 0)
  cfg.downloadConfigurationModel { e in print("download", e as Any); s.signal() }
  while s.wait(timeout: .now() + 5) == .timedOut { print("pct", cfg.configurationModelPercentageAvailable) }
}
func buffer(_ a: [String: Any], _ w: Int, _ h: Int) -> CVPixelBuffer {
  var at = a; at[kCVPixelBufferWidthKey as String] = w; at[kCVPixelBufferHeightKey as String] = h
  var pool: CVPixelBufferPool?; CVPixelBufferPoolCreate(nil, nil, at as CFDictionary, &pool)
  var b: CVPixelBuffer?; CVPixelBufferPoolCreatePixelBuffer(nil, pool!, &b); return b!
}
let a = buffer(cfg.sourcePixelBufferAttributes, w, h), b = buffer(cfg.destinationPixelBufferAttributes, w*factor, h*factor)
c.render(src, to: a, bounds: src.extent, colorSpace: nil)
let p = VTFrameProcessor(); try p.startSession(configuration: cfg)
let t = CMTime(value: 0, timescale: 30)
let par = VTSuperResolutionScalerParameters(sourceFrame: VTFrameProcessorFrame(buffer: a, presentationTimeStamp: t)!, previousFrame: nil, previousOutputFrame: nil, opticalFlow: nil, submissionMode: .random, destinationFrame: VTFrameProcessorFrame(buffer: b, presentationTimeStamp: t)!)!
let done = DispatchSemaphore(value: 0)
p.process(parameters: par) { _, e in print("done", e as Any); done.signal() }
done.wait(); p.endSession()
let out = CIImage(cvPixelBuffer: b, options: [.colorSpace: NSNull()])
let cg = c.createCGImage(out, from: out.extent, format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)!
let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: args[2]) as CFURL, UTType.png.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(d, cg, nil); CGImageDestinationFinalize(d)
