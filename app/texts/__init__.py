"""介面與建議文字的所有語言版本（純資料）。

這裡是文案的唯一來源：Python 直接取用，JS 則透過 tools/export_data.py 匯出的 static/data.json 取用。
修改文案後要重新產生資料，步驟見 README「JS 與 Python 的一致性比對」。

每個語言一個檔案，結構必須完全相同，tests/test_texts.py 會檢查缺漏與未翻譯的字串。
字串裡的 {name} 是代入的位置，Python 用 str.format、engine.js 用 fill()，所以只能用單純的 {名稱}。
boot 是 data.json 載入前就需要的文字，匯出時會另外寫進 index.html。
"""

from app.texts import en, zh_tw

DEFAULT_LANG = "en"
LANGUAGES = {"en": "English", "zh-TW": "繁體中文"}
TEXTS: dict[str, dict] = {"en": en.TEXTS, "zh-TW": zh_tw.TEXTS}


def resolve_lang(value: str | None) -> str:
    """不分大小寫比對語言代碼；沒有指定或無法辨識時用預設語言。"""
    codes = {code.lower(): code for code in LANGUAGES}
    return codes.get((value or "").lower(), DEFAULT_LANG)
