// The three v6 engines, their data and the frozen Model B. Loaded on demand, so a missing file breaks one page and not the whole app. Tests may swap an entry.
import { get, loadModel } from "../cases.js";
export const ENGINES = { detect: () => import("./lib/detect.js"), visibility: () => import("./lib/visibility.js"), recover: () => import("./lib/recover.js"), spec: () => get("data/v6/detector.json"), table: () => get("data/v6/visibility.json"), model: loadModel };
export async function engines() {
  const names = Object.keys(ENGINES), got = await Promise.all(names.map((n) => ENGINES[n]().catch((e) => { throw new Error(`The v6 ${n} file did not load (${e.message})`); })));
  return Object.fromEntries(names.map((n, i) => [n, got[i]]));
}
