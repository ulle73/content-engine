"""Lägger RGBA-renderingar på ljusgrå bakgrund och gör ett kontaktark."""
import sys, glob, os
from PIL import Image
d = sys.argv[1]; files = sorted(glob.glob(os.path.join(d, "*.png")))
files = [f for f in files if not os.path.basename(f).startswith("_")]
ims = []
for f in files:
    im = Image.open(f).convert("RGBA")
    bg = Image.new("RGBA", im.size, (236, 238, 241, 255)); bg.alpha_composite(im)
    bg.convert("RGB").save(os.path.join(d, "_" + os.path.basename(f)[:-4] + ".jpg"), quality=92)
    ims.append(bg.convert("RGB"))
w, h = ims[0].size; cols = min(len(ims), 4); rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (w * cols, h * rows), (236, 238, 241))
for i, im in enumerate(ims):
    sheet.paste(im.resize((w, h)), ((i % cols) * w, (i // cols) * h))
sheet.save(os.path.join(d, "_ark.jpg"), quality=90); print(files)
