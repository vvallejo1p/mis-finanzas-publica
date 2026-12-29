// Dibuja el ícono de la app (1024x1024 PNG): fondo azul redondeado + barras + línea de tendencia.
// Uso: icono <salida.png>
import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

let S: CGFloat = 1024
let ctx = CGContext(data: nil, width: Int(S), height: Int(S), bitsPerComponent: 8, bytesPerRow: 0,
                    space: CGColorSpace(name: CGColorSpace.sRGB)!,
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
func rgb(_ h: UInt32, _ a: CGFloat = 1) -> CGColor {
    CGColor(srgbRed: CGFloat((h >> 16) & 255) / 255, green: CGFloat((h >> 8) & 255) / 255,
            blue: CGFloat(h & 255) / 255, alpha: a)
}

// Plantilla de íconos de macOS: 824px de cuadro con radio ~185 dentro del lienzo de 1024.
let caja = CGRect(x: 100, y: 100, width: 824, height: 824)
let forma = CGPath(roundedRect: caja, cornerWidth: 185, cornerHeight: 185, transform: nil)

ctx.saveGState()
ctx.setShadow(offset: CGSize(width: 0, height: -10), blur: 28, color: rgb(0x000000, 0.30))
ctx.addPath(forma); ctx.setFillColor(rgb(0x1c5cab)); ctx.fillPath()
ctx.restoreGState()

ctx.saveGState()
ctx.addPath(forma); ctx.clip()
let grad = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB),
                      colors: [rgb(0x3987e5), rgb(0x184f95)] as CFArray, locations: [0, 1])!
ctx.drawLinearGradient(grad, start: CGPoint(x: 0, y: 924), end: CGPoint(x: 0, y: 100), options: [])

// Barras (de abajo hacia arriba en coordenadas de CoreGraphics).
let base: CGFloat = 270, ancho: CGFloat = 120, r: CGFloat = 26
let barras: [(x: CGFloat, h: CGFloat, a: CGFloat)] = [(250, 190, 0.55), (452, 300, 0.75), (654, 430, 1.0)]
for b in barras {
    let rect = CGRect(x: b.x, y: base, width: ancho, height: b.h)
    ctx.addPath(CGPath(roundedRect: rect, cornerWidth: r, cornerHeight: r, transform: nil))
    ctx.setFillColor(rgb(0xffffff, b.a)); ctx.fillPath()
}
// Línea base
ctx.setFillColor(rgb(0xffffff, 0.9))
ctx.fill(CGRect(x: 220, y: base - 30, width: 584, height: 14))

// Tendencia naranja con punto final.
ctx.setStrokeColor(rgb(0xeb6834)); ctx.setLineWidth(34); ctx.setLineCap(.round); ctx.setLineJoin(.round)
ctx.move(to: CGPoint(x: 250, y: 560)); ctx.addLine(to: CGPoint(x: 470, y: 650)); ctx.addLine(to: CGPoint(x: 600, y: 620))
ctx.addLine(to: CGPoint(x: 770, y: 790)); ctx.strokePath()
ctx.setFillColor(rgb(0xeb6834)); ctx.fillEllipse(in: CGRect(x: 735, y: 755, width: 70, height: 70))
ctx.setFillColor(rgb(0xffffff)); ctx.fillEllipse(in: CGRect(x: 756, y: 776, width: 28, height: 28))
ctx.restoreGState()

let url = URL(fileURLWithPath: CommandLine.arguments[1])
let dest = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(dest, ctx.makeImage()!, nil)
CGImageDestinationFinalize(dest)
