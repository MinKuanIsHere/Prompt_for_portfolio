# Prompt_for_portfolio
Using Large Language Model, MASK Language Model, BERT, FLAN-T5.

## Application
Suppose the user enters "I am a 70-year-old man with a sum of 1 million, how should I invest?", and I have a prompt system for investment suggestions, which will adjust it to the best value based on the user's input. Prompt suitable for chatgpt, so that chatgpt can generate appropriate replies.

## The used two LLMs description of paper
1. Jacob Devlin, Ming-Wei Chang, Kenton Lee, Kristina Toutanova. (2018). Bert: Pre-training of deep bidirectional transformers for language understanding. arXiv preprint arXiv:1810.04805. https://doi.org/10.48550/arXiv.1810.04805
   
2. Hyung Won Chung, Le Hou, Shayne Longpre, Barret Zoph, Yi Tay, William Fedus, Yunxuan Li, Xuezhi Wang, Mostafa Dehghani, Siddhartha Brahma, Albert Webson, Shixiang Shane Gu, Zhuyun Dai, Mirac Suzgun, Xinyun Chen, Aakanksha Chowdhery, Alex Castro-Ros, Marie Pellat, Kevin Robinson, Dasha Valter, Sharan Narang, Gaurav Mishra, Adams Yu, Vincent Zhao, Yanping Huang, Andrew Dai, Hongkun Yu, Slav Petrov, Ed H. Chi, Jeff Dean, Jacob Devlin, Adam Roberts, Denny Zhou, Quoc V. Le, Jason Wei. (2022). Scaling instruction-finetuned language models. arXiv preprint arXiv:2210.11416. https://doi.org/10.48550/arXiv.2210.11416

## Used two LLMs from hugging face
1. https://huggingface.co/bert-base-uncased
2. https://huggingface.co/google/flan-t5-xxl

## Often used to estimate investors’ risk-return levels
| 風險屬性	 | 風險水平 | 投資取向 |
| -------- | -------- | -------- |
| 保守型 | 7 - 10     | 代表您不願意接受任何投資風險, 您適合的金融產品偏向報酬來自利息收入的產品，縱使利率水準未必跟得上通貨膨脹的幅度。|
| 安穩型	 | 11 –15 | 代表您可以接受低投資風險,希望預期報酬率可以優於中期存款利率,以期投資本金不因通貨膨脹而貶值。 |
| 穩健型	 | 16 –22 | 代表您可以接受中等的投資風險,希望預期報酬率可以優於長期存款利率;以期投資本金不因通貨膨脹而貶值,您可以接受高一點程度的波動。 |
| 成長型	 | 23 –30 | 代表您可以接受高度的投資風險,短、中及長期的波動性均高,希望預期報酬率可以大幅超過通貨膨脹率且適合具波動性的投資品;了解風險及報酬是相對應的，您適合投資的產品是具高報酬且高風險的。 |
| 積極型	 | 31 –35 | 代表您可以接受非常高度的投資風險,短、中及長期的波動性均高,也希望預期報酬極度豐厚,您適合波動性極大的投資產品;預期波動性極高，你可以接受極大的資本損失。 |

## Web MVP（Milestone 1）
填完問卷後，由規則引擎計算風險分數，並顯示風險等級、資產配置區間與白話建議。可完全離線執行，不呼叫任何外部 API。

> **免責聲明**：本工具為教學與作品集用途的示意工具，不構成投資建議，也不保證任何報酬。投資有風險，做決定前請自行評估或諮詢合格的專業人員。

### 安裝
已在 Python 3.14 上測試。

```sh
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 啟動
```sh
uvicorn app.main:app
```
開啟 http://127.0.0.1:8000 ，按 `Ctrl+C` 結束。

### 測試
```sh
pytest
```

### 目錄結構
```
app/
  main.py            FastAPI app 與路由
  models.py          request / response schema
  questionnaire.py   題庫：題目、選項、配分
  scoring.py         答案 -> 總分 -> 風險等級（純函式）
  overrides.py       否決條件：替風險等級設上限（純函式）
  allocation.py      風險等級 -> 資產配置區間（純函式）
  advice.py          建議文字、免責聲明、LLM 潤飾接口 polish()
static/              對話式介面（原生 HTML / CSS / JS）
  app.js             對話流程與畫面
  api.js             資料層：loadQuestionnaire()、assess()，UI 只透過這兩個函式取得資料
tests/               pytest 測試
env.example          環境變數範例（Milestone 1 不需要設定）
```
舊版 tkinter demo 仍保留在 `main.py` / `prompt.py`，僅供參考。

### API
| Endpoint | 說明 |
| -------- | -------- |
| `GET /api/questionnaire` | 題目與選項 |
| `POST /api/assess` | 請求為 `{"answers": {題目 id: 選項 id}, "amount": 金額}`；每題必答，`amount` 選填，只用來換算金額，不影響評分。不合法的輸入回 4xx 與 `detail` 訊息 |

`POST /api/assess` 回傳：

| 欄位 | 說明 | 未降級時 |
| -------- | -------- | -------- |
| `score` | 原始總分，不受否決條件影響 | 同左 |
| `score_level` | 只依總分算出的原始等級 | 同左 |
| `risk_level` | 實際採用的等級；`allocation` 與 `advice` 都依此產生 | 與 `score_level` 相同 |
| `cap_reasons` | 降級時，所有觸發否決條件的回答，每項有 `question_id`、`question`、`option_id`、`answer`、`max_level`（這項單獨的上限等級）、`decisive`（這項的上限是否就是最終採用的等級，可能不只一項為 `true`） | `[]` |
| `cap_notice` | 可直接顯示的降級說明，多項觸發時含換行 | `null` |
| `allocation` | 各類資產的比例區間；有填 `amount` 時附金額，否則金額為 `null` | 同左 |
| `advice`、`disclaimer` | 建議文字、免責聲明 | 同左 |

### 否決條件（風險等級上限）
有些回答不能被其他題的高分抵銷。符合以下條件時，不論總分多高，風險等級都有上限：

| 題目 | 觸發的回答 | 最高等級 | 股票比例 | 理由 |
| -------- | -------- | -------- | -------- | -------- |
| 一年內，您最多能接受這筆資金虧損多少？（`loss_tolerance`） | 完全不能接受虧損（`a`） | 保守型 | 0% | 使用者明示的絕對底線 |
| 如果投資在短期內下跌 20%，您最可能怎麼做？（`drop_reaction`） | 全部賣出（`a`） | 安穩型 | 10%–20% | 行為傾向 |
| 這筆資金預計多久之後才會動用？（`horizon`） | 未滿 1 年（`a`） | 保守型 | 0% | 資金期限是硬條件，不是風險偏好 |

**上限為什麼不同**：「完全不能接受虧損」是絕對底線，只要配置股票就與它矛盾；「未滿 1 年」是資金期限的硬條件，短期內要用的錢不適合放在股票。所以這兩條都降到股票 0% 的保守型。「全部賣出」描述的是下跌時的行為傾向，不代表完全不能接受虧損，降到股票 0% 過嚴，所以只降到安穩型。

**「最多 5%」虧損不是否決條件，這是刻意的設計選擇，不是遺漏**：它是偏好光譜上的一點，由評分反映即可，不再加一層否決。因此虧損承受度答「最多 5%」、其他題都選最高分的人，總分 32 分，仍是積極型（股票 80%–95%）。

套用方式：

- 同時符合多條時，採用最低的上限；降級說明會列出所有符合的條件、各自的上限，以及最終採用的是哪一條。
- 這是上限，不是指定值，不會調高等級。原等級已在上限以內時不算降級，`cap_reasons` 為 `[]`。
- 總分不會更動，結果頁會說明降級原因。

要增減否決條件，修改 `app/overrides.py` 的 `CAP_RULES`，每條規則為「題目 id、選項 id、最高等級 id」。

### 示意值說明
**示意用途、非實務建議。** 題目配分與資產配置比例都是示意值（illustrative），沒有研究或回測依據。上方的風險屬性表只提供風險等級、分數區間與描述，以下內容是另外擬定的：

1. **題目與配分**（`app/questionnaire.py`）：總分 7–35 分恰好等於 7 題、每題 1–5 分，因此設計了年齡、投資經驗、動用時間、資金占比、期望報酬、虧損承受度、下跌反應共 7 題。題目文字、選項切點與配分會直接影響使用者落在哪個等級。
2. **資產配置比例**（`app/allocation.py`）：依各等級的描述擬定。

