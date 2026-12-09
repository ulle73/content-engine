// Portal-slutscenen (Golfkuponger): "Sök Golfkuponger i din förmånsportal" + Epassi, Benifex, Söderberg & Partners, Edenred.
// Godkänd av Jonas 2026-12-02: färgloggor 2×2, inga effekter utom svingloggans glans (en reflex + en stjärna), 4,5 s.
//   node rendera.mjs                  -> ut/gk-portal-slut-9x16.mp4 + -4x5.mp4 (tyst ljudspår, läggs efter en film)
//   node rendera.mjs stills 0.2,2,4.4 -> ut/stills/
//   PARAM="l=mono"  vita loggor   PARAM="lay=rad"  en rad   PARAM="g=4"  en stjärna per logga   FMT=9x16  bara ett format
// Läggs sist i en film som SLUTBILD (work/_verktyg/make-mall.sh) eller med ffmpeg concat (se README).
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
let ROT = HERE; while (!fs.existsSync(path.join(ROT, 'manage.py')) && path.dirname(ROT) !== ROT) ROT = path.dirname(ROT);
const { launch } = await import(pathToFileURL(path.join(ROT, '.claude/skills/animate/tools/pw.mjs')).href);
const [mode = 'video', tider = '0.2,1.8,4.4'] = process.argv.slice(2);
const PARAM = process.env.PARAM || 'l=farg&lay=grid&g=1', UT = path.join(HERE, 'ut'), FPS = 30;
fs.mkdirSync(UT, { recursive: true });
const b = await launch();
async function sida(h) {
  const p = await b.newPage({ viewport: { width: 1080, height: h }, deviceScaleFactor: 1 });
  await p.goto(pathToFileURL(path.join(HERE, 'src', 'slutscen.html')).href + `?h=${h}&${PARAM}`);
  await p.evaluate(() => window.klar);
  return p;
}
if (mode === 'stills') {
  const p = await sida(1920), d = path.join(UT, 'stills'); fs.mkdirSync(d, { recursive: true });
  for (const t of tider.split(',').map(Number)) { await p.evaluate((tt) => window.frame(tt), t); await p.screenshot({ path: path.join(d, `t${t.toFixed(2)}.png`) }); }
  console.log('stillbilder i', d);
} else {
  for (const [fmt, h] of [['9x16', 1920], ['4x5', 1350]].filter(([f]) => !process.env.FMT || process.env.FMT === f)) {
    const p = await sida(h), langd = await p.evaluate(() => window.LANGD), rutor = path.join(UT, `rutor-${fmt}`);
    fs.rmSync(rutor, { recursive: true, force: true }); fs.mkdirSync(rutor, { recursive: true });
    for (let i = 0; i < Math.round(langd * FPS); i++) { await p.evaluate((tt) => window.frame(tt), i / FPS); await p.screenshot({ path: path.join(rutor, `${String(i).padStart(4, '0')}.png`) }); }
    const ut = path.join(UT, `gk-portal-slut-${fmt}.mp4`);
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(FPS), '-i', path.join(rutor, '%04d.png'), '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
      '-shortest', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-movflags', '+faststart', ut]);
    fs.rmSync(rutor, { recursive: true, force: true }); await p.close(); console.log('klar', ut);
  }
}
await b.close();
