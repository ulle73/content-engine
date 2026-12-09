"""Officiella SVG-loggor (material/logos-svg, hämtade 2026-12-02 från företagens egna sajter) -> src/assets/logos-v2/.
Benifex: svart text -> vit. Söderberg & Partners: grå text -> vit. Edenred: vit fyllning i cirkeln bakom de utstansade
bokstäverna (som på edenred.se). Epassi oförändrad. PNG 1400 px breda, renderade av material/svg_till_png.mjs."""
from PIL import Image
import numpy as np, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
src, out = 'material/logos-svg/png/', 'src/assets/logos-v2/'; os.makedirs(out, exist_ok=True)
def trim(im, pad=6):
    a = np.array(im)[..., 3]; ys, xs = np.nonzero(a > 8)
    return im.crop((max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad + 1, im.width), min(ys.max() + pad + 1, im.height)))
for n in ['epassi', 'benifex', 'soderberg-partners']:
    trim(Image.open(src + n + '.png').convert('RGBA')).save(out + n + '.png')
a = np.array(Image.open(src + 'edenred.png').convert('RGBA')).astype(float); h, w = a.shape[:2]
r, g, al = a[..., 0], a[..., 1], a[..., 3]
ys, xs = np.nonzero((al > 128) & (r > 180) & (g < 120))
# cirkeln: de kolumner där det röda når högst/lägst = cirkelns topp och botten
cols = xs < xs.min() + 0.6 * (xs.max() - xs.min())
y0, y1 = ys[cols].min(), ys[cols].max(); R = (y1 - y0) / 2; cy = (y0 + y1) / 2; cx = xs.min() + R
YY, XX = np.mgrid[0:h, 0:w]; disk = (XX - cx) ** 2 + (YY - cy) ** 2 <= (R - 1) ** 2
alf = (al / 255.0)[..., None]; rgb = a[..., :3] * alf + 255 * (1 - alf)
m = disk & (al < 250)
a[..., :3] = np.where(m[..., None], rgb, a[..., :3]); a[..., 3] = np.where(m, 255, a[..., 3])
trim(Image.fromarray(a.astype(np.uint8), 'RGBA')).save(out + 'edenred.png')
print({n: Image.open(out + n + '.png').size for n in ['epassi', 'benifex', 'soderberg-partners', 'edenred']}, 'cirkel', round(cx), round(cy), round(R))
