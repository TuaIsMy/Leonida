// Mini App "Mappa di Leonida": mappa, filtri, ricerca, scheda e progressi.
// Coordinate GTADB (x est, y nord) usate direttamente in Leaflet CRS.Simple come latlng = [y, x].
import { cloudAdapter, Progress } from "./progress.js?v=6b87fc8eff";

const tg = window.Telegram?.WebApp;
const $ = (id) => document.getElementById(id);
const FILTERS_KEY = "leonida_filters";
const HIDE_KEY = "leonida_hide_found";

let data, map, progress;
let idsInData = new Set();
const byId = new Map();
const groups = new Map(); // chiave gruppo -> {label, color, points, layer, trackable}
const markers = new Map(); // id -> circleMarker
let visible = new Set();
let hideFound = localStorage.getItem(HIDE_KEY) === "1";
let highlight = null;
let current = null; // punto aperto nella scheda

// ---------- utilita' ----------
const norm = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

function el(tag, props = {}, ...children) {
  const e = document.createElement(tag);
  Object.assign(e, props);
  for (const c of children) e.append(c);
  return e;
}

function notice(text) {
  const n = $("notice");
  n.textContent = text;
  n.hidden = !text;
}

function updateBackButton() {
  if (!tg?.BackButton) return;
  const open = !$("sheet").hidden || !$("panel").hidden || !$("results").hidden;
  open ? tg.BackButton.show() : tg.BackButton.hide();
}

// ---------- gruppi e marker ----------
function groupKeyOf(p) {
  return p.t ? `k:${p.k}` : `c:${p.c || "Altro"}`;
}

function buildGroups() {
  // collezionabili: un gruppo per kind, etichetta dal contatore (escluso il totale acrobazie)
  const kindLabel = new Map();
  data.counters.filter((c) => c.key !== "acrobazie")
    .forEach((c) => c.kinds.forEach((k) => kindLabel.set(k, c.kinds.length > 1 ? `${c.label} (${k})` : c.label)));
  let i = 0;
  for (const p of data.points) {
    const key = groupKeyOf(p);
    if (!groups.has(key)) {
      const trackable = Boolean(p.t);
      groups.set(key, {
        key, trackable, points: [], layer: null,
        label: trackable ? kindLabel.get(p.k) || p.k : p.c || "Altro",
        color: trackable ? `hsl(${(i++ * 47) % 360} 85% 55%)` : "#8aa0b4",
      });
    }
    groups.get(key).points.push(p);
  }
}

function markerStyle(p, g) {
  const done = p.t && progress.has(p.i);
  const small = !map || map.getZoom() < -3; // da lontano punti piccoli, se no coprono la mappa
  return { radius: (p.t ? 6 : 4) - (small ? 3 : 0), color: done ? "#666" : "#000", weight: 1, fillColor: done ? "#999" : g.color,
    fillOpacity: done ? 0.35 : 0.9, opacity: done ? 0.4 : 0.8 };
}

function ensureLayer(g) {
  if (g.layer) return g.layer;
  g.layer = L.layerGroup();
  for (const p of g.points) {
    if (p.x === null || p.y === null) continue; // mai un pin per un punto senza posizione
    // bubblingMouseEvents: false, se no il click arriva anche alla mappa, che chiude subito la scheda
    const m = L.circleMarker([p.y, p.x], { ...markerStyle(p, g), bubblingMouseEvents: false });
    m.on("click", () => openSheet(p));
    markers.set(p.i, m);
  }
  refreshGroup(g);
  return g.layer;
}

function refreshGroup(g) {
  if (!g.layer) return;
  g.layer.clearLayers();
  for (const p of g.points) {
    const m = markers.get(p.i);
    if (!m) continue;
    if (hideFound && p.t && progress.has(p.i)) continue;
    m.setStyle(markerStyle(p, g));
    g.layer.addLayer(m);
  }
}

// Solo lo stile, senza togliere e rimettere i marker (con 14.000 punti e' molto piu' veloce)
function restyleAll() {
  for (const g of groups.values()) {
    if (!g.layer) continue;
    for (const p of g.points) markers.get(p.i)?.setStyle(markerStyle(p, g));
  }
}

function updatePoint(p) {
  const g = groups.get(groupKeyOf(p));
  const m = markers.get(p.i);
  if (!g?.layer || !m) return;
  if (hideFound && p.t && progress.has(p.i)) {
    g.layer.removeLayer(m);
  } else {
    m.setStyle(markerStyle(p, g));
    if (!g.layer.hasLayer(m)) g.layer.addLayer(m);
  }
}

function applyFilters() {
  for (const g of groups.values()) {
    if (visible.has(g.key)) ensureLayer(g).addTo(map);
    else if (g.layer) g.layer.remove();
  }
  localStorage.setItem(FILTERS_KEY, JSON.stringify([...visible]));
}

// ---------- scheda ----------
function openSheet(p) {
  current = p;
  closePanel();
  $("results").hidden = true;
  $("sheet-name").textContent = p.n;
  $("sheet-meta").textContent = [p.c, p.r, p.u ? "nome incerto" : ""].filter(Boolean).join(" · ");
  $("sheet-desc").textContent = p.d || "";
  $("sheet-pos").textContent = p.x === null || p.y === null
    ? "Posizione sconosciuta"
    : `Posizione approssimativa: x ${Math.round(p.x)}, y ${Math.round(p.y)}`;
  $("sheet-error").hidden = true;
  renderFoundButton();
  $("sheet").hidden = false;
  updateBackButton();
}

function renderFoundButton() {
  const b = $("sheet-found");
  b.hidden = !current?.t;
  if (!current?.t) return;
  const done = progress.has(current.i);
  b.textContent = done ? "Trovato ✓ (tocca per annullare)" : "Segna come trovato";
  b.classList.toggle("done", done);
}

async function toggleFound() {
  const p = current;
  const b = $("sheet-found");
  b.disabled = true;
  $("sheet-error").hidden = true;
  try {
    await progress.setFound(p.k, p.i, !progress.has(p.i));
    tg?.HapticFeedback?.selectionChanged();
  } catch (e) {
    $("sheet-error").textContent = `Salvataggio non riuscito, riprova: ${e.message}`;
    $("sheet-error").hidden = false;
  }
  b.disabled = false;
  updatePoint(p);
  if (p === current) renderFoundButton();
}

function closeSheet() {
  $("sheet").hidden = true;
  current = null;
  updateBackButton();
}

function focusPoint(p) {
  if (highlight) highlight.remove();
  highlight = null;
  if (p.x !== null && p.y !== null) {
    map.setView([p.y, p.x], Math.max(map.getZoom(), -2));
    highlight = L.circleMarker([p.y, p.x], { radius: 14, color: "#d7263d", weight: 3, fill: false, interactive: false }).addTo(map);
  }
  openSheet(p);
}

// ---------- pannelli ----------
function openPanel(title, ...content) {
  closeSheet();
  $("results").hidden = true;
  $("panel-body").replaceChildren(el("h3", { textContent: title }), ...content);
  $("panel").hidden = false;
  updateBackButton();
}

function closePanel() {
  $("panel").hidden = true;
  updateBackButton();
}

function filterRow(g) {
  const box = el("input", { type: "checkbox", checked: visible.has(g.key) });
  box.addEventListener("change", () => {
    box.checked ? visible.add(g.key) : visible.delete(g.key);
    applyFilters();
  });
  const dot = el("span", { className: "dot" });
  dot.style.background = g.color;
  const located = g.points.filter((p) => p.x !== null).length;
  return el("div", { className: "row" }, el("label", {}, box, dot, `${g.label} (${located})`));
}

function showFilters() {
  const hide = el("input", { type: "checkbox", checked: hideFound });
  hide.addEventListener("change", () => {
    hideFound = hide.checked;
    localStorage.setItem(HIDE_KEY, hideFound ? "1" : "0");
    groups.forEach(refreshGroup);
  });
  const all = [...groups.values()];
  const byLabel = (a, b) => a.label.localeCompare(b.label, "it");
  openPanel("Filtri",
    el("div", { className: "row" }, el("label", {}, hide, "Nascondi i trovati")),
    el("h4", { textContent: "Collezionabili e attivita'" }), ...all.filter((g) => g.trackable).sort(byLabel).map(filterRow),
    el("h4", { textContent: "Luoghi e altro" }), ...all.filter((g) => !g.trackable).sort(byLabel).map(filterRow));
}

function showProgress() {
  const rows = data.counters.map((c) => {
    const { found } = progress.count(c.kinds, idsInData);
    const pct = c.total ? Math.round((found / c.total) * 100) : 0;
    const bar = el("div", { className: "bar" }, el("span"));
    bar.firstChild.style.width = `${pct}%`;
    return el("div", { className: "counter" },
      el("b", { textContent: `${found} / ${c.total}` }), c.label, bar,
      ...c.thresholds.map((t) => el("div", { className: "hint", textContent: t })));
  });
  let orphans = 0;
  for (const s of progress.found.values()) for (const id of s) if (!idsInData.has(id)) orphans++;
  const extra = [];
  if (orphans) extra.push(el("p", { className: "error", textContent:
    `${orphans} trovati non sono piu' nei dati (aggiornamento della fonte): restano salvati.` }));
  if (!progress.usingCloud) extra.push(el("p", { className: "hint", textContent:
    "Progressi salvati solo su questo dispositivo (Telegram non disponibile)." }));
  openPanel("Progressi", ...extra, ...rows,
    el("h4", { textContent: "Altre soglie per il 100%" }),
    ...data.other_thresholds.map((t) => el("div", { className: "hint", textContent: t })),
    el("p", { className: "hint", textContent: data.completion_source
      ? `Soglie: ${data.completion_source}. Dati e soglie possono non coincidere.` : "Soglie non disponibili." }));
}

function showSources() {
  openPanel("Fonti", el("p", { className: "pre", textContent: data.sources }),
    el("p", { className: "hint", textContent: "Mappa disegnata con Leaflet (BSD-2-Clause)." }));
}

// ---------- ricerca ----------
function search(text) {
  const q = norm(text.trim());
  const list = $("results");
  if (q.length < 2) {
    list.hidden = true;
    updateBackButton();
    return;
  }
  const hits = [];
  for (const p of data.points) {
    if (norm(`${p.n} ${p.r}`).includes(q)) hits.push(p);
    if (hits.length >= 30) break;
  }
  list.replaceChildren(...(hits.length ? hits.map((p) => {
    const li = el("li", {}, p.n, el("small", { textContent: [p.c, p.r,
      p.x === null ? "posizione sconosciuta" : "", p.t && progress.has(p.i) ? "trovato" : ""].filter(Boolean).join(" · ") }));
    li.addEventListener("click", () => { list.hidden = true; $("q").blur(); focusPoint(p); });
    return li;
  }) : [el("li", { textContent: "Nessun risultato" })]));
  list.hidden = false;
  updateBackButton();
}

// ---------- avvio ----------
async function initProgress() {
  const cloud = tg?.initData && tg.isVersionAtLeast?.("6.9") ? cloudAdapter(tg.CloudStorage) : null;
  progress = new Progress(cloud, localStorage);
  try {
    await progress.load();
  } catch (e) {
    progress = new Progress(null, localStorage);
    await progress.load();
    notice(`Progressi di Telegram non leggibili (${e.message}): uso la copia di questo dispositivo.`);
  }
}

function initMap() {
  const [west, east, south, north] = data.bounds;
  const bounds = [[south, west], [north, east]];
  map = L.map("map", { crs: L.CRS.Simple, preferCanvas: true, minZoom: -6, maxZoom: 1, zoomSnap: 0.25,
    zoomControl: false, attributionControl: true });
  map.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');
  map.attributionControl.addAttribution(
    "Mappa: Yanis v16 / GTADB (CC BY 4.0) via Leonida Atlas · Dati: GTADB, Open GTA 6 Map, GTA6Maps (CC BY 4.0)");
  L.imageOverlay("map.jpg?v=6b87fc8eff", bounds).addTo(map);
  map.fitBounds(bounds);
  let wasSmall = map.getZoom() < -3;
  map.on("zoomend", () => {
    const small = map.getZoom() < -3;
    if (small !== wasSmall) restyleAll();
    wasSmall = small;
  });
  map.on("click", () => { closeSheet(); $("results").hidden = true; updateBackButton(); });
}

function closeTop() {
  if (!$("results").hidden) $("results").hidden = true;
  else if (!$("panel").hidden) closePanel();
  else closeSheet();
  updateBackButton();
}

async function main() {
  tg?.ready();
  tg?.expand();
  // trascinare la mappa verso il basso non deve chiudere la Mini App (Bot API 7.7+)
  if (tg?.isVersionAtLeast?.("7.7")) tg.disableVerticalSwipes();
  const res = await fetch("points.json?v=6b87fc8eff");
  if (!res.ok) throw new Error(`points.json: HTTP ${res.status}`);
  data = await res.json();
  data.points.forEach((p) => { byId.set(p.i, p); idsInData.add(p.i); });
  await initProgress();
  initMap();
  buildGroups();
  const saved = JSON.parse(localStorage.getItem(FILTERS_KEY) || "null");
  visible = new Set(saved || [...groups.values()].filter((g) => g.trackable).map((g) => g.key));
  applyFilters();
  if (!progress.usingCloud && !$("notice").textContent) {
    const msg = "Fuori da Telegram: i progressi restano solo su questo dispositivo.";
    notice(msg);
    setTimeout(() => $("notice").textContent === msg && notice(""), 5000);
  }

  $("q").addEventListener("input", (e) => search(e.target.value));
  $("btn-filters").addEventListener("click", showFilters);
  $("btn-progress").addEventListener("click", showProgress);
  $("btn-sources").addEventListener("click", showSources);
  $("sheet-found").addEventListener("click", toggleFound);
  document.querySelectorAll(".close").forEach((b) => b.addEventListener("click", closeTop));
  tg?.BackButton?.onClick(closeTop);

  const pid = new URLSearchParams(location.search).get("p");
  if (pid) {
    const p = byId.get(pid);
    if (p) focusPoint(p);
    else notice("Il punto richiesto non c'e' piu' nei dati.");
  }
}

main().catch((e) => {
  notice(`Errore nel caricamento: ${e.message}`);
  console.error(e);
});
