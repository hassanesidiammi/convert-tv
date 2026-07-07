from convert_tv.core.ffprobe import find_track, parse_probe_json


def test_parse_probe_json(fixtures):
    streams = parse_probe_json((fixtures / "streams_probe.json").read_text(encoding="utf-8"))

    assert len(streams.video) == 1
    assert len(streams.audio) == 2
    assert len(streams.subs) == 3          # 2 subrip (texte) + 1 pgs (image) ; data ignoré

    # Index relatifs par type.
    assert [a.rel for a in streams.audio] == [0, 1]
    assert [a.lang for a in streams.audio] == ["eng", "fre"]
    assert streams.audio[1].channels == 6

    text = streams.text_subs()
    assert len(text) == 2                   # le PGS (image) est exclu
    assert {s.lang2 for s in text} == {"en", "fr"}
    pgs = [s for s in streams.subs if not s.is_text]
    assert pgs[0].codec == "hdmv_pgs_subtitle"


def test_find_track(fixtures):
    streams = parse_probe_json((fixtures / "streams_probe.json").read_text(encoding="utf-8"))
    en = find_track(streams.subs, "en")
    fr = find_track(streams.subs, "fr")
    assert en is not None and en.lang == "eng" and en.is_text
    assert fr is not None and fr.codec == "subrip"      # 1re piste FR TEXTE, pas le PGS
    assert find_track(streams.subs, "de") is None


def test_und_language_becomes_none():
    raw = '{"streams":[{"codec_type":"audio","codec_name":"aac","tags":{"language":"und"}}]}'
    streams = parse_probe_json(raw)
    assert streams.audio[0].lang is None
