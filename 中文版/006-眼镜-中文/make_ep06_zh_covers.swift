import AppKit
import CoreGraphics
import CoreImage
import Foundation

let imgDir = "/Users/hectorhe/万物进化/006-眼镜-英文/素材-水粉图"
let outDir = "/Users/hectorhe/万物进化/中文版/006-眼镜-中文/成片输出"
let artDir = "/Users/hectorhe/.gemini/antigravity/brain/92cc2278-f9e1-4031-bd7f-1a5b457eacd4"

try? FileManager.default.createDirectory(atPath: outDir, withIntermediateDirectories: true)

func loadCGImage(_ path: String) -> CGImage {
    guard let img = NSImage(contentsOfFile: path),
          let tiff = img.tiffRepresentation,
          let rep = NSBitmapImageRep(data: tiff),
          let cg = rep.cgImage else {
        fatalError("Failed to load image: \(path)")
    }
    return cg
}

func saveJPEG(_ cg: CGImage, to path: String, quality: CGFloat = 0.93) {
    let rep = NSBitmapImageRep(cgImage: cg)
    guard let data = rep.representation(using: .jpeg, properties: [.compressionFactor: quality]) else {
        fatalError("Failed to encode JPEG: \(path)")
    }
    try! data.write(to: URL(fileURLWithPath: path))
}

func savePNG(_ cg: CGImage, to path: String) {
    let rep = NSBitmapImageRep(cgImage: cg)
    guard let data = rep.representation(using: .png, properties: [:]) else {
        fatalError("Failed to encode PNG: \(path)")
    }
    try! data.write(to: URL(fileURLWithPath: path))
}

func makeContext(w: Int, h: Int) -> CGContext {
    let cs = CGColorSpace(name: CGColorSpace.sRGB)!
    let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                        space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    ctx.interpolationQuality = .high
    return ctx
}

func drawCoverImage(_ ctx: CGContext, _ img: CGImage, w: CGFloat, h: CGFloat, focusX: CGFloat = 0.5, focusY: CGFloat = 0.5, zoom: CGFloat = 1.0) {
    let iw = CGFloat(img.width), ih = CGFloat(img.height)
    let scale = max(w / iw, h / ih) * zoom
    let dw = iw * scale, dh = ih * scale
    let ox = (w - dw) * focusX
    let oy = (h - dh) * focusY
    ctx.draw(img, in: CGRect(x: ox, y: oy, width: dw, height: dh))
}

func drawTopVignette(_ ctx: CGContext, w: CGFloat, h: CGFloat, heightRatio: CGFloat = 0.42, maxAlpha: CGFloat = 0.62) {
    let cs = CGColorSpace(name: CGColorSpace.sRGB)!
    let colors = [
        CGColor(colorSpace: cs, components: [0.05, 0.04, 0.03, maxAlpha])!,
        CGColor(colorSpace: cs, components: [0.05, 0.04, 0.03, 0.0])!
    ] as CFArray
    let grad = CGGradient(colorsSpace: cs, colors: colors, locations: [0.0, 1.0])!
    ctx.drawLinearGradient(grad, start: CGPoint(x: 0, y: h), end: CGPoint(x: 0, y: h * (1.0 - heightRatio)), options: [])
}

func drawBottomVignette(_ ctx: CGContext, w: CGFloat, h: CGFloat, heightRatio: CGFloat = 0.30, maxAlpha: CGFloat = 0.50) {
    let cs = CGColorSpace(name: CGColorSpace.sRGB)!
    let colors = [
        CGColor(colorSpace: cs, components: [0.04, 0.03, 0.03, maxAlpha])!,
        CGColor(colorSpace: cs, components: [0.04, 0.03, 0.03, 0.0])!
    ] as CFArray
    let grad = CGGradient(colorsSpace: cs, colors: colors, locations: [0.0, 1.0])!
    ctx.drawLinearGradient(grad, start: CGPoint(x: 0, y: 0), end: CGPoint(x: 0, y: h * heightRatio), options: [])
}

func drawBoldTitle(_ ctx: CGContext, text: String, x: CGFloat, y: CGFloat, fontSize: CGFloat, fill: NSColor, alignCenter: Bool = true) {
    let nsCtx = NSGraphicsContext(cgContext: ctx, flipped: false)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = nsCtx

    let font = NSFont(name: "PingFangSC-Semibold", size: fontSize) ?? NSFont.boldSystemFont(ofSize: fontSize)
    let shadow = NSShadow()
    shadow.shadowColor = NSColor(red: 0.04, green: 0.03, blue: 0.02, alpha: 0.92)
    shadow.shadowOffset = NSSize(width: 0, height: -fontSize * 0.06)
    shadow.shadowBlurRadius = fontSize * 0.14

    let strokeAttrs: [NSAttributedString.Key: Any] = [
        .font: font,
        .strokeColor: NSColor(red: 0.06, green: 0.05, blue: 0.04, alpha: 0.95),
        .strokeWidth: 7.5,
        .shadow: shadow
    ]
    let fillAttrs: [NSAttributedString.Key: Any] = [
        .font: font,
        .foregroundColor: fill,
        .shadow: shadow
    ]

    let s1 = NSAttributedString(string: text, attributes: strokeAttrs)
    let s2 = NSAttributedString(string: text, attributes: fillAttrs)
    let sz = s2.size()
    let drawX = alignCenter ? (x - sz.width / 2.0) : x
    s1.draw(at: NSPoint(x: drawX, y: y))
    s2.draw(at: NSPoint(x: drawX, y: y))

    NSGraphicsContext.restoreGraphicsState()
}

// =========================================================================
// OPTION B (Primary): Expressive Sneeze Drama — S09_PinchingNoseFall.jpg
// Anti-template: full-bleed gouache painting, zero black bars, zero badges,
// minimal 3-word punch ("没镜腿?!") in top safe zone, bottom-right clear.
// =========================================================================
let imgB = loadCGImage("\(imgDir)/S09_PinchingNoseFall.jpg")

// 16:9 Horizontal (1920x1080, 4:3 center safe zone: x in [240..1680])
do {
    let w = 1920, h = 1080
    let ctx = makeContext(w: w, h: h)
    drawCoverImage(ctx, imgB, w: CGFloat(w), h: CGFloat(h), focusX: 0.50, focusY: 0.45, zoom: 1.06)
    drawTopVignette(ctx, w: CGFloat(w), h: CGFloat(h), heightRatio: 0.36, maxAlpha: 0.58)
    drawBoldTitle(ctx, text: "没镜腿?!", x: CGFloat(w) * 0.50, y: CGFloat(h) - 215,
                  fontSize: 158, fill: NSColor(red: 1.0, green: 0.88, blue: 0.34, alpha: 1.0), alignCenter: true)
    let out = ctx.makeImage()!
    saveJPEG(out, to: "\(outDir)/EP06_Cover_ZH_Horizontal_16x9.jpg")
    saveJPEG(out, to: "\(artDir)/EP06_Cover_ZH_Horizontal_16x9.jpg")
}

// 3:4 Vertical (1080x1440 — Douyin / WeChat Channels / Xiaohongshu Slide 1)
do {
    let w = 1080, h = 1440
    let ctx = makeContext(w: w, h: h)
    drawCoverImage(ctx, imgB, w: CGFloat(w), h: CGFloat(h), focusX: 0.26, focusY: 0.44, zoom: 1.00)
    drawTopVignette(ctx, w: CGFloat(w), h: CGFloat(h), heightRatio: 0.38, maxAlpha: 0.65)
    drawBottomVignette(ctx, w: CGFloat(w), h: CGFloat(h), heightRatio: 0.20, maxAlpha: 0.45)
    drawBoldTitle(ctx, text: "古人眼镜", x: CGFloat(w) * 0.50, y: CGFloat(h) - 215,
                  fontSize: 112, fill: NSColor.white, alignCenter: true)
    drawBoldTitle(ctx, text: "没镜腿?!", x: CGFloat(w) * 0.50, y: CGFloat(h) - 365,
                  fontSize: 136, fill: NSColor(red: 1.0, green: 0.88, blue: 0.34, alpha: 1.0), alignCenter: true)
    let out = ctx.makeImage()!
    saveJPEG(out, to: "\(outDir)/EP06_Cover_ZH_Vertical_3x4.jpg")
    saveJPEG(out, to: "\(artDir)/EP06_Cover_ZH_Vertical_3x4.jpg")
}

// =========================================================================
// OPTION A (A/B Concept): Optical Blur-vs-Sharp — S16_BifocalPerspective.jpg
// Anti-template: split-lens optical contrast, minimal 3-word curiosity ("一秒看清?")
// =========================================================================
let imgA = loadCGImage("\(imgDir)/S16_BifocalPerspective.jpg")

// 16:9 Horizontal (1920x1080)
do {
    let w = 1920, h = 1080
    let ctx = makeContext(w: w, h: h)
    drawCoverImage(ctx, imgA, w: CGFloat(w), h: CGFloat(h), focusX: 0.50, focusY: 0.50, zoom: 1.04)
    drawTopVignette(ctx, w: CGFloat(w), h: CGFloat(h), heightRatio: 0.34, maxAlpha: 0.55)
    drawBoldTitle(ctx, text: "一秒看清?", x: CGFloat(w) * 0.50, y: CGFloat(h) - 205,
                  fontSize: 152, fill: NSColor(red: 0.98, green: 0.97, blue: 0.93, alpha: 1.0), alignCenter: true)
    let out = ctx.makeImage()!
    saveJPEG(out, to: "\(outDir)/EP06_Cover_A_Horizontal_16x9.jpg")
    saveJPEG(out, to: "\(artDir)/EP06_Cover_A_Horizontal_16x9.jpg")
}

// 3:4 Vertical (1080x1440)
do {
    let w = 1080, h = 1440
    let ctx = makeContext(w: w, h: h)
    drawCoverImage(ctx, imgA, w: CGFloat(w), h: CGFloat(h), focusX: 0.50, focusY: 0.50, zoom: 1.02)
    drawTopVignette(ctx, w: CGFloat(w), h: CGFloat(h), heightRatio: 0.35, maxAlpha: 0.62)
    drawBoldTitle(ctx, text: "近视眼", x: CGFloat(w) * 0.50, y: CGFloat(h) - 210,
                  fontSize: 112, fill: NSColor.white, alignCenter: true)
    drawBoldTitle(ctx, text: "一秒看清?", x: CGFloat(w) * 0.50, y: CGFloat(h) - 355,
                  fontSize: 128, fill: NSColor(red: 1.0, green: 0.88, blue: 0.34, alpha: 1.0), alignCenter: true)
    let out = ctx.makeImage()!
    saveJPEG(out, to: "\(outDir)/EP06_Cover_A_Vertical_3x4.jpg")
}

// =========================================================================
// MANDATORY 160x90 Color + Grayscale Readability Check Sheet
// =========================================================================
func downscale(_ src: CGImage, w: Int, h: Int, grayscale: Bool) -> CGImage {
    let cs = grayscale ? CGColorSpace(name: CGColorSpace.genericGrayGamma2_2)! : CGColorSpace(name: CGColorSpace.sRGB)!
    let bitmapInfo = grayscale ? CGImageAlphaInfo.none.rawValue : CGImageAlphaInfo.premultipliedLast.rawValue
    let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                        space: cs, bitmapInfo: bitmapInfo)!
    ctx.interpolationQuality = .high
    ctx.draw(src, in: CGRect(x: 0, y: 0, width: w, height: h))
    return ctx.makeImage()!
}

let covA = loadCGImage("\(outDir)/EP06_Cover_A_Horizontal_16x9.jpg")
let covB = loadCGImage("\(outDir)/EP06_Cover_ZH_Horizontal_16x9.jpg")

let aCol = downscale(covA, w: 160, h: 90, grayscale: false)
let bCol = downscale(covB, w: 160, h: 90, grayscale: false)
let aGry = downscale(covA, w: 160, h: 90, grayscale: true)
let bGry = downscale(covB, w: 160, h: 90, grayscale: true)

do {
    let cw = 400, ch = 260
    let ctx = makeContext(w: cw, h: ch)
    ctx.setFillColor(red: 0.11, green: 0.11, blue: 0.13, alpha: 1.0)
    ctx.fill(CGRect(x: 0, y: 0, width: cw, height: ch))

    // Top row: Color 160x90
    ctx.draw(aCol, in: CGRect(x: 26, y: 140, width: 160, height: 90))
    ctx.draw(bCol, in: CGRect(x: 214, y: 140, width: 160, height: 90))
    // Bottom row: Grayscale 160x90
    ctx.draw(aGry, in: CGRect(x: 26, y: 24, width: 160, height: 90))
    ctx.draw(bGry, in: CGRect(x: 214, y: 24, width: 160, height: 90))

    let nsCtx = NSGraphicsContext(cgContext: ctx, flipped: false)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = nsCtx
    let lblAttrs: [NSAttributedString.Key: Any] = [
        .font: NSFont.systemFont(ofSize: 12, weight: .semibold),
        .foregroundColor: NSColor(white: 0.88, alpha: 1.0)
    ]
    NSAttributedString(string: "Option A Color (160x90)", attributes: lblAttrs).draw(at: NSPoint(x: 26, y: 235))
    NSAttributedString(string: "Option B Color (160x90)", attributes: lblAttrs).draw(at: NSPoint(x: 214, y: 235))
    NSAttributedString(string: "Option A Gray (160x90)", attributes: lblAttrs).draw(at: NSPoint(x: 26, y: 118))
    NSAttributedString(string: "Option B Gray (160x90)", attributes: lblAttrs).draw(at: NSPoint(x: 214, y: 118))
    NSGraphicsContext.restoreGraphicsState()

    let sheet = ctx.makeImage()!
    savePNG(sheet, to: "\(outDir)/EP06_Thumb_160x90_GrayCheck.png")
    savePNG(sheet, to: "\(artDir)/EP06_Thumb_160x90_GrayCheck.png")
}

print("EP06_COVERS_AND_GRAYCHECK_OK")
