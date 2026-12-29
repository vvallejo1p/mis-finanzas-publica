// OCR local con Vision (macOS). No usa internet.
// Uso: ocr <archivo.pdf> [escala] [franjas]   (3 y 1 por defecto; otros sirven para releer lo que no cuadró)
//      ocr <archivo.pdf> texto   (usa el texto del propio PDF, si lo trae; exacto, sin OCR)
// Salida (stdout), una línea por texto reconocido:
//   pagina \t x \t y \t ancho \t alto \t texto
// Coordenadas normalizadas 0..1 con origen arriba-izquierda.
// Números de tarjeta (16 dígitos), CLABEs (18) y cuentas Santander se enmascaran
// antes de salir, dejando solo los últimos 4 dígitos.
import Foundation
import Vision
import PDFKit

func mask(_ s: String) -> String {
    var out = s
    let patterns = [
        #"\b(?:\d[ -]?){15}\d\b"#,          // tarjeta
        #"\b\d{18}\b"#,                     // CLABE
        #"\b\d{2}-\d{8}-\d\b"#,             // cuenta Santander 60-12345678-9
    ]
    for p in patterns {
        let re = try! NSRegularExpression(pattern: p)
        let ns = out as NSString
        var result = ""
        var last = 0
        for m in re.matches(in: out, range: NSRange(location: 0, length: ns.length)) {
            result += ns.substring(with: NSRange(location: last, length: m.range.location - last))
            let digits = ns.substring(with: m.range).filter(\.isNumber)
            result += "****" + String(digits.suffix(4))
            last = m.range.location + m.range.length
        }
        result += ns.substring(from: last)
        out = result
    }
    return out
}

guard CommandLine.arguments.count > 1,
      let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1])) else {
    FileHandle.standardError.write("uso: ocr <archivo.pdf>\n".data(using: .utf8)!)
    exit(1)
}
if doc.isLocked {
    FileHandle.standardError.write("el PDF tiene contraseña\n".data(using: .utf8)!)
    exit(3)
}

// Texto propio del PDF: junta letras en cajas y corta donde hay un hueco de columna.
if CommandLine.arguments.count > 2 && CommandLine.arguments[2] == "texto" {
    for pi in 0..<doc.pageCount {
        let page = doc.page(at: pi)!, m = page.bounds(for: .mediaBox)
        let s = (page.string ?? "") as NSString
        var texto = "", caja = CGRect.null
        func soltar() {
            let t = mask(texto.trimmingCharacters(in: .whitespacesAndNewlines)).replacingOccurrences(of: "\t", with: " ")
            if !t.isEmpty && !caja.isNull {
                print(String(format: "%d\t%.4f\t%.4f\t%.4f\t%.4f\t", pi + 1, (caja.minX - m.minX) / m.width,
                             1 - (caja.maxY - m.minY) / m.height, caja.width / m.width, caja.height / m.height) + t)
            }
            texto = ""; caja = .null
        }
        var saltos = 0   // characterBounds no cuenta los saltos de línea de page.string
        for i in 0..<s.length {
            let ch = s.substring(with: NSRange(location: i, length: 1))
            if ch.rangeOfCharacter(from: .newlines) != nil { soltar(); saltos += 1; continue }
            if ch == " " { texto += ch; continue }
            let b = page.characterBounds(at: i - saltos)
            if !caja.isNull && (b.minX - caja.maxX > 9 || b.minX < caja.maxX - 6 || abs(b.midY - caja.midY) > 4) { soltar() }
            texto += ch; caja = caja.union(b)
        }
        soltar()
    }
    exit(0)
}

let franjas = CommandLine.arguments.count > 3 ? max(1, Int(CommandLine.arguments[3]) ?? 1) : 1

for pi in 0..<doc.pageCount {
    let page = doc.page(at: pi)!
    let bounds = page.bounds(for: .mediaBox)
    let scale = CGFloat(CommandLine.arguments.count > 2 ? Double(CommandLine.arguments[2]) ?? 3 : 3)   // 3 = ~216 dpi
    let w = Int(bounds.width * scale), h = Int(bounds.height * scale)
    let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                        space: CGColorSpaceCreateDeviceRGB(),
                        bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
    ctx.setFillColor(.white)
    ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
    ctx.scaleBy(x: scale, y: scale)
    page.draw(with: .mediaBox, to: ctx)

    // Con franjas > 1 se lee la página por partes (con traslape): Vision pierde montos en
    // páginas muy llenas. Un texto cortado por el borde se toma de la franja donde sale completo.
    let imagen = ctx.makeImage()!
    let alto = 1.0 / Double(franjas), extra = franjas > 1 ? 0.02 : 0.0
    for fi in 0..<franjas {
        let y0 = max(0, Double(fi) * alto - extra), y1 = min(1, Double(fi + 1) * alto + extra)
        let recorte = CGRect(x: 0, y: (y0 * Double(h)).rounded(), width: Double(w), height: ((y1 - y0) * Double(h)).rounded())
        let req = VNRecognizeTextRequest()
        req.recognitionLevel = .accurate
        req.recognitionLanguages = ["es-MX", "es-ES", "en-US"]
        req.usesLanguageCorrection = false   // no "corregir" montos ni nombres de comercios
        do {
            try VNImageRequestHandler(cgImage: imagen.cropping(to: recorte)!).perform([req])
        } catch {
            FileHandle.standardError.write("error OCR pág \(pi + 1): \(error)\n".data(using: .utf8)!)
            exit(2)
        }
        for o in req.results ?? [] {
            guard let c = o.topCandidates(1).first else { continue }
            let b = o.boundingBox
            let y = y0 + (1 - b.maxY) * (y1 - y0), hh = b.height * (y1 - y0)
            let centro = y + hh / 2
            if franjas > 1 && (centro < Double(fi) * alto || centro >= Double(fi + 1) * alto) { continue }
            let text = mask(c.string).replacingOccurrences(of: "\t", with: " ")
            print(String(format: "%d\t%.4f\t%.4f\t%.4f\t%.4f\t", pi + 1, b.minX, y, b.width, hh) + text)
        }
    }
}
