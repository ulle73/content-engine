"""Gör tryckmaskerna (svartvita PNG) som Blender-skriptet läser. Kör med projektets .venv."""
import json, os
import numpy as np
from PIL import Image
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

# Titleist-skript + siffra ur referensfotot (bollens cirkel i fotot anpassad mot konturen)
ref = np.asarray(Image.open(os.path.join(A, "titleist-ref.webp")).convert("RGBA")).astype(np.float32) / 255
H, W = ref.shape[:2]
CX, CY, CR = 626.81, 588.58, 555.06
lum = ref[..., :3].mean(-1)
yy, xx = np.mgrid[0:H, 0:W]
inside = np.hypot(xx - CX, yy - CY) < 0.62 * CR
tm = np.clip((0.50 - lum) / 0.20, 0, 1) * (ref[..., 3] > 0.8) * inside
Image.fromarray((tm * 255).round().astype(np.uint8)).save(os.path.join(A, "tryck_titleist.png"))

# GK-loggan: alfakanalen är tryckytan
logo = np.asarray(Image.open(os.path.join(A, "gk-logo.webp")).convert("RGBA")).astype(np.float32) / 255
al = logo[..., 3]
ys, xs = np.nonzero(al > 0.04); pad = 12
y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad + 1, al.shape[0])
x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad + 1, al.shape[1])
crop = al[y0:y1, x0:x1]
Image.fromarray((crop * 255).round().astype(np.uint8)).save(os.path.join(A, "tryck_gk.png"))
gold = logo[..., :3][al > 0.9].mean(0)
meta = {"titleist": {"W": W, "H": H, "cx": CX, "cy": CY, "r": CR},
        "gk": {"aspect": crop.shape[1] / crop.shape[0], "gold_srgb": [float(c) for c in gold]}}
json.dump(meta, open(os.path.join(A, "tryck.json"), "w"), indent=1)
print(meta, float(tm.sum()), float(crop.sum()))
