"""Lokala stickprov på slutfilen. Tider är uppskattningar. En signal är inte en smakdom."""
from __future__ import annotations

import ast
import math
import subprocess
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np

SR = 24000


def _raw(path, *args, start=0, seconds=None):
    return subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-threads", "2", "-ss", str(start), "-i", str(path),
        *(["-t", str(seconds)] if seconds else []), *args, "pipe:1",
    ], stderr=subprocess.PIPE, timeout=100)


def _frames(path, w, h, seconds, *, start=0, color=False, fps=12):
    pix = "rgb24" if color else "gray"
    data = _raw(path, "-an", "-vf", f"fps={fps},scale={w}:{h}", "-pix_fmt", pix,
                "-f", "rawvideo", start=start, seconds=seconds)
    return np.frombuffer(data, "u1").reshape((-1, h, w, 3) if color else (-1, h, w))


def _audio(path, seconds, start=0):
    return np.frombuffer(_raw(path, "-vn", "-ar", str(SR), "-ac", "1", "-f", "f32le",
                              start=start, seconds=seconds), "<f4")


def _match(signal, clip):
    """Normaliserad korskorrelation. Behåll sampleprecision även vid låg volym."""
    if not len(clip) or len(signal) < len(clip):
        raise ValueError("För kort ljud för jämförelsen")
    signal = signal.astype(float)
    clip = clip.astype(float) - clip.mean()
    n = 1 << (len(signal) + len(clip) - 2).bit_length()
    sums = np.r_[0, np.cumsum(signal * signal)]
    norm = np.sqrt((sums[len(clip):] - sums[:-len(clip)]) * (clip @ clip)).clip(min=1e-8)
    corr = np.fft.irfft(np.fft.rfft(signal, n) * np.conj(np.fft.rfft(clip, n)), n)[:len(norm)] / norm
    pos = int(np.argmax(corr))
    return float(corr[pos]), pos


def tickprofil(signal, ref):
    """Psst-stoppurets första slag och period enligt audio_psst.py. Jämför anslag med efterklang."""
    if len(signal) < SR or len(ref) < 6 * SR:
        return None
    clips, matches = [], []
    for i in range(24):
        start = round((.6047 + .19919 * i) * SR)
        clip = ref[start:start + 960]
        clips.append(clip)
        matches.append(_match(signal, clip))
    offsets = np.array([pos / SR - i * .19919 for i, (_, pos) in enumerate(matches)])
    offset = np.median(offsets)
    gains = []
    for i, (strength, pos) in enumerate(matches):
        if strength < .32 or abs(offsets[i] - offset) > .002:
            continue
        ratios = []
        for lo, hi in [(0, 360), (360, 930)]:
            x = clips[i][lo:hi]
            ratios.append((signal[pos + lo:pos + hi] @ x) / max(float(x @ x), 1e-9))
        gains.append(ratios)
    if len(gains) < 8:
        return None
    attack, tail = np.median(gains, axis=0)
    if attack <= 0 or tail <= 0:
        return None
    return len(gains), round(20 * math.log10(tail / attack), 1)


def _tick(path, work):
    # Jämför bara när Psst uttryckligen efterfrågats. Ljudfilen ger vågformen, tidigare mix ger balansen.
    psst = work / "gk-psst"
    ref = _audio(psst / "sfx/stoppur-tickande.mp3", 7)
    original = tickprofil(_audio(psst / "versioner/v20/film-9x16.mp4", 6), ref)
    current = tickprofil(_audio(path, 6), ref)
    if not original or not current:
        return "okänt", "Ingen säker match mot Psst-stoppuret under första sex sekunderna. Lyssna på ljudvalet."
    delta = current[1] - original[1]
    return ("risk" if abs(delta) > 4 else "mätt",
            f"{current[0]} tick matchar Psst. Efterklangen relativt anslaget avviker {delta:+.1f} dB.")


def _gold_gap(rgb, upper, lower):
    """Radprofil för guldfärgad rubrik. Mät bara när tre trösklar ger samma resultat."""
    left, right = min(upper[0], lower[0]), max(upper[2], lower[2])
    top, bottom = (upper[1] + upper[3]) // 2, (lower[1] + lower[3]) // 2
    r, g, b = rgb[top:bottom, left:right].astype("i2").transpose(2, 0, 1)
    if not r.size:
        return None
    gaps = []
    for level in (140, 160, 180):
        rows = ((r > level) & (r > g + 8) & (g > b + 20)).mean(axis=1)
        if min(rows[0], rows[-1]) < .12:
            return None
        spans = np.flatnonzero(np.diff(np.r_[False, rows < .006, False].astype(int))).reshape(-1, 2)
        gaps.append(max((int(y - x) for x, y in spans), default=0))
    return max(gaps) if max(gaps) - min(gaps) <= 3 else None


def _rubriker(path, qa, w, h):
    def key(row):
        return "".join(c for c in unicodedata.normalize("NFD", row["text"].upper()) if c.isalnum())

    times, pairs = defaultdict(list), defaultdict(list)
    for row in qa.get("texter", []):
        box = row["box"]
        if 0 <= box[0] < box[2] <= w and 0 <= box[1] < box[3] <= h:
            times[row["t"]].append(row)
    for t, rows in times.items():
        rows.sort(key=lambda r: r["box"][1])
        for a, b in zip(rows, rows[1:]):
            if (b["box"][1] - a["box"][3] < .05 * w and b["box"][1] > a["box"][1]
                    and min(a["box"][2], b["box"][2]) > max(a["box"][0], b["box"][0])):
                pairs[key(a), key(b)].append((t, a["box"], b["box"], (a["text"], b["text"])))
    for samples in sorted(pairs.values(), key=len, reverse=True)[:6]:
        t, upper, lower, labels = samples[len(samples) // 2]
        rgb = _frames(path, w, h, .24, start=t, color=True, fps=5)
        from .filmtext import pixel_gap
        gap = pixel_gap(rgb[0], upper, lower) if len(rgb) else None
        if gap is None and len(rgb):
            gap = _gold_gap(rgb[0], upper, lower)
        if gap is None:
            yield "okänt", f"{t:g} s · kunde inte skilja textraderna från bakgrunden."
        if gap is not None:
            yield ("risk" if gap < 20 * w / 1080 else "mätt",
                   f"{t:g} s · {' / '.join(labels)} · cirka {gap} px fri höjd mellan textraderna.")


def _svep(path, aspect):
    h = round(192 * aspect)
    rgb = _frames(path, 192, h, 15, color=True)[:, int(h * .36):int(h * .78)]
    r, g, b = rgb.astype("i2").transpose(3, 0, 1, 2)
    if not len(rgb):
        return "okänt", "Ingen bild kunde läsas."
    hits = []
    for i, mask in enumerate((r > 150) & (r - g > 60) & (r - b > 55)):
        if mask.sum(0).max() < .18 * h:
            hits = []
            continue
        hits.append((i / 12, float(np.nonzero(mask)[1].mean())))
        if len(hits) >= 5 and abs(hits[-1][1] - hits[0][1]) > 48:
            return "risk", f"Röd linje sveper över kartan från cirka {hits[0][0]:.1f} s."
    return "mätt", "Inget brett rött svep upptäckt på kartan under de första 15 sekunderna."


def _telefon(path, aspect):
    w = 480 if aspect < 1 else 270
    h = round(w * aspect)
    bounds = []
    for frame in _frames(path, w, h, 60):
        x = np.nonzero(np.mean(frame[int(.31*h):int(.73*h)] > 155, axis=0) > .55)[0]
        bounds.append((x[0], x[-1]) if len(x) > w * .15 else (-1, -1))
    if len(bounds) < 3:
        return "okänt", "För få rutor för att spåra skärmen."
    edges = np.array(bounds, dtype=float)
    d = np.diff(edges, axis=0)
    valid = (edges[1:, 0] > 0) & (edges[:-1, 0] > 0) & (np.max(abs(d), axis=1) < .05 * w)
    if valid.mean() < .5:
        return "okänt", "Den ljusa skärmen gick inte att följa säkert."
    mid = d.mean(1)
    jumps = np.flatnonzero((mid[1:] * mid[:-1] < 0) & (np.minimum(abs(mid[1:]), abs(mid[:-1])) >= 2)
                           & valid[1:] & valid[:-1])
    times = ", ".join(f"{(i+1)/12:.1f} s" for i in jumps[:4])
    return ("risk" if len(jumps) >= 3 else "mätt",
            f"Skärmens ljusa yta spårad i {valid.mean():.0%} av urvalet. {len(jumps)} snabba riktningsbyten. {times}")


def _kort(source):
    """Skilj kort i omloppsbanan från t.ex. ett separat animerat slutkort."""
    tree = ast.parse(source.read_text(encoding="utf-8-sig"))
    loops = [n for n in ast.walk(tree) if isinstance(n, ast.For) and any(
        isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == "ring_lage" for c in ast.walk(n))]
    if not loops:
        return "okänt", "Kunde inte identifiera kortringens rörelse i byggkoden."
    loop = min(loops, key=lambda n: n.end_lineno - n.lineno)
    props = {n.args[0].value for n in ast.walk(loop) if isinstance(n, ast.Call) and
             isinstance(n.func, ast.Attribute) and n.func.attr == "keyframe_insert" and n.args
             and isinstance(n.args[0], ast.Constant)}
    if {"color", "scale"} <= props:
        return "risk", "Byggkoden ändrar kortens färg eller opacitet och storlek i omloppsbanan. Kontrollera försvinnanden."
    return "mätt", "Ingen samtidig animering av kortens färg och skala i omloppsbanans kod."


def _kopp(path, fx):
    """Specialprov för det låsta makrot ovanifrån i 9:16. Jämför sista rörelse med tydliga efterslag."""
    sound = _audio(path, 15)
    reference = _audio(fx, 2)
    strength, pos = _match(sound, reference[9120:13440])  # 0,38–0,56 s i boll-i-hal.wav
    if strength < .6 or pos < SR or pos + SR > len(sound):
        return "okänt", "Ingen säker träff på koppljudet."
    start = pos / SR - .6
    pixels = _raw(path, "-an", "-vf", "fps=30,crop=440:440:320:940", "-pix_fmt", "rgb24",
                  "-f", "rawvideo", start=start, seconds=1.6)
    r, g, b = np.frombuffer(pixels, "u1").reshape(-1, 440, 440, 3).astype("i2").transpose(3, 0, 1, 2)
    mask = (r > 140) & (g > 120) & (b > 120) & (abs(r-g) < 45) & (abs(g-b) < 45)
    y, x = np.ogrid[:440, :440]
    mask[:, ((x-220)**2 + (y-215)**2) > 180**2] = False
    if len(mask) < 45 or mask.sum((1, 2)).min() < 500:
        return "okänt", "Bollen gick inte att följa genom nedslaget."
    xy = np.array([(x.mean(), y.mean()) for y, x in map(np.nonzero, mask)])
    moves = np.flatnonzero(np.linalg.norm(np.diff(xy, axis=0), axis=1) > 1.5)
    if not len(moves) or np.ptp(xy, axis=0).max() < 15:
        return "okänt", "Ingen säker bollrörelse i koppen."
    last = start + (moves[-1]+1)/30
    hits = []
    for i in range(10):
        k, offset = 9120 + 1920*i, pos + 1920*i
        clip = reference[k:k+1920]
        if len(clip) == 1920 and np.mean(clip**2) > 1e-5 and _match(sound[offset-96:offset+2016], clip)[0] > .5:
            hits.append(offset / SR)
    if not hits:
        return "okänt", "Kunde inte urskilja slag i ljudeffekten."
    return ("risk" if hits[-1] > last + .12 else "mätt",
            f"Sista spårade bollrörelse cirka {last:.2f} s. Sista tydliga ljudmatch cirka {hits[-1]:.2f} s.")


def mat(path: Path, qa: dict, context: str):
    from .filmprov import probe

    info = probe(path)
    w, h = info["bredd"], info["hojd"]
    context = context.lower()
    rows = []

    def check(label, fn, *args):
        try:
            level, message = fn(*args)
        except Exception as exc:
            level, message = "okänt", f"Kontroll saknas ({type(exc).__name__})."
        rows.append({"prov": label, "niva": level, "text": message})

    def ljud():
        duration = min(info["sekunder"], 120)
        audio = _audio(path, duration)
        if not len(audio):
            return "okänt", "Kunde inte läsa ljudet."
        if np.max(abs(audio)) < .0001:
            return "risk", f"Ljudspåret är nästan tyst under de första {duration:.1f} s."
        return "mätt", f"Ljudsignal finns i urvalet 0–{duration:.1f} s."

    film = path.parents[2]
    if info["ljudspar"]:
        check("Ljud", ljud)
        if "psst" in context and any(word in context for word in ("tick", "stoppur")):
            check("Stoppur", _tick, path, film.parent)
        if (w, h) == (1080, 1920) and "ovanifrån" in context and "kopp" in context:
            fx = film / "sfx/boll-i-hal.wav"
            if fx.exists():
                check("Koppljud", _kopp, path, fx)
    else:
        rows.append({"prov": "Ljud", "niva": "okänt", "text": "Inget ljudspår i filmen."})
    if w*h <= 4096*2160:
        from .filmtext import layers
        folder = path.parent / "kalla/lager" / f"{w//math.gcd(w,h)}x{h//math.gcd(w,h)}" / "rader"
        try:
            for level, msg in layers(folder, w, h):
                rows.append({"prov": "Textlager", "niva": level, "text": msg})
        except (OSError, ValueError):
            rows.append({"prov": "Textlager", "niva": "okänt", "text": "Oläsbara textlager."})
    if qa.get("texter") and w*h <= 4096*2160:
        try:
            for level, msg in _rubriker(path, qa, w, h):
                rows.append({"prov": "Radavstånd", "niva": level, "text": msg})
        except Exception as exc:
            rows.append({"prov": "Radavstånd", "niva": "okänt", "text": f"Mätning saknas ({type(exc).__name__})."})
    if .4 <= h/w <= 2.5:
        if any(word in context for word in ("väder", "prognos", "varmfront")):
            check("Karta", _svep, path, h/w)
        if any(word in context for word in ("telefon", "mobilen", "iphone")) and any(
                word in context for word in ("demo", "instruktion", "appfilm", "ladda ner appen")):
            check("Skärmrörelse", _telefon, path, h/w)
    try:
        from .filmrorelse import inspect
        for label, level, message in inspect(path, info, _frames, _audio, SR):
            rows.append({"prov": label, "niva": level, "text": message})
    except Exception as exc:
        rows.append({"prov": "Rörelse och ljud", "niva": "okänt", "text": f"Mätning saknas ({type(exc).__name__})."})
    source = path.parent / "kalla/scen_blender.py"
    if source.is_file():
        check("Kortens rörelse", _kort, source)
    return rows
