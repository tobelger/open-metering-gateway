"use strict";
const byId = id => document.getElementById(id);
const colors = ["#08775a", "#325fa8", "#ab4d17", "#8650a1"];
const units = {heat: "kWh", water: "m³"};
const labels = {heat: "Wärme", water: "Wasser"};
const number = new Intl.NumberFormat("de-DE", {maximumFractionDigits: 3});
const dateTime = new Intl.DateTimeFormat("de-DE", {
  timeZone: "Europe/Berlin", dateStyle: "short", timeStyle: "short"
});
const monthName = new Intl.DateTimeFormat("de-DE", {timeZone: "UTC", month: "short", year: "2-digit"});
const fullMonth = new Intl.DateTimeFormat("de-DE", {timeZone: "UTC", month: "long", year: "numeric"});
const mb = new Intl.NumberFormat("de-DE", {maximumFractionDigits: 2});
const active = [true, true, true, true];
let data, version = 0;
function element(tag, value, className) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  if (className) node.className = className;
  return node;
}
function monthLabel(value) { return monthName.format(new Date(value + "-01T00:00:00Z")); }
function renderBackup(backup) {
  const note = byId("backup-note");
  if (!backup?.available) {
    note.textContent = "Die Sicherungsstatistik ist derzeit nicht verfügbar.";
    return;
  }
  byId("backup-last").textContent = backup.last_success ? localDate(backup.last_success) : "Noch keine erfolgreiche Sicherung";
  byId("backup-period").textContent = "Übertragungsvolumen · " + fullMonth.format(new Date(backup.month + "-01T00:00:00Z"));
  const partial = backup.estimated_bytes > 0 || backup.unknown_attempts > 0;
  byId("backup-bytes").textContent = (partial ? "ca. " : "") + mb.format(backup.bytes / 1e6) + " MB";
  const notes = [];
  if (backup.estimated_bytes) notes.push("Frühere Übertragungen sind in dieser Summe geschätzt.");
  if (backup.unknown_attempts) notes.push("Für " + backup.unknown_attempts + " Sicherungsversuch(e) fehlen Messdaten.");
  notes.push("Die Abrechnung des Mobilfunkanbieters kann abweichen.");
  note.textContent = notes.join(" ");
}
function localDate(value) {
  return value.length === 10 ? value.split("-").reverse().join(".") : dateTime.format(new Date(value));
}
function currentCards() {
  const cards = byId("latest");
  cards.replaceChildren();
  for (const room of data.rooms) {
    const card = element("article", undefined, "card");
    const readings = element("dl");
    for (const kind of Object.keys(units)) {
      const meter = room[kind], row = element("div");
      const current = meter?.current;
      const reading = element("dd", current ? number.format(current.value) + " " + units[kind]
        : meter ? "Noch kein Live-Wert" : "Noch nicht eingebunden");
      if (meter) {
        reading.append(element("span", (current ? localDate(current.at) + " · " : "") + meter.id, "meta"));
      }
      row.append(element("dt", labels[kind]), reading);
      readings.append(row);
    }
    card.append(element("h3", room.name), readings);
    cards.append(card);
  }
}
function buildLegend() {
  const legend = byId("legend");
  legend.replaceChildren(element("legend", "Wohnungen im Diagramm"));
  data.rooms.forEach((room, index) => {
    const label = element("label");
    const check = element("input");
    check.type = "checkbox"; check.checked = active[index];
    check.addEventListener("change", () => {active[index] = check.checked; draw();});
    const swatch = element("span", undefined, "swatch");
    swatch.dataset.index = index; swatch.setAttribute("aria-hidden", "true");
    label.append(check, swatch, document.createTextNode(room.name));
    legend.append(label);
  });
}
function renderHistory() {
  const kind = byId("kind").value;
  const table = byId("history");
  const head = element("tr");
  head.append(element("th", "Monat"));
  data.rooms.forEach(room => head.append(element("th", room.name)));
  table.tHead.replaceChildren(head);
  const rows = data.months.map((month, i) => {
    const tr = element("tr");
    tr.append(element("th", monthLabel(month)));
    for (const room of data.rooms) {
      const p = room[kind]?.months[i];
      const td = element("td", p?.reading ? number.format(p.reading.value) + " " + units[kind] : "—", "value");
      if (p?.reading) {
        td.title = p.reading.source;
        td.append(element("small", p.usage === null ? "Verbrauch offen" : "Verbrauch " + number.format(p.usage) + " " + units[kind], "meta"));
      }
      tr.append(td);
    }
    return tr;
  });
  table.tBodies[0].replaceChildren(...rows.reverse());
  const reporting = byId("reporting").tBodies[0];
  const dates = data.rooms.flatMap(room => (room.water?.reporting ?? []).map(item => {
    const row = element("tr");
    row.append(...[room.name, localDate(item.date), number.format(item.value) + " m³", item.source].map(x => element("td", x)));
    return row;
  }));
  reporting.replaceChildren(...dates);
  byId("reporting-panel").hidden = kind !== "water" || dates.length === 0;
  draw();
}
function draw() {
  if (!data) return;
  const kind = byId("kind").value, measure = byId("measure").value;
  const canvas = byId("chart"), ctx = canvas.getContext("2d");
  const width = Math.max(byId("chart-shell").clientWidth, data.months.length * 52 + 70);
  const height = 265, dpr = devicePixelRatio || 1;
  canvas.style.width = width + "px";
  canvas.width = width * dpr; canvas.height = height * dpr;
  ctx.scale(dpr, dpr);
  ctx.font = "12px system-ui"; ctx.fillStyle = "#4b6156";
  const series = data.rooms.map((room, i) => ({
    color: colors[i], enabled: active[i],
    values: data.months.map((_, m) => {
      const point = room[kind]?.months[m];
      return (measure === "usage" ? point?.usage : point?.reading?.value) ?? null;
    })
  })).filter(item => item.enabled);
  const valid = series.flatMap(item => item.values).filter(v => v !== null);
  if (!valid.length) {
    ctx.fillText("Für diese Auswahl sind keine Messwerte vorhanden.", 14, 32);
    return;
  }
  const max = Math.max(...valid, 1);
  const step = 10 ** Math.floor(Math.log10(max));
  const ceiling = Math.ceil(max / step) * step;
  const left = 63, top = 23, bottom = 232, right = 12;
  const band = (width - left - right) / data.months.length;
  ctx.fillText(units[kind], 8, 13);
  for (let i = 0; i <= 4; i++) {
    const y = bottom - (bottom - top) * i / 4;
    ctx.fillStyle = "#4b6156";
    ctx.fillText(number.format(ceiling * i / 4), 4, y + 3);
    ctx.strokeStyle = "#d5e0d9";
    ctx.beginPath(); ctx.moveTo(left, y); ctx.lineTo(width - right, y); ctx.stroke();
  }
  const bar = Math.min(20, band * .75 / series.length);
  data.months.forEach((month, m) => {
    const x = left + m * band + band / 2;
    ctx.fillStyle = "#4b6156"; ctx.textAlign = "center";
    ctx.fillText(monthLabel(month), x, bottom + 21);
    ctx.textAlign = "start";
    series.forEach((item, s) => {
      const value = item.values[m];
      if (value === null) return;
      const h = Math.max(1, value / ceiling * (bottom - top));
      ctx.fillStyle = item.color;
      ctx.fillRect(x - bar * series.length / 2 + bar * s, bottom - h, Math.max(1, bar - 2), h);
    });
  });
}
async function load() {
  const myVersion = ++version;
  byId("refresh").disabled = true;
  byId("status").textContent = "Messdaten werden geladen …";
  try {
    const response = await fetch("/api/readings?months=" + byId("months").value);
    if (!response.ok) throw new Error();
    const result = await response.json();
    if (myVersion !== version) return;
    data = result;
    currentCards(); buildLegend(); renderHistory(); renderBackup(data.backup);
    byId("status").textContent = "Aktualisiert um " + dateTime.format(new Date());
  } catch {
    if (myVersion === version) byId("status").textContent = "Die Messdaten konnten nicht geladen werden.";
  } finally {
    if (myVersion === version) byId("refresh").disabled = false;
  }
}
byId("kind").addEventListener("change", () => data && renderHistory());
byId("measure").addEventListener("change", draw);
byId("months").addEventListener("change", load);
byId("refresh").addEventListener("click", load);
window.addEventListener("resize", draw);
load();

let faults;
function updateOptions(select, items) {
  const prior = select.value;
  select.replaceChildren(select.options[0], ...items.map(([value, name]) => {
    const option = element("option", name);
    option.value = value;
    return option;
  }));
  if ([...select.options].some(option => option.value === prior)) select.value = prior;
}
function renderFaults() {
  if (!faults) return;
  const room = byId("fault-room").value, code = byId("fault-code").value;
  const rows = faults.history.filter(f => (!room || room === f.meter) && (!code || code === f.code));
  const table = byId("faw-history").tBodies[0];
  const body = rows.map(f => {
    const tr = element("tr");
    tr.append(...[f.room, "Bit " + f.bit + " · " + f.label, localDate(f.first),
      localDate(f.last), number.format(f.count)].map(label => element("td", label)));
    return tr;
  });
  if (!body.length) {
    const tr = element("tr"), td = element("td", "Keine passenden Fehlertelegramme gespeichert.");
    td.colSpan = 5; tr.append(td); body.push(tr);
  }
  table.replaceChildren(...body);
  byId("faw-current").textContent = faults.latest.filter(f => !room || f.meter === room).map(f => {
    if (!f.at) return f.room + " · noch kein FAW-Telegramm in SQLite";
    const status = f.flags.length ? f.flags.map(flag => flag.label).join(", ") : f.status || "Status fehlt";
    const mask = f.mask === null ? "" : " · Fehlerbits 0x" + f.mask.toString(16).padStart(2, "0").toUpperCase();
    return f.room + " · " + status + mask + " · " + localDate(f.at);
  }).join(" | ");
  const warnings = faults.latest.flatMap(f => f.flags.filter(flag => flag.important)
    .map(flag => f.room + " · " + flag.label + " (" + localDate(f.at) + ")"));
  const box = byId("faw-warning");
  box.hidden = !warnings.length;
  box.textContent = warnings.length ? "Wichtige FAW-Meldungen im jeweils letzten Telegramm · " + warnings.join(" | ") : "";
}
async function loadFaults() {
  try {
    const response = await fetch("/api/faw-status");
    if (!response.ok) throw new Error();
    faults = await response.json();
    updateOptions(byId("fault-room"), faults.latest.map(f => [f.meter, f.room]));
    updateOptions(byId("fault-code"), faults.codes.map(f => [f.code, "Bit " + f.bit + " · " + f.label]));
    renderFaults();
  } catch {
    byId("faw-current").textContent = "Der FAW-Status konnte nicht aktualisiert werden.";
  }
}
byId("fault-room").addEventListener("change", renderFaults);
byId("fault-code").addEventListener("change", renderFaults);
byId("refresh").addEventListener("click", loadFaults);
window.setInterval(loadFaults, 60_000);
loadFaults();
