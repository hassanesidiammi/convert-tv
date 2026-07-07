from convert_tv.core.ffprobe import SubtitleStream
from convert_tv.subs.naming import compute_sub_names


def _sub(rel, lang, lang2):
    return SubtitleStream(rel=rel, codec="subrip", lang=lang, is_text=True, lang2=lang2)


def test_single_track():
    assert compute_sub_names([_sub(0, "eng", "en")], "ep") == ["ep.srt"]


def test_multi_tracks():
    subs = [_sub(0, "eng", "en"), _sub(1, "fre", "fr")]
    assert compute_sub_names(subs, "ep") == ["ep.en.srt", "ep.fr.srt"]


def test_collision_same_language():
    subs = [_sub(0, "fre", "fr"), _sub(1, "fre", "fr")]
    assert compute_sub_names(subs, "ep") == ["ep.fr.srt", "ep.fr.2.srt"]
