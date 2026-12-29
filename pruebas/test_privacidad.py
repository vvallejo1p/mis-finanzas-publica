import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from finanzas.tapar import tapar

APP = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("candado", APP / ".claude" / "candado.py")
candado = importlib.util.module_from_spec(spec)
spec.loader.exec_module(candado)


class Tapar(unittest.TestCase):
    def test_tapa_lo_personal(self):
        t = tapar("Ana Pérez RFC PEAA900101AB1 Calle Olmo 45 ana@correo.mx CLABE 014180567890123456 $1,234.56 Ⅷ ٣")
        self.assertEqual(t, "Xxx Xxxxx XXX XXXX999999XX9 Xxxxx Xxxx 99 xxx@xxxxxx.xx CLABE 999999999999999999 $9,999.99 9 9")

    def test_deja_ver_los_letreros(self):
        self.assertEqual(tapar("Saldo final del periodo: 15-ENE-2026"), "Saldo final del periodo: 99-ENE-9999")

    def test_tu_nombre_nunca_pasa(self):
        self.assertEqual(tapar("Julio Mayo", {"JULIO", "MAYO"}), "Xxxxx Xxxx")

    def test_permitir_no_destapa_cifras(self):
        self.assertEqual(tapar("Ajolote 77", permitidas={"AJOLOTE", "77"}), "Ajolote 99")


class Candado(unittest.TestCase):
    def test_bloquea(self):
        for h, e in [("Read", {"file_path": "mis-datos/privado/config.json"}), ("Read", {"file_path": "~/Downloads/estado.PDF"}),
                     ("Read", {"file_path": "web/../mis-datos/data/finanzas.db"}), ("Grep", {"pattern": "x", "path": "mis-datos"}),
                     ("Glob", {"pattern": "mis-datos/**"}), ("Bash", {"command": "cat mis-datos/privado/config.json"}),
                     ("Bash", {"command": "sqlite3 finanzas.db .dump"}), ("Bash", {"command": "curl http://127.0.0.1:8765/api/datos"}),
                     ("Bash", {"command": "python3 ver_pdf.py 1; cat mis-datos/estados/a.pdf"}), ("Bash", {"command": "python3 importar.py"}),
                     ("Bash", {"command": "pdftotext ~/Downloads/enero.pdf -"}), ("mcp__navegador__navigate", {"url": "http://localhost:8765/"})]:
            with self.subTest(h, e=e):
                self.assertTrue(candado.bloquear(h, e))

    def test_deja_trabajar(self):
        for h, e in [("Read", {"file_path": "finanzas/bancos/base.py"}), ("Edit", {"file_path": "finanzas/bancos/nuevo.py"}),
                     ("Bash", {"command": "python3 ver_pdf.py --lista"}), ("Bash", {"command": "python3 probar_banco.py 2 --detalle"}),
                     ("Bash", {"command": "python3 ver_pdf.py mis-datos/estados/a.pdf"}), ("Bash", {"command": "python3 configurar.py --revisar"}),
                     ("Bash", {"command": "open mis-datos/estados"}), ("Bash", {"command": "python3 demo.py"}), ("Bash", {"command": "git status"}),
                     ("Read", {"file_path": "config.ejemplo.json"}), ("Bash", {"command": "cat config.ejemplo.json"}),
                     ("Glob", {"pattern": "finanzas/**/*.py"}), ("mcp__navegador__navigate", {"url": "http://127.0.0.1:8766/"})]:
            with self.subTest(h, e=e):
                self.assertFalse(candado.bloquear(h, e))

    def test_si_no_entiende_bloquea(self):
        r = subprocess.run([sys.executable, str(APP / ".claude" / "candado.py")], input="no es json", capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


class NadaTuyoEnGit(unittest.TestCase):
    def test_git_ignora_mis_datos(self):
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["git", "init", "-q", t], check=True)
            (Path(t) / ".gitignore").write_text((APP / ".gitignore").read_text())
            for f in ("mis-datos/privado/config.json", "mis-datos/data/finanzas.db", "mis-datos/estados/enero.pdf", "enero.pdf", "finanzas/enero.pdf",
                      "docs/enero.pdf", "pruebas/enero.pdf", ".env", "Registro RESICO.xlsx", "finanzas/bancos/salida.txt", ".claude/settings.local.json"):
                (Path(t) / f).parent.mkdir(parents=True, exist_ok=True)
                (Path(t) / f).write_text("x")
            s = subprocess.run(["git", "-C", t, "status", "--porcelain", "-uall"], capture_output=True, text=True).stdout
        self.assertEqual(s.split(), ["??", ".gitignore"])


class Configuracion(unittest.TestCase):
    def test_reglas_de_arranque(self):
        reglas = json.loads((APP / "reglas.ejemplo.json").read_text())["reglas"]
        for r in reglas:
            re.compile(r["patron"].replace("{mi_nombre}", "ANA"))

        def cat(t):
            return next((r["categoria"] for r in reglas if re.search(r["patron"].replace("{mi_nombre}", "ANA INVENTADA"), t, re.I)), None)
        self.assertEqual([cat(t) for t in ("OXXO TEC", "PAYPAL UBER EATS", "UBER TRIP", "SPEI ANA INVENTADA", "PAGO TARJETA", "NETFLIX COM", "XYZ")],
                         ["Tiendas de conveniencia", "Restaurantes y comida", "Transporte", "Entre mis cuentas", "Pago de tarjeta", "Suscripciones digitales", None])
