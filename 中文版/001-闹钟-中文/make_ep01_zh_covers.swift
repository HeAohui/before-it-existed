import AppKit
import Foundation

let vSrcPath = "/Users/hectorhe/.gemini/antigravity/brain/92cc2278-f9e1-4031-bd7f-1a5b457eacd4/knocker_upper_poster_1797935798508.jpg"
let hSrcPath = "/Users/hectorhe/万物进化/001-闹钟-英文/素材-水粉图/S15_KnockerUpper.jpg"

let outDir = "/Users/hectorhe/万物进化/中文版/001-闹钟-中文/成片输出"
let artDir = "/Users/hectorhe/.gemini/antigravity/brain/92cc2278-f9e1-4031-bd7f-1a5b457eacd4"

let vOut = "\(outDir)/EP01_Cover_ZH_Vertical_3x4.jpg"
let hOut = "\(outDir)/EP01_Cover_ZH_Horizontal_16x9.jpg"
let vArt = "\(artDir)/EP01_Cover_ZH_Vertical_3x4.jpg"
let hArt = "\(artDir)/EP01_Cover_ZH_Horizontal_16x9.jpg"

let deepStroke = NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.08, alpha: 1.0)
let pureWhite = NSColor(calibratedRed: 0.99, green: 0.98, blue: 0.95, alpha: 1.0)
let blazingGold = NSColor(calibratedRed: 1.0, green: 0.77, blue: 0.22, alpha: 1.0)
let warmCream = NSColor(calibratedRed: 0.95, green: 0.93, blue: 0.87, alpha: 0.96)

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

// ============================================================
// 1. 3:4 Vertical Cover (1080x1440) — Exact Douyin / WeChat / XHS crop!
// ============================================================
do {
    guard let src = NSImage(contentsOfFile: vSrcPath) else { exit(1) }
    let W = 1080, H = 1440
    let rep = makeRep(W, H)
    NSGraphicsContext.saveGraphicsState()
    let ctx = NSGraphicsContext(bitmapImageRep: rep)!
    NSGraphicsContext.current = ctx
    ctx.imageInterpolation = .high

    // Overscan width by 1.09x to remove thin cream paper border; align Y to keep both window & knocker-upper full!
    let drawW = CGFloat(W) * 1.09
    let drawH = drawW * (src.size.height / src.size.width)
    let drawX = (CGFloat(W) - drawW) / 2.0
    let drawY = (CGFloat(H) - drawH) / 2.0 + 38.0
    src.draw(in: NSRect(x: drawX, y: drawY, width: drawW, height: drawH), from: .zero, operation: .copy, fraction: 1.0)

    // Subtle top & bottom gradient for crisp contrast
    NSGradient(colors: [
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.72),
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.0)
    ])!.draw(in: NSRect(x: 0, y: H - 520, width: W, height: 520), angle: -90)

    NSGradient(colors: [
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.78),
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.0)
    ])!.draw(in: NSRect(x: 0, y: 0, width: W, height: 190), angle: 90)

    let f1 = NSFont(name: "PingFangSC-Semibold", size: 136) ?? NSFont.boldSystemFont(ofSize: 136)
    let f2 = NSFont(name: "PingFangSC-Semibold", size: 148) ?? NSFont.boldSystemFont(ofSize: 148)
    drawStroked("古人没闹钟", rect: NSRect(x: 30, y: 1215, width: W - 60, height: 175), align: .center, font: f1, fill: pureWhite, stroke: deepStroke, strokeWidth: 15.0, kern: 6.0)
    drawStroked("怎么早起？", rect: NSRect(x: 30, y: 1050, width: W - 60, height: 185), align: .center, font: f2, fill: blazingGold, stroke: deepStroke, strokeWidth: 15.0, kern: 6.0)

    let subFont = NSFont(name: "PingFangSC-Medium", size: 36) ?? NSFont.systemFont(ofSize: 36, weight: .semibold)
    drawStroked("蜡烛插铁钉 · 龙舟香漏 · 打更人 · 敲窗人", rect: NSRect(x: 30, y: 38, width: W - 60, height: 56), align: .center, font: subFont, fill: warmCream, stroke: deepStroke, strokeWidth: 7.0, kern: 2.0)

    NSGraphicsContext.restoreGraphicsState()
    let data = rep.representation(using: .jpeg, properties: [.compressionFactor: 0.93])!
    try! data.write(to: URL(fileURLWithPath: vOut))
    try! data.write(to: URL(fileURLWithPath: vArt))
    print("Saved 3:4 vertical cover:", vOut)
}

// ============================================================
// 2. 16:9 Horizontal Cover (1920x1080) — Matching Knocker-Upper + 4:3 safe zone!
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

    // Full-height left dark slate vignette (seamless, zero horizontal seam)
    NSGradient(colors: [
        NSColor(calibratedRed: 0.02, green: 0.05, blue: 0.10, alpha: 0.65),
        NSColor(calibratedRed: 0.02, green: 0.05, blue: 0.10, alpha: 0.22),
        NSColor(calibratedRed: 0.02, green: 0.05, blue: 0.10, alpha: 0.0)
    ])!.draw(in: NSRect(x: 0, y: 0, width: 1200, height: H), angle: 0)

    // Bottom subtle vignette for subtitle strip
    NSGradient(colors: [
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.72),
        NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 0.0)
    ])!.draw(in: NSRect(x: 0, y: 0, width: W, height: 160), angle: 90)

    // Painted golden tap ripples around the window contact point (x~1500, y~855 in AppKit coords)
    let cx: CGFloat = 1500, cy: CGFloat = 855
    for (r, alpha, lw) in [(55.0, 0.75, 5.0), (98.0, 0.55, 4.0), (145.0, 0.35, 3.0)] {
        let path = NSBezierPath(ovalIn: NSRect(x: cx - CGFloat(r), y: cy - CGFloat(r), width: CGFloat(r)*2, height: CGFloat(r)*2))
        path.lineWidth = CGFloat(lw)
        NSColor(calibratedRed: 1.0, green: 0.84, blue: 0.36, alpha: CGFloat(alpha)).setStroke()
        path.stroke()
    }

    // Keep text inside center 4:3 safe margin (x >= 250) and cleanly above the knocker-upper's cap!
    let f1 = NSFont(name: "PingFangSC-Semibold", size: 152) ?? NSFont.boldSystemFont(ofSize: 152)
    let f2 = NSFont(name: "PingFangSC-Semibold", size: 164) ?? NSFont.boldSystemFont(ofSize: 164)
    drawStroked("古人没闹钟", rect: NSRect(x: 255, y: 830, width: 1000, height: 195), align: .left, font: f1, fill: pureWhite, stroke: deepStroke, strokeWidth: 16.0, kern: 6.0)
    drawStroked("怎么早起？", rect: NSRect(x: 255, y: 640, width: 1000, height: 205), align: .left, font: f2, fill: blazingGold, stroke: deepStroke, strokeWidth: 16.0, kern: 6.0)

    let subFont = NSFont(name: "PingFangSC-Medium", size: 40) ?? NSFont.systemFont(ofSize: 40, weight: .semibold)
    drawStroked("蜡烛插铁钉 · 龙舟香漏 · 打更人 · 敲窗人", rect: NSRect(x: 240, y: 34, width: W - 480, height: 58), align: .center, font: subFont, fill: warmCream, stroke: deepStroke, strokeWidth: 8.0, kern: 2.0)

    NSGraphicsContext.restoreGraphicsState()
    let data = rep.representation(using: .jpeg, properties: [.compressionFactor: 0.93])!
    try! data.write(to: URL(fileURLWithPath: hOut))
    try! data.write(to: URL(fileURLWithPath: hArt))
    print("Saved 16:9 horizontal cover:", hOut)
}
