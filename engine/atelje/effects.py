"""Lokala original, isolerat ljud och transparent lager vid träffen."""

import json
import subprocess
from fractions import Fraction

from PIL import Image, ImageDraw

from . import art
from .local import save, va

INPUT = ["-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm,wav,mp3,flac,ogg,aac"]


def ff(*args):
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-y",
            "-filter_complex_threads",
            "2",
            "-filter_threads",
            "2",
            *map(str, args),
        ],
        check=True,
        timeout=600,
    )


def probe(path):
    raw = subprocess.check_output(
        ["ffprobe", "-v", "error", *INPUT, "-show_streams", "-show_format", "-of", "json", str(path)], timeout=30
    )
    return json.loads(raw)


def prepare(folder, source, impact, start, end, sound=None, beat=0, layer=None, polygon=None):
    info = probe(source)
    videos = [s for s in info["streams"] if s["codec_type"] == "video"]
    duration = float(info["format"].get("duration", 0))
    if not videos or not 0 <= impact < duration <= 180 or not 0 <= start <= 1 or not 0 <= end <= 1:
        raise ValueError("Använd ett klipp på högst 180 sekunder. Träffen måste ligga inom klippet.")
    stream = videos[0]
    fps = float(Fraction(stream["avg_frame_rate"]))
    if not 1 <= fps <= 240 or stream["width"] * stream["height"] > 4096 * 2304:
        raise ValueError("Välj högst 4K och 240 bilder per sekund.")
    # Keep a maximum of two seconds of anticipation and freeze at contact.
    frame = round(impact * 30)
    first = max(0, frame - 60)
    onset = (frame - first) / 30
    length = onset + 1
    t = f"min(t/{max(0.001, impact)},1)"
    x = f"iw*({start}+({end - start})*({t})*({t})*(3-2*({t})))-ow/2"
    camera = (
        f"fps=30,crop='min(iw,ih*9/16)':'min(ih,iw*16/9)':'{x}':(ih-oh)/2,"
        f"trim=start_frame={first}:end_frame={frame + 1},setpts=PTS-STARTPTS,scale=1080:1920,setsar=1,"
        "tpad=stop_mode=clone:stop_duration=1"
    )
    if sound:
        audio_info = probe(sound)
        if not 0 <= beat < float(audio_info["format"]["duration"]) <= 180:
            raise ValueError("Ange träffen i den separata ljudfilen.")
    elif any(s["codec_type"] == "audio" for s in info["streams"]):
        sound, beat = source, impact
    if sound:
        delta = onset - beat
        ff(
            *INPUT,
            "-i",
            sound,
            "-vn",
            "-af",
            f"atrim=start={max(0, -delta)},asetpts=PTS-STARTPTS,adelay={max(0, round(delta * 1000))}:all=1,apad",
            "-ar",
            48000,
            "-ac",
            2,
            "-t",
            length,
            folder / "ljud.wav",
        )
    audio = ["-i", folder / "ljud.wav"] if sound else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    ff(
        *INPUT,
        "-i",
        source,
        *audio,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-vf",
        camera,
        "-t",
        length,
        "-c:v",
        "libx264",
        "-threads",
        3,
        "-preset",
        "fast",
        "-crf",
        15,
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-movflags",
        "+faststart",
        folder / "klipp.mp4",
    )
    ff("-ss", onset, "-i", folder / "klipp.mp4", "-frames:v", 1, folder / "traff.png")
    with Image.open(folder / "traff.png") as bg:
        if layer:
            with Image.open(layer) as im:
                if im.size != bg.size or im.format != "PNG" or "A" not in im.getbands():
                    raise ValueError("Lagret ska vara en frilagd PNG på 1080 × 1920.")
                subject = im.convert("RGBA")
        elif polygon:
            mask = Image.new("L", bg.size)
            ImageDraw.Draw(mask).polygon([(round(x * 1080), round(y * 1920)) for x, y in polygon], fill=255)
            subject = bg.convert("RGBA")
            subject.putalpha(mask)
        else:
            subject = None
        if subject:
            if subject.getchannel("A").getextrema() != (0, 255):
                raise ValueError("Markera både motiv och bakgrund.")
            subject.save(folder / "motiv.png")
    data = {
        "source_hash": va.sha256(source),
        "fps": fps,
        "impact": impact,
        "start": start,
        "end": end,
        "frame30": frame - first,
        "onset": onset,
        "duration": length,
        "sound": bool(sound),
        "beat": beat,
        "layer": bool(subject),
    }
    save(folder / "tajming.json", data)
    return data


def overlay(folder, dest, text):
    """Rubriken framför motivet så att bokstäver aldrig skyms."""
    result = Image.new("RGBA", (1080, 1920))
    if text:
        f, lines = art.lines(text, 112, 715)
        pen = ImageDraw.Draw(result)
        for i, line in enumerate(lines):
            pen.text((540, 935 + i * 126), line, "white", font=f, anchor="mt", stroke_width=4, stroke_fill=art.INK)
    result.save(dest)


def cutout(folder, points):
    from .local import read

    if (
        not isinstance(points, list)
        or not 3 <= len(points) <= 3000
        or not all(
            isinstance(p, list) and len(p) == 2 and all(isinstance(x, (int, float)) and 0 <= x <= 1 for x in p)
            for p in points
        )
    ):
        raise ValueError("Markera minst tre punkter på bilden.")
    with Image.open(folder / "traff.png") as bg:
        mask = Image.new("L", bg.size)
        ImageDraw.Draw(mask).polygon([(round(x * 1080), round(y * 1920)) for x, y in points], fill=255)
        if mask.getextrema() != (0, 255) or mask.histogram()[255] < 100:
            raise ValueError("Markera både motiv och bakgrund.")
        subject = bg.convert("RGBA")
        subject.putalpha(mask)
        subject.save(folder / "nytt.png")
        (folder / "nytt.png").replace(folder / "motiv.png")
    save(folder / "tajming.json", dict(read(folder / "tajming.json"), layer=True, outline=points))
