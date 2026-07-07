"""Résumé lisible des pistes détectées avant conversion."""

from ..core.ffprobe import Streams
from ..core.term import INFO, WARN


def describe_streams(streams: Streams, external_srt: bool) -> None:
    """Affiche un petit récapitulatif des pistes audio / sous-titres."""
    langs = [a.lang or "?" for a in streams.audio]
    text_subs = streams.text_subs()
    img_subs = [s for s in streams.subs if not s.is_text]

    print(f"   {INFO} audio : {len(streams.audio)} piste(s) [{', '.join(langs)}] -> AAC stéréo")
    if text_subs:
        slangs = [s.lang or "?" for s in text_subs]
        cible = "mov_text + .srt" if external_srt else "mov_text"
        print(f"   {INFO} subs  : {len(text_subs)} texte [{', '.join(slangs)}] -> {cible}")
    if img_subs:
        ic = [s.codec for s in img_subs]
        print(f"   {WARN} subs image ignorés (non lisibles en mp4) : {', '.join(ic)}")
