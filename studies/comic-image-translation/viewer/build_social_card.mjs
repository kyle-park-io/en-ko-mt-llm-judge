// Builds social-card.jpg, the 1200x630 picture that messengers and social sites show with the result page's link.
// Colors, radius and typeface are the Cobalt Trace tokens index.html uses. The bars are the two counts in the page's
// first paragraph (27 and 54 of 120 pages, results/judge-detection-r2.csv), drawn to scale.
// Picture: Pepper&Carrot episode 3 page 1 (David Revoy, CC BY 4.0), credited on the card itself.
//   PUPPETEER_FROM=~/code/writing-guides/tools/doc/package.json node build_social_card.mjs
import { existsSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
const here = dirname(fileURLToPath(import.meta.url));
const loaded = createRequire(process.env.PUPPETEER_FROM)("puppeteer-core"), puppeteer = loaded.default ?? loaded;
const picture = readFileSync(join(here, "../../../docs/public-release/figures/cover-pepper-carrot-e03p01.jpg")).toString("base64");
const TOTAL = 120, rows = [["대사만", 27, "#5c5c5c"], ["그림과 함께", 54, "#d23c00"]];
const bars = rows.map(([name, n, color]) => `<div class="row"><span>${name}</span><i><b style="width:${(n / TOTAL) * 100}%;background:${color}"></b></i><strong style="color:${color}">${n}</strong></div>`).join("");
const html = `<!DOCTYPE html><html lang="ko"><meta charset="utf-8">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">
<style>
*{box-sizing:border-box;margin:0}
body{width:1200px;height:630px;display:grid;grid-template-columns:660px 540px;font-family:Pretendard,sans-serif;color:#000;background:#fff;word-break:keep-all}
.text{padding:60px 48px 52px 64px;display:flex;flex-direction:column}
h1{font-size:58px;line-height:1.24;font-weight:700;letter-spacing:-.02em}
.what{margin-top:auto;font-size:26px;line-height:1.45;color:#3d3d3d}
.row{display:grid;grid-template-columns:142px 1fr 56px;align-items:center;gap:14px;margin-top:16px;font-size:26px}
i{display:block;height:26px;background:#f0f0f0}
i b{display:block;height:100%}
strong{font-size:34px;line-height:1;text-align:right;font-variant-numeric:tabular-nums}
.pic{position:relative;background:url(data:image/jpeg;base64,${picture}) 46% calc(100% + 12px)/auto 118%}
.pic span{position:absolute;right:0;bottom:0;padding:7px 14px;font-size:17px;background:#202020;color:#fff}
</style><div class="text"><h1>그림을 봐야 보이는<br>번역 오류와<br>LLM 판정 모델</h1>
<p class="what">웹코믹 ${TOTAL}페이지에 넣은 번역 오류를<br>판정 모델이 잡은 페이지 수</p>${bars}</div>
<div class="pic"><span>Pepper&amp;Carrot, David Revoy, CC BY 4.0</span></div></html>`;
const browser = await puppeteer.launch({ headless: true, executablePath: ["/usr/bin/google-chrome", "/usr/bin/chromium"].find(existsSync) });
const page = await browser.newPage();
await page.setViewport({ width: 1200, height: 630 });
await page.setContent(html, { waitUntil: "networkidle0" });
await page.evaluate(() => document.fonts.ready);
const over = await page.evaluate(() => [...document.querySelectorAll("*")].filter(e => e.getBoundingClientRect().right > 1200 || e.getBoundingClientRect().bottom > 630).map(e => e.tagName));
if (over.length) throw new Error("content leaves the card: " + over);
await page.screenshot({ path: join(here, "social-card.jpg"), type: "jpeg", quality: 88 });
await browser.close();
