"""De un PDF inventado a la base, con el OCR de verdad. Solo en Mac."""
import json
import os
import platform
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pruebas.pdf_falso import escribir

APP = Path(__file__).resolve().parent.parent
HOJA = [(.05, .05, "Santander SUPERCUENTA"), (.05, .08, "PERIODO DEL 01-ENE-2026 AL 31-ENE-2026"), (.05, .20, "DETALLE DE MOVIMIENTOS CUENTA DE CHEQUES"),
        (.05, .22, "SALDO FINAL DEL PERIODO ANTERIOR:"), (.88, .22, "1,000.00"),
        (.05, .25, "05-ENE-2026 0000001 NOMINA INVENTADA"), (.62, .25, "8,500.17"), (.88, .25, "9,500.17"),
        (.05, .28, "06-ENE-2026 0000002 OXXO INVENTADO"), (.74, .28, "213.40"), (.88, .28, "9,286.77"),
        (.05, .32, "TOTAL"), (.62, .32, "8,500.17"), (.74, .32, "213.40"), (.05, .35, "SALDO FINAL DEL PERIODO:"), (.88, .35, "9,286.77")]


@unittest.skipUnless(platform.system() == "Darwin", "el OCR es de macOS")
class Completo(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        t = Path(self.t.name).resolve()
        (t / "estados").mkdir()
        escribir(t / "estados" / "enero.pdf", [HOJA])
        c = json.loads((APP / "config.ejemplo.json").read_text()) | {"mi_nombre": "ANA INVENTADA", "carpeta_estados": str(t / "estados")}
        (t / "config.json").write_text(json.dumps(c))
        (t / "reglas.json").write_text((APP / "reglas.ejemplo.json").read_text())
        self.env = {**os.environ, "MISFINANZAS_DATOS": str(t / "data"), "MISFINANZAS_PRIVADO": str(t)}

    def tearDown(self):
        self.t.cleanup()

    def corre(self, *a):
        return subprocess.run([sys.executable, "-B", *a], cwd=APP, env=self.env, capture_output=True, text=True)

    def test_del_pdf_a_la_base(self):
        r = self.corre("importar.py")
        self.assertIn("✓ enero.pdf: santander_debito 2026-01-01 → 2026-01-31, 2 movimientos (2 nuevos)", r.stdout, r.stderr)
        self.assertIn("ya importado", self.corre("importar.py").stdout)
        r = self.corre("-c", "import servidor; d = servidor.datos(); print(d['cuentas'], sorted((m['categoria'], m['monto']) for m in d['movimientos']))")
        self.assertEqual(r.stdout.strip(), "{'santander_debito': 'Débito Santander'} [('Otros ingresos', 8500.17), ('Tiendas de conveniencia', -213.4)]", r.stderr)

    def test_las_herramientas_no_ensenan_datos(self):
        for a in (["ver_pdf.py", "1"], ["ver_pdf.py", "1", "--ocr"], ["ver_pdf.py", "--lista"], ["probar_banco.py", "--detalle"], ["probar_banco.py", "1", "--ocr"]):
            with self.subTest(a):
                r = self.corre(*a)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                for dato in ("INVENTAD", "OXXO", "8,500", "8500", "213", "enero.pdf"):
                    self.assertNotIn(dato, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
