"""Cross-check frozen alpha layers and OCR regions of the final export."""
import numpy as np
from PIL import Image
from scipy import ndimage

from scripts.qa_textrader import grupper, luft


def layers(folder, w, h):
    if not folder.is_dir():
        return
    for name, paths in grupper([folder]).items():
        previous = None
        for path in paths:
            with Image.open(path) as im:
                if im.size != (w, h) or "A" not in im.getbands():
                    yield "okänt", f"{path.name} saknar matchande textlager."
                    previous = None
                    continue
                mask = np.array(im.getchannel("A")) > 128
            if previous is not None:
                gap, x = luft(previous, mask)
                if gap is not None:
                    yield "risk" if gap < 20*w/1080 else "mätt", (
                        f"Lager {name} vid {path.stem} · {gap} px luft vid x={x}.")
            previous = mask


def ink(rgb, box):
    """Estimate flat foreground colour from repeated strokes, abstain on busy backgrounds."""
    left, top, right, bottom = map(int, box)
    crop = rgb[top:bottom, left:right].astype("i2")
    if min(crop.shape[:2]) < 8:
        return
    center = crop[len(crop)//3:2*len(crop)//3]
    # The most frequent quantised colours are candidates, never assume white or gold.
    codes = (center[:, :, 0]//16)*256 + (center[:, :, 1]//16)*16 + center[:, :, 2]//16
    for code in np.bincount(codes.ravel(), minlength=4096).argsort()[-6:][::-1]:
        if (codes == code).mean() < .045:
            continue
        colour = np.median(center[codes == code], axis=0)
        distance = np.max(abs(crop-colour), axis=2)
        mask = distance <= 32
        if not .065 < mask.mean() < .6:
            continue
        border = np.concatenate((mask[:, 0], mask[:, -1], mask[0], mask[-1]))
        if border.mean() > .2:
            continue
        labels, n = ndimage.label(mask)
        if not 2 <= n <= crop.shape[1]:
            continue
        sizes = np.bincount(labels.ravel())
        letters = (labels != 0) & (sizes[labels] >= max(6, len(mask)*.35))
        if (letters.sum(0) > 0).mean() < .25 or letters.sum() < .7*mask.sum():
            continue
        return distance


def pixel_gap(rgb, upper, lower):
    """Estimate uncertainty using three thresholds on each row independently."""
    boxes = (upper, lower)
    distances = [ink(rgb, box) for box in boxes]
    if any(d is None for d in distances):
        return None
    left, right = min(b[0] for b in boxes), max(b[2] for b in boxes)
    top, bottom = upper[1], lower[3]
    if bottom <= upper[3] or top >= lower[1]:
        return None
    gaps = []
    for threshold in (24, 32, 40):
        masks = []
        for (x, y, x1, y1), distance in zip(boxes, distances):
            mask = np.zeros((bottom-top, right-left), bool)
            region = distance <= threshold
            labels, _ = ndimage.label(region)
            keep = np.bincount(labels.ravel())[labels] >= max(6, len(region)*.35)
            mask[y-top:y1-top, x-left:x1-left] = region & keep
            masks.append(mask)
        gap, _ = luft(*masks)
        if gap is None:
            return None
        gaps.append(gap)
    return gaps[1] if max(gaps)-min(gaps) <= 3 else None
