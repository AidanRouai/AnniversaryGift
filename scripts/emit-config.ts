// Writes the typed config as JSON so the Python pipeline reads the same values.
import { copyFileSync, existsSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import { pathToFileURL } from "node:url";

const [source = "wrapped.config.ts", dest = "work/config.json"] = process.argv.slice(2);
if (!existsSync(source)) {
  copyFileSync("wrapped.config.example.ts", source);
  console.log(`Created ${source} from the example. Edit it before the real run.`);
}
const { default: config } = await import(pathToFileURL(source).href);
mkdirSync(dirname(dest), { recursive: true });
writeFileSync(dest, JSON.stringify(config, null, 2));
