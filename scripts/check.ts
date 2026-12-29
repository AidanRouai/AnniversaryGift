// Runs before dev and build: site data must exist, and placeholders must be noticed.
import { existsSync, readFileSync } from "node:fs";
import config from "../wrapped.config";

if (!existsSync("src/generated/story.json")) {
  console.error("No photos processed yet. Run `npm run fixture` for test data, or `npm run media` for your own.");
  process.exit(1);
}
const { source } = JSON.parse(readFileSync("src/generated/story.json", "utf8"));
const warn = (text: string) => console.warn(`\x1b[33m! ${text}\x1b[0m`);
if (source === "fixture") warn("The site currently holds TEST photos, not yours.");
if (JSON.stringify(config).includes("TODO")) warn("wrapped.config.ts still has TODO placeholders. They will show on the site.");
if (config.music && !existsSync(`public/music/${config.music.file}`)) {
  console.error(`Music file not found: public/music/${config.music.file}`);
  process.exit(1);
}
if (config.message.body.length > 600) warn("The message is over 600 characters, so the text will be small. Check that it fits on a phone.");
