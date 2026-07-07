"""Noms de fichiers .srt externes, basés sur le nom du média."""

from ..core.ffprobe import SubtitleStream


def compute_sub_names(text_subs: list[SubtitleStream], base: str) -> list[str]:
    """
    - 1 seule piste  -> base.srt
    - plusieurs      -> base.<lang>.srt  (base.fr.srt, base.en.srt, ...)
    Gère les collisions (même langue 2x) avec un suffixe numérique.
    """
    names: list[str] = []
    used: set[str] = set()
    single = len(text_subs) == 1
    for s in text_subs:
        if single:
            name = f"{base}.srt"
        else:
            lang = s.lang2 or s.lang or "und"
            name = f"{base}.{lang}.srt"
        if name in used:                       # collision -> .2, .3, ...
            stem, n = name[:-4], 2
            while f"{stem}.{n}.srt" in used:
                n += 1
            name = f"{stem}.{n}.srt"
        used.add(name)
        names.append(name)
    return names
