"""Enricher par défaut : ne fait rien (mode hors-ligne, sans clé ni dépendance)."""

from .base import EpisodeInsights


class NoopEnricher:
    """Retourne une fiche vide. Permet à `learn` de tourner sans IA."""

    def enrich(self, *, en_text: str, fr_text: str | None,
               vocab: list[str], meta: dict) -> EpisodeInsights:
        return EpisodeInsights()
