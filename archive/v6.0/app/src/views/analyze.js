// Bring your own file. One job at a time: a new file replaces the old one completely.
import { announce, h, icon } from "../dom.js";
import { dropUserCase, finish, loadModel, setUserCase } from "../cases.js";
import { guessRole, parse, parseTime, peersOf, ROLES, suggest, tidy, toCase, UNUSED } from "../lib/csv.js";
const ZONES = ["America/New_York", "America/Chicago", "America/Denver", "America/Phoenix", "America/Los_Angeles", "America/Anchorage", "Pacific/Honolulu", "Etc/GMT+5", "Etc/GMT+6", "Etc/GMT+7", "Etc/GMT+8", "UTC"];
const zoneName = (z) => z.replace(/^Etc\/GMT\+(\d)/, "Standard time all year, UTC−$1").replace("_", " ");
const SAMPLE = { tz: "America/Los_Angeles", lat: 38.996, lon: -122.134, tilt: 25, azimuth: 180, unit: "kW", rating: 37.2 };
let job = null, turn = 0;

const local = (t, tz) => { const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" }).formatToParts(t * 1000).map((x) => [x.type, x.value])); return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}`; };
const field = (label, el, hint) => { el.id ||= `f${Math.random().toString(36).slice(2)}`; return h("div", { class: "field" }, h("label", { for: el.id }, label), el, hint ? h("small", {}, hint) : null); };
const pick = (opts, value, onchange) => { const s = h("select", { onchange: (e) => onchange(e.target.value) }, opts.map(([v, t]) => h("option", { value: v }, t))); s.value = value ?? ""; return s; };
const fine = (v) => (Number.isFinite(v) ? v : "");
const num = (value, onchange, step = "any") => h("input", { type: "number", step, inputmode: "decimal", value: value ?? "", onchange: (e) => onchange(e.target.value === "" ? NaN : +e.target.value) });

export async function analyze() {
  const root = h("div", { class: "page analyze" }), work = h("div"), msg = h("p", { role: "alert", class: "problem" });
  const file = h("input", { type: "file", accept: ".csv,.tsv,.txt,text/csv", class: "visually-hidden", id: "file", onchange: (e) => e.target.files[0] && take(e.target.files[0]) });
  const drop = h("div", { class: "drop", ondragover: (e) => { e.preventDefault(); drop.classList.add("over"); }, ondragleave: () => drop.classList.remove("over"), ondrop: (e) => { e.preventDefault(); drop.classList.remove("over"); e.dataTransfer.files[0] && take(e.dataTransfer.files[0]); } },
    file, h("label", { class: "btn primary", for: "file" }, icon("up"), "Choose a CSV file"), h("p", {}, "or drop one here. One row per time, one column per circuit."));
  async function take(f, preset) {
    msg.textContent = ""; file.value = ""; const mine = ++turn;
    if (f.size > 40e6) { msg.textContent = "That file is over 40 MB. Cut it to the weeks around the alert."; return; }
    const buf = await f.arrayBuffer(); if (mine !== turn) return;   // a newer file was chosen while this one loaded
    const text = new TextDecoder().decode(buf), table = parse(text);
    if (table.header.length < 2 || table.rows.length < 2) { msg.textContent = "That does not look like a table with a header row. Try the template."; return; }
    dropUserCase();   // nothing from an earlier file survives
    const sha = [...new Uint8Array(await crypto.subtle.digest("SHA-256", buf))].map((b) => b.toString(16).padStart(2, "0")).join(""); if (mine !== turn) return;
    const roles = table.header.map(guessRole);
    job = { name: f.name, sha, table, set: { roles, unit: preset?.unit ?? "", tz: preset?.tz ?? "", lat: preset?.lat ?? NaN, lon: preset?.lon ?? NaN, tilt: preset?.tilt ?? 20, azimuth: preset?.azimuth ?? 180, capacity: preset ? Object.fromEntries(table.header.filter((_, i) => roles[i] === "power").map((n) => [n, preset.rating])) : {} }, circuit: preset ? 5 : 0, peers: null, from: null, clear: null };
    paint(); announce(`${f.name} opened. ${table.rows.length} rows.`); work.querySelector("h2")?.scrollIntoView({ block: "start" });
  }
  const sample = async (name) => { const r = await fetch(`data/samples/${name}`); await take(new File([await r.blob()], name), SAMPLE); };

  function paint() {
    if (!job) { work.replaceChildren(); return; }
    const { table, set } = job, key = JSON.stringify(set), q = job.key === key ? job.q : tidy(table, set), stops = q.flags.filter((f) => f.level === "stop"), upd = (fn) => (v) => { const id = document.activeElement?.id; fn(v); job.from = job.clear = null; paint(); document.getElementById(id)?.focus(); };
    job.key = key; job.q = q; const ratings = q.names.map((n) => set.capacity[n]), same = ratings.every((v) => v > 0 && v === ratings[0]);
    const power = table.header.filter((_, i) => set.roles[i] === "power"), group = (lv, title, ic) => { const l = q.flags.filter((f) => f.level === lv); return l.length ? [h("h3", {}, title), h("ul", { class: `flags ${lv}` }, l.map((f) => h("li", {}, icon(ic), h("span", {}, f.text))))] : null; };
    const unused = table.header.filter((_, i) => UNUSED.includes(set.roles[i]));
    work.replaceChildren(
      h("section", {}, h("div", { class: "row spread" }, h("h2", {}, job.name), h("button", { class: "btn", onclick: () => { job = null; dropUserCase(); paint(); announce("Cleared. Nothing from the file is left."); drop.querySelector("label").scrollIntoView({ block: "center" }); } }, icon("cross"), "Clear everything")),
        h("p", {}, `${table.rows.length.toLocaleString()} rows, ${table.header.length} columns. Check what we guessed.`),
        h("div", { class: "fields" },
          field("Power unit", pick([["", "Choose"], ["kW", "Kilowatts (kW)"], ["W", "Watts (W)"], ["MW", "Megawatts (MW)"]], set.unit, upd((v) => { set.unit = v; }))),
          field("Time zone", pick([["", "Choose"], ...ZONES.map((z) => [z, zoneName(z)])], set.tz, upd((v) => { set.tz = v; })), "Times with their own offset keep it."),
          q.askDates ? field("Dates start with the", pick([["", "Choose"], ["mdy", "Month"], ["dmy", "Day"]], set.dates ?? "", upd((v) => { set.dates = v; }))) : null,
          field("Rated power of each circuit, kW", num(same ? ratings[0] : "", upd((v) => { for (const n of q.names) set.capacity[n] = v; })), "Not all the same? Set them under Columns and ratings."),
          field("Latitude", num(fine(set.lat), upd((v) => { set.lat = v; }))), field("Longitude", num(fine(set.lon), upd((v) => { set.lon = v; })), "West is negative."),
          field("Panel tilt, degrees", num(fine(set.tilt), upd((v) => { set.tilt = v; }))), field("Panels face, degrees", num(fine(set.azimuth), upd((v) => { set.azimuth = v; })), "180 is south.")),
        h("details", { open: job.open ?? !set.unit, ontoggle: (e) => { job.open = e.target.open; } }, h("summary", {}, "Columns and ratings"), h("div", { class: "tablewrap", tabindex: 0, role: "region", "aria-label": "Columns" }, h("table", { class: "map" }, h("thead", {}, h("tr", {}, ["Column", "First value", "Use as", "Rated kW"].map((x) => h("th", { scope: "col" }, x)))),
          h("tbody", {}, table.header.map((name, i) => h("tr", {}, h("th", { scope: "row" }, name), h("td", {}, table.rows[0][i] ?? ""), h("td", {}, (() => { const s = pick(Object.entries(ROLES), set.roles[i], upd((v) => { const was = q.names[job.circuit]; set.roles[i] = v; job.peers = null; job.circuit = Math.max(0, table.header.filter((_, j) => set.roles[j] === "power").indexOf(was)); })); s.setAttribute("aria-label", `Use ${name} as`); s.id = `role${i}`; return s; })()), h("td", {}, set.roles[i] === "power" ? (() => { const n = num(fine(set.capacity[name]), upd((v) => { set.capacity[name] = v; })); n.setAttribute("aria-label", `Rated kW of ${name}`); n.id = `cap${i}`; return n; })() : "")))))))),
      h("section", {}, h("h2", {}, stops.length ? "This cannot be compared yet" : "Is the data good enough?"), group("stop", "Fix first", "cross"), group("warn", "Worth knowing", "unknown"), group("note", "Gaps", "unknown"), group("cannot", "What we could not check", "unknown"), !q.flags.some((f) => f.level === "stop" || f.level === "warn") ? h("p", {}, "Nothing wrong found in the checks we can run.") : null,
        h("p", { class: "quiet" }, `The retest uses time, power, ratings, location and panel direction${set.roles.includes("global") && set.roles.includes("diffuse") ? ", and your two light columns" : ""}.${unused.length ? ` It does not use ${unused.join(", ")}. In our tests those made predictions at new sites worse.` : ""}`)),
      stops.length ? "" : chooser(q, power));
  }
  function chooser(q, power) {
    const { set } = job; job.circuit = Math.min(job.circuit, q.names.length - 1); job.peers ??= peersOf(job.circuit, q.names.length);
    const sug = suggest(q, job.circuit, job.peers), err = h("p", { role: "alert", class: "problem" });
    const at = (key, v) => h("input", { type: "datetime-local", value: job[key] ?? (v ? local(v, set.tz) : ""), onchange: (e) => { job[key] = e.target.value; }, min: local(q.t[0], set.tz), max: local(q.t.at(-1), set.tz), step: q.step });
    const from = at("from", sug?.from), clear = at("clear", sug?.clear);
    const nearest = (v) => { const i = Math.floor((parseTime(v, set.tz) - q.t[0]) / q.step); return q.t[i] ?? null; };
    return h("section", {}, h("h2", {}, "Which alert?"),
      h("div", { class: "fields" }, field("Circuit with the alert", pick(q.names.map((n, i) => [i, n]), job.circuit, (v) => { job.circuit = +v; job.peers = job.from = job.clear = null; paint(); })), field("Alert started", from, sug ? "Suggested: first 15 minutes at least 10% low." : "No lasting loss was found on this circuit."), field("Seemed to clear", clear, "Leave blank only if it is still low at the end of the file.")),
      h("fieldset", { class: "peers" }, h("legend", {}, "Compare with"), q.names.map((n, i) => (i === job.circuit ? null : h("label", {}, h("input", { type: "checkbox", checked: job.peers.includes(i), onchange: (e) => { job.peers = e.target.checked ? [...job.peers, i].sort((a, b) => a - b) : job.peers.filter((x) => x !== i); paint(); } }), n)))), err,
      h("button", { class: "btn primary", onclick: async () => {
        const f = nearest(from.value), c = nearest(clear.value);
        if (job.peers.length < 3) { err.textContent = "Choose at least three neighbors."; return; }
        if (f === null) { err.textContent = "Say when the alert started, inside the file’s dates."; from.focus(); return; }
        if (clear.value && c === null) { err.textContent = "The clearing time is outside the file’s dates."; clear.focus(); return; }
        if (c !== null && c <= f) { err.textContent = "The clearing time must come after the start."; clear.focus(); return; }
        let model; try { model = await loadModel(); } catch (e) { err.textContent = e.message; return; }
        const [d, s] = toCase(q, set, job.circuit, job.peers, f, c, model);
        d.sha = job.sha; d.anon = `upload-${job.sha.slice(0, 8)}`; d.settings = { ...set, capacity: { ...set.capacity }, circuit: q.names[job.circuit], neighbors: job.peers.map((p) => q.names[p]), alert: f, cleared: c };
        const made = finish(d, s); if (s.ongoing) { made.revealed = true; made.shown = made.end; made.cur = made.end; made.locked[made.method] = new Date().toISOString(); }
        setUserCase(made); location.hash = s.ongoing ? "#/case/yours/record" : "#/case/yours";
      } }, "Open this case", icon("next")));
  }
  root.append(h("h1", {}, "Check your own file"), h("p", { class: "state" }, "Bring power readings from circuits that sit side by side. The file is read in this browser tab and never sent anywhere. Closing the tab removes it."), drop, msg,
    h("div", { class: "row" }, h("button", { class: "btn", onclick: () => sample("example.csv") }, "Try the example"), h("button", { class: "btn", onclick: () => sample("flawed.csv") }, "Try the broken example"),
      h("a", { class: "btn", href: "data/samples/template.csv", download: "cloudprobe-template.csv" }, icon("down"), "Template")), work);
  paint(); return root;
}
