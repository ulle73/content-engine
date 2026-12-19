"""Gemensam tidslinje för båda formaten. Leverera först efter godkänt bildmanus."""

import re
import shutil
import subprocess
import zipfile
from tempfile import TemporaryDirectory

from . import effects
from .local import directory, read, root, save, va


def intro(effect_id, folder, text):
    src = root() / "jobb" / effect_id
    timing = read(src / "tajming.json")
    effects.overlay(src, folder / "textlager.png", text)
    effects.ff(
        "-i",
        src / "klipp.mp4",
        "-i",
        folder / "textlager.png",
        "-filter_complex",
        f"[0:v][1:v]overlay=enable='gte(t,{max(0, timing['duration'] - max(1.9, len(text) / 12 + 0.9))})':format=auto,format=yuv420p[v]",
        "-map",
        "[v]",
        "-map",
        "0:a",
        "-c:a",
        "copy",
        "-c:v",
        "libx264",
        "-threads",
        3,
        "-crf",
        16,
        "-movflags",
        "+faststart",
        folder / "intro.mp4",
    )


def render(folder, intro_path=None):
    target = folder / "film-9x16.mp4"
    track = va.REPO / "library/sounds/files/banmiljo-eftermiddag_seed-audio.mp3"
    args = ["-framerate", 30, "-i", folder / "panorama.jpg", "-stream_loop", -1, "-i", track]
    # Keep copy still for two seconds, then accelerate and decelerate between stops.
    holds = [max(69, round((x / 12 + 1.15) * 30)) for x in read(folder / "lasning.json")]
    offsets = [sum(holds[:i]) + i * 24 for i in range(5)]
    frames = offsets[-1] + holds[-1]
    portal = folder.name == "portal"
    end = va.REPO / "library/templates/golfkuponger-portal-slut/ut"
    duration = frames / 30 + (4.5 if portal else 0)
    x = "+".join(f"540*(1-cos(PI*clip((n-{t - 24})/24,0,1)))" for t in offsets[1:])
    scene = read(folder / "scen.json")
    kind = scene["story"]
    focus = scene.get("focus", 0.48)
    if kind in ("slag", "skap", "tee"):
        start = 0 if focus > 0.35 else 1
        x = f"(iw-ow)*({start}+({focus - start})*n/{frames - 1})"
        if kind == "slag":
            # Keep the tracer attached to the landscape before moving the camera.
            move = f"clip((n-{offsets[2]})/{frames - 1 - offsets[2]},0,1)"
            x = f"(iw-ow)*({start}+({focus - start})*(1-cos(PI*{move}))/2)"
    camera = f"loop=loop={frames - 1}:size=1:start=0,settb=1/30,setpts=N,crop=1080:1920:'{x}':0:exact=1"
    if kind == "gissa":
        camera = (
            f"crop=1080:1920:'(iw-ow)*{focus}':0,"
            f"zoompan=z='1+3.5*pow(1-on/{frames},2)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':"
            f"d={frames}:s=1080x1920:fps=30"
        )
    graph = (
        f"[0:v]{camera},"
        f"setsar=1,format=yuv420p[land];[1:a]atrim=duration={duration},asetpts=PTS-STARTPTS,"
        f"aresample=48000,aformat=channel_layouts=stereo,afade=in:d=0.18,afade=out:st={duration - 0.6}:d=0.6[nature];"
    )
    previous = "v"
    for i in range(5):
        args += ["-framerate", 30, "-i", folder / f"text-{i}.png"]
        n = holds[i]
        graph += (
            f"[{i + 2}:v]format=rgba,loop=loop={n - 1}:size=1:start=0,settb=1/30,setpts=N,"
            f"setpts=PTS+{offsets[i]}[t{i}];"
            f"[{previous}][t{i}]overlay=eof_action=pass:repeatlast=0[b{i}];"
        )
        previous = f"b{i}"
    graph += "[b4]null[cards];"
    if intro_path:
        args += ["-i", intro_path]
        graph += (
            "[7:v]fps=30,setsar=1,setpts=PTS-STARTPTS[p];[7:a]aresample=48000,"
            "aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[q];"
            "[p][cards]concat=n=2:v=1:a=0[base];[q][a]concat=n=2:v=0:a=1[mix];"
        )
    else:
        graph += "[cards]null[base];[a]anull[mix];"
    if portal:
        inputs = 8 if intro_path else 7
        args += ["-i", end / "gk-portal-slut-9x16.mp4", "-i", end / "gk-portal-slut-4x5.mp4"]
        graph += (
            f"[base]split[vertical][feed];[vertical][{inputs}:v]concat=n=2:v=1:a=0[out];"
            f"[feed]crop=1080:1350:0:285:exact=1[square];[square][{inputs + 1}:v]concat=n=2:v=1:a=0[out2];"
        )
    else:
        graph += "[base]null[out];"
    idx = 7 + int(bool(intro_path)) + 2 * int(portal)
    if kind == "skap":
        args += ["-i", folder / "dorrar.png"]
        distance = "+".join(
            f"{dx}*(1-cos(PI*clip((n-{t - 24})/24,0,1)))/2" for t, dx in zip(offsets[1:4], (130, 190, 224))
        )
        graph += (
            f"[{idx}:v]split[dl][dr];[dl]crop=540:1920:0:0[left];[dr]crop=540:1920:540:0[right];"
            f"[land][left]overlay=x='-({distance})'[half];[half][right]overlay=x='540+{distance}'[v];"
            "[nature]anull[a];"
        )
    elif kind == "tee":
        last = "land"
        for i in range(4):
            args += ["-framerate", 30, "-i", folder / f"tangenter-{i}.png"]
            end_frame = offsets[i + 1]
            graph += (
                f"[{idx + i}:v]format=rgba,loop=loop={end_frame - 1}:size=1:start=0,settb=1/30,setpts=N,"
                f"fade=out:s={end_frame - 22}:n=21:alpha=1[keys{i}];"
                f"[{last}][keys{i}]overlay=eof_action=pass:repeatlast=0[k{i}];"
            )
            last = f"k{i}"
        graph += "[k3]null[v];[nature]anull[a];"
    elif kind == "slag":
        from PIL import Image

        from .art import tracer

        with TemporaryDirectory(dir=folder) as temp:
            for n in range(offsets[2]):
                frame = Image.new("RGBA", (1080, 660))
                tracer(frame, min(1, max(0, (n - 17) / 150)), offset=290)
                frame.save(f"{temp}/{n:04}.png", compress_level=1)
            effects.ff("-framerate", 30, "-i", f"{temp}/%04d.png", "-c:v", "png", folder / "slag.mov")
        args += ["-i", folder / "slag.mov", "-i", va.REPO / "library/sounds/files/golftraff_pixabay-94167.mp3"]
        graph += (
            f"[{idx}:v]format=rgba,fade=out:s={offsets[2] - 22}:n=21:alpha=1[ball];"
            "[land][ball]overlay=y=290:eof_action=pass:repeatlast=0[v];"
            f"[{idx + 1}:a]adelay=447:all=1,volume=0.33[shot];"
            "[nature][shot]amix=inputs=2:duration=first:normalize=0[a];"
        )
    else:
        graph += "[land]null[v];[nature]anull[a];"
    graph += "[mix]loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[audio]"
    encode = [
        "-c:v",
        "libx264",
        "-threads",
        3,
        "-preset",
        "fast",
        "-crf",
        17,
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
    ]
    effects.ff(
        *args,
        "-filter_complex",
        graph,
        "-map",
        "[out]",
        "-map",
        "[audio]",
        *encode,
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        target,
        *(["-map", "[out2]", *encode, folder / "feed.mp4"] if portal else []),
    )
    # Measure after AAC encoding. Correct integrated loudness while limiting intersample peaks.
    result = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            str(target),
            "-vn",
            "-af",
            "ebur128=peak=true:framelog=quiet",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        check=True,
        timeout=90,
    )
    level = float(re.findall(rb"I:\s+(-?[\d.]+) LUFS", result.stderr)[-1])
    if abs(level + 14) > 0.4:
        corrected = folder / "mix.mp4"
        effects.ff(
            "-i",
            target,
            "-c:v",
            "copy",
            "-af",
            f"volume={-14 - level}dB,aresample=192000,alimiter=limit=0.81:level=0:latency=1,aresample=48000",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            corrected,
        )
        corrected.replace(target)
    if portal:
        effects.ff(
            "-i",
            folder / "feed.mp4",
            "-i",
            target,
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            folder / "film-4x5.mp4",
        )
    else:
        effects.ff(
            "-i", target, "-vf", "crop=1080:1350:0:285:exact=1", *encode, "-c:a", "copy", folder / "film-4x5.mp4"
        )


def approved_clubs(rows):
    live = {c["slug"]: c["name"] for c in directory()}
    if not all(live.get(c["slug"]) == c["name"] for c in rows):
        raise ValueError("En bana har ändrats eller är inte längre ansluten. Skapa ett nytt bildmanus.")


def deliver(job, folder):
    from scripts import versioner

    approved_clubs(job["result"]["courses"])
    exports = []
    for route in job["result"]["routes"]:
        src = folder / route
        slug = f"gk-atelje-{job['data']['story']}-{job['data']['club']}-{job['id']}-{route}"
        film = va.WORK / slug
        film.mkdir(exist_ok=True)
        out = film / "resultat"
        if not out.exists():
            render(src, folder / "intro.mp4" if job["data"].get("effect") else None)
            staging = film / "_leverans"
            (staging / "utan-text").mkdir(parents=True, exist_ok=True)
            for pattern in ("film-*.mp4", "annons-*.jpg", "kort-*.jpg", "banor.pdf", "utan-text/*"):
                for p in src.glob(pattern):
                    shutil.copyfile(p, staging / p.relative_to(src))
            save(
                film / "film.json",
                {
                    "atelje": job["id"],
                    "effect": job["data"].get("effect"),
                    "approved": job["approved"],
                    "route": route,
                    "brief": job["data"],
                    "bestallning": job["title"] + " · " + route + " · film från fem kort",
                    "storyboard": {
                        "scener": read(src / "filmtext.json"),
                        "inledning": job["data"].get("overlay") if job["data"].get("effect") else None,
                    },
                    "beslut": "Godkänt bildmanus. Kamerafärd mellan fem kort.",
                    "courses": job["result"]["courses"],
                    "captions": read(src / "filmtext.json"),
                },
            )
            staging.rename(out)
        videos = [out / f"film-{ratio}.mp4" for ratio in ("9x16", "4x5")]
        meta = va.spara(film, videos, titel=job["title"] + " · " + route, av="Ateljén", kalla=["film.json"])
        version = meta or va.versioner(film)[0]
        archive = film / "versioner" / version["namn"]
        if meta or not version.get("ai") or len(version["qa"]) < 2:
            versioner.kontrollera(archive)
        exports.append(slug)
        with zipfile.ZipFile(src / "leverans.zip", "w") as bundle:
            for p in out.rglob("*"):
                if p.is_file():
                    bundle.write(p, p.relative_to(out))
    versioner.uppdatera_fardigt()
    return exports
