import AppKit
import Foundation

let srcPath = "/Users/hectorhe/万物进化/001-闹钟-英文/素材-水粉图/S12_CandleNailDrop.jpg"
let outPath = "/Users/hectorhe/万物进化/中文版/001-闹钟-中文/成片输出/EP01_Thumbnail_ZH_1920x1080.jpg"
let artPath = "/Users/hectorhe/.gemini/antigravity/brain/92cc2278-f9e1-4031-bd7f-1a5b457eacd4/EP01_Thumbnail_ZH_1920x1080.jpg"

guard let srcImg = NSImage(contentsOfFile: srcPath) else {
    fputs("Failed to load source image\n", stderr)
    exit(1)
}

let W = 1920
let H = 1080

let rep = NSBitmapImageRep(
    bitmapDataPlanes: nil,
    pixelsWide: W,
    pixelsHigh: H,
    bitsPerSample: 8,
    samplesPerPixel: 4,
    hasAlpha: true,
    isPlanar: false,
    colorSpaceName: .deviceRGB,
    bytesPerRow: 0,
    bitsPerPixel: 0
)!

NSGraphicsContext.saveGraphicsState()
let ctx = NSGraphicsContext(bitmapImageRep: rep)!
NSGraphicsContext.current = ctx
ctx.imageInterpolation = .high

// 1. Draw base gouache illustration
srcImg.draw(in: NSRect(x: 0, y: 0, width: W, height: H), from: .zero, operation: .copy, fraction: 1.0)

// 2. Subtle left-side dark slate gradient vignette so Chinese headline pops crisply
let leftGrad = NSGradient(colors: [
    NSColor(calibratedRed: 0.03, green: 0.06, blue: 0.12, alpha: 0.84),
    NSColor(calibratedRed: 0.03, green: 0.06, blue: 0.12, alpha: 0.55),
    NSColor(calibratedRed: 0.03, green: 0.06, blue: 0.12, alpha: 0.0)
])!
leftGrad.draw(in: NSRect(x: 0, y: 0, width: 1220, height: H), angle: 0)

let shadow = NSShadow()
shadow.shadowColor = NSColor(calibratedRed: 0.01, green: 0.02, blue: 0.06, alpha: 0.96)
shadow.shadowOffset = NSSize(width: 0, height: -10)
shadow.shadowBlurRadius = 22

func drawStrokedText(_ text: String, at point: NSPoint, font: NSFont, fill: NSColor, stroke: NSColor, strokeWidth: CGFloat, kern: CGFloat = 4.0) {
    let strokeAttrs: [NSAttributedString.Key: Any] = [
        .font: font,
        .foregroundColor: stroke,
        .strokeColor: stroke,
        .strokeWidth: strokeWidth,
        .kern: kern,
        .shadow: shadow
    ]
    NSAttributedString(string: text, attributes: strokeAttrs).draw(at: point)

    let fillAttrs: [NSAttributedString.Key: Any] = [
        .font: font,
        .foregroundColor: fill,
        .kern: kern
    ]
    NSAttributedString(string: text, attributes: fillAttrs).draw(at: point)
}

// 3. Top series pill badge
let pillRect = NSRect(x: 86, y: 886, width: 390, height: 68)
let pillPath = NSBezierPath(roundedRect: pillRect, xRadius: 12, yRadius: 12)
NSColor(calibratedRed: 0.94, green: 0.68, blue: 0.22, alpha: 0.95).setFill()
pillPath.fill()

let badgeFont = NSFont(name: "PingFangSC-Semibold", size: 36) ?? NSFont.boldSystemFont(ofSize: 36)
let badgeAttrs: [NSAttributedString.Key: Any] = [
    .font: badgeFont,
    .foregroundColor: NSColor(calibratedRed: 0.06, green: 0.09, blue: 0.14, alpha: 1.0),
    .kern: 3.0
]
NSAttributedString(string: "万物进化史 · EP01", attributes: badgeAttrs).draw(at: NSPoint(x: 122, y: 896))

// 4. Giant 2-line Chinese headline
let mainFont = NSFont(name: "PingFangSC-Semibold", size: 196) ?? NSFont.systemFont(ofSize: 196, weight: .heavy)
let deepStroke = NSColor(calibratedRed: 0.03, green: 0.05, blue: 0.10, alpha: 1.0)
let pureWhite = NSColor(calibratedRed: 0.99, green: 0.98, blue: 0.95, alpha: 1.0)
let warmGold = NSColor(calibratedRed: 0.99, green: 0.78, blue: 0.28, alpha: 1.0)

drawStrokedText("古人没闹钟", at: NSPoint(x: 78, y: 585), font: mainFont, fill: pureWhite, stroke: deepStroke, strokeWidth: 16.0, kern: 6.0)
drawStrokedText("怎么早起？", at: NSPoint(x: 78, y: 345), font: mainFont, fill: warmGold, stroke: deepStroke, strokeWidth: 16.0, kern: 6.0)

// 5. Subtitle bar at lower left
let subFont = NSFont(name: "PingFangSC-Medium", size: 46) ?? NSFont.systemFont(ofSize: 46, weight: .semibold)
let cream = NSColor(calibratedRed: 0.93, green: 0.92, blue: 0.87, alpha: 0.96)
drawStrokedText("蜡烛插铁钉 · 龙舟香漏 · 打更人 · 敲窗人", at: NSPoint(x: 84, y: 210), font: subFont, fill: cream, stroke: deepStroke, strokeWidth: 8.0, kern: 2.0)

NSGraphicsContext.restoreGraphicsState()

let jpegData = rep.representation(using: .jpeg, properties: [.compressionFactor: 0.93])!
try! jpegData.write(to: URL(fileURLWithPath: outPath))
try! jpegData.write(to: URL(fileURLWithPath: artPath))
print("Saved Chinese thumbnail:", outPath)
