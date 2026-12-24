import pytest

from app.advice import build_advice, polish
from app.allocation import STOCKS, allocate
from app.overrides import apply_caps
from app.scoring import risk_level
from app.texts import TEXTS

LEVEL = risk_level(20)
ALLOCATION = allocate(LEVEL.id)
LANGS = list(TEXTS)


def test_polish_returns_text_unchanged():
    assert polish("原文\n\n第二段") == "原文\n\n第二段"


def test_polisher_output_is_used():
    assert build_advice(LEVEL, 20, ALLOCATION, {}, polisher=lambda text: "潤飾後") == "潤飾後"


def _fail(text):
    raise TimeoutError


@pytest.mark.parametrize("lang, name", [("en", "Moderate"), ("zh-TW", "穩健型")])
@pytest.mark.parametrize("polisher", [_fail, lambda text: " ", lambda text: None])
def test_falls_back_to_rule_based_text(polisher, lang, name):
    text = build_advice(LEVEL, 20, ALLOCATION, {}, lang, polisher)
    assert text == build_advice(LEVEL, 20, ALLOCATION, {}, lang)
    assert name in text


@pytest.mark.parametrize(
    "lang, limited, no_stocks, bonds_can_lose",
    [
        ("en", 'limited your risk level to "{}"', "no allocation to stocks", "bonds can still lose money"),
        ("zh-TW", "限制在「{}」", "不配置股票", "債券仍可能虧損"),
    ],
    ids=LANGS,
)
@pytest.mark.parametrize("question_id", ["loss_tolerance", "horizon"])
def test_notes_on_capped_answers_match_the_allocation_they_lead_to(
    question_id, lang, limited, no_stocks, bonds_can_lose
):
    note = TEXTS[lang]["notes"][f"{question_id}=a"]
    level = apply_caps(risk_level(31), {question_id: "a"}).level
    stocks = next(r for r in allocate(level.id) if r.asset == STOCKS)
    assert limited.format(TEXTS[lang]["risk_levels"][level.id]["name"]) in note
    assert no_stocks in note
    assert stocks.max_percent == 0
    assert bonds_can_lose in note


@pytest.mark.parametrize(
    "lang, general, description",
    [
        (
            "en", "general description of \"Conservative\" and may not match every one of your answers: ",
            "This means you are not willing to accept any investment risk",
        ),
        ("zh-TW", "通用說明，不一定符合您的每項回答：", "代表您不願意接受任何投資風險"),
    ],
    ids=LANGS,
)
def test_level_description_is_not_presented_as_the_users_own_view_after_a_cap(
    lang, general, description
):
    conservative = risk_level(7)
    allocation = allocate(conservative.id)
    capped = build_advice(conservative, 31, allocation, {"horizon": "a"}, lang)
    uncapped = build_advice(conservative, 7, allocation, {}, lang)
    assert general + description in capped
    assert general not in uncapped
    assert description in uncapped


@pytest.mark.parametrize("lang", LANGS)
def test_notes_appear_only_for_matching_answers(lang):
    note = TEXTS[lang]["notes"]["loss_tolerance=a"]
    assert note in build_advice(LEVEL, 20, ALLOCATION, {"loss_tolerance": "a"}, lang)
    assert note not in build_advice(LEVEL, 20, ALLOCATION, {"loss_tolerance": "b"}, lang)
