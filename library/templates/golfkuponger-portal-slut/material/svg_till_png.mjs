// Renderar loggornas SVG (material/logos-svg/mork/) till skarpa PNG med genomskinlig bakgrund, 1400 px breda.
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
let ROT = HERE; while (!fs.existsSync(path.join(ROT, 'manage.py')) && path.dirname(ROT) !== ROT) ROT = path.dirname(ROT);
const { launch } = await import(pathToFileURL(path.join(ROT, '.claude/skills/animate/tools/pw.mjs')).href);
const b = await launch(), p = await b.newPage({ viewport: { width: 1600, height: 1200 } });
const dir = path.join(HERE, 'logos-svg', process.env.KALLA || 'mork'), ut = path.join(HERE, 'logos-svg', process.env.UTMAPP || 'png'); fs.mkdirSync(ut, { recursive: true });
for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.svg'))) {
  // en riktig fil-sida i samma mapp (en tom sida får inte läsa lokala filer)
  const html = path.join(dir, '_vy.html');
  fs.writeFileSync(html, `<html><body style="margin:0;background:transparent"><img id="i" src="${f}" style="width:1400px;display:block"></body></html>`);
  await p.goto(pathToFileURL(html).href);
  await p.waitForFunction(() => { const i = document.getElementById('i'); return i.complete && i.naturalWidth > 0; });
  const el = await p.$('#i'); await el.screenshot({ path: path.join(ut, f.replace('.svg', '.png')), omitBackground: true });
  console.log('png', f);
}
fs.rmSync(path.join(dir, '_vy.html'), { force: true });
await b.close();
