from convert_tv.subs.srt import format_time, parse_srt, parse_time, serialize_srt


def test_parse_basic(fixtures):
    cues = parse_srt((fixtures / "en_sample.srt").read_text(encoding="utf-8"), lang="en")
    assert len(cues) == 3
    assert cues[0].text == "Magnificent."
    assert cues[0].start == 10_000 and cues[0].end == 12_000
    assert cues[1].text == "Looks fresh-forged.\nIt is."   # multi-lignes conservées
    assert all(c.lang == "en" for c in cues)


def test_parse_time_roundtrip():
    assert parse_time("00:03:47,519") == (3 * 60 + 47) * 1000 + 519
    assert parse_time("01:00:00.250") == 3_600_000 + 250      # séparateur '.'
    assert parse_time("00:00:05") == 5_000                    # sans millisecondes
    assert format_time(parse_time("00:03:47,519")) == "00:03:47,519"


def test_serialize_roundtrip(fixtures):
    cues = parse_srt((fixtures / "en_sample.srt").read_text(encoding="utf-8"))
    reparsed = parse_srt(serialize_srt(cues))
    assert [(c.start, c.end, c.text) for c in cues] == \
           [(c.start, c.end, c.text) for c in reparsed]


def test_malformed(fixtures):
    cues = parse_srt((fixtures / "malformed.srt").read_text(encoding="utf-8"))
    assert len(cues) == 4                                     # BOM, ms manquantes, sans index, tags
    assert cues[0].text == "Has a BOM and CRLF."             # BOM retiré
    assert cues[1].end == 5_000                               # ms manquantes tolérées
    assert cues[2].text == "No index line here."             # bloc sans ligne d'index
    assert cues[3].text == "Styled text."                    # balises <i> et {\an8} nettoyées
