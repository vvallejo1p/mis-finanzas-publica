#!/usr/bin/env python3
"""Demo con datos inventados: http://127.0.0.1:8766

    python3 demo.py                # abre el navegador
    python3 demo.py --sin-abrir

Cada vez que arranca inventa a una persona ficticia (cuentas, compras, facturas y Excel) en una
carpeta temporal, y la borra al cerrar. Los movimientos pasan por el mismo clasificador, la misma
base y el mismo cálculo de RESICO que la app real; solo se salta la lectura de PDFs.

Nunca usa tus datos: `candado()` hace que Python falle si algo intenta abrir tus carpetas reales.
"""
from __future__ import annotations

import calendar
import json
import os
import random
import signal
import subprocess
import sys
import tempfile
import zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

APP = Path(__file__).resolve().parent
PUERTO = 8766
MESES_DEMO = 15
CLIENTE = "Estudio Demo"

IVA, RET_ISR, RET_IVA = 0.16, 0.0125, 0.106667
TABLA = [(0.01, 0.01), (25000.01, 0.011), (50000.01, 0.015), (83333.34, 0.02), (208333.34, 0.025)]   # LISR 113-E

REGLAS = [
    ("DEPOSITO ESTUDIO DEMO", "Ingreso RESICO", CLIENTE, None),
    ("PAGO TARJETA|PAGO RECIBIDO", "Pago de tarjeta", "Pago de tarjeta", "interno"),
    ("AHORRO PROPIO", "Entre mis cuentas", "Ahorro propio", "interno"),
    ("AMIGA DEMO", "Transferencias recibidas", "Amiga Demo", None),
    ("HERMANO DEMO", "Transferencias a personas", "Hermano Demo", None),
    ("RENDIMIENTO", "Rendimientos y cashback", "Rendimientos", None),
    ("PAGO DE IMPUESTOS", "Impuestos", "Impuestos", None),
    ("RENTA DEPTO", "Vivienda", "Renta", None),
    ("INTERES|IVA INTERESES", "Intereses tarjeta", "Intereses", None),
    ("LUZ DEMO", "Servicios de casa", "Luz Demo", None),
    ("INTERNET DEMO", "Servicios de casa", "Internet Demo", None),
    ("SUPER DEMO", "Súper y despensa", "Súper Demo", None),
    ("CAFE DEMO", "Restaurantes y comida", "Café Demo", None),
    ("TAQUERIA DEMO", "Restaurantes y comida", "Taquería Demo", None),
    ("PIZZERIA DEMO", "Restaurantes y comida", "Pizzería Demo", None),
    ("TIENDITA DEMO", "Tiendas de conveniencia", "Tiendita Demo", None),
    ("VIAJES DEMO", "Transporte", "Viajes Demo", None),
    ("AEROLINEA DEMO", "Viajes", "Aerolínea Demo", None),
    ("AUTOBUSES DEMO", "Transporte", "Autobuses Demo", None),
    ("GASOLINERA DEMO", "Transporte", "Gasolinera Demo", None),
    ("MUSICA DEMO", "Suscripciones digitales", "Música Demo", None),
    ("SERIES DEMO", "Suscripciones digitales", "Series Demo", None),
    ("NUBE DEMO", "Suscripciones digitales", "Nube Demo", None),
    ("CINE DEMO", "Entretenimiento", "Cine Demo", None),
    ("FARMACIA DEMO", "Salud", "Farmacia Demo", None),
    ("ROPA DEMO", "Compras", "Ropa Demo", None),
    ("ELECTRONICA DEMO", "Compras", "Electrónica Demo", None),
]
AJUSTES = {"fondo_monto": "42000", "fondo_ahorro": "3000", "tope_Restaurantes y comida": "2000",
           "tope_Transporte": "1600", "tope_Compras": "1500"}


# ---------- aislamiento ----------
def candado():
    """Desde aquí, abrir, listar o conectarse a tus carpetas reales es un error, y no se lanzan programas."""
    prohibido = [str(APP / "mis-datos") + os.sep]
    libros = str(APP.parent) + os.sep

    def revisar(evento, args):
        if evento in ("subprocess.Popen", "os.system", "os.posix_spawn", "os.exec"):
            raise PermissionError("El demo no lanza programas")
        if evento not in ("open", "sqlite3.connect", "os.listdir", "os.scandir", "os.remove", "os.rename", "os.mkdir"):
            return
        for a in args[:2]:
            if isinstance(a, (str, bytes, os.PathLike)):
                ruta = os.path.realpath(os.fsdecode(a))
                if any((ruta + os.sep).startswith(p) for p in prohibido) or (
                        ruta.startswith(libros) and ruta.lower().endswith((".xlsx", ".pdf", ".xml", ".db"))):
                    raise PermissionError("El demo no puede tocar tus datos reales")
    sys.addaudithook(revisar)


# ---------- fechas ----------
def mes_mas(d: date, n: int) -> date:
    t = d.year * 12 + d.month - 1 + n
    return date(t // 12, t % 12 + 1, 1)


def fin_de(d: date) -> date:
    return d.replace(day=calendar.monthrange(d.year, d.month)[1])


def habil(d: date) -> date:
    while d.weekday() > 4:
        d += timedelta(days=1)
    return d


# ---------- Excel ----------
def escribir_excel(ruta: Path, hojas: dict[str, dict[str, object]]):
    """Un .xlsx mínimo (solo valores), que es justo lo que lee finanzas/resico.py."""
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"

    def celda(ref, v):
        if isinstance(v, date):
            v = (v - date(1899, 12, 30)).days
        if isinstance(v, (int, float)):
            return f'<c r="{ref}"><v>{v}</v></c>'
        return f'<c r="{ref}" t="inlineStr"><is><t>{escape(v)}</t></is></c>'

    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets>' + "".join(
            f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(hojas, 1)) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", "<Relationships>" + "".join(
            f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(hojas) + 1)) + "</Relationships>")
        for i, celdas in enumerate(hojas.values(), 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", f'<worksheet xmlns="{ns}"><sheetData><row>' + "".join(
                celda(r, v) for r, v in celdas.items() if v is not None) + "</row></sheetData></worksheet>")


# ---------- la persona inventada ----------
def crear(carpeta: Path, hoy: date):
    from finanzas import db, resico
    from finanzas.bancos import Estado, Movimiento

    azar = random.Random(20)
    actual = hoy.replace(day=1)
    meses = [mes_mas(actual, -n) for n in range(MESES_DEMO, 0, -1)]      # meses ya cerrados
    con = db.conectar()

    # Facturas: dos cobros al mes. Las del mes en curso aún no tienen estado de cuenta.
    facturas = []
    for m in meses + [actual]:
        for dia in (11, 25):
            f = habil(m.replace(day=dia))
            if f > hoy:
                continue
            sub = round(azar.randrange(11000, 14600, 50), 2)
            iva, isr, riva = round(sub * IVA, 2), round(sub * RET_ISR, 2), round(sub * RET_IVA, 2)
            facturas.append({"fecha": f, "mes": m, "sub": sub, "iva": iva, "isr": isr, "riva": riva,
                             "total": round(sub + iva - isr - riva, 2)})

    ingresos, gastos, resumen = {}, {}, {}
    for i, f in enumerate(facturas, 4):
        ingresos |= {f"A{i}": f["fecha"], f"B{i}": f["mes"].year * 100 + f["mes"].month, f"C{i}": CLIENTE,
                     f"F{i}": f"DEMO-{i - 3:04d}", f"H{i}": f["sub"], f"I{i}": f["iva"], f"J{i}": f["isr"],
                     f"K{i}": f["riva"], f"L{i}": f["total"], f"M{i}": f["total"] if f["mes"] != actual else None}
    for i, m in enumerate(meses, 4):
        gastos |= {f"A{i}": m.replace(day=11), f"C{i}": "Gasolinera Demo", f"G{i}": "Sí", f"H{i}": "Tarjeta", f"I{i}": 581.17, f"J{i}": 68.83, f"K{i}": 650.0}
    tasas = {"B4": IVA, "B5": RET_ISR, "B6": RET_IVA}
    for i, (desde, t) in enumerate(TABLA, 10):
        tasas |= {f"A{i}": desde, f"C{i}": t}
    con_ingreso = [m for m in meses + [actual] if any(f["mes"] == m for f in facturas)]
    for i, m in enumerate(con_ingreso, 4):
        resumen |= {f"A{i}": m.year * 100 + m.month, f"T{i}": habil(mes_mas(m, 1).replace(day=17))}
    libro = carpeta / "Registro RESICO demo.xlsx"
    hojas = {"Tasas": tasas, "Ingresos": ingresos, "Gastos": gastos, "Resumen mensual": resumen}
    escribir_excel(libro, hojas)

    # Con lo que calcula la propia app se llenan los acuses y los pagos ya hechos.
    impuestos = {}
    for i, r in enumerate(resico.calcular(libro, con, hoy)["meses"], 4):
        m = date(r["periodo"] // 100, r["periodo"] % 100, 1)
        pago = habil(mes_mas(m, 1).replace(day=14))
        resumen |= {f"C{i}": r["ingresos"], f"P{i}": r["total_pagar"]}
        if pago <= hoy:
            resumen |= {f"Q{i}": r["total_pagar"], f"S{i}": f"DEMO{i:05d}", f"U{i}": pago}
            impuestos[pago] = r["total_pagar"]
    escribir_excel(libro, hojas)

    # Compras con tarjeta, día por día.
    primero, ultimo_corte = meses[0], actual.replace(day=12)
    if ultimo_corte > hoy:
        ultimo_corte = mes_mas(actual, -1).replace(day=12)
    compras, d = [], primero
    while d <= ultimo_corte:
        finde = d.weekday() >= 5
        for prob, nombre, lo, hi in (
                (0.30, "CAFE DEMO", 48, 95), (0.22 if not finde else 0.45, "TAQUERIA DEMO", 90, 210),
                (0.05 if not finde else 0.18, "PIZZERIA DEMO", 220, 420), (0.28, "TIENDITA DEMO", 25, 120),
                (0.25, "VIAJES DEMO", 55, 160), (0.05, "FARMACIA DEMO", 80, 380), (0.10 if finde else 0.01, "CINE DEMO", 110, 260),
                (0.03, "ROPA DEMO", 350, 1100), (0.02, "COMERCIO SIN IDENTIFICAR", 60, 300)):
            if azar.random() < prob:
                compras.append((d, nombre, round(azar.uniform(lo, hi), 2)))
        if d.weekday() == 5:
            compras.append((d, "SUPER DEMO SUC 12", round(azar.uniform(380, 720), 2)))
        for dia, nombre, monto in ((3, "MUSICA DEMO", 129.0), (8, "SERIES DEMO", 199.0 if d < meses[-5] else 219.0),
                                   (9, "NUBE DEMO", 49.0), (11, "GASOLINERA DEMO", 650.0)):
            if d.day == dia:
                compras.append((d, nombre, monto))
        for mes, dia, nombre, monto in ((-6, 14, "AEROLINEA DEMO", 2350.0), (-6, 21, "AEROLINEA DEMO", 1980.0), (-4, 5, "AUTOBUSES DEMO", 420.0),
                                        (-4, 7, "AUTOBUSES DEMO", 420.0), (-2, 17, "AUTOBUSES DEMO", 385.0)):
            if d == meses[mes].replace(day=dia):
                compras.append((d, nombre, monto))
        if d == meses[-3].replace(day=20):
            compras.append((d, "ELECTRONICA DEMO", 3899.0))
        d += timedelta(days=1)

    # Cortes el día 12. Casi siempre se paga todo; una vez se paga de menos y el banco cobra intereses.
    pagos_tc, saldo, inicio, interes, n = {}, 0.0, primero, 0.0, 0
    corte, limite = primero.replace(day=12), 40000.0
    while corte <= ultimo_corte:
        movs = [Movimiento("santander_tc", f, x, -v) for f, x, v in compras if inicio <= f <= corte]
        iva_int = round(interes * IVA, 2)
        if interes:
            movs += [Movimiento("santander_tc", corte, "INTERESES DEL PERIODO", -interes),
                     Movimiento("santander_tc", corte, "IVA INTERESES", -iva_int)]
        movs += [Movimiento("santander_tc", f, "PAGO RECIBIDO GRACIAS", v) for f, v in pagos_tc.items() if inicio <= f <= corte]
        saldo = round(saldo - sum(m.monto for m in movs), 2)
        guardar(db, con, Estado("santander_tc", inicio, corte, movimientos=movs), corte)
        db.guardar_corte(con, "santander_tc", str(corte), {
            "limite_pago": str(corte + timedelta(days=20)), "saldo": saldo, "no_intereses": saldo,
            "minimo": round(max(saldo * 0.05, 200), 2), "saldo_meses": 0.0, "intereses": interes, "comisiones": 0.0,
            "iva": iva_int, "disponible": round(limite - saldo, 2), "limite_credito": limite})
        n += 1
        pago = saldo if n != MESES_DEMO - 5 else round(saldo * 0.4, 2)
        interes = round((saldo - pago) * 0.038, 2)
        pagos_tc[corte + timedelta(days=15)] = pago
        inicio, corte = corte + timedelta(days=1), mes_mas(corte, 1).replace(day=12)

    # Débito y cartera digital, un estado por mes cerrado.
    s_deb, s_car = 18500.0, 9000.0
    for i, m in enumerate(meses):
        fin = fin_de(m)
        deb = [(f["fecha"], "DEPOSITO ESTUDIO DEMO", f["total"]) for f in facturas if f["mes"] == m]
        deb += [(f, "PAGO TARJETA DEMO", -v) for f, v in pagos_tc.items() if m <= f <= fin]
        deb += [(f, "PAGO DE IMPUESTOS", -v) for f, v in impuestos.items() if m <= f <= fin and v]
        deb += [(m.replace(day=2), "RENTA DEPTO DEMO", -6800.0), (m.replace(day=6), "INTERNET DEMO", -449.0),
                (m.replace(day=27), "AHORRO PROPIO", -2000.0)]
        if m.month % 2:
            deb.append((m.replace(day=18), "LUZ DEMO", -round(azar.uniform(380, 640), 2)))
        car = [(m.replace(day=27), "AHORRO PROPIO", 2000.0), (fin, "RENDIMIENTO", round(s_car * 0.006, 2))]
        if m == meses[-1]:          # entró y salió igual: solo pasó por su cuenta
            car += [(m.replace(day=14), "TRANSFERENCIA RECIBIDA AMIGA DEMO", 850.0), (m.replace(day=15), "TRANSFERENCIA ENVIADA HERMANO DEMO", -850.0)]
        for cuenta, filas, s0 in (("santander_debito", deb, s_deb), ("mercadopago", car, s_car)):
            s1 = round(s0 + sum(v for _, _, v in filas), 2)
            guardar(db, con, Estado(cuenta, m, fin, s0, s1, [Movimiento(cuenta, f, x, v) for f, x, v in sorted(filas)]), fin)
            if cuenta == "mercadopago":
                s_car = s1
            else:
                s_deb = s1
    ajustes = AJUSTES | {
        "pendiente_demo0001": json.dumps({"texto": "Pedir la constancia demo"}), "facturable_Farmacia Demo": str(meses[-3]),
        "recordatorio_demo0001": json.dumps({"nombre": "Seguro demo", "monto": 1450, "fecha": str(hoy + timedelta(days=11)), "cada": 12}),
        "pendiente_demo0001": json.dumps({"texto": "Pagar la inscripción demo", "fecha": str(hoy + timedelta(days=6))}),
        "meta_demo0001": json.dumps({"nombre": "Viaje demo", "monto": 45000, "llevo": 18000, "icono": "maleta", "desde": str(mes_mas(actual, -3)), "base": 6000, "fecha": str(mes_mas(actual, 9).replace(day=15)),
                                     "nace": str(mes_mas(actual, -3)), "mes": {str(mes_mas(actual, -n))[:7]: v for n, v in ((3, 3500), (2, 5000), (1, 3500))}}),
        "meta_demo0002": json.dumps({"nombre": "Bici demo", "monto": 8500, "llevo": 8500, "icono": "cochinito", "desde": str(mes_mas(actual, -8)), "base": 0, "fecha": str(mes_mas(actual, -2)), "nace": str(mes_mas(actual, -8)),
                                     "lograda": str(mes_mas(actual, -3).replace(day=18)), "mes": {str(mes_mas(actual, -n))[:7]: v for n, v in ((8, 1200), (6, 2300), (5, 1500), (3, 3500))}}),
        "anotado_demo0001": json.dumps({"nombre": "Tacos demo", "monto": 145.5, "fecha": str(hoy), "categoria": "Restaurantes y comida", "cuenta": "santander_tc"}),
        "anotado_demo0002": json.dumps({"nombre": "Mercado demo", "monto": 230, "fecha": str(hoy), "categoria": "Súper y despensa", "cuenta": "efectivo"})}
    # Lo que la persona inventada anotó el mes pasado: casi todo cuadra, y hay un caso de cada tipo por resolver.
    def anota(n, nombre, monto, fecha, categoria, cuenta="santander_tc"):
        ajustes[f"anotado_mes{n:05d}"] = json.dumps({"nombre": nombre, "monto": monto, "fecha": str(fecha), "categoria": categoria, "cuenta": cuenta})
    pasado = [c for c in compras if c[0].replace(day=1) == meses[-1] and c[1] in ("TAQUERIA DEMO", "SUPER DEMO SUC 12", "PIZZERIA DEMO")]
    for n, (f, nombre, monto) in enumerate(pasado[:-1]):
        anota(n, nombre.title(), round(monto * 0.88, 2) if n == 1 else monto, f, "Súper y despensa" if "SUPER" in nombre else "Restaurantes y comida")
    anota(90, "Boletos demo", 777.0, meses[-1].replace(day=14), "Entretenimiento")
    anota(91, "Puesto demo", 60.0, meses[-1].replace(day=15), "Restaurantes y comida", "efectivo")
    for clave, valor in ajustes.items():
        db.guardar_ajuste(con, clave, valor)
    con.close()


def guardar(db, con, estado, fin: date):
    estado.verificacion = [("Demo", 0.0, 0.0)]
    nombre = f"demo {estado.cuenta} {fin}.pdf"
    db.guardar(con, estado, nombre, nombre)


def preparar(carpeta: Path):
    """Deja en `carpeta` todo lo inventado y apunta la app hacia ahí. Va antes de importar servidor."""
    if any(m == "servidor" or m == "finanzas.db" for m in sys.modules):
        raise SystemExit("El demo tiene que arrancar en su propio proceso")
    (carpeta / "config.json").write_text(json.dumps({
        "mi_nombre": "PERSONA DEMO", "cliente": CLIENTE, "puerto": PUERTO, "carpeta_estados": str(carpeta / "estados"),
        "registro_resico": str(carpeta / "Registro RESICO demo.xlsx"),
        "cuentas": {"santander_tc": "Tarjeta Demo", "santander_debito": "Débito Demo", "mercadopago": "Cartera Demo"}}))
    (carpeta / "reglas.json").write_text(json.dumps({"reglas": [
        {k: v for k, v in zip(("patron", "categoria", "comercio", "tipo"), r) if v} for r in REGLAS]}))
    os.environ.update(MISFINANZAS_PRIVADO=str(carpeta), MISFINANZAS_DATOS=str(carpeta), MISFINANZAS_DEMO="1")
    candado()
    crear(carpeta, date.today())


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))      # para que también se borre la carpeta temporal
    if "--sin-abrir" not in sys.argv:       # antes del candado, que ya no deja lanzar programas
        subprocess.Popen([sys.executable, "-c", "import time, webbrowser; time.sleep(3); "
                                                f"webbrowser.open('http://127.0.0.1:{PUERTO}')"])
    with tempfile.TemporaryDirectory(prefix="misfinanzas-demo-") as t:
        preparar(Path(t).resolve())
        import servidor
        servidor.main()


if __name__ == "__main__":
    main()
