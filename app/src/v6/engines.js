// The v6 engines and their data. Loaded on demand, so a missing file breaks one page and not the whole app. Tests may swap an entry.
import { get } from "../cases.js";
export const ENGINES = { detect: () => import("./lib/detect.js"), spec: () => get("data/v6_1/detector.json"), visibility: () => import("./lib/visibility.js"), recover: () => import("./lib/recover.js"), table: () => get("data/v6_1/visibility.json") };
const NEEDED = ["detect", "spec"];   // a scan needs these two. Any other file that fails throws where it is first used
export async function engines() {
  const names = Object.keys(ENGINES), got = await Promise.allSettled(names.map((n) => ENGINES[n]())), E = {};
  names.forEach((n, i) => { if (got[i].status === "fulfilled") { E[n] = got[i].value; return; } const e = new Error(`The v6 ${n} file did not load (${got[i].reason.message})`); if (NEEDED.includes(n)) throw e; Object.defineProperty(E, n, { get() { throw e; } }); });
  return E;
}
