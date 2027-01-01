// The slides for the script in narration.md: a few cartoon toys that act out the line being spoken, then rest. No text on them: it is spoken.
// Rebuild after a change: node video/build.mjs
import * as THREE from "three";
import * as T from "./toys.js";
import D from "./data.js";
const { V, clamp, lerp, PI, put, group, PEER, OWN, SUN, SHEET, SHADE, INK } = T, W = 16, H = 9;
const go = (t, a, b) => { const x = clamp((t - a) / (b - a)); return x * x * (3 - 2 * x); };
/** Comes in with a little bounce. */
const pop = (t, a, d = 0.55) => { const x = clamp((t - a) / d); return x <= 0 ? 0 : x >= 1 ? 1 : 1 + 2.700 * (x - 1) ** 3 + 1.700 * (x - 1) ** 2; };
const size = (o, k) => { o.visible = k > 0.01; o.scale.setScalar(Math.max(0.01, k)); }, C = (c) => new THREE.Color(c), BLUE = C(PEER), ORANGE = C(OWN), GOLD = C(SUN), PALE = C(SHADE);
/** Falls to the ground and bounces. */
const drop = (t, a, h) => { const x = (t - a) / 0.45; return x <= 0 ? h : x < 1 ? h * (1 - x * x) : x < 1.700 ? h * 0.16 * (1 - ((x - 1.350) / 0.35) ** 2) : 0; };

// ---- the stage: paper, one light, one shadow
const $ = (q) => document.querySelector(q), renderer = new THREE.WebGLRenderer({ antialias: true, canvas: $("#stage") }), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(26, W / H, 1, 80), key = new THREE.DirectionalLight(0xffffff, 1.700); scene.background = C(T.PAPER);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; key.castShadow = true; key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -11, right: 11, top: 11, bottom: -11, near: 1, far: 60 }); key.shadow.normalBias = 0.05; key.shadow.radius = 3;
const floor = new THREE.Mesh(new THREE.PlaneGeometry(200, 200), new THREE.ShadowMaterial({ color: 0x5a4a2c, opacity: 0.2 })); floor.rotation.x = -PI / 2; floor.receiveShadow = true; scene.add(key, key.target, new THREE.AmbientLight(0xffffff, 2.050), floor);
const look = (x = 2.500, y = 5.200, z = 19, ty = 2.550) => { camera.position.set(x, y, z); camera.lookAt(0, ty, 0); }, light = (x = -7, y = 13, z = 10) => key.position.set(x, y, z);

// ---- pictures for the monitor
const line = (x, p, c, w) => { x.strokeStyle = c; x.lineWidth = w; x.lineCap = x.lineJoin = "round"; x.beginPath(); p.forEach(([a, b], i) => x[i ? "lineTo" : "moveTo"](a, b)); x.stroke(); };
const day = (u) => 480 - 330 * Math.sin(PI * u) * (u > 0.62 ? lerp(1, 0.5, clamp((u - 0.62) / 0.04)) : 1), wipe = (x, c) => { x.fillStyle = c; x.fillRect(0, 0, 960, 600); };
const spot = (x, cx, c, k, f) => { if (k <= 0) return; x.save(); x.translate(cx, 300); x.scale(k, k); x.fillStyle = c; x.beginPath(); x.arc(0, 0, 118, 0, 7); x.fill(); f(); x.restore(); };
const SIGN = [(x) => { x.fillStyle = "#1b2430"; x.beginPath(); x.moveTo(-58, 34); x.quadraticCurveTo(-40, 14, -40, -16); x.arc(0, -16, 40, PI, 0); x.quadraticCurveTo(40, 14, 58, 34); x.fill(); x.beginPath(); x.arc(0, 48, 14, 0, 7); x.fill(); }, (x) => line(x, [[-72, 0], [-42, 0], [-28, -36], [0, 36], [28, -36], [42, 0], [72, 0]], "#fffdf7", 15), (x) => { x.strokeStyle = "#fffdf7"; x.lineWidth = 16; x.lineCap = "round"; x.beginPath(); x.arc(0, 0, 50, -0.6, 4.300); x.stroke(); x.fillStyle = "#fffdf7"; x.beginPath(); x.moveTo(20, -66); x.lineTo(66, -40); x.lineTo(24, -8); x.fill(); }];

// ---- the slides. steps: how long each click's action lasts. draw(c, t): c[n] is the time since click n (-1 before it), t the time since the slide opened.
const make = (about, steps, build) => { const g = group(); g.visible = false; scene.add(g); return { about, steps, g, draw: build((...o) => { g.add(...o); return o[0]; }) }; };
const bar = (add, x, z = 1.300) => { const b = add(T.box(0.62, 1, 0.62, SUN, [x, 0.5, z], undefined, 0.1)); b.to = (h) => { b.scale.y = Math.max(0.02, h); b.position.y = h / 2; }; return b; };
const SLIDES = [
  make("A school with solar panels. One row turns orange and loses coins. Then every row looks the same again.", [1.500, 3.500, 1], (add) => {
    const s = add(put(T.school(), -0.4, 0, 0, -0.22)), coins = [0, 1, 2].map(() => { const c = T.coin(); c.color.copy(GOLD); c.tick.visible = false; s.add(c); return c; }), trees = [add(put(T.tree(1.100), -5.900, 0, 0.4)), add(put(T.tree(0.8), 5.900, 0, -0.6))];
    return (c) => { look(3, 5.800, 19.500, 3); size(s, pop(c[0], 0)); trees.forEach((q, i) => size(q, pop(c[0], 0.3 + i * 0.12) * (i ? 0.8 : 1.100))); const ill = go(c[1], 0, 0.4) * (1 - go(c[2], 0, 0.6)); s.rows.forEach((row, r) => row.forEach((p, i) => { p.color.copy(BLUE).lerp(ORANGE, r === 2 ? ill : 0); p.position.z = 0.2 + pop(c[0], 0.4 + r * 0.08 + i * 0.03, 0.3) * 0.001; }));
      coins.forEach((q, i) => { const u = c[1] - 0.7 - i * 0.75; q.visible = u > 0 && u < 1.700; if (!q.visible) return; const f = clamp((u - 0.45) / 0.55), y0 = 2.850; q.position.set(-1.600 + i * 1.600, u < 0.45 ? lerp(3.700, y0, u / 0.45) : u < 1 ? lerp(y0, 0.6, f * f) : 0.6 + 0.5 * Math.max(0, Math.sin((u - 1) * 7)) * (u < 1.450), u < 0.45 ? lerp(1.700, 2.400, u / 0.45) : lerp(2.400, 3.300, f)); q.rotation.z = -u * 3; q.scale.setScalar(0.9 * (1 - go(u, 1.450, 1.700))); }); };
  }),
  make("A computer screen. The line rises, falls suddenly, and an alarm bell rings.", [4.300], (add) => {
    const m = add(put(T.monitor(), 0, 0, 0, -0.16)), b = add(put(T.bell(), 3.100, 5.300, 0.9));
    return (c, t) => { look(2.500, 5.200, 19, 2.900); size(m, pop(t, 0)); const u = clamp((t - 0.6) / 2.300) * 0.86; m.draw((x) => { wipe(x, "#fffdf7"); for (let i = 0; i < 4; i++) line(x, [[60, 150 + i * 110], [900, 150 + i * 110]], "#e9e0cb", 4); const p = []; for (let q = 0; q <= u; q += 0.01) p.push([60 + q * 840, day(q)]); if (p.length > 1) line(x, p, "#e0641a", 20); }); size(b, pop(t, 2.700) * 0.95); b.children[0].rotation.z = 0.4 * Math.sin((t - 2.700) * 17) * (1 - go(t, 3, 4.200)); };
  }),
  make("Three ways to look for a fault: a person with a clipboard, an electrical meter, and a drone.", [3.600], (add) => {
    const p = add(put(T.person(), -4.900, 0, 0, 0.25)), m = add(put(T.meter(), 0, 0, 0)), d = add(put(T.drone(), 4.700, 3.900, 0, -0.3)), a = add(put(T.panel({ look: false, w: 2.600, h: 1.700, post: 0.55 }), 4.700, 0, 0, -0.2));
    return (c, t) => { look(); size(p, pop(t, 0) * 1.150); p.face.feel(0.7, t); size(m, pop(t, 1.600) * 1.100); m.needle.rotation.z = lerp(0.9, -0.6, go(t, 2.100, 2.800)) + 0.05 * Math.sin(t * 14) * during(t, 2.500, 3.600); size(d, pop(t, 3.400)); size(a, pop(t, 3.200)); d.position.y = 3.900 + 0.1 * Math.sin(t * 2); d.blades.forEach((q) => (q.rotation.y = t * 25)); };
  }),
  make("One panel. A cloud keeps passing in front of the sun, and the panel's energy goes up and down.", [4], (add) => {
    const p = add(put(T.panel(), 0, 0, 0, -0.12)), s = add(put(T.sun(), -4, 5.700, -2)), k = add(T.cloud()), b = bar(add, 2.900, 0.4);
    return (c, t) => { look(2, 5, 21, 3.350); size(p, pop(t, 0) * 1.150); size(s, pop(t, 0.2)); size(k, 1); const x = -9.500 + ((22 * go(t, 0, 7.500)) % 15.500), cover = 1 - go(Math.abs(x + 3.800), 0.8, 2.800); k.position.set(x, 5.500, 0); k.scale.setScalar(pop(t, 0.2) * go(x, -9.500, -7.500) * (1 - go(x, 4, 6)) + 0.01); s.face.feel(1, t); k.face.feel(0.4, t + 2); p.set(0, lerp(1, 0.1, cover), t); b.to(pop(t, 0.4) * lerp(3.200, 1, cover)); key.intensity = lerp(1.700, 0.7, cover); };
  }),
  make("The CloudProbe symbol.", [1.800], (add) => { const g = add(put(T.logo(), 0, 2.900, 0)); return (c, t) => symbol(g, t); }),
  make("The CloudProbe screen shows its three jobs one after another: alarm, name the fault, check again.", [4.800], (add) => {
    const m = add(put(T.monitor(), 0, 0, 0, -0.16)); return (c, t) => { look(); size(m, pop(t, 0) * 1.120); m.draw((x) => { wipe(x, "#1b2430"); [["#f5b319", 2.200], ["#e0641a", 4], ["#1c82bd", 5.600]].forEach(([col, a], i) => { if (i) line(x, [[180 + (i - 1) * 300 + 135, 300], [180 + (i - 1) * 300 + 135 + 30 * go(t, a - 0.3, a), 300]], t > a - 0.3 ? "#8d8675" : "#1b2430", 8); spot(x, 180 + i * 300, col, pop(t, a), () => SIGN[i](x)); }); }); };
  }),
  make("A panel, the box that is already on the wall, and CloudProbe. A new sensor and a new panel fall over and leave. Then data flows.", [1.600, 4], (add) => {
    const p = add(put(T.panel({ look: false }), -5, 0, 0, 0.15)), v = add(put(T.inverter(), -0.4, 0, 0, -0.05)), l = add(put(T.logo(), 4.800, 2, 0, -0.25)), w = add(T.cord([V(-4.900, 0.2, 0.7), V(-3.600, 0.12, 1.100), V(-2, 0.12, 1), V(-1, 0.4, 0.3)], 0.09, INK, false)), way = new THREE.QuadraticBezierCurve3(V(0.7, 2, 0.5), V(2, 3.600, 1), V(3.300, 2.300, 0.8)), data = range(5, () => add(T.ball(0.2, SUN))), extra = [add(T.sensor()), add(T.panel({ look: false, w: 2, h: 1.500, post: 0.6 }))];
    return (c, t) => { look(); size(p, pop(t, 0)); size(v, pop(t, 0.35) * 1.150); w.visible = t > 0.6; size(l, pop(c[1], 2.300) * 0.92); symbolOn(l, 9); extra.forEach((q, i) => { const a = 0.05 + i * 0.35, u = c[1]; size(q, pop(u, a, 0.4) * (1 - go(u, 2, 2.300))); q.position.set(2.900 + i * 2.600, drop(u, a, 1.500), 0.6); q.rotation.z = -1.500 * go(u, 1.250 + i * 0.15, 1.700 + i * 0.15) ** 2; }); data.forEach((q, i) => { const f = ((Math.min(c[1], 11) - 2.700) * 0.45 + 1 - i / 5) % 1, on = c[1] > 2.700 + i * 0.4; q.visible = on; if (on) { q.position.copy(way.getPoint(f)); q.scale.setScalar(Math.max(0.01, Math.min(1, 7 * f, 7 * (1 - f)))); } }); };
  }),
  make("Brazil. A fault box drops beside a panel, which turns orange. A stopwatch runs 99 seconds, a bell rings, and a tag names the fault.", [2.300, 5], (add) => {
    const k = add(put(T.palm(), -5.900, 0, -0.6)), p = add(put(T.panel(), -1.100, 0, 0, 0.1)), f = add(put(T.plug(), -1.100, 0, 2.300, 0.1)), w = add(put(T.watch(), 3.900, 2.500, 0, -0.2)), b = add(put(T.bell(), 3.900, 5.500, 0)), g = add(put(T.tag(), 0.6, 5.600, 0.4));
    return (c, t) => { look(); size(k, pop(t, 0) * 1.150); size(p, pop(t, 0.15) * 1.150); f.visible = t > 0.9; f.position.y = 0.55 + drop(t, 0.9, 6); const ill = go(t, 1.350, 1.700); p.set(ill, 1 - 1.900 * ill, t); p.slab.rotation.z += 0.09 * Math.sin((t - 1.350) * 26) * during(t, 1.350, 1.900); const u = c[1]; size(w, pop(u, 0) * 1.250); w.hand.rotation.z = -2 * PI * (99 / 60) * clamp((u - 0.5) / 2); size(b, pop(u, 2.500) * 0.9); b.children[0].rotation.z = 0.4 * Math.sin((u - 2.500) * 17) * (1 - go(u, 2.800, 3.700)); size(g, pop(u, 4.600)); };
  }),
  make("28 coins, one for each trial. All 28 turn gold. Then 27 turn over to a tick and one does not.", [2.400, 2.800], (add) => {
    const q = range(28, (i) => add(put(T.coin(), ((i % 7) - 3) * 1.500, 5.300 - Math.floor(i / 7) * 1.450, 0)));
    return (c, t) => { look(2, 4.200, 19, 3.100); q.forEach((o, i) => { const a = 0.6 + i * 0.055, z = i * 0.075, n = i < 27 ? go(c[1], z, z + 0.4) : 0; size(o, pop(t, (i % 7) * 0.03, 0.4) * (1 + 0.18 * Math.sin(PI * clamp((t - a) / 0.3)))); o.color.copy(PALE).lerp(GOLD, go(t, a, a + 0.15)); if (n > 0.5) o.color.copy(BLUE); o.rotation.y = PI * 2 * n; o.tick.visible = n > 0.5; }); };
  }),
  make("A building shades one of two panels, so it makes less. A cloud covers the sun and both make the same. When the cloud leaves, the difference is back.", [4.200, 2.600], (add) => {
    const h = add(T.box(1.700, 3.900, 1.800, SHEET, [-3.900, 1.950, 0.7])), p = [add(put(T.panel({ w: 2.600, h: 1.900, post: 1 }), -0.6, 0, 0)), add(put(T.panel({ w: 2.600, h: 1.900, post: 1 }), 4.300, 0, 0))], b = [bar(add, 1.450, 0.8), bar(add, 6.350, 0.8)], s = add(put(T.sun(), -6.200, 6.300, -1)), k = add(T.cloud()); for (let i = 0; i < 6; i++) h.add(T.box(0.42, 0.5, 0.06, PEER, [i % 2 ? 0.38 : -0.38, 1.150 - Math.floor(i / 2) * 0.95, 0.9], undefined, 0.02, false));
    return (c, t) => { look(1.500, 5, 21.500, 3.350); light(-9, 9.500, 5.500); size(h, pop(t, 0)); size(p[0], pop(t, 0.15)); size(p[1], pop(t, 0.25)); size(s, pop(t, 0.1) * 0.95); const inn = go(t, 1.900, 3.200), out = go(c[1], 0.1, 1.400), cover = clamp((inn - 0.35) / 0.5) * (1 - clamp((out - 0.15) / 0.5)); k.visible = t > 1.800; k.position.set(lerp(lerp(-12, -5.500, inn), 1.500, out), lerp(5.900, 6.100, out), 0.8); k.scale.setScalar(1.050); s.face.feel(1, t); k.face.feel(0.5, t + 2); key.intensity = lerp(1.700, 0.25, cover);
      p[0].set(1 - cover, lerp(-0.85, 1, cover), t); p[1].set(0, lerp(1, 0.5, cover), t + 1); b[0].to(pop(t, 0.6) * lerp(5.550, 4.220, cover) * 0.33); b[1].to(pop(t, 0.7) * lerp(9.960, 4.190, cover) * 0.33); };
  }),
  make("The sun crosses the sky above one panel. At one moment the hidden fault shows, and a pin marks it.", [4.600], (add) => {
    const p = add(put(T.panel(), 0, 0, 0)), s = add(T.sun()), at = (f) => V(-6 * Math.cos(PI * f), 2 + 3.800 * Math.sin(PI * f), -2.500), trail = range(15, (i) => add(T.ball(0.09, 0xd9b45a, at(i / 14).toArray(), false))), n = add(put(T.pin(), 0, 0, 0)), stop = 0.76;
    return (c, t) => { look(0.8, 5, 21, 3.450); size(p, pop(t, 0) * 1.150); const f = lerp(0.04, stop, go(t, 0.5, 3.300)), ill = go(f, 0.62, stop); size(s, pop(t, 0.2) * 0.85); s.position.copy(at(f)); s.face.feel(1, t); trail.forEach((q, i) => (q.visible = t > 0.2 + i * 0.03 && i / 14 > f + 0.08)); light(s.position.x * 1.500, 11, 9); p.set(ill, 1 - 1.800 * ill, t); size(n, pop(t, 3.400) * 0.95); n.position.copy(at(stop)).add(V(0, 1.350 + drop(t, 3.400, 0.8), 0)); };
  }),
  make("A magnifying glass moves along five panels and stops at the faulty one. Then three signs: where it is, what is wrong, and check again.", [3, 3.600], (add) => {
    const p = range(5, (i) => add(put(T.panel({ look: i === 3, w: 2.300, h: 1.700, post: 0.7 }), (i - 2) * 2.750, 0, 0))), g = add(T.glass()), s = [add(T.pin()), add(T.tag()), add(T.again())];
    return (c, t) => { look(0.8, 4.800, 20, 2.900); p.forEach((q, i) => size(q, pop(t, i * 0.07))); const m = go(t, 0.7, 2.300), ill = go(t, 2.200, 2.600); p[3].set(ill, 1 - 1.800 * ill, t); size(g, pop(t, 0.4) * 0.95 * (1 - go(c[1], 0, 0.3))); g.position.set(lerp(-5.500, 2.750, m), 1.750 + 0.12 * Math.sin(m * PI * 5), 1.700); s.forEach((q, i) => { size(q, pop(c[1], [1.500, 3, 4.600][i]) * [1.150, 0.9, 1.050][i]); q.position.set([0.1, 2.750, 5.400][i], [3.900, 4.800, 4.750][i], 0); }); s[2].rotation.z = -PI * 2 * go(c[1], 4.600, 5.400); };
  }),
  make("A school, then a store, then a solar farm.", [2.800], (add) => {
    const s = add(put(T.school(), -5.300, 0, 0, 0.12)), m = add(put(T.store(), 0, 0, 0)), f = add(put(T.farm(), 5.200, 0, 0, -0.12)); s.flag.visible = false;
    return (c, t) => { look(0.8, 6.500, 21, 2.300); size(s, pop(t, 0) * 0.5); size(m, pop(t, 1) * 0.82); size(f, pop(t, 2) * 0.88); };
  }),
  make("The United States, with solar panels appearing across it.", [2.400], (add) => {
    const n = add(put(T.country(), 0, 2.900, 0)); return (c, t) => { look(0, 6, 19, 3); size(n, pop(t, 0) * 1.050); n.rotation.x = -0.55; n.panels.forEach((q, i) => size(q, pop(t, 0.6 + i * 0.09, 0.4))); };
  }),
  make("The CloudProbe symbol.", [1.800], (add) => { const g = add(put(T.logo(), 0, 2.900, 0)); return (c, t) => symbol(g, t); }),
];
function range(n, f) { return Array.from({ length: n }, (_, i) => f(i)); }
function during(t, a, b) { return go(t, a, a + 0.15) * (1 - go(t, b - 0.3, b)); }
function symbolOn(g, t) { g.pole.visible = t > 0.5; g.pole.scale.y = Math.max(0.01, pop(t, 0.5, 0.4)); g.rays.forEach((r, i) => { const k = go(t, i < 2 ? 0.8 : 1.100, i < 2 ? 1.100 : 1.350); r.visible = k > 0.01; r.scale.y = Math.max(0.01, k); }); }
function symbol(g, t) { look(1.500, 4.500); size(g, pop(t, 0) * 1.200); g.rotation.y = lerp(-1, -0.18, go(t, 0, 0.8)); symbolOn(g, t); }

// ---- the page
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, DONE = 60; let now = 0, step = 0, clicks = [], last = 0, quiet;
function show(i, c) { SLIDES.forEach((s, j) => (s.g.visible = i === j)); light(); key.intensity = 1.700; SLIDES[i].draw(range(4, (n) => c[n] ?? -1), c[0]); renderer.render(scene, camera); }
/** Opens a slide at a click. Going back lands on the finished picture. */
function open(i, s, done = false) {
  if (!SLIDES[i]) return; clicks = range(s + 1, (n) => (n < s || done || calm ? DONE : 0)); now = i; step = s; $("#stage").setAttribute("aria-label", SLIDES[i].about); ticks.forEach((b, j) => (j === i ? b.setAttribute("aria-current", "true") : b.removeAttribute("aria-current"))); $("#back").disabled = !i && !s; $("#next").disabled = i === SLIDES.length - 1 && s === SLIDES[i].steps.length - 1; show(i, clicks);
}
function tick(n) { const d = Math.min(n - last, 100) / 1000; last = n; if (!calm) { clicks = clicks.map((c) => c + d); show(now, clicks); } requestAnimationFrame(tick); }
const next = () => { if (step + 1 >= SLIDES[now].steps.length) return open(now + 1, 0); step++; clicks.push(calm ? DONE : 0); clicks[0] = Math.max(clicks[0], SLIDES[now].steps[0]); if (clicks.length > 2) clicks[1] = Math.max(clicks[1], SLIDES[now].steps[1]); $("#back").disabled = false; $("#next").disabled = now === SLIDES.length - 1 && step === SLIDES[now].steps.length - 1; show(now, clicks); }, back = () => (step ? open(now, step - 1, true) : now && open(now - 1, SLIDES[now - 1].steps.length - 1, true));
const ticks = SLIDES.map((_, i) => { const b = document.createElement("button"); b.setAttribute("aria-label", `Slide ${i + 1} of ${SLIDES.length}`); b.onclick = () => open(i, 0); $("#ticks").append(b); return b; });
const wake = () => { document.body.classList.remove("quiet"); clearTimeout(quiet); quiet = setTimeout(() => document.body.classList.add("quiet"), 2000); };
function fit() { const w = innerWidth, h = innerHeight; renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(w, h, false); camera.aspect = w / h; camera.fov = (2 * Math.atan(Math.tan((26 * PI) / 360) * Math.max(1, W / H / camera.aspect)) * 180) / PI; camera.updateProjectionMatrix(); const k = (Math.min(h, (w * H) / W) / 900) * 3.200; T.pen.uniforms.px.value.set((2 * k) / w, (2 * k) / h); show(now, clicks); }
$("#next").onclick = $("#stage").onclick = next; $("#back").onclick = back; $("#full").onclick = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen());
addEventListener("click", (e) => e.detail && document.activeElement.blur());   // a button clicked with the mouse must not keep the space bar to itself
addEventListener("pointermove", wake); addEventListener("resize", fit);
addEventListener("keydown", (e) => { if (e.metaKey || e.ctrlKey || e.altKey || (e.target.tagName === "BUTTON" && ["Space", "Enter"].includes(e.code))) return; const f = { Space: next, Enter: next, ArrowRight: next, ArrowDown: next, PageDown: next, ArrowLeft: back, ArrowUp: back, PageUp: back, Home: () => open(0, 0), End: () => open(SLIDES.length - 1, 0), KeyF: () => $("#full").click() }[e.code]; if (f) { e.preventDefault(); if (!e.repeat) f(); } });
// Draw every slide once first, so nothing has to load when it opens.
clicks = [0]; fit(); SLIDES.forEach((_, i) => show(i, [DONE, DONE, DONE])); open(0, 0); wake(); requestAnimationFrame((n) => { last = n; tick(n); }); window.slides = { show, count: SLIDES.length, state: () => `${now + 1}.${step}` };
