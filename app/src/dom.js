// Small DOM helpers. Text always goes in as text nodes, never as HTML.
const NS = "http://www.w3.org/2000/svg";
function fill(el, attrs, kids) {
  for (const [k, v] of Object.entries(attrs ?? {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.setAttribute("class", v);
    else if (k in el && typeof v !== "string" && !(el instanceof SVGElement)) el[k] = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...kids.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false));
  return el;
}
export const h = (tag, attrs, ...kids) => fill(document.createElement(tag), attrs, kids);
export const s = (tag, attrs, ...kids) => fill(document.createElementNS(NS, tag), attrs, kids);
/** One stroke icon set, 20 px grid, 1.6 px line. */
const PATHS = {
  play: "M6 4l10 6-10 6z", pause: "M7 4v12M13 4v12", back: "M12 4l-6 6 6 6", next: "M8 4l6 6-6 6", restart: "M5 5v4h4M5.5 9a5.5 5.5 0 1 1-.6 3.5",
  check: "M4 10.5l4 4 8-9", cross: "M5 5l10 10M15 5L5 15", unknown: "M7.4 7.6a2.7 2.7 0 1 1 3.7 2.6c-.8.4-1.1.9-1.1 1.8M10 15v.2", lock: "M5 9h10v7H5zM7 9V7a3 3 0 0 1 6 0v2",
  down: "M10 3v10M6 9.5l4 4 4-4M4 17h12", print: "M6 8V3h8v5M6 14H4V8h12v6h-2M6 12h8v5H6z", up: "M10 17V7M6 10.5l4-4 4 4M4 3h12", sun: "M10 6.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7zM10 2v2M10 16v2M2 10h2M16 10h2M4.3 4.3l1.5 1.5M14.2 14.2l1.5 1.5M4.3 15.7l1.5-1.5M14.2 5.8l1.5-1.5",
};
export const icon = (name) => s("svg", { class: "icon", viewBox: "0 0 20 20", width: 20, height: 20, "aria-hidden": "true", focusable: "false" }, s("path", { d: PATHS[name] }));
export const announce = (text) => { document.getElementById("live").textContent = text; };
