// Image feature prints from Apple's Vision framework (on device, no network, no language model).
// Reads image paths from standard input; writes one raw little-endian float32 vector per image to standard output, in the same order.
// Build: swiftc -O impronte_immagini.swift -o <program>      Run: <program> < list_of_paths.txt > prints.f32
import Foundation
import Vision
import ImageIO

while let path = readLine() {
    autoreleasepool {
        guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil), let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { fatalError("unreadable: \(path)") }
        let r = VNGenerateImageFeaturePrintRequest()
        r.revision = VNGenerateImageFeaturePrintRequestRevision2
        r.imageCropAndScaleOption = .scaleFill
        try! VNImageRequestHandler(cgImage: img, options: [:]).perform([r])
        guard let o = r.results?.first, o.elementType == .float else { fatalError("no feature print: \(path)") }
        FileHandle.standardOutput.write(o.data)
    }
}
