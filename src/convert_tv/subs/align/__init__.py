"""Alignement bilingue (merge EN/FR) — stratégies interchangeables (pattern Strategy).

Sélectionne une stratégie par nom via `make_aligner`. Le contrat commun est le
`Protocol Aligner` : ajouter une stratégie (ex. découpage en phrases, ou IA) se
fait sans toucher aux appelants.
"""

from .base import Aligner, bilingual_to_cues
from .overlap import (
    DEFAULT_MAX_LINKS,
    DEFAULT_MIN_OVERLAP,
    DEFAULT_TOLERANCE_MS,
    OverlapAligner,
)

# Stratégies disponibles (à étendre : "sentence", "ai", ...).
STRATEGIES = ("overlap",)


def make_aligner(name: str = "overlap", **opts) -> Aligner:
    """Fabrique la stratégie d'alignement demandée.

    Point d'extension unique : une nouvelle stratégie = une branche ici + sa classe.
    Les backends lourds (ex. IA) seront importés paresseusement dans leur branche.
    """
    if name == "overlap":
        return OverlapAligner(**opts)
    # Exemples à venir (import paresseux pour ne pas payer la dépendance si inutilisée) :
    # if name == "sentence":
    #     from .sentence import SentenceAligner
    #     return SentenceAligner(**opts)
    # if name == "ai":
    #     from .ai import AIAligner
    #     return AIAligner(**opts)
    raise ValueError(
        f"stratégie de merge inconnue : {name!r} (disponibles : {', '.join(STRATEGIES)})"
    )


__all__ = [
    "Aligner",
    "OverlapAligner",
    "make_aligner",
    "bilingual_to_cues",
    "STRATEGIES",
    "DEFAULT_TOLERANCE_MS",
    "DEFAULT_MIN_OVERLAP",
    "DEFAULT_MAX_LINKS",
]
