// Your own thermal photo, checked in this tab. Nothing is sent anywhere.
import { announce, h, icon } from "../dom.js";
import { get } from "../cases.js";
import { combine, electricalOf, inspect, NAMES } from "../lib/thermal.js";
import { has, openCase } from "../v6/data.js";
const SIDE = 640, STATE = { normal: "Normal", abnormal: "Abnormal", uncertain: "Uncertain" }, pc = (x) => `${Math.round(100 * x)}%`;

/** The visitor's own scan, only once they have answered there: that page hides its result until then. */
async function fromScan() {
  if (!has("yours")) return null;
  const v = await openCase("yours"); if (!v.state.done) return null;
  const k = v.view[v.state.cur]; return { value: electricalOf(v.seen(k)), text: `Filled in from your scan of ${v.c.unit}, at ${v.when(v.s.t[k])}. Use it only if the photo shows the same circuit at about the same time.` };
}

export async function thermal() {
  const [model, T] = await Promise.all([get("data/thermal/model.json"), get("data/thermal/check.json")]), scan = await fromScan().catch(() => null);
  const msg = h("p", { class: "problem", role: "alert" }), work = h("div"), canvas = h("canvas", { role: "img", style: "max-width:100%;height:auto;display:block" }), found = h("div"), advice = h("div", { role: "status" });
  let photo = null, turn = 0, result = null;
  const number = (id, value) => h("input", { id, type: "number", min: "1", max: "30", step: "1", value: String(value), onchange: run }), across = number("th-across", ""), down = number("th-down", "");
  const dark = h("input", { id: "th-dark", type: "checkbox", style: "width:1.5rem;height:1.5rem;justify-self:start", onchange: run }), electrical = h("select", { id: "th-electrical", onchange: say }, Object.entries(STATE).map(([k, t]) => h("option", { value: k, selected: k === (scan?.value ?? "uncertain") }, t)));
  const field = (name, el, note) => h("div", { class: "field" }, h("label", { for: el.getAttribute("id") }, name), el, note ? h("small", {}, note) : null);

  async function open(name, read, grid = ["", ""]) {
    const mine = ++turn; msg.textContent = ""; photo = null; work.hidden = true;
    let bitmap; try { bitmap = await createImageBitmap(await read()); } catch { if (mine === turn) msg.textContent = `${name} could not be opened as a picture. Use a JPG or PNG under 25 MB.`; return; }
    if (mine !== turn) return;
    const f = Math.min(1, SIDE / Math.max(bitmap.width, bitmap.height)); canvas.width = Math.max(1, Math.round(bitmap.width * f)); canvas.height = Math.max(1, Math.round(bitmap.height * f));
    const g = canvas.getContext("2d", { willReadFrequently: true }); g.drawImage(bitmap, 0, 0, canvas.width, canvas.height); bitmap.close();
    photo = { name, data: g.getImageData(0, 0, canvas.width, canvas.height) }; [across.value, down.value] = grid.map(String); dark.checked = false; work.hidden = false; run();
  }
  function run() {
    if (!photo) return; const [a, d] = [across, down].map((x) => Number(x.value)), { data, width: w, height: hi } = photo.data, g = canvas.getContext("2d"); g.putImageData(photo.data, 0, 0); result = null; msg.textContent = "";
    if (!across.value || !down.value) { advice.replaceChildren(h("h2", {}, "How many modules does the photo show?"), h("p", {}, "Fill in modules across and down. Each one is then checked on its own.")); found.replaceChildren(); return; }
    if (![a, d].every((x) => Number.isInteger(x) && x >= 1 && x <= 30) || w / a < 8 || hi / d < 8) { msg.textContent = "Modules across and down must be whole numbers from 1 to 30, and each module needs at least 8 pixels."; found.replaceChildren(); advice.replaceChildren(); return; }
    const gray = Float64Array.from({ length: w * hi }, (_, i) => { const v = 0.299 * data[4 * i] + 0.587 * data[4 * i + 1] + 0.114 * data[4 * i + 2]; return dark.checked ? 255 - v : v; });
    result = inspect(gray, w, hi, a, d, model); const bad = result.modules.filter((m) => m.kind !== "normal");
    const draw = ([x0, y0, x1, y1], color, wide) => { for (const [c, t] of [["#000", wide + 2], [color, wide]]) { g.strokeStyle = c; g.lineWidth = t; g.strokeRect(x0 + 2, y0 + 2, Math.max(1, x1 - x0 - 4), Math.max(1, y1 - y0 - 4)); } };
    bad.forEach((m, i) => { draw(m.box, "#ffd400", 2); m.hot.forEach((b) => draw(b, "#00e5ff", 2)); g.font = "bold 16px sans-serif"; g.fillStyle = "#000"; g.fillRect(m.box[0] + 3, m.box[1] + 3, 24, 20); g.fillStyle = "#ffd400"; g.fillText(String(i + 1), m.box[0] + 7, m.box[1] + 18); });
    canvas.setAttribute("aria-label", `${photo.name}, ${bad.length} of ${result.modules.length} modules marked. The list below describes each one.`);
    found.replaceChildren(...[h("h2", {}, !result.modules.length ? "This photo cannot be judged" : bad.length ? `${bad.length} of ${result.modules.length} modules to inspect` : "No thermal anomaly found"),
      !result.modules.length ? h("p", {}, "Almost everything in it has the same brightness.") : null, bad.length && result.state === "uncertain" ? h("p", {}, "These are weak marks, which good modules often get, so the photo counts as uncertain.") : null, bad.length ? h("ol", {}, bad.map((m) => h("li", {}, h("b", {}, `Row ${m.row}, column ${m.col}: `), `${NAMES[m.kind]}. `, m.score === null ? "Not the model’s finding. " : `Model score ${pc(m.score)}. `, m.strong ? "" : "Weak mark. ", m.hot.length ? `${m.hot.length} hot region${m.hot.length === 1 ? "" : "s"} outlined.` : "No separate hot region stands out."))) : null,
      bad.length ? h("p", { class: "quiet" }, "Yellow marks a module, blue marks a hot region inside it. The score ranks what the model sees. It is not a chance of failure.") : null].filter(Boolean));
    say();
  }
  function say() {
    if (!result) return; const text = combine(electrical.value, result.state);
    advice.replaceChildren(h("h2", {}, text), h("p", {}, `Electrical evidence: ${STATE[electrical.value].toLowerCase()}. Thermal evidence: ${result.state}.`));
  }
  const input = h("input", { type: "file", accept: "image/png,image/jpeg", id: "th-file", class: "visually-hidden", onchange: (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) open(f.name, async () => { if (f.size > 25e6) throw new Error("too large"); return f; }).then(() => photo && announce(`${f.name} checked.`)); } });
  work.hidden = true;
  work.append(h("section", { class: "band" }, h("div", { class: "fields" }, field("Modules across", across), field("Modules down", down), field("Electrical evidence", electrical, scan?.text ?? "Choose what the readings say. Finish a scan of your own file on the v6 page to fill this in."), h("div", { class: "field" }, h("label", { for: "th-dark" }, "Dark means hot"), dark))),
    h("section", { class: "band" }, advice), h("section", { class: "band" }, found, canvas));
  return h("div", { class: "page" }, h("h1", {}, "Check a thermal photo"), h("p", { class: "state" }, "Experimental. A small trained model marks modules that look abnormal, then the result is read together with the electrical evidence. The photo stays in this tab."),
    h("div", { class: "drop" }, input, h("label", { for: "th-file", class: "btn primary" }, icon("up"), "Choose a thermal photo"), h("p", { class: "quiet" }, "JPG or PNG, straight on and cropped to the panels. Then say how many modules it shows.")),
    h("div", { class: "acts" }, h("button", { class: "btn", onclick: () => open("Sample", async () => { const r = await fetch("data/thermal/sample.png"); if (!r.ok) throw new Error("not found"); return r.blob(); }, [4, 3]) }, "Try a sample")), msg, work,
    h("section", { class: "band" }, h("h2", {}, "How far to trust it"), h("ul", {},
      h("li", {}, `On ${T.photos.toLocaleString("en-US")} held-out photos of single modules, it flagged ${pc(T.anomaly_found)} of the abnormal ones and wrongly flagged ${pc(T.false_alarm)} of the normal ones. It named the right group in ${pc(T.accuracy)}. So expect about one false mark for every ${Math.round(1 / T.false_alarm)} good modules. Only a strong mark makes the whole photo count as abnormal: ${pc(T.strong_found)} of abnormal modules and ${(100 * T.strong_false).toFixed(1)}% of normal ones get one.`),
      h("li", {}, `Right group by kind: hotspot or cell ${pc(T.recall.cell)}, part of a module ${pc(T.recall.part)}, whole module ${pc(T.recall.whole)}, shade, dirt or cracking ${pc(T.recall.surface)}.`),
      h("li", {}, "Those photos were already cropped to one module. It has not been tested on whole-array photos like yours, and it will do worse there."),
      h("li", {}, "The combined suggestion is a fixed table. It has not been checked against sites with both kinds of evidence."),
      h("li", {}, "It reads brightness, not degrees. Rainbow color palettes, scale bars, sky and ground will mislead it."),
      h("li", {}, "The sample is a grid of 12 separate held-out photos, not one real array. Four are labeled abnormal: row 1 column 3 (cell), row 2 column 2 (part), row 3 column 2 (whole) and row 3 column 4 (surface). Compare them with what was marked.")), h("p", { class: "quiet" }, `Training photos: ${model.source}`)));
}
