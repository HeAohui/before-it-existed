import AppKit
import CoreGraphics
import Foundation

// Compiled 30fps 2D Navigation Mechanism Diagram Renderer for EP07 (EP10-Benchmark)
// Usage: render_diagrams <diagram_id> <duration_sec> <out_mp4>

let args = CommandLine.arguments
guard args.count >= 4, let duration = Double(args[2]) else {
    fputs("Usage: render_diagrams <diagram_id> <duration_sec> <out_mp4>\n", stderr)
    exit(1)
}
let diagId = args[1]
let outMp4 = args[3]
let fps = 30
let totalFrames = max(1, Int(round(duration * Double(fps))))
let W = 1920
let H = 1080

func col(_ r: CGFloat, _ g: CGFloat, _ b: CGFloat, _ a: CGFloat = 1.0) -> CGColor {
    CGColor(colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!, components: [r, g, b, a])!
}

func drawText(_ ctx: CGContext, _ str: String, x: CGFloat, y: CGFloat, size: CGFloat,
              color: NSColor = .white, bold: Bool = true, center: Bool = false) {
    let nsCtx = NSGraphicsContext(cgContext: ctx, flipped: false)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = nsCtx
    let font = bold
        ? (NSFont(name: "PingFangSC-Semibold", size: size) ?? NSFont.boldSystemFont(ofSize: size))
        : (NSFont(name: "PingFangSC-Regular", size: size) ?? NSFont.systemFont(ofSize: size))
    let attrs: [NSAttributedString.Key: Any] = [.font: font, .foregroundColor: color]
    let astr = NSAttributedString(string: str, attributes: attrs)
    let sz = astr.size()
    let dx = center ? (x - sz.width / 2.0) : x
    astr.draw(at: NSPoint(x: dx, y: y))
    NSGraphicsContext.restoreGraphicsState()
}

func drawBg(_ ctx: CGContext, _ headerTitle: String) {
    let cs = CGColorSpace(name: CGColorSpace.sRGB)!
    let grad = CGGradient(colorsSpace: cs, colors: [
        col(0.05, 0.11, 0.17, 1.0),
        col(0.08, 0.19, 0.25, 1.0)
    ] as CFArray, locations: [0.0, 1.0])!
    ctx.drawLinearGradient(grad, start: CGPoint(x: 0, y: CGFloat(H)), end: CGPoint(x: CGFloat(W), y: 0), options: [])

    // Subtle nautical grid
    ctx.setStrokeColor(col(0.55, 0.80, 0.90, 0.08))
    ctx.setLineWidth(1.0)
    for gx in stride(from: 80, to: W, by: 80) {
        ctx.move(to: CGPoint(x: CGFloat(gx), y: 0))
        ctx.addLine(to: CGPoint(x: CGFloat(gx), y: CGFloat(H)))
    }
    for gy in stride(from: 80, to: H, by: 80) {
        ctx.move(to: CGPoint(x: 0, y: CGFloat(gy)))
        ctx.addLine(to: CGPoint(x: CGFloat(W), y: CGFloat(gy)))
    }
    ctx.strokePath()

    // Top-left schematic badge (EP10 Fact Discipline: always labeled 原理示意图)
    drawText(ctx, "\(headerTitle)（原理示意图）", x: 76, y: CGFloat(H) - 86, size: 28,
             color: NSColor(red: 0.78, green: 0.90, blue: 0.96, alpha: 0.92), bold: true, center: false)
}

func renderFrame(_ ctx: CGContext, _ diag: String, _ p: CGFloat) {
    let gold = NSColor(red: 1.0, green: 0.85, blue: 0.35, alpha: 1.0)
    let cyan = NSColor(red: 0.45, green: 0.90, blue: 1.0, alpha: 1.0)
    let coral = NSColor(red: 1.0, green: 0.46, blue: 0.42, alpha: 1.0)
    let mint = NSColor(red: 0.45, green: 0.95, blue: 0.68, alpha: 1.0)

    switch diag {
    case "D01_swell_refraction":
        drawBg(ctx, "波利尼西亚木棍海图 · 岛屿海浪折射导航")
        drawText(ctx, "大洋涌浪撞上岛屿产生折射干涉 → 30 海里外感知岛屿方向", x: 960, y: 905, size: 40, color: gold, center: true)

        // Incoming parallel ocean swells from left
        let phase = p * 260.0
        ctx.setStrokeColor(col(0.40, 0.85, 1.0, 0.62))
        ctx.setLineWidth(4.0)
        for i in 0..<9 {
            let x = 160.0 + CGFloat(i) * 120.0 + (phase.truncatingRemainder(dividingBy: 120.0))
            if x < 1020 {
                ctx.move(to: CGPoint(x: x, y: 260))
                ctx.addLine(to: CGPoint(x: x, y: 800))
            }
        }
        ctx.strokePath()

        // Island coral speck
        let ix: CGFloat = 1040, iy: CGFloat = 530
        ctx.setFillColor(col(0.85, 0.72, 0.42, 0.95))
        ctx.fillEllipse(in: CGRect(x: ix - 58, y: iy - 58, width: 116, height: 116))
        ctx.setFillColor(col(0.24, 0.62, 0.36, 0.95))
        ctx.fillEllipse(in: CGRect(x: ix - 36, y: iy - 36, width: 72, height: 72))
        drawText(ctx, "目标岛屿", x: ix, y: iy - 102, size: 28, color: .white, center: true)

        // Refracted concentric arcs around island
        ctx.setStrokeColor(col(1.0, 0.84, 0.35, 0.85))
        ctx.setLineWidth(3.5)
        for k in 1...5 {
            let rad = CGFloat(k) * 76.0 + (phase.truncatingRemainder(dividingBy: 76.0))
            ctx.addArc(center: CGPoint(x: ix, y: iy), radius: rad, startAngle: -1.15, endAngle: 1.15, clockwise: false)
            ctx.strokePath()
        }

        // Canoe at 30 nautical miles feeling the cross-swell
        let cx: CGFloat = 1480, cy: CGFloat = 530 + sin(p * 14.0) * 14.0
        ctx.saveGState()
        ctx.translateBy(x: cx, y: cy)
        ctx.rotate(by: sin(p * 14.0) * 0.08)
        ctx.setFillColor(col(0.76, 0.48, 0.24, 1.0))
        ctx.fill(CGRect(x: -70, y: -16, width: 140, height: 32))
        ctx.restoreGState()
        drawText(ctx, "独木舟平躺感知船体晃动", x: 1480, y: 440, size: 30, color: cyan, center: true)
        drawText(ctx, "提前 30 海里锁定看不见的小岛", x: 1480, y: 392, size: 26, color: .white, bold: false, center: true)

    case "D02_latitude_angle":
        drawBg(ctx, "郑和牵星板 / 欧洲六分仪 · 测星高定纬度")
        drawText(ctx, "北极星仰角 θ = 当地地理纬度（只定南北，不定东西！）", x: 960, y: 905, size: 40, color: gold, center: true)

        // Horizon line
        ctx.setStrokeColor(col(0.45, 0.82, 0.96, 0.85))
        ctx.setLineWidth(4.0)
        ctx.move(to: CGPoint(x: 240, y: 300))
        ctx.addLine(to: CGFloat(W) - 240 > 0 ? CGPoint(x: 1680, y: 300) : CGPoint(x: 1680, y: 300))
        ctx.strokePath()
        drawText(ctx, "海平面地平线", x: 1520, y: 252, size: 28, color: cyan, center: true)

        // Observer ship on left
        let ox: CGFloat = 420, oy: CGFloat = 300
        ctx.setFillColor(col(0.85, 0.62, 0.34, 1.0))
        ctx.fill(CGRect(x: ox - 55, y: oy - 14, width: 110, height: 28))
        drawText(ctx, "航海船", x: ox, y: oy - 56, size: 28, color: .white, center: true)

        // Polaris star on top right, angle animates smoothly 24° -> 42°
        let deg: CGFloat = 24.0 + 18.0 * min(1.0, p * 1.15)
        let rad = deg * .pi / 180.0
        let dist: CGFloat = 780.0
        let sx = ox + cos(rad) * dist
        let sy = oy + sin(rad) * dist

        // Sight line
        ctx.setStrokeColor(col(1.0, 0.86, 0.36, 0.92))
        ctx.setLineWidth(4.5)
        ctx.setLineDash(phase: 0, lengths: [14, 10])
        ctx.move(to: CGPoint(x: ox, y: oy))
        ctx.addLine(to: CGPoint(x: sx, y: sy))
        ctx.strokePath()
        ctx.setLineDash(phase: 0, lengths: [])

        // Angle arc
        ctx.setStrokeColor(col(0.45, 0.95, 0.68, 0.95))
        ctx.setLineWidth(5.0)
        ctx.addArc(center: CGPoint(x: ox, y: oy), radius: 190, startAngle: 0, endAngle: rad, clockwise: false)
        ctx.strokePath()

        // Star glow
        ctx.setFillColor(col(1.0, 0.95, 0.55, 1.0))
        ctx.fillEllipse(in: CGRect(x: sx - 18, y: sy - 18, width: 36, height: 36))
        drawText(ctx, "北极星 / 正午太阳", x: sx, y: sy + 30, size: 30, color: gold, center: true)

        drawText(ctx, String(format: "仰角 θ = %.1f° → 北纬 %.1f°", Double(deg), Double(deg)),
                 x: ox + 360, y: oy + 76, size: 34, color: mint, center: false)
        drawText(ctx, "盲区：同一条纬线上偏东 500 公里还是偏西 500 公里，仰角完全一样！",
                 x: 960, y: 185, size: 30, color: coral, center: true)

    case "D03_time_to_longitude":
        drawBg(ctx, "经度时钟定律 · 地球自转 15° / 小时")
        drawText(ctx, "360° ÷ 24 小时 = 15° / 小时 → 对比两地时间差即可算出经度！", x: 960, y: 905, size: 38, color: gold, center: true)

        // Earth circle in center-left
        let ex: CGFloat = 580, ey: CGFloat = 510, er: CGFloat = 230
        ctx.setFillColor(col(0.12, 0.34, 0.54, 0.95))
        ctx.fillEllipse(in: CGRect(x: ex - er, y: ey - er, width: er * 2, height: er * 2))
        ctx.setStrokeColor(col(0.50, 0.88, 1.0, 0.9))
        ctx.setLineWidth(4.0)
        ctx.strokeEllipse(in: CGRect(x: ex - er, y: ey - er, width: er * 2, height: er * 2))

        // Rotating meridian lines
        let rot = p * 2.0 * .pi * 0.25
        for k in 0..<8 {
            let a = CGFloat(k) * .pi / 4.0 + rot
            let dx = cos(a) * er
            let dy = sin(a) * er
            ctx.setStrokeColor(k == 0 ? col(1.0, 0.85, 0.35, 0.95) : col(0.60, 0.88, 1.0, 0.35))
            ctx.setLineWidth(k == 0 ? 5.0 : 2.0)
            ctx.move(to: CGPoint(x: ex, y: ey))
            ctx.addLine(to: CGPoint(x: ex + dx, y: ey + dy))
            ctx.strokePath()
        }
        drawText(ctx, "北极俯视地球自转", x: ex, y: ey - er - 56, size: 30, color: cyan, center: true)

        // Right comparison panel: London clock vs Local noon
        let hrs = 1.0 + 3.0 * min(1.0, p * 1.1)
        let lonDeg = hrs * 15.0
        ctx.setFillColor(col(0.08, 0.16, 0.24, 0.92))
        ctx.fill(CGRect(x: 960, y: 310, width: 780, height: 400))
        ctx.setStrokeColor(col(1.0, 0.85, 0.35, 0.7))
        ctx.setLineWidth(3.0)
        ctx.stroke(CGRect(x: 960, y: 310, width: 780, height: 400))

        drawText(ctx, "当地正午（太阳最高）：12:00", x: 1020, y: 625, size: 34, color: .white, center: false)
        drawText(ctx, String(format: "船上伦敦母港时间：%.1f 小时后", Double(hrs)), x: 1020, y: 545, size: 34, color: cyan, center: false)
        drawText(ctx, String(format: "时间差 %.1f 小时 × 15° = 西经 %.1f°", Double(hrs), Double(lonDeg)),
                 x: 1020, y: 445, size: 36, color: gold, center: false)
        drawText(ctx, "前提：船上那块钟在惊涛骇浪里必须一秒不差！", x: 1020, y: 355, size: 28, color: coral, center: false)

    case "D04_pendulum_vs_h1":
        drawBg(ctx, "1735 哈里森 H1 · 双平衡摆抗船体颠簸")
        drawText(ctx, "普通摆钟遇浪停摆 vs 哈里森反向耦合双平衡摆抵消晃动", x: 960, y: 905, size: 38, color: gold, center: true)

        let rock = sin(p * 16.0) * 0.24

        // Left: Pendulum clock going haywire
        ctx.setFillColor(col(0.18, 0.10, 0.12, 0.90))
        ctx.fill(CGRect(x: 160, y: 240, width: 720, height: 590))
        ctx.setStrokeColor(col(1.0, 0.46, 0.42, 0.85))
        ctx.setLineWidth(3.0)
        ctx.stroke(CGRect(x: 160, y: 240, width: 720, height: 590))
        drawText(ctx, "普通重力摆钟（海上失灵）", x: 520, y: 760, size: 34, color: coral, center: true)

        ctx.saveGState()
        ctx.translateBy(x: 520, y: 660)
        ctx.rotate(by: rock * 2.1)
        ctx.setStrokeColor(col(1.0, 0.55, 0.50, 1.0))
        ctx.setLineWidth(8.0)
        ctx.move(to: .zero)
        ctx.addLine(to: CGPoint(x: 0, y: -260))
        ctx.strokePath()
        ctx.setFillColor(col(1.0, 0.72, 0.35, 1.0))
        ctx.fillEllipse(in: CGRect(x: -36, y: -296, width: 72, height: 72))
        ctx.restoreGState()
        drawText(ctx, "船一摇晃，重力摆立刻乱摆停走", x: 520, y: 285, size: 28, color: .white, bold: false, center: true)

        // Right: Harrison H1 dual counter-coupled brass balances
        ctx.setFillColor(col(0.08, 0.18, 0.16, 0.90))
        ctx.fill(CGRect(x: 1040, y: 240, width: 720, height: 590))
        ctx.setStrokeColor(col(0.45, 0.95, 0.68, 0.85))
        ctx.setLineWidth(3.0)
        ctx.stroke(CGRect(x: 1040, y: 240, width: 720, height: 590))
        drawText(ctx, "哈里森 H1 双平衡摆（稳如泰山）", x: 1400, y: 760, size: 34, color: mint, center: true)

        let osc = sin(p * 22.0) * 0.22
        for (bx, sign) in [(CGFloat(1280), CGFloat(1.0)), (CGFloat(1520), CGFloat(-1.0))] {
            ctx.saveGState()
            ctx.translateBy(x: bx, y: 520)
            ctx.rotate(by: osc * sign)
            ctx.setStrokeColor(col(1.0, 0.84, 0.35, 1.0))
            ctx.setLineWidth(10.0)
            ctx.move(to: CGPoint(x: 0, y: -150))
            ctx.addLine(to: CGPoint(x: 0, y: 150))
            ctx.strokePath()
            ctx.setFillColor(col(0.95, 0.76, 0.28, 1.0))
            ctx.fillEllipse(in: CGRect(x: -24, y: 126, width: 48, height: 48))
            ctx.fillEllipse(in: CGRect(x: -24, y: -174, width: 48, height: 48))
            ctx.restoreGState()
        }
        // Linking springs
        ctx.setStrokeColor(col(0.45, 0.95, 0.68, 0.9))
        ctx.setLineWidth(4.0)
        ctx.move(to: CGPoint(x: 1280, y: 520))
        ctx.addLine(to: CGPoint(x: 1520, y: 520))
        ctx.strokePath()
        drawText(ctx, "两根摆杆反向耦合，外力颠簸互相抵消！", x: 1400, y: 285, size: 28, color: .white, bold: false, center: true)

    case "D05_h4_error_budget":
        drawBg(ctx, "1761 跨大西洋实测 · H4 怀表级精度碾压红线")
        drawText(ctx, "81 天跨大西洋至牙买加：H4 仅误差 5 秒（≈ 1 海里）！", x: 960, y: 905, size: 40, color: gold, center: true)

        let prog = min(1.0, p * 1.25)
        // Bar 1: Parliament 1714 Limit (120 seconds = 0.5 degree = 30 nautical miles)
        drawText(ctx, "1714 国会悬赏最高允许误差（0.5° ≈ 30 海里）", x: 220, y: 715, size: 32, color: .white, center: false)
        ctx.setFillColor(col(1.0, 0.46, 0.42, 0.85))
        ctx.fill(CGRect(x: 220, y: 615, width: 1280.0 * prog, height: 78))
        drawText(ctx, "120 秒", x: 220 + 1280.0 * prog + 24, y: 635, size: 36, color: coral, center: false)

        // Bar 2: H4 Actual Error (5 seconds = ~1 nautical mile!)
        drawText(ctx, "1761 哈里森 H4 实测误差（81 天暴风雨航行后）", x: 220, y: 485, size: 32, color: mint, center: false)
        let h4w = max(54.0, (1280.0 * 5.0 / 120.0) * prog)
        ctx.setFillColor(col(0.45, 0.95, 0.68, 0.95))
        ctx.fill(CGRect(x: 220, y: 385, width: h4w, height: 78))
        drawText(ctx, "仅 5 秒！（精准度超标 24 倍）", x: 220 + h4w + 26, y: 405, size: 38, color: gold, center: false)

        drawText(ctx, "尺寸：仅 13 厘米银质大怀表 · 彻底击败全欧洲天文派", x: 960, y: 245, size: 32, color: cyan, center: true)

    case "D06_gps_trilateration":
        drawBg(ctx, "现代 GPS 卫星星座 · 四星原子钟光速交会定位")
        drawText(ctx, "4 颗卫星广播纳秒级原子钟时间戳 → 算出光速距离交会点", x: 960, y: 905, size: 38, color: gold, center: true)

        // Earth arc at bottom
        ctx.setFillColor(col(0.11, 0.30, 0.48, 0.92))
        ctx.fillEllipse(in: CGRect(x: 420, y: -380, width: 1080, height: 760))
        ctx.setStrokeColor(col(0.45, 0.88, 1.0, 0.9))
        ctx.setLineWidth(4.0)
        ctx.strokeEllipse(in: CGRect(x: 420, y: -380, width: 1080, height: 760))

        // Phone receiver point on Earth surface
        let px: CGFloat = 960, py: CGFloat = 380
        ctx.setFillColor(col(0.25, 0.72, 1.0, 1.0))
        ctx.fillEllipse(in: CGRect(x: px - 20, y: py - 20, width: 40, height: 40))
        drawText(ctx, "你的手机（蓝点定位）", x: px, y: py - 68, size: 30, color: .white, center: true)

        // 4 Satellites in orbit
        let sats: [(CGFloat, CGFloat, String)] = [
            (360, 740, "卫星 1 (原子钟)"),
            (740, 810, "卫星 2 (原子钟)"),
            (1180, 810, "卫星 3 (原子钟)"),
            (1560, 740, "卫星 4 (校时差)")
        ]
        for (idx, (sx, sy, lbl)) in sats.enumerated() {
            // Signal beam + traveling light pulse
            ctx.setStrokeColor(col(1.0, 0.85, 0.35, 0.50))
            ctx.setLineWidth(3.0)
            ctx.setLineDash(phase: 0, lengths: [10, 10])
            ctx.move(to: CGPoint(x: sx, y: sy))
            ctx.addLine(to: CGPoint(x: px, y: py))
            ctx.strokePath()
            ctx.setLineDash(phase: 0, lengths: [])

            let tPulse = (p * 2.2 + CGFloat(idx) * 0.22).truncatingRemainder(dividingBy: 1.0)
            let bx = sx + (px - sx) * tPulse
            let by = sy + (py - sy) * tPulse
            ctx.setFillColor(col(0.45, 0.95, 0.68, 1.0))
            ctx.fillEllipse(in: CGRect(x: bx - 10, y: by - 10, width: 20, height: 20))

            // Satellite body
            ctx.setFillColor(col(0.92, 0.82, 0.44, 1.0))
            ctx.fill(CGRect(x: sx - 26, y: sy - 14, width: 52, height: 28))
            drawText(ctx, lbl, x: sx, y: sy + 24, size: 24, color: cyan, center: true)
        }
        drawText(ctx, "距离 = 光速 c × 信号飞行时间 Δt（精度达米级）", x: 960, y: 215, size: 32, color: mint, center: true)

    default:
        drawBg(ctx, "航海导航原理")
    }
}

let pipe = Pipe()
let proc = Process()
proc.executableURL = URL(fileURLWithPath: "/opt/homebrew/bin/ffmpeg")
proc.arguments = [
    "-y", "-v", "error",
    "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "\(W)x\(H)", "-r", "\(fps)", "-i", "pipe:0",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    outMp4
]
proc.standardInput = pipe
try! proc.run()

let cs = CGColorSpace(name: CGColorSpace.sRGB)!
let bpr = W * 4
let buf = UnsafeMutablePointer<UInt8>.allocate(capacity: bpr * H)
defer { buf.deallocate() }

let ctx = CGContext(data: buf, width: W, height: H, bitsPerComponent: 8, bytesPerRow: bpr,
                    space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!

let handle = pipe.fileHandleForWriting
for f in 0..<totalFrames {
    let p = totalFrames > 1 ? CGFloat(f) / CGFloat(totalFrames - 1) : 1.0
    renderFrame(ctx, diagId, p)
    let data = Data(bytesNoCopy: buf, count: bpr * H, deallocator: .none)
    handle.write(data)
}
handle.closeFile()
proc.waitUntilExit()
if proc.terminationStatus != 0 {
    fputs("ffmpeg failed for \(diagId)\n", stderr)
    exit(1)
}
