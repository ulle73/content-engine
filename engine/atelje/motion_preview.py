"""Preview the riskiest short interval. Only render approved local work."""
import json
import subprocess
from pathlib import Path
from uuid import uuid4

from . import moments
from .local import read, save, va

RENDER = Path(__file__).resolve().parents[2] / "scripts/rorelseprov.mjs"


def check(path, kind, end):
    info = subprocess.check_output([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-select_streams", kind,
        "-show_entries", "stream=duration", "-of", "json", str(path.resolve())
    ], timeout=15)
    streams = json.loads(info)["streams"]
    if not streams or float(streams[0].get("duration") or 0) < end - 0.06:
        raise ValueError(f"{path.name} saknar tillräckligt långt {kind}-spår")


def render(source, sound, plan, target=None):
    """Return bytes for validation, or atomically replace a local preview."""
    start, end = plan["start"], plan["slut"]
    if not 0 <= start < end <= start + 3.001:
        raise ValueError("Fel tidsintervall")
    check(sound, "a:0", end)
    local = ["-protocol_whitelist", "file", "-ss", str(start), "-i"]
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    frames = None
    if source.suffix.lower() == ".html":
        frames = subprocess.check_output(["node", str(RENDER), str(source.resolve()), str(start), str(end)], timeout=110)
        cmd += ["-framerate", "24", "-f", "image2pipe", "-i", "pipe:0"]
    else:
        check(source, "v:0", end)
        cmd += local + [str(source.resolve())]
    cmd += local + [str(sound.resolve()), "-t", str(round(end-start, 3)), "-map", "0:v:0", "-map", "1:a:0",
                    "-vf", "scale=540:-2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac"]
    if target is None:
        return subprocess.check_output(cmd + ["-movflags", "frag_keyframe+empty_moov", "-f", "mp4", "pipe:1"],
                                       input=frames, timeout=60)
    tmp = target.with_suffix("." + uuid4().hex + ".mp4")
    try:
        subprocess.run(cmd + [str(tmp)], input=frames, check=True, timeout=60)
        for kind in ("a:0", "v:0"):
            check(tmp, kind, end-start)
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)


def prepare(folder, board, approved, video=None, audio=None):
    from . import history

    plan = moments.select(board, history.profile().get("ögonblick", []))
    if not plan:
        return
    out = folder / "out"
    out.mkdir(exist_ok=True)
    state = out / "rorelseprov.json"
    target = out / "rorelseprov.mp4"
    source = video or out / "prov-underlag.mp4"
    if not video and not source.is_file():
        source = folder / "src/film.html"
    sound = audio or (out / "mix.wav" if source.suffix == ".html" else source)
    print(f"Rörelseprov scen {plan['scen']} · {plan['start']}–{plan['slut']} s · {', '.join(plan['risk'])}")
    for r in plan["tidigare"]["exempel"] + plan["tidigare"]["alternativ"]:
        print(f"  {r['källa']} {r['start']}–{r['slut']} s · {r['kommentar']}")
    if approved and not video and not audio and (folder / "film.json").is_file():
        source_json = folder / "film.json"
        if read(source_json).get("storyboard") == board:
            plan["godkänd_film"] = va.sha256(source_json)
    if not approved:
        plan["status"] = "väntar på godkänd storyboard"
    elif not source.is_file() or not sound.is_file():
        plan["status"] = "väntar på bild och ljud"
    elif target.resolve() in (source.resolve(), sound.resolve()):
        raise ValueError("Använd inte föregående prov som källa")
    else:
        save(state, dict(plan, status="pågår"))
        try:
            render(source, sound, plan, target)
            plan.update(status="klart", fil=target.name, underlag=source.name, ljud=sound.name)
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            plan["status"] = f"prov saknas · {exc}"
    save(state, plan)
    print(plan["status"], target if plan.get("fil") else "")
    return plan


def resume():
    """Only retry a previously requested preview while its approved storyboard is unchanged."""
    for state in va.WORK.glob("*/out/rorelseprov.json"):
        try:
            plan = read(state)
            if plan.get("status") != "väntar på bild och ljud" or not plan.get("godkänd_film"):
                continue
            folder = state.parent.parent
            paths = [folder / name for name in ("film.json", "src/film.html", "out/mix.wav", "out/prov-underlag.mp4")]
            conf, html, mix, video = paths
            if not (video.is_file() or (html.is_file() and mix.is_file())):
                continue
            if not all(p.resolve().is_relative_to(va.WORK.resolve()) for p in paths):
                continue
            if va.sha256(conf) != plan["godkänd_film"]:
                continue
            board = read(conf)["storyboard"]
            if board.get("godkand"):
                prepare(folder, board, True)
        except (ValueError, KeyError, OSError, subprocess.SubprocessError):
            continue
