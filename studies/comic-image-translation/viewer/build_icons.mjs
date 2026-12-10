// Builds the result page's favicon and app icons (kyle-design-systems decision 0011: a product's own symbol on
// {colors.primary}; Cobalt Trace rounded.control is 999px, so the favicon is a circle).
// Symbol: Material Symbols "language_korean_latin" (한a), rounded, weight 600 (Apache-2.0,
// google/material-design-icons, third_party/material-symbols-language-korean-latin.svg). It replaced
// "translate" (文A) on 2026-12-10: the page grades translation into Korean, and 文A names no language. Files follow Evil Martians, "How to Favicon" (2026-01-21).
//   SHARP_PATH=~/code/kyle-server/node_modules/sharp node build-icons.mjs [primary hex]
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
const here = dirname(fileURLToPath(import.meta.url));
const out = join(here, "icons"); mkdirSync(out, { recursive: true });
const sharp = createRequire(import.meta.url)(process.env.SHARP_PATH);
const primary = process.argv[2] || "#d23c00";
const path = readFileSync(join(here, "third_party/material-symbols-language-korean-latin.svg"), "utf8").match(/ d="([^"]+)"/)[1];
// size: symbol width in a 512 square. shape: circle for the favicon, full square for app icons (the OS masks them).
function tile({ size, circle }) {
  const s = size / 960, t = 256 - size / 2;
  const bg = circle ? `<circle cx="256" cy="256" r="256" fill="${primary}"/>` : `<rect width="512" height="512" fill="${primary}"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">${bg}<path transform="translate(${t} ${t + size}) scale(${s})" fill="#FFFFFF" d="${path}"/></svg>\n`;
}
const favicon = tile({ size: 320, circle: true });   // 320 of 512 keeps the symbol inside the circle's inscribed square (362)
const app = tile({ size: 300, circle: false });
const maskable = tile({ size: 260, circle: false }); // inside the 0.4 x 512 safe circle (W3C Web App Manifest)
writeFileSync(join(out, "icon.svg"), favicon);
const png = (svg, n) => sharp(Buffer.from(svg), { density: 72 * (n / 512) * 4 }).resize(n, n).png().toBuffer();
for (const [name, svg, n] of [["apple-touch-icon.png", app, 180], ["icon-192.png", app, 192], ["icon-512.png", app, 512], ["icon-mask.png", maskable, 512]])
  writeFileSync(join(out, name), await png(svg, n));
const ico32 = await png(favicon, 32), head = Buffer.alloc(22);
head.writeUInt16LE(0, 0); head.writeUInt16LE(1, 2); head.writeUInt16LE(1, 4);
head.writeUInt8(32, 6); head.writeUInt8(32, 7); head.writeUInt8(0, 8); head.writeUInt8(0, 9);
head.writeUInt16LE(1, 10); head.writeUInt16LE(32, 12); head.writeUInt32LE(ico32.length, 14); head.writeUInt32LE(22, 18);
writeFileSync(join(out, "favicon.ico"), Buffer.concat([head, ico32]));
writeFileSync(join(out, "manifest.webmanifest"), JSON.stringify({ name: "영한 번역 평가", short_name: "번역 평가", icons: [
  { src: "icon-192.png", type: "image/png", sizes: "192x192" }, { src: "icon-512.png", type: "image/png", sizes: "512x512" },
  { src: "icon-mask.png", type: "image/png", sizes: "512x512", purpose: "maskable" }] }, null, 2) + "\n");
console.log("icons:", primary);
