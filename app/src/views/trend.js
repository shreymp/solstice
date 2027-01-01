// Is a circuit slowly losing output against its neighbors? Recorded circuits, or your own daily energy file, read in this tab.
import { announce, h, icon, s } from "../dom.js";
import { get } from "../cases.js";
import { median } from "../lib/expected.js";
import { parse } from "../lib/csv.js";
import { analyze, fromTable, unusual } from "../lib/trend.js";
import { facts } from "../v6/parts.js";
const ok = Number.isFinite, VERDICT = { none: "No clear decline", plan: "Plan a review", sooner: "Review sooner", short: "Too little data for a trend" }, year = (x) => `${x > 0 ? "+" : x < 0 ? "−" : ""}${Math.abs(x).toFixed(1)}% a year`, pc = (a, b) => `${Math.round((100 * a) / b)}%`;

/** Monthly output, the fitted line, the band ahead, and a mark at each sudden step. */
function chart(a, name) {
  const mid = median(a.months.map((m) => m.v)), vals = a.months.map((m) => m.v / mid), next = (a.trend?.next ?? []).map((b) => ({ v: b.v / mid, lo: b.lo / mid, hi: b.hi / mid })), n = vals.length + next.length, W = innerWidth < 700 ? 360 : 860, H = 300, L = 46, B = 28;
  const all = [...vals, ...next.flatMap((b) => [b.lo, b.hi])].filter(ok), lo = Math.min(0.95, ...all.filter((v) => v > 0.6)) - 0.02, hi = Math.min(1.4, Math.max(1.05, ...all)) + 0.02, X = (i) => L + ((W - L - 10) * i) / Math.max(1, n - 1), Y = (v) => 14 + ((H - B - 14) * (hi - Math.min(hi, Math.max(lo, v)))) / (hi - lo), path = (p) => p.map(([i, v], j) => `${j ? "L" : "M"}${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join("");
  const g = s("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, style: "max-width:100%;height:auto", role: "img", "aria-label": `Monthly output of ${name} against its neighbors, ${a.months[0].name} to ${a.months.at(-1).name}${next.length ? ", with 12 months ahead" : ""}. The facts below say the same in words.` });
  const put = (tag, at, ...kids) => g.append(s(tag, at, ...kids)), text = (x, y, t, anchor) => put("text", { x, y, "font-size": 13, fill: "var(--soft)", "text-anchor": anchor }, t);
  const gap = hi - lo > 0.3 ? 0.1 : 0.05; for (let v = Math.ceil(lo / gap) * gap; v <= hi; v += gap) { put("line", { x1: L, x2: W - 10, y1: Y(v), y2: Y(v), stroke: "var(--rule)" }); text(L - 6, Y(v) + 4, `${Math.round(v * 100)}%`, "end"); }
  a.months.forEach((m, i) => { if (m.name.endsWith("-01")) text(X(i), H - 6, m.name.slice(0, 4), "middle"); });
  a.jumps.forEach((j) => put("line", { x1: X(j.i - 0.5), x2: X(j.i - 0.5), y1: 14, y2: H - B, stroke: "var(--ink)", "stroke-dasharray": "3 4" }));
  if (next.length) { const at = (k) => next.map((b, i) => [vals.length + i, b[k]]); put("path", { d: `${path(at("hi"))}${path(at("lo").reverse()).replace("M", "L")}Z`, fill: "var(--sun-wash)" }); put("path", { d: path([...a.trend.line.map((v, i) => [a.from + i, v / mid]), ...at("v")]), fill: "none", stroke: "var(--peer)", "stroke-width": 2 }); }
  vals.forEach((v, i) => ok(v) && put("circle", { cx: X(i), cy: Y(v), r: W < 400 ? 2.5 : 3.5, fill: "var(--target)" })); return g;
}

export async function trend() {
  const [recorded, C] = await Promise.all([get("data/trend/circuits.json"), get("data/trend/check.json")]), F = C.forecast, msg = h("p", { class: "problem", role: "alert" }), out = h("div"), pick = h("select", { id: "tr-circuit", onchange: () => show(+pick.value) });
  let data = null, source = "", done = [], turn = 0;
  function use(d, from, first = 0) {
    data = d; source = from; done = d.circuits.map((c) => analyze(d.start, c.r, c.v)); pick.replaceChildren(...d.circuits.map((c, i) => h("option", { value: i, selected: i === first }, `${c.name}: ${VERDICT[done[i].verdict].toLowerCase()}`))); show(first);
  }
  function show(i) {
    const a = done[i], c = data.circuits[i], t = a.trend, u = t && unusual(t.slope, done.filter((_, j) => j !== i).map((x) => x.trend?.slope)), mid = median(a.months.map((m) => m.v)), end = t?.next.at(-1), last = a.jumps.at(-1);
    out.replaceChildren(h("section", { class: "band" }, h("h2", { role: "status" }, VERDICT[a.verdict]), a.why.map((w) => h("p", {}, w))),
      h("section", { class: "band" }, h("h2", {}, `${c.name} against its neighbors`), chart(a, c.name), h("p", { class: "quiet" }, "Dots: each month, 100% is this circuit’s usual level. Blue: the trend. Yellow: the range expected for the next 12 months. Dashed: a sudden step. The trend starts after the last one."),
        facts([["Trend", t ? `${year(t.slope)}. Month-to-month scatter alone allows ${year(t.lo)} to ${year(t.hi)}` : "Not enough months"], ["In 12 months", end ? `${Math.round((100 * end.v) / mid)}% of its usual level, likely ${((100 * end.lo) / mid).toFixed(1)}% to ${((100 * end.hi) / mid).toFixed(1)}%, if nothing breaks` : null],
          ["Beside the others", u ? `${u.odd ? "Falling unusually fast" : "Not falling unusually fast"}. The middle circuit is at ${year(u.mid)}` : "Too few circuits with a trend"], ["Low spells", `${a.faults.recent} in the last 12 months${a.faults.usual === null ? "" : `, ${a.faults.usual.toFixed(1)} a year before`}. A spell is at least a day 10% under the 90 days before`],
          ["Last sudden step", last ? `${last.by < 0 ? "Down" : "Up"} ${Math.round(100 * Math.abs(last.by))}% around ${a.months[last.i].name}` : "None found"], ["Voltage", c.v ? (a.volts ? `${year(a.volts.slope)} against the other circuits${a.volts.hi < 0 && t.hi < 0 ? ". It falls with the output, so resistance or lost cells are worth checking" : ""}` : "Not enough months") : null], ["Source", source]])));
  }
  const site = () => use(recorded, "PVDAQ 2107, Arbuckle, California (CC BY 4.0), 24 circuits, 2017 to 2023", 1);
  const input = h("input", { type: "file", accept: ".csv,.txt,text/csv", id: "tr-file", class: "visually-hidden", onchange: async (e) => {
    const f = e.target.files[0], mine = ++turn; e.target.value = ""; if (!f) return; msg.textContent = "";
    try { if (f.size > 20e6) throw new Error("It is over 20 MB."); const text = await f.text(); if (mine !== turn) return; use(fromTable(parse(text)), f.name); announce(`${f.name} opened.`); } catch (x) { if (mine === turn) msg.textContent = `${f.name} was not used. ${x.message}`; }
  } });
  site();
  return h("div", { class: "page" }, h("h1", {}, "Is a circuit slowly fading?"), h("p", { class: "state" }, "Experimental. This follows each circuit against its neighbors over months and says when a review is worth planning. It does not predict a failure date."),
    h("div", { class: "drop" }, input, h("label", { for: "tr-file", class: "btn primary" }, icon("up"), "Choose daily energy (CSV)"), h("p", { class: "quiet" }, "First column a date like 2024-06-30, then one column per circuit, at least four. A year or more. It stays in this tab.")),
    h("div", { class: "fields" }, h("div", { class: "field" }, h("label", { for: "tr-circuit" }, "Circuit"), pick)), h("div", { class: "acts" }, h("button", { class: "btn", onclick: () => { turn++; msg.textContent = ""; site(); } }, "Use the recorded site")), msg, out,
    h("section", { class: "band" }, h("h2", {}, "How far to trust it"), h("ul", {},
      h("li", {}, `We hid the last year of ${F.circuits} recorded circuits and forecast it. The range held ${pc(F.inside, F.months)} of ${F.months} months. In ${F.sudden} of them output had jumped, which no trend can foresee. Of the other ${F.calm}, it held ${pc(F.calm_inside, F.calm)}.`),
      h("li", {}, `We added a known decline to ${C.added.circuits} recorded circuits. It caught ${C.added.two} at 2% a year and ${C.added.one} at 1% a year.`),
      h("li", {}, "All of that is one site. Nobody inspected these circuits for wear, so a real decline has never been confirmed here."), h("li", {}, "If every circuit ages together, this cannot see it. Dirt, growing shade or a replaced part can look like wear."))));
}
