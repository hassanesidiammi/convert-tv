import pytest

from convert_tv.subs.align import (
    STRATEGIES,
    OverlapAligner,
    bilingual_to_cues,
    make_aligner,
)
from convert_tv.subs.model import Cue
from convert_tv.subs.srt import parse_srt


def _load(fixtures):
    en = parse_srt((fixtures / "en_sample.srt").read_text(encoding="utf-8"), "en")
    fr = parse_srt((fixtures / "fr_sample.srt").read_text(encoding="utf-8"), "fr")
    return en, fr


def test_alignment_real_cases(fixtures):
    en, fr = _load(fixtures)
    bilingual = OverlapAligner().align(en, fr)

    # 3 groupes appariés + 1 orphelin (le titre "LE TRÔNE DE FER").
    assert len(bilingual) == 4

    orphan = bilingual[0]                       # trié par début : le titre à 00:00:05
    assert orphan.en == [] and orphan.fr_text == "LE TRÔNE DE FER"

    one_to_one = bilingual[1]                   # Magnificent / Magnifique (décalage 40 ms)
    assert one_to_one.en_text == "Magnificent."
    assert one_to_one.fr_text == "Magnifique."

    one_to_two = bilingual[2]                   # 1 réplique EN -> 2 répliques FR
    assert one_to_two.en_text == "Looks fresh-forged.\nIt is."
    assert len(one_to_two.fr) == 2
    assert one_to_two.fr_text == "Elle paraît neuve.\nElle l'est."


def test_drop_orphans(fixtures):
    en, fr = _load(fixtures)
    bilingual = OverlapAligner(keep_orphans=False).align(en, fr)
    assert len(bilingual) == 3
    assert all(b.en and b.fr for b in bilingual)


def test_no_spurious_link_between_adjacent_cues():
    # Deux répliques EN adjacentes ; une FR ne recouvre nettement qu'une seule.
    en = [Cue(1, 0, 5000, "First", "en"), Cue(2, 5000, 10000, "Second", "en")]
    fr = [Cue(1, 4900, 9900, "Deuxième", "fr")]
    bilingual = OverlapAligner().align(en, fr)
    linked = [b for b in bilingual if b.en and b.fr]
    assert len(linked) == 1
    assert linked[0].en_text == "Second"        # pas lié à "First" (recouvrement 100 ms)


def test_bilingual_to_cues(fixtures):
    en, fr = _load(fixtures)
    cues = bilingual_to_cues(OverlapAligner().align(en, fr))
    assert len(cues) == 4
    assert "Magnificent." in cues[1].text and "Magnifique." in cues[1].text


def test_make_aligner_factory(fixtures):
    en, fr = _load(fixtures)
    aligner = make_aligner("overlap", tolerance=500, min_overlap=0.2)
    assert isinstance(aligner, OverlapAligner)
    assert aligner.name == "overlap"
    # Même résultat que l'instanciation directe.
    assert len(aligner.align(en, fr)) == 4


def test_make_aligner_unknown_strategy():
    with pytest.raises(ValueError):
        make_aligner("nope")
    assert "overlap" in STRATEGIES
