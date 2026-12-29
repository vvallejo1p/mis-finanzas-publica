// Ejecutable de "Mis Finanzas.app": arranca el servidor (si no está corriendo) y abre el dashboard.
// Es un binario y no un script a propósito: macOS le atribuye los permisos de un script a /bin/zsh,
// que es del sistema, y le niega Documentos sin preguntar. Con un binario pregunta por "Mis Finanzas".
// La app sigue abierta mientras el servidor viva: así Python hereda su permiso.
import Cocoa

let appDir = "__APP_DIR__"
let url = URL(string: "http://127.0.0.1:8765")!
let log = appDir + "/mis-datos/data/servidor.log"

final class Lanzador: NSObject, NSApplicationDelegate {
    var servidor: Process?

    func applicationDidFinishLaunching(_ n: Notification) {
        DispatchQueue.global().async { self.arrancar() }
    }

    // Clic en el ícono con la app ya abierta: volver a mostrar el dashboard.
    func applicationShouldHandleReopen(_ s: NSApplication, hasVisibleWindows: Bool) -> Bool {
        if responde() { NSWorkspace.shared.open(url) }
        return false
    }

    func applicationWillTerminate(_ n: Notification) {
        if let s = servidor, s.isRunning { s.terminate() }
    }

    func responde() -> Bool {
        var ok = false
        let listo = DispatchSemaphore(value: 0)
        let req = URLRequest(url: url.appendingPathComponent("api/ping"),
                             cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 1)
        URLSession.shared.dataTask(with: req) { _, r, _ in
            ok = (r as? HTTPURLResponse)?.statusCode == 200
            listo.signal()
        }.resume()
        listo.wait()
        return ok
    }

    func arrancar() {
        if responde() {   // ya lo arrancó alguien más (p. ej. iniciar.sh)
            DispatchQueue.main.async { NSWorkspace.shared.open(url); NSApp.terminate(nil) }
            return
        }
        // Aquí macOS muestra "Mis Finanzas quiere acceder a Documentos" la primera vez.
        let fd = open(log, O_WRONLY | O_APPEND | O_CREAT, 0o644)
        if fd < 0 {
            let error = errno
            if error == EPERM || error == EACCES {
                fallar("Mis Finanzas necesita permiso para tu carpeta Documentos",
                       "En la ventana que se abre: Archivos y carpetas → Mis Finanzas → activa «Carpeta Documentos». Después vuelve a abrir la app.",
                       ajustes: true)
            } else {
                fallar("Mis Finanzas no encuentra su carpeta",
                       "No pude abrir \(log): \(String(cString: strerror(error))). Si moviste la carpeta de la app, vuelve a correr construir_app.sh.")
            }
            return
        }
        let salida = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        let p = Process()
        let pys = ["/opt/homebrew/bin/python3", "/usr/local/bin/python3", "/usr/bin/python3"]
        p.executableURL = URL(fileURLWithPath: pys.first { FileManager.default.isExecutableFile(atPath: $0) } ?? pys[2])
        p.arguments = ["-u", "servidor.py"]
        p.currentDirectoryURL = URL(fileURLWithPath: appDir)
        p.standardInput = FileHandle.nullDevice
        p.standardOutput = salida
        p.standardError = salida
        do { try p.run() } catch {
            fallar("Mis Finanzas no pudo arrancar", error.localizedDescription)
            return
        }
        DispatchQueue.main.sync { self.servidor = p }
        for _ in 0..<60 where p.isRunning {
            if responde() {
                DispatchQueue.main.async { NSWorkspace.shared.open(url) }
                p.waitUntilExit()   // se apaga solo por inactividad: cerramos la app con él
                DispatchQueue.main.async { NSApp.terminate(nil) }
                return
            }
            usleep(250_000)
        }
        fallar("Mis Finanzas no pudo arrancar", "Revisa el archivo mis-datos/data/servidor.log.")
    }

    func fallar(_ titulo: String, _ detalle: String, ajustes: Bool = false) {
        DispatchQueue.main.async {
            let a = NSAlert()
            a.alertStyle = .critical
            a.messageText = titulo
            a.informativeText = detalle
            NSApp.activate(ignoringOtherApps: true)
            a.runModal()
            if ajustes {
                NSWorkspace.shared.open(URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_FilesAndFolders")!)
            }
            NSApp.terminate(nil)
        }
    }
}

let app = NSApplication.shared
let delegado = Lanzador()
app.delegate = delegado
app.setActivationPolicy(.regular)
app.run()
