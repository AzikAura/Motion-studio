#!/usr/bin/env node
/**
 * Renders 4 hero-less Figma-spec layout frames (--mode layout) or
 * hero-on-layout composite review frames (--mode composite) from tokens.json.
 * Uses local HTTP server + Chrome headless CDP (zero file:// font blocking).
 */
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_DIR = path.resolve(__dirname, '..');
const TOKENS_PATH = path.join(__dirname, 'tokens.json');
const FONTS_DIR = path.join(__dirname, 'fonts');
const BLENDER_DIR = path.join(PROJECT_DIR, 'blender');
const REVIEW_DIR = path.join(PROJECT_DIR, 'review');

const args = process.argv.slice(2);
const modeIdx = args.indexOf('--mode');
const MODE = modeIdx >= 0 ? args[modeIdx + 1] : 'layout';
if (!['layout', 'composite'].includes(MODE)) {
  console.error(`Invalid --mode "${MODE}". Expected layout or composite.`);
  process.exit(1);
}

const tokens = JSON.parse(fs.readFileSync(TOKENS_PATH, 'utf8'));

function buildHtml(scene) {
  const { canvas, grid, heroBox, renderRes, typography, cta } = tokens;
  const isLayout = MODE === 'layout';
  const heroImgSrc = isLayout ? '' : `/blender/hero_test_${scene.id}.png`;
  const linesHtml = scene.headlineLines
    .map((line) => `<span class="hl-line">${line}</span>`)
    .join('');

  const guideCss = isLayout
    ? `
    .hero-box {
      border: 2px dashed ${scene.theme === 'dark' ? 'rgba(244,245,247,0.28)' : 'rgba(18,19,22,0.26)'};
      background: ${scene.theme === 'dark' ? 'rgba(244,245,247,0.025)' : 'rgba(18,19,22,0.025)'};
    }
    .crosshair {
      position: absolute;
      width: 24px;
      height: 24px;
      border-color: ${scene.accent};
      border-style: solid;
      opacity: 0.9;
    }
    .ch-tl { top: -2px; left: -2px; border-width: 3px 0 0 3px; }
    .ch-tr { top: -2px; right: -2px; border-width: 3px 3px 0 0; }
    .ch-bl { bottom: -2px; left: -2px; border-width: 0 0 3px 3px; }
    .ch-br { bottom: -2px; right: -2px; border-width: 0 3px 3px 0; }
    .hero-spec {
      position: absolute;
      inset: 0;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 14px;
      font-size: 16px;
      letter-spacing: 0.16em;
      color: ${scene.muted};
      text-transform: uppercase;
      text-align: center;
    }
    .hero-spec strong {
      font-size: 20px;
      color: ${scene.text};
      font-weight: 700;
      letter-spacing: 0.12em;
    }
    .hero-spec .spec-accent {
      width: 36px;
      height: 4px;
      border-radius: 2px;
      background: ${scene.accent};
    }
    .token-bar {
      position: absolute;
      left: ${grid.marginX}px;
      right: ${grid.marginX}px;
      bottom: ${grid.bottomSafe}px;
      display: flex;
      gap: 16px;
      align-items: center;
      padding-top: 22px;
      border-top: 1px solid ${scene.theme === 'dark' ? 'rgba(244,245,247,0.12)' : 'rgba(18,19,22,0.12)'};
    }
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      padding: 8px 14px;
      border-radius: 8px;
      border: 1px solid ${scene.theme === 'dark' ? 'rgba(244,245,247,0.14)' : 'rgba(18,19,22,0.14)'};
      font-size: 13px;
      letter-spacing: 0.1em;
      color: ${scene.text};
    }
    .swatch {
      width: 16px;
      height: 16px;
      border-radius: 4px;
      border: 1px solid ${scene.theme === 'dark' ? 'rgba(255,255,255,0.22)' : 'rgba(0,0,0,0.2)'};
    }
    `
    : `
    .hero-box {
      overflow: visible;
    }
    .hero-img {
      width: 100%;
      height: 100%;
      object-fit: contain;
      display: block;
    }
    `;

  const guideMarkup = isLayout
    ? `
      <span class="crosshair ch-tl"></span>
      <span class="crosshair ch-tr"></span>
      <span class="crosshair ch-bl"></span>
      <span class="crosshair ch-br"></span>
      <div class="hero-spec">
        <span class="spec-accent"></span>
        <strong>HERO SPACE</strong>
        <span>${heroBox.w}×${heroBox.h} · ${heroBox.areaPct.toFixed(1)}% · 1:1 → ${renderRes.w}×${renderRes.h}</span>
        <span>${scene.heroType.replace(/_/g, ' ')}</span>
      </div>
    `
    : `<img id="heroImg" class="hero-img" src="${heroImgSrc}" alt="${scene.tag}" />`;

  const tokenBarMarkup = isLayout
    ? `
    <div class="token-bar">
      <div class="chip"><span class="swatch" style="background:${scene.bg}"></span>BG ${scene.bg}</div>
      <div class="chip"><span class="swatch" style="background:${scene.accent}"></span>ACCENT ${scene.accent}</div>
      <div class="chip"><span class="swatch" style="background:${scene.text}"></span>TEXT ${scene.text}</div>
    </div>
    `
    : '';

  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  @font-face {
    font-family: 'Inter';
    src: url('/fonts/Inter-400.woff2') format('woff2');
    font-weight: 400;
    font-style: normal;
    font-display: block;
  }
  @font-face {
    font-family: 'Inter';
    src: url('/fonts/Inter-700.woff2') format('woff2');
    font-weight: 700;
    font-style: normal;
    font-display: block;
  }
  :root {
    --bg: ${scene.bg};
    --accent: ${scene.accent};
    --text: ${scene.text};
    --muted: ${scene.muted};
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: ${canvas.width}px;
    height: ${canvas.height}px;
    overflow: hidden;
    background: var(--bg);
    color: var(--text);
    font-family: 'Inter', sans-serif;
    -webkit-font-smoothing: antialiased;
  }
  .stage {
    position: relative;
    width: ${canvas.width}px;
    height: ${canvas.height}px;
    background: var(--bg);
    overflow: hidden;
  }
  .topbar {
    position: absolute;
    top: ${grid.topSafe}px;
    left: ${grid.marginX}px;
    right: ${grid.marginX}px;
    height: ${cta.height}px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .index-label {
    font-family: 'Inter', sans-serif;
    font-weight: 400;
    font-size: ${typography.indexFontSize}px;
    letter-spacing: ${typography.indexLetterSpacing}em;
    color: var(--muted);
    line-height: 1;
  }
  .cta-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    height: ${cta.height}px;
    padding: 0 ${cta.paddingX}px;
    border-radius: 999px;
    background: ${scene.ctaBg};
    border: 1.5px solid ${scene.ctaBorder};
    color: ${scene.ctaText};
    font-family: 'Inter', sans-serif;
    font-weight: 700;
    font-size: ${typography.ctaFontSize}px;
    letter-spacing: ${typography.ctaLetterSpacing}em;
    line-height: 1;
    text-transform: uppercase;
  }
  .hero-box {
    position: absolute;
    left: ${heroBox.x}px;
    top: ${heroBox.y}px;
    width: ${heroBox.w}px;
    height: ${heroBox.h}px;
  }
  .copy-block {
    position: absolute;
    left: ${grid.marginX}px;
    top: ${typography.tagTop}px;
    width: ${grid.contentW}px;
    max-width: ${grid.contentW}px;
  }
  .tag-row {
    display: flex;
    align-items: center;
    gap: 14px;
    margin-bottom: 26px;
  }
  .accent-dot {
    width: 10px;
    height: 10px;
    border-radius: 999px;
    background: var(--accent);
    flex-shrink: 0;
  }
  .tag-label {
    font-family: 'Inter', sans-serif;
    font-weight: 400;
    font-size: ${typography.tagFontSize}px;
    letter-spacing: ${typography.tagLetterSpacing}em;
    color: var(--muted);
    line-height: 1;
    text-transform: uppercase;
  }
  .headline {
    font-family: 'Inter', sans-serif;
    font-weight: 700;
    font-size: ${scene.headlineSize}px;
    line-height: ${typography.headlineLineHeight};
    letter-spacing: ${typography.headlineLetterSpacing}em;
    color: var(--text);
    width: ${grid.contentW}px;
  }
  .hl-line {
    display: block;
    white-space: nowrap;
  }
  ${guideCss}
</style>
</head>
<body>
  <div class="stage">
    <div class="topbar">
      <div class="index-label">${scene.indexLabel}</div>
      <div id="ctaBadge" class="cta-badge"><span>${cta.label}</span><span>${cta.arrow}</span></div>
    </div>
    <div id="heroBox" class="hero-box">
      ${guideMarkup}
    </div>
    <div class="copy-block">
      <div class="tag-row">
        <span class="accent-dot"></span>
        <span class="tag-label">${scene.tag}</span>
      </div>
      <h1 id="headline" class="headline">${linesHtml}</h1>
    </div>
    ${tokenBarMarkup}
  </div>
</body>
</html>`;
}

function startServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const urlPath = (req.url || '/').split('?')[0];
      const matchScene = urlPath.match(/^\/scene\/(\d+)\.html$/);
      if (matchScene) {
        const scene = tokens.scenes.find((s) => s.id === matchScene[1]);
        if (!scene) {
          res.writeHead(404);
          res.end('Scene not found');
          return;
        }
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
        res.end(buildHtml(scene));
        return;
      }
      if (urlPath.startsWith('/fonts/')) {
        const fp = path.join(FONTS_DIR, path.basename(urlPath));
        if (fs.existsSync(fp)) {
          res.writeHead(200, { 'Content-Type': 'font/woff2' });
          fs.createReadStream(fp).pipe(res);
          return;
        }
      }
      if (urlPath.startsWith('/blender/')) {
        const fp = path.join(BLENDER_DIR, path.basename(urlPath));
        if (fs.existsSync(fp)) {
          res.writeHead(200, { 'Content-Type': 'image/png' });
          fs.createReadStream(fp).pipe(res);
          return;
        }
      }
      res.writeHead(404);
      res.end('Not found');
    });
    server.listen(0, '127.0.0.1', () => {
      const { port } = server.address();
      resolve({ server, baseUrl: `http://127.0.0.1:${port}` });
    });
  });
}

async function waitForPort(url, timeoutMs = 15000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(url);
      if (res.ok) return await res.json();
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error(`Chrome CDP endpoint did not become ready: ${url}`);
}

class CDPClient {
  constructor(wsUrl) {
    this.wsUrl = wsUrl;
    this.nextId = 1;
    this.pending = new Map();
    this.eventHandlers = new Map();
  }
  async connect() {
    this.ws = new WebSocket(this.wsUrl);
    await new Promise((resolve, reject) => {
      this.ws.addEventListener('open', resolve, { once: true });
      this.ws.addEventListener('error', reject, { once: true });
    });
    this.ws.addEventListener('message', (evt) => {
      const msg = JSON.parse(evt.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(JSON.stringify(msg.error)));
        else resolve(msg.result);
      } else if (msg.method && this.eventHandlers.has(msg.method)) {
        for (const fn of this.eventHandlers.get(msg.method)) fn(msg.params);
      }
    });
  }
  send(method, params = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  once(method) {
    return new Promise((resolve) => {
      const list = this.eventHandlers.get(method) || [];
      const handler = (params) => {
        const idx = list.indexOf(handler);
        if (idx >= 0) list.splice(idx, 1);
        resolve(params);
      };
      list.push(handler);
      this.eventHandlers.set(method, list);
    });
  }
  close() {
    if (this.ws) this.ws.close();
  }
}

async function main() {
  fs.mkdirSync(REVIEW_DIR, { recursive: true });
  if (MODE === 'composite') {
    for (const s of tokens.scenes) {
      const hp = path.join(BLENDER_DIR, `hero_test_${s.id}.png`);
      if (!fs.existsSync(hp)) {
        throw new Error(`Missing hero test image: ${hp}`);
      }
    }
  }

  const { server, baseUrl } = await startServer();
  const chrome = spawn(
    '/usr/bin/google-chrome',
    [
      '--headless=new',
      '--no-sandbox',
      '--disable-gpu',
      '--disable-dev-shm-usage',
      '--hide-scrollbars',
      '--remote-debugging-port=0',
      'about:blank',
    ],
    { stdio: ['ignore', 'pipe', 'pipe'] },
  );

  let wsPort = null;
  const stderrChunks = [];
  chrome.stderr.on('data', (d) => {
    const txt = d.toString();
    stderrChunks.push(txt);
    const m = txt.match(/DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)\//);
    if (m) wsPort = Number(m[1]);
  });

  try {
    const startWait = Date.now();
    while (!wsPort && Date.now() - startWait < 15000) {
      if (chrome.exitCode !== null) {
        throw new Error(`Chrome exited early (${chrome.exitCode}): ${stderrChunks.join('')}`);
      }
      await new Promise((r) => setTimeout(r, 100));
    }
    if (!wsPort) throw new Error(`Timed out waiting for Chrome DevTools port.`);

    const targets = await waitForPort(`http://127.0.0.1:${wsPort}/json/list`);
    const pageTarget = targets.find((t) => t.type === 'page') || targets[0];
    const cdp = new CDPClient(pageTarget.webSocketDebuggerUrl);
    await cdp.connect();

    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');
    await cdp.send('Emulation.setDeviceMetricsOverride', {
      width: tokens.canvas.width,
      height: tokens.canvas.height,
      deviceScaleFactor: 1,
      mobile: false,
    });

    const qaResults = [];
    for (const scene of tokens.scenes) {
      const loadPromise = cdp.once('Page.loadEventFired');
      await cdp.send('Page.navigate', { url: `${baseUrl}/scene/${scene.id}.html` });
      await loadPromise;

      const evalRes = await cdp.send('Runtime.evaluate', {
        awaitPromise: true,
        returnByValue: true,
        expression: `
          (async () => {
            await document.fonts.ready;
            const img = document.getElementById('heroImg');
            let imgLoaded = true;
            if (img) {
              if (!img.complete) {
                await new Promise((res, rej) => {
                  img.addEventListener('load', res, { once: true });
                  img.addEventListener('error', () => rej(new Error('hero image load error')), { once: true });
                });
              }
              imgLoaded = img.naturalWidth > 0 && img.naturalHeight > 0;
            }
            const hl = document.getElementById('headline');
            const hlRect = hl.getBoundingClientRect();
            const cta = document.getElementById('ctaBadge');
            const ctaRect = cta.getBoundingClientRect();
            const hero = document.getElementById('heroBox');
            const heroRect = hero.getBoundingClientRect();
            const lines = [...hl.querySelectorAll('.hl-line')].map(el => {
              const r = el.getBoundingClientRect();
              return { text: el.textContent, left: Math.round(r.left), right: Math.round(r.right), width: Math.round(r.width) };
            });
            return {
              font400: document.fonts.check('400 18px Inter'),
              font700: document.fonts.check('700 100px Inter'),
              imgLoaded,
              imgNatural: img ? [img.naturalWidth, img.naturalHeight] : null,
              scrollWidth: hl.scrollWidth,
              clientWidth: hl.clientWidth,
              headlineRect: { left: Math.round(hlRect.left), right: Math.round(hlRect.right), top: Math.round(hlRect.top), bottom: Math.round(hlRect.bottom) },
              heroRect: { left: Math.round(heroRect.left), right: Math.round(heroRect.right), top: Math.round(heroRect.top), bottom: Math.round(heroRect.bottom) },
              ctaRect: { left: Math.round(ctaRect.left), top: Math.round(ctaRect.top), width: Math.round(ctaRect.width), height: Math.round(ctaRect.height) },
              lines
            };
          })()
        `,
      });

      if (evalRes.exceptionDetails) {
        throw new Error(`Eval error scene ${scene.id}: ${JSON.stringify(evalRes.exceptionDetails)}`);
      }
      const qa = evalRes.result.value;
      qaResults.push({ scene: scene.id, ...qa });

      // Validate DOM assertions
      const errors = [];
      if (!qa.font700 || !qa.font400) errors.push(`Inter font failed to load (400=${qa.font400}, 700=${qa.font700})`);
      if (!qa.imgLoaded) errors.push('Hero image failed to load');
      if (qa.scrollWidth > qa.clientWidth) errors.push(`Headline overflow: scrollWidth=${qa.scrollWidth} > clientWidth=${qa.clientWidth}`);
      if (qa.headlineRect.left < 84 || qa.headlineRect.right > 996) errors.push(`Headline X out of safe grid: [${qa.headlineRect.left}, ${qa.headlineRect.right}]`);
      if (qa.headlineRect.top < 1220) errors.push(`Headline too close to heroBox: top=${qa.headlineRect.top}`);
      if (qa.headlineRect.bottom > 1788) errors.push(`Headline below safe area: bottom=${qa.headlineRect.bottom}`);
      for (const ln of qa.lines) {
        if (ln.right > 996) errors.push(`Line "${ln.text}" overflows right edge (${ln.right} > 996)`);
      }
      if (errors.length) {
        throw new Error(`QA FAILED scene ${scene.id}: ${errors.join('; ')}`);
      }

      const shot = await cdp.send('Page.captureScreenshot', { format: 'png' });
      const outFile =
        MODE === 'layout'
          ? path.join(__dirname, `layout_${scene.id}.png`)
          : path.join(REVIEW_DIR, `comp_test_${scene.id}.png`);
      fs.writeFileSync(outFile, Buffer.from(shot.data, 'base64'));
    }

    // Check identical CTA badge position/size across all 4 scenes
    const refCta = JSON.stringify(qaResults[0].ctaRect);
    for (const r of qaResults.slice(1)) {
      if (JSON.stringify(r.ctaRect) !== refCta) {
        throw new Error(`CTA mismatch on scene ${r.scene}: ${JSON.stringify(r.ctaRect)} != ${refCta}`);
      }
    }

    console.log(JSON.stringify({ mode: MODE, ok: true, ctaLocked: qaResults[0].ctaRect, scenes: qaResults }, null, 2));
    cdp.close();
  } finally {
    chrome.kill('SIGTERM');
    server.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
