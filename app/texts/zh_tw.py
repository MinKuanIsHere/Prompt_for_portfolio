"""繁體中文文案。風險等級的名稱與描述必須與 README.zh-TW.md 的風險屬性表逐字相同。"""

TEXTS = {
    "boot": {
        "title": "投資風險屬性評估",
        "tagline": "教學與作品集用途的示意工具，不構成投資建議，不保證任何報酬。",
        "noscript": "本頁需要啟用 JavaScript 才能使用。",
        "language": "語言",
        "log": "對話內容",
        "dock": "回答區",
        "assistant": "助理：",
        "load_failed": "載入失敗",
        "retry": "再試一次",
        "data_unreachable": "無法載入問卷資料，請檢查網路連線後再試一次。",
        "backend_unreachable": "無法連線到伺服器，請確認伺服器已啟動後再試一次。",
        "server_error": "伺服器發生錯誤（{status}），請稍後再試。",
    },
    "ui": {
        "you": "您：",
        "back": "回上一題",
        "restart": "重新來一次",
        "assess_failed": "計算失敗",
        "intro": (
            "您好，我是風險屬性評估的問卷助理。我依照固定規則計分，不是 AI 對話，請直接點選下方的選項回答。\n"
            "共 {count} 題，選錯了可以按「回上一題」。"
        ),
        "progress": "第 {position} 題，共 {count} 題",
        "last_step": "最後一步",
        "level": "您的風險等級：{level}",
        "score": "總分 {score} 分（{level}為 {min}–{max} 分）",
        "capped": "等級已調降：{score_level} → {level}",
        "allocation": "資產配置區間",
        "illustrative": (
            "示意用途、非實務建議：題目配分與資產配置比例皆為示意值，沒有研究或回測依據。"
            "風險等級的名稱、分數區間與描述為 AI 生成，不取自任何金融機構的問卷。"
        ),
        "asset": "資產",
        "share": "比例",
        "amount": "金額（元）",
        "disclaimer": "免責聲明",
    },
    "questions": {
        "age": {
            "text": "您的年齡是？",
            "options": {
                "a": "65 歲以上",
                "b": "55–64 歲",
                "c": "45–54 歲",
                "d": "35–44 歲",
                "e": "未滿 35 歲",
            },
        },
        "experience": {
            "text": "您有多少年的投資經驗（股票、基金、債券等）？",
            "options": {
                "a": "沒有經驗",
                "b": "未滿 1 年",
                "c": "1 年以上，未滿 3 年",
                "d": "3 年以上，未滿 10 年",
                "e": "10 年以上",
            },
        },
        "horizon": {
            "text": "這筆資金預計多久之後才會動用？",
            "options": {
                "a": "未滿 1 年",
                "b": "1 年以上，未滿 3 年",
                "c": "3 年以上，未滿 5 年",
                "d": "5 年以上，未滿 10 年",
                "e": "10 年以上",
            },
        },
        "asset_share": {
            "text": "這筆資金約占您可動用資產（存款與投資）的多少？",
            "options": {
                "a": "超過 80%",
                "b": "超過 60%，至 80%",
                "c": "超過 40%，至 60%",
                "d": "超過 20%，至 40%",
                "e": "20% 以下",
            },
        },
        "goal": {
            "text": "您對這筆投資的主要期望是？",
            "options": {
                "a": "保住本金，有利息收入就好",
                "b": "報酬略優於中期存款利率",
                "c": "報酬優於長期存款利率，並能抵抗通膨",
                "d": "報酬大幅超過通膨率",
                "e": "追求極高報酬",
            },
        },
        "loss_tolerance": {
            "text": "一年內，您最多能接受這筆資金虧損多少？",
            "options": {
                "a": "完全不能接受虧損",
                "b": "最多 5%",
                "c": "最多 15%",
                "d": "最多 30%",
                "e": "超過 30% 也能接受",
            },
        },
        "drop_reaction": {
            "text": "如果投資在短期內下跌 20%，您最可能怎麼做？",
            "options": {
                "a": "全部賣出",
                "b": "賣出大部分",
                "c": "賣出一小部分",
                "d": "不動作，繼續持有",
                "e": "加碼買進",
            },
        },
    },
    "amount_question": {
        "text": "要順便把配置比例換算成金額嗎？（選填，不影響評分）",
        "options": {
            "none": "不用，看比例就好",
            "100000": "10 萬元",
            "500000": "50 萬元",
            "1000000": "100 萬元",
            "5000000": "500 萬元",
            "10000000": "1,000 萬元",
        },
    },
    "risk_levels": {
        "conservative": {
            "name": "保守型",
            "description": "代表您不願意接受任何投資風險, 您適合的金融產品偏向報酬來自利息收入的產品，縱使利率水準未必跟得上通貨膨脹的幅度。",
        },
        "stable": {
            "name": "安穩型",
            "description": "代表您可以接受低投資風險,希望預期報酬率可以優於中期存款利率,以期投資本金不因通貨膨脹而貶值。",
        },
        "moderate": {
            "name": "穩健型",
            "description": "代表您可以接受中等的投資風險,希望預期報酬率可以優於長期存款利率;以期投資本金不因通貨膨脹而貶值,您可以接受高一點程度的波動。",
        },
        "growth": {
            "name": "成長型",
            "description": "代表您可以接受高度的投資風險,短、中及長期的波動性均高,希望預期報酬率可以大幅超過通貨膨脹率且適合具波動性的投資品;了解風險及報酬是相對應的，您適合投資的產品是具高報酬且高風險的。",
        },
        "aggressive": {
            "name": "積極型",
            "description": "代表您可以接受非常高度的投資風險,短、中及長期的波動性均高,也希望預期報酬極度豐厚,您適合波動性極大的投資產品;預期波動性極高，你可以接受極大的資本損失。",
        },
    },
    "assets": {
        "cash": "現金與定存",
        "bonds": "投資等級債券",
        "stocks": "股票與股票型基金",
    },
    "cap_notice": {
        "single": (
            "您的總分是 {score} 分（{score_level}），但您在「{question}」回答「{answer}」，"
            "這項回答的等級上限是「{max_level}」，因此我們將您的風險屬性調整為「{level}」。"
        ),
        "multiple": "您的總分是 {score} 分（{score_level}），但您有 {count} 項回答各自設有等級上限：",
        "item": "・「{question}」回答「{answer}」：最高「{max_level}」",
        "item_applied": "・「{question}」回答「{answer}」：最高「{max_level}」（採用）",
        "caps_differ": (
            "上限不同時採用最低的一個。最低的上限來自{answers}，"
            "因此我們將您的風險屬性調整為「{level}」。"
        ),
        "caps_equal": "這些回答的上限都是「{level}」，因此我們將您的風險屬性調整為「{level}」。",
        "quoted_answer": "「{answer}」",
        "answer_separator": "與",
    },
    "advice": {
        "summary": "您的總分是 {score} 分，屬於「{level}」。{description}",
        # 等級說明寫的是「您願意／可以接受…」，降級的人未必如此，所以標明是通用說明。
        "summary_capped": (
            "您的總分是 {score} 分，原屬「{score_level}」，依您的回答調整為「{level}」。"
            "以下是「{level}」的通用說明，不一定符合您的每項回答：{description}"
        ),
        "allocation": "可以參考的配置方向：{items}。",
        "item_separator": "；",
        "item_none": "{asset}不配置",
        "item": "{asset} {min}%–{max}%",
        "item_amount": "{asset} {min}%–{max}%（約 {min_amount}–{max_amount} 元）",
    },
    # 特定回答要額外提醒的事項，key 是「題目 id=選項 id」。
    "notes": {
        "experience=a": "您還沒有投資經驗，建議先了解各類資產的特性，再從小額開始。",
        "horizon=a": "這筆資金一年內就要動用，系統已依這個期限將風險等級限制在「保守型」，不配置股票；但債券仍可能虧損，確定要用到的金額應優先放在現金與定存。",
        "asset_share=a": "這筆資金占您可動用資產的八成以上，請先保留足夠的緊急預備金。",
        "loss_tolerance=a": "您表示完全不能接受虧損，系統已依這個底線將風險等級限制在「保守型」，不配置股票；但債券仍可能虧損，配置前請先確認能否接受。",
    },
    "errors": {
        "missing": "尚未作答：{questions}",
        "question_separator": "、",
        "unknown_questions": "未知的題目：{ids}",
        "unknown_option": "「{question}」沒有 {answer} 這個選項",
        "invalid_request": "請求格式不正確：{problems}",
        "problem_separator": "；",
    },
    "disclaimer": (
        "本工具為教學與作品集用途的示意工具，不構成投資建議，也不保證任何報酬。"
        "投資有風險，做決定前請自行評估或諮詢合格的專業人員。"
    ),
}
