"""Sérialiseur Advanced SubStation Alpha (.ass) pour sous-titres bilingues.

Deux styles : l'anglais en haut (blanc), le français en dessous (jaune, plus petit),
plus lisible qu'un simple empilement .srt.
"""

from .model import BilingualCue

_HEADER = """\
[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, Italic, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: EN,Arial,54,&H00FFFFFF,&H00000000,&H64000000,0,0,1,2,1,2,40,40,60,1
Style: FR,Arial,44,&H0000E5FF,&H00000000,&H64000000,0,1,1,2,1,2,40,40,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _ass_time(ms: int) -> str:
    """millisecondes -> `H:MM:SS.cc` (centisecondes, format .ass)."""
    ms = max(0, int(ms))
    h, ms = divmod(ms, 3_600_000)
    mn, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:d}:{mn:02d}:{s:02d}.{ms // 10:02d}"


def _ass_text(text: str) -> str:
    return text.replace("\n", r"\N")


def serialize_ass(bilingual: list[BilingualCue]) -> str:
    """Produit un fichier .ass avec une ligne EN et une ligne FR par groupe."""
    lines = [_HEADER.rstrip("\n")]
    for b in bilingual:
        start, end = _ass_time(b.start), _ass_time(b.end)
        if b.en_text:
            lines.append(f"Dialogue: 0,{start},{end},EN,,0,0,0,,{_ass_text(b.en_text)}")
        if b.fr_text:
            lines.append(f"Dialogue: 0,{start},{end},FR,,0,0,0,,{_ass_text(b.fr_text)}")
    return "\n".join(lines) + "\n"
