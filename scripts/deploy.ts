// Puts the site on Cloudflare, but only behind a login. `--placeholder` uploads an empty page, so the login can be set up first.
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const placeholder = process.argv.includes("--placeholder"), checkOnly = process.argv.includes("--check");
const stop = (text: string): never => { console.error(`\x1b[31mStopped: ${text}\x1b[0m`); process.exit(1); };

/** Runs Cloudflare's tool in this terminal, so it can ask questions. Returns the addresses it deployed to. */
function wrangler(...args: string[]): string[] {
  const log = join(mkdtempSync(join(tmpdir(), "deploy-")), "log.ndjson");
  const r = spawnSync("npx", ["wrangler", ...args], { stdio: "inherit", env: { ...process.env, WRANGLER_OUTPUT_FILE_PATH: log, WRANGLER_SEND_METRICS: "false" } });
  if (r.status !== 0) stop("Cloudflare's tool reported a problem (see above).");
  const lines = existsSync(log) ? readFileSync(log, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l)) : [];
  return lines.filter((l) => l.type === "deploy").flatMap((l) => l.targets ?? []);
}

/** Every path must send a visitor who isn't signed in to Cloudflare's login. Returns the ones that don't. */
async function exposed(site: string, paths: string[]) {
  const open: string[] = [];
  for (const path of paths) {
    const r = await fetch(new URL(path, site), { redirect: "manual", headers: { "cache-control": "no-cache" } });
    const to = r.headers.get("location");
    const login = r.status >= 300 && r.status < 400 && to && new URL(to, site).hostname.endsWith(".cloudflareaccess.com");
    if (!login) open.push(`${path} (${r.status})`);
  }
  return open;
}

if (placeholder) {
  if (existsSync(".site-url")) stop("a site address is already saved in .site-url. The placeholder would replace the live site. Delete .site-url if you mean to start over.");
  const url = wrangler("deploy", "--assets", "deploy/placeholder").map((t) => t.match(/https:\/\/[\w.-]+\.workers\.dev/)?.[0]).find(Boolean);
  if (!url) stop("couldn't read the address. Copy the https://….workers.dev address shown above into a file called .site-url.");
  writeFileSync(".site-url", `${url}\n`);
  console.log(`\nAn empty page is at ${url}\nNext: turn on Access for it (see README), then run npm run deploy.`);
} else {
  if (!existsSync(".site-url")) stop("run `npm run deploy:placeholder` first.");
  const site = readFileSync(".site-url", "utf8").trim();
  const story = JSON.parse(readFileSync("src/generated/story.json", "utf8"));
  if (story.source !== "photos") stop("the site holds test photos.");
  if (!existsSync("out/index.html")) stop("run `npm run build` first.");
  if (readFileSync("out/index.html", "utf8").includes("TODO")) stop("the built site still has TODO text.");
  const first = story.photos[0], back = story.lookBack?.[0]?.photos[0];
  const paths = ["/", "/index.html", "/robots.txt", first.src, first.small, ...(back ? [back.src] : [])];

  const before = await exposed(site, paths);
  if (before.length) stop(`${site} does not ask for a login yet, so nothing was uploaded. Open: ${before.join(", ")}`);
  console.log("Login is on.");
  if (checkOnly) process.exit(0);
  wrangler("deploy");
  await new Promise((r) => setTimeout(r, 5000));
  const after = await exposed(site, paths);
  if (after.length) stop(`the site is up but NOT protected: ${after.join(", ")}. Take it down now with: npx wrangler delete`);
  console.log(`\nLive and protected: ${site}`);
}
