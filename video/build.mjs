// Packs the slides into one file, video/index.html, that opens anywhere. Run after changing page.html, slides.js, toys.js or data.js.
// node video/build.mjs film   packs film-page.html and film.js into video/film.html instead
// node video/build.mjs        needs esbuild and three 0.188 (set ESBUILD and NODE_PATH if they are not found)
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
const [src, from, to] = process.argv[2] === "film" ? ["film.js", "film-page.html", "film.html"] : ["slides.js", "page.html", "index.html"];
const at = (f) => new URL(f, import.meta.url), js = execFileSync(process.env.ESBUILD || "esbuild", [at(src).pathname.replaceAll("%20", " "), "--bundle", "--minify", "--format=iife", "--legal-comments=eof", "--loader:.woff2=dataurl", "--loader:.png=dataurl"], { encoding: "utf8", maxBuffer: 1e8 }).replaceAll("</script", "<\\/script");
const page = readFileSync(at(from), "utf8"), tag = `<script src="${src}"></script>`; if (!page.includes(tag)) throw new Error(from + " has lost its script tag");
writeFileSync(at(to), page.replace(tag, () => `<script>${js}</script>`)); console.log(`wrote video/${to}`);
