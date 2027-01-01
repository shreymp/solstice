// What the readings say for and against each explanation, from the last few readings up to the cursor. Facts only. The ranking is the detector's.
const ok = (x) => x !== null && Number.isFinite(x), med = (a) => { const b = a.filter(ok).sort((p, q) => p - q), h = b.length >> 1; return b.length ? (b.length % 2 ? b[h] : (b[h - 1] + b[h]) / 2) : null; };
const pct = (x) => `${Math.round(100 * x)}%`;
/** Medians of this device over its reference: three 5-minute readings, or one minute of fast ones, ending at reading k. null = not measured or no reading. */
export function facts(s, k) {
  const n = s.step >= 300 ? 3 : Math.round(60 / s.step), a = Math.max(0, k - n + 1), ix = Array.from({ length: k - a + 1 }, (_, i) => a + i), over = (x, r, least) => (x && r ? med(ix.map((i) => (ok(x[i]) && ok(r[i]) && r[i] >= least ? x[i] / r[i] : null))) : null);
  const day = Math.round(86400 / s.step), bright = [], dim = [];      // the same day so far, split by how hard the neighbours work
  for (let i = Math.max(0, k - day + 1); i <= k; i++) if (ok(s.y[i]) && ok(s.ref[i]) && s.ref[i] >= 0.1) (s.ref[i] >= 0.5 ? bright : dim).push(s.y[i] / s.ref[i]);
  return { minutes: Math.round(((k - a + 1) * s.step) / 60), power: over(s.y, s.ref, 0.05), current: over(s.i, s.i_ref, 0.2), voltage: over(s.v, s.v_ref, 20), ref: med(ix.map((i) => s.ref[i])), missing: ix.filter((i) => !ok(s.y[i])).length / ix.length, bright: bright.length >= 6 ? med(bright) : null, dim: dim.length >= 6 ? med(dim) : null };
}
/** -> { for: [], against: [], unmeasured: [] } for one hypothesis id. Wording stays with what was read, never with a cause. */
export function weigh(id, f) {
  const out = { for: [], against: [], unmeasured: [] }, say = (yes, t) => out[yes ? "for" : "against"].push(t), P = f.power, V = f.voltage, I = f.current;
  const low = ok(P) && P < 0.95, none = "current and voltage of a neighbor";
  if (!ok(P)) { out.unmeasured.push("No fair power comparison at this moment."); if (id === "sensor_or_logger" && f.missing > 0) say(true, `${pct(f.missing)} of its readings are missing.`); if (id === "common_cause" && ok(f.ref) && f.ref < 0.05) say(true, "The neighbors make almost nothing either."); return out; }
  const made = `Power is ${pct(P)} of its neighbors.`;
  if (id === "open_circuit") say(P < 0.05, made), ok(I) ? say(I < 0.05, `Current is ${pct(I)} of its neighbor.`) : out.unmeasured.push(none);
  else if (id === "short_circuit" || id === "series_resistance") { say(low, made); if (ok(V) && ok(I)) { say(V < 0.95, `Voltage is ${pct(V)} of its neighbor.`); say(I > 0.9, `Current is ${pct(I)} of its neighbor.`); } else out.unmeasured.push(none); if (id === "short_circuit" && ok(V)) say(V < 0.89, "One module of eight carries about 12% of the voltage."); }
  else if (id === "string_loss") { say(P < 0.95 && P > 0.3, made); if (ok(f.bright) && ok(f.dim)) say(Math.abs(f.bright - f.dim) < 0.05, `Its share today is ${pct(f.bright)} in strong light and ${pct(f.dim)} in weaker light.`); }
  else if (id === "shunt_loss") { say(low, made); ok(f.bright) && ok(f.dim) ? say(f.dim < f.bright - 0.05, `Its share today is ${pct(f.dim)} in weaker light and ${pct(f.bright)} in strong light.`) : out.unmeasured.push("weaker and strong light on the same day"); }
  else if (id === "shading") { say(low, made); ok(f.bright) && ok(f.dim) ? say(f.bright < f.dim - 0.05, `Its share today is ${pct(f.bright)} in strong light and ${pct(f.dim)} in weaker light.`) : out.unmeasured.push("weaker and strong light on the same day"); }
  else if (id === "common_cause") say(f.ref < 0.05, `The neighbors make ${pct(f.ref)} of rated power.`), low && say(false, "It is low against neighbors under the same sky.");
  else if (id === "sensor_or_logger") { say(f.missing > 0, f.missing ? `${pct(f.missing)} of its readings are missing.` : "No reading is missing."); if (ok(V) && ok(I)) say(Math.abs(V * I - P) > 0.05, `Voltage times current gives ${pct(V * I)}, power says ${pct(P)}.`); }
  return out;
}
