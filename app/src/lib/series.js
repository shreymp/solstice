// Turn one circuit and its neighbours into everything the policy needs, on a regular 5 minute (or coarser) grid.
import { position } from "./solar.js";
import { expectedRange, features, MIN_EL, MIN_PEER, MIN_PEERS } from "./expected.js";

/** Local calendar day of a unix time, in a named zone. */
export const dayIn = (tz) => { const f = new Intl.DateTimeFormat("en-CA", { timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit" }); return (t) => f.format(t * 1000); };

export function buildSeries({ t0, step, P, y, beam, beamLo, site, tz, model }) {
  const n = y.length, t = Array.from({ length: n }, (_, i) => t0 + i * step), num = (a) => a.map((v) => (v === null ? NaN : v));
  const sun = t.map((x) => position(x + step / 2, site.lat, site.lon)), el = sun.map((p) => p.el), az = sun.map((p) => p.az);
  const f = features(P.map(num), step / 60), { lo, hi } = expectedRange(model, f, el), Y = num(y), d = dayIn(tz);
  const good0 = f.m.map((m, i) => el[i] > MIN_EL && m > MIN_PEER && f.count[i] >= MIN_PEERS);       // neighbours usable
  return { t, step, y: Y, m: f.m, lo, hi, el, az, beam: num(beam), beamLo: num(beamLo ?? beam), day: t.map(d), good0, good: good0.map((g, i) => g && Number.isFinite(Y[i])), count: f.count };
}
