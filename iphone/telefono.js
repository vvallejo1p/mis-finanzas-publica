// La app dentro del iPhone: no hay servidor. Pide tu clave, abre la copia que dejó la Mac y guarda en una fila lo que cambies.
// TEL_CAJA = {copia, cambios, llave}: los dos primeros vienen cifrados; la llave solo si pediste recordarla en este iPhone.
(() => {
  const caja = window.TEL_CAJA, copia = JSON.parse(caja.copia), errores = [], fila = []; let C = null, llave = null, cola = [], rec = new Map(), espera = null, n = 0, ultimo = "", turno = Promise.resolve();
  window.telErrores = errores;
  addEventListener("error", e => errores.push(String(e.message).slice(0, 200))); addEventListener("unhandledrejection", e => errores.push(String(e.reason).slice(0, 200)));
  // ----- cifrado: el mismo de finanzas/telefono.py -----
  const de64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)), a64 = b => { let s = ""; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s); };
  const junta = (...L) => { const r = new Uint8Array(L.reduce((s, x) => s + x.length, 0)); let i = 0; for (const x of L) { r.set(x, i); i += x.length; } return r; }, utf = s => new TextEncoder().encode(s);
  const deriva = async clave => new Uint8Array(await crypto.subtle.deriveBits({name: "PBKDF2", hash: "SHA-256", salt: de64(copia.sal), iterations: copia.vueltas}, await crypto.subtle.importKey("raw", utf(clave.normalize("NFC")), "PBKDF2", false, ["deriveBits"]), 512));
  const kAes = (k, uso) => crypto.subtle.importKey("raw", k.slice(0, 32), "AES-CBC", false, [uso]), kMac = (k, uso) => crypto.subtle.importKey("raw", k.slice(32), {name: "HMAC", hash: "SHA-256"}, false, [uso]);
  const abre = async (b, k, para) => {
    const iv = de64(b.iv), c = de64(b.datos); if (!await crypto.subtle.verify("HMAC", await kMac(k, "verify"), de64(b.sello), junta(utf(para), iv, c))) throw new Error("clave");
    const d = await crypto.subtle.decrypt({name: "AES-CBC", iv}, await kAes(k, "decrypt"), c);
    return JSON.parse(b.gz ? await new Response(new Blob([d]).stream().pipeThrough(new DecompressionStream("gzip"))).text() : new TextDecoder().decode(d));
  };
  const cierra = async (o, k, para) => {
    const iv = crypto.getRandomValues(new Uint8Array(16)), c = new Uint8Array(await crypto.subtle.encrypt({name: "AES-CBC", iv}, await kAes(k, "encrypt"), utf(JSON.stringify(o))));
    return JSON.stringify({v: 1, sal: copia.sal, vueltas: copia.vueltas, iv: a64(iv), datos: a64(c), sello: a64(new Uint8Array(await crypto.subtle.sign("HMAC", await kMac(k, "sign"), junta(utf(para), iv, c))))});
  };
  // ----- recados para Scriptable: se queda esperando y se los lleva de uno en uno -----
  const manda = m => { fila.push(m); reparte(); }, reparte = () => { if (espera && fila.length) { const f = espera; espera = null; f(JSON.stringify(fila.shift())); } };
  window.telEspera = f => { espera = f; reparte(); }; window.telUltimo = () => ultimo;
  const avisa = () => { letrero(); turno = turno.then(async () => { ultimo = await cierra(cola, llave, "cambios"); manda({tipo: "cambios", texto: ultimo}); }).catch(e => { errores.push(String(e)); if (typeof toast === "function") toast("No pude guardar ese cambio en tu iPhone."); }); };
  // ----- cambios -----
  const dos = x => String(x).padStart(2, "0"), ahora = () => { const d = new Date(); return `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())} ${dos(d.getHours())}:${dos(d.getMinutes())}:${dos(d.getSeconds())}`; };
  const filaSat = clave => C.resico?.apartar?.filas?.find(f => f.clave === clave);
  const pon = (c, v) => {
    if (c.tipo === "ajuste") C.datos.ajustes[c.clave] = v ?? "";
    else if (c.tipo === "apartado") { const A = C.resico?.apartar, f = filaSat(c.clave); if (!f || f.estado === "pagado") return; f.estado = v ? "apartado" : "falta"; for (const e of ["apartado", "falta"]) if (e in A) A[e] = Math.round(A.filas.filter(x => x.estado === e).reduce((s, x) => s + x.apartar, 0) * 100) / 100; }
    else for (const m of C.datos.movimientos) if (c.tipo === "categoria" ? m.id === c.clave : v && m.id in v) m.categoria = c.tipo === "categoria" ? v : v[m.id];
  };
  // En la lista de cambios, uno por comercio se lee como el del movimiento que tocaste.
  const visto = c => c.tipo === "comercio" ? {...c, tipo: "categoria", clave: c.pide.id, antes: c.antes[c.pide.id], despues: c.pide.categoria} : {...c};
  const cambia = (tipo, clave, antes, despues, pide) => {
    if ((antes || "") === (despues || "")) return {ok: true, cambio: null};
    const c = {id: n = Math.max(n + 1, Date.now()), cuando: ahora(), tipo, clave, antes, despues, deshecho: false, ...(pide ? {pide} : {})}; pon(c, despues); cola.push(c); avisa();
    return {ok: true, cambio: visto(c)};
  };
  const post = {
    "/api/ajuste": b => cambia("ajuste", b.clave, C.datos.ajustes[b.clave] ?? null, b.valor),
    "/api/apartado": b => cambia("apartado", String(b.clave), filaSat(b.clave)?.estado === "apartado" ? "1" : null, b.hecho ? "1" : null),
    "/api/categoria": b => { const m = C.datos.movimientos.find(x => x.id === b.id); if (!m) return {ok: false, error: "no existe"};
      if (!b.todos) return cambia("categoria", b.id, m.categoria, b.categoria);
      const L = C.datos.movimientos.filter(x => x.comercio === m.comercio); return cambia("comercio", m.comercio, Object.fromEntries(L.map(x => [x.id, x.categoria])), Object.fromEntries(L.map(x => [x.id, b.categoria])), {id: b.id, categoria: b.categoria}); },
    "/api/deshacer": b => { const c = cola.find(x => x.id === b.id); if (!c) return {error: "Ese cambio ya está en tu Mac: deshazlo ahí."};
      c.deshecho = !c.deshecho; pon(c, c.deshecho ? c.antes : c.despues); avisa(); return {ok: true, cambio: visto(c)}; },
    "/api/widget": () => ({ok: true})
  };
  const get = {"/api/datos": () => ({...C.datos, historial: [...cola].reverse().map(visto).concat(C.datos.historial || [])}), "/api/resico": () => C.resico, "/api/documentos": () => ({documentos: C.documentos || []}),
    "/api/ping": () => ({ok: true, iphone: C.datos.iphone, leidos: C.datos.iphone_leidos.length, telefono: C.datos.telefono})};
  let entra; const listo = new Promise(r => entra = r);
  window.fetch = async (ruta, o = {}) => {
    await listo; if (ruta === "/api/mapa") return new Response(JSON.stringify(await mapa(JSON.parse(o.body)).catch(e => { errores.push(String(e)); return {ok: false}; })));
    const f = (o.method === "POST" ? post : get)[ruta]; if (!f && o.method === "POST" && typeof toast === "function") setTimeout(() => toast("Eso se hace en tu Mac."));
    return new Response(JSON.stringify(f ? f(o.body && ruta !== "/api/widget" ? JSON.parse(o.body) : {}) : {error: "Eso se hace en tu Mac."}), {status: f ? 200 : 501, headers: {"Content-Type": "application/json"}});
  };
  // ----- mapas: vienen ya dibujados en su propio archivo; aquí se recorta la zona que pide la página -----
  const pedidos = {}, hojas = {}, fotos = new Map();
  window.telMapas = (v, s) => pedidos[v]?.(s);
  const traeHojas = v => hojas[v] ||= new Promise((ok, mal) => { pedidos[v] = s => s ? ok(s) : mal(new Error("mapas")); setTimeout(() => mal(new Error("mapas")), 25000); manda({tipo: "mapas", texto: v}); })
    .then(s => abre(JSON.parse(s), llave, "mapas")).catch(e => { delete hojas[v]; throw e; });
  const foto = h => { const k = h.i; if (!fotos.has(k)) { fotos.set(k, new Promise((ok, mal) => { const i = new Image(); i.onload = () => ok(i); i.onerror = mal; i.src = "data:image/jpeg;base64," + h.i; })); if (fotos.size > 8) fotos.delete(fotos.keys().next().value); } return fotos.get(k); };
  async function mapa({caja: [x, y, w], tamano, oscuro, viaje}) {
    const v = C.mapas?.[viaje ? "viajes" : oscuro ? "oscuro" : "claro"]; if (!v) return {ok: false};
    const L = await traeHojas(v), [W, H] = tamano === "ancho" ? [1440, 720] : [960, 840], h = w * H / W, toca = ({c}) => c[0] < x + w && c[0] + c[2] > x && c[1] < y + h && c[1] + c[2] > y;
    // De lo lejano a lo cercano, sin usar hojas tan finas que sus letras no se lean. Se empieza en la última que ya cubre todo.
    let S = L.filter(q => toca(q) && q.c[2] / 1000 >= w / 480 * .45).sort((a, b) => b.c[2] - a.c[2]); if (!S.length) return {ok: false};
    const base = S.findLastIndex(({c}) => c[0] <= x && c[0] + c[2] >= x + w && c[1] <= y && c[1] + c[2] >= y + h); if (base > 0) S = S.slice(base);
    const cv = document.createElement("canvas"); cv.width = W; cv.height = H; const g = cv.getContext("2d"), k = W / w; g.imageSmoothingQuality = "high"; g.fillStyle = oscuro ? "#1f2a33" : "#a9d8ea"; g.fillRect(0, 0, W, H);
    for (const q of S) { const i = await foto(q), z = i.naturalWidth / q.c[2], a = Math.max(x, q.c[0]), b = Math.max(y, q.c[1]), m = Math.min(x + w, q.c[0] + q.c[2]) - a, n = Math.min(y + h, q.c[1] + q.c[2]) - b; g.drawImage(i, (a - q.c[0]) * z, (b - q.c[1]) * z, m * z, n * z, (a - x) * k, (b - y) * k, m * k, n * k); }
    return {ok: true, src: cv.toDataURL("image/jpeg", .85)};
  }
  // ----- avisos: las fechas salen de la página; Scriptable solo programa la lista. Nunca llevan montos, bancos ni clientes -----
  const LISTO = {tarjeta: "Ya la pagué", sat: "Ya la presenté", factura: "Ya timbré todo", fijo: "Ya lo pagué", nota: "Listo"}, ANTES = {tarjeta: [5, 3, 1, 0], sat: [7, 3, 1, 0], factura: [1, 0], fijo: [1, 0], nota: [0]}, SIGUE = 14;
  let prendidos = !!caja.avisos, nota = "", reloj = 0, mandado = "";
  const cargada = () => typeof D !== "undefined" && D && typeof RESICO !== "undefined" && RESICO;
  function porConfirmar() {
    const hoy = hoyISO(), ym = mesDe(hoy), vistos = new Set(), L = [], pon = (id, clave, tipo, f, titulo, firme) => { if (!vistos.has(id) && dias(f, hoy) <= 30 && (D.ajustes || {})[clave] !== "1") { vistos.add(id); L.push({id, clave, tipo, f, titulo, firme}); } };
    for (const m of [-1, 0, 1, 2]) {
      const mes = mesMas(ym, m), [a, b] = mes.split("-").map(Number);
      for (const e of eventos(mes)) { const x = e.x; if (e.hecho || !x || !x.id || !LISTO[e.tipo]) continue;
        if (e.tipo === "sat") pon(x.id, "aviso_" + x.id, "sat", e.fecha, e.titulo, true);
        else if (x.boton) pon(x.id, gueClave(x.id), e.tipo, e.fecha, e.titulo, e.tipo !== "tarjeta" || !!x.firme); }
      if (m >= 0) pon("factura_" + mes, "aviso_factura_" + mes, "factura", `${mes}-${dos(new Date(a, b, 0).getDate())}`, `Timbrar tus facturas de ${nombreMes(mes)}`, true);
      else if (+hoy.slice(8) <= SIGUE) pon("factura_" + mes, "aviso_factura_" + mes, "factura", `${mes}-${dos(new Date(a, b, 0).getDate())}`, `Timbrar tus facturas de ${nombreMes(mes)}`, true);
    }
    return L.sort((p, q) => p.f < q.f ? -1 : p.f > q.f ? 1 : 0);
  }
  const frase = (x, d) => { const n = -d, hace = n === 1 ? "ayer" : `hace ${n} días`;
    if (x.tipo === "tarjeta") return d > 1 ? `Tu tarjeta vence en ${x.firme ? "" : "unos "}${d} días` : d === 1 ? "Tu tarjeta vence mañana" : d === 0 ? "Tu tarjeta vence hoy" : `Tu tarjeta venció ${hace}`;
    if (x.tipo === "sat") return d > 1 ? `Tu declaración vence en ${d} días` : d === 1 ? "Tu declaración vence mañana" : d === 0 ? "Tu declaración vence hoy" : `Tu declaración venció ${hace}`;
    if (x.tipo === "factura") return d === 1 ? "Mañana acaba el mes: ¿ya timbraste todo?" : d === 0 ? "Hoy acaba el mes: ¿ya timbraste todo?" : "¿Timbraste todas las facturas del mes pasado?";
    if (x.tipo === "fijo") return d === 1 ? "Mañana toca un pago que apuntaste" : d === 0 ? "Hoy toca un pago que apuntaste" : "Un pago que apuntaste sigue sin confirmar";
    return d === 0 ? "Hoy toca un pendiente que apuntaste" : "Un pendiente tuyo sigue abierto"; };
  function plan(L = porConfirmar(), a = new Date()) {     // uno al día con todo junto; dos el día que vence
    const hoy = hoyISO(), S = [];
    for (let i = 0; i <= 60 && S.length < 30; i++) {
      const dia = masDias(hoy, i), T = L.map(x => ({x, d: dias(dia, x.f)})).filter(({x, d}) => d >= 0 ? ANTES[x.tipo].includes(d) : dias(x.f > hoy ? x.f : hoy, dia) <= SIGUE);
      if (!T.length) continue; const F = [...new Set(T.sort((p, q) => (p.d < 0) - (q.d < 0) || p.d - q.d).map(({x, d}) => frase(x, d)))];
      for (const h of T.some(t => t.d === 0) ? [10, 18] : [10]) { if (new Date(`${dia}T${dos(h)}:00:00`) <= a) continue;
        S.push({id: `mf-${dia}-${dos(h)}`, f: [...dia.split("-").map(Number), h], t: F.length > 1 ? `Tienes ${F.length} cosas por confirmar` : F[0], b: F.length > 1 ? F.map(s => s.endsWith("?") ? s : s + ".").join(" ") : "Cuando esté, confírmalo en Mis Finanzas y dejo de avisarte."}); }
    }
    return S;
  }
  window.telPlan = () => cargada() && prendidos ? JSON.stringify(plan()) : "";
  window.telAvisos = r => { if (r.prueba) nota = r.ok ? "Bloquea tu iPhone: el aviso de prueba llega en 10 segundos." : "iOS no me dejó mandarlo."; else if (!r.ok) { prendidos = false; mandado = ""; } if (!r.ok) nota = "iOS no me dejó. Revisa Configuración → Notificaciones → Scriptable y vuelve a intentar."; pintaAvisos(); };
  const mandaAvisos = () => { const s = JSON.stringify(prendidos ? plan() : null); if (s === mandado) return; mandado = s; manda({tipo: "avisos", lista: JSON.parse(s)}); };
  function avisosPronto() { clearTimeout(reloj); reloj = setTimeout(() => { if (!cargada()) return avisosPronto(); if (prendidos) mandaAvisos(); pintaAvisos(); pintaEstados(); if (caja.ver) { caja.ver = 0; abreAvisos(); } }, 400); }
  const cuando = s => { const [a, m, d, h] = s.f; return `${fechaCorta(`${a}-${dos(m)}-${dos(d)}`)}, ${h > 12 ? h - 12 : h} ${h >= 12 ? "pm" : "am"}`; };
  function abreAvisos() { nota = ""; pintaAvisos(); const d = document.querySelector("#dlg-avisos"); if (!d.open) d.showModal(); }
  function pintaAvisos() {
    let c = document.querySelector("#tel-avisos"), d = document.querySelector("#dlg-avisos");
    if (!c) {
      c = document.createElement("section"); c.id = "tel-avisos"; c.className = "card"; c.style.cssText = "display:flex;gap:12px;align-items:center;justify-content:space-between;margin-bottom:16px;padding:12px 14px"; (document.querySelector("#l-lbl").closest(".card") || document.querySelector("#tel-aviso")).after(c); c.onclick = e => { if (e.target.closest("button")) abreAvisos(); };
      const s = document.createElement("style"); s.textContent = "#dlg-avisos li{flex-wrap:wrap;align-items:center}#dlg-avisos li>div{flex:1 1 58%}#dlg-avisos .fila{display:flex;gap:8px;flex-wrap:wrap;margin-top:14px}#dlg-avisos .btn{min-height:40px}"; document.head.append(s);
      d = document.createElement("dialog"); d.id = "dlg-avisos"; d.setAttribute("aria-labelledby", "avi-t"); document.body.append(d);
      d.onclick = e => { const b = e.target.closest("button"); if (!b) return;
        if (b.dataset.avi) { const x = porConfirmar().find(q => q.id === b.dataset.avi); if (!x) return; nota = ""; guardarAjuste(x.clave, x.tipo === "nota" ? "" : "1"); if (typeof render === "function") render(); mandaSi(); pintaAvisos(); }
        else if (b.dataset.que === "cerrar") d.close(); else if (b.dataset.que === "prueba") manda({tipo: "avisoPrueba"});
        else { prendidos = !prendidos; nota = ""; mandado = ""; mandaAvisos(); pintaAvisos(); } };
    }
    const L = porConfirmar(), S = prendidos ? plan(L) : [], hoy = hoyISO(), cerca = L.filter(x => dias(hoy, x.f) <= 30);
    c.innerHTML = `<div><b>${prendidos ? "Avisos encendidos" : "Avisos en este iPhone"}</b><div class="sub" style="margin:2px 0 0">${prendidos ? S.length ? `El próximo: ${cuando(S[0])}` : "Nada por avisar" : "Te recuerdo tarjeta, facturas y declaración"}</div></div><button class="btn">${prendidos ? "Ver" : "Encender"}</button>`;
    d.innerHTML = `<div class="cab"><h2 id="avi-t">Avisos</h2><button class="quitar" data-que="cerrar" aria-label="Cerrar">✕</button></div>
      <p class="sub">${prendidos ? "Te recuerdo hasta que tú confirmes. Nunca doy nada por hecho." : "Te aviso antes de cada fecha y sigo cada día hasta que confirmes. Sin montos ni nombres en la pantalla."}</p>
      ${nota ? `<p class="aviso" role="status">${nota}</p>` : ""}
      <ul class="pend">${cerca.map(x => { const n = dias(hoy, x.f); return `<li><div><b>${esc(x.titulo)}</b><div class="det">${x.firme ? "" : "Alrededor del "}${fechaCorta(x.f)} · ${n < 0 ? `hace ${plural(-n, "día", "días")}` : n === 0 ? "hoy" : n === 1 ? "mañana" : `en ${n} días`}</div></div>${yaToca(x, n) ? `<button class="btn chico" data-avi="${esc(x.id)}">${LISTO[x.tipo]}</button>` : ""}</li>`; }).join("") || "<li>No tienes nada por confirmar en los próximos 30 días.</li>"}</ul>
      ${S.length ? `<p class="sub">Próximos avisos: ${S.slice(0, 4).map(cuando).join(" · ")}</p>` : ""}
      <div class="fila"><button class="btn ${prendidos ? "" : "primario"}" data-que="cambia">${prendidos ? "Apagar avisos" : "Encender avisos"}</button>${prendidos ? '<button class="btn" data-que="prueba">Mandar uno de prueba</button>' : ""}</div>`;
  }
  // ----- mandar estados de cuenta: el PDF se cifra aquí con tu llave y se entrega en pedazos; Scriptable solo ve lo cifrado -----
  const MAX_PDF = 20e6, PEDAZO = 1e6, esperan = {}; let mandados = 0, notaPdf = "", ocupado = false;
  window.telEstado = r => { const f = esperan[r.id]; if (f) { delete esperan[r.id]; f(!!r.ok); } };
  async function mandaPdf(f) {
    const b = new Uint8Array(await f.arrayBuffer()); if (b.length > MAX_PDF) throw new Error("pesa demasiado"); if (new TextDecoder().decode(b.slice(0, 5)) !== "%PDF-") throw new Error("no es un PDF");
    const id = [...crypto.getRandomValues(new Uint8Array(8))].map(x => x.toString(16).padStart(2, "0")).join(""), s = await cierra({id, nombre: f.name, pdf: a64(b)}, llave, "estado"), de = Math.ceil(s.length / PEDAZO);
    const llego = new Promise(r => { esperan[id] = r; setTimeout(() => telEstado({id, ok: false}), 45000); });
    for (let i = 0; i < de; i++) manda({tipo: "estado", id, i, de, texto: s.slice(i * PEDAZO, (i + 1) * PEDAZO)});
    if (!await llego) throw new Error("no se pudo guardar en iCloud");
  }
  async function mandaPdfs(L) {
    if (ocupado || !L.length) return; ocupado = true; const mal = []; let bien = 0;
    for (const [i, f] of L.entries()) { notaPdf = `Cifrando ${i + 1} de ${L.length}…`; pintaEstados(); try { await mandaPdf(f); bien++; mandados++; } catch (e) { mal.push(`${f.name}: ${e.message}.`); } }
    ocupado = false; notaPdf = [bien ? `${bien === 1 ? "Listo, va cifrado" : `Listos, van ${bien} cifrados`} a tu Mac. Abre Mis Finanzas ahí para que ${bien === 1 ? "lo" : "los"} lea.` : "", ...mal].filter(Boolean).join(" "); pintaEstados();
  }
  function pintaEstados() {
    let c = document.querySelector("#tel-estados");
    if (!c) { c = document.createElement("section"); c.id = "tel-estados"; c.className = "card"; c.style.marginBottom = "16px"; document.querySelector("#vista-cuentas .tabs").after(c);
      c.innerHTML = '<h2>Mandar estados de cuenta</h2><p class="sub">Elige los PDF que bajaste del banco. Se cifran con tu clave antes de salir de aquí.</p><button class="btn primario" style="min-height:44px">Elegir PDF</button><input type="file" accept="application/pdf,.pdf" multiple hidden><p role="status" style="margin:10px 0 0"></p><ul class="pend"></ul>';
      const i = c.querySelector("input"); c.querySelector("button").onclick = () => i.click(); i.onchange = () => { mandaPdfs([...i.files]); i.value = ""; }; }
    const n = (caja.estados || 0) + mandados, E = C.estados || []; c.querySelector("button").disabled = ocupado;
    c.querySelector("[role=status]").textContent = notaPdf || (n ? `${n === 1 ? "1 estado espera" : `${n} estados esperan`} a que abras la app en tu Mac.` : "");
    c.querySelector("ul").innerHTML = E.map(e => `<li><span class="ico ${e.fin ? e.cuadra ? "good" : "warning" : "critical"}" aria-hidden="true">${e.fin && e.cuadra ? "✓" : "!"}</span><div style="min-width:0"><div class="titulo">${esc(e.fin ? `${nombreCuenta(e.cuenta)}, hasta el ${fechaCorta(e.fin)} ${e.fin.slice(0, 4)}` : e.nombre)}</div><div class="det" style="overflow-wrap:anywhere">${e.fin ? e.cuadra ? "Tu Mac lo leyó y cuadra con el banco" : "Tu Mac lo leyó, pero los totales no cuadran" : "Tu Mac no lo pudo leer"}</div></div></li>`).join("");
  }
  // Una declaración no se puede presentar, ni un mes darse por timbrado, antes de que acabe
  const yaToca = (x, n) => x.tipo === "sat" ? mesDe(x.f) <= mesDe(hoyISO()) : x.tipo !== "factura" || n <= 1;
  const mandaSi = () => { if (prendidos) mandaAvisos(); };
  // ----- entrar -----
  async function intenta(k) {
    const c = await abre(copia, k, "copia"); llave = k; C = c; C.datos.iphone_leidos ||= []; C.datos.importando = false; C.datos.salida_importar = ""; C.datos.ajustes ||= {};
    rec = new Map(C.recogidos || []); if (caja.cambios) cola = await abre(JSON.parse(caja.cambios), k, "cambios");
    cola = cola.filter(x => rec.get(x.id) !== x.deshecho); n = Math.max(0, ...cola.map(x => x.id));      // lo que la Mac ya recogió viene dentro de la copia
    for (const x of cola) if (!x.deshecho) pon(x, x.despues); else if (rec.has(x.id)) pon(x, x.antes);
    entra();
    if (document.readyState === "loading") addEventListener("DOMContentLoaded", letrero); else letrero();
  }
  function letrero() {
    let p = document.querySelector("#tel-aviso"); if (!p) { p = document.createElement("p"); p.id = "tel-aviso"; p.className = "sub"; p.style.margin = "0 0 12px"; document.querySelector("header").after(p); const s = document.createElement("style"); s.textContent = "#btn-importar{display:none!important}"; document.head.append(s); }
    const faltan = cola.filter(x => rec.has(x.id) || !x.deshecho).length, [a, m, d] = C.hecha.slice(0, 10).split("-");
    p.textContent = `Copia de tu Mac: ${+d} ${"ene feb mar abr may jun jul ago sep oct nov dic".split(" ")[m - 1]}, ${C.hecha.slice(11)}.${faltan ? ` ${faltan === 1 ? "1 cambio tuyo espera" : `${faltan} cambios tuyos esperan`} a que abras la app en tu Mac.` : ""} `;
    if (caja.llave) { const b = document.createElement("button"); b.textContent = "Olvidar la clave en este iPhone"; b.style.cssText = "border:0;background:none;padding:0;color:inherit;font:inherit;text-decoration:underline"; b.onclick = () => { manda({tipo: "olvida"}); caja.llave = ""; letrero(); }; p.append(b); }
    avisosPronto();
  }
  function puerta(nota = "") {
    const d = document.createElement("form"); d.id = "tel-puerta"; d.style.cssText = "position:fixed;inset:0;z-index:9999;background:#080b14;color:#edf1f8;display:flex;flex-direction:column;justify-content:center;gap:14px;padding:0 28px 18vh;font:16px system-ui";
    d.innerHTML = `<h1 style="margin:0;font-size:26px">Mis Finanzas</h1><label style="display:grid;gap:6px">Tu clave<input type="password" autocomplete="off" autocapitalize="off" style="font:inherit;font-size:18px;padding:12px;border-radius:9px;border:1px solid #55637e;background:#121829;color:inherit"></label><label style="display:flex;gap:10px;align-items:center"><input type="checkbox" style="width:20px;height:20px">Recordarla en este iPhone</label><button style="font:inherit;font-weight:650;padding:13px;border:0;border-radius:9px;background:#edf1f8;color:#10141f">Entrar</button><p role="status" style="margin:0;min-height:1.4em;color:#ffcf70"></p>`;
    const [clave, recuerda] = d.querySelectorAll("input"), b = d.querySelector("button"), p = d.querySelector("p"); p.textContent = nota;
    d.onsubmit = async e => {
      e.preventDefault(); if (!clave.value || b.disabled) return; b.disabled = true; b.textContent = "Abriendo…"; p.textContent = "";
      try { const k = await deriva(clave.value); await intenta(k); if (recuerda.checked) { caja.llave = a64(k); manda({tipo: "llave", texto: caja.llave}); letrero(); } clave.value = ""; d.remove(); }
      catch (x) { b.disabled = false; b.textContent = "Entrar"; p.textContent = x.message === "clave" ? "Esa clave no es. Intenta otra vez." : `Tu clave es correcta, pero no pude abrir la copia. Mándale esto a Claude: ${String(x.message || x).slice(0, 90)}`; if (x.message !== "clave") errores.push(String(x)); }
    };
    const s = document.createElement("style"); s.textContent = "body:has(#tel-puerta)>*:not(#tel-puerta){visibility:hidden!important}"; document.head.append(s); document.body.append(d);
  }
  const empieza = async () => {
    if (!window.crypto?.subtle) return puerta("Este iPhone no puede abrir la copia cifrada. Actualiza iOS.");
    if (caja.llave) try { return await intenta(de64(caja.llave)); } catch { caja.llave = ""; }
    puerta();
  };
  addEventListener("DOMContentLoaded", empieza);
})();
