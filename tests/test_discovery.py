from convert_tv.core.discovery import CONVERT_EXTS, MEDIA_EXTS, collect_inputs


def _touch(p):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"")


def test_single_file(tmp_path):
    f = tmp_path / "movie.mkv"
    _touch(f)
    assert collect_inputs(f, False, tmp_path / "out", CONVERT_EXTS) == [f]
    # Mauvaise extension pour `convert` :
    mp4 = tmp_path / "movie.mp4"
    _touch(mp4)
    assert collect_inputs(mp4, False, tmp_path / "out", CONVERT_EXTS) == []


def test_dir_non_recursive_convert(tmp_path):
    _touch(tmp_path / "a.mkv")
    _touch(tmp_path / "b.mp4")
    _touch(tmp_path / "sub" / "c.mkv")
    _touch(tmp_path / "converti" / "x.mkv")     # dossier de sortie -> exclu
    got = collect_inputs(tmp_path, False, tmp_path / "converti", CONVERT_EXTS)
    assert [p.name for p in got] == ["a.mkv"]


def test_dir_recursive_excludes_output(tmp_path):
    _touch(tmp_path / "a.mkv")
    _touch(tmp_path / "sub" / "c.mkv")
    _touch(tmp_path / "converti" / "x.mkv")
    got = collect_inputs(tmp_path, True, tmp_path / "converti", CONVERT_EXTS)
    assert sorted(p.name for p in got) == ["a.mkv", "c.mkv"]


def test_media_exts_include_mp4(tmp_path):
    _touch(tmp_path / "a.mkv")
    _touch(tmp_path / "b.mp4")
    got = collect_inputs(tmp_path, False, tmp_path / "out", MEDIA_EXTS)
    assert sorted(p.name for p in got) == ["a.mkv", "b.mp4"]
