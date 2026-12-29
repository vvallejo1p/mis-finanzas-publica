// Mapas de Apple para la app. Lee una petición JSON y contesta JSON.
//   {"buscar": "Cine Demo", "cerca": [lat, lon], "calle": false}    -> [{n, d, c, e, lat, lon}]
//   {"foto": "ruta.png", "caja": [x, y, ancho, alto], "w", "h", "oscuro"} -> guarda el mapa de esa zona (de 0 a 1 sobre el mundo en Mercator)
// Apple recibe el texto de la búsqueda o la zona del mapa. Nada más.
import AppKit
import MapKit

func responder(_ o: Any) -> Never {
    FileHandle.standardOutput.write(try! JSONSerialization.data(withJSONObject: o)); exit(0)
}
func fallar(_ s: String) -> Never { FileHandle.standardError.write(Data((s + "\n").utf8)); exit(1) }

guard let p = try? JSONSerialization.jsonObject(with: FileHandle.standardInput.readDataToEndOfFile()) as? [String: Any] else { fallar("petición no válida") }

if let q = p["buscar"] as? String {
    let r = MKLocalSearch.Request(); r.naturalLanguageQuery = q
    r.resultTypes = p["calle"] as? Bool == true ? [.address, .pointOfInterest] : .pointOfInterest
    if let c = p["cerca"] as? [Double], c.count == 2 {
        r.region = MKCoordinateRegion(center: .init(latitude: c[0], longitude: c[1]), latitudinalMeters: 30000, longitudinalMeters: 30000)
    }
    MKLocalSearch(request: r).start { x, e in
        if let e = e as? MKError, e.code == .placemarkNotFound { responder([]) }
        guard let x else { fallar("búsqueda: \(e.map { "\($0)" } ?? "")") }
        responder(x.mapItems.prefix(12).map { m -> [String: Any] in
            let k = m.placemark, calle = [k.thoroughfare, k.subThoroughfare].compactMap { $0 }.joined(separator: " ")
            return ["n": m.name ?? "", "d": [calle, k.subLocality ?? "", k.locality ?? ""].filter { !$0.isEmpty }.joined(separator: ", "),
                    "c": k.locality ?? k.country ?? "", "e": [k.administrativeArea, k.country].compactMap { $0 }.joined(separator: ", "), "lat": k.coordinate.latitude, "lon": k.coordinate.longitude]
        })
    }
} else if let ruta = p["foto"] as? String, let c = p["caja"] as? [Double], c.count == 4, let w = p["w"] as? Double, let h = p["h"] as? Double {
    let M = MKMapSize.world, caja = MKMapRect(x: c[0] * M.width, y: c[1] * M.height, width: c[2] * M.width, height: c[3] * M.height)
    let o = MKMapSnapshotter.Options()
    o.mapRect = caja; o.size = NSSize(width: w, height: h)
    o.appearance = NSAppearance(named: (p["oscuro"] as? Bool ?? false) ? .darkAqua : .aqua)
    MKMapSnapshotter(options: o).start(with: .global()) { s, e in
        guard let s, let t = s.image.tiffRepresentation, let png = NSBitmapImageRep(data: t)?.representation(using: .png, properties: [:]) else { fallar("mapa: \(e.map { "\($0)" } ?? "")") }
        do { try png.write(to: URL(fileURLWithPath: ruta), options: .atomic) } catch { fallar("no pude guardar") }
        responder([(p["revisa"] as? [Double]).map { let q = s.point(for: .init(latitude: $0[0], longitude: $0[1])); return [q.x / w, 1 - q.y / h] } ?? []])
    }
} else { fallar("petición no válida") }
DispatchQueue.main.asyncAfter(deadline: .now() + 15) { fallar("sin respuesta") }
RunLoop.main.run()
