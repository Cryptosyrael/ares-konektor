// Natočí jedno video kurzu do složky snímků + protokolu (obraz přes CDP screencast, zvuk podle protokolu přehrávání).
// Použití: node natoc-video.js 2.1 /cesta/k/vystupu [http://localhost:8767/kurz-ai/]
// Vyžaduje balíček playwright a běžící místní server se složkou kurzu. Další krok: slozit-video.py.
const { chromium } = require('playwright');
const fs = require('fs'); const path = require('path');
const id = process.argv[2]; const out = process.argv[3]; const base = process.argv[4] || 'http://localhost:8767/kurz-ai/';
(async () => {
  fs.mkdirSync(path.join(out, 'snimky'), { recursive: true });
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required', '--mute-audio'] });
  const ctx = await b.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  const p = await ctx.newPage();
  p.on('pageerror', (e) => console.log('CHYBA STRÁNKY', e.message));
  await p.addInitScript(() => {
    window.__alog = [];
    const P = window.Audio;
    window.Audio = function (...a) {
      const z = new P(...a); const jm = () => decodeURIComponent(z.src.split('/').pop());
      for (const ev of ['play', 'pause', 'ended']) z.addEventListener(ev, () => window.__alog.push({ t: Date.now(), ev, soubor: jm(), ct: z.currentTime, loop: z.loop }));
      return z;
    };
  });
  await p.goto(base + 'index.html?zaznam=1#/video/' + id);
  await p.evaluate(() => { document.documentElement.style.zoom = '2'; return document.fonts.ready; });
  await p.waitForTimeout(1500);
  const cdp = await ctx.newCDPSession(p);
  const snimky = []; let n = 0;
  cdp.on('Page.screencastFrame', (f) => {
    const soubor = String(++n).padStart(6, '0') + '.jpg';
    fs.writeFileSync(path.join(out, 'snimky', soubor), Buffer.from(f.data, 'base64'));
    snimky.push({ t: f.metadata.timestamp * 1000, soubor });
    cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
  });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 94, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
  await p.waitForTimeout(400);
  await p.evaluate(() => window.__zaznamStart());
  const t0 = Date.now();
  while (Date.now() - t0 < 6 * 60 * 1000) { await p.waitForTimeout(500); if (await p.evaluate(() => !!window.__zaznamHotovo)) break; }
  const konec = Date.now();
  await p.waitForTimeout(300);
  await cdp.send('Page.stopScreencast');
  const zlog = await p.evaluate(() => window.__zlog || []); const alog = await p.evaluate(() => window.__alog || []);
  fs.writeFileSync(path.join(out, 'protokol.json'), JSON.stringify({ id, konec, snimky, zlog, alog }, null, 1));
  console.log(id, 'snímků', snimky.length, 'délka', ((konec - zlog[0].t) / 1000).toFixed(1), 's');
  await b.close();
})();
