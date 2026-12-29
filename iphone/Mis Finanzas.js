// Widget de Mis Finanzas para Scriptable: cuánto te queda en cada límite. Al tocarlo anotas un gasto aquí mismo.
// En «Parameter» puedes poner qué categorías ver, separadas por comas: Restaurantes, Transporte
// Con «calle» en «Parameter» (tamaño mediano) no hay números: es una calle que cambia con la hora y con tu mes.
const RESUMEN = "Mis Finanzas widget.json", GASTOS = "Mis Finanzas gastos.txt", MARCADOR = "Atajos", COPIA = "Mis Finanzas atajo.txt", DECIDA = "Que la app decida";
const INICIO = /(?=\d{4}-\d\d-\d\d \d\d:\d\d:\d\d \|)/;

function montoDe(t) {
  t = t.replace(/[\s$]|MXN/g, "");
  if (/^\d{1,3}(,\d{3})+(\.\d+)?$/.test(t)) t = t.replace(/,/g, "");
  t = t.replace(",", ".");
  return /^\d+(\.\d+)?$/.test(t) ? +t : 0;
}
// Junta lo último que calculó la Mac con lo que anotaste después en el iPhone.
function calcular(r, texto, hoy) {
  const mes = hoy.slice(0, 7), mismo = r.mes === mes, leidos = new Set(r.leidos);
  const cats = r.categorias.map(x => ({c: x.c, tope: x.tope, gastado: mismo ? x.gastado : 0}));   // mes nuevo: empieza en ceros
  let nuevos = 0, sueltos = 0;
  for (const g of texto.split(INICIO)) {
    const p = g.replace(/\s+/g, " ").trim().split("|").map(x => x.trim());
    if (p.length < 5 || !p[0].startsWith(mes) || leidos.has(p[0])) continue;
    const monto = montoDe(p[1]); if (!monto) continue;
    let cat = p[p.length - 2]; const nombre = p.slice(2, -2).join(" | ").toLowerCase();
    if (cat.toLowerCase() === "que la app decida") cat = r.aprendidas[nombre] || "";
    nuevos += monto;
    const f = cats.find(x => x.c === cat); if (f) f.gastado += monto; else sueltos += monto;
  }
  return {cats, sueltos, libre: mismo ? r.libre - nuevos : null, actualizado: r.actualizado};
}
// Un renglón como el del atajo. Sin barras ni Enter en el nombre, para que siempre se pueda leer.
function renglon(d, monto, nombre, cat, cuenta) {
  const z = n => String(n).padStart(2, "0"), n = nombre.replace(/[|\s]+/g, " ").trim().slice(0, 60);
  const cuando = `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())} ${z(d.getHours())}:${z(d.getMinutes())}:${z(d.getSeconds())}`;
  return `${cuando} | ${montoDe(monto)} | ${n} | ${cat} | ${cuenta}\n`;
}
function elegir(cats, parametro, n) {
  const q = (parametro || "").toLowerCase().split(",").map(x => x.trim()).filter(Boolean);
  const l = q.length ? q.map(x => cats.find(c => c.c.toLowerCase().includes(x))).filter(Boolean) : cats;
  return l.slice(0, n);
}
const cuando = t => { const m = /^\d{4}-(\d\d)-(\d\d) (\d\d:\d\d)$/.exec(t || ""); return m ? `${+m[2]} ${"ene feb mar abr may jun jul ago sep oct nov dic".split(" ")[m[1] - 1]}, ${m[3]}` : ""; };
const pesos = n => (n < 0 ? "-$" : "$") + String(Math.abs(Math.round(n))).replace(/\B(?=(\d{3})+$)/g, ",");
// ---------- la calle ----------
// Qué tan bien va el mes, con lo que se sabe. Si falta un estado de cuenta y no has anotado nada hace días, no se presume: el gato no tiene noticias.
function estadoDe(r, texto, hoy) {
  const x = calcular(r, texto, hoy), mal = x.cats.filter(c => c.gastado > c.tope).sort((a, b) => b.gastado / (b.tope || 1) - a.gastado / (a.tope || 1)), bien = x.cats.length - mal.length;
  const dia = f => Math.round(Date.parse(f + "T00:00:00Z") / 864e5), desde = f => f ? dia(hoy) - dia(f) : 999;
  const k = r.cierre, fiesta = k && k.bien > k.mal && k.visto && desde(k.visto) >= 0 && desde(k.visto) < 3;
  const leidos = new Set(r.leidos), notas = [r.ultimo || "", ...texto.split(INICIO).map(g => g.trim().slice(0, 19)).filter(f => !leidos.has(f)).map(f => f.slice(0, 10))].filter(f => /^\d{4}-\d\d-\d\d$/.test(f) && f <= hoy && f.slice(0, 7) === hoy.slice(0, 7)).sort();
  const falta = r.mes !== hoy.slice(0, 7) || r.faltan !== false;
  const e = fiesta ? "fiesta" : !x.cats.length ? "ciego" : mal.length ? (mal.length >= bien ? "lluvia" : "nubes") : falta && desde(notas.at(-1)) > 5 ? "ciego" : "sol";
  return {e, peor: mal[0] ? mal[0].c : "", falta};
}
const momentoDe = h => h < 5 || h >= 20 ? "noche" : h < 7 ? "amanece" : h < 18 ? "dia" : "atardece";
const FRASES = {
  sol: ["Hoy sí hay para tacos. Con todo.", "Vas bien. No le digas a nadie.", "Tus límites siguen vivos.", "El gato aprueba tus finanzas.", "Hasta la salsa pica con calma.", "Todo en orden. Sospechoso, pero en orden.", "La cartera respira.", "Ni la señora de los tamales te cree.", "Vas ganando y ni sudaste.", "Tu yo de fin de mes te manda un abrazo."],
  nubes: ["{c} ya se pasó. Lo demás aguanta.", "Se nubló por {c}. Nada grave.", "{c} pidió fiado. Que sea la última.", "Vas ganando, pero {c} no ayuda.", "Hay changarro. Con calma en {c}.", "El gato vio lo de {c}. No dijo nada.", "Una nubecita: {c}.", "{c} anda de vacaciones. Tú no."],
  lluvia: ["En la casa hay frijoles. Nomás digo.", "Hoy se antoja sopita. De la casa.", "Ya cerraron los tacos. Es una señal.", "El gato sugiere quedarse en casa.", "Llueve sobre {c}.", "Mes de agua. Ya escampará.", "Todavía hay huevo en el refri, ¿no?", "Hoy el plan es: no hay plan."],
  ciego: ["Sin noticias tuyas. ¿Anotamos algo?", "El gato no sabe qué gastaste.", "¿Nada de nada? ¿O se te olvidó anotar?", "Aquí todo tranquilo. Demasiado.", "La calle espera el chisme de tus gastos.", "Tócame y cuéntame en qué se fue."],
  fiesta: ["Mes ganado. La calle anda de fiesta.", "¡Ganaste el mes! El gato trajo gorrito.", "Hoy se celebra. Con medida."],
  noche: ["Día tranquilo. Hasta el gato lo notó.", "Ya duérmete. El dinero también descansa.", "Buenas noches. Los tacos siguen abiertos.", "Calle en calma, cartera en calma.", "A esta hora nada es urgente. Ni ese carrito."]
};
// Una distinta cada día; de noche, si vas bien, cambia por una de noche.
function fraseDe(s, hora, hoy) {
  const l = FRASES[s.e === "sol" && momentoDe(hora) === "noche" ? "noche" : s.e], n = Math.round(Date.parse(hoy + "T00:00:00Z") / 864e5);
  return l[n % l.length].replace("{c}", s.peor);
}
// Todo se dibuja en un lienzo de 330 × 155, el tamaño del widget mediano.
function dibujarCalle(e, momento) {
  const g = new DrawContext(); g.size = new Size(330, 155); g.opaque = true; g.respectScreenScale = true;
  const n = momento === "noche", gris = e === "lluvia" || e === "nubes", abierto = e !== "lluvia", tono = c => new Color(c.slice(0, 7), c.length > 7 ? parseInt(c.slice(7), 16) / 255 : 1);
  const col = (a, b, c) => n ? c : e === "lluvia" ? b : a;
  const cielo = e === "lluvia" ? (n ? "#1c2230" : "#aeb9c3") : n ? "#1a2145" : momento === "amanece" ? "#f7cdb4" : momento === "atardece" ? "#ffd3a8" : e === "nubes" ? "#c9dde4" : "#bfe3ee";
  const R = (x, y, w, h, c) => { g.setFillColor(tono(c)); g.fillRect(new Rect(x, y, w, h)); };
  const RR = (x, y, w, h, r, c) => { r = Math.min(r, w / 2 - .01, h / 2 - .01); const p = new Path(); p.addRoundedRect(new Rect(x, y, w, h), r, r); g.addPath(p); g.setFillColor(tono(c)); g.fillPath(); };
  const O = (x, y, a, b, c) => { g.setFillColor(tono(c)); g.fillEllipse(new Rect(x - a, y - b, 2 * a, 2 * b)); };
  // Lee trazos cortos como los de un SVG: M L Q Z, y sus versiones relativas l h v q.
  const camino = d => {
    const p = new Path(), t = d.match(/[a-zA-Z]|-?\d*\.?\d+/g); let i = 0, o = "", x = 0, y = 0, x0 = 0, y0 = 0; const s = () => +t[i++];
    while (i < t.length) {
      if (/[a-zA-Z]/.test(t[i])) o = t[i++];
      if (o === "M") { x = x0 = s(); y = y0 = s(); p.move(new Point(x, y)); o = "L"; continue; }
      if (o === "Z" || o === "z") { p.closeSubpath(); x = x0; y = y0; continue; }
      if (o === "Q" || o === "q") { const r = o === "q", a = s() + (r ? x : 0), b = s() + (r ? y : 0); x = s() + (r ? x : 0); y = s() + (r ? y : 0); p.addQuadCurve(new Point(x, y), new Point(a, b)); continue; }
      if (o === "h") x += s(); else if (o === "v") y += s(); else if (o === "l") { x += s(); y += s(); } else { x = s(); y = s(); }
      p.addLine(new Point(x, y));
    }
    return p;
  };
  const F = (d, c) => { g.addPath(camino(d)); g.setFillColor(tono(c)); g.fillPath(); };
  const T = (d, c, a = 1) => { g.addPath(camino(d)); g.setStrokeColor(tono(c)); g.setLineWidth(a); g.strokePath(); };
  const letra = (s, x, y, w, h, tam, c) => { g.setFont(Font.semiboldSystemFont(tam)); g.setTextColor(tono(c)); g.setTextAlignedCenter(); g.drawTextInRect(s, new Rect(x, y, w, h)); };
  const ventana = (x, y, luz) => { RR(x, y, 11, 14, 1.5, luz && n ? "#ffd977" : n ? "#3c4560" : "#cfe6ee"); T(`M${x + 5.5} ${y}v14M${x} ${y + 7}h11`, "#00000030"); };

  R(0, 0, 330, 155, cielo);
  if (n && !gris) { O(292, 28, 13, 13, "#f4ecd0"); O(298, 24, 11, 11, cielo); for (const [x, y] of [[240, 58], [262, 62], [190, 60], [318, 60], [150, 62], [226, 66]]) O(x, y, 1.2, 1.2, "#f4ecd0"); }
  else if (e !== "lluvia" && !n) O(292, momento === "dia" ? 30 : 56, 15, 15, momento === "dia" ? "#ffc94a" : "#f58b4c");
  if (gris) for (const [x, y, k] of e === "lluvia" ? [[250, 58, 1], [292, 40, 1.1], [205, 62, .8]] : [[276, 40, 1.1]]) {
    const c = n ? "#465069" : e === "lluvia" ? "#8d99a6" : "#ffffff"; O(x - 13 * k, y + 3 * k, 9 * k, 9 * k, c); O(x, y - 3 * k, 12 * k, 12 * k, c); O(x + 14 * k, y + 3 * k, 9 * k, 9 * k, c); RR(x - 13 * k, y + 2 * k, 27 * k, 10 * k, 5 * k, c);
  }
  F("M0 104Q50 66 104 92Q160 58 214 88Q270 62 330 96L330 130L0 130Z", col("#a8cf9a", "#9aa8a8", "#232c52"));
  // Las casas y la tienda
  R(12, 74, 54, 56, col("#e8845c", "#b98472", "#6b4a5c")); R(9, 70, 60, 6, col("#b9573a", "#92604f", "#4a3348")); ventana(20, 84, true); ventana(46, 84, e === "fiesta"); RR(32, 103, 15, 27, 2, col("#3f7f87", "#567479", "#2d4256"));
  R(72, 62, 62, 68, col("#f2c14e", "#c3a866", "#6d6050")); R(69, 58, 68, 6, col("#c9922b", "#9c834c", "#4d4338")); ventana(80, 70, true); ventana(97, 70, false); ventana(114, 70, true);
  RR(78, 92, 50, 11, 2, "#fff8e8"); letra("Abarrotes", 78, 92.5, 50, 11, 8, "#8a3324"); R(80, 106, 46, 24, abierto ? "#ffe7a8" : "#77706a");
  if (abierto) { T("M80 116h46", "#b98a3c", 1.5); [84, 91, 98, 105, 112, 119].forEach((x, i) => R(x, 110, 4, 6, ["#d8483e", "#3f8f6b", "#3b76b5"][i % 3])); }
  else for (const y of [110, 114, 118, 122, 126]) T(`M80 ${y}h46`, "#5c5650");
  R(140, 80, 50, 50, col("#6fa8c9", "#7f95a3", "#3d4d72")); F("M136 81L165 64L194 81Z", col("#35688a", "#566f80", "#2a3658")); ventana(148, 90, true); ventana(171, 90, e === "fiesta"); RR(158, 106, 14, 24, 7, col("#f4e6c8", "#c9c0ad", "#6e6a78"));
  // El puesto: abierto mientras vayas ganando el mes
  if (abierto) {
    R(211, 84, 3, 46, "#5b4a3f"); R(284, 84, 3, 46, "#5b4a3f"); R(214, 88, 70, 20, n ? "#ffd977" : "#fff1cf");
    for (let i = 0; i < 7; i++) F(`M${207 + i * 12} 74h12v11q0 6 -6 6q-6 0 -6 -6Z`, i % 2 ? "#fff8e8" : "#d8483e");
    T("M229 90v4", "#7c3a22", 1.2); F("M226 94q3 -2 6 0l-1 11h-4Z", "#b5522d"); O(256, 98, 5, 5, "#c68a62"); F("M250 96q0 -6 6 -6q6 0 6 6Z", "#ffffff"); F("M249 108q0 -5 7 -5q7 0 7 5Z", "#ffffff");
    RR(208, 107, 82, 21, 2, "#2f7d74"); letra("Tacos", 208, 110.5, 82, 15, 11, "#fff8e8");
  } else {
    F("M210 104Q249 91 288 104L292 128L206 128Z", "#6f8794"); T("M226 100l-4 28M249 98v30M272 100l4 28", "#566c78", 1.2);
    RR(228, 107, 42, 14, 2, "#fff8e8"); letra("Mañana", 228, 108.5, 42, 12, 9, "#5c4036");
  }
  R(0, 128, 330, 27, col("#cbbfae", "#8f8f90", "#2b3050")); T("M0 129h330", col("#a99b87", "#77787a", "#1f2440"), 2);
  R(307, 78, 3, 52, "#3d3f46"); T("M309 79h-11", "#3d3f46", 3); O(297, 82, 4.5, 4.5, n || e === "lluvia" ? "#ffd977" : "#e9e4d6");
  if (e === "lluvia") { for (let i = 0; i < 34; i++) T(`M${(i * 47) % 326 + 4} ${52 + (i * 29) % 70}l-3 9`, "#dbe7ef", 1.2); O(150, 135, 20, 2.5, "#b9cbd6"); O(262, 134, 15, 2, "#b9cbd6"); }
  if (e === "fiesta") {
    T("M0 52Q82 66 165 54Q248 42 330 52", "#5b4a3f");
    [55, 57, 59, 59, 58, 56, 54, 52, 50, 49, 48, 48, 49, 50].forEach((y, i) => { const x = 8 + i * 23; F(`M${x} ${y}h15v9l-3.75 3l-3.75 -3l-3.75 3l-3.75 -3Z`, ["#d6417b", "#2f9a8f", "#7a55b5", "#e8842f"][i % 4]); O(x + 7.5, y + 5, 1.7, 1.7, "#ffffffb0"); });
  }
  // El gato
  const k = n ? "#5d6489" : "#3a322e", cabeza = (x, y) => { O(x, y, 5, 5, k); F(`M${x - 5} ${y - 2}l0 -6l4 3Z`, k); F(`M${x + 5} ${y - 2}l0 -6l-4 3Z`, k); };
  if (e === "lluvia") { F("M184 118h24l-2 13h-20Z", "#b98a5a"); cabeza(196, 114); O(194, 114, 1, 1, "#ffd977"); O(198, 114, 1, 1, "#ffd977"); }
  else if (e === "fiesta") { F("M190 130q0 -14 7 -14q7 0 7 14Z", k); cabeza(197, 113); F("M192.5 109l4.5 -11l4.5 11Z", "#d6417b"); }
  else if (n || e === "nubes") { F("M96 58q0 -10 7 -10q7 0 7 10Z", k); O(103, 49, 4, 4, k); T("M109 57q8 0 7 -7", k, 2.5); F("M99.5 47l0 -5l3 2.5Z", k); F("M106.5 47l0 -5l-3 2.5Z", k); if (n) { O(101.5, 49, .8, .8, "#ffd977"); O(104.5, 49, .8, .8, "#ffd977"); } }
  else { O(42, 66.5, 11, 4.5, k); O(31, 64.5, 4.5, 4.5, k); F("M27 62l0 -5l3.5 3Z", k); F("M35 62l0 -5l-3.5 3Z", k); T("M52 67q8 0 8 -6", k, 2.5); }
  if (e === "ciego" && !n) letra("z z", 10, 53, 20, 12, 9, "#3a322e");
  return g.getImage();
}

if (typeof module !== "undefined" && typeof FileManager === "undefined") module.exports = {renglon, calcular, elegir, pesos, FRASES, fraseDe, estadoDe, momentoDe, dibujarCalle};
else await main();

async function leer(fm, ruta) {
  if (!fm.fileExists(ruta)) return "";
  if (!fm.isFileDownloaded(ruta)) await fm.downloadFileFromiCloud(ruta);
  return fm.readString(ruta);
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
// Las dos cosas a la vez: el widget tiene pocos segundos para dibujarse.
async function datosWidget(fm) {
  const [a, b] = await Promise.all([seguro("Mis Finanzas resumen guardado.json", async () => entero(await leer(fm, fm.joinPath(fm.documentsDirectory(), RESUMEN)))), seguro("Mis Finanzas gastos guardados.txt", () => gastosDe(fm))]);
  return {crudo: a.t, gastos: b.t, alDia: !b.viejo, viejo: a.viejo};
}
async function widgetCalle() {
  const fm = FileManager.iCloud(), w = new ListWidget(), d = new Date(), h = d.getHours(), dos = n => String(n).padStart(2, "0"), hoy = hoyEs(), noche = momentoDe(h) === "noche";
  w.setPadding(12, 16, 7, 58); w.url = "scriptable:///run/" + encodeURIComponent(Script.name()) + "?anotar=1&calle=1";
  const {crudo, gastos, alDia, viejo} = await datosWidget(fm);
  const r = crudo ? JSON.parse(crudo) : null, s = r ? estadoDe(r, gastos, hoy) : {e: "ciego", peor: "", falta: true}, chico = config.widgetFamily === "small" || (config.widgetFamily || "").startsWith("accessory");
  const texto = (t, tam, c) => { const x = w.addText(t); x.font = Font.semiboldSystemFont(tam); x.textColor = new Color(c); x.lineLimit = 2; x.minimumScaleFactor = 0.8; return x; };
  if (chico) { w.backgroundColor = new Color("#bfe3ee"); texto("La calle no cabe aquí. Ponme en tamaño mediano.", 13, "#173a45").lineLimit = 5; }
  else {
    w.backgroundImage = dibujarCalle(s.e, momentoDe(h));
    texto(r ? fraseDe(s, h, hoy) : "Abre Mis Finanzas en tu Mac para despertar la calle.", 14, noche ? "#f4ecd0" : "#26313a");
    w.addSpacer();
    texto(r && viejo ? `Última copia: ${cuando(r.actualizado)}` : !alDia ? `Solo datos de tu Mac: ${cuando(r && r.actualizado) || "sin fecha"}` : s.e === "ciego" ? "Faltan datos de este mes" : s.e === "fiesta" ? "Tu último mes completo" : s.falta ? `Con lo que has anotado, ${dos(h)}:${dos(d.getMinutes())}` : `Al día, ${dos(h)}:${dos(d.getMinutes())}`, 9, noche ? "#c9cbe0" : "#3f3a35").lineLimit = 1;
  }
  w.refreshAfterDate = new Date(Date.now() + 15 * 60 * 1000);
  Script.setWidget(w);
  if (config.runsInApp) await w.presentMedium();
  Script.complete();
}
function hoyEs() { const d = new Date(), z = n => String(n).padStart(2, "0"); return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}`; }
// Lo que anota el widget más lo que anotaste con el atajo. Dentro de la app sí se puede leer la carpeta de Atajos,
// así que se guarda una copia aquí para que el widget, que quizá no puede, también la vea.
async function gastosDe(fm) {
  const ruta = n => fm.joinPath(fm.documentsDirectory(), n);
  let atajo = null;
  try { if (fm.bookmarkExists(MARCADOR)) atajo = await leer(fm, fm.joinPath(fm.bookmarkedPath(MARCADOR), GASTOS)); } catch (e) {}
  try {
    if (atajo) { if (config.runsInApp && atajo !== await leer(fm, ruta(COPIA))) fm.writeString(ruta(COPIA), atajo); }
    else atajo = await leer(fm, ruta(COPIA));
  } catch (e) { atajo = atajo || ""; }
  return await leer(fm, ruta(GASTOS)) + "\n" + atajo;
}
async function aviso(titulo, mensaje) { const a = new Alert(); a.title = titulo; a.message = mensaje; a.addAction("Listo"); await a.presentAlert(); }
async function lista(titulo, opciones) {
  const a = new Alert(); a.title = titulo; for (const o of opciones) a.addAction(o); a.addCancelAction("Cancelar"); return a.presentSheet();
}
async function anotar(fm) {
  const crudo = await leer(fm, fm.joinPath(fm.documentsDirectory(), RESUMEN));
  const r = crudo ? JSON.parse(crudo) : null;
  if (!r || !r.cuentas) return aviso("Falta un paso", "Abre Mis Finanzas en tu Mac una vez y vuelve a intentar.");
  const a = new Alert(); a.title = "Anotar gasto";
  a.addTextField("¿Cuánto?", "").setDecimalPadKeyboard(); a.addTextField("¿En qué?", "");
  a.addAction("Seguir"); a.addCancelAction("Cancelar");
  if (await a.presentAlert() < 0) return;
  const monto = montoDe(a.textFieldValue(0)), nombre = a.textFieldValue(1).trim() || "Gasto";
  if (!monto) return aviso("No se anotó", "Escribe un monto mayor a cero, por ejemplo 85.50.");
  const antes = calcular(r, await gastosDe(fm), hoyEs());
  let cat = r.aprendidas[nombre.toLowerCase()];
  if (!cat) {
    const i = await lista("¿Qué categoría?", [...antes.cats.map(c => `${c.c} · quedan ${pesos(c.tope - c.gastado)}`), "Otra: que la app decida"]);
    if (i < 0) return aviso("No se anotó", "Cancelaste antes de terminar."); cat = i < antes.cats.length ? antes.cats[i].c : DECIDA;
  }
  const j = await lista("¿Con qué pagaste?", r.cuentas);
  if (j < 0) return aviso("No se anotó", "Cancelaste antes de terminar.");
  // Se lee justo antes de escribir; si la lectura falla, truena y no se pisa nada.
  const ruta = fm.joinPath(fm.documentsDirectory(), GASTOS), previo = await leer(fm, ruta);
  const nuevo = previo + (previo && !previo.endsWith("\n") ? "\n" : "") + renglon(new Date(), a.textFieldValue(0), nombre, cat, r.cuentas[j]);
  fm.writeString(ruta, nuevo);
  if (fm.readString(ruta) !== nuevo) return aviso("No se guardó", "Intenta otra vez.");
  const c = calcular(r, await gastosDe(fm), hoyEs()).cats.find(x => x.c === cat);
  await aviso(`Anotado: ${pesos(monto)}`, c ? (c.tope < c.gastado ? `Te pasaste por ${pesos(c.gastado - c.tope)} en ${c.c}.` : `Te quedan ${pesos(c.tope - c.gastado)} en ${c.c}.`) : `${nombre} se clasifica cuando abras tu Mac.`);
}
async function main() {
  const enCalle = /^calle$/i.test((args.widgetParameter || "").trim()) || !!(args.queryParameters && args.queryParameters.calle);
  if (config.runsInApp && args.queryParameters && args.queryParameters.anotar) {
    try { await anotar(FileManager.iCloud()); } catch (e) { await aviso("No se anotó", String(e.message || e)); }
  }
  if (enCalle) return widgetCalle();
  const fm = FileManager.iCloud(), color = (a, b) => Color.dynamic(new Color(a), new Color(b));
  const tinta = color("#0b0b0b", "#f0efec"), gris = color("#6b6a65", "#a5a39b"), pista = color("#e1e0d9", "#383835");
  const w = new ListWidget(); w.backgroundColor = color("#fcfcfb", "#1a1a19"); w.setPadding(14, 14, 12, 14);
  w.url = "scriptable:///run/" + encodeURIComponent(Script.name()) + "?anotar=1";
  const texto = (en, t, tam, col = tinta, fuerte) => { const x = en.addText(t); x.font = fuerte ? Font.semiboldSystemFont(tam) : Font.systemFont(tam); x.textColor = col; x.lineLimit = 1; x.minimumScaleFactor = 0.7; return x; };
  const fam = config.widgetFamily || "medium";
  const {crudo, gastos, alDia, viejo} = await datosWidget(fm);
  if (!crudo) { const t = texto(w, "Abre Mis Finanzas en tu Mac para ver tus límites aquí.", 13, gris); t.lineLimit = 4; }
  else {
    // Si el widget no puede leer lo anotado, se queda con lo último de la Mac y lo dice.
    const d = new Date(), dos = n => String(n).padStart(2, "0"), hoy = `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}`;
    const r = calcular(JSON.parse(crudo), gastos, hoy), grande = fam === "large", cols = fam === "medium" ? 2 : 1, filas = grande ? 9 : 4;
    // El widget mide distinto en cada iPhone; el 78% de la pantalla cabe en todos.
    const total = Math.floor(Device.screenSize().width * 0.78), ancho = fam === "small" ? 124 : cols === 2 ? Math.floor((total - 16) / 2) : total, tam = grande ? 14 : 11, alto = grande ? 6 : 4;
    const lista = elegir(r.cats, args.widgetParameter, cols * filas);
    const cab = w.addStack(); texto(cab, "Te queda", grande ? 14 : 12, gris, true); cab.addSpacer();
    if (fam !== "small" && r.libre != null) texto(cab, `Libre ${pesos(r.libre)}`, grande ? 14 : 12, r.libre < 0 ? new Color("#d03b3b") : gris, true);
    w.addSpacer(grande ? 10 : 6);
    const cuerpo = w.addStack(); cuerpo.spacing = 16;
    for (let k = 0; k < cols; k++) {
      const col = cuerpo.addStack(); col.layoutVertically(); col.spacing = grande ? 7 : 6; col.size = new Size(ancho, 0);
      for (const f of lista.slice(k * filas, (k + 1) * filas)) {
        const queda = f.tope - f.gastado, p = f.tope ? f.gastado / f.tope : 1;
        const bloque = col.addStack(); bloque.layoutVertically(); bloque.spacing = grande ? 3 : 2;
        const fila = bloque.addStack(); fila.size = new Size(ancho, 0); texto(fila, f.c, tam); fila.addSpacer();
        texto(fila, pesos(queda), tam, queda < 0 ? new Color("#d03b3b") : tinta, true);
        if (grande) texto(fila, ` de ${pesos(f.tope)}`, tam - 2, gris);
        const barra = bloque.addStack(); barra.size = new Size(ancho, alto); barra.cornerRadius = alto / 2; barra.backgroundColor = pista; barra.layoutHorizontally();
        if (p > 0) {
          const lleno = barra.addStack(); lleno.size = new Size(Math.max(alto, Math.min(p, 1) * ancho), alto); lleno.cornerRadius = alto / 2;
          lleno.backgroundColor = new Color(p > 1 ? "#d03b3b" : p > 0.8 ? "#fab219" : "#2a78d6"); lleno.addSpacer();
        }
        barra.addSpacer();
      }
    }
    w.addSpacer();
    // Tocar este renglón redibuja el widget al momento; tocar lo demás es para anotar.
    const pie = w.addStack(), t1 = grande ? 11 : 9;
    texto(pie, viejo ? `Última copia: ${cuando(r.actualizado)}` : alDia ? `Con lo que anotaste, ${dos(d.getHours())}:${dos(d.getMinutes())}` + (r.sueltos ? ` · ${pesos(r.sueltos)} por clasificar` : "") : `Solo datos de tu Mac: ${cuando(r.actualizado)}`, t1, gris);
    pie.addSpacer();
    if (pie.addRefreshButton) pie.addRefreshButton("↻");
  }
  w.refreshAfterDate = new Date(Date.now() + 5 * 60 * 1000);
  Script.setWidget(w);
  if (config.runsInApp) await w.presentLarge();
  Script.complete();
}
