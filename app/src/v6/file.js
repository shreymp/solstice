// Your own CSV, scanned in this tab. Nothing is sent anywhere.
import { announce, h, icon } from "../dom.js";
import { parse } from "../lib/csv.js";
import { keep, forget, make } from "./data.js";
import { engines } from "./engines.js";
import { bar } from "./parts.js";
import { check, COLUMNS, daysOf, ratings, rolesOf, toRecording } from "./upload.js";
const SAMPLE = { unit: "kW", tz: "America/Los_Angeles", lat: 38.9963, lon: -122.1341, tilt: 25, azimuth: 180, rated: "37.2", circuit: 4 }, many = (n) => n.toLocaleString("en-US");
export const hex = async (text) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)))].map((b) => b.toString(16).padStart(2, "0")).join("");

export function filePage() {
  const msg = h("p", { class: "problem", role: "alert" }), work = h("div"); let job = null, turn = 0;
  const input = h("input", { type: "file", accept: ".csv,.txt,text/csv", id: "v6csv", class: "visually-hidden", onchange: (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) return open(f.name, () => { if (f.size > 40e6) throw new Error("it is over 40 MB, so cut it to the weeks around the loss"); return f.text(); }); } });   // emptied, so the same file can be picked again
  const sample = (n) => open(n, async () => { const r = await fetch(`data/v6_1/samples/${n}`); if (!r.ok) throw new Error("not found"); return r.text(); }, SAMPLE);
  /** Starts a new piece of work. The function it returns says whether that work is still wanted: no newer file, not cleared, page still open. */
  const begin = () => { const mine = ++turn; return () => mine === turn && root.isConnected; };
  function clear() { begin(); job = null; forget("yours"); msg.textContent = ""; work.replaceChildren(); }
  async function open(name, read, preset = {}) {
    clear(); const wanted = begin(); let text; try { text = await read(); } catch (e) { if (wanted()) msg.textContent = `${name} could not be read (${e.message}).`; return; }
    if (!wanted()) return; const table = parse(text);
    if (table.header.length < 2 || table.rows.length < 2) { msg.textContent = `${name} does not look like a table with a header row. Use one time column and one power column per circuit.`; return; }
    job = { text, name, table, roles: rolesOf(table.header), dates: "", rated: "", circuit: 0, start: null, unit: "", tz: Intl.DateTimeFormat().resolvedOptions().timeZone, lat: "", lon: "", tilt: 20, azimuth: 180, ...preset }; show(); announce(`${name} opened. ${table.rows.length} rows.`);
  }
  const field = (name, id, el, note) => { el.setAttribute("id", id); return h("div", { class: "field" }, h("label", { for: id }, name), el, typeof note === "string" ? h("small", {}, note) : note); };
  const names = () => job.table.header.filter((_, i) => job.roles[i] === "power");
  function settings() {
    const n = (x) => (String(x).trim() === "" ? NaN : Number(x));
    return { roles: [...job.roles], unit: job.unit, tz: job.tz.trim(), dates: job.dates || null, lat: n(job.lat), lon: n(job.lon), tilt: n(job.tilt), azimuth: n(job.azimuth), capacity: ratings(job.rated, names()) };
  }
  /** Draws the page for one file, once. A change then updates the parts that depend on it and replaces nothing a visitor may be on, so Tab, an open list or a click right after an edit still work. */
  function show() {
    const { header, rows } = job.table, found = h("p"), unitNote = h("small"), readAs = h("p"), title = h("h2"), problems = h("div"), choices = h("div"), later = h("small"), err = h("p", { class: "problem", role: "alert" }); let picks = "";
    const box = (k, type = "text") => h("input", { type, value: String(job[k]), step: type === "number" ? "any" : null, onchange: (e) => { job[k] = e.target.value; update(true); } });
    const pick = (k, opts) => h("select", { onchange: (e) => { job[k] = e.target.value; update(true); } }, opts.map(([a, b]) => h("option", { value: a, selected: String(a) === String(job[k]) }, b)));
    const rated = box("rated"), dates = field("Dates start with the", "v6dates", pick("dates", [["", "Choose"], ["mdy", "Month"], ["dmy", "Day"]])), scan = h("button", { class: "btn primary", onclick: go }, "Scan this circuit");
    /** A column changes its use. The chosen circuit and each circuit's own rating stay with their columns. */
    function assign(i, role) {
      const was = names(), old = ratings(job.rated, was), each = new Set(Object.values(old)).size > 1; job.roles[i] = role; const now = names();
      job.circuit = Math.max(0, now.indexOf(was[+job.circuit])); if (each) rated.value = job.rated = now.map((x) => old[x] || "?").join(", "); update(true);
    }
    function update(say) {
      const set = settings(), key = JSON.stringify(set); if (job.key !== key) { try { job.res = check(job.table, set); } catch (e) { job.res = { q: { names: [] }, stops: [`The file could not be read (${e.message}).`], notes: [] }; } Object.assign(job, { key, set, days: job.res.stops.length ? [] : daysOf(job.res.q, set.tz) }); }
      const { q, stops, notes } = job.res, { days } = job, when = (t) => new Intl.DateTimeFormat("en-US", { timeZone: set.tz, dateStyle: "medium", timeStyle: "short" }).format(t * 1000);
      job.start = days.find((d) => String(d.t) === String(job.start))?.t ?? days[Math.max(0, days.length - 7)]?.t ?? null; const more = days.length ? Math.max(0, Math.floor((q.t.at(-1) + q.step - job.start) / 86400) - 7) : 0;
      found.textContent = `${many(rows.length)} rows. Power columns: ${q.names?.length ? q.names.join(", ") : "none found"}.`; unitNote.textContent = `One number for all, or ${names().length} numbers with commas`; dates.hidden = !(q.askDates || job.dates);
      readAs.textContent = stops.length ? "" : `Read as ${when(q.t[0])} to ${when(q.t.at(-1))}, one row every ${q.step === 60 ? "minute" : `${q.step / 60} minutes`}.`; title.textContent = stops.length ? "Fix this first" : "Ready to scan"; err.textContent = "";
      problems.replaceChildren(...[stops.length ? h("ul", { class: "flags stop" }, stops.map((t) => h("li", {}, icon("cross"), h("span", {}, t)))) : null, notes.length ? h("div", {}, h("h3", {}, "Worth knowing"), h("ul", { class: "plain" }, notes.map((t) => h("li", {}, t)))) : null, !stops.length && !days.length ? h("p", { class: "problem" }, "The file does not hold one day that can be shown. It needs a midnight and then readings after 6:00.") : null].filter(Boolean));
      const now = JSON.stringify([days, q.names]); if (now !== picks) { picks = now; choices.replaceChildren(...(days.length ? [h("div", { class: "fields" }, field("Circuit to watch", "v6circuit", pick("circuit", q.names.map((x, i) => [i, x]))), field("First day to show", "v6start", pick("start", days.map((d) => [d.t, d.name])), later))] : [])); }
      later.textContent = `Up to seven days are scanned. Earlier days fill the detector's first readings and set the brightness scale. ${more ? `${more} later day${more === 1 ? " is" : "s are"} in the file` : "No later days are in the file"}. A retest needs up to 14 of them, and they stay hidden until then.`;
      scan.hidden = !days.length; if (say) announce(stops.length ? `${stops.length} thing${stops.length === 1 ? "" : "s"} to fix.` : "Ready to scan.");
    }
    async function go() {   // everything the scan uses is taken here, before the first wait: a later change cannot reach it
      const wanted = begin(), { res: { q }, set, circuit, start, name, text } = job; scan.disabled = true; err.textContent = "";
      try { const E = await engines(), c = toRecording(q, set, +circuit, +start, name, await hex(text)); if (!wanted()) return; keep(make(c, E)); location.hash = "#/v6/case/yours"; } catch (e) { if (wanted()) { err.textContent = `The scan could not start: ${e.message}.`; scan.disabled = false; } }
    }
    work.replaceChildren(h("section", { class: "band" }, h("h2", {}, job.name), found,
      h("div", { class: "fields" }, field("Power unit", "v6unit", pick("unit", [["", "Choose"], ["kW", "Kilowatts (kW)"], ["W", "Watts (W)"], ["MW", "Megawatts (MW)"]])), field("Time zone", "v6tz", box("tz"), "For example America/Chicago"), dates, field("Rated power, kW", "v6rated", rated, unitNote), field("Latitude", "v6lat", box("lat", "number")), field("Longitude", "v6lon", box("lon", "number"), "West is negative"), field("Panel tilt, degrees", "v6tilt", box("tilt", "number")), field("Panels face, degrees", "v6azimuth", box("azimuth", "number"), "180 is south"))),
      h("section", { class: "band" }, h("h2", {}, "Columns"), h("p", {}, "We guessed what each column holds. Change any that are wrong."), h("div", { class: "tablewrap", tabindex: 0, role: "region", "aria-label": "Columns and first rows" }, h("table", { class: "v6cols" }, h("caption", {}, "The first three rows, as read"), h("thead", {}, h("tr", {}, ["Column", "Use as", "Row 1", "Row 2", "Row 3"].map((x) => h("th", { scope: "col" }, x)))),
        h("tbody", {}, header.map((x, i) => h("tr", {}, h("th", { scope: "row" }, x || `Column ${i + 1}`), h("td", {}, h("select", { id: `v6role${i}`, "aria-label": `Use ${x || `column ${i + 1}`} as`, onchange: (e) => assign(i, e.target.value) }, Object.entries(COLUMNS).map(([r, t]) => h("option", { value: r, selected: r === job.roles[i] }, t)))), [0, 1, 2].map((r) => h("td", {}, rows[r]?.[i]?.trim() || "blank"))))))), readAs),
      h("section", { class: "band" }, title, problems, choices, err, h("div", { class: "acts" }, scan, h("button", { class: "btn", onclick: () => { clear(); announce("Cleared. Nothing from the file is left."); } }, icon("cross"), "Clear the file"))));
    update();
  }
  const root = h("div", { class: "v5 v6" }, bar("file"), h("div", { class: "page" }, h("h1", {}, "Scan your own readings"), h("p", { class: "state" }, "Bring power from at least four circuits that sit side by side. The file is read in this tab and never sent anywhere. Closing the tab removes it."),
    h("div", { class: "drop" }, input, h("label", { for: "v6csv", class: "btn primary" }, icon("up"), "Choose a CSV file"), h("p", { class: "quiet" }, "One time column, then one power column per circuit. Readings every one or five minutes.")), h("div", { class: "acts" }, h("button", { class: "btn", onclick: () => sample("sample.csv") }, "Try a sample"), h("button", { class: "btn", onclick: () => sample("flawed.csv") }, "Try a broken sample")), msg, work,
    h("section", { class: "band" }, h("h2", {}, "Before you share a result"), h("p", {}, "After a scan you can save it. “Export for replay” is exact, so it holds the file name, your site’s location, the ratings and the circuit names. Anyone you give it to can read them."), h("p", {}, "“Export for sharing” is redacted. It leaves those out, and the dates and settings too. It cannot be replayed."))));
  return root;
}
