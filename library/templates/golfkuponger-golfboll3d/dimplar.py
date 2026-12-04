"""Tetraedriskt dimpelmönster som Pro V1: 388 dimplar, tre storlekar, tät packning.

388 = 4 (en dimpel i varje tetraederhörn) + 32 banor x 12 (tetraedergruppens 12 rotationer).
Dimplarna blåses upp tills de ligger kant i kant med en smal ås emellan (jamming), med
samma mönster i alla fyra sfäriska trianglar. Resultat: assets/dimplar.json.

Kör: .venv/Scripts/python.exe library/templates/golfkuponger-golfboll3d/dimplar.py [seed]  (seed 7 = godkänt mönster)
"""
import json, math, os, sys
import numpy as np

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 7)


def rot(axis, ang):
    a = np.asarray(axis, float); a /= np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


G = [np.eye(3)]
for d in [(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]:
    G += [rot(d, 2 * math.pi / 3), rot(d, -2 * math.pi / 3)]
G += [rot(ax, math.pi) for ax in [(1, 0, 0), (0, 1, 0), (0, 0, 1)]]
G = np.array(G)  # 12 x 3 x 3

VERT = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)], float) / math.sqrt(3)

# storleksklasser per bana (relativ radie). 32 banor: 22 stora, 7 mellan, 3 små; hörnen = mellan.
SIZES = np.array([1.0] * 22 + [0.87] * 7 + [0.74] * 3)
VERT_SIZE = 0.87
NORB = len(SIZES)
GAP = 0.0035   # ås mellan dimplar, i radianer (~0,07 mm på var sida)


def expand(reps):
    pts = np.einsum("gij,kj->kgi", G, reps).reshape(-1, 3)   # bana k, rotation g
    return np.vstack([pts, VERT])


radius_rel = np.concatenate([np.repeat(SIZES, 12), [VERT_SIZE] * 4])
reps = rng.normal(size=(NORB, 3)); reps /= np.linalg.norm(reps, axis=1, keepdims=True)

s = 0.06
best = None
for it in range(6000):
    P = expand(reps)
    D = np.clip(P @ P.T, -1, 1)
    ang = np.arccos(D) + np.eye(len(P)) * 10
    R = s * radius_rel
    need = R[:, None] + R[None, :] + GAP
    ov = np.clip(need - ang, 0, None)
    # riktning bort från grannen, i tangentplanet
    diff = P[:, None, :] - P[None, :, :]
    tang = diff - (diff * P[:, None, :]).sum(-1, keepdims=True) * P[:, None, :]
    tang /= np.linalg.norm(tang, axis=-1, keepdims=True) + 1e-12
    F = (ov[..., None] * tang).sum(1)
    # svag långdistansrepulsion så att luckor fylls jämnt
    F += 2e-4 * (tang / (ang[..., None] ** 2)).sum(1) * (it < 1500)
    # symmetrisera: medelvärde av G^T F över banans 12 kopior
    Fo = F[: NORB * 12].reshape(NORB, 12, 3)
    Frep = np.einsum("gji,kgj->ki", G, Fo) / 12
    reps += 0.5 * Frep
    reps /= np.linalg.norm(reps, axis=1, keepdims=True)
    mo = ov.max()
    if mo < 0.002 * s:
        s *= 1.0015
        if best is None or s > best[0]:
            best = (s, reps.copy())
    else:
        s *= 0.9997

s, reps = best
P = expand(reps)
R = s * radius_rel
ang = np.arccos(np.clip(P @ P.T, -1, 1)) + np.eye(len(P)) * 10
slack = (ang - R[:, None] - R[None, :]).min()
cover = (2 * math.pi * (1 - np.cos(R))).sum() / (4 * math.pi)
Rb = 42.672 / 2
print(f"dimplar {len(P)}  diametrar {sorted(set(np.round(2 * R * Rb, 2)))} mm  täckning {cover:.1%}  minsta ås {slack * Rb:.3f} mm")
out = {"centers": P.round(6).tolist(), "radius": R.round(6).tolist(),
       "note": "tetraedriskt, 388 dimplar, radie i radianer på enhetssfär"}
json.dump(out, open(os.path.join(ASSETS, "dimplar.json"), "w"))
