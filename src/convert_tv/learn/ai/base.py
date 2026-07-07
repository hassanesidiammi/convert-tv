"""Contrat de la couche d'enrichissement IA (isolé du reste du package).

Tout le pipeline `learn` fonctionne avec l'implémentation par défaut `NoopEnricher`,
sans clé API ni dépendance. Le backend Claude n'est chargé que si `--ai` est passé.
"""

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(slots=True)
class Idiom:
    expr: str
    meaning_en: str
    meaning_fr: str
    example: str = ""


@dataclass(slots=True)
class EpisodeInsights:
    summary: str = ""
    cefr_level: str = ""            # niveau CECRL estimé (A2, B1, ...)
    idioms: list[Idiom] = field(default_factory=list)
    grammar_points: list[str] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not (self.summary or self.cefr_level or self.idioms or self.grammar_points)


class Enricher(Protocol):
    """Produit une fiche pédagogique à partir du transcript d'un épisode."""

    def enrich(
        self,
        *,
        en_text: str,
        fr_text: str | None,
        vocab: list[str],
        meta: dict,
    ) -> EpisodeInsights: ...


def insights_to_markdown(insights: EpisodeInsights, title: str) -> str:
    """Rend une `EpisodeInsights` en fiche Markdown lisible."""
    lines = [f"# Fiche d'apprentissage — {title}", ""]
    if insights.cefr_level:
        lines += [f"**Niveau CECRL estimé :** {insights.cefr_level}", ""]
    if insights.summary:
        lines += ["## Résumé", insights.summary, ""]
    if insights.idioms:
        lines += ["## Expressions & idiomes", ""]
        for it in insights.idioms:
            lines.append(f"- **{it.expr}** — {it.meaning_fr}")
            if it.meaning_en:
                lines.append(f"  - _EN_ : {it.meaning_en}")
            if it.example:
                lines.append(f"  - _ex._ : {it.example}")
        lines.append("")
    if insights.grammar_points:
        lines += ["## Points de grammaire", ""]
        lines += [f"- {g}" for g in insights.grammar_points]
        lines.append("")
    return "\n".join(lines)
