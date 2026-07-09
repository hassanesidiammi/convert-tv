from convert_tv.shadow.pack import build_pack, select_lines, translate_line
from convert_tv.subs.model import Cue


def test_select_lines_filters_length_and_duration():
    cues = [
        Cue(0, 2000, "yes no", "en"),                          # 2 mots -> exclu
        Cue(2000, 4000, "this is a good line to say", "en"),   # 7 mots -> ok
        Cue(4000, 4400, "plenty of words here but way too brief", "en"),  # 400 ms -> exclu
        Cue(5000, 8000, " ".join(["word"] * 20), "en"),        # 20 mots -> exclu
    ]
    got = select_lines(cues, count=18)
    assert len(got) == 1
    assert got[0].text == "this is a good line to say"


def test_select_lines_spreads_across_episode():
    cues = [Cue(i * 3000, i * 3000 + 2000, "this is a fine sentence to say", "en")
            for i in range(40)]
    got = select_lines(cues, count=10)
    assert len(got) == 10
    assert got[0].start == 0                       # commence au début
    assert got[-1].start >= cues[30].start         # couvre bien la fin


def test_translate_line_picks_overlapping_fr():
    en = Cue(1000, 3000, "Get it together", "en")
    fr = [
        Cue(0, 900, "Avant", "fr"),
        Cue(1050, 2900, "Ressaisis-toi", "fr"),   # recouvre nettement
        Cue(3500, 5000, "Après", "fr"),
    ]
    assert translate_line(en, fr) == "Ressaisis-toi"    # pas le pavé entier, juste la ligne


def test_translate_line_no_overlap_returns_empty():
    en = Cue(10_000, 12_000, "hello there", "en")
    fr = [Cue(0, 900, "loin", "fr")]
    assert translate_line(en, fr) == ""


def test_build_pack_contains_timecode_en_and_fr():
    line = Cue(65_000, 67_000, "Get it together", "en")
    md = build_pack("Ep1", "sous-titres anglais", [line], {id(line): "Ressaisis-toi"})
    assert "01:05" in md            # hms(65000)
    assert "Get it together" in md
    assert "Ressaisis-toi" in md
    assert "sous-titres anglais" in md
