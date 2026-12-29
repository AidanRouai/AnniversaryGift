// Plays the built site (out/) in a real browser: screenshots every card and tests the controls.
import assert from "node:assert/strict";
import { createReadStream, existsSync, mkdirSync, rmSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { extname, join } from "node:path";
import { chromium, type BrowserContextOptions, type Page } from "playwright";

const types: Record<string, string> = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".webp": "image/webp", ".svg": "image/svg+xml", ".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".woff2": "font/woff2", ".txt": "text/plain" };
const server = createServer((req, res) => {
  let file = join("out", decodeURIComponent(new URL(req.url!, "http://x").pathname));
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, "index.html");
  if (!existsSync(file)) return void res.writeHead(404).end();
  res.writeHead(200, { "content-type": types[extname(file)] ?? "application/octet-stream" });
  createReadStream(file).pipe(res);
}).listen(0);
const url = `http://localhost:${(server.address() as { port: number }).port}/`;
const browser = await chromium.launch({ channel: "chrome" });
rmSync("screenshots", { recursive: true, force: true });
mkdirSync("screenshots");
const problems: string[] = [];
const phone = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true, isMobile: true };

async function open(options: BrowserContextOptions) {
  const page = await (await browser.newContext(options)).newPage();
  page.on("pageerror", (e) => problems.push(`page error: ${e.message}`));
  page.on("console", (m) => m.type() === "error" && problems.push(`console: ${m.text()}`));
  page.on("response", (r) => r.status() >= 400 && problems.push(`${r.status()} ${r.url()}`));
  await page.goto(url, { waitUntil: "networkidle" });
  return page;
}
const at = (page: Page) => page.locator(".stage").getAttribute("data-card");
const label = async (page: Page) => (await page.locator(".stage").getAttribute("aria-label"))!.match(/\d+/g)!.map(Number);
const wait: Record<string, number> = { intro: 3200, total: 4500, topMonth: 5000, places: 9200, lookBack: 3400, streak: 6500, montage: 3600, personality: 5500, message: 5000, summary: 3500 };

async function shoot(name: string, options: BrowserContextOptions, only?: string[]) {
  const first = await open(options);
  const [, count] = await label(first);
  await first.close();
  await Promise.all(Array.from({ length: count }, async (_, i) => {
    const page = await open(options);
    for (let k = 0; k < i; k++) { await page.keyboard.press("ArrowRight"); await page.waitForTimeout(60); }
    const id = (await at(page))!;
    if (!only || only.includes(id)) {
      await page.waitForTimeout(options.reducedMotion ? 700 : wait[id] ?? 2500);
      if ((await at(page)) !== id) problems.push(`${name}: ${id} moved on before its screenshot`);
      const cut = await page.evaluate(() => {
        const s = document.querySelector(".stage")!.getBoundingClientRect();
        return [...document.querySelectorAll(".stage *")].filter((e) => !e.closest("[aria-hidden],.sr-only") && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent!.trim()))
          .filter((e) => { const r = e.getBoundingClientRect(); return r.width && (r.left < s.left - 1 || r.right > s.right + 1 || r.bottom > s.bottom + 1); }).map((e) => e.textContent!.slice(0, 40));
      });
      if (cut.length) problems.push(`${name}/${id}: text runs off the card: ${cut.join(" | ")}`);
      await page.screenshot({ path: `screenshots/${name}-${String(i + 1).padStart(2, "0")}-${id}.png` });
    }
    await page.context().close();
  }));
}

async function controls() {
  const page = await open(phone);
  await page.waitForTimeout(1500);
  assert.equal(await at(page), "intro", "the intro waits for a tap");
  const playing = () => page.evaluate(() => { const a = document.querySelector("audio"); return a && { playing: !a.paused, muted: a.muted }; });
  const music = await playing();
  if (music) assert.equal(music.playing, false, "no music before a tap");
  await page.mouse.click(300, 500);
  assert.equal(await at(page), "total", "tap right goes forward");
  if (music) {
    await page.waitForTimeout(300);
    assert.equal((await playing())!.playing, true, "music starts with the first tap");
    await page.getByRole("button", { name: "Mute music" }).click();
    assert.equal((await playing())!.muted, true, "mute button works");
    assert.equal(await at(page), "total", "muting does not change card");
  }
  await page.mouse.click(40, 500);
  assert.equal(await at(page), "intro", "tap left goes back");
  await page.mouse.click(300, 500);
  await page.waitForTimeout(700);
  await page.mouse.move(300, 500);
  await page.mouse.down();
  await page.waitForTimeout(500);
  const frozen = () => page.locator(".stage .tabular-nums").innerText();
  const before = await frozen();
  await page.waitForTimeout(8000); // longer than the card lasts
  assert.equal(await at(page), "total", "holding pauses the timer");
  assert.equal(await frozen(), before, "holding pauses the animation");
  await page.mouse.up();
  assert.equal(await at(page), "total", "letting go does not skip");
  await page.waitForTimeout(7500);
  assert.equal(await at(page), "topMonth", "cards advance on their own");
  const swipe = async (from: number, to: number) => { await page.mouse.move(from, 500); await page.mouse.down(); await page.mouse.move(to, 505, { steps: 4 }); await page.mouse.up(); };
  await swipe(300, 120);
  assert.equal(await at(page), "places", "swipe left goes forward");
  await swipe(120, 300);
  assert.equal(await at(page), "topMonth", "swipe right goes back");
  while ((await at(page)) !== "summary") await page.keyboard.press("ArrowRight");
  await page.waitForTimeout(3000);
  await page.getByRole("button", { name: "Replay" }).click();
  assert.equal(await at(page), "intro", "replay starts over");
  assert.match(await page.locator('meta[name="robots"]').getAttribute("content") ?? "", /noindex/);
}

const jobs: Record<string, () => Promise<void>> = {
  phone: () => shoot("phone", phone),
  small: () => shoot("small", { ...phone, viewport: { width: 360, height: 640 }, deviceScaleFactor: 1 }),
  desktop: () => shoot("desktop", { viewport: { width: 1440, height: 900 } }),
  reduced: () => shoot("reduced", { ...phone, deviceScaleFactor: 1, reducedMotion: "reduce" }),
  controls,
};
const only = process.argv.slice(2); // e.g. npm run shots -- phone
const run = (names: string[]) => Promise.all(names.filter((n) => !only.length || only.includes(n)).map((n) => jobs[n]().catch((e) => problems.push(`${n}: ${e.message}`))));
// Two rounds of screenshots, so the browser is never starved. The control test overlaps both.
const controlsDone = run(["controls"]);
await run(["phone", "small"]);
await run(["desktop", "reduced"]);
await controlsDone;
await browser.close();
server.close();
if (problems.length) { console.error([...new Set(problems)].join("\n")); process.exit(1); }
console.log("Every card rendered and all controls work. See screenshots/.");
