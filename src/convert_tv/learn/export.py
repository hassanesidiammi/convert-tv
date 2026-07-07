"""Sérialisation des supports d'apprentissage (TSV/CSV/JSON, Markdown)."""

import csv
import io
import json

from .pairs import PairRow
from .vocab import VocabRow

_VOCAB_FIELDS = ["word", "freq", "example_en", "timecode", "example_fr"]


def _timecode(ms: int) -> str:
    ms = max(0, int(ms))
    h, ms = divmod(ms, 3_600_000)
    mn, ms = divmod(ms, 60_000)
    s = ms // 1000
    return f"{h:02d}:{mn:02d}:{s:02d}"


def format_vocab(rows: list[VocabRow], fmt: str = "tsv") -> str:
    """Formate la liste de vocabulaire. `fmt` ∈ {tsv, csv, json}."""
    if fmt == "json":
        return json.dumps([r.__dict__ for r in rows], ensure_ascii=False, indent=2) + "\n"

    delimiter = "\t" if fmt == "tsv" else ","
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=delimiter, lineterminator="\n")
    writer.writerow(_VOCAB_FIELDS)
    for r in rows:
        writer.writerow([r.word, r.freq, r.example_en, r.timecode, r.example_fr])
    return buf.getvalue()


def format_pairs(pairs: list[PairRow], fmt: str = "tsv") -> str:
    """Formate les paires EN↔FR. `fmt` ∈ {tsv, csv, json}."""
    if fmt == "json":
        return json.dumps(
            [{"timecode": _timecode(p.start), "en": p.en, "fr": p.fr} for p in pairs],
            ensure_ascii=False, indent=2,
        ) + "\n"

    delimiter = "\t" if fmt == "tsv" else ","
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=delimiter, lineterminator="\n")
    writer.writerow(["timecode", "en", "fr"])
    for p in pairs:
        writer.writerow([_timecode(p.start), p.en, p.fr])
    return buf.getvalue()
