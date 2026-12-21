// Sample only the chosen interval in the project's existing scene.
import { launch } from '../.claude/skills/animate/tools/pw.mjs';
import { pathToFileURL } from 'node:url';
import { once } from 'node:events';

const [file, start, end] = process.argv.slice(2);
const browser = await launch();
try {
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 },
    deviceScaleFactor: 0.5, serviceWorkers: 'block' });
  await page.route('**/*', route => /^(file|data|blob):/.test(route.request().url())
    ? route.continue() : route.abort());
  await page.goto(pathToFileURL(file).href);
  await page.evaluate(() => window.SCENE.ready);
  if (await page.evaluate(t => SCENE.duration < t || !!window.__CONFIG_FEL?.length, Number(end)))
    throw Error('Kontrollera scenens längd och konfiguration');
  const stage = page.locator('#stage');
  for (let i = 0; i < Math.round((end - start) * 24); i++) {
    await page.evaluate(t => SCENE.renderAt(t), Number(start) + i / 24);
    const frame = await stage.screenshot({ type: 'jpeg', quality: 92 });
    if (!process.stdout.write(frame)) await once(process.stdout, 'drain');
  }
} finally {
  await browser.close();
}
