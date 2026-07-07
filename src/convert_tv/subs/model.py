"""Structures de données des sous-titres."""

from dataclasses import dataclass, field


@dataclass(slots=True)
class Cue:
    """Une réplique de sous-titre. Les temps sont en millisecondes entières."""
    index: int
    start: int
    end: int
    text: str
    lang: str = ""


@dataclass(slots=True)
class BilingualCue:
    """Un groupe aligné : 0..N cues anglaises + 0..N cues françaises."""
    start: int
    end: int
    en: list[Cue] = field(default_factory=list)
    fr: list[Cue] = field(default_factory=list)

    @property
    def en_text(self) -> str:
        return "\n".join(c.text for c in self.en if c.text)

    @property
    def fr_text(self) -> str:
        return "\n".join(c.text for c in self.fr if c.text)
