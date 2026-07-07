from convert_tv.learn.ai.base import EpisodeInsights, Idiom, insights_to_markdown
from convert_tv.learn.ai.noop import NoopEnricher


def test_noop_returns_empty_insights():
    enricher = NoopEnricher()
    insights = enricher.enrich(en_text="Hello", fr_text="Bonjour", vocab=["hello"], meta={})
    assert isinstance(insights, EpisodeInsights)
    assert insights.is_empty()


def test_insights_to_markdown():
    insights = EpisodeInsights(
        summary="Un chevalier reçoit une épée.",
        cefr_level="B1",
        idioms=[Idiom(expr="fresh-forged", meaning_en="newly made",
                      meaning_fr="fraîchement forgée", example="Looks fresh-forged.")],
        grammar_points=["Present perfect vs prétérit"],
    )
    md = insights_to_markdown(insights, "GoT S04E01")
    assert "# Fiche d'apprentissage — GoT S04E01" in md
    assert "B1" in md
    assert "fresh-forged" in md
    assert "Present perfect" in md


def test_markdown_of_empty_insights_is_title_only():
    md = insights_to_markdown(EpisodeInsights(), "vide")
    assert md.strip() == "# Fiche d'apprentissage — vide"
