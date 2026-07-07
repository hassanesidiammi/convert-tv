"""Parseur / sérialiseur SubRip (.srt) — maison, zéro dépendance.

Le format .srt est trivial : des blocs séparés par une ligne vide, chaque bloc
étant `[index]` / `HH:MM:SS,mmm --> HH:MM:SS,mmm` / une ou plusieurs lignes de texte.
On gère les cas réels : BOM, fins de ligne CRLF, millisecondes manquantes,
séparateur décimal `.` ou `,`, index absent.
"""

import re

from .model import Cue

_TIME_RE = re.compile(r"(\d+):(\d{1,2}):(\d{1,2})[,.](\d{1,3})")
_TIME_NOMS_RE = re.compile(r"(\d+):(\d{1,2}):(\d{1,2})$")
_TAG_RE = re.compile(r"<[^>]+>")            # <i>, <b>, <font ...>
_ASS_RE = re.compile(r"\{[^}]*\}")          # override ASS {\an8}


def parse_time(stamp: str) -> int:
    """`HH:MM:SS,mmm` (ou `.mmm`, ou sans ms) -> millisecondes entières."""
    stamp = stamp.strip()
    m = _TIME_RE.search(stamp)
    if m:
        h, mn, s, ms = m.groups()
        ms = (ms + "000")[:3]               # normalise 1-3 chiffres -> ms
        return ((int(h) * 60 + int(mn)) * 60 + int(s)) * 1000 + int(ms)
    m = _TIME_NOMS_RE.search(stamp)
    if m:
        h, mn, s = m.groups()
        return ((int(h) * 60 + int(mn)) * 60 + int(s)) * 1000
    raise ValueError(f"timecode invalide : {stamp!r}")


def format_time(ms: int) -> str:
    """millisecondes -> `HH:MM:SS,mmm`."""
    ms = max(0, int(ms))
    h, ms = divmod(ms, 3_600_000)
    mn, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{mn:02d}:{s:02d},{ms:03d}"


def _clean(text: str) -> str:
    """Retire les balises de style ; conserve les retours à la ligne internes."""
    text = _TAG_RE.sub("", text)
    text = _ASS_RE.sub("", text)
    return text.strip()


def parse_srt(raw: str, lang: str = "") -> list[Cue]:
    """Convertit le contenu d'un .srt en liste de `Cue` triée par début."""
    raw = raw.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n")
    cues: list[Cue] = []
    auto_index = 0

    for block in re.split(r"\n\s*\n", raw):
        lines = [ln for ln in block.split("\n") if ln.strip() != ""]
        if not lines:
            continue

        # Trouver la ligne de timing (celle qui contient "-->").
        time_idx = next((i for i, ln in enumerate(lines) if "-->" in ln), None)
        if time_idx is None:
            continue
        left, _, right = lines[time_idx].partition("-->")
        try:
            start, end = parse_time(left), parse_time(right)
        except ValueError:
            continue

        # Index explicite = première ligne numérique avant le timing.
        idx = None
        if time_idx > 0 and lines[0].strip().isdigit():
            idx = int(lines[0].strip())
        auto_index += 1
        text = _clean("\n".join(lines[time_idx + 1:]))
        if not text:
            continue
        cues.append(Cue(index=idx or auto_index, start=start, end=end, text=text, lang=lang))

    cues.sort(key=lambda c: (c.start, c.end))
    return cues


def serialize_srt(cues: list[Cue]) -> str:
    """Sérialise une liste de `Cue` en texte .srt (ré-indexée à partir de 1)."""
    out: list[str] = []
    for i, c in enumerate(cues, 1):
        out.append(str(i))
        out.append(f"{format_time(c.start)} --> {format_time(c.end)}")
        out.append(c.text)
        out.append("")
    return "\n".join(out) + ("\n" if out else "")
