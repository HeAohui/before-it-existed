import AppKit
import Foundation

// EP05-Ultimate 30fps 2D Editorial Mechanism Diagram Renderer (Native CoreGraphics / PingFangSC)
// Usage: render_diagrams <scene_id> <duration_sec> <out_mp4>
let args = CommandLine.arguments
guard args.count >= 4 else {
    fputs("Usage: render_diagrams <scene_id> <dur_sec> <out_mp4>\n", stderr)
    exit(1)
}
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
let fTitle = NSFont(name: "PingFangSC-Semibold", size: 54) ?? NSFont.boldSystemFont(ofSize: 54)
let fLabel = NSFont(name: "PingFangSC-Medium", size: 38) ?? NSFont.systemFont(ofSize: 38, weight: .medium)
let fSmall = NSFont(name: "PingFangSC-Regular", size: 30) ?? NSFont.systemFont(ofSize: 30)
let fBig = NSFont(name: "PingFangSC-Semibold", size: 96) ?? NSFont.boldSystemFont(ofSize: 96)

let colGold = NSColor(calibratedRed: 0.97, green: 0.80, blue: 0.36, alpha: 1.0)
let colCyan = NSColor(calibratedRed: 0.48, green: 0.88, blue: 0.86, alpha: 1.0)
let colCoral = NSColor(calibratedRed: 0.95, green: 0.42, blue: 0.38, alpha: 1.0)
let colCream = NSColor(calibratedRed: 0.95, green: 0.93, blue: 0.86, alpha: 1.0)
let colMuted = NSColor(calibratedRed: 0.68, green: 0.80, blue: 0.80, alpha: 0.92)
let colBrick = NSColor(calibratedRed: 0.64, green: 0.28, blue: 0.22, alpha: 1.0)
let colWood = NSColor(calibratedRed: 0.68, green: 0.42, blue: 0.22, alpha: 1.0)
let colSteel = NSColor(calibratedRed: 0.52, green: 0.64, blue: 0.72, alpha: 1.0)

func drawText(_ s: String, x: CGFloat, y: CGFloat, w: CGFloat = 1400, h: CGFloat = 120, font: NSFont, color: NSColor, align: NSTextAlignment = .left) {
    let para = NSMutableParagraphStyle(); para.alignment = align
    NSAttributedString(string: s, attributes: [.font: font, .foregroundColor: color, .paragraphStyle: para])
        .draw(in: NSRect(x: x, y: y, width: w, height: h))
}

func drawArrow(_ x0: CGFloat, _ y0: CGFloat, _ x1: CGFloat, _ y1: CGFloat, color: NSColor, width: CGFloat = 6) {
    color.setStroke(); color.setFill()
    let p = NSBezierPath(); p.move(to: NSPoint(x: x0, y: y0)); p.line(to: NSPoint(x: x1, y: y1)); p.lineWidth = width; p.stroke()
    let ang = atan2(y1 - y0, x1 - x0), head: CGFloat = 22
    let tri = NSBezierPath()
    tri.move(to: NSPoint(x: x1, y: y1))
    tri.line(to: NSPoint(x: x1 + head * cos(ang + .pi * 0.82), y: y1 + head * sin(ang + .pi * 0.82)))
    tri.line(to: NSPoint(x: x1 + head * cos(ang - .pi * 0.82), y: y1 + head * sin(ang - .pi * 0.82)))
    tri.close(); tri.fill()
}

// Pre-render deep indigo-teal gouache backdrop once (matches EP09-Ultimate aesthetic!)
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
// Subtle architectural blueprint grid + warm dust motes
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

// Launch FFmpeg pipe to encode 30fps H.264 Rec.709 directly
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
        case "D01_brick_trap":
            drawText("原理剖面 · 砖石承重墙的物理极限（1891 莫纳德诺克大楼）", x: 100, y: 945, font: fTag, color: colMuted)
            let floors = Int(3 + round(13.0 * ease(min(1.0, p * 1.25))))
            let wallW = CGFloat(42.0 + 165.0 * ease(min(1.0, p * 1.25)))
            let bX: CGFloat = 280, bW: CGFloat = 620, floorH: CGFloat = 42
            let totalH = CGFloat(floors) * floorH
            // Interior warm room
            NSColor(calibratedRed: 0.16, green: 0.21, blue: 0.27, alpha: 1.0).setFill()
            NSRect(x: bX, y: 140, width: bW, height: totalH).fill()
            // Left & Right crushing brick walls thickening at base
            colBrick.setFill()
            NSColor(calibratedRed: 0.35, green: 0.14, blue: 0.10, alpha: 1.0).setStroke()
            let leftWall = NSBezierPath()
            leftWall.move(to: NSPoint(x: bX, y: 140))
            leftWall.line(to: NSPoint(x: bX + wallW, y: 140))
            leftWall.line(to: NSPoint(x: bX + 36, y: 140 + totalH))
            leftWall.line(to: NSPoint(x: bX, y: 140 + totalH))
            leftWall.close(); leftWall.fill(); leftWall.lineWidth = 3; leftWall.stroke()

            let rightWall = NSBezierPath()
            rightWall.move(to: NSPoint(x: bX + bW, y: 140))
            rightWall.line(to: NSPoint(x: bX + bW - wallW, y: 140))
            rightWall.line(to: NSPoint(x: bX + bW - 36, y: 140 + totalH))
            rightWall.line(to: NSPoint(x: bX + bW, y: 140 + totalH))
            rightWall.close(); rightWall.fill(); rightWall.lineWidth = 3; rightWall.stroke()

            // Floor slabs
            NSColor(calibratedRed: 0.85, green: 0.78, blue: 0.64, alpha: 0.6).setStroke()
            for fl in 1..<floors {
                let fy = 140 + CGFloat(fl) * floorH
                let l = NSBezierPath(); l.move(to: NSPoint(x: bX + 36, y: fy)); l.line(to: NSPoint(x: bX + bW - 36, y: fy)); l.lineWidth = 2; l.stroke()
            }
            // Gravity arrows pushing down
            drawArrow(bX + wallW * 0.45, 140 + totalH + 65, bX + wallW * 0.45, 140 + totalH + 10, color: colCoral, width: 7)
            drawArrow(bX + bW - wallW * 0.45, 140 + totalH + 65, bX + bW - wallW * 0.45, 140 + totalH + 10, color: colCoral, width: 7)
            // Right-side live telemetry readout
            drawText("\(floors) 层", x: 1060, y: 690, font: fBig, color: colGold)
            let meters = String(format: "%.1f 米", 0.4 + 1.4 * ease(min(1.0, p * 1.25)))
            drawText("底层砖墙厚度：\(meters)", x: 1060, y: 580, font: fTitle, color: colCoral)
            drawText("楼层越高 → 底层砖墙必须越厚", x: 1060, y: 470, font: fLabel, color: colCream)
            if p > 0.55 {
                drawText("16 层时一楼空间几乎被实心砖吃光！", x: 1060, y: 390, font: fLabel, color: colGold)
            }

        case "D02_yingxian_dougong":
            drawText("中国平行线 · 公元 1056 年 辽代山西应县木塔（柔性斗拱原理）", x: 100, y: 945, font: fTag, color: colMuted)
            let sway = CGFloat(sin(p * Double.pi * 5.0) * 18.0 * ease(min(1.0, p * 2.0)))
            // Layered pagoda tiers flexing gently like springs
            let baseY: CGFloat = 170
            for tier in 0..<5 {
                let ty = baseY + CGFloat(tier) * 115
                let tw = CGFloat(440 - tier * 52)
                let tx = 540 - tw / 2 + sway * CGFloat(tier + 1) * 0.22
                // Wooden core
                colWood.setFill(); NSColor(calibratedRed: 0.34, green: 0.18, blue: 0.08, alpha: 1.0).setStroke()
                let box = NSBezierPath(roundedRect: NSRect(x: tx + 35, y: ty, width: tw - 70, height: 85), xRadius: 6, yRadius: 6)
                box.fill(); box.lineWidth = 3; box.stroke()
                // Eaves
                NSColor(calibratedRed: 0.22, green: 0.28, blue: 0.34, alpha: 1.0).setFill()
                let roof = NSBezierPath()
                roof.move(to: NSPoint(x: tx - 28, y: ty + 78))
                roof.line(to: NSPoint(x: tx + tw + 28, y: ty + 78))
                roof.line(to: NSPoint(x: tx + tw - 20, y: ty + 115))
                roof.line(to: NSPoint(x: tx + 20, y: ty + 115))
                roof.close(); roof.fill()
                // Glowing golden dougong brackets under eaves
                colGold.setFill()
                for b in 0..<5 {
                    let bx = tx + 42 + CGFloat(b) * ((tw - 104) / 4.0)
                    NSRect(x: bx, y: ty + 64, width: 20, height: 14).fill()
                }
            }
            // Seismic wave arrows at base
            drawArrow(160, 210, 290, 210, color: colCoral, width: 7)
            drawText("地震横波", x: 140, y: 235, font: fSmall, color: colCoral)
            // Right telemetry
            drawText("67.31 米", x: 1060, y: 690, font: fBig, color: colGold)
            drawText("纯木榫卯 · 零铁钉 · 54 种斗拱", x: 1060, y: 585, font: fLabel, color: colCyan)
            drawText("受震时斗拱层层错动卸力，宛如柔性弹簧", x: 1060, y: 495, font: fLabel, color: colCream)
            drawText("屹立近千年不倒的东方木构奇迹", x: 1060, y: 420, font: fLabel, color: colGold)

        case "D03_otis_brake":
            drawText("1854 纽约水晶宫 · 奥蒂斯弹簧棘轮防坠闸（剖面原理）", x: 100, y: 945, font: fTag, color: colMuted)
            let snapped = p >= 0.36
            let dropPx: CGFloat = snapped ? CGFloat(38.0 * ease(min(1.0, (p - 0.36) / 0.14))) : 0.0
            let carY: CGFloat = 340 - dropPx
            // Left & right notched guide rails
            colSteel.setFill()
            NSRect(x: 360, y: 120, width: 42, height: 760).fill()
            NSRect(x: 840, y: 120, width: 42, height: 760).fill()
            for ny in stride(from: 140, to: 850, by: 48) {
                NSColor(calibratedRed: 0.06, green: 0.12, blue: 0.16, alpha: 1.0).setFill()
                NSRect(x: 382, y: ny, width: 22, height: 22).fill()
                NSRect(x: 838, y: ny, width: 22, height: 22).fill()
            }
            // Elevator platform
            colWood.setFill(); colGold.setStroke()
            let plat = NSBezierPath(roundedRect: NSRect(x: 420, y: carY, width: 402, height: 260), xRadius: 12, yRadius: 12)
            plat.fill(); plat.lineWidth = 4; plat.stroke()
            // Hoisting rope
            NSColor(calibratedRed: 0.88, green: 0.78, blue: 0.56, alpha: 1.0).setStroke()
            let rope = NSBezierPath(); rope.lineWidth = 10
            if !snapped {
                rope.move(to: NSPoint(x: 621, y: 890)); rope.line(to: NSPoint(x: 621, y: carY + 260)); rope.stroke()
            } else {
                rope.move(to: NSPoint(x: 621, y: 890)); rope.line(to: NSPoint(x: 621, y: 775)); rope.stroke()
                if p < 0.46 {
                    NSColor.white.setStroke()
                    let flash = NSBezierPath(); flash.move(to: NSPoint(x: 520, y: 760)); flash.line(to: NSPoint(x: 720, y: 760)); flash.lineWidth = 9; flash.stroke()
                }
            }
            // Wagon spring + locking iron teeth
            let toothOut: CGFloat = snapped ? CGFloat(38.0 * ease(min(1.0, (p - 0.36) / 0.12))) : 0.0
            let bow: CGFloat = snapped ? 0.0 : 34.0
            let spr = NSBezierPath()
            spr.move(to: NSPoint(x: 440 - toothOut, y: carY + 210))
            spr.curve(to: NSPoint(x: 802 + toothOut, y: carY + 210),
                      controlPoint1: NSPoint(x: 560, y: carY + 210 + bow),
                      controlPoint2: NSPoint(x: 680, y: carY + 210 + bow))
            (snapped ? colGold : colCyan).setStroke(); spr.lineWidth = 14; spr.stroke()
            // Right annotations
            if !snapped {
                drawText("吊绳紧绷", x: 1020, y: 660, font: fBig, color: colCyan)
                drawText("钢片弹簧被向上拉弯", x: 1020, y: 550, font: fLabel, color: colCream)
                drawText("两侧铁齿缩回，轿厢顺畅升降", x: 1020, y: 475, font: fLabel, color: colCream)
            } else {
                drawText("绳断锁死！", x: 1020, y: 660, font: fBig, color: colGold)
                drawText("弹簧瞬间弹直 → 铁齿死死咬入导轨", x: 1020, y: 550, font: fLabel, color: colCoral)
                drawText("下坠仅几厘米 · 零伤亡！", x: 1020, y: 475, font: fTitle, color: colGold)
            }

        case "D04_floor_inversion":
            drawText("1854 房产革命 · 安全电梯彻底颠覆楼层价值", x: 100, y: 945, font: fTag, color: colMuted)
            let flipped = p > 0.48
            // Left building: Before 1854
            drawText("1854 年前（爬楼梯时代）", x: 220, y: 810, font: fLabel, color: colMuted)
            for fl in 0..<6 {
                let fy = CGFloat(190 + fl * 96)
                let col = (fl == 1) ? colGold : (fl == 5 ? colCoral : NSColor(calibratedRed: 0.20, green: 0.28, blue: 0.34, alpha: 1.0))
                col.setFill()
                NSBezierPath(roundedRect: NSRect(x: 220, y: fy, width: 460, height: 82), xRadius: 10, yRadius: 10).fill()
                let lbl = (fl == 1) ? "2 楼 · 富豪首选（最贵）" : (fl == 5 ? "顶楼 · 穷人闷热阁楼（最便宜）" : "\(fl + 1) 楼")
                drawText(lbl, x: 245, y: fy + 16, w: 420, h: 52, font: fSmall, color: (fl == 1 ? NSColor.black : colCream))
            }
            // Right building: After 1854
            if flipped {
                let a = ease(min(1.0, (p - 0.48) / 0.25))
                drawArrow(730, 480, 960, 480, color: colGold, width: 8)
                drawText("安全电梯诞生", x: 745, y: 510, w: 230, font: fSmall, color: colGold, align: .center)
                drawText("1854 年后（电梯时代）", x: 1040, y: 810, font: fLabel, color: colGold)
                for fl in 0..<6 {
                    let fy = CGFloat(190 + fl * 96)
                    let col = (fl == 5) ? colGold.withAlphaComponent(a) : NSColor(calibratedRed: 0.20, green: 0.28, blue: 0.34, alpha: a)
                    col.setFill()
                    NSBezierPath(roundedRect: NSRect(x: 1040, y: fy, width: 560, height: 82), xRadius: 10, yRadius: 10).fill()
                    let lbl = (fl == 5) ? "顶楼 · 天价空中豪宅 Penthouse！" : "\(fl + 1) 楼（越往上越贵）"
                    drawText(lbl, x: 1065, y: fy + 16, w: 510, h: 52, font: fSmall, color: (fl == 5 ? NSColor.black : colCream))
                }
            }

        case "D05_curtain_wall":
            drawText("1885 芝加哥 · 承重砖墙 vs 钢铁骨架 + 轻质幕墙", x: 100, y: 945, font: fTag, color: colMuted)
            // Left: Thick load-bearing masonry
            drawText("传统砖石承重墙", x: 220, y: 810, font: fTitle, color: colCoral)
            colBrick.setFill()
            NSRect(x: 200, y: 170, width: 170, height: 600).fill()
            NSRect(x: 610, y: 170, width: 170, height: 600).fill()
            NSColor(calibratedRed: 0.10, green: 0.14, blue: 0.18, alpha: 1.0).setFill()
            NSRect(x: 370, y: 170, width: 240, height: 600).fill()
            drawText("1.8米厚墙吃光空间", x: 210, y: 110, font: fSmall, color: colCoral)

            // Right: Sleek Steel Birdcage Skeleton + Glass Curtain Wall
            drawText("钢铁骨架 + 玻璃幕墙", x: 1060, y: 810, font: fTitle, color: colCyan)
            let rise = ease(min(1.0, p * 1.3))
            let sh = CGFloat(600.0 * rise)
            // Glowing glass curtain interior
            NSColor(calibratedRed: 0.32, green: 0.68, blue: 0.78, alpha: 0.32).setFill()
            NSRect(x: 1040, y: 170, width: 620, height: sh).fill()
            // Steel I-beams
            colGold.setFill()
            for cx in [1040, 1245, 1450, 1644] {
                NSRect(x: CGFloat(cx), y: 170.0, width: 16.0, height: sh).fill()
            }
            for fy in stride(from: 170, through: 170 + Int(sh), by: 120) {
                NSRect(x: 1040, y: fy, width: 620, height: 14).fill()
            }
            drawText("内部钢架承重 · 落地玻璃洒满阳光", x: 1060, y: 110, font: fSmall, color: colCyan)

        default: // D06_wind_damper
            drawText("百层超高层 · 抗风调谐质量阻尼器（TMD）与 828 米 Y 形核心筒", x: 100, y: 945, font: fTag, color: colMuted)
            let windPhase = p * Double.pi * 4.5
            let sway = CGFloat(sin(windPhase) * 24.0)
            // Tower outline swaying gently
            NSColor(calibratedRed: 0.24, green: 0.36, blue: 0.44, alpha: 0.85).setFill()
            colCyan.setStroke()
            let tower = NSBezierPath()
            tower.move(to: NSPoint(x: 420, y: 140))
            tower.line(to: NSPoint(x: 720, y: 140))
            tower.line(to: NSPoint(x: 650 + sway, y: 830))
            tower.line(to: NSPoint(x: 490 + sway, y: 830))
            tower.close(); tower.fill(); tower.lineWidth = 4; tower.stroke()
            // Giant golden pendulum damper swinging OPPOSITE to wind!
            let pivotX = 570 + sway, pivotY: CGFloat = 780
            let ballX = pivotX - sway * 2.1, ballY: CGFloat = 600
            colCream.setStroke()
            let cable = NSBezierPath(); cable.move(to: NSPoint(x: pivotX, y: pivotY)); cable.line(to: NSPoint(x: ballX, y: ballY)); cable.lineWidth = 6; cable.stroke()
            colGold.setFill()
            NSBezierPath(ovalIn: NSRect(x: ballX - 58, y: ballY - 58, width: 116, height: 116)).fill()
            // Wind arrows hitting left side
            for wy in [420, 560, 700] {
                let off = CGFloat(sin(windPhase + Double(wy)) * 18.0)
                drawArrow(160 + off, CGFloat(wy), 390 + off, CGFloat(wy), color: colCyan, width: 6)
            }
            drawText("高空强风", x: 150, y: 745, font: fLabel, color: colCyan)
            // Right telemetry
            drawText("828 米", x: 1040, y: 690, font: fBig, color: colGold)
            drawText("百吨黄金钢球反向摆动 → 抵消大楼摇晃", x: 1040, y: 580, font: fLabel, color: colCream)
            drawText("哈利法塔 Y 形阶梯核心筒 → 打散高空旋涡风", x: 1040, y: 495, font: fLabel, color: colCyan)
            drawText("双层高速电梯：10 米 / 秒直冲云端", x: 1040, y: 410, font: fLabel, color: colGold)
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
