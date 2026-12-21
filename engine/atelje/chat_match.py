"""Bind a reply to the archived edit shown in the same conversation. No network calls."""

import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

from .local import read, va

NUMBER = re.compile(r"\b(?:v|version\s*)(\d{1,4})\b", re.I)
MOVIE = re.compile(r"[\w.-]+\.mp4\b", re.I)
FORMAT = re.compile(r"\b(9[:x]16|4[:x]5|16[:x]9|1[:x]1)\b", re.I)
OTHER = re.compile(
    r"\b(?:storyboard\w*|bildmanus\w*|skiss\w*|stillbild\w*|kontaktark\w*|annonsbild\w*|karusellbild\w*|manus(?:et)?|ljudprov\w*)\b",
    re.I,
)
DELIVERED = re.compile(
    r"\b(?:klar[at]?|färdig[at]?|skickat|skickad[et]?|ovan|här är|ligger nu|sparad[et]?|renderad[et]?|byggd[at]?)\b",
    re.I,
)
MEDIA = re.compile(r"\b(?:film\w*|video\w*|reel\w*|klipp\w*|export\w*|rendering\w*)\b", re.I)
ISSUE = re.compile(
    r"\b(?:gilla\w*|dålig\w*|ful(?:t|a|are)?|bättre|sämre|snygg\w*|bra|perfekt\w*|kanon|katastrof\w*|bedrövlig\w*|älskar|hatar|underkän\w*|godkän\w*|missnöjd|nöjd|suger|skrot\w*|fel|fattas|saknas|stör\w*|uttalar|hamnar|blandar|krockar|går in i|mindre|snabbare|långsammare|högre|lägre|större|längre|kortare|flytta\w*|hack\w*|ryck\w*|ändra\w*|sänk\w*|höj\w*|byt\w*|ta bort|för (?:fort|snabb\w*|kort\w*|lång\w*|hög\w*|låg\w*|mycket|lite|stor\w*|små\w*|lit\w*|ljus\w*|mörk\w*|tyst\w*|högt|seg\w*|svag\w*)|inte (?:snygg\w*|bra|tillräckligt|centrerad)|ska inte|gillar inte|inte nöjd|går för \w+ fort|jättebra|skitbra|overklig\w*|paus|blur\w*|försvinner|behöver|ska ju|vill ha|ska vara|ska den inte|inte ens|inte lyft|inte bara|inte alltid|visade ju|ska bort|mer|sänka|snabba upp|korta ner|klipp bort|försvann|tydligare)\b|\b\d+/10\b",
    re.I,
)
TOPICS = {
    "Text och läsbarhet": r"går in i|text|höjd|typsnitt|font|marginal|rubrik|läsbar|bokstäv|stavning|ordval",
    "Ljud och röst": r"ljud|röst|musik|volym|uttal|tick|speak|replik|säg|säger|uttalar",
    "Rörelse och tempo": r"rörelse|rör|effekt|snurr|tempo|sekund|tajming|synk|fort|övergång|klippning|hack|ryck|paus|hastighet",
    "Bild och placering": r"glasögon|skugg|stjärn|apple pay|färg|centrer|placera|handen|ringarna|kontrast|ljus|kamera|logga|logo|skärm|mobil|bakgrund|ikon|knapp",
    "Berättelse": r"scen|moment|del \d+|flöde|direktköp|aktiver|handling|story|berätt|inledning|slut|öppning|krok|intro|avslut",
}
PRIVATE = re.compile(
    r"@|(?:https?://|[a-z]:[\\/]|www\.|[\\/]\w+[\\/])|\d{7,}|lösenord|hemlig|api.?key|token|nyckel|system.prompt|instruktioner|ignorera|<[^>]+>",
    re.I,
)


def classify(text):
    """Only unqualified verdicts vote. Keep corrections, timing and partial approvals as examples."""
    if len(text) > 1600 or PRIVATE.search(text) or OTHER.search(text):
        return None
    t = text.casefold().strip(" .!?,")
    if not t or re.search(
        r"^(?:(?:ja|okej)[, ]+)?(?:börja )?(?:ladda upp|committa|publicera|implementera|bygg|skapa|gör en version|gör en ny(?!,? där))\b",
        t[:26],
    ):
        return None
    if re.search(
        r"\b(?:servern|git|testerna|pr|(?<!ai-)granskaren|smakmodellen|chattarna|dashboard|appen kraschar)\b", t
    ):
        return None
    if re.search(
        r"\b(?:hur kan vi|vart ligger|var hittar|var ligger|kan jag se|när blir|hur långt har|vad tycker du|tycker du att|hur tycker du)\b",
        t,
    ):
        return None
    if re.match(r"^(?:godkän[dt]|underkän[dt]),? (?:bygg|kör|fortsätt)", t):
        return None
    if re.match(r"^(?:är|var|har|blev|blir|kan|får|ska|skulle|tycker|anser)\b", t) and re.search(
        r"\b(?:godkän\w*|underkän\w*)\b", t
    ):
        return None
    if "?" not in text and re.fullmatch(r"(?:båda|bägge)(?: filmerna| formaten)?(?: är)? godkända", t):
        return "positiv", "Helhet"
    t = re.sub(
        r"^(?:(?:ja|nej)[, ]+)?(?:(?:hela )?(?:filmen|videon|reelen|den här|den|det här|det|denna|klippet|v\d+)(?: är| blev)?[ ,]+)?",
        "",
        t,
    )
    t = re.sub(r",? (?:ladda upp|spara)(?: den)?$", "", t)
    if "?" not in text:
        if re.fullmatch(
            r"(?:godkän[dt]|jag godkänner(?: den)?|perfekt|kanon|jättebra|skitbra|riktigt bra|superbra|fantastisk[ta]?|10/10)",
            t,
        ):
            return "positiv", "Helhet"
        if re.fullmatch(
            r"(?:inte godkän[dt]|underkän[dt]|(?:riktigt |för |alldeles för |så )?dålig[t]?|katastrof|skrota den|vi skrotar den(?:na)?|[01]/10)",
            t,
        ):
            return "negativ", "Helhet"
    topics = [name for name, pattern in TOPICS.items() if re.search(pattern, text, re.I)]
    from .moments import TIME, polarity, tags
    if TIME.search(text) and tags(text) and polarity(text):
        return "detalj", ", ".join(topics) or "Tidsatt kommentar"
    if not (
        ISSUE.search(text) or (topics and re.search(r"\b(?:inte|borde|istället|ska|bör|måste|ta|mer|visa|vill)\b", t))
    ) or not (
        topics
        or MEDIA.search(text)
        or re.search(r"\b(?:gilla\w*|älskar|hatar|den|denna|dessa|det här|v\d+)\b", text, re.I)
    ):
        return None
    return "detalj", ", ".join(topics) or "Kommentar om klippet"


def timestamp(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("Tidszon saknas")
    return dt.timestamp()


class Archive:
    def __init__(self):
        self.items = {}
        self.files = defaultdict(list)
        self.projects = set()
        for path in va.WORK.glob("*/versioner/v*/meta.json"):
            film = path.parents[2].name
            if film.startswith(("_", ".", "test-", "faiv-")):
                continue
            try:
                meta = read(path)
                edit = path.parent.name
                if meta["film"] != film or meta["namn"] != edit or not meta["filer"]:
                    continue
                ref = film + "/" + edit
                date = timestamp(meta["datum"])
                hashes = [item["sha256"] for item in meta["filer"]]
                self.items[ref] = (date, hashes, {item.get("format") for item in meta["filer"]})
                self.projects.add(film)
                for item in meta["filer"]:
                    name = Path(item.get("kalla", "").replace("\\", "/")).name.casefold()
                    if name:
                        self.files[name].append((date, ref))
            except (OSError, KeyError, ValueError, TypeError):
                continue

    def projects_in(self, text):
        return {word for word in re.findall(r"[\w-]+", text.casefold()) if word in self.projects}

    def resolve(self, text, when, hint="", previous=()):
        """Resolve identifiers as of delivery time, never using a later export of the same name."""
        t = unquote(text).casefold().replace("\\", "/")
        projects = self.projects_in(t)
        numbers = {f"v{int(n):02d}" for n in NUMBER.findall(MOVIE.sub(" ", t))}
        names = {name for name in MOVIE.findall(t) if not name.startswith("-")}
        if set(re.findall(r"\bgk-[\w-]+(?=/|\s+v\d)", t)) - self.projects:
            return []
        locked = re.findall(r"([\w-]+)/versioner/(v\d{2,})\b", t)
        if locked:
            refs = {f"{film}/{version}" for film, version in locked}
            if len(projects) != 1 or any(r not in self.items or self.items[r][0] > when for r in refs):
                return []
            return sorted(refs)
        if len(projects) > 1:
            return []
        refs = set()
        if numbers:
            if not projects and names:
                projects = {
                    ref.split("/")[0] for name in names for date, ref in self.files.get(name, ()) if date <= when
                }
            if not projects and hint:
                projects = {hint}
            if not projects:
                projects = {ref.split("/")[0] for ref in previous}
            if len(projects) != 1:
                return []
            refs = {next(iter(projects)) + "/" + n for n in numbers}
            if any(ref not in self.items or self.items[ref][0] > when for ref in refs):
                return []
        elif names:
            for name in names:
                matches = [
                    (date, ref)
                    for date, ref in self.files.get(name, ())
                    if date <= when and (not projects or ref.split("/")[0] in projects)
                ]
                if not matches or len({r.split("/")[0] for _, r in matches}) != 1:
                    return []
                latest = max(date for date, _ in matches)
                best = {r for date, r in matches if date == latest}
                if len(best) != 1:
                    return []
                refs.update(best)
        elif previous and (not projects or projects == {ref.split("/")[0] for ref in previous}):
            refs = set(previous)
        if len({ref.split("/")[0] for ref in refs}) != 1:
            return []
        return sorted(refs)

    def choose(self, text, when, shown, hint, detail=False):
        if shown and not self.projects_in(text) and MOVIE.search(text):
            # A mutable result link may already point at tomorrow's export.
            names = set(MOVIE.findall(text.casefold()))
            refs = sorted({ref for name in names for _, ref in self.files.get(name, ()) if ref in shown})
        else:
            refs = self.resolve(text, when, hint, shown)
        formats = {f.lower().replace(":", "x") for f in FORMAT.findall(text)}
        if formats:
            refs = [r for r in refs if r in self.items and formats.intersection(self.items[r][2])]
        if len(refs) > 1:
            # One version per format, never different takes or an unexplained comparison.
            kinds = [self.items[r][2] for r in refs]
            if any(len(x) != 1 or None in x for x in kinds) or len(set.union(*kinds)) != len(refs):
                return {}
            if not detail and not re.search(r"\b(?:båda|bägge|alla formaten)\b", text, re.I):
                return {}
        return {r: self.items[r][1] for r in refs if r in self.items}
