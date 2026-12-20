"""Originalfoto, ren bakgrund och textlager i ett gemensamt koordinatsystem."""

from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

from . import taste
from .local import open_photo, va

W, H = 1080, 1920
GOLD = "#ffda85"
INK = "#062f24"
STORIES = {
    "slag": "Slå slaget",
    "skap": "Öppna skåpet",
    "helg": "Välj din golfhelg",
    "tee": "Från skrivbord till första tee",
    "gissa": "Gissa banan",
    "lokal": "Fem banor nära dig",
}
CTA = {"direkt": "Köp golfsaldo på golfkuponger.se", "portal": "Sök efter Golfkuponger i din förmånsportal"}


@lru_cache(maxsize=160)
def font(size, serif=False):
    file = va.REPO / (
        ".claude/skills/persa-short-editing/assets/fonts/InstrumentSerif.ttf"
        if serif
        else "engine/ad_studio/fonts/Inter-Bold.ttf"
    )
    return ImageFont.truetype(str(file), size)


def lines(text, size, width, maxlines=2, serif=False):
    for s in range(size, 29, -2):
        face = font(s, serif)
        result = []
        for word in text.split():
            if result and face.getlength(result[-1] + " " + word) <= width:
                result[-1] += " " + word
            else:
                result.append(word)
        if result and len(result) <= maxlines and max(face.getlength(x) for x in result) <= width:
            return face, result
    raise ValueError(f"Texten ryms inte. Korta ned ”{text}”.")


def shade(img, y, amount):
    a = np.interp(np.arange(H), [0, y - 500, y, y + 450, H], [0.01, 0.06, amount, 0.19, 0.06])
    mask = Image.fromarray((255 * a[:, None]).astype("uint8")).resize(img.size)
    return Image.composite(Image.new("RGB", img.size, "#001f19"), img, mask)


def style_photo(photo, look):
    if look == "Film":
        return ImageEnhance.Contrast(ImageEnhance.Color(photo).enhance(0.58)).enhance(1.25)
    if look == "Svartvitt":
        return ImageOps.colorize(ImageOps.grayscale(photo), "#091817", "#f0eee3")
    if look == "Skymning":
        return Image.blend(photo, Image.new("RGB", photo.size, "#082452"), 0.28)
    if look == "Guld":
        return Image.blend(photo, ImageOps.colorize(ImageOps.grayscale(photo), "#272014", "#ffe4a0"), 0.45)
    return photo.copy()


def caption(photo, kicker, headline, sub, style=None, number=None, logo=True, layer=None, shot=False):
    style = style or {"look": "Natur", "large": True, "center": True}
    img = style_photo(photo, style["look"])
    center = style["center"]
    x, anchor = (540, "mt") if center else (158, "lt")
    serif = style["look"] in ("Film", "Guld")
    face, title = lines(headline, (146 if serif else 118) if style["large"] else (100 if serif else 84), 760, 2, serif)
    body, desc = lines(sub, 43, 760)
    label, intro = lines(kicker.upper(), 32, 760, 1)
    y = ((1060 if layer else 1150) if shot else 905) - (len(title) * int(face.size * 1.1) + len(desc) * 53 + 85) // 2
    img = shade(img, 1150 if shot else 895, 0.82)
    if layer:
        img = Image.new("RGBA", (W, H))
    pen = ImageDraw.Draw(img)
    pen.text((x, y), intro[0], GOLD, font=label, anchor=anchor)
    y += 74
    for line in title:
        pen.text((x, y), line, "white", font=face, anchor=anchor)
        y += int(face.size * 1.11)
    y += 26
    for line in desc:
        pen.text((x, y), line, "white", font=body, anchor=anchor)
        y += 54
    if y > (1470 if shot and not layer else 1250):
        raise ValueError("Textblocket är för högt för Reels.")
    if number:
        pen.text((950, 456), number, "white", font=font(31), anchor="rt", stroke_width=2, stroke_fill=INK)
    if logo:
        with Image.open(va.REPO / "library/templates/golfkuponger-portal-slut/src/assets/logo-final.png") as mark:
            mark = mark.convert("RGBA")
            mark.thumbnail((154, 150), Image.Resampling.LANCZOS)
            xx = (W - mark.width) // 2 if center else 158
            img.paste(mark, (xx, 421), None if layer else mark)
    if layer:
        img.save(layer)
        return max(map(len, intro + title + desc))
    return img


def contact(images, path, width=260, cols=5):
    height = width * 5 // 4
    sheet = Image.new("RGB", (cols * width, ((len(images) + cols - 1) // cols) * height), INK)
    for i, img in enumerate(images):
        sheet.paste(ImageOps.fit(img, (width, height)), ((i % cols) * width, (i // cols) * height))
    sheet.save(path, quality=94)


def design_round(folder, course, headline, sub):
    folder.mkdir(exist_ok=True, parents=True)
    bg = ImageOps.fit(open_photo(course), (W, H), Image.Resampling.LANCZOS)
    items, images = [], []
    for i, style in enumerate(taste.variants(), 1):
        img = caption(bg, course["name"], headline, sub, style)
        path = folder / f"val-{i:02}.jpg"
        card = img.crop((0, 285, W, 1635))
        card.save(path, quality=95)
        items.append(
            {"id": i, "file": path.name, "hash": va.sha256(path), "features": taste.features(card, style), **style}
        )
        images.append(img)
    contact(images, folder / "alla.jpg")
    return items


def story(kind, places, route, area):
    names = [c["name"] for c in places]
    name = names[0]
    cta = CTA[route]
    if kind == "lokal":
        return [
            (
                f"Golf i {area}",
                x,
                (f"{places[i]['km']:g} km från {name} fågelvägen" if i else "Fem banor att upptäcka i närheten →")
                if i < 4
                else cta,
            )
            for i, x in enumerate(names)
        ]
    if kind == "helg":
        return [
            ("Helgplaner", "Vilken bana väljer du?", "Svep för tre förslag →"),
            ("Lördag 08.00", names[0], "För dig som vill ut före frukost."),
            ("Lördag 15.00", names[1], "En sen start med gänget."),
            ("Söndag 10.00", names[2], "En lugn runda innan veckan börjar."),
            ("Ditt val", "Vem tar du med?", cta),
        ]
    if kind == "gissa":
        return [
            ("Gissa banan", "Känner du igen dig?", "En detalj i taget →"),
            ("Ledtråd 1", "Titta närmare.", "Känner du igen landskapet?"),
            ("Ledtråd 2", places[0]["region"], "Nu kommer hela bilden."),
            ("Sista chansen", "Vad heter klubben?", "Svep för svaret →"),
            ("Rätt svar", name, cta),
        ]
    if kind == "slag":
        return [
            (name, "Slå slaget.", "Svep för att slå ut →"),
            ("Utslag", "Upp i luften.", "Följ bollen →"),
            ("I luften", "Håller den linjen?", "Ett svep till →"),
            ("Din tur", "Var landade den?", "Dags att spela på riktigt?"),
            ("Nästa runda", name, cta),
        ]
    if kind == "skap":
        return [
            ("Efter jobbet", "Öppna skåpet.", "Dra dörren åt sidan →"),
            ("På glänt", "Ser du gräset?", "Lite till →"),
            ("Halvvägs", "Jobbet kan vänta.", "Du är snart ute."),
            ("Välkommen ut", name, "Få med en vän på nästa runda."),
            ("Golfkuponger", "Ta med friskvården.", cta),
        ]
    if kind == "tee":
        return [
            ("Arbetsdagen", "En sista tangent.", "Svep ut från kontoret →"),
            ("På väg", "Släpp jobbet.", "Det börjar grönska."),
            ("Omväg", "Från mejl till fairway.", "Två svep till första tee."),
            ("Strax framme", "Byt skor.", "Det är dags att slå ut."),
            ("Första tee", name, cta),
        ]
    raise ValueError("Välj en berättelse.")


@lru_cache(maxsize=1)
def golf_ball():
    """Shade a white sphere with staggered rows of dimples and a soft rim."""
    y, x = np.mgrid[-1:1:384j, -1:1:384j]
    radius = x * x + y * y
    z = np.sqrt(np.clip(1 - radius, 0, 1))
    lat = np.arcsin(y)
    lon = np.arctan2(x, z)
    row = np.round(lat * 6)
    count = np.maximum(3, np.round(38 * np.cos(row / 6)))
    u = (lon * count / (2 * np.pi) + row / 2 + 0.5) % 1 - 0.5
    v = lat * 6 - row
    d = np.clip(1 - (u * u + v * v) * 5, 0, 1)
    light = np.clip((-0.48 * x - 0.64 * y + 0.60 * z) * 0.53 + 0.60 + d * (u + v) * 0.38, 0, 1)
    rgb = np.clip(255 * light[..., None] + [0, 2, 6], 0, 255)
    return Image.fromarray(np.dstack((rgb, 255 * np.clip(128 * (1 - radius), 0, 1))).astype("uint8"))


def tracer(image, t, offset=0):
    """Project a parabolic shot into the camera, with a gold tracer like a TV replay."""
    draw = ImageDraw.Draw(image)

    def position(time):
        # z grows with distance. Both size and apparent velocity drop as the ball recedes.
        depth = 1 + 4 * time
        return round(126 + 806 * time * 5 / depth), round(868 - 5440 * time * (1 - time) / depth) - offset

    points = [position(k / 300) for k in range(int(t * 300) + 1)] + [position(t)]
    draw.line(points, fill="#223127", width=9, joint="curve")
    draw.line(points, fill="#ffdb91", width=5, joint="curve")
    x, y = points[-1]
    size = round(100 / (1 + 8 * t))
    ball = golf_ball().resize((size, size), Image.Resampling.LANCZOS)
    image.paste(ball, (x - size // 2, y - size // 2), ball)


def scene(kind, i, photos, focus=0.48):
    if i == 4:
        return ImageOps.fit(photos[-1], (W, H), Image.Resampling.LANCZOS, centering=(focus, 0.5))
    if kind in ("helg", "lokal"):
        src = photos[[0, 0, 1, 2, 2][i] if kind == "helg" else i]
        return ImageOps.fit(src, (W, H), Image.Resampling.LANCZOS, centering=(0.28 if i == 0 else 0.6, 0.5))
    src = photos[0]
    if kind == "gissa":
        return ImageOps.fit(
            src, (W, H), Image.Resampling.LANCZOS, bleed=[0.39, 0.30, 0.18, 0.06, 0][i], centering=(0.48, 0.5)
        )
    # A single photo, five consecutive camera positions. Frames are sampled from one continuous negative.
    span = min(int(H * src.width / src.height), 5 * W)
    panorama = ImageOps.fit(src, (max(W, span), H), Image.Resampling.LANCZOS)
    offset = round((panorama.width - W) * i / 4)
    img = panorama.crop((offset, 0, offset + W, H))
    draw = ImageDraw.Draw(img)
    if kind == "slag":
        tracer(img, [0, 0.16, 0.48, 0.96][i])
    if kind == "skap" and i < 3:
        gap = [0, 130, 320][i]
        for x in [-gap, W // 2 + gap]:
            draw.rectangle((x, 0, x + 537, H), "#193b31", outline="#769789", width=5)
            for y in range(265, 386, 30):
                draw.rounded_rectangle((x + 125, y, x + 410, y + 12), 6, fill="#071d15")
            handle = x + 475 if x <= 0 else x + 62
            draw.rounded_rectangle((handle - 12, 1120, handle + 12, 1340), 12, fill="#bbc4b1")
    if kind == "tee" and i < 4:
        for j in range(14):
            for k in range(8):
                if (j * 7 + k * 11) % 16 < i * 5:
                    continue
                x, y = k * 155 - 85 * (j % 2), j * 155
                draw.rounded_rectangle((x, y, x + 149, y + 148), 18, fill="#676f72")
                draw.rounded_rectangle((x, y, x + 149, y + 135), 18, fill="#dce1dc")
                draw.text((x + 35, y + 20), "QWERTYUIASDFGHJKZXCVBNMÅ"[(j * 8 + k) % 24], font=font(40), fill=INK)
    return img


def panels(folder, kind, courses, route, area, style=None, focus=0.48):
    folder.mkdir(exist_ok=True, parents=True)
    clean = folder / "utan-text"
    clean.mkdir(exist_ok=True)
    photos = [open_photo(row) for row in courses]
    captions = story(kind, courses, route, area)
    originals = [scene(kind, i, photos, focus) for i in range(len(captions))]
    for i, img in enumerate(originals):
        img.crop((0, 285, W, 1635)).save(clean / f"kort-{i + 1}.jpg", quality=96)
    frames = [
        caption(
            photo,
            *copy,
            style=style,
            number=f"{i + 1} / {len(captions)}",
            shot=kind == "slag" and i < 4,
            logo=kind != "slag" or i == 4,
        )
        for i, (photo, copy) in enumerate(zip(originals, captions))
    ]
    width = W * len(frames)
    world = Image.new("RGB", (width, H))
    for i, img in enumerate(frames):
        world.paste(img, (i * W, 0))
    # Blend frame boundaries in the outer 88 pixels, away from the copy.
    fade = Image.linear_gradient("L").rotate(90).resize((176, H))
    for i in range(1, len(frames)):
        x = i * W
        left = frames[i - 1].crop((W - 88, 0, W, H)).resize((176, H))
        right = frames[i].crop((0, 0, 88, H)).resize((176, H))
        world.paste(Image.composite(right, left, fade), (x - 88, 0))
    for i in range(len(frames)):
        card = world.crop((W * i, 285, W * (i + 1), 1635))
        card.save(folder / f"kort-{i + 1}.jpg", quality=97, subsampling=0)
    # Keep copy locked to the screen during camera moves. Film has no swipe prompts.
    backgrounds = [shade(style_photo(img, (style or {}).get("look", "Natur")), 895, 0.82) for img in originals]
    read_lengths, film_copy = [], []
    for i, (bg, copy) in enumerate(zip(backgrounds, captions)):
        label, title, body = copy
        if any(s in body.lower() for s in ("svep", "dra dörren", "→")):
            body = {
                "slag": "Följ bollen.",
                "helg": "Tre förslag till helgen.",
                "gissa": "En detalj i taget." if i == 0 else "Strax får du svaret.",
                "lokal": "Fem banor i närheten.",
                "skap": "Vad finns där inne?" if i == 0 else "Öppna lite till.",
                "tee": "Ut från kontoret." if i == 0 else "Snart är du ute.",
            }[kind]
        if kind == "slag":
            label, title, body = [
                (courses[0]["name"], "Slå slaget.", "Var tror du den landar?"),
                ("I luften", "Rakt fram?", "Håll ögonen på bollen."),
                ("Efter slaget", "Såg du den?", "Hur hade du spelat hålet?"),
                ("Din tur", "Prova själv.", "Ta med en golfkompis."),
                (label, title, body),
            ][i]
        if route == "portal" and i == 4:
            body = "Använd ditt friskvårdsbidrag till golf."
        film_copy.append((label, title, body))
        read_lengths.append(
            caption(
                originals[i],
                label,
                title,
                body,
                style,
                logo=kind != "slag" or i >= 2,
                shot=kind == "slag" and i < 2,
                layer=folder / f"text-{i}.png",
            )
        )
    from .local import save

    save(folder / "lasning.json", read_lengths)
    save(folder / "scen.json", {"story": kind, "focus": focus})
    if route == "portal":
        from .effects import ff

        end = va.REPO / "library/templates/golfkuponger-portal-slut/ut/gk-portal-slut-9x16.mp4"
        ff("-ss", 3, "-i", end, "-frames:v", 1, "-q:v", 2, folder / "slut.jpg")
        film_copy.append(("Slutbild", "Sök Golfkuponger i din förmånsportal", "Fyra partnerloggor i färg"))
    save(folder / "filmtext.json", film_copy)
    for i, bg in enumerate(backgrounds):
        world.paste(bg, (i * W, 0))
    for i in range(1, len(frames)):
        x = i * W
        left = backgrounds[i - 1].crop((W - 88, 0, W, H)).resize((176, H))
        right = backgrounds[i].crop((0, 0, 88, H)).resize((176, H))
        world.paste(Image.composite(right, left, fade), (x - 88, 0))
    if kind in ("slag", "skap", "tee", "gissa"):
        # Never tile overlapping crops from the same photo in a moving shot.
        source = photos[0]
        span = int(min(W * 5, max(W, H * source.width / source.height))) // 2 * 2
        world = ImageOps.fit(source, (span, H), Image.Resampling.LANCZOS)
        world = shade(style_photo(world, (style or {}).get("look", "Natur")), 895, 0.82)
        blank = Image.new("RGBA", (W, H))
        if kind == "skap":
            scene(kind, 0, [blank]).save(folder / "dorrar.png")
        if kind == "tee":
            prev = blank
            for i in reversed(range(4)):
                current = scene(kind, i, [blank])
                part = current.copy()
                part.paste((0, 0, 0, 0), mask=prev.getchannel("A"))
                shaded = shade(part.convert("RGB"), 895, 0.92)
                shaded.putalpha(part.getchannel("A"))
                shaded.save(folder / f"tangenter-{i}.png")
                prev = current
    world.save(folder / "panorama.jpg", quality=97, subsampling=0)
    contact(frames, folder / "bildmanus.jpg", width=350)
    if kind == "lokal":
        first = photos[0]
        ad = caption(ImageOps.fit(first, (W, H)), courses[0]["name"], f"Golf i {area}?", CTA[route], style)
        ad.save(folder / "annons-9x16.jpg", quality=97)
        ad.crop((0, 285, W, 1635)).save(folder / "annons-4x5.jpg", quality=97)
        base = ImageOps.fit(first, (W, H))
        base.save(clean / "annons-9x16.jpg", quality=97)
        base.crop((0, 285, W, 1635)).save(clean / "annons-4x5.jpg", quality=97)
        slides = []
        for i, photo in enumerate(photos):
            slide = Image.new("RGB", (1920, 1080), INK)
            slide.paste(ImageOps.fit(photo, (1080, 1080)), (840, 0))
            pen = ImageDraw.Draw(slide)
            pen.text((70, 88), f"{area.upper()}    /    {i + 1:02}", font=font(31), fill=GOLD)
            face, title = lines(courses[i]["name"], 110, 710, 3, True)
            for n, line in enumerate(title):
                pen.text((70, 320 + n * 122), line, font=face, fill="white", anchor="lt")
            face, body = lines(CTA[route], 42, 690)
            for n, line in enumerate(body):
                pen.text((70, 820 + n * 60), line, font=face, fill=GOLD)
            slides.append(slide)
        slides[0].save(folder / "banor.pdf", save_all=True, append_images=slides[1:], resolution=144, quality=94)
    names = [c["name"] for c in courses]
    order = range(5) if kind == "lokal" else [0, 0, 1, 2, 2] if kind == "helg" else [0] * 5
    info = [f"kort-{n}: {names[k]} · {STORIES[kind]}, del {n}" for n, k in enumerate(order, 1)]
    if kind == "lokal":
        info.append(f"annons: {names[0]} · banfoto")
    (clean / "MOTIV.txt").write_text("\n".join(info) + "\n", encoding="utf-8")
    return captions
