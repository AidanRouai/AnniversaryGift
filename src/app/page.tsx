import { readFileSync } from "node:fs";
import { join } from "node:path";
import config from "../lib/config";
import { Story } from "../components/Story";
import { buildCards, type PublicConfig, type StoryData } from "../lib/story";

export default function Page() {
  const data: StoryData = JSON.parse(readFileSync(join(process.cwd(), "src/generated/story.json"), "utf8"));
  const { name, from, occasion, personality, message, music, seconds } = config;
  const shared: PublicConfig = { name, from, occasion, personality, message, music, seconds };
  return <Story cards={buildCards(config, data)} config={shared} />;
}
