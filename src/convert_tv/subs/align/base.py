"""Contrat commun des stratégies d'alignement (merge EN/FR).

Une stratégie prend deux pistes (répliques anglaises et françaises) et produit
des répliques bilingues alignées. Toutes les stratégies partagent ce contrat ;
seul l'algorithme derrière varie (chevauchement temporel, découpage en phrases,
IA, ...).
"""

from typing import Protocol

from ..model import BilingualCue, Cue


class Aligner(Protocol):
    """Fusionne une piste EN et une piste FR en répliques bilingues."""

    name: str

    def align(self, en: list[Cue], fr: list[Cue]) -> list[BilingualCue]: ...


def bilingual_to_cues(bilingual: list[BilingualCue]) -> list[Cue]:
    """Aplati des `BilingualCue` en `Cue` (anglais puis français) pour un .srt.

    Indépendant de la stratégie : utilisable en sortie de n'importe quel `Aligner`.
    """
    cues: list[Cue] = []
    for b in bilingual:
        parts = [t for t in (b.en_text, b.fr_text) if t]
        cues.append(Cue(index=0, start=b.start, end=b.end, text="\n".join(parts)))
    return cues
