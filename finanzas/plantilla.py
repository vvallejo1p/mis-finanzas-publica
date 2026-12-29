"""Crea el Excel vacío que lee la página de Impuestos (RESICO persona física). Nunca escribe sobre uno que ya existe."""
from __future__ import annotations

import zipfile
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

# Tabla mensual de RESICO para personas físicas (LISR 113-E): desde qué ingreso aplica cada tasa. Compruébala cada año.
TABLA = [(0.01, 0.01), (25000.01, 0.011), (50000.01, 0.015), (83333.34, 0.02), (208333.34, 0.025)]
IVA, RET_ISR, RET_IVA = 0.16, 0.0125, 0.106667


def hojas(anio: int) -> dict[str, dict[str, object]]:
    tasas = {"A1": "Compruébalas cada año en sat.gob.mx", "A4": "IVA", "B4": IVA, "A5": "Retención de ISR", "B5": RET_ISR,
             "A6": "Retención de IVA", "B6": RET_IVA, "A9": "Ingreso del mes desde", "C9": "Tasa de ISR"}
    for i, (desde, t) in enumerate(TABLA, 10):
        tasas |= {f"A{i}": desde, f"C{i}": t}
    ingresos = {"A1": "Una fila por factura, desde la 4", "A3": "Fecha de cobro (2026-01-15)", "B3": "Periodo (202601)", "C3": "Cliente", "F3": "UUID", "H3": "Subtotal", "I3": "IVA",
                "J3": "ISR retenido", "K3": "IVA retenido", "L3": "Total", "M3": "Neto depositado", "O3": "Notas"}
    gastos = {"A1": "Una fila por factura de gasto, desde la 4", "A3": "Fecha", "C3": "Proveedor", "G3": "¿Es de tu trabajo? (Sí o No)", "H3": "Forma de pago", "I3": "Subtotal",
              "J3": "IVA", "K3": "Total"}
    resumen = {"A1": "Una fila por mes, desde la 4. Lo demás lo calcula la app", "A3": "Periodo", "Q3": "Total del acuse", "S3": "Número de operación", "T3": "Fecha límite", "U3": "Fecha de pago", "X3": "Notas"}
    for m in range(1, 13):
        resumen[f"A{m + 3}"] = anio * 100 + m
    return {"Tasas": tasas, "Ingresos": ingresos, "Gastos": gastos, "Resumen mensual": resumen}


def _orden(ref: str) -> tuple[int, int, str]:
    letras = ref.rstrip("0123456789")
    return int(ref[len(letras):]), len(letras), letras


def escribir(ruta: Path, libro: dict[str, dict[str, object]]):
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    paq = "http://schemas.openxmlformats.org/package/2006"
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"

    def hoja(celdas) -> str:
        filas: dict[int, str] = {}
        for ref in sorted(celdas, key=_orden):
            v, n = celdas[ref], _orden(ref)[0]
            # Los letreros y las fechas van como texto o número simple: sin estilos, el archivo queda chico y claro.
            c = f'<c r="{ref}"><v>{v}</v></c>' if isinstance(v, (int, float)) else f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(v))}</t></is></c>'
            filas[n] = filas.get(n, "") + c
        return (f'<worksheet xmlns="{ns}"><cols><col min="1" max="24" width="20" customWidth="1"/></cols><sheetData>'
                + "".join(f'<row r="{n}">{c}</row>' for n, c in filas.items()) + "</sheetData></worksheet>")

    n = len(libro)
    tipos = "application/vnd.openxmlformats-officedocument.spreadsheetml"
    with open(ruta, "xb") as f, zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'<Types xmlns="{paq}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   f'<Override PartName="/xl/workbook.xml" ContentType="{tipos}.sheet.main+xml"/>'
                   + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{tipos}.worksheet+xml"/>' for i in range(1, n + 1)) + "</Types>")
        z.writestr("_rels/.rels", f'<Relationships xmlns="{paq}/relationships"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets>' + "".join(
            f'<sheet name="{escape(t)}" sheetId="{i}" r:id="rId{i}"/>' for i, t in enumerate(libro, 1)) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{paq}/relationships">' + "".join(
            f'<Relationship Id="rId{i}" Type="{rel}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, n + 1)) + "</Relationships>")
        for i, celdas in enumerate(libro.values(), 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", hoja(celdas))


def crear(ruta: Path, anio: int | None = None) -> bool:
    if ruta.exists():
        return False
    ruta.parent.mkdir(parents=True, exist_ok=True)
    escribir(ruta, hojas(anio or date.today().year))
    return True
