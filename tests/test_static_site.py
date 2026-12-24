"""靜態版的資料與 JS 引擎必須與 Python 一致。"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tools import export_data, export_expected

ROOT = Path(__file__).resolve().parent.parent


def test_data_json_matches_python_modules():
    assert export_data.DATA_PATH.read_text(encoding="utf-8") == export_data.render(), (
        "static/data.json 與 app/ 不一致，請執行 python -m tools.export_data"
    )


def test_expected_results_match_python_modules():
    committed = json.loads(export_expected.EXPECTED_PATH.read_text(encoding="utf-8"))
    assert committed == export_expected.build_expected(), (
        "tests/engine_expected.json 與 app/ 不一致，請執行 python -m tools.export_expected"
    )


def test_expected_results_cover_every_combination():
    digests = json.loads(export_expected.EXPECTED_PATH.read_text(encoding="utf-8"))["digests"]
    records = 5**7 * len(export_expected.AMOUNTS)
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
