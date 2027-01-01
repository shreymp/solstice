// Saves still pictures of the slides, to check them. Needs the playwright-core package and a Chromium build.
// node video/render.mjs <folder> 1 2@1.5 8.1@3        slide 1 at rest; slide 2 after 1.5 seconds; slide 8, 3 seconds after its second click
// Set PLAYWRIGHT to the playwright-core folder and CHROMIUM to the browser if they are not found on their own.
import { mkdirSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const { chromium } = await import(process.env.PLAYWRIGHT ? pathToFileURL(`${process.env.PLAYWRIGHT}/index.mjs`).href : "playwright-core"), [dir, ...want] = process.argv.slice(2); mkdirSync(dir, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ["--use-angle=metal", "--ignore-gpu-blocklist"] }), p = await browser.newPage({ viewport: { width: 1600, height: 900 } }); let bad = 0; p.on("pageerror", (e) => { bad = 1; console.error(e); });
await p.goto(new URL("index.html", import.meta.url).href);
for (const [n, w] of want.entries()) { const [, i, s = 0, t = 60] = w.match(/^(\d+)(?:\.(\d+))?(?:@([\d.]+))?$/); writeFileSync(`${dir}/${String(n).padStart(3, "0")}.jpg`, Buffer.from((await p.evaluate(([i, c]) => { window.slides.show(i, c); return document.querySelector("#stage").toDataURL("image/jpeg", 0.92); }, [i - 1, [...Array(+s).fill(60), +t]])).split(",")[1], "base64")); }
await browser.close(); process.exit(bad);
