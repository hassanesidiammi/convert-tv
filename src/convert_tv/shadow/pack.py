"""Sélection des répliques de shadowing et génération du pack Markdown."""

import re

from ..core.textfmt import hms, oneline
from ..subs.model import Cue

_WORD_RE = re.compile(r"[A-Za-z']+")


def _word_count(text: str) -> int:
    return len(_WORD_RE.findall(text))


def select_lines(
    cues: list[Cue],
    count: int = 18,
    min_words: int = 4,
    max_words: int = 14,
    min_dur_ms: int = 1000,
) -> list[Cue]:
    """Choisit des répliques adaptées au shadowing : ni trop courtes ni trop longues,
    réparties régulièrement sur tout le média."""
    candidates = [
        c for c in cues
        if min_words <= _word_count(c.text) <= max_words and (c.end - c.start) >= min_dur_ms
    ]
    if len(candidates) <= count:
        return candidates
    step = len(candidates) / count           # échantillonnage régulier (couvre tout l'épisode)
    return [candidates[min(len(candidates) - 1, int(i * step))] for i in range(count)]


def translate_line(en: Cue, fr_sorted: list[Cue], tol_ms: int = 300) -> str:
    """Traduction d'UNE réplique : les sous-titres FR qui recouvrent sa fenêtre temporelle.

    Contrairement à l'alignement en groupes (pour les sous-titres bilingues), on veut ici
    une traduction serrée, réplique par réplique — donc un recouvrement direct.
    """
    hits: list[tuple[int, Cue]] = []
    for f in fr_sorted:
        if f.start > en.end + tol_ms:
            break                                # trié par début : plus rien ne peut recouvrir
        if f.end < en.start - tol_ms:
            continue
        hits.append((min(en.end, f.end) - max(en.start, f.start), f))
    if not hits:
        return ""
    positive = [f for ov, f in hits if ov > 0]
    chosen = positive if positive else [max(hits, key=lambda x: x[0])[1]]
    chosen.sort(key=lambda c: c.start)
    return oneline(" ".join(c.text for c in chosen))


def build_pack(title: str, source: str, lines: list[Cue], fr_by_id: dict[int, str]) -> str:
    """Construit le pack Markdown (intro + tableau timecode / anglais / français)."""
    out = [
        f"# Pack de shadowing — {title}",
        "",
        f"**Source du texte anglais** : {source}. Les timecodes (≈) situent la réplique "
        "dans l'épisode.",
        "",
        "## Méthode (5-10 min)",
        "1. Va au timecode, **écoute** la réplique.",
        "2. **Pause**, répète en imitant le **rythme** et la **mélodie** (pas juste les mots).",
        "3. **Enregistre-toi**, compare à l'original.",
        "4. 5-6 phrases par séance, 5-10× chacune.",
        "",
        "| ≈ | Anglais | Français |",
        "|---|---|---|",
    ]
    for c in lines:
        en = oneline(c.text).replace("|", "\\|")
        fr = fr_by_id.get(id(c), "").replace("|", "\\|")
        out.append(f"| {hms(c.start)} | {en} | {fr} |")
    out.append("")
    return "\n".join(out)
