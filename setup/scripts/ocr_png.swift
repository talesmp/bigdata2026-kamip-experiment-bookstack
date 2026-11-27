import Foundation
import Vision
import AppKit
// usage: swift ocr_png.swift out.json in1.png [in2.png ...]
let args = CommandLine.arguments
let outPath = args[1]
var results: [[String: Any]] = []
for path in args.dropFirst(2) {
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { continue }
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = false
    try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
    var lines: [[String: Any]] = []
    for obs in (req.results ?? []) {
        if let top = obs.topCandidates(1).first {
            let b = obs.boundingBox
            lines.append(["text": top.string, "x": b.minX, "y": 1 - b.maxY, "w": b.width, "h": b.height])
        }
    }
    results.append(["file": (path as NSString).lastPathComponent, "width": cg.width, "height": cg.height, "lines": lines])
}
let data = try JSONSerialization.data(withJSONObject: results, options: [.prettyPrinted])
try data.write(to: URL(fileURLWithPath: outPath))
print("OCR done:", results.count, "images")
