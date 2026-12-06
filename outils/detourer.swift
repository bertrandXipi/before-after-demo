// Détourage par reconnaissance du sujet (Vision, macOS 14+) : comme « Copier le sujet » dans Photos.
// Usage : detourer <entrée.jpg> <sortie.png>   — PNG transparent recadré sur le sujet.
import Foundation
import Vision
import CoreImage
import AppKit

let args = CommandLine.arguments
guard args.count == 3, let src = CIImage(contentsOf: URL(fileURLWithPath: args[1])) else { print("usage: detourer in.jpg out.png"); exit(1) }
let req = VNGenerateForegroundInstanceMaskRequest()
let handler = VNImageRequestHandler(ciImage: src)
do { try handler.perform([req]) } catch { print("échec Vision: \(error)"); exit(2) }
guard let res = req.results?.first else { print("aucun sujet"); exit(3) }
do {
  let buf = try res.generateMaskedImage(ofInstances: res.allInstances, from: handler, croppedToInstancesExtent: true)
  let ci = CIImage(cvPixelBuffer: buf)
  let ctx = CIContext()
  guard let cg = ctx.createCGImage(ci, from: ci.extent) else { exit(4) }
  let rep = NSBitmapImageRep(cgImage: cg)
  guard let data = rep.representation(using: .png, properties: [:]) else { exit(5) }
  try data.write(to: URL(fileURLWithPath: args[2]))
  print("ok \(Int(ci.extent.width))x\(Int(ci.extent.height))")
} catch { print("échec masque: \(error)"); exit(6) }
