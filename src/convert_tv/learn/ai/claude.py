"""Backend d'enrichissement via l'API Claude (dépendance optionnelle `anthropic`).

Import PARESSEUX de `anthropic` : ce module n'est chargé que si `learn --ai` est
utilisé, et il échoue proprement si le paquet ou la clé API manquent.

Leviers de coût (l'enrichissement est volumineux et non urgent) :
- prompt caching : le prompt système est stable entre épisodes -> lecture ~10x moins
  chère dès le 2e épisode (cache_control ephemeral sur le bloc système) ;
- Batch API : pour enrichir une saison entière en un lot asynchrone (-50 %), voir
  `client.messages.batches` — non câblé ici (enrichissement épisode par épisode).
"""

import json
import os

from .base import EpisodeInsights, Enricher, Idiom

DEFAULT_MODEL = "claude-opus-4-8"     # meilleure qualité ; sonnet/haiku pour le coût
MAX_TRANSCRIPT_CHARS = 200_000        # borne de sécurité (contexte 1M tokens dispo)

_SYSTEM = """\
Tu es un professeur d'anglais qui prépare des fiches d'étude à partir du transcript \
d'un épisode de série. Le public est un apprenant francophone.
À partir du texte anglais fourni (et de sa traduction française si présente), produis :
- un résumé bref et clair de l'épisode ;
- le niveau CECRL estimé de l'anglais parlé (A1 à C2) ;
- les expressions idiomatiques et tournures utiles, avec leur sens en anglais ET en \
français, et un court exemple ;
- quelques points de grammaire remarquables.
Réponds uniquement selon le schéma JSON imposé, en français pour les explications."""

_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "cefr_level": {"type": "string"},
        "idioms": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "expr": {"type": "string"},
                    "meaning_en": {"type": "string"},
                    "meaning_fr": {"type": "string"},
                    "example": {"type": "string"},
                },
                "required": ["expr", "meaning_en", "meaning_fr", "example"],
                "additionalProperties": False,
            },
        },
        "grammar_points": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["summary", "cefr_level", "idioms", "grammar_points"],
    "additionalProperties": False,
}


class ClaudeEnricher(Enricher):
    def __init__(self, model: str = DEFAULT_MODEL, api_key_env: str = "ANTHROPIC_API_KEY"):
        try:
            import anthropic
        except ImportError as e:                 # dépendance optionnelle absente
            raise RuntimeError(
                "L'enrichissement IA nécessite le paquet 'anthropic'. "
                "Installe-le :  pipx install \"convert-tv[ai]\"  (ou  pip install anthropic)."
            ) from e

        if not os.environ.get(api_key_env):
            raise RuntimeError(
                f"Variable d'environnement {api_key_env} absente : impossible d'appeler l'API."
            )

        self._model = model
        self._client = anthropic.Anthropic()     # lit la clé depuis l'environnement

    def enrich(self, *, en_text: str, fr_text: str | None,
               vocab: list[str], meta: dict) -> EpisodeInsights:
        transcript = en_text[:MAX_TRANSCRIPT_CHARS]
        parts = [f"Transcript anglais :\n{transcript}"]
        if fr_text:
            parts.append(f"\nTraduction française (extrait) :\n{fr_text[:MAX_TRANSCRIPT_CHARS]}")
        if vocab:
            parts.append("\nMots fréquents repérés : " + ", ".join(vocab[:50]))
        title = meta.get("title", "épisode")
        parts.append(f"\nProduis la fiche d'étude pour : {title}")

        resp = self._client.messages.create(
            model=self._model,
            max_tokens=8000,
            thinking={"type": "adaptive"},        # analyse d'idiomes / grammaire
            # Prompt système stable -> mis en cache (lecture ~10x moins chère ensuite).
            system=[{"type": "text", "text": _SYSTEM,
                     "cache_control": {"type": "ephemeral"}}],
            output_config={"format": {"type": "json_schema", "schema": _SCHEMA}},
            messages=[{"role": "user", "content": "\n".join(parts)}],
        )

        if resp.stop_reason == "refusal":
            raise RuntimeError("La requête a été refusée par les classificateurs de sécurité.")

        text = next((b.text for b in resp.content if b.type == "text"), "")
        return _parse(text)


def _parse(text: str) -> EpisodeInsights:
    data = json.loads(text or "{}")
    idioms = [
        Idiom(
            expr=i.get("expr", ""),
            meaning_en=i.get("meaning_en", ""),
            meaning_fr=i.get("meaning_fr", ""),
            example=i.get("example", ""),
        )
        for i in data.get("idioms", [])
    ]
    return EpisodeInsights(
        summary=data.get("summary", ""),
        cefr_level=data.get("cefr_level", ""),
        idioms=idioms,
        grammar_points=list(data.get("grammar_points", [])),
    )
