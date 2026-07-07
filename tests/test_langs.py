from convert_tv.core.langs import TEXT_SUB_CODECS, to_lang2


def test_to_lang2():
    assert to_lang2("fre") == "fr"
    assert to_lang2("fra") == "fr"
    assert to_lang2("eng") == "en"
    assert to_lang2("en") == "en"          # déjà 2 lettres
    assert to_lang2(None) is None
    assert to_lang2("und") is None
    assert to_lang2("xyz") is None         # inconnu


def test_text_sub_codecs():
    assert "subrip" in TEXT_SUB_CODECS
    assert "ass" in TEXT_SUB_CODECS
    assert "mov_text" in TEXT_SUB_CODECS
    assert "hdmv_pgs_subtitle" not in TEXT_SUB_CODECS   # sous-titre image
    assert "dvd_subtitle" not in TEXT_SUB_CODECS
