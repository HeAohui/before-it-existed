import AppKit
import Foundation

let vSrcPath = "/Users/hectorhe/万物进化/004-锁与钥匙-英文/素材-水粉图/S05_ToothbrushKeyShoulder.jpg"
let hSrcPath = "/Users/hectorhe/万物进化/004-锁与钥匙-英文/素材-水粉图/T01_ThumbnailBase.jpg"

let outDir = "/Users/hectorhe/万物进化/中文版/004-锁与钥匙-中文/成片输出"
let artDir = "/Users/hectorhe/.gemini/antigravity/brain/92cc2278-f9e1-4031-bd7f-1a5b457eacd4"

try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)

let vOut = "\(outDir)/EP04_Cover_ZH_Vertical_3x4.jpg"
let hOut = "\(outDir)/EP04_Cover_ZH_Horizontal_16x9.jpg"
let vArt = "\(artDir)/EP04_Cover_ZH_Vertical_3x4.jpg"
let hArt = "\(artDir)/EP04_Cover_ZH_Horizontal_16x9.jpg"

let deepStroke = NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 1.0)
let pureWhite = NSColor(calibratedRed: 0.99, green: 0.99, blue: 0.97, alpha: 1.0)
let blazingGold = NSColor(calibratedRed: 1.0, green: 0.78, blue: 0.24, alpha: 1.0)
let warmCream = NSColor(calibratedRed: 0.95, green: 0.94, blue: 0.89, alpha: 0.96)

let heavyShadow = NSShadow()
heavyShadow.shadowColor = NSColor(calibratedRed: 0.01, green: 0.02, blue: 0.05, alpha: 0.96)
heavyShadow.shadowOffset = NSSize(width: 0, height: -10)
heavyShadow.shadowBlurRadius = 24

func makeRep(_ w: Int, _ h: Int) -> NSBitmapImageRep {
    return NSBitmapImageRep(
        bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h,
        bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
        colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0
    )!
}

func drawStroked(_ text: String, rect: NSRect, align: NSTextAlignment, font: NSFont, fill: NSColor, stroke: NSColor, strokeWidth: CGFloat, kern: CGFloat) {
    let para = NSMutableParagraphStyle()
    para.alignment = align
    NSAttributedString(string: text, attributes: [
        .font: font, .paragraphStyle: para, .foregroundColor: stroke,
        .strokeColor: stroke, .strokeWidth: strokeWidth, .kern: kern, .shadow: heavyShadow
    ]).draw(in: rect)
    NSAttributedString(string: text, attributes: [
        .font: font, .paragraphStyle: para, .foregroundColor: fill, .kern: kern
    ]).draw(in: rect)
}

func drawAspectFill(_ img: NSImage, in rect: NSRect, biasX: CGFloat = 0.5) {
    let iw = img.size.width
    let ih = img.size.height
    let scale = max(rect.width / iw, rect.height / ih)
    let dw = iw * scale
    let dh = ih * scale
    let dx = rect.minX - (dw - rect.width) * biasX
    let dy = rect.minY - (dh - rect.height) * 0.5
    img.draw(in: NSRect(x: dx, y: dy, width: dw, height: dh), from: .zero, operation: .copy, fraction: 1.0)
}

// ============================================================
// 1. 3:4 Vertical Cover (1080x1440) — Giant Wooden Toothbrush Key on Shoulder!
// ============================================================
do {
    guard let src = NSImage(contentsOfFile: vSrcPath) else { exit(1) }
    let W = 1080, H = 1440
    let rep = makeRep(W, H)
    NSGraphicsContext.saveGraphicsState()
    let ctx = NSGraphicsContext(bitmapImageRep: rep)!
    NSGraphicsContext.current = ctx
    ctx.imageInterpolation = .high

    // Bias slightly left (0.28) so the man carrying the giant wooden toothbrush key is front & center!
    drawAspectFill(src, in: NSRect(x: 0, y: 0, width: W, height: H), biasX: 0.26)

    NSGradient(colors: [
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.80),
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.35),
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.0)
    ])!.draw(in: NSRect(x: 0, y: H - 540, width: W, height: 540), angle: -90)

    NSGradient(colors: [
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.85),
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.0)
    ])!.draw(in: NSRect(x: 0, y: 0, width: W, height: 155), angle: 90)

    let f1 = NSFont(name: "PingFangSC-Semibold", size: 132) ?? NSFont.boldSystemFont(ofSize: 132)
    let f2 = NSFont(name: "PingFangSC-Semibold", size: 128) ?? NSFont.boldSystemFont(ofSize: 128)
    drawStroked("古人怎么锁门?", rect: NSRect(x: 20, y: 1218, width: W - 40, height: 180), align: .center, font: f1, fill: pureWhite, stroke: deepStroke, strokeWidth: 16.0, kern: 4.0)
    drawStroked("钥匙扛肩上!", rect: NSRect(x: 20, y: 1046, width: W - 40, height: 180), align: .center, font: f2, fill: blazingGold, stroke: deepStroke, strokeWidth: 16.0, kern: 6.0)

    let subFont = NSFont(name: "PingFangSC-Medium", size: 35) ?? NSFont.systemFont(ofSize: 35, weight: .semibold)
    drawStroked("古埃及木锁 · 汉唐铜簧锁 · 骨架钥匙 · 耶鲁锁芯", rect: NSRect(x: 16, y: 28, width: W - 32, height: 52), align: .center, font: subFont, fill: warmCream, stroke: deepStroke, strokeWidth: 7.0, kern: 1.0)

    NSGraphicsContext.restoreGraphicsState()
    let data = rep.representation(using: .jpeg, properties: [.compressionFactor: 0.93])!
    try! data.write(to: URL(fileURLWithPath: vOut))
    try! data.write(to: URL(fileURLWithPath: vArt))
    print("Saved EP04 3:4 vertical cover:", vOut)
}

// ============================================================
// 2. 16:9 Horizontal Cover (1920x1080) — 4,000-Year Wooden Lock vs Modern Brass Cylinder!
// ============================================================
do {
    guard let src = NSImage(contentsOfFile: hSrcPath) else { exit(1) }
    let W = 1920, H = 1080
    let rep = makeRep(W, H)
    NSGraphicsContext.saveGraphicsState()
    let ctx = NSGraphicsContext(bitmapImageRep: rep)!
    NSGraphicsContext.current = ctx
    ctx.imageInterpolation = .high

    src.draw(in: NSRect(x: 0, y: 0, width: W, height: H), from: .zero, operation: .copy, fraction: 1.0)

    NSGradient(colors: [
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.72),
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.0)
    ])!.draw(in: NSRect(x: 0, y: H - 460, width: W, height: 460), angle: -90)

    NSGradient(colors: [
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.78),
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.0)
    ])!.draw(in: NSRect(x: 0, y: 0, width: W, height: 150), angle: 90)

    // Centered strictly inside 4:3 safe width (x in [240, 1680])!
    let f1 = NSFont(name: "PingFangSC-Semibold", size: 132) ?? NSFont.boldSystemFont(ofSize: 132)
    let f2 = NSFont(name: "PingFangSC-Semibold", size: 136) ?? NSFont.boldSystemFont(ofSize: 136)
    drawStroked("你家防盗门锁芯", rect: NSRect(x: 240, y: 868, width: 1440, height: 175), align: .center, font: f1, fill: pureWhite, stroke: deepStroke, strokeWidth: 16.0, kern: 6.0)
    drawStroked("竟是古埃及木锁?", rect: NSRect(x: 240, y: 698, width: 1440, height: 180), align: .center, font: f2, fill: blazingGold, stroke: deepStroke, strokeWidth: 16.0, kern: 4.0)

    let subFont = NSFont(name: "PingFangSC-Medium", size: 40) ?? NSFont.systemFont(ofSize: 40, weight: .semibold)
    drawStroked("古埃及木锁 · 汉唐铜簧锁 · 67年挑战锁 · 耶鲁锁芯", rect: NSRect(x: 240, y: 30, width: 1440, height: 58), align: .center, font: subFont, fill: warmCream, stroke: deepStroke, strokeWidth: 8.0, kern: 1.5)

    NSGraphicsContext.restoreGraphicsState()
    let data = rep.representation(using: .jpeg, properties: [.compressionFactor: 0.93])!
    try! data.write(to: URL(fileURLWithPath: hOut))
    try! data.write(to: URL(fileURLWithPath: hArt))
    print("Saved EP04 16:9 horizontal cover:", hOut)
}
