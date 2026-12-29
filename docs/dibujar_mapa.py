#!/usr/bin/env python3
"""Dibuja el mapa del README: python3 docs/dibujar_mapa.py

GitHub no deja correr JavaScript en un README, pero sí una imagen dentro de un enlace. Por eso el mapa es una sola escena
de 1200 x 1200 cortada en nueve SVG: pegados se ven como uno, y cada pieza lleva a su sección.
Todo sale dos veces: en español en docs/mapa/ y en inglés en docs/mapa/en/.
"""
import math
import random
from pathlib import Path

AQUI = Path(__file__).resolve().parent / "mapa"
LETRA = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
ESTILO = """<style>
.flota{animation:flota 7s ease-in-out infinite}.brilla{animation:brilla 3.4s ease-in-out infinite}.gira{animation:gira 40s linear infinite;transform-box:fill-box;transform-origin:center}
.late{animation:late 2.6s ease-out infinite;transform-box:fill-box;transform-origin:center}.laser{animation:laser 2.8s linear infinite}.acecha{animation:acecha 5s ease-in-out infinite}.ruta{animation:ruta 3s linear infinite}
@keyframes flota{50%{transform:translateY(-7px)}}@keyframes brilla{50%{opacity:.15}}@keyframes gira{to{transform:rotate(360deg)}}@keyframes ruta{to{stroke-dashoffset:-28}}
@keyframes late{0%{transform:scale(.75);opacity:.9}100%{transform:scale(1.35);opacity:0}}@keyframes laser{0%,72%,100%{opacity:0}76%,90%{opacity:1}}@keyframes acecha{50%{transform:translate(-9px,5px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.laser{opacity:.7}}
</style>"""


def esfera(vueltas=3):
    """Un icosaedro partido en triángulos cada vez más chicos: el mismo truco del planeta de la app."""
    t = (1 + 5 ** .5) / 2
    uno = lambda v: tuple(x / math.hypot(*v) for x in v)
    P = [uno(v) for v in [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]]
    C = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    F = [tuple(P[i] for i in c) for c in C]
    for _ in range(vueltas):
        N = []
        for a, b, c in F:
            ab, bc, ca = (uno(tuple((x + y) / 2 for x, y in zip(p, q))) for p, q in ((a, b), (b, c), (c, a)))
            N += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = N
    return F


CARAS = esfera()


def planeta(cx, cy, r, tierra, mar, semilla, polo="#c9d3dc", nivel=.05):
    rnd = random.Random(semilla)
    ondas = [(rnd.uniform(1.2, 3.4), [rnd.uniform(-1, 1) for _ in range(3)], rnd.uniform(0, 6)) for _ in range(5)]
    por = {}
    for cara in CARAS:
        x, y, z = (sum(p[i] for p in cara) / 3 for i in range(3))
        if z < -.04:
            continue
        alto = sum(math.sin(f * (x * d[0] + y * d[1] + z * d[2]) * 2 + s) for f, d, s in ondas) / 5
        base = polo if abs(y) > .86 else tierra if alto > nivel else mar
        luz = max(.13, min(1.12, .3 + .85 * (-.62 * x - .42 * y + .55 * z))) * rnd.uniform(.86, 1.08)
        rgb = [min(255, int(int(base[i:i + 2], 16) * luz)) // 6 * 6 for i in (1, 3, 5)]
        pts = [(cx + p[0] * r, cy + p[1] * r) for p in cara]
        por.setdefault("#%02x%02x%02x" % tuple(rgb), []).append("M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in pts) + "z")
    return "".join(f'<path d="{"".join(L)}" fill="{c}" stroke="{c}" stroke-width=".6"/>' for c, L in por.items())


def enemigo(x, y, e=1.0, giro=0):
    return (f'<g transform="translate({x} {y}) rotate({giro}) scale({e})"><path d="M-34 0L-6-9 22-24 14-6 30 0 14 6 22 24-6 9z" fill="#7a2733"/>'
            '<path d="M-34 0L-6-9 14-6 30 0 14 6-6 9z" fill="#a8394a"/><path d="M-12 0h30" stroke="#ff8a5c" stroke-width="3" stroke-dasharray="5 3"/></g>')


def nave(x, y, e=1.0, giro=0, ala="#8f9bb0"):
    return (f'<g transform="translate({x} {y}) rotate({giro}) scale({e})"><path d="M-20 0l-14-5v10z" fill="#ff9f45" class="brilla"/><path d="M-18-4l-4-18 18 14zM-18 4l-4 18 18-14z" fill="{ala}"/>'
            '<path d="M-20-6h22l22 6-22 6h-22z" fill="#e6ebf2"/><circle cx="2" r="4" fill="#4c86dd"/></g>')


def estrellas(ancho, alto, n, semilla):
    rnd = random.Random(semilla)
    return [(rnd.uniform(0, ancho), rnd.uniform(0, alto), rnd.choice((.8, 1, 1.3, 1.9)), rnd.random() < .22, rnd.uniform(0, 3)) for _ in range(n)]


def pinta(E, x0=0, y0=0, w=1e9, h=1e9):
    return "".join(f'<circle cx="{x - x0:.0f}" cy="{y - y0:.0f}" r="{r}" fill="#dfe8ff" opacity=".7"' + (f' class="brilla" style="animation-delay:-{d:.1f}s"/>' if b else "/>")
                   for x, y, r, b, d in E if x0 <= x < x0 + w and y0 <= y < y0 + h)


def torreta(ang, cx, cy, r):
    return (f'<g transform="rotate({ang} {cx} {cy}) translate({cx} {cy - r})"><path d="M-15 5l5-13h20l5 13z" fill="#56617c"/><path d="M-3-8v-18h6v18z" fill="#aab4c6"/>'
            f'<path d="M-4-25l4-9 4 9z" fill="#86e0a0"/><path d="M0-38v-46" stroke="#86e0a0" stroke-width="2.4" stroke-linecap="round" class="laser" style="animation-delay:{ang / 40:.1f}s"/></g>')


def estacion():
    muelle = lambda x, y, s: f'<path d="M{x} {y}h74v8h-74z" fill="#6f7b93"/>' + "".join(
        f'<g transform="translate({x + 15 + i * 22} {y + (0 if s < 0 else 8)}) scale(1 {-s})"><path d="M-7 0v24l7 13 7-13v-24z" fill="{c}"/><path d="M-7 8h14v6h-14z" fill="#0b1120" opacity=".35"/></g>'
        for i, c in enumerate(("#d0694a", "#5b87c9", "#6fa06c")))
    return ('<g class="flota"><path d="M62 156h276v18h-276z" fill="#7c879d"/><path d="M62 156h276v7h-276z" fill="#a2acc0"/>' +
            "".join(f'<path d="M{x + 33} {y}h8v34h-8z" fill="#56617c"/>' for x in (66, 260) for y in (124, 172)) +
            muelle(66, 118, -1) + muelle(260, 118, -1) + muelle(66, 204, 1) + muelle(260, 204, 1) +
            '<path d="M200 117l42 24v48l-42 24-42-24v-48z" fill="#3b455c"/><path d="M200 131l30 17v34l-30 17-30-17v-34z" fill="#56617c"/><path d="M200 143l19 11v22l-19 11-19-11v-22z" fill="#5fa8f2" class="brilla"/></g>')


def telefono():
    return ('<g class="flota"><rect x="146" y="58" width="108" height="214" rx="20" fill="#2a3246" stroke="#7c879d" stroke-width="3"/><rect x="154" y="67" width="92" height="196" rx="13" fill="#0a1020"/>'
            + planeta(200, 146, 34, "#5f9a55", "#24548c", 21) + '<rect x="166" y="200" width="68" height="9" rx="4.5" fill="#26314a"/><rect x="166" y="200" width="46" height="9" rx="4.5" fill="#86e0a0"/>'
            '<rect x="166" y="218" width="68" height="9" rx="4.5" fill="#26314a"/><rect x="166" y="218" width="28" height="9" rx="4.5" fill="#f2b632"/><rect x="180" y="74" width="40" height="8" rx="4" fill="#2a3246"/></g>'
            + "".join(f'<path d="M{200 + s * (72 + i * 17)} {140 - i * 13}q{s * (13 + i * 5)} {25 + i * 13} 0 {50 + i * 26}" fill="none" stroke="#5fa8f2" stroke-width="4" stroke-linecap="round" class="brilla" style="animation-delay:{i * .4}s"/>' for s in (-1, 1) for i in range(3)))


def motor():
    d = "".join(f'<path d="M191 78h18v24h-18z" transform="rotate({a} 200 165)" fill="#8f9bb0"/>' for a in range(0, 360, 30))
    hoja = lambda x, y, g: f'<g transform="translate({x} {y}) rotate({g})"><path d="M-17-22h26l8 8v36h-34z" fill="#eef1f6"/><path d="M-10-8h18M-10 0h18M-10 8h12" stroke="#8f9bb0" stroke-width="3"/><path d="M-17 12h34v10h-34z" fill="#c8453d"/></g>'
    moneda = lambda x, y: f'<g transform="translate({x} {y})"><circle r="15" fill="#c98f1d"/><circle r="11" fill="#f2b632"/><path d="M0-6v12M-4-3h8M-4 3h8" stroke="#8a5a00" stroke-width="2.4"/></g>'
    return ('<path d="M52 165h296" stroke="#56617c" stroke-width="5" stroke-dasharray="10 8" class="ruta"/>' + f'<g class="gira">{d}<circle cx="200" cy="165" r="68" fill="#56617c"/><circle cx="200" cy="165" r="50" fill="#0d1424"/></g>'
            '<circle cx="200" cy="165" r="33" fill="#5fa8f2" class="late"/><circle cx="200" cy="165" r="25" fill="#9fd0ff"/><circle cx="200" cy="165" r="14" fill="#fff" class="brilla"/>'
            f'<g class="flota">{hoja(58, 128, -12)}{hoja(76, 208, 9)}</g><g class="flota" style="animation-delay:-3s">{moneda(334, 126)}{moneda(350, 170)}{moneda(326, 210)}</g>')


def escudo():
    return ('<circle cx="200" cy="165" r="98" fill="none" stroke="#86e0a0" stroke-width="3" class="late"/><g class="flota"><path d="M200 66l80 27v64q0 66-80 104-80-38-80-104v-64z" fill="#2f7d56"/>'
            '<path d="M200 66l80 27v64q0 66-80 104z" fill="#23634a"/><path d="M200 84l63 21v53q0 52-63 83-63-31-63-83v-53z" fill="none" stroke="#9fe8b8" stroke-width="3" opacity=".6"/>'
            '<path d="M178 156v-15a22 22 0 0 1 44 0v15" fill="none" stroke="#eef1f6" stroke-width="9"/><rect x="164" y="153" width="72" height="54" rx="9" fill="#eef1f6"/><circle cx="200" cy="175" r="7" fill="#23634a"/><path d="M197 177h6v16h-6z" fill="#23634a"/></g>')


def ficha(x, y, g, c):
    return f'<g transform="translate({x} {y}) rotate({g})"><rect x="-27" y="-17" width="54" height="34" rx="5" fill="{c}"/><rect x="-20" y="-9" width="11" height="8" rx="2" fill="#f2cf7a"/><path d="M-20 8h24" stroke="#fff" stroke-width="3" opacity=".7"/></g>'


PIEZAS = [
    ("inicio", "Inicio", "¿Cómo voy hoy?", lambda: '<circle cx="200" cy="165" r="112" fill="none" stroke="#ff8a5c" stroke-width="3" opacity=".55" class="brilla"/><g class="flota">'
     + planeta(200, 165, 98, "#5f9a55", "#24548c", 4) + '</g><path d="M306 84L238 140" stroke="#ff8a5c" stroke-width="4" stroke-linecap="round" class="laser"/><path d="M76 236l64-32" stroke="#86e0a0" stroke-width="3" class="laser" style="animation-delay:1.2s"/>'
     f'<g class="acecha">{enemigo(332, 64, .9, -38)}</g>' + nave(60, 244, .9, -26)),
    ("movimientos", "Movimientos", "¿En qué se fue?", estacion),
    ("plan", "Plan", "¿Qué quiero lograr?", lambda: '<g class="flota">' + planeta(262, 142, 78, "#c98a55", "#8a3f33", 9, "#e8c79a") + '<path d="M262 66v-42" stroke="#e6ebf2" stroke-width="4"/><path d="M264 25l34 11-34 11z" fill="#f2b632"/></g>'
     '<path d="M40 262Q100 250 172 178" fill="none" stroke="#f2cf7a" stroke-width="4" stroke-dasharray="3 11" stroke-linecap="round" class="ruta"/>' + nave(112, 228, 1.15, -36)),
    ("calendario", "Calendario", "¿Qué viene?", lambda: "".join(f'<path d="M{150 + i * 62} 62q{26 + i * 8} 103 0 206" fill="none" stroke="#5d6a94" stroke-width="2" {"stroke-dasharray=" + chr(34) + "6 6" + chr(34) if not i else ""}/>' for i in range(4))
     + '<g class="flota">' + planeta(88, 165, 72, "#7a68b8", "#3a3575", 13, "#cfc8ee") + '</g>' + "".join(f'<path d="M{x - 30} {y}L{150} {165 + (y - 165) * .3:.0f}" stroke="#a8394a" stroke-width="2" stroke-dasharray="4 6"/><circle cx="{x}" cy="{y}" r="30" fill="none" stroke="#ff8a5c" stroke-width="2" class="late" style="animation-delay:{d}s"/><g class="acecha" style="animation-delay:-{d}s">{enemigo(x, y, e)}</g>'
                                                                 for x, y, e, d in ((232, 92, .72, 0), (300, 168, .84, .8), (350, 246, .62, 1.6)))),
    ("cuentas", "Cuentas", "¿Cuánto tengo y cuánto debo?", lambda: '<g class="flota"><path d="M60 196a146 40 -14 0 1 280-62" fill="none" stroke="#c9a24a" stroke-width="7" opacity=".5"/>' + planeta(200, 165, 82, "#4f8fc4", "#2c5f9e", 17, "#a9d2ee")
     + '<path d="M60 196a146 40 -14 0 0 280-62" fill="none" stroke="#f2cf7a" stroke-width="7"/>' + ficha(92, 216, -4, "#a8322d") + ficha(205, 212, -13, "#2b3242") + ficha(309, 166, -26, "#3a78bd") + '</g>'),
    ("impuestos", "Impuestos", "¿Qué le debo al SAT?", lambda: f'<g class="acecha">{enemigo(318, 58, .8, -50)}</g><g class="flota">' + "".join(torreta(a, 200, 192, 80) for a in (-68, -34, 0, 34, 68)) + planeta(200, 192, 80, "#4d8a63", "#2b5b4d", 25, "#b9d8c4") + '</g>'),
    ("iphone", "iPhone", "La misma app, en tu bolsa", telefono),
    ("motor", "Cuarto de máquinas", "Cómo lo hace todo", motor),
    ("escudo", "Escudo", "Por qué nadie más lo ve", escudo),
]


def svg(w, h, cuerpo, titulo):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{titulo}" font-family="{LETRA}"><title>{titulo}</title>{ESTILO}<rect width="{w}" height="{h}" fill="#070b14"/>{cuerpo}</svg>'


INGLES = {
    "inicio": ("Home", "How am I doing today?"), "movimientos": ("Transactions", "Where did it go?"), "plan": ("Plan", "What do I want?"),
    "calendario": ("Calendar", "What's coming?"), "cuentas": ("Accounts", "What do I have and owe?"), "impuestos": ("Taxes", "What do I owe the SAT?"),
    "iphone": ("iPhone", "The same app, in your pocket"), "motor": ("Engine room", "How it does it all"), "escudo": ("Shield", "Why nobody else sees it")}
PORTADA = {
    "es": ("Tu dinero es un planeta. Defiéndelo.", "Lee tus estados de cuenta en tu propia Mac,", "sin pedirte jamás la clave de tu banco."),
    "en": ("Your money is a planet. Defend it.", "Reads your bank statements on your own Mac,", "and never asks for your bank password.")}
TAPADO = {
    "es": ("Lo que hay en tu PDF", "Lo que ve el agente", "Se queda en tu Mac", "Ni nombres, ni comercios, ni montos"),
    "en": ("What your PDF says", "What the agent sees", "Stays on your Mac", "No names, no merchants, no amounts")}
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def tapado(lengua):
    """El mismo estado de cuenta (inventado) antes y después de taparlo."""
    real, visto, casa, nada = TAPADO[lengua]
    filas = [("ANA INVENTADA SOTO", "", "XXX XXXXXXXXX XXXX", ""), ("PERIODO 01-ENE-2026 AL 31-ENE-2026", "", "PERIODO 99-ENE-9999 AL 99-ENE-9999", ""),
             ("05-ENE  TAQUERIA LA INVENTADA", "$185.00", "99-ENE  XXXXXXXX LA XXXXXXXXX", "$999.99"), ("09-ENE  FARMACIA DEMO", "$342.50", "99-ENE  XXXXXXXX XXXX", "$999.99"),
             ("15-ENE  NOMINA ESTUDIO DEMO", "$12,400.00", "99-ENE  NOMINA XXXXXXX XXXX", "$99,999.99"), ("SALDO FINAL", "$18,276.31", "SALDO FINAL", "$99,999.99")]

    def hoja(x, titulo, pie, col, papel, tinta, marca):
        t = (f'<text x="{x + 262}" y="46" text-anchor="middle" fill="#f4f6fb" font-size="24" font-weight="700">{titulo}</text>'
             f'<rect x="{x}" y="68" width="524" height="262" rx="12" fill="{papel}"/><rect x="{x}" y="68" width="524" height="10" rx="5" fill="{marca}"/>')
        for i, f in enumerate(filas):
            y, fuerte = 112 + i * 38 + (8 if i > 1 else 0), ' font-weight="700"' if i in (0, 5) else ""
            t += f'<text x="{x + 24}" y="{y}" fill="{tinta}" font-size="17"{fuerte} font-family="{MONO}" xml:space="preserve">{f[col]}</text>'
            t += f'<text x="{x + 500}" y="{y}" text-anchor="end" fill="{tinta}" font-size="17"{fuerte} font-family="{MONO}">{f[col + 1]}</text>' if f[col + 1] else ""
        return t + f'<text x="{x + 262}" y="364" text-anchor="middle" fill="#8fa0c6" font-size="18">{pie}</text>'
    escudo_chico = ('<circle cx="600" cy="196" r="36" fill="none" stroke="#86e0a0" stroke-width="3" class="late"/><path d="M600 160l28 10v24q0 24-28 38-28-14-28-38v-24z" fill="#2f7d56"/>'
                    '<path d="M586 196l10 10 19-21" fill="none" stroke="#eef1f6" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>')
    return svg(1200, 390, pinta(estrellas(1200, 390, 90, 11)) + hoja(30, real, casa, 0, "#f6f3ea", "#26241f", "#c8453d") + hoja(646, visto, nada, 2, "#111a2e", "#9fe8b8", "#86e0a0") + escudo_chico, f"{real} / {visto}")


def dibuja(lengua, aqui):
    aqui.mkdir(parents=True, exist_ok=True)
    E = estrellas(1200, 1200, 420, 7)
    ruta = "M200 165C400 60 420 270 600 165S900 60 1000 165C1190 300 1130 420 1000 565S700 470 600 565S300 660 200 565C10 640 60 860 200 965S480 860 600 965S880 1060 1000 965"
    for i, (clave, nombre, sub, dibujo) in enumerate(PIEZAS):
        if lengua == "en":
            nombre, sub = INGLES[clave]
        x0, y0 = i % 3 * 400, i // 3 * 400
        pie = (f'<text x="200" y="330" text-anchor="middle" fill="#f4f6fb" font-size="29" font-weight="700">{nombre}</text>'
               f'<text x="200" y="360" text-anchor="middle" fill="#a9b6d3" font-size="19">{sub}</text>')
        camino = f'<path d="{ruta}" transform="translate({-x0} {-y0})" fill="none" stroke="#46557d" stroke-width="3" stroke-dasharray="2 12" stroke-linecap="round" class="ruta"/>'
        (aqui / f"{clave}.svg").write_text(svg(400, 400, pinta(E, x0, y0, 400, 400) + camino + dibujo() + pie, f"{nombre}: {sub}"))
    lema, a, b = PORTADA[lengua]
    P = (pinta(estrellas(1200, 430, 170, 3)) + '<circle cx="905" cy="222" r="188" fill="none" stroke="#ff8a5c" stroke-width="4" opacity=".5" class="brilla"/>' + planeta(905, 222, 168, "#5f9a55", "#24548c", 4)
         + '<path d="M1098 96L985 168" stroke="#ff8a5c" stroke-width="6" stroke-linecap="round" class="laser"/><path d="M706 330l98-42" stroke="#86e0a0" stroke-width="4" class="laser" style="animation-delay:1.1s"/><path d="M1080 356l-78-48" stroke="#ff8a5c" stroke-width="5" class="laser" style="animation-delay:1.9s"/>'
         + f'<g class="acecha">{enemigo(1130, 74, 1.3, -32)}</g><g class="acecha" style="animation-delay:-2s">{enemigo(1112, 376, 1.05, 32)}</g><g class="flota">{nave(676, 342, 1.3, -22)}</g><g class="flota" style="animation-delay:-3s">{nave(742, 92, .9, 14, "#c98f1d")}</g>'
         + '<text x="64" y="196" fill="#f4f6fb" font-size="82" font-weight="800" letter-spacing="-2">Mis Finanzas</text><text x="68" y="248" fill="#c5d0e8" font-size="28">'
         + f'{lema}</text><text x="68" y="292" fill="#8fa0c6" font-size="21">{a}</text><text x="68" y="320" fill="#8fa0c6" font-size="21">{b}</text>')
    (aqui / "portada.svg").write_text(svg(1200, 430, P, f"Mis Finanzas. {lema}"))
    (aqui / "tapado.svg").write_text(tapado(lengua))


def main():
    dibuja("es", AQUI)
    dibuja("en", AQUI / "en")


if __name__ == "__main__":
    main()
