// Routes under #/v5: the watch, the queue and the study.
import { DEMO } from "./data.js";
import { demo } from "./demo.js";
import { queue } from "./queue.js";
import { results } from "./results.js";
export const v5 = (a, b) => { if (a === "queue") return queue(); if (a === "results") return results(); const known = a === "case" && (DEMO.some((d) => d.key === b) || /^queue-\d+$/.test(b ?? "")); return demo(known ? b : "march"); };
