"""Petits helpers de formatage partagés (timecodes, normalisation de texte)."""


def hms(ms: int) -> str:
    """millisecondes -> `HH:MM:SS`."""
    ms = max(0, int(ms))
    h, ms = divmod(ms, 3_600_000)
    mn, ms = divmod(ms, 60_000)
    return f"{h:02d}:{mn:02d}:{ms // 1000:02d}"


def hms_ms(ms: int) -> str:
    """millisecondes -> `HH:MM:SS,mmm` (format SubRip)."""
    ms = max(0, int(ms))
    h, ms = divmod(ms, 3_600_000)
    mn, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{mn:02d}:{s:02d},{ms:03d}"


def oneline(text: str) -> str:
    """Réduit un texte à une seule ligne (espaces multiples normalisés)."""
    return " ".join(text.split())
