"""Paires de phrases alignées EN↔FR (pour flashcards / révision)."""

from dataclasses import dataclass

from ..core.textfmt import oneline
from ..subs.model import BilingualCue


@dataclass(slots=True)
class PairRow:
    start: int          # ms
    en: str
    fr: str


def build_pairs(bilingual: list[BilingualCue]) -> list[PairRow]:
    """Ne garde que les groupes ayant à la fois de l'anglais et du français."""
    pairs: list[PairRow] = []
    for b in bilingual:
        en, fr = oneline(b.en_text), oneline(b.fr_text)
        if en and fr:
            pairs.append(PairRow(start=b.start, en=en, fr=fr))
    return pairs
