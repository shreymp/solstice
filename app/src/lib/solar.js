// Sun position (NOAA equations). Mirror of science/solar.py; tests/parity.test.js holds the two together.
const r = Math.PI / 180, mod = (a, n) => ((a % n) + n) % n, { sin, cos, tan } = Math;
const clip = (x) => Math.max(-1, Math.min(1, x));

/** Sun height and compass bearing in degrees for a unix time in seconds. */
export function position(unix, lat, lon) {
  const t = (unix / 86400 + 2440587.5 - 2451545) / 36525;
  const l0 = mod(280.46646 + t * (36000.76983 + 0.0003032 * t), 360);
  const m = (357.52911 + t * (35999.05029 - 0.0001537 * t)) * r;
  const e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t);
  const c = sin(m) * (1.914602 - t * (0.004817 + 0.000014 * t)) + sin(2 * m) * (0.019993 - 0.000101 * t) + sin(3 * m) * 0.000289;
  const om = (125.04 - 1934.136 * t) * r;
  const lam = (l0 + c - 0.00569 - 0.00478 * sin(om)) * r;
  const eps = (23.439291 - 0.0130042 * t + 0.00256 * cos(om)) * r;
  const dec = Math.asin(sin(eps) * sin(lam)), y = tan(eps / 2) ** 2, l = l0 * r;
  const eot = (4 / r) * (y * sin(2 * l) - 2 * e * sin(m) + 4 * e * y * sin(m) * cos(2 * l) - 0.5 * y * y * sin(4 * l) - 1.25 * e * e * sin(2 * m));
  const ha = ((mod(unix, 86400) / 60 + eot + 4 * lon) / 4 - 180) * r, la = lat * r;
  const el = Math.asin(clip(sin(la) * sin(dec) + cos(la) * cos(dec) * cos(ha)));
  const az = Math.atan2(-sin(ha) * cos(dec), sin(dec) * cos(la) - cos(dec) * cos(ha) * sin(la));
  return { el: el / r, az: mod(az / r, 360) };
}

/** Clear-sky light on the panel, W/m2. A brightness scale only, never shown as a measurement. */
export function clearPoa(el, az, tilt, azimuth) {
  const z = (90 - el) * r, s = Math.max(sin(el * r), 1e-3);
  const ci = Math.max(0, cos(z) * cos(tilt * r) + sin(z) * sin(tilt * r) * cos((az - azimuth) * r));
  return 1100 * Math.exp(-0.17 / s) * ci + 90 * Math.sqrt(s);
}

/** Distance in degrees between two sun positions. */
export function sunGap(el, az, el0, az0) {
  const a = el * r, b = el0 * r;
  return Math.acos(clip(sin(a) * sin(b) + cos(a) * cos(b) * cos((az - az0) * r))) / r;
}
