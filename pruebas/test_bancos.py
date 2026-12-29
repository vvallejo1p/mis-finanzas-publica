"""python3 -m unittest discover -s pruebas -t .     Todo aquí es inventado."""
import unittest
from datetime import date

from finanzas import bancos
from finanzas.bancos import _plantilla
from finanzas.ocr import Caja


def cajas(*filas):
    """(página, y, [(x, texto), ...]) -> cajas como las que da el OCR."""
    return [Caja(p, x, y, 0.1, 0.01, t) for p, y, L in filas for x, t in L]


SANTANDER_TC = cajas(
    (1, .05, [(.05, "Santander"), (.5, "Tarjeta Titular")]),
    (1, .08, [(.05, "Periodo: 13-Ene-2026 al 12-Feb-2026")]),
    (1, .10, [(.05, "Fecha límite de pago:"), (.5, "04-Mar-2026")]),
    (1, .12, [(.05, "Pago para no generar intereses:"), (.5, "$250.00")]),
    (1, .14, [(.05, "Pago mínimo:"), (.5, "$100.00")]), (1, .16, [(.05, "Monto de intereses"), (.5, "$0.00")]),
    (1, .18, [(.05, "Saldo cargos regulares:"), (.5, "$250.00")]), (1, .20, [(.05, "Saldo cargos a meses:"), (.5, "$0.00")]),
    (1, .22, [(.05, "Saldo deudor total:"), (.5, "$250.00")]), (1, .24, [(.05, "Límite de crédito:"), (.5, "$1,000.00")]),
    (1, .26, [(.05, "Crédito disponible:"), (.5, "$750.00")]),
    (2, .30, [(.05, "15-Ene-2026"), (.14, "16-Ene-2026"), (.24, "TIENDA INVENTADA"), (.88, "$350.00")]),
    (2, .33, [(.05, "20-Ene-2026"), (.14, "20-Ene-2026"), (.24, "PAGO POR TRANSFERENCIA"), (.88, "$100.00")]),
    (2, .40, [(.24, "Total de cargos"), (.88, "$350.00")]), (2, .42, [(.24, "Total de abonos"), (.88, "$100.00")]))
SANTANDER_DEB = cajas(
    (1, .05, [(.05, "Santander SUPERCUENTA")]), (1, .08, [(.05, "PERIODO DEL 01-ENE-2026 AL 31-ENE-2026")]),
    (1, .20, [(.05, "DETALLE DE MOVIMIENTOS CUENTA DE CHEQUES")]),
    (1, .22, [(.05, "SALDO FINAL DEL PERIODO ANTERIOR:"), (.88, "1,000.00")]),
    (1, .24, [(.05, "05-ENE-2026 0000001 ABONO INVENTADO"), (.62, "500.00"), (.88, "1,500.00")]),
    (1, .26, [(.05, "06-ENE-2026 0000002 PAGO INVENTADO"), (.74, "200.00"), (.88, "1,300.00")]),
    (1, .30, [(.05, "TOTAL"), (.62, "500.00"), (.74, "200.00")]),
    (1, .32, [(.05, "SALDO FINAL DEL PERIODO:"), (.88, "1,300.00")]))
MERCADOPAGO = cajas(
    (1, .05, [(.05, "ESTADO DE SALDOS Y MOVIMIENTOS"), (.6, "Mercado Pago")]),
    (1, .10, [(.05, "Saldo inicial: $ 100.00")]), (1, .12, [(.05, "Entradas: $ 50.00")]),
    (1, .14, [(.05, "Salidas: $ -30.00")]), (1, .16, [(.05, "Saldo final: $ 120.00")]),
    (1, .30, [(.05, "02-01-2026"), (.25, "Transferencia recibida Ana Inventada"), (.5, "10000000001"), (.65, "$ 50.00"), (.8, "$ 150.00")]),
    (1, .40, [(.05, "03-01-2026"), (.25, "Pago Tienda"), (.5, "10000000002"), (.65, "$ -30.00"), (.8, "$ 120.00")]))
CONSUBANCO = cajas(
    (1, .05, [(.05, "Consubanco Consucuenta")]), (1, .08, [(.05, "Periodo 01 al 31 de Enero de 2026")]),
    (1, .12, [(.05, "Saldo Inicial del Periodo"), (.5, "$10.00")]), (1, .14, [(.05, "Saldo final (+)"), (.5, "$60.00")]),
    (2, .10, [(.05, "Saldo inicial del periodo")]),
    (2, .14, [(.05, "04 ENE 2026"), (.2, "ABONO POR TRANSF TERCEROS"), (.65, "$80.00"), (.88, "$90.00")]),
    (2, .18, [(.05, "09 ENE 2026"), (.2, "PAGO DE SERVICIOS"), (.75, "$30.00"), (.88, "$60.00")]),
    (2, .30, [(.05, "TOTAL/Saldo final"), (.65, "$80.00"), (.75, "$30.00"), (.88, "$60.00")]))
PLANTILLA = cajas(
    (1, .05, [(.05, "MI BANCO · CUENTA DE AHORRO")]), (1, .08, [(.05, "Periodo del 01/ENE/26 al 31/ENE/26")]),
    (1, .10, [(.05, "SALDO ANTERIOR"), (.86, "1,000.00")]),
    (1, .20, [(.05, "03/ENE/26"), (.2, "TIENDA INVENTADA"), (.75, "120.00"), (.86, "880.00")]), (1, .22, [(.2, "REFERENCIA 123")]),
    (1, .24, [(.05, "10/ENE/26"), (.2, "NÓMINA INVENTADA"), (.62, "500.00"), (.86, "1,380.00")]),
    (1, .30, [(.05, "TOTAL DE DEPÓSITOS"), (.86, "500.00")]), (1, .32, [(.05, "TOTAL DE RETIROS"), (.86, "120.00")]),
    (1, .34, [(.05, "SALDO FINAL"), (.86, "1,380.00")]))
CASOS = {"santander_tc": (SANTANDER_TC, [-350.0, 100.0]), "santander_debito": (SANTANDER_DEB, [500.0, -200.0]),
         "mercadopago": (MERCADOPAGO, [50.0, -30.0]), "consubanco": (CONSUBANCO, [80.0, -30.0])}


class Lectores(unittest.TestCase):
    def test_cada_banco(self):
        for clave, (hoja, montos) in CASOS.items():
            with self.subTest(clave):
                b = bancos.detectar(hoja)
                self.assertEqual(b.clave, clave)
                e = b.leer(hoja)
                self.assertEqual([m.monto for m in e.movimientos], montos)
                self.assertTrue(e.cuadra, e.verificacion)
                self.assertTrue(e.inicio and e.fin)

    def test_descuadre_se_nota(self):
        """Si se pierde un renglón, el Estado no puede decir que cuadra."""
        for clave, (hoja, _) in CASOS.items():
            with self.subTest(clave):
                primero = bancos.BANCOS[clave].leer(hoja).movimientos[0].descripcion.split()[-1]
                renglon = next((c.pag, c.y) for c in hoja if primero in c.texto)
                self.assertFalse(bancos.BANCOS[clave].leer([c for c in hoja if (c.pag, c.y) != renglon]).cuadra)

    def test_caratula(self):
        c = bancos.BANCOS["santander_tc"].caratula(SANTANDER_TC)
        self.assertTrue(c["ok"])
        self.assertEqual((c["saldo"], c["limite_pago"]), (250.0, "2026-03-04"))

    def test_desconocido(self):
        with self.assertRaises(ValueError):
            bancos.detectar(cajas((1, .1, [(.1, "BANCO QUE NO EXISTE")])))

    def test_otro_banco_en_las_transferencias(self):
        """Que un movimiento diga «Santander» en la página 3 no lo vuelve un estado de Santander."""
        with self.assertRaises(ValueError):
            bancos.detectar(cajas((1, .1, [(.1, "OTRO BANCO")]), (3, .1, [(.1, "SANTANDER CUENTA DE CHEQUES")])))

    def test_plantilla(self):
        self.assertNotIn("mibanco", bancos.BANCOS)
        e = _plantilla.leer(PLANTILLA)
        self.assertTrue(e.cuadra, e.verificacion)
        self.assertEqual([(m.fecha, m.monto) for m in e.movimientos], [(date(2026, 1, 3), -120.0), (date(2026, 1, 10), 500.0)])
        self.assertEqual(e.movimientos[0].detalle, "REFERENCIA 123")
