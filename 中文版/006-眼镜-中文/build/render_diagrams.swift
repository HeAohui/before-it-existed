import AppKit
import Foundation

// EP06 (EP10-Benchmark) 30fps 2D Optical Mechanism Diagram Renderer (CoreGraphics + PingFangSC)
// Usage: render_diagrams <scene_id> <duration_sec> <out_mp4>
let args = CommandLine.arguments
guard args.count >= 4 else { exit(1) }
let sceneId = args[1]
let durSec = Double(args[2]) ?? 5.0
let outMp4 = args[3]

let W = 1920, H = 1080, FPS = 30
let totalFrames = max(1, Int(round(durSec * Double(FPS))))

func ease(_ x: Double) -> Double {
    let c = max(0.0, min(1.0, x))
    return c * c * (3.0 - 2.0 * c)
}

let fTag = NSFont(name: "PingFangSC-Semibold", size: 30) ?? NSFont.boldSystemFont(ofSize: 30)
let fTitle = NSFont(name: "PingFangSC-Semibold", size: 52) ?? NSFont.boldSystemFont(ofSize: 52)
let fLabel = NSFont(name: "PingFangSC-Medium", size: 36) ?? NSFont.systemFont(ofSize: 36, weight: .medium)
let fSmall = NSFont(name: "PingFangSC-Regular", size: 28) ?? NSFont.systemFont(ofSize: 28)
let fBig = NSFont(name: "PingFangSC-Semibold", size: 88) ?? NSFont.boldSystemFont(ofSize: 88)

let colGold = NSColor(calibratedRed: 0.97, green: 0.80, blue: 0.36, alpha: 1.0)
let colCyan = NSColor(calibratedRed: 0.48, green: 0.88, blue: 0.86, alpha: 1.0)
let colCoral = NSColor(calibratedRed: 0.95, green: 0.42, blue: 0.38, alpha: 1.0)
let colCream = NSColor(calibratedRed: 0.95, green: 0.93, blue: 0.86, alpha: 1.0)
let colMuted = NSColor(calibratedRed: 0.68, green: 0.80, blue: 0.80, alpha: 0.92)
let colGlass = NSColor(calibratedRed: 0.64, green: 0.90, blue: 0.96, alpha: 0.38)
let colGlassStroke = NSColor(calibratedRed: 0.78, green: 0.95, blue: 1.0, alpha: 0.92)

func drawText(_ s: String, x: CGFloat, y: CGFloat, w: CGFloat = 1400, h: CGFloat = 120, font: NSFont, color: NSColor, align: NSTextAlignment = .left) {
    let para = NSMutableParagraphStyle(); para.alignment = align
    NSAttributedString(string: s, attributes: [.font: font, .foregroundColor: color, .paragraphStyle: para])
        .draw(in: NSRect(x: x, y: y, width: w, height: h))
}

func drawArrow(_ x0: CGFloat, _ y0: CGFloat, _ x1: CGFloat, _ y1: CGFloat, color: NSColor, width: CGFloat = 6) {
    color.setStroke(); color.setFill()
    let p = NSBezierPath(); p.move(to: NSPoint(x: x0, y: y0)); p.line(to: NSPoint(x: x1, y: y1)); p.lineWidth = width; p.stroke()
    let ang = atan2(y1 - y0, x1 - x0), head: CGFloat = 20
    let tri = NSBezierPath()
    tri.move(to: NSPoint(x: x1, y: y1))
    tri.line(to: NSPoint(x: x1 + head * cos(ang + .pi * 0.82), y: y1 + head * sin(ang + .pi * 0.82)))
    tri.line(to: NSPoint(x: x1 + head * cos(ang - .pi * 0.82), y: y1 + head * sin(ang - .pi * 0.82)))
    tri.close(); tri.fill()
}

// Deep indigo-teal editorial gouache backdrop
let bgRep = NSBitmapImageRep(
    bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H,
    bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
    colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0
)!
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bgRep)
let bgGrad = NSGradient(colorsAndLocations:
    (NSColor(calibratedRed: 0.13, green: 0.27, blue: 0.30, alpha: 1.0), 0.0),
    (NSColor(calibratedRed: 0.07, green: 0.16, blue: 0.20, alpha: 1.0), 0.72),
    (NSColor(calibratedRed: 0.04, green: 0.09, blue: 0.13, alpha: 1.0), 1.0)
)!
bgGrad.draw(in: NSRect(x: 0, y: 0, width: W, height: H), relativeCenterPosition: NSPoint(x: 0.0, y: 0.06))
NSColor(calibratedRed: 0.55, green: 0.75, blue: 0.75, alpha: 0.05).setStroke()
for gx in stride(from: 60, to: W, by: 80) {
    let l = NSBezierPath(); l.move(to: NSPoint(x: gx, y: 0)); l.line(to: NSPoint(x: gx, y: H)); l.lineWidth = 1; l.stroke()
}
for gy in stride(from: 60, to: H, by: 80) {
    let l = NSBezierPath(); l.move(to: NSPoint(x: 0, y: gy)); l.line(to: NSPoint(x: W, y: gy)); l.lineWidth = 1; l.stroke()
}
NSGraphicsContext.restoreGraphicsState()
let bgImg = NSImage(size: NSSize(width: W, height: H))
bgImg.addRepresentation(bgRep)

let proc = Process()
proc.executableURL = URL(fileURLWithPath: "/opt/homebrew/bin/ffmpeg")
proc.arguments = [
    "-y", "-v", "error",
    "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "\(W)x\(H)", "-r", "\(FPS)", "-i", "-",
    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
    "-t", String(format: "%.3f", durSec),
    "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
    outMp4
]
let pipe = Pipe()
proc.standardInput = pipe
try! proc.run()
let fh = pipe.fileHandleForWriting

let frameRep = NSBitmapImageRep(
    bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H,
    bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
    colorSpaceName: .deviceRGB, bytesPerRow: W * 4, bitsPerPixel: 32
)!

for f in 0..<totalFrames {
    let p = Double(f) / Double(max(1, totalFrames - 1))
    autoreleasepool {
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: frameRep)
        bgImg.draw(in: NSRect(x: 0, y: 0, width: W, height: H))

        switch sceneId {
        case "D01_alhazen_light":
            drawText("11 世纪开罗 · 伊本·海赛姆《光学书》（原理示意图）", x: 100, y: 945, font: fTag, color: colMuted)
            let isTruth = p > 0.44
            // Candle object on left
            NSColor(calibratedRed: 0.90, green: 0.85, blue: 0.72, alpha: 1.0).setFill()
            NSRect(x: 240, y: 310, width: 44, height: 180).fill()
            colGold.setFill()
            NSBezierPath(ovalIn: NSRect(x: 244, y: 495, width: 36, height: 68)).fill()
            // Stylized eye on right
            colCream.setStroke()
            let eye = NSBezierPath(ovalIn: NSRect(x: 1320, y: 350, width: 260, height: 260))
            NSColor(calibratedRed: 0.14, green: 0.22, blue: 0.28, alpha: 1.0).setFill()
            eye.fill(); eye.lineWidth = 6; eye.stroke()
            colCyan.setFill()
            NSBezierPath(ovalIn: NSRect(x: 1332, y: 425, width: 46, height: 110)).fill()

            if !isTruth {
                drawText("流传千年的旧误区", x: 640, y: 760, font: fTitle, color: colCoral)
                let prog = ease(min(1.0, p / 0.40))
                let xEnd = CGFloat(1300.0 - 940.0 * prog)
                for dy in [-60.0, 0.0, 60.0] {
                    drawArrow(1300, CGFloat(480 + dy), xEnd, CGFloat(480 + dy * 0.4), color: colCoral, width: 6)
                }
                drawText("误以为：眼睛向外发射隐形射线“摸”物体", x: 520, y: 210, font: fLabel, color: colCoral)
            } else {
                drawText("《光学书》实验真相：光线进入人眼！", x: 540, y: 760, font: fTitle, color: colGold)
                // Curved glass lens in middle bending rays
                colGlass.setFill(); colGlassStroke.setStroke()
                let lens = NSBezierPath(ovalIn: NSRect(x: 820, y: 300, width: 92, height: 360))
                lens.fill(); lens.lineWidth = 5; lens.stroke()
                let prog = ease(min(1.0, (p - 0.44) / 0.38))
                let xMid = CGFloat(300.0 + 560.0 * min(1.0, prog * 1.4))
                for dy in [-95.0, 0.0, 95.0] {
                    drawArrow(300, 520, xMid, CGFloat(480 + dy), color: colGold, width: 6)
                    if prog > 0.55 {
                        drawArrow(866, CGFloat(480 + dy), 1330, 480, color: colCyan, width: 6)
                    }
                }
                drawText("弧形玻璃折弯光线 → 放大物体影像", x: 540, y: 210, font: fLabel, color: colCyan)
            }

        case "D02_reading_stone":
            drawText("中世纪修道院 · 水晶阅读石放大与失焦痛点（原理示意图）", x: 100, y: 945, font: fTag, color: colMuted)
            let lifted = p > 0.50
            let liftPx: CGFloat = lifted ? CGFloat(130.0 * ease(min(1.0, (p - 0.50) / 0.28))) : 0.0
            // Parchment page at bottom
            NSColor(calibratedRed: 0.88, green: 0.82, blue: 0.68, alpha: 1.0).setFill()
            NSBezierPath(roundedRect: NSRect(x: 240, y: 210, width: 760, height: 110), xRadius: 12, yRadius: 12).fill()
            drawText("ABCDEFGHIJKLMN", x: 280, y: 235, w: 680, h: 60, font: fLabel, color: NSColor(calibratedRed: 0.22, green: 0.16, blue: 0.12, alpha: 1.0), align: .center)
            // Crystal dome reading stone
            let domeY = 320 + liftPx
            colGlass.setFill(); colGlassStroke.setStroke()
            let dome = NSBezierPath()
            dome.move(to: NSPoint(x: 420, y: domeY))
            dome.line(to: NSPoint(x: 820, y: domeY))
            dome.curve(to: NSPoint(x: 420, y: domeY), controlPoint1: NSPoint(x: 800, y: domeY + 230), controlPoint2: NSPoint(x: 440, y: domeY + 230))
            dome.close(); dome.fill(); dome.lineWidth = 5; dome.stroke()
            if !lifted {
                drawText("紧贴纸面：清晰放大！", x: 1100, y: 610, font: fTitle, color: colGold)
                drawText("文字瞬间放大 2–3 倍", x: 1100, y: 510, font: fLabel, color: colCyan)
            } else {
                drawArrow(620, 320, 620, domeY - 8, color: colCoral, width: 6)
                drawText("抬高 2 厘米 → 彻底失焦！", x: 1100, y: 610, font: fTitle, color: colCoral)
                drawText("只能压在书桌逐字推动", x: 1100, y: 510, font: fLabel, color: colCream)
                drawText("看不了远方，也认不出路人", x: 1100, y: 435, font: fLabel, color: colGold)
            }

        case "D03_concave_convex":
            drawText("1286 凸透镜 vs 15 世纪中叶凹透镜（光路原理示意图）", x: 100, y: 945, font: fTag, color: colMuted)
            // Top: Convex (Farsighted)
            drawText("1286 · 凸透镜（老花 / 远视）", x: 140, y: 785, font: fLabel, color: colGold)
            colGlass.setFill(); colGlassStroke.setStroke()
            let conv = NSBezierPath(ovalIn: NSRect(x: 520, y: 540, width: 70, height: 220))
            conv.fill(); conv.lineWidth = 4; conv.stroke()
            let focusX = CGFloat(980.0 - 110.0 * ease(min(1.0, p * 1.4)))
            for dy in [-70.0, 0.0, 70.0] {
                drawArrow(200, CGFloat(650 + dy), 555, CGFloat(650 + dy), color: colGold, width: 5)
                drawArrow(555, CGFloat(650 + dy), focusX, 650, color: colGold, width: 5)
            }
            drawText("向内聚光 → 焦点前移至视网膜", x: 1080, y: 625, font: fLabel, color: colCream)

            // Bottom: Concave (Nearsighted)
            drawText("15 世纪中叶 · 凹透镜（近视）", x: 140, y: 425, font: fLabel, color: colCyan)
            let conc = NSBezierPath()
            conc.move(to: NSPoint(x: 515, y: 180)); conc.line(to: NSPoint(x: 595, y: 180))
            conc.curve(to: NSPoint(x: 595, y: 400), controlPoint1: NSPoint(x: 565, y: 260), controlPoint2: NSPoint(x: 565, y: 320))
            conc.line(to: NSPoint(x: 515, y: 400))
            conc.curve(to: NSPoint(x: 515, y: 180), controlPoint1: NSPoint(x: 545, y: 320), controlPoint2: NSPoint(x: 545, y: 260))
            conc.close(); colGlass.setFill(); conc.fill(); colGlassStroke.setStroke(); conc.lineWidth = 4; conc.stroke()
            let pushX = CGFloat(820.0 + 170.0 * ease(min(1.0, max(0.0, (p - 0.35) * 1.6))))
            for dy in [-70.0, 0.0, 70.0] {
                drawArrow(200, CGFloat(290 + dy), 555, CGFloat(290 + dy), color: colCyan, width: 5)
                drawArrow(555, CGFloat(290 + dy), pushX, CGFloat(290 + dy * 0.45), color: colCyan, width: 5)
            }
            drawText("发散光线 → 拉回远方焦点，近视眼终于看清地平线！", x: 1040, y: 265, w: 800, font: fLabel, color: colCyan)

        case "D04_bifocal_split":
            drawText("1784 巴黎 · 富兰克林“拦腰劈镜”双光眼镜（原理示意图）", x: 100, y: 945, font: fTag, color: colMuted)
            let lookDown = p > 0.48
            // Split lens circle
            let cx: CGFloat = 580, cy: CGFloat = 490, rad: CGFloat = 220
            colGlass.setFill(); colGlassStroke.setStroke()
            let lens = NSBezierPath(ovalIn: NSRect(x: cx - rad, y: cy - rad, width: rad * 2, height: rad * 2))
            lens.fill(); lens.lineWidth = 8; lens.stroke()
            // Horizontal slice line
            colGold.setStroke()
            let slice = NSBezierPath(); slice.move(to: NSPoint(x: cx - rad, y: cy)); slice.line(to: NSPoint(x: cx + rad, y: cy)); slice.lineWidth = 6; slice.stroke()
            // Active zone highlight
            if !lookDown {
                colCyan.withAlphaComponent(0.28).setFill()
                NSBezierPath(rect: NSRect(x: cx - rad, y: cy, width: rad * 2, height: rad)).fill()
                drawText("上半片 · 远视镜片", x: 400, y: 550, w: 360, font: fLabel, color: colCyan, align: .center)
                drawArrow(830, 580, 1020, 620, color: colCyan, width: 7)
                drawText("抬头：看清对面宾客口型", x: 1050, y: 585, font: fTitle, color: colCyan)
            } else {
                colGold.withAlphaComponent(0.28).setFill()
                NSBezierPath(rect: NSRect(x: cx - rad, y: cy - rad, width: rad * 2, height: rad)).fill()
                drawText("下半片 · 老花镜片", x: 400, y: 340, w: 360, font: fLabel, color: colGold, align: .center)
                drawArrow(830, 380, 1020, 340, color: colGold, width: 7)
                drawText("低头：看清餐盘与信件", x: 1050, y: 305, font: fTitle, color: colGold)
            }
            drawText("眼球轻轻上下一扫 · 一副顶两副", x: 1050, y: 180, font: fLabel, color: colCream)

        case "D05_glass_vs_hydrogel":
            drawText("1888 吹制玻璃壳 vs 1961 水凝胶软镜（角膜透氧原理示意图）", x: 100, y: 945, font: fTag, color: colMuted)
            // Left: 1888 Solid Glass blocking oxygen
            drawText("1888 · 吹制玻璃巩膜壳", x: 180, y: 790, font: fTitle, color: colCoral)
            NSColor(calibratedRed: 0.35, green: 0.42, blue: 0.48, alpha: 0.85).setFill()
            NSBezierPath(roundedRect: NSRect(x: 180, y: 420, width: 640, height: 64), xRadius: 16, yRadius: 16).fill()
            drawText("实心玻璃（彻底堵死氧气）", x: 240, y: 432, w: 520, font: fSmall, color: colCream, align: .center)
            // Oxygen molecules bouncing back!
            let bounce = CGFloat(abs(sin(p * Double.pi * 4.0)) * 75.0)
            for ox in [280, 440, 600, 740] {
                colCoral.setFill()
                NSBezierPath(ovalIn: NSRect(x: CGFloat(ox) - 18, y: 510 + bounce, width: 36, height: 36)).fill()
            }
            drawText("角膜缺氧 → 2 小时灼痛起雾", x: 190, y: 270, font: fLabel, color: colCoral)

            // Right: 1961 Hydrogel letting oxygen through!
            drawText("1961 · 水凝胶软镜（透气含水）", x: 1040, y: 790, font: fTitle, color: colCyan)
            colGlass.setFill(); colCyan.setStroke()
            let gel = NSBezierPath(roundedRect: NSRect(x: 1040, y: 420, width: 660, height: 52), xRadius: 20, yRadius: 20)
            gel.fill(); gel.lineWidth = 4; gel.stroke()
            drawText("亲水多孔水凝胶", x: 1120, y: 428, w: 500, font: fSmall, color: colCream, align: .center)
            let passY = CGFloat(660.0 - 340.0 * ((p * 1.8).truncatingRemainder(dividingBy: 1.0)))
            for ox in [1140, 1300, 1460, 1600] {
                colCyan.setFill()
                NSBezierPath(ovalIn: NSRect(x: CGFloat(ox) - 16, y: passY, width: 32, height: 32)).fill()
            }
            drawText("氧气分子自由穿透 → 轻若无物！", x: 1060, y: 270, font: fLabel, color: colGold)

        default: // D06_lasik_cornea
            drawText("1990s · LASIK 准分子紫外冷激光角膜塑形（原理示意图）", x: 100, y: 945, font: fTag, color: colMuted)
            // Cornea dome cross-section subtly flattening under UV laser
            let flat = CGFloat(42.0 * ease(min(1.0, p * 1.3)))
            colGlass.setFill(); colCyan.setStroke()
            let cornea = NSBezierPath()
            cornea.move(to: NSPoint(x: 340, y: 260))
            cornea.line(to: NSPoint(x: 920, y: 260))
            cornea.curve(to: NSPoint(x: 340, y: 260),
                         controlPoint1: NSPoint(x: 840, y: 600 - flat),
                         controlPoint2: NSPoint(x: 420, y: 600 - flat))
            cornea.close(); cornea.fill(); cornea.lineWidth = 6; cornea.stroke()
            // UV laser beam pulsing down onto cornea apex
            let pulse = CGFloat(0.45 + 0.55 * abs(sin(p * Double.pi * 8.0)))
            NSColor(calibratedRed: 0.62, green: 0.55, blue: 1.0, alpha: pulse).setStroke()
            let beam = NSBezierPath(); beam.move(to: NSPoint(x: 630, y: 840)); beam.line(to: NSPoint(x: 630, y: 500 - flat * 0.5)); beam.lineWidth = 14; beam.stroke()
            drawText("193 nm 紫外冷激光", x: 1050, y: 660, font: fTitle, color: colCyan)
            drawText("微米级气化重塑角膜曲率", x: 1050, y: 555, font: fLabel, color: colCream)
            drawText("直接把永久镜片雕刻在活体眼睛里！", x: 1050, y: 470, font: fLabel, color: colGold)
        }

        NSGraphicsContext.restoreGraphicsState()
        if let ptr = frameRep.bitmapData {
            fh.write(Data(bytesNoCopy: ptr, count: W * H * 4, deallocator: .none))
        }
    }
}

fh.closeFile()
proc.waitUntilExit()
if proc.terminationStatus != 0 { exit(proc.terminationStatus) }
print("Rendered diagram \(sceneId) (\(totalFrames)f) -> \(outMp4)")
