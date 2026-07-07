"""Tables de langues et de codecs de sous-titres."""

# Codecs de sous-titres « texte » : convertibles en mov_text (mp4) et en .srt.
TEXT_SUB_CODECS = {
    "subrip", "srt", "ass", "ssa", "mov_text", "webvtt", "text",
    "microdvd", "subviewer", "subviewer1", "sami", "realtext", "vplayer", "pjs",
}
# Tout le reste (hdmv_pgs_subtitle, dvd_subtitle, dvb_subtitle, xsub, ...) = image,
# non convertible en mov_text : on le saute.

# Conversion code langue ISO 639-2 (3 lettres) -> 2 lettres (pour nommer les .srt).
LANG3_TO_2 = {
    "fre": "fr", "fra": "fr", "eng": "en", "spa": "es", "ger": "de", "deu": "de",
    "ita": "it", "por": "pt", "dut": "nl", "nld": "nl", "jpn": "ja", "rus": "ru",
    "ara": "ar", "chi": "zh", "zho": "zh", "kor": "ko", "pol": "pl", "tur": "tr",
    "swe": "sv", "nor": "no", "dan": "da", "fin": "fi", "ces": "cs", "cze": "cs",
    "gre": "el", "ell": "el", "heb": "he", "hun": "hu", "ron": "ro", "rum": "ro",
}


def to_lang2(lang: str | None) -> str | None:
    """Réduit un code langue en 2 lettres. Accepte déjà 2 lettres ou 3 lettres."""
    if not lang:
        return None
    low = lang.lower()
    if low in LANG3_TO_2:
        return LANG3_TO_2[low]
    if len(low) == 2:
        return low
    return None
