// Your own CSV, scanned in this tab. Nothing is sent anywhere.
import { announce, h, icon } from "../dom.js";
import { dateOrder, guessRole, parse } from "../lib/csv.js";
import { keep, forget, make } from "./data.js";
import { engines } from "./engines.js";
import { bar } from "./parts.js";
import { check, daysOf, toRecording } from "./upload.js";
const SAMPLE = { unit: "kW", tz: "America/Los_Angeles", lat: 38.9963, lon: -122.1341, tilt: 25, azimuth: 180, rated: "37.2", circuit: 4 };
export const hex = async (text) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)))].map((b) => b.toString(16).padStart(2, "0")).join("");

export function filePage() {
  const msg = h("p", { class: "problem", role: "alert" }), work = h("div"), input = h("input", { type: "file", accept: ".csv,.txt,text/csv", id: "v6csv", class: "visually-hidden", onchange: async (e) => { const f = e.target.files[0]; if (f) take(await f.text(), f.name); } }); let job = null;
  const sample = async (n) => { try { const r = await fetch(`data/v6/samples/${n}`); if (!r.ok) throw new Error("not found"); take(await r.text(), n, SAMPLE); } catch (e) { msg.textContent = `The sample did not load (${e.message}).`; } };
  function take(text, name, preset = {}) {
    forget("yours"); msg.textContent = ""; work.replaceChildren(); const table = parse(text);
    if (table.header.length < 2 || table.rows.length < 2) { msg.textContent = `${name} does not look like a table with a header row. Use one time column and one power column per circuit.`; return; }
    job = { text, name, table, roles: table.header.map(guessRole), dates: "", rated: "", circuit: 0, start: null, unit: "", tz: Intl.DateTimeFormat().resolvedOptions().timeZone, lat: "", lon: "", tilt: 20, azimuth: 180, ...preset }; paint(); announce(`${name} opened. ${table.rows.length} rows.`);
  }
  const field = (name, id, el, note) => { el.setAttribute("id", id); return h("div", { class: "field" }, h("label", { for: id }, name), el, note ? h("small", {}, note) : null); };
  const box = (k, type = "text") => h("input", { type, value: String(job[k]), step: type === "number" ? "any" : null, onchange: (e) => { job[k] = e.target.value; paint(`v6${k}`); } });
  const pick = (k, opts) => h("select", { onchange: (e) => { job[k] = e.target.value; paint(`v6${k}`); } }, opts.map(([a, b]) => h("option", { value: a, selected: String(a) === String(job[k]) }, b)));
  function settings() {
    const names = job.table.header.filter((_, i) => job.roles[i] === "power"), r = String(job.rated).split(/[,;\s]+/).filter(Boolean).map(Number), n = (x) => (String(x).trim() === "" ? NaN : Number(x));
    return { roles: job.roles, unit: job.unit, tz: job.tz, dates: job.dates || null, lat: n(job.lat), lon: n(job.lon), tilt: n(job.tilt), azimuth: n(job.azimuth), capacity: Object.fromEntries(names.map((x, i) => [x, r.length === 1 ? r[0] : r[i]])) };
  }
  function paint(focus) {
    const set = settings(); let res; try { res = check(job.text, set); } catch (e) { res = { q: { names: [] }, stops: [`The file could not be read (${e.message}).`], notes: [] }; }
    const { q, stops, notes } = res, ti = job.roles.indexOf("time"), two = ti >= 0 && !dateOrder(job.table.rows.map((r) => r[ti])), days = stops.length ? [] : daysOf(q, set.tz), err = h("p", { class: "problem", role: "alert" });
    job.start = days.find((d) => String(d.t) === String(job.start))?.t ?? days[Math.min(days.length - 1, Math.max(0, days.length - 7))]?.t ?? null;
    const go = async () => { try { const E = await engines(); keep(make(toRecording(q, set, +job.circuit, +job.start, job.name, await hex(job.text)), E)); location.hash = "#/v6/case/yours"; } catch (e) { err.textContent = `The scan could not start: ${e.message}.`; } };
    work.replaceChildren(h("section", { class: "band" }, h("h2", {}, job.name), h("p", {}, `${job.table.rows.length.toLocaleString("en-US")} rows. Power columns: ${q.names?.length ? q.names.join(", ") : "none found"}.`),
      h("div", { class: "fields" }, field("Power unit", "v6unit", pick("unit", [["", "Choose"], ["kW", "Kilowatts (kW)"], ["W", "Watts (W)"], ["MW", "Megawatts (MW)"]])), field("Time zone", "v6tz", box("tz"), "For example America/Chicago"), two ? field("Dates start with the", "v6dates", pick("dates", [["", "Choose"], ["mdy", "Month"], ["dmy", "Day"]])) : null, field("Rated power, kW", "v6rated", box("rated"), "One number, or one per circuit with commas"), field("Latitude", "v6lat", box("lat", "number")), field("Longitude", "v6lon", box("lon", "number"), "West is negative"), field("Panel tilt, degrees", "v6tilt", box("tilt", "number")), field("Panels face, degrees", "v6azimuth", box("azimuth", "number"), "180 is south"))),
      h("section", { class: "band" }, h("h2", {}, stops.length ? "Fix this first" : "Ready to scan"), stops.length ? h("ul", { class: "flags stop" }, stops.map((t) => h("li", {}, icon("cross"), h("span", {}, t)))) : null, notes.length ? h("div", {}, h("h3", {}, "Worth knowing"), h("ul", { class: "plain" }, notes.map((t) => h("li", {}, t)))) : null,
        stops.length ? null : days.length ? h("div", { class: "fields" }, field("Circuit to watch", "v6circuit", pick("circuit", q.names.map((x, i) => [i, x]))), field("First day to show", "v6start", pick("start", days.map((d) => [d.t, d.name])), "Seven days are shown. Earlier days fill the detector's first readings and set the brightness scale.")) : h("p", { class: "problem" }, "The file does not hold one whole day."), err,
        h("div", { class: "acts" }, !stops.length && days.length ? h("button", { class: "btn primary", onclick: go }, "Scan this circuit") : null, h("button", { class: "btn", onclick: () => { job = null; forget("yours"); work.replaceChildren(); announce("Cleared. Nothing from the file is left."); } }, icon("cross"), "Clear the file"))));
    if (focus) document.getElementById(focus)?.focus?.();
  }
  return h("div", { class: "v5 v6" }, bar("file"), h("div", { class: "page" }, h("h1", {}, "Scan your own readings"), h("p", { class: "state" }, "Bring power from at least four circuits that sit side by side. The file is read in this tab and never sent anywhere. Closing the tab removes it."),
    h("div", { class: "drop" }, input, h("label", { for: "v6csv", class: "btn primary" }, icon("up"), "Choose a CSV file"), h("p", { class: "quiet" }, "One time column, then one power column per circuit. Readings every one or five minutes.")), h("div", { class: "acts" }, h("button", { class: "btn", onclick: () => sample("sample.csv") }, "Try a sample"), h("button", { class: "btn", onclick: () => sample("flawed.csv") }, "Try a broken sample")), msg, work));
}
