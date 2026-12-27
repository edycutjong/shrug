// Writes data/map.json from data/pile.json: the drawing is computed once, not on every page build.
//   node scripts/make_map.mjs        from build/web
import { readFileSync, writeFileSync } from "node:fs";
import { caseMap, FIG, PUMP, W, H } from "../lib/layout.js";

const data = JSON.parse(readFileSync(new URL("../data/pile.json", import.meta.url), "utf8"));
const map = caseMap(data);
if (map.missing) throw new Error(`${map.missing} figures found no place`);
writeFileSync(new URL("../data/map.json", import.meta.url), JSON.stringify({ w: W, h: H, fig: FIG, pump: PUMP, ...map }) + "\n");
console.log(`${map.figures.length} figures`);
