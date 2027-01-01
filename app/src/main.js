import { h } from "./dom.js";
import { investigate } from "./views/investigate.js";
import { retest } from "./views/retest.js";
import { record } from "./views/record.js";
import { compare } from "./views/compare.js";
import { heat } from "./views/heat.js";
import { evidence } from "./views/evidence.js";
import { analyze } from "./views/analyze.js";
import { study } from "./views/study.js";
import { v5 } from "./v5/index.js";
import { present, presenting, renderBar } from "./views/present.js";

const main = document.getElementById("main"), nav = document.getElementById("nav"), menu = document.getElementById("menu");
const v6 = async (a, b) => (await import("./v6/index.js")).v6(a, b);   // loaded only when opened, so v6 cannot break the earlier pages
const later = (name) => async () => (await import(`./views/${name}.js`))[name]();      // the same for the two newest pages
const ROUTES = { thermal: later("thermal"), trend: later("trend"), compare, heat, evidence, analyze, present, study, v5, v6 };
const TITLES = { thermal: "Check a thermal photo (experimental)", trend: "Performance trend (experimental)", compare: "Compare sites", heat: "HeatTrace", evidence: "How we trained it", analyze: "Check your file", present: "Present", study: "Retest study (experimental)", v5: "Recovery watch, v5 (experimental)", v6: "Spot the defect, v6 (experimental)" };
let turn = 0, first = true;

async function route() {
  const mine = ++turn, [head = "", a, b] = location.hash.replace(/^#\/?/, "").split("/");
  menu.setAttribute("aria-expanded", "false");
  let view, tab = head;
  if (ROUTES[head]) view = () => ROUTES[head](a, b);
  else { tab = "case"; const id = head === "case" && a ? a : "md-shadow"; view = () => (b === "retest" ? retest(id) : b === "record" ? record(id) : investigate(id)); }
  for (const l of nav.children) { const on = l.getAttribute("href").split("/")[1] === tab; on ? l.setAttribute("aria-current", "page") : l.removeAttribute("aria-current"); }
  document.body.dataset.view = tab;
  let node;
  try { node = await view(); } catch (e) {
    console.error(e);
    node = h("div", { class: "page" }, h("h1", {}, "That did not open."), h("p", {}, `${e.message}. If you opened the page as a file, start it with “python3 serve.py” instead.`), h("p", {}, h("a", { class: "btn", href: "#/" }, "Back to the first case")));
  }
  if (mine !== turn || !node) return;
  main.replaceChildren(node);
  document.title = `${TITLES[tab] ?? main.querySelector("h1")?.textContent ?? "Case"} | CloudProbe`;
  if (!first) { window.scrollTo({ top: 0, behavior: "instant" }); if (!presenting()) main.focus({ preventScroll: true }); }
  first = false; renderBar();
}
menu.addEventListener("click", () => menu.setAttribute("aria-expanded", String(menu.getAttribute("aria-expanded") !== "true")));
document.querySelector(".skip").addEventListener("click", (e) => { e.preventDefault(); main.focus(); });
addEventListener("hashchange", route);
route();
