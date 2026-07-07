"""Extraction des pistes de sous-titres texte (en mémoire ou en .srt externes)."""

import subprocess
from pathlib import Path

from ..core.ffprobe import SubtitleStream
from ..core.term import OK, WARN
from .model import Cue
from .naming import compute_sub_names
from .srt import parse_srt


def extract_text_track(path: Path, rel: int, lang: str = "") -> list[Cue]:
    """Extrait la piste sous-titre texte d'index relatif `rel` en liste de `Cue`.

    Passe par ffmpeg (conversion en srt sur stdout) puis notre parseur maison.
    """
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(path),
        "-map", f"0:s:{rel}", "-f", "srt", "-c:s", "srt", "pipe:1",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"extraction sous-titre {rel} échouée")
    return parse_srt(res.stdout or "", lang=lang)


def extract_external_subs(
    inp: Path,
    text_subs: list[SubtitleStream],
    base: str,
    out_dir: Path,
) -> None:
    """Écrit chaque sous-titre texte dans un .srt externe à côté du média converti."""
    if not text_subs:
        return
    names = compute_sub_names(text_subs, base)
    for s, name in zip(text_subs, names):
        srt_path = out_dir / name
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(inp), "-map", f"0:s:{s.rel}", "-c:s", "srt", str(srt_path),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
            print(f"   {OK} sous-titre  -> {name}")
        else:
            print(f"   {WARN} sous-titre '{name}' non extrait (piste {s.rel}).")
            srt_path.unlink(missing_ok=True)
