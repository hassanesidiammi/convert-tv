from convert_tv.learn.stopwords import load_stopwords
from convert_tv.learn.tokenize import lemmatize, tokenize
from convert_tv.learn.vocab import build_vocab
from convert_tv.subs.model import Cue


def test_tokenize_apostrophes():
    assert tokenize("Don't stop — it's Winterfell!") == ["don't", "stop", "it's", "winterfell"]


def test_lemmatize_rules():
    assert lemmatize("dragons") == "dragon"
    assert lemmatize("flies") == "fly"
    assert lemmatize("running") == "run"
    assert lemmatize("tried") == "try"
    assert lemmatize("stopped") == "stop"


def test_build_vocab_frequency_and_filtering():
    cues = [
        Cue(1, 0, 1000, "The dragon flies over the castle.", "en"),
        Cue(2, 1000, 2000, "A dragon guards the gold.", "en"),
        Cue(3, 2000, 3000, "Winter is coming.", "en"),
    ]
    rows = build_vocab(cues, load_stopwords(), min_freq=2)
    # Seul "dragon" apparaît deux fois ; les mots-outils (the, a, is, over) sont filtrés.
    assert [r.word for r in rows] == ["dragon"]
    assert rows[0].freq == 2
    assert rows[0].timecode == "00:00:00"
    assert "dragon" in rows[0].example_en.lower()


def test_stopword_survives_lemmatization():
    # Régression : "this" ne doit pas devenir "thi" et échapper au filtre stopwords.
    cues = [Cue(1, 0, 1000, "This this this sword.", "en")]
    rows = build_vocab(cues, load_stopwords(), min_freq=1)
    words = {r.word for r in rows}
    assert "thi" not in words and "this" not in words
    assert "sword" in words


def test_build_vocab_top_and_no_stopwords():
    cues = [Cue(1, 0, 1000, "the the the sword sword", "en")]
    rows = build_vocab(cues, frozenset(), min_freq=1, top=1)
    assert len(rows) == 1
    assert rows[0].word == "the"                # stopwords désactivés + le plus fréquent
