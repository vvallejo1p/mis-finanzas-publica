"""Sección RESICO: lee Registro RESICO.xlsx, recalcula el ISR/IVA del mes y lo cruza con
los depósitos reales de tu cliente que vienen en tus estados de cuenta.

El Excel es la fuente de verdad (ahí capturas facturas y acuses). Aquí solo se lee:
nunca se escribe en él. Se usa la librería estándar (un .xlsx es un ZIP de XMLs) para no
depender de openpyxl.
"""
from __future__ import annotations

import re
import sqlite3
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, timedelta
from pathlib import Path

from finanzas.categorias import config

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
TOL = 0.05          # centavos de tolerancia al comparar depósito vs. factura
DIAS_TOL = 10       # el depósito puede llegar unos días después de la fecha de cobro capturada
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


# ---------- lectura mínima de .xlsx ----------
def _hojas(path: Path) -> dict[str, dict[str, object]]:
    """-> {nombre_hoja: {"A4": valor, ...}} con los valores ya calculados que guardó Excel."""
    z = zipfile.ZipFile(path)
    comunes = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            comunes.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    hojas = {}
    for s in ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", NS):
        destino = rels[s.get(f"{{{NS['r']}}}id")].lstrip("/")
        destino = destino if destino.startswith("xl/") else "xl/" + destino
        celdas = {}
        for c in ET.fromstring(z.read(destino)).iter(f"{{{NS['m']}}}c"):
            v, t = c.find("m:v", NS), c.get("t")
            if t == "s" and v is not None:
                celdas[c.get("r")] = comunes[int(v.text)]
            elif t == "inlineStr":
                celdas[c.get("r")] = "".join(x.text or "" for x in c.iter(f"{{{NS['m']}}}t"))
            elif v is not None and v.text is not None:
                try:
                    celdas[c.get("r")] = float(v.text) if t != "str" else v.text
                except ValueError:
                    celdas[c.get("r")] = v.text
        hojas[s.get("name")] = celdas
    return hojas


def _fecha_excel(v) -> date | None:
    if isinstance(v, str):                      # escrita como texto: 2026-01-15
        try:
            return date.fromisoformat(v.strip())
        except ValueError:
            return None
    return date(1899, 12, 30) + timedelta(days=int(v)) if isinstance(v, float) else None


def _corta(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {MESES[d.month - 1].lower()}"


def _redondeo_excel(x: float) -> int:
    """ROUND(x,0) de Excel: .5 se va hacia arriba (round() de Python redondea al par)."""
    return int(x + 0.5) if x >= 0 else -int(-x + 0.5)


def _num(v) -> float:
    return v if isinstance(v, float) else 0.0


def _filas(celdas: dict, desde: int, columnas: str):
    """Itera filas desde `desde` mientras haya algo en la primera columna indicada."""
    fila = desde
    while True:
        valores = {col: celdas.get(f"{col}{fila}") for col in columnas}
        if all(v in (None, "") for v in valores.values()):
            return
        yield fila, valores
        fila += 1


# ---------- cálculo ----------
def _apartados(cruce: list[dict], meses: dict[int, dict], iva: float, ret_iva: float,
               con: sqlite3.Connection) -> dict:
    """Cuánto de cada cobro es del SAT: el IVA que cobraste menos el que te retuvieron, más el
    ISR que no alcance a cubrir la retención (con 1% de tasa y 1.25% retenido normalmente es 0).
    Se redondea igual que el Excel: cada impuesto por separado a centavos."""
    hechos = {r["clave"] for r in con.execute("SELECT clave FROM apartados")}
    filas = []
    for c in cruce:
        f, d = c["factura"], c["deposito"]
        if f:
            subtotal, isr_ret, clave = f["subtotal"], f["isr_ret"], f["uuid"] or f"fila{f['fila']}"
            if "PENDIENTE" in clave.upper():
                clave = f"fila{f['fila']}"
            periodo, fecha, cliente = f["periodo"], (d or f)["fecha"], f["cliente"]
        else:                       # depósito que no está en el Excel: subtotal estimado
            subtotal = round(d["monto"] / (1 + iva - 0.0125 - ret_iva), 2)
            isr_ret = round(subtotal * 0.0125, 2)
            periodo, fecha, cliente, clave = int(d["fecha"][:7].replace("-", "")), d["fecha"], config().get("cliente", "Cliente"), f"dep{d['id']}"
        mes = meses.get(periodo, {})
        iva_neto = round(round(subtotal * iva, 2) - round(subtotal * ret_iva, 2), 2)
        isr_extra = round(max(0.0, subtotal * mes.get("tasa", 0.01) - isr_ret), 2)
        if mes.get("estado") == "Pagado":
            estado = "pagado"
        elif clave in hechos:
            estado = "apartado"
        else:
            estado = "falta"
        filas.append({"clave": clave, "fecha": fecha, "cliente": cliente, "mes": mes.get("mes", str(periodo)),
                      "llego": d is not None, "monto": d["monto"] if d else f["total"], "subtotal": subtotal, "iva": iva_neto, "isr": isr_extra,
                      "apartar": round(iva_neto + isr_extra, 2), "estado": estado})
    return {
        "filas": filas,
        "falta": round(sum(x["apartar"] for x in filas if x["estado"] == "falta"), 2),
        "apartado": round(sum(x["apartar"] for x in filas if x["estado"] == "apartado"), 2),
        "pct": round(iva - ret_iva, 6),
    }


def facturas_de_gastos(gas_h: dict) -> list[dict]:
    """Hoja Gastos: lo que ya tiene factura, para marcarlo solo en cada gasto."""
    r = []
    for fila, v in _filas(gas_h, 4, "AIK"):
        total = _num(v["K"]) or round(_num(v["I"]) + _num(gas_h.get(f"J{fila}")), 2)
        if isinstance(v["A"], float) and total:
            r.append({"fecha": str(_fecha_excel(v["A"])), "total": total, "proveedor": str(gas_h.get(f"C{fila}") or "")})
    return r


def marcar_apartado(con: sqlite3.Connection, clave: str, hecho: bool):
    if hecho:
        con.execute("INSERT OR IGNORE INTO apartados (clave) VALUES (?)", (clave,))
    else:
        con.execute("DELETE FROM apartados WHERE clave=?", (clave,))
    con.commit()
def tasa_isr(ingreso: float, tabla: list[tuple[float, float]]) -> float:
    """Tabla mensual RESICO (LISR 113-E): la tasa aplica a TODO el ingreso del mes."""
    tasa = 0.0
    for desde, t in tabla:
        if ingreso >= desde:
            tasa = t
    return tasa if ingreso > 0 else 0.0


def calcular(excel: Path, con: sqlite3.Connection, hoy: date | None = None) -> dict:
    hoy = hoy or date.today()
    if not excel.exists():
        return {"error": f"No encontré {excel.name}"}
    h = _hojas(excel)
    tasas, ing_h, res_h = h["Tasas"], h["Ingresos"], h["Resumen mensual"]

    iva, ret_isr, ret_iva = _num(tasas.get("B4")), _num(tasas.get("B5")), _num(tasas.get("B6"))
    tabla = [(_num(tasas.get(f"A{r}")), _num(tasas.get(f"C{r}"))) for r in range(10, 15)]

    # Facturas capturadas en la hoja Ingresos
    facturas = []
    for fila, v in _filas(ing_h, 4, "ACH"):
        if not isinstance(v["H"], float):
            continue
        f = {k: ing_h.get(f"{k}{fila}") for k in "ABCDEFGHIJKLMNO"}
        if not _fecha_excel(f["A"]):
            raise ValueError(f"la fecha de Ingresos!A{fila} no se entiende; escríbela así: 2026-01-15")
        facturas.append({
            "fila": fila, "fecha": str(_fecha_excel(f["A"])), "periodo": int(_num(f["B"])),
            "cliente": f["C"] or "", "uuid": f["F"] or "", "subtotal": _num(f["H"]),
            "iva": _num(f["I"]), "isr_ret": _num(f["J"]), "iva_ret": _num(f["K"]),
            "total": _num(f["L"]), "neto_capturado": f["M"] if isinstance(f["M"], float) else None,
            "notas": f["O"] or ""})

    # Depósitos reales: movimientos clasificados como ingreso RESICO
    depositos = [dict(r) for r in con.execute(
        "SELECT id, fecha, monto, descripcion, detalle FROM movimientos"
        " WHERE COALESCE(categoria_manual, categoria) = 'Ingreso RESICO' ORDER BY fecha")]
    # Hasta qué fecha tenemos estados de las cuentas donde caen los depósitos
    cobertura = con.execute("SELECT MAX(fin) FROM archivos WHERE cuenta IN (SELECT cuenta FROM movimientos"
                            " WHERE COALESCE(categoria_manual, categoria) = 'Ingreso RESICO')").fetchone()[0]

    # Cruce: cada depósito con la factura del mismo total más cercana en fecha
    libres = list(facturas)
    cruce = []
    for d in depositos:
        fd = date.fromisoformat(d["fecha"])
        candidatas = [f for f in libres if abs(f["total"] - d["monto"]) < TOL]
        candidatas.sort(key=lambda f: abs((date.fromisoformat(f["fecha"]) - fd).days))
        f = candidatas[0] if candidatas else None
        if f and abs((date.fromisoformat(f["fecha"]) - fd).days) <= DIAS_TOL:
            libres.remove(f)
            avisos = []
            if f["neto_capturado"] is None:
                avisos.append(f"Captura {d['monto']:,.2f} en «Neto depositado» (Ingresos!M{f['fila']})")
            elif abs(f["neto_capturado"] - d["monto"]) >= TOL:
                avisos.append(f"En el Excel dice {f['neto_capturado']:,.2f} pero llegaron {d['monto']:,.2f}")
            if f["fecha"][:7] != d["fecha"][:7]:
                avisos.append("El depósito cayó en otro mes que la fecha de cobro: revisa en qué declaración va")
            if "PENDIENTE" in f["uuid"].upper() or not f["uuid"]:
                avisos.append("Falta emitir la factura")
            cruce.append({"estado": "aviso" if avisos else "ok", "deposito": d, "factura": f, "avisos": avisos})
        else:
            sub = round(d["monto"] / (1 + iva - ret_isr - ret_iva), 2)
            cruce.append({"estado": "falta_excel", "deposito": d, "factura": None, "avisos": [
                f"Este depósito no está en tu Excel. Corresponde a una factura de unos ${sub:,.2f} + IVA"]})
    for f in libres:
        sin_estado = cobertura is None or f["fecha"] > cobertura
        avisos = ["Aún no tienes el estado de cuenta de esa fecha" if sin_estado
                  else "No encontré este depósito en tus estados de cuenta"]
        if "PENDIENTE" in f["uuid"].upper() or not f["uuid"]:
            avisos.append("Falta emitir la factura")
        cruce.append({"estado": "sin_estado" if sin_estado else "falta_banco", "deposito": None,
                      "factura": f, "avisos": avisos})
    cruce.sort(key=lambda c: (c["deposito"] or {}).get("fecha") or c["factura"]["fecha"])

    # IVA acreditable de la hoja Gastos (solo gastos de trabajo no pagados en efectivo)
    gas_h = h.get("Gastos", {})
    acreditable: dict[int, float] = {}
    for fila, v in _filas(gas_h, 4, "AIJ"):
        fd = _fecha_excel(v["A"])
        g = {k: gas_h.get(f"{k}{fila}") for k in "GHJ"}
        if fd and g["G"] == "Sí" and g["H"] != "Efectivo":
            p = fd.year * 100 + fd.month
            acreditable[p] = acreditable.get(p, 0.0) + _num(g["J"])

    # Resumen por mes: todo se recalcula aquí con las mismas fórmulas del Excel, porque los
    # valores que guarda el Excel solo se actualizan cuando lo abres (p. ej. si se agregaron
    # filas desde fuera). Lo que solo tú capturas (acuse, operación, fechas) sí se lee de ahí.
    meses = []
    iva_favor_previo = 0.0
    for fila, v in _filas(res_h, 4, "A"):
        if not isinstance(v["A"], float):
            continue
        r = {k: res_h.get(f"{k}{fila}") for k in "ABCDEFGHIJKLMNOPQRSTUVWX"}
        periodo = int(r["A"])
        del_mes = [f for f in facturas if f["periodo"] == periodo]
        subtotal = round(sum(f["subtotal"] for f in del_mes), 2)
        banco = [c["deposito"]["monto"] for c in cruce if c["deposito"] and c["deposito"]["fecha"][:7] ==
                 f"{periodo // 100}-{periodo % 100:02d}"]
        t = tasa_isr(subtotal, tabla)
        isr = round(subtotal * t, 2)
        isr_ret = round(sum(f["isr_ret"] for f in del_mes), 2)
        isr_pagar = round(max(isr - isr_ret, 0), 2)
        iva_tras = round(sum(f["iva"] for f in del_mes), 2)
        iva_ret = round(sum(f["iva_ret"] for f in del_mes), 2)
        iva_acr = round(acreditable.get(periodo, 0.0), 2)
        saldo_iva = round(iva_tras - iva_ret - iva_acr - iva_favor_previo, 2)
        iva_pagar = max(saldo_iva, 0.0)
        iva_favor_previo = max(-saldo_iva, 0.0)
        operacion = str(int(r["S"])) if isinstance(r["S"], float) else (r["S"] or "")
        fecha_pago = str(_fecha_excel(r["U"]) or "")
        estado = ("Pagado" if fecha_pago else "Presentada, falta pagar" if operacion
                  else "Sin ingresos registrados" if not subtotal else "Pendiente de presentar")
        limite = _fecha_excel(r["T"])
        if not limite and subtotal:       # el Excel aún no la trae: día 17 del mes siguiente
            limite = date(periodo // 100 + (periodo % 100 == 12), periodo % 100 % 12 + 1, 17)
        mes = {
            "periodo": periodo, "mes": f"{MESES[periodo % 100 - 1]} {periodo // 100}",
            "ingresos": subtotal, "tasa": t, "isr": isr, "isr_retenido": isr_ret,
            "isr_pagar": isr_pagar, "isr_favor": round(max(isr_ret - isr, 0), 2),
            "iva_trasladado": iva_tras, "iva_retenido": iva_ret, "iva_acreditable": iva_acr,
            "iva_pagar": round(iva_pagar, 2), "total_pagar": float(_redondeo_excel(isr_pagar) + _redondeo_excel(iva_pagar)),
            "acuse": r["Q"] if isinstance(r["Q"], float) else None,
            "operacion": operacion, "fecha_limite": str(limite or ""), "fecha_pago": fecha_pago,
            "estado": estado, "notas": r["X"] or "",
            "depositado_banco": round(sum(banco), 2),
            "subtotal_banco": round(sum(banco) / (1 + iva - ret_isr - ret_iva), 2) if banco else 0.0,
        }
        # Si el Excel guardó otros números, es que no se ha abierto desde que cambió.
        mes["excel_desactualizado"] = ((isinstance(r["C"], float) and abs(r["C"] - subtotal) >= 0.01)      # vacío = no lo llenas ahí
                                       or (isinstance(r["P"], float) and abs(r["P"] - mes["total_pagar"]) >= 0.5))
        mes["cuadra_excel"] = not mes["excel_desactualizado"]
        meses.append(mes)
    activos = [m for m in meses if m["ingresos"] or m["acuse"] or m["estado"] not in ("", "Sin ingresos registrados")]
    apartar = _apartados(cruce, {m["periodo"]: m for m in meses}, iva, ret_iva, con)

    # Pendientes, de lo más urgente a lo menos
    pendientes = []
    for m in activos:
        if m["estado"] == "Pagado":
            continue
        lim = date.fromisoformat(m["fecha_limite"]) if m["fecha_limite"] else None
        dias = (lim - hoy).days if lim else None
        pendientes.append({"mes": m["mes"], "estado": m["estado"], "total": m["total_pagar"],
                           "fecha_limite": m["fecha_limite"], "dias": dias, "notas": m["notas"]})
    for c in cruce:
        f, d = c["factura"], c["deposito"]
        if f and ("PENDIENTE" in f["uuid"].upper() or not f["uuid"]):
            texto = f"Emite la factura del pago del {_corta(f['fecha'])} ({f['subtotal']:,.2f} + IVA) y pega su UUID en el Excel"
        elif c["estado"] == "falta_excel":
            texto = f"Registra en el Excel el depósito de {config().get('cliente', 'tu cliente')} del {_corta(d['fecha'])} por {d['monto']:,.2f}"
        elif c["estado"] == "falta_banco":
            texto = f"No encontré en el banco el pago del {_corta(f['fecha'])} por {f['total']:,.2f}"
        else:
            continue
        pendientes.append({"mes": "", "estado": texto, "total": None, "fecha_limite": "", "dias": None,
                           "notas": (f or {}).get("notas", "")})

    anio = hoy.year
    favor = sum(m["isr_favor"] for m in activos if m["periodo"] // 100 == anio)
    return {
        "meses": activos, "cruce": cruce, "pendientes": pendientes, "cobertura_banco": cobertura,
        "apartar": apartar,
        "facturas_gastos": facturas_de_gastos(h["Gastos"]) if "Gastos" in h else [],
        "totales": {
            "ingresos": round(sum(m["ingresos"] for m in activos if m["periodo"] // 100 == anio), 2),
            "isr_favor": round(favor, 2),
            "por_pagar": round(sum(p["total"] or 0 for p in pendientes if p["total"]), 2),
            "anio": anio,
        },
        "tasas": {"iva": iva, "ret_isr": ret_isr, "ret_iva": ret_iva, "tabla": tabla},
    }
