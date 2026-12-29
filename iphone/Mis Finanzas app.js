// Variables used by Scriptable.
// These must be at the very top of the file. Do not edit.
// icon-color: deep-blue; icon-glyph: globe-americas;
// Mis Finanzas completa en tu iPhone, con la copia cifrada que deja tu Mac en iCloud. Lo que cambies se guarda cifrado y la Mac lo recoge al abrirse.
const BASE = Script.name(), fm = FileManager.iCloud(), en = n => fm.joinPath(fm.documentsDirectory(), n);
// iCloud a veces entrega un archivo a medio bajar: se revisa que esté completo y, si no, se vuelve a pedir.
async function leer(n, completo) {
  const r = en(n), espera = completo === esPagina; if (!espera && !fm.fileExists(r)) return "";
  for (let i = 0; i < 8; i++) {
    try { if (!fm.fileExists(r)) throw 0; await fm.downloadFileFromiCloud(r); const s = fm.readString(r); if (s && completo(s)) return s; } catch (e) {}
    await new Promise(ok => Timer.schedule(700, false, ok));
  }
  return null;
}
const esPagina = s => s.trimEnd().endsWith("</html>"), esCifrado = s => { try { return !!JSON.parse(s).sello; } catch (e) { return false; } };
async function aviso(titulo, texto) { const a = new Alert(); a.title = titulo; a.message = texto; a.addAction("OK"); await a.present(); }
// ---------- el widget: tu planeta, y al tocarlo se abre la app ----------
// Lee el mismo resumen que el otro widget, nunca la copia cifrada. Sin montos, porque se ve sin poner tu clave; con «montos» en «Parameter» dice cuánto te queda.
const INICIO = /(?=\d{4}-\d\d-\d\d \d\d:\d\d:\d\d \|)/, pesos = n => (n < 0 ? "-$" : "$") + String(Math.abs(Math.round(n))).replace(/\B(?=(\d{3})+$)/g, ",");
function montoDe(t) { t = t.replace(/[\s$]|MXN/g, ""); if (/^\d{1,3}(,\d{3})+(\.\d+)?$/.test(t)) t = t.replace(/,/g, ""); t = t.replace(",", "."); return /^\d+(\.\d+)?$/.test(t) ? +t : 0; }
// Lo último que calculó la Mac más lo que anotaste después. Mismas reglas que el planeta de la app: 80% es cerca, más de 100% es ataque.
function comoVa(r, texto, hoy) {
  if (!r) return {e: "ciego", titulo: "Tu planeta te espera", frase: "Abre Mis Finanzas en tu Mac para ver cómo va.", libre: null};
  const mes = hoy.slice(0, 7), leidos = new Set(r.leidos || []), cats = r.categorias.map(c => ({...c})); let nuevos = 0, ultimo = r.ultimo || "";
  if (r.mes !== mes) return {e: "ciego", titulo: "Mes nuevo", frase: "Abre Mis Finanzas en tu Mac para empezarlo.", libre: null};
  for (const g of texto.split(INICIO)) {
    const p = g.replace(/\s+/g, " ").trim().split("|").map(x => x.trim()); if (p.length < 5 || !p[0].startsWith(mes) || leidos.has(p[0])) continue;
    const monto = montoDe(p[1]); if (!monto) continue; let cat = p[p.length - 2]; if (cat.toLowerCase() === "que la app decida") cat = (r.aprendidas || {})[p.slice(2, -2).join(" | ").toLowerCase()] || "";
    nuevos += monto; if (p[0].slice(0, 10) > ultimo) ultimo = p[0].slice(0, 10); const f = cats.find(x => x.c === cat); if (f) f.gastado += monto;
  }
  const v = cats.filter(c => c.gastado > 0).map(c => ({c: c.c, p: c.tope > 0 ? c.gastado / c.tope : 9})).sort((a, b) => b.p - a.p)[0], pasado = cats.reduce((s, c) => s + Math.max(0, c.gastado - c.tope), 0), libre = r.libre - nuevos;
  if (v && v.p > 1) return {p: v.p, e: "ataque", titulo: "Bajo ataque", frase: `Te pasaste en ${v.c}.`, vidrio: .02 + .22 * (1 - Math.exp(-pasado / 1800)), libre};
  if (v && v.p >= .8) return {p: v.p, e: "cerca", titulo: "Enemigos cerca", frase: `${v.c} ya va al ${Math.round(v.p * 100)}%.`, libre};
  if (!cats.length) return {e: "ciego", titulo: "Sin límites todavía", frase: "Pon uno en Plan para defender tu planeta.", libre};
  const dias = ultimo ? Math.round((Date.parse(hoy) - Date.parse(ultimo)) / 864e5) : 99;
  if (r.faltan !== false && dias > 5) return {e: "ciego", titulo: "Sin noticias", frase: "¿Hay gastos por anotar?", libre};
  return {p: v ? v.p : 0, e: "calma", titulo: "Todo en calma", frase: "Ningún límite en riesgo.", libre};
}
function dibujaPlaneta(W, H, CX, CY, R, e, vidrio, hora) {
  const g = new DrawContext(); g.size = new Size(W, H); g.opaque = true; g.respectScreenScale = true;
  const TAU = Math.PI * 2, col = (r, v, b, a = 1) => new Color("#" + [r, v, b].map(x => Math.max(0, Math.min(255, Math.round(x))).toString(16).padStart(2, "0")).join(""), a), hex = c => new Color(c);
  const O = (x, y, r, c) => { g.setFillColor(c); g.fillEllipse(new Rect(x - r, y - r, 2 * r, 2 * r)); };
  const poli = (P, c, orilla) => { const p = new Path(); P.forEach((q, i) => i ? p.addLine(new Point(q[0], q[1])) : p.move(new Point(q[0], q[1]))); p.closeSubpath(); g.addPath(p); g.setFillColor(c); g.fillPath(); if (orilla) { g.addPath(p); g.setStrokeColor(c); g.setLineWidth(.6); g.strokePath(); } };
  const raya = (x, y, a, b, ancho, c) => { const p = new Path(); p.move(new Point(x, y)); p.addLine(new Point(a, b)); g.addPath(p); g.setStrokeColor(c); g.setLineWidth(ancho); g.strokePath(); };
  let sem = 11; const rs = () => (sem = sem * 16807 % 2147483647) / 2147483647, norm = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); }, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const ondas = Array.from({length: 12}, (_, i) => ({d: norm([rs() - .5, rs() - .5, rs() - .5]), f: 1.6 + i * .75, p: rs() * TAU, a: 1 / (1 + i * .42)}));
  g.setFillColor(hex("#080b14")); g.fillRect(new Rect(0, 0, W, H));
  for (let i = 0; i < W * H / 1100; i++) O(rs() * W, rs() * H, rs() < .14 ? 1.1 : .6, col(225, 232, 250, .25 + rs() * .6));
  // La esfera de la app, con los mismos continentes
  const V = [], t = (1 + Math.sqrt(5)) / 2; [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]].forEach(v => V.push(norm(v)));
  let f = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
  for (let k = 0; k < 3; k++) { const M = {}, mid = (a, b) => { const q = a < b ? a + "_" + b : b + "_" + a; return M[q] ??= V.push(norm(V[a].map((x, i) => x + V[b][i]))) - 1; }, n = []; for (const [a, b, c] of f) { const x = mid(a, b), y = mid(b, c), z = mid(c, a); n.push([a, x, z], [b, y, x], [c, z, y], [x, y, z]); } f = n; }
  const ci = Math.cos(.38), si = Math.sin(.38), L = norm([-.62, -.42, .66]), giro = e === "ataque" ? 0 : hora / 24 * TAU, cg = Math.cos(giro), sg = Math.sin(giro), BR = norm([L[0], L[1], L[2] + 1]), golpe = norm([.34, -.04, .94]), ataque = e === "ataque";
  const rota = v => { const x = v[0] * cg + v[2] * sg, z = v[2] * cg - v[0] * sg; return [x * ci - v[1] * si, x * si + v[1] * ci, z]; };
  const halo = ataque ? [255, 84, 58] : e === "cerca" ? [255, 190, 80] : [110, 190, 255]; for (let i = 7; i > 0; i--) O(CX, CY, R * (1 + i * .022), col(...halo, .055));
  O(CX, CY, R, hex("#0b1626")); const P = V.map(rota), alcance = 1 - 2 * (vidrio || 0);   // casquete con esa parte de la esfera
  for (const v of f) {
    const c = norm([0, 1, 2].map(i => V[v[0]][i] + V[v[1]][i] + V[v[2]][i])), h = ondas.reduce((s, o) => s + o.a * Math.sin(o.f * dot(c, o.d) + o.p), 0), j = rs() * 14 - 7, luz = rs(), n = rota(c); if (n[2] < -.05) continue;
    const polo = Math.abs(c[1]) > .84 + luz * .05, tierra = h > .5, l = Math.max(0, dot(n, L)), k = .13 + l * 1.02;
    let q = (polo ? [226, 234, 242] : h > 2.7 ? [142 + j, 128 + j, 112 + j] : h > 1.6 ? [70 + j, 122 + j, 72 + j] : tierra ? [104 + j, 152 + j, 82 + j] : h > .15 ? [48 + j, 136 + j, 168 + j] : [27 + j, 84 + j, 136 + j]).map(x => x * k);
    if (tierra && !polo && luz > .91 && l < .24) q = [240, 190, 105];
    if (ataque) { const d = dot(n, golpe); if (d > alcance + (luz - .5) * .035) { const m = .3 + l * .95, b = Math.pow(Math.max(0, dot(n, BR) + (luz - .5) * .09), 26); q = [(30 + luz * 22) * m + b * 150, (37 + luz * 26) * m + b * 178, (46 + luz * 30) * m + b * 196]; if (luz > .94) q = [255, 110, 40]; } if (d > .985) q = [255, 236, 215]; else if (d > .955) q = [255, 140 + luz * 50, 80]; }
    if (e === "ciego") q = q.map(x => x * .55 + 14);
    poli(v.map(i => [CX + P[i][0] * R, CY + P[i][1] * R]), col(...q), true);
  }
  const nave = (x, y, a, s, piezas) => { const c = Math.cos(a) * s, z = Math.sin(a) * s; for (const [p, k] of piezas) poli(p.map(([m, n]) => [x + m * c - n * z, y + m * z + n * c]), hex(k)); };
  const CRUCERO = [[[[60, 0], [22, -9], [4, -30], [34, -38], [-14, -36], [-34, -14], [-52, -8], [-44, 0], [-52, 8], [-34, 14], [-14, 36], [34, 38], [4, 30], [22, 9]], "#4a1f2c"], [[[60, 0], [22, -9], [-30, -7], [-40, 0], [-30, 7], [22, 9]], "#6d2a3c"], [[[4, -30], [34, -38], [-14, -36], [-22, -24]], "#8c3447"], [[[4, 30], [34, 38], [-14, 36], [-22, 24]], "#8c3447"], ...[0, 1, 2, 3, 4].map(i => [[[-24 + i * 12, -1.6], [-18 + i * 12, -1.6], [-18 + i * 12, 1.6], [-24 + i * 12, 1.6]], "#ff6a4d"])];
  const CAZA = [[[[9, 0], [-1, -3], [-3, -10], [7, -13], [-7, -12], [-8, 0], [-7, 12], [7, 13], [-3, 10], [-1, 3]], "#8a2f44"], [[[4, 0], [-3, -2], [-3, 2]], "#ff6a4d"]];
  const LANZA = [[[[16, 0], [-2, -3], [-11, -2.5], [-11, 2.5], [-2, 3]], "#d9dee8"], [[[-1, -3], [-9, -11], [-12, -11], [-9, -2]], "#8d98ad"], [[[-1, 3], [-9, 11], [-12, 11], [-9, 2]], "#8d98ad"], [[[5, -1.6], [0, -2], [0, 2], [5, 1.6]], "#ffc53d"]];
  const CARGO = [[[[46, -5], [34, -9], [-40, -9], [-46, -4], [-46, 6], [-40, 10], [34, 10], [46, 5]], "#8b8f98"], ...["#b5673c", "#3f7fb5", "#c9a13b", "#5fa37a"].map((c, i) => [[[-34 + i * 16, -15], [-21 + i * 16, -15], [-21 + i * 16, 8], [-34 + i * 16, 8]], c]), [[[34, -13], [43, -8], [43, 1], [34, 1]], "#d9dee8"]];
  const u = R / 120, en = (a, d) => [CX + Math.cos(a) * R * d, CY + Math.sin(a) * R * d], hacia = (x, y) => Math.atan2(CY - y, CX - x);
  if (ataque || e === "cerca") {
    const d = ataque ? 1.27 : 1.42; [[-.5, .62], [.62, .5], [-1.35, .46]].forEach(([a, s], i) => { const [x, y] = en(a, d); const v = hacia(x, y); nave(x, y, v, s * u, CRUCERO);
      if (i === 0) { const nx = x + Math.cos(v) * 60 * s * u, ny = y + Math.sin(v) * 60 * s * u, gx = CX + golpe[0] * R, gy = CY + golpe[1] * R, bola = (x, y, r) => { for (let k = 6; k > 0; k--) O(x, y, r * k / 6, col(255, 60 + (6 - k) * 38, 95 + (6 - k) * 30, .16)); O(x, y, r * .16, hex("#ffffff")); };
        if (ataque) for (const [w, c] of [[15, col(255, 40, 90, .16)], [9, col(255, 70, 110, .32)], [4.5, col(255, 165, 185, .85)], [1.8, hex("#ffffff")]]) raya(nx, ny, gx, gy, w * u, c);
        bola(nx, ny, R * (ataque ? .13 : .09)); if (ataque) bola(gx, gy, R * .26); } });
    for (const [a, q] of [[.1, 1.36], [1.15, 1.22], [-.95, 1.2]]) { const [x, y] = en(a, q); nave(x, y, hacia(x, y), .7 * u, CAZA); }
    for (const [a, q] of [[2.6, .82], [-2.5, 1.12], [1.9, 1.1]]) { const [x, y] = en(a, q); nave(x, y, Math.atan2(CY - R * .4 - y, CX + R - x), .85 * u, LANZA); }
  } else if (e === "calma") { nave(CX - R * .98, CY + R * .82, -.3, .62 * u, CARGO); for (const [a, q] of [[-.7, 1.18], [.35, 1.22], [-2.4, 1.16]]) { const [x, y] = en(a, q); nave(x, y, a + 1.9, .85 * u, LANZA); } }
  // Sombra suave abajo, para que el texto siempre se lea
  for (let i = 0; i < 26; i++) { g.setFillColor(new Color("#080b14", i / 26 * .9)); g.fillRect(new Rect(0, H - 92 + i * 3.54, W, 3.6)); }
  return g.getImage();
}
// Pantalla bloqueada: iOS la pinta de un solo color, así que todo es blanco con más o menos fuerza. El anillo es tu límite más apretado.
function dibujaMini(D, s) {
  const g = new DrawContext(); g.size = new Size(D, D); g.opaque = false; g.respectScreenScale = true;
  const TAU = Math.PI * 2, C = D / 2, ro = D / 2 - 2.6, R = ro - 5.5, bl = a => new Color("#ffffff", Math.max(0, Math.min(1, a))), norm = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); }, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const poli = (P, a) => { const p = new Path(); P.forEach((q, i) => i ? p.addLine(new Point(q[0], q[1])) : p.move(new Point(q[0], q[1]))); p.closeSubpath(); g.addPath(p); g.setFillColor(bl(a)); g.fillPath(); };
  const arco = (a, b, op) => { const p = new Path(), n = Math.max(2, Math.ceil((b - a) * 14)); for (let i = 0; i <= n; i++) { const k = a + (b - a) * i / n - TAU / 4, q = new Point(C + Math.cos(k) * ro, C + Math.sin(k) * ro); i ? p.addLine(q) : p.move(q); } g.addPath(p); g.setStrokeColor(bl(op)); g.setLineWidth(3.6); g.strokePath(); };
  if (s.e === "ciego") for (let i = 0; i < 12; i++) arco(i * TAU / 12, (i + .45) * TAU / 12, .45);      // sin datos: anillo punteado, nunca «vas bien»
  else { arco(0, TAU, .24); if (s.p > 0) arco(0, TAU * Math.min(1, s.p), 1); }
  let sem = 11; const rs = () => (sem = sem * 16807 % 2147483647) / 2147483647, ondas = Array.from({length: 12}, (_, i) => ({d: norm([rs() - .5, rs() - .5, rs() - .5]), f: 1.6 + i * .75, p: rs() * TAU, a: 1 / (1 + i * .42)}));
  const V = [], k = (1 + Math.sqrt(5)) / 2; [[-1, k, 0], [1, k, 0], [-1, -k, 0], [1, -k, 0], [0, -1, k], [0, 1, k], [0, -1, -k], [0, 1, -k], [k, 0, -1], [k, 0, 1], [-k, 0, -1], [-k, 0, 1]].forEach(v => V.push(norm(v)));
  let f = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
  for (let i = 0; i < 2; i++) { const M = {}, mid = (a, b) => { const q = a < b ? a + "_" + b : b + "_" + a; return M[q] ??= V.push(norm(V[a].map((x, j) => x + V[b][j]))) - 1; }, n = []; for (const [a, b, c] of f) { const x = mid(a, b), y = mid(b, c), z = mid(c, a); n.push([a, x, z], [b, y, x], [c, z, y], [x, y, z]); } f = n; }
  const ci = Math.cos(.38), si = Math.sin(.38), L = norm([-.62, -.42, .66]), golpe = norm([.12, .2, .97]), P = V.map(([x, y, z]) => [x * ci - y * si, x * si + y * ci, z]);
  for (const v of f) {
    const c = norm([0, 1, 2].map(i => V[v[0]][i] + V[v[1]][i] + V[v[2]][i])), n = [c[0] * ci - c[1] * si, c[0] * si + c[1] * ci, c[2]]; if (n[2] < 0) continue;
    const tierra = ondas.reduce((q, o) => q + o.a * Math.sin(o.f * dot(c, o.d) + o.p), 0) > .5, l = Math.max(0, dot(n, L)); let a = tierra || Math.abs(c[1]) > .86 ? .4 + l * .6 : .1 + l * .24; if (s.e === "ciego") a *= .5;
    if (s.e === "ataque") { if (dot(n, norm([.42, -.05, .9])) > .7) a = 0; }
    if (a) poli(v.map(i => [C + P[i][0] * R, C + P[i][1] * R]), a);
  }
  // Las naves van en el lado oscuro, donde se distinguen
  const nave = (x, y, an, e) => { const c = Math.cos(an) * e, z = Math.sin(an) * e; poli([[11, 0], [-8, -8], [-4, 0], [-8, 8]].map(([m, q]) => [x + m * c - q * z, y + m * z + q * c]), 1); };
  const u = D / 76; if (s.e === "ataque") { const x = C + R * .6, y = C - R * .5, a = C + golpe[0] * R, b = C + golpe[1] * R, p = new Path(); p.move(new Point(x, y)); p.addLine(new Point(a, b)); g.addPath(p); g.setStrokeColor(bl(1)); g.setLineWidth(2 * u); g.strokePath(); for (let i = 0; i < 5; i++) { const k = 2.1 + (i - 2) * .62, m = new Path(); m.move(new Point(a + Math.cos(k) * 4.5 * u, b + Math.sin(k) * 4.5 * u)); m.addLine(new Point(a + Math.cos(k) * 8.5 * u, b + Math.sin(k) * 8.5 * u)); g.addPath(m); g.setLineWidth(1.5 * u); g.strokePath(); } g.setFillColor(bl(1)); g.fillEllipse(new Rect(a - 3 * u, b - 3 * u, 6 * u, 6 * u)); nave(x, y, Math.atan2(b - y, a - x), .95 * u); }
  else if (s.e === "cerca") { nave(C + R * .5, C - R * .32, 2.85, .8 * u); nave(C + R * .55, C + R * .36, 3.4, .62 * u); }
  return g.getImage();
}
function widgetBloqueada(w, s, fam) {
  const blanco = new Color("#ffffff"), texto = (en, t, f, n = 1, op = 1) => { const q = en.addText(t); q.font = f; q.textColor = blanco; q.textOpacity = op; q.lineLimit = n; q.minimumScaleFactor = .7; return q; };
  if (fam === "accessoryInline") { texto(w, s.e === "calma" ? "Planeta en calma" : s.titulo, Font.systemFont(13)); return; }
  w.setPadding(0, 0, 0, 0);
  if (fam === "accessoryCircular") { w.addAccessoryWidgetBackground = true; const i = w.addImage(dibujaMini(76, s)); i.centerAlignImage(); return; }
  const fila = w.addStack(); fila.centerAlignContent(); fila.spacing = 7; const i = fila.addImage(dibujaMini(62, s)); i.imageSize = new Size(62, 62);
  const col = fila.addStack(); col.layoutVertically(); col.spacing = 1; texto(col, s.titulo, Font.boldSystemFont(14)); texto(col, s.frase, Font.systemFont(11), 3, .85); fila.addSpacer();
}
// En la mañana iCloud a veces no entrega el archivo a tiempo. Lo último que sí se leyó queda guardado en el iPhone, y el widget lo usa diciendo de cuándo es.
async function seguro(nombre, lee) {               // -> {t, viejo}
  const l = FileManager.local(), r = l.joinPath(l.documentsDirectory(), nombre), hay = () => { try { return l.fileExists(r) ? l.readString(r) || "" : ""; } catch (e) { return ""; } };
  const reloj = new Timer(); let t = "", mal = false;
  try { t = await Promise.race([lee(), new Promise((_, no) => { reloj.timeInterval = 5000; reloj.schedule(() => no(new Error("iCloud tardó"))); })]); } catch (e) { mal = true; }
  reloj.invalidate();
  const antes = hay(); if (mal || !t.trim()) return {t: antes, viejo: mal || !!antes.trim()};
  if (t !== antes) try { l.writeString(r, t); } catch (e) {}
  return {t, viejo: false};
}
const entero = t => { if (t) JSON.parse(t); return t; };   // un resumen a medio bajar no cuenta
const NOTAS = ["Mis Finanzas gastos.txt", "Mis Finanzas atajo.txt"], lee = async n => { const r = en(n); if (!fm.fileExists(r)) return ""; if (!fm.isFileDownloaded(r)) await fm.downloadFileFromiCloud(r); return fm.readString(r); };
const datosWidget = () => Promise.all([seguro("Mis Finanzas resumen guardado.json", async () => entero(await lee("Mis Finanzas widget.json"))), seguro("Mis Finanzas gastos guardados.txt", async () => await lee(NOTAS[0]) + "\n" + await lee(NOTAS[1]))]);
async function widget() {
  const w = new ListWidget(), d = new Date(), z = n => String(n).padStart(2, "0"), hoy = `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}`, fam = config.widgetFamily || "large";
  const [a, b] = await datosWidget(), r = a.t ? JSON.parse(a.t) : null, notas = b.t, m = /^\d{4}-(\d\d)-(\d\d) (\d\d:\d\d)$/.exec(r && a.viejo && r.actualizado || "");
  const s = comoVa(r, notas, hoy), chico = fam === "small", medio = fam === "medium", montos = /montos/i.test(args.widgetParameter || "") && s.libre !== null;
  if (fam.startsWith("accessory")) { w.url = "scriptable:///run/" + encodeURIComponent(Script.name()); widgetBloqueada(w, s, fam); w.refreshAfterDate = new Date(Date.now() + 15 * 60 * 1000); Script.setWidget(w); return; }
  const [W, H, x, y, R] = chico ? [170, 170, 92, 72, 48] : medio ? [364, 170, 262, 82, 56] : [364, 382, 178, 178, 108];
  w.backgroundImage = dibujaPlaneta(W, H, x, y, R, s.e, s.vidrio, d.getHours() + d.getMinutes() / 60); w.backgroundColor = new Color("#080b14"); w.setPadding(14, 16, 13, 16);
  w.url = "scriptable:///run/" + encodeURIComponent(Script.name());
  const texto = (en, t, f, c) => { const q = en.addText(t); q.font = f; q.leftAlignText(); q.textColor = new Color(c); q.minimumScaleFactor = .75; q.lineLimit = chico ? 1 : 2; return q; };
  if (!chico) texto(w, "Mis Finanzas" + (m ? ` · copia del ${+m[2]} ${"ene feb mar abr may jun jul ago sep oct nov dic".split(" ")[m[1] - 1]}, ${m[3]}` : ""), Font.semiboldSystemFont(13), "#b9c4da");
  w.addSpacer();
  const fila = w.addStack(), izq = fila.addStack(); izq.layoutVertically(); izq.spacing = 2; if (!chico) izq.size = new Size(medio ? 170 : 236, 0);
  texto(izq, montos ? `${pesos(s.libre)} libres` : s.titulo, Font.boldSystemFont(chico ? 15 : medio ? 19 : 24), s.e === "ataque" ? "#ff8d78" : s.e === "cerca" ? "#ffcf70" : "#f2f5fb");
  if (!chico) texto(izq, s.frase, Font.systemFont(medio ? 12 : 14), "#d3dbea");
  if (!medio && !chico) { fila.addSpacer(); fila.bottomAlignContent(); const b = fila.addStack(); b.backgroundColor = new Color("#f2f5fb"); b.cornerRadius = 10; b.setPadding(8, 14, 8, 14); texto(b, "Entrar", Font.semiboldSystemFont(14), "#10141f"); }
  w.refreshAfterDate = new Date(Date.now() + 15 * 60 * 1000);
  Script.setWidget(w);
}
// ---------- avisos: la página manda la lista completa y aquí se cambia la vieja por la nueva ----------
const MIOS = /^mf-(\d{4}-\d\d-\d\d-\d\d|prueba)$/, AVISOS = "mis-finanzas avisos";
function nuevoAviso(id, titulo, texto, fecha) {
  const n = new Notification(); n.identifier = id; n.title = titulo; n.body = texto; n.sound = "default"; n.threadIdentifier = "mis-finanzas"; n.openURL = "scriptable:///run/" + encodeURIComponent(Script.name()) + "?avisos=1"; n.setTriggerDate(fecha); return n.schedule();
}
async function programa(lista) {                    // null = apagados
  try {
    const L = (Array.isArray(lista) ? lista : []).filter(x => MIOS.test(x.id)).slice(0, 30), quedan = new Set(L.map(x => x.id));
    const mios = async q => (await q).map(n => n.identifier).filter(i => MIOS.test(i));
    await Notification.removeDelivered(await mios(Notification.allDelivered()));
    for (const x of L) await nuevoAviso(x.id, String(x.t), String(x.b), new Date(x.f[0], x.f[1] - 1, x.f[2], x.f[3]));
    await Notification.removePending((await mios(Notification.allPending())).filter(i => !quedan.has(i)));   // al final: si algo falla, los de antes siguen
    const ok = !L.length || (await mios(Notification.allPending())).length > 0;
    if (lista && ok) Keychain.set(AVISOS, "1"); else if (!lista && Keychain.contains(AVISOS)) Keychain.remove(AVISOS);
    return {ok};
  } catch (e) { return {ok: false}; }
}
async function main() {
  datosWidget().catch(() => {});                   // deja guardado el resumen de hoy para los widgets
  // La copia dice qué versión de la página le toca: así nunca se mezclan una nueva y una vieja.
  const copia = await leer(BASE + ".json", esCifrado), pagina = copia ? await leer(`${BASE} ${JSON.parse(copia).pagina}.html`, esPagina) : "";
  if (pagina === null || copia === null) return aviso("La copia no ha llegado completa", "iCloud la sigue bajando. Espera un minuto con internet y vuelve a tocar Mis Finanzas app.");
  if (!copia) return aviso("Falta la copia", "Abre Mis Finanzas en tu Mac y espera a que iCloud termine. Luego intenta otra vez.");
  const sal = JSON.parse(copia).sal, cual = "mis-finanzas " + sal, corta = Data.fromBase64String(sal).getBytes().slice(0, 4).map(b => (b & 255).toString(16).padStart(2, "0")).join("");
  const CAMBIOS = BASE + " cambios " + corta + ".json", cambios = await leer(CAMBIOS, esCifrado);
  if (cambios === null) return aviso("Tus cambios no han llegado completos", "iCloud los sigue bajando. Espera un minuto y vuelve a tocar Mis Finanzas app.");
  let ultimo = cambios; const guarda = s => { if (s && s !== ultimo) { fm.writeString(en(CAMBIOS), s); ultimo = s; } };
  const ESTADO = /^\.?(.+) estado ([0-9a-f]{16})\.json(\.icloud)?$/, estados = fm.listContents(fm.documentsDirectory()).filter(n => (n.match(ESTADO) || [])[1] === BASE).length, partes = {};
  const wv = new WebView(), caja = JSON.stringify({copia, cambios, estados, llave: Keychain.contains(cual) ? Keychain.get(cual) : "", avisos: Keychain.contains(AVISOS), ver: (args.queryParameters || {}).avisos ? 1 : 0}).replace(/</g, "\\u003c");
  wv.shouldAllowRequest = r => /^(about:|data:|blob:|https:\/\/mis-finanzas\.invalid(\/|$))/.test(r.url);   // nada sale a internet
  await wv.loadHTML(pagina.replace("/*TEL_CAJA*/", () => "window.TEL_CAJA=" + caja), "https://mis-finanzas.invalid/");
  let abierta = true;
  (async () => {
    while (abierta) {
      let m; try { m = JSON.parse(await wv.evaluateJavaScript("telEspera(completion); void 0", true)); } catch (e) { break; }
      if (m.tipo === "mapas" && /^[0-9a-f]{12}$/.test(m.texto)) { const s = await leer(`${BASE} mapas ${m.texto}.json`, esCifrado); await wv.evaluateJavaScript(`telMapas("${m.texto}", ${JSON.stringify(s || "")}); void 0`); }
      else if (m.tipo === "avisos") await wv.evaluateJavaScript(`telAvisos(${JSON.stringify(await programa(m.lista))}); void 0`);
      else if (m.tipo === "avisoPrueba") { let ok = true; try { await nuevoAviso("mf-prueba", "Así te voy a avisar", "Sin montos ni nombres. Tócame para ver qué tienes por confirmar.", new Date(Date.now() + 10000)); } catch (e) { ok = false; } await wv.evaluateJavaScript(`telAvisos({prueba: 1, ok: ${ok}}); void 0`); }
      else if (m.tipo === "estado" && /^[0-9a-f]{16}$/.test(m.id)) {      // un estado de cuenta ya cifrado, en pedazos
        const p = partes[m.id] ||= []; p[m.i] = m.texto; if (m.i < m.de - 1) continue;
        let ok = false; try { const s = p.join(""), r = en(`${BASE} estado ${m.id}.json`); if (esCifrado(s)) { fm.writeString(r, s); ok = fm.fileExists(r); } } catch (e) {} delete partes[m.id];
        await wv.evaluateJavaScript(`telEstado({id: "${m.id}", ok: ${ok}}); void 0`); }
      else if (m.tipo === "cambios") guarda(m.texto); else if (m.tipo === "llave") Keychain.set(cual, m.texto); else if (m.tipo === "olvida" && Keychain.contains(cual)) Keychain.remove(cual);
    }
  })();
  await wv.present(true);
  abierta = false;
  try { guarda(await wv.evaluateJavaScript("telUltimo()")); } catch (e) {}
  try { const s = await wv.evaluateJavaScript("telPlan()"); if (s) await programa(JSON.parse(s)); } catch (e) {}   // por si cerraste justo al confirmar
}
await (config.runsInWidget ? widget() : main());
Script.complete();
