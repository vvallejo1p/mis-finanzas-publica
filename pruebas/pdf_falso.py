"""Escribe un PDF de prueba con texto de verdad, para probar un lector sin usar el estado de cuenta de nadie."""
from __future__ import annotations

from pathlib import Path

ANCHO, ALTO, LETRA = 612, 792, 7


def escribir(ruta: Path, paginas: list[list[tuple[float, float, str]]]):
    """Cada página es una lista de (x, y, texto), con x y y de 0 a 1 desde arriba a la izquierda, como las ve la app."""
    objetos = ["<< /Type /Catalog /Pages 2 0 R >>", "", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    hijos = []
    for textos in paginas:
        cuerpo = "BT\n" + "".join(
            "/F1 {} Tf 1 0 0 1 {:.1f} {:.1f} Tm ({}) Tj\n".format(
                LETRA, x * ANCHO, ALTO - y * ALTO, t.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")) for x, y, t in textos) + "ET"
        objetos.append(f"<< /Length {len(cuerpo.encode('cp1252'))} >>\nstream\n{cuerpo}\nendstream")
        objetos.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {ANCHO} {ALTO}] /Contents {len(objetos)} 0 R /Resources << /Font << /F1 3 0 R >> >> >>")
        hijos.append(f"{len(objetos)} 0 R")
    objetos[1] = f"<< /Type /Pages /Count {len(hijos)} /Kids [{' '.join(hijos)}] >>"
    salida, lugares = b"%PDF-1.4\n", []
    for i, o in enumerate(objetos, 1):
        lugares.append(len(salida))
        salida += f"{i} 0 obj\n{o}\nendobj\n".encode("cp1252")
    xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode() + b"".join(b"%010d 00000 n \n" % n for n in lugares)
    salida += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    Path(ruta).write_bytes(salida)
