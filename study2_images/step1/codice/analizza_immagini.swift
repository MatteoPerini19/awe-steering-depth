// Local image analysis with Apple's Vision framework (no network, no language model).
// For every image path read from standard input, prints one JSON line with: text found (string, confidence, box),
// faces, people, hands, cats and dogs, and the scene labels with confidence above 0.10.
// Boxes are [x, y, width, height] as fractions of the image, origin at the top left.
// Build: swiftc -O analizza_immagini.swift -o <program>      Run: <program> < list_of_paths.txt > out.jsonl
import Foundation
import Vision
import ImageIO

func box(_ b: CGRect) -> [Double] {
    [b.minX, 1 - b.maxY, b.width, b.height].map { (Double($0) * 10000).rounded() / 10000 }
}
func conf(_ c: Float) -> Double { (Double(c) * 1000).rounded() / 1000 }

while let path = readLine() {
    autoreleasepool {
        var out: [String: Any] = ["path": path]
        let url = URL(fileURLWithPath: path) as CFURL
        guard let src = CGImageSourceCreateWithURL(url, nil), let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
            out["error"] = "unreadable"
            print(String(data: try! JSONSerialization.data(withJSONObject: out), encoding: .utf8)!); return
        }
        out["size"] = [img.width, img.height]
        let text = VNRecognizeTextRequest(); text.recognitionLevel = .accurate; text.usesLanguageCorrection = false; text.minimumTextHeight = 0.0
        let faces = VNDetectFaceRectanglesRequest()
        let people = VNDetectHumanRectanglesRequest(); people.upperBodyOnly = false
        let animals = VNRecognizeAnimalsRequest()
        let hands = VNDetectHumanHandPoseRequest()
        let scene = VNClassifyImageRequest()
        let h = VNImageRequestHandler(cgImage: img, options: [:])
        do { try h.perform([text, faces, people, animals, hands, scene]) } catch { out["error"] = "\(error)" }
        out["text"] = (text.results ?? []).compactMap { r -> [String: Any]? in
            guard let c = r.topCandidates(1).first else { return nil }
            return ["s": c.string, "c": conf(c.confidence), "box": box(r.boundingBox)] }
        out["faces"] = (faces.results ?? []).map { ["c": conf($0.confidence), "box": box($0.boundingBox)] as [String: Any] }
        out["people"] = (people.results ?? []).map { ["c": conf($0.confidence), "box": box($0.boundingBox)] as [String: Any] }
        out["animals"] = (animals.results ?? []).map { ["l": $0.labels.first?.identifier ?? "", "c": conf($0.confidence), "box": box($0.boundingBox)] as [String: Any] }
        out["hands"] = (hands.results ?? []).map { conf($0.confidence) }
        out["scene"] = Dictionary(uniqueKeysWithValues: (scene.results ?? []).filter { $0.confidence > 0.10 }.map { ($0.identifier, conf($0.confidence)) })
        print(String(data: try! JSONSerialization.data(withJSONObject: out, options: [.sortedKeys]), encoding: .utf8)!)
        fflush(stdout)
    }
}
