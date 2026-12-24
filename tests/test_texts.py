"""多語系文案：各語言沒有缺漏或未翻譯的字串，並與對應的 README 一致。"""

import json
import re
import subprocess
from pathlib import Path
from shutil import which

import pytest

from app.overrides import CAP_RULES
from app.questionnaire import AMOUNT_OPTIONS, QUESTIONS
from app.scoring import RISK_LEVELS
from app.texts import DEFAULT_LANG, LANGUAGES, TEXTS, resolve_lang

ROOT = Path(__file__).resolve().parent.parent
READMES = {"en": "README.md", "zh-TW": "README.zh-TW.md"}
LANGS = list(LANGUAGES)

# 中文字與全形標點；英文文案不該出現任何一個。
CJK = re.compile(r"[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]")
PLACEHOLDER = re.compile(r"\{(\w+)\}")
# 中文文案裡允許出現的英文字。
LATIN_IN_CHINESE = {"JavaScript", "AI"}
# 只有代入位置與符號、本來就沒有文字可翻的中文字串。
NO_WORDS_IN_CHINESE = {"advice.item"}


def flatten(node: object, path: str = "") -> dict[str, str]:
    if isinstance(node, dict):
        return {k: v for key, child in node.items() for k, v in flatten(child, f"{path}.{key}").items()}
    assert isinstance(node, str), f"{path} 不是字串"
    return {path.removeprefix("."): node}


@pytest.fixture(scope="module")
def texts() -> dict[str, dict]:
    """實際提供給網頁的文案，而不是 Python 模組。"""
    return json.loads((ROOT / "static" / "data.json").read_text(encoding="utf-8"))["texts"]


@pytest.fixture(scope="module")
def flat(texts) -> dict[str, dict[str, str]]:
    return {lang: flatten(tree) for lang, tree in texts.items()}


def test_every_language_has_texts(texts):
    assert list(texts) == LANGS == list(READMES)
    assert DEFAULT_LANG == "en"


def test_languages_have_identical_keys(flat):
    for lang in LANGS:
        assert flat[lang].keys() == flat[DEFAULT_LANG].keys(), lang


def test_no_text_is_empty(flat):
    assert [(lang, k) for lang in LANGS for k, v in flat[lang].items() if not v.strip()] == []


def test_placeholders_are_the_same_in_every_language(flat):
    def names(text):
        assert "{" not in PLACEHOLDER.sub("", text) and "}" not in PLACEHOLDER.sub("", text), text
        return set(PLACEHOLDER.findall(text))

    for key, text in flat["en"].items():
        assert names(text) == names(flat["zh-TW"][key]), key


def test_english_has_no_chinese_left(flat):
    assert {k: v for k, v in flat["en"].items() if CJK.search(v)} == {}


def test_chinese_has_no_untranslated_english(flat):
    words = {
        k: set(re.findall(r"[A-Za-z]+", PLACEHOLDER.sub("", v))) - LATIN_IN_CHINESE
        for k, v in flat["zh-TW"].items()
    }
    assert {k: w for k, w in words.items() if w} == {}
    without_chinese = {k for k, v in flat["zh-TW"].items() if not CJK.search(v)}
    assert without_chinese == NO_WORDS_IN_CHINESE


@pytest.mark.parametrize("lang", LANGS)
def test_texts_cover_exactly_the_ids_used_by_the_rules(lang):
    texts = TEXTS[lang]
    assert {q: list(t["options"]) for q, t in texts["questions"].items()} == {
        q.id: [o.id for o in q.options] for q in QUESTIONS
    }
    assert list(texts["risk_levels"]) == [level.id for level in RISK_LEVELS]
    assert list(texts["amount_question"]["options"]) == [str(a or "none") for a in AMOUNT_OPTIONS]
    options = {f"{q.id}={o.id}" for q in QUESTIONS for o in q.options}
    assert texts["notes"].keys() <= options


@pytest.mark.parametrize("lang", LANGS)
def test_names_that_must_be_distinguishable_are_unique(lang):
    names = [level["name"] for level in TEXTS[lang]["risk_levels"].values()]
    assert len(set(names)) == len(names)
    for question in TEXTS[lang]["questions"].values():
        assert len(set(question["options"].values())) == 5


@pytest.mark.parametrize("lang", LANGS)
def test_readme_risk_table_matches_data_json(lang, texts):
    readme = (ROOT / READMES[lang]).read_text(encoding="utf-8")
    rows = re.findall(r"^\| *(\S.*?)\s*\| *(\d+) *[-–] *(\d+) *\| *(.*?) *\|$", readme, re.M)
    data = json.loads((ROOT / "static" / "data.json").read_text(encoding="utf-8"))
    levels = texts[lang]["risk_levels"]
    assert rows == [
        (
            levels[level["id"]]["name"],
            str(level["min_score"]),
            str(level["max_score"]),
            levels[level["id"]]["description"],
        )
        for level in data["risk_levels"]
    ]


@pytest.mark.parametrize("lang", LANGS)
def test_readme_quotes_the_same_disclaimer_and_cap_rules(lang, texts):
    readme = (ROOT / READMES[lang]).read_text(encoding="utf-8")
    assert texts[lang]["disclaimer"] in readme
    for rule in CAP_RULES:
        question = texts[lang]["questions"][rule.question_id]
        level = texts[lang]["risk_levels"][rule.max_level_id]["name"]
        cells = (
            f"| {question['text']}", f"(`{rule.question_id}`)",
            f"| {question['options'][rule.option_id]}", f"(`{rule.option_id}`)", f"| {level} |",
        )
        row = next(r for r in readme.splitlines() if f"`{rule.question_id}`" in r and r[0] == "|")
        for cell in cells:
            assert cell in row.replace("（", "(").replace("）", ")"), cell


def test_readmes_link_to_each_other():
    english, chinese = ((ROOT / READMES[lang]).read_text(encoding="utf-8") for lang in LANGS)
    assert "[繁體中文](README.zh-TW.md)" in english[:200]
    assert "[English](README.md)" in chinese[:200]


@pytest.mark.parametrize("lang", LANGS)
def test_readme_screenshots_exist_and_are_in_its_language(lang):
    """該語言的截圖三張；另有一個表格並陳同一個畫面的兩種語言，是唯一可以放其他語言圖片的地方。"""
    lines = (ROOT / READMES[lang]).read_text(encoding="utf-8").splitlines()
    in_table, outside = (
        re.findall(r"!\[[^\]]+\]\((.*?)\)", "\n".join(line for line in lines if line.startswith("|") is table))
        for table in (True, False)
    )
    assert len(outside) == 3
    for path in outside:
        assert path.startswith(f"assets/screenshots/{lang}/")
        assert (ROOT / path).is_file()

    assert len(in_table) == 2
    name = Path(in_table[0]).name
    assert in_table == [f"assets/screenshots/{column}/{name}" for column in ("en", "zh-TW")]
    for path in in_table:
        assert (ROOT / path).is_file()


@pytest.mark.parametrize(
    "value, expected",
    [
        ("en", "en"), ("zh-TW", "zh-TW"), ("zh-tw", "zh-TW"), ("EN", "en"),
        ("xx", "en"), ("", "en"), (None, "en"), ("zh", "en"), ("__proto__", "en"),
    ],
)
def test_resolve_lang(value, expected):
    assert resolve_lang(value) == expected


@pytest.mark.skipif(which("node") is None, reason="需要 Node.js 才能執行 JS")
def test_page_language_priority():
    """網址參數 > 上次的選擇 > 英文；參數無法辨識時直接用英文，不看上次的選擇。"""
    cases = {
        (None, None): "en",
        (None, "zh-TW"): "zh-TW",
        ("en", "zh-TW"): "en",
        ("zh-TW", "en"): "zh-TW",
        ("zh-tw", None): "zh-TW",
        ("xx", None): "en",
        ("xx", "zh-TW"): "en",
        ("", "zh-TW"): "en",
        (None, "xx"): "en",
        ("constructor", None): "en",
    }
    script = (
        'import { chooseLang } from "./static/lang.js";'
        "const { cases, codes, fallback } = JSON.parse(process.argv[1]);"
        "console.log(JSON.stringify(cases.map(([param, stored]) =>"
        " chooseLang({ param, stored, codes, fallback }))));"
    )
    argument = json.dumps({"cases": list(cases), "codes": LANGS, "fallback": DEFAULT_LANG})
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script, argument],
        cwd=ROOT, capture_output=True, encoding="utf-8", check=True,
    )
    assert dict(zip(cases, json.loads(result.stdout), strict=True)) == cases
