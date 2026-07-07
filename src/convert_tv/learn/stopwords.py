"""Chargement de la liste de stopwords anglais embarquée."""

from importlib import resources
from functools import lru_cache


@lru_cache(maxsize=1)
def load_stopwords() -> frozenset[str]:
    """Retourne l'ensemble des mots-outils (depuis data/stopwords_en.txt)."""
    text = resources.files("convert_tv.data").joinpath("stopwords_en.txt").read_text(
        encoding="utf-8"
    )
    words = set()
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            words.add(line.lower())
    return frozenset(words)
