"""Motion and sound cues measured independently on the exported timeline."""
from collections import defaultdict

import numpy as np
from scipy import ndimage

FPS = 24


def onsets(signal, sr):
    # Positive energy changes in 5 ms windows. Suppress continuous music and nearby echoes.
    step = sr // 200
    if len(signal) < step * 6:
        return np.array([])
    rms = np.sqrt(np.mean(signal[:len(signal)//step*step].reshape(-1, step).astype(float)**2, axis=1))
    rising = np.maximum(0, np.diff(rms, prepend=rms[0]))
    peaks = (rising == ndimage.maximum_filter1d(rising, 31)) & (rising > max(.003, np.percentile(rising, 96) * 1.6))
    return np.flatnonzero(peaks) / 200


def pairs(events, sounds, radius=.35):
    """Reject ambiguous matches in either direction. A transient is not proof of intent."""
    events = np.asarray(events)
    sounds = np.asarray(sounds)
    close = abs(events[:, None] - sounds[None, :]) <= radius
    return [(round(float(events[i]), 3), round(float(sounds[j] - events[i]) * 1000))
            for i, j in zip(*np.where(close)) if close[i].sum() == close[:, j].sum() == 1]


def track(frames, fps=FPS):
    """Associate compact changes against a local background. Break tracks on cuts or ambiguity."""
    traces = defaultdict(list)
    if len(frames) < 6:
        return [], []
    h, w = frames.shape[1:]
    bg = np.median(frames[::3], axis=0).astype("i2")
    delta = abs(np.diff(frames.astype("i2"), axis=0)).mean(axis=(1, 2))
    hits = list((np.flatnonzero((delta > max(5, 4*np.median(delta))) &
                                (delta == ndimage.maximum_filter1d(delta, 7))) + 1) / fps)
    prev = {}
    serial = 0
    for i, f in enumerate(frames):
        mask = abs(f-bg) > 32
        if mask.mean() > .32 or (i and delta[i-1] > 28):
            prev = {}
            continue
        labels, _ = ndimage.label(ndimage.binary_closing(mask, iterations=1))
        sizes = np.bincount(labels.ravel())
        boxes = []
        for j, (ys, xs) in enumerate(ndimage.find_objects(labels), 1):
            width, height = xs.stop-xs.start, ys.stop-ys.start
            if (min(width, height) >= 3 and sizes[j] >= max(12, .32*width*height)
                    and width*height <= w*h*.26):
                boxes.append(((xs.start+xs.stop)/2, (ys.start+ys.stop)/2, (width*height)**.5))
        if len(boxes) > 10:
            prev = {}
            continue
        following = {}
        for x, y, d in boxes:
            near = [k for k, (u, v, size) in prev.items()
                    if .45 < d/size < 2.2 and np.hypot(u-x, v-y) < max(7, 1.4*size)]
            if len(near) == 1 and near[0] not in following:
                ident = near[0]
            else:
                serial += 1
                ident = serial
            following[ident] = (x, y, d)
        prev = following
        for ident, box in prev.items():
            traces[ident].append((i, *box))
    rows = []
    for trace in traces.values():
        if len(trace) < 6:
            continue
        t, x, y, d = np.asarray(trace).T
        if max(np.ptp(x), np.ptp(y)) < 3 and np.ptp(d) < 4:
            continue
        speed = np.hypot(np.diff(x), np.diff(y))
        # Change of direction or abrupt stop at frame i.
        dx, dy = np.diff(x), np.diff(y)
        turns = (dx[1:]*dx[:-1] + dy[1:]*dy[:-1] < -.25*speed[:-1]*speed[1:]) | (speed[1:] < .25*speed[:-1])
        for k in np.flatnonzero(turns & (speed[:-1] > np.maximum(2, .12*d[1:-1]))) + 1:
            hits.append(t[k] / fps)
        risks = []
        if np.max(abs(np.diff(np.log(d)))) > .43:
            risks.append("snabbt skalbyte")
        if max(speed) > max(6, np.median(speed)*4, np.median(d)*.7):
            risks.append("positionshopp")
        last = int(t[-1])
        if (last < len(frames)-3 and min(x[-1], w-x[-1], y[-1], h-y[-1]) > d[-1]
                and delta[last] < 4 and d[-1] > 6 and
                np.mean(abs(frames[last+1, int(y[-1])-2:int(y[-1])+3, int(x[-1])-2:int(x[-1])+3].astype(float)
                            - bg[int(y[-1])-2:int(y[-1])+3, int(x[-1])-2:int(x[-1])+3])) < 10):
            risks.append("spåret upphör mitt i bild")
        rows.append(dict(start=float(t[0]/fps), slut=float(t[-1]/fps), risk=risks,
                         xy=[round(float(x[-1]/w), 2), round(float(y[-1]/h), 2)], skala=round(d[-1]/d[0], 2),
                         fart=round(float(np.max(speed)*fps/w), 2)))
    return rows, hits


def inspect(path, info, frames, sound, sr):
    length = min(120, info["sekunder"])
    h = max(48, int(192 * info["hojd"] / info["bredd"]))
    if h > 512:
        yield "Objekt", "okänt", "Format utanför mätområdet."
        return
    traces, events = [], []
    for offset in range(0, int(np.ceil(length)), 3):
        part = frames(path, 192, h, min(3, length-offset), start=offset, fps=FPS)
        rows, hits = track(part)
        for row in rows:
            row["start"] += offset
            row["slut"] += offset
            traces.append(row)
        events.extend(offset + float(t) for t in hits)
    if not traces:
        yield "Objekt", "okänt", "Inget stabilt objektspår. Kontrollera rörelsen visuellt."
    for r in sorted(traces, key=lambda a: (not a["risk"], a["start"]-a["slut"]))[:5]:
        text = (f"{r['start']:.2f}–{r['slut']:.2f} s · spår till {r['xy']} i bildandelar, "
                f"skala ×{r['skala']}, max {r['fart']} bildbredder/s.")
        yield "Objekt", "risk" if r["risk"] else "mätt", text + " " + ", ".join(r["risk"])
    if info["ljudspar"]:
        distinct = []
        for t in sorted(events):
            if not distinct or t-distinct[-1] > 2/FPS:
                distinct.append(t)
        matches = pairs(distinct, onsets(sound(path, length), sr))
        if not matches:
            yield "Ljudsynk", "okänt", "Inga entydiga par av rörelse och ljudanslag."
        for t, ms in sorted(matches, key=lambda a: -abs(a[1]))[:6]:
            yield "Ljudsynk", "risk" if abs(ms) >= 125 else "mätt", (
                f"{t:g} s · möjligt ljudanslag {ms:+d} ms från bildhändelse (±42 ms). Kontrollera avsikten.")
