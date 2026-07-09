from convert_tv.core.prereq import check_ai, check_asr


def test_check_ai_reports_missing_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    problems = check_ai()
    assert any("ANTHROPIC_API_KEY" in p for p in problems)


def test_check_asr_returns_list():
    # Retourne une liste de problèmes (vide si faster-whisper installé).
    assert isinstance(check_asr(), list)
