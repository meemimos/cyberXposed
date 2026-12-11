// Accessibility check: runs axe-core (WCAG 2.2 A/AA rules) against the built site in a headless browser.
// Usage: npm install --no-save axe-core playwright-core && node scripts/a11y.mjs [page ...]
// Set CHROME_PATH to a Chrome/Chromium binary if Playwright's own browser is not installed.
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, join, resolve } from "node:path";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright-core");
const axe = await readFile(require.resolve("axe-core/axe.min.js"), "utf8");

const root = resolve(new URL("..", import.meta.url).pathname);
const types = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".png": "image/png", ".webp": "image/webp", ".json": "application/json", ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json" };
const server = createServer(async (req, res) => {
  let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
  if (p.endsWith("/")) p += "index.html";
  let body;
  try { body = await readFile(join(root, p)); } catch { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": types[extname(p)] || "application/octet-stream" }); res.end(body);
}).listen(0);
const base = `http://localhost:${server.address().port}/`;
const pages = process.argv.slice(2).length ? process.argv.slice(2) : [""];

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined, args: ["--no-sandbox"] });
let total = 0;
for (const width of [1280, 390]) {
  const page = await browser.newPage({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
  await page.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());   // offline: no fonts or analytics
  for (const p of pages) {
    await page.goto(base + p, { waitUntil: "load" });
    await page.evaluate(() => { const q = document.querySelector("#q"); if (q) { q.value = "optus"; document.querySelector("#cf").requestSubmit(); } });
    await page.addScriptTag({ content: axe });
    const r = await page.evaluate(() => axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"] }));
    for (const v of r.violations) {
      total += v.nodes.length;
      console.log(`[${width}px] /${p} ${v.id} (${v.impact}): ${v.help} x${v.nodes.length}`);
      v.nodes.slice(0, 3).forEach((n) => console.log("    " + n.target.join(" ") + " :: " + (n.failureSummary || "").split("\n")[1]?.trim()));
    }
  }
  await page.close();
}
await browser.close(); server.close();
console.log(total ? `\nFAILED: ${total} accessibility violation(s)` : "OK: no axe violations");
process.exit(total ? 1 : 0);
