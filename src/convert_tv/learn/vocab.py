"""Extraction du vocabulaire : fréquences + phrase-exemple + timecode + traduction."""

from collections import Counter
from dataclasses import dataclass

from ..subs.model import BilingualCue, Cue
from .tokenize import lemmatize, tokenize


@dataclass(slots=True)
class VocabRow:
    word: str
    freq: int
    example_en: str
    timecode: str          # HH:MM:SS
    example_fr: str = ""


def _timecode(ms: int) -> str:
    ms = max(0, int(ms))
    h, ms = divmod(ms, 3_600_000)
    mn, ms = divmod(ms, 60_000)
    s = ms // 1000
    return f"{h:02d}:{mn:02d}:{s:02d}"


def _oneline(text: str) -> str:
    return " ".join(text.split())


def _fr_index(bilingual: list[BilingualCue] | None) -> dict[int, str]:
    """Associe l'identité de chaque cue EN à la traduction FR de son groupe."""
    index: dict[int, str] = {}
    if not bilingual:
        return index
    for b in bilingual:
        fr = _oneline(b.fr_text)
        if fr:
            for c in b.en:
                index[id(c)] = fr
    return index


def build_vocab(
    en_cues: list[Cue],
    stopwords: frozenset[str],
    min_freq: int = 2,
    top: int | None = None,
    bilingual: list[BilingualCue] | None = None,
) -> list[VocabRow]:
    """Construit la liste de vocabulaire triée par fréquence décroissante."""
    counts: Counter[str] = Counter()
    first_cue: dict[str, Cue] = {}
    fr_index = _fr_index(bilingual)

    for cue in en_cues:
        for token in tokenize(cue.text):
            # Filtre AVANT lemmatisation : sinon "this" -> "thi" échapperait au filtre.
            if token in stopwords:
                continue
            lemma = lemmatize(token)
            if len(lemma) < 3 or lemma in stopwords:
                continue
            counts[lemma] += 1
            first_cue.setdefault(lemma, cue)

    rows: list[VocabRow] = []
    for lemma, freq in counts.items():
        if freq < min_freq:
            continue
        cue = first_cue[lemma]
        rows.append(VocabRow(
            word=lemma,
            freq=freq,
            example_en=_oneline(cue.text),
            timecode=_timecode(cue.start),
            example_fr=fr_index.get(id(cue), ""),
        ))

    rows.sort(key=lambda r: (-r.freq, r.word))
    if top is not None:
        rows = rows[:top]
    return rows
