"""Historial de lo que cambias a mano, para poder deshacerlo. Cada renglón guarda cómo estaba y cómo quedó.
Lo que llega solo (estados de cuenta, gastos del iPhone) no se anota: no lo cambiaste tú."""
from __future__ import annotations

import json
import sqlite3

from . import categorias, db, resico

GUARDAR = 1000


class NoSePuede(Exception):
    pass


def anotar(con: sqlite3.Connection, tipo: str, clave: str, antes, despues) -> dict | None:
    """-> el cambio, o None si todo quedó igual."""
    if (antes or "") == (despues or ""):
        return None
    n = con.execute("INSERT INTO historial (tipo, clave, antes, despues) VALUES (?,?,?,?)",
                    (tipo, clave, json.dumps(antes, ensure_ascii=False), json.dumps(despues, ensure_ascii=False))).lastrowid
    con.execute("DELETE FROM historial WHERE id <= ?", (n - GUARDAR,))
    con.commit()
    return uno(con, n)


def _fila(r: sqlite3.Row) -> dict:
    return {**dict(r), "antes": json.loads(r["antes"]), "despues": json.loads(r["despues"]), "deshecho": bool(r["deshecho"])}


def uno(con: sqlite3.Connection, n: int) -> dict | None:
    r = con.execute("SELECT * FROM historial WHERE id=?", (n,)).fetchone()
    return _fila(r) if r else None


def lista(con: sqlite3.Connection, cuantos: int = 100) -> list[dict]:
    return [_fila(r) for r in con.execute("SELECT * FROM historial ORDER BY id DESC LIMIT ?", (cuantos,))]


# ---------- cómo está algo hoy, y cómo dejarlo como estaba ----------
def _regla(patron: str) -> dict | None:
    for i, r in enumerate(categorias.reglas_usuario()):
        if r["patron"] == patron:
            return {"lugar": i, "regla": r}
    return None


def leer(con: sqlite3.Connection, tipo: str, clave: str):
    if tipo == "ajuste":
        r = con.execute("SELECT valor FROM ajustes WHERE clave=?", (clave,)).fetchone()
        return r["valor"] if r else None
    if tipo == "categoria":
        r = con.execute("SELECT categoria_manual FROM movimientos WHERE id=?", (clave,)).fetchone()
        return r["categoria_manual"] if r else None
    if tipo == "apartado":
        return "1" if con.execute("SELECT 1 FROM apartados WHERE clave=?", (clave,)).fetchone() else None
    if tipo == "comercio":                                  # la regla de un comercio y lo que habías corregido a mano en él
        patron, comercio = json.loads(clave)
        return {"regla": _regla(patron), "manuales": dict(con.execute(
            "SELECT id, categoria_manual FROM movimientos WHERE comercio=? AND categoria_manual IS NOT NULL ORDER BY id", (comercio,)).fetchall())}
    raise NoSePuede("cambio desconocido")


def _poner(con: sqlite3.Connection, tipo: str, clave: str, valor):
    if tipo == "ajuste":
        if valor is None:
            con.execute("DELETE FROM ajustes WHERE clave=?", (clave,))
        else:
            db.guardar_ajuste(con, clave, valor)
    elif tipo == "categoria":
        con.execute("UPDATE movimientos SET categoria_manual=? WHERE id=?", (valor, clave))
    elif tipo == "apartado":
        resico.marcar_apartado(con, clave, bool(valor))
    elif tipo == "comercio":
        patron, comercio = json.loads(clave)
        categorias.poner_regla_usuario(patron, valor["regla"])
        con.execute("UPDATE movimientos SET categoria_manual=NULL WHERE comercio=?", (comercio,))
        con.executemany("UPDATE movimientos SET categoria_manual=? WHERE id=?", [(c, i) for i, c in valor["manuales"].items()])
        db.reclasificar(con)
    con.commit()


def alternar(con: sqlite3.Connection, n: int) -> dict:
    """Deshace un cambio; si ya estaba deshecho, lo rehace. No pisa algo que cambiaste después."""
    h = uno(con, n)
    if not h:
        raise NoSePuede("Ese cambio ya no está en el historial.")
    espera, pone = (h["antes"], h["despues"]) if h["deshecho"] else (h["despues"], h["antes"])
    if (leer(con, h["tipo"], h["clave"]) or "") != (espera or ""):
        raise NoSePuede("Eso cambió otra vez después. Deshaz primero el cambio más reciente.")
    _poner(con, h["tipo"], h["clave"], pone)
    con.execute("UPDATE historial SET deshecho=? WHERE id=?", (not h["deshecho"], n))
    con.commit()
    return uno(con, n)
