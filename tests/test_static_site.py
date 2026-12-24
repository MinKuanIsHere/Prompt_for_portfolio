"""靜態版的資料、頁面與 JS 引擎必須與 Python 一致。"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from app.texts import LANGUAGES, TEXTS
from tools import export_data, export_expected

ROOT = Path(__file__).resolve().parent.parent


def test_data_json_matches_python_modules():
    assert export_data.DATA_PATH.read_text(encoding="utf-8") == export_data.render(), (
        "static/data.json 與 app/ 不一致，請執行 python -m tools.export_data"
    )


def test_index_boot_texts_match_python_modules():
    html = export_data.INDEX_PATH.read_text(encoding="utf-8")
    assert html == export_data.render_index(html), (
        "index.html 的 boot 區塊與 app/ 不一致，請執行 python -m tools.export_data"
    )


def test_index_static_text_is_the_default_language():
    """JS 執行前就看得到的文字是手寫在 HTML 裡的，要與英文文案相同。"""
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    boot = TEXTS["en"]["boot"]
    assert '<html lang="en">' in html
    assert f"<title>{boot['title']}</title>" in html
    assert f'<h1 data-text="title">{boot["title"]}</h1>' in html
    assert f'<p data-text="tagline">{boot["tagline"]}</p>' in html
    noscript = html.split("<noscript>")[1].split("</noscript>")[0]
    assert all(texts["boot"]["noscript"] in noscript for texts in TEXTS.values())


def test_index_only_refers_to_existing_texts():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    keys = set(re.findall(r'data-(?:text|label)="(\w+)"', html))
    assert "illustrative" in keys
    for texts in TEXTS.values():
        assert not texts["boot"].keys() & texts["ui"].keys()
        assert keys <= texts["boot"].keys() | texts["ui"].keys()


@pytest.mark.parametrize("name", ["app.js", "api.js", "engine.js", "lang.js"])
def test_scripts_contain_no_chinese_text_outside_comments(name):
    source = (ROOT / "static" / name).read_text(encoding="utf-8")
    code = re.sub(r"/\*.*?\*/|(?<!:)//[^\n]*", "", source, flags=re.S)
    lines = [line.strip() for line in code.splitlines() if re.search(r"[\u4e00-\u9fff]", line)]
    # 規則資料有誤才會發生的內部錯誤，一般輸入不會看到。
    internal = "分數 ${score} 不在任何風險等級的區間內"
    assert [line for line in lines if internal not in line] == []


def test_expected_results_match_python_modules():
    committed = json.loads(export_expected.EXPECTED_PATH.read_text(encoding="utf-8"))
    assert committed == export_expected.build_expected(), (
        "tests/engine_expected.json 與 app/ 不一致，請執行 python -m tools.export_expected"
    )


def test_expected_results_cover_every_combination_in_every_language():
    languages = json.loads(export_expected.EXPECTED_PATH.read_text(encoding="utf-8"))["languages"]
    assert list(languages) == list(LANGUAGES)
    records = 5**7 * len(export_expected.AMOUNTS)
    for expected in languages.values():
        digests = expected["digests"]
        assert digests["overall"]["records"] == records
        for group, size in (("by_risk_level", 5), ("by_triggers", 8)):
            assert len(digests[group]) == size
            assert sum(d["records"] for d in digests[group].values()) == records


@pytest.mark.skipif(shutil.which("node") is None, reason="需要 Node.js 才能執行 JS 引擎")
def test_js_engine_matches_expected_results():
    # 用德文 locale 執行（千分位是句點），順便證明輸出不受執行環境的語言影響。
    result = subprocess.run(
        ["node", "tools/verify_engine.mjs"],
        cwd=ROOT,
        env=os.environ | {"LC_ALL": "de_DE.UTF-8"},
        capture_output=True,
        encoding="utf-8",
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("name", ["app.js", "engine.js"])
def test_number_format_does_not_depend_on_browser_locale(name):
    source = (ROOT / "static" / name).read_text(encoding="utf-8")
    assert re.findall(r"NumberFormat\((.*?)\)", source) == ['"zh-TW"']
    assert "toLocaleString" not in source


def test_index_uses_only_existing_relative_files():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    urls = [u for u in re.findall(r'(?:src|href)="([^"]+)"', html) if not u.startswith("data:")]
    assert urls
    for url in urls:
        assert not url.startswith("/") and "://" not in url
        assert (ROOT / url).is_file()
