# Prompt_for_portfolio

[English](README.md)

**線上 demo：https://minkuanishere.github.io/Prompt_for_portfolio/?lang=zh-TW** （[開啟英文版](https://minkuanishere.github.io/Prompt_for_portfolio/?lang=en)）

不需要安裝任何東西：打開連結就能填寫風險問卷。這是純靜態頁面，所有計算都在你的瀏覽器裡完成。

## 專案的演進
**最初構想（2023）。** 第一版是 tkinter 桌面程式。它接收使用者的一句話，例如「I have $1 million.」，再用兩個語言模型擴寫成投資人輪廓：BERT 填入固定句子裡的 `[MASK]`，例如「My age is [MASK] years old.」；FLAN-T5 則生成一段輪廓描述。結果是一段可以貼給 ChatGPT 的 prompt。這個版本已從主線移除，仍可在 git 歷史中查看；最後一個包含它的 commit 是 [`c1ec320`](https://github.com/MinKuanIsHere/Prompt_for_portfolio/tree/c1ec320d02fe29424c07a6a6ec9b178425a61339)。

**為什麼改變。** 那個設計讓模型猜測使用者的年齡、投資經驗、投資金額等資訊，再把猜測當成使用者的事實寫進 prompt。該 commit 的 `huggingface.ipynb` 就保存了一個例子：使用者輸入「I have $1 million.」（100 萬），BERT 緊接著填出的句子卻是「I have $ 100 thousand to invest.」（10 萬），只有使用者所說金額的十分之一。模型產生的是讀起來合理的文字，無從得知使用者沒有提供的事實。根據這種 prompt 得到的建議，前提可能是使用者沒說過的，甚至與使用者說過的互相矛盾。改寫 prompt 的措辭解決不了這個問題，所以放棄了這個方向。

**現在的做法。** 這些資訊改由使用者透過問卷明確回答，再由規則引擎計分與分級。同樣的回答一定得到同樣的結果，規則也可以測試。另有三條否決條件：當使用者的回答牴觸其總分時，把風險等級往下封頂，並向使用者說明原因。可重現不等於經過驗證：題目配分與資產配置比例仍是示意值，見下方的「示意值說明」。

**LLM 的位置。** `app/advice.py` 的 `polish()` 保留為串接 LLM 潤飾建議文字的接口，預設不啟用，目前原樣回傳文字。線上 demo 是只用規則的靜態頁面。要接 LLM 的人需自行 clone repo、實作呼叫、設定環境變數，並在自己的電腦上執行，見下方的「在本機使用 LLM」。

### 最初構想的參考資料
以下論文與模型是 2023 年最初構想的參考資料，保留作為紀錄。**現在的程式沒有使用這兩個模型**，這兩篇論文也不是目前問卷、配分或風險等級的依據。

論文：

1. Jacob Devlin, Ming-Wei Chang, Kenton Lee, Kristina Toutanova. (2018). Bert: Pre-training of deep bidirectional transformers for language understanding. arXiv preprint arXiv:1810.04805. https://doi.org/10.48550/arXiv.1810.04805
   
2. Hyung Won Chung, Le Hou, Shayne Longpre, Barret Zoph, Yi Tay, William Fedus, Yunxuan Li, Xuezhi Wang, Mostafa Dehghani, Siddhartha Brahma, Albert Webson, Shixiang Shane Gu, Zhuyun Dai, Mirac Suzgun, Xinyun Chen, Aakanksha Chowdhery, Alex Castro-Ros, Marie Pellat, Kevin Robinson, Dasha Valter, Sharan Narang, Gaurav Mishra, Adams Yu, Vincent Zhao, Yanping Huang, Andrew Dai, Hongkun Yu, Slav Petrov, Ed H. Chi, Jeff Dean, Jacob Devlin, Adam Roberts, Denny Zhou, Quoc V. Le, Jason Wei. (2022). Scaling instruction-finetuned language models. arXiv preprint arXiv:2210.11416. https://doi.org/10.48550/arXiv.2210.11416

Hugging Face 上的模型：

1. https://huggingface.co/bert-base-uncased
2. https://huggingface.co/google/flan-t5-xxl

## 風險屬性表
**這張表（風險等級名稱、分數區間、各等級描述）為 AI 生成，不取自任何金融機構的問卷，僅供示意。**

| 風險屬性	 | 風險水平 | 投資取向 |
| -------- | -------- | -------- |
| 保守型 | 7 - 10     | 代表您不願意接受任何投資風險, 您適合的金融產品偏向報酬來自利息收入的產品，縱使利率水準未必跟得上通貨膨脹的幅度。|
| 安穩型	 | 11 –15 | 代表您可以接受低投資風險,希望預期報酬率可以優於中期存款利率,以期投資本金不因通貨膨脹而貶值。 |
| 穩健型	 | 16 –22 | 代表您可以接受中等的投資風險,希望預期報酬率可以優於長期存款利率;以期投資本金不因通貨膨脹而貶值,您可以接受高一點程度的波動。 |
| 成長型	 | 23 –30 | 代表您可以接受高度的投資風險,短、中及長期的波動性均高,希望預期報酬率可以大幅超過通貨膨脹率且適合具波動性的投資品;了解風險及報酬是相對應的，您適合投資的產品是具高報酬且高風險的。 |
| 積極型	 | 31 –35 | 代表您可以接受非常高度的投資風險,短、中及長期的波動性均高,也希望預期報酬極度豐厚,您適合波動性極大的投資產品;預期波動性極高，你可以接受極大的資本損失。 |

## Web MVP（Milestone 1）
填完問卷後，由規則引擎計算風險分數，並顯示風險等級、資產配置區間與白話建議。不呼叫任何外部 API。有兩種執行方式，規則與結果相同：

- **靜態版**：全部在瀏覽器內計算，不需要後端，可以放上 GitHub Pages。只做規則式互動，不接 LLM 或任何外部服務。
- **FastAPI 版**：同一個頁面，另外提供 `/api/*`，供日後在本機接 LLM。

> **免責聲明**：本工具為教學與作品集用途的示意工具，不構成投資建議，也不保證任何報酬。投資有風險，做決定前請自行評估或諮詢合格的專業人員。

### 畫面截圖
**問答過程**：逐題點選選項回答，隨時可以回上一題或重新來一次。

![問答進行到第 4 題：上方是助理的開場白、前三題與使用者的回答，下方是目前這題的選項按鈕](assets/screenshots/zh-TW/01-conversation.png)

**降級說明**：總分 31 分原屬積極型，但資金未滿 1 年就要動用，因此調降為保守型並說明原因。

![結果頁顯示風險等級為保守型、總分 31 分，以及等級由積極型調降為保守型的原因](assets/screenshots/zh-TW/02-risk-capped.png)

**資產配置與建議**：同一次作答的配置區間，以 100 萬元換算成金額，並附上白話建議與免責聲明。

![資產配置區間表格與換算金額、示意值提示、建議文字與免責聲明](assets/screenshots/zh-TW/03-allocation.png)

**兩種語言，結果相同**：網頁預設以英文開啟，可以切換成繁體中文。同樣的作答在兩種語言下，計分與風險等級完全相同，只有文字不同。

| English（預設） | 繁體中文 |
| -------- | -------- |
| ![英文版問卷進行到第 4 題，右上角的語言切換按鈕選在 English](assets/screenshots/en/01-conversation.png) | ![同一個畫面的繁體中文版，前三題的回答相同，語言切換按鈕選在繁體中文](assets/screenshots/zh-TW/01-conversation.png) |

### 語言
網頁預設以英文開啟。用頁面上方的按鈕可以切換成繁體中文，也可以切回英文（English）；已經作答的內容會保留。

- **記住選擇**：用按鈕選的語言會存在瀏覽器的 localStorage，下次造訪時沿用。不會參考瀏覽器本身的語言設定。
- **直接連結**：在網址加上 `?lang=en` 或 `?lang=zh-TW`，就會以該語言開啟。網址參數優先於已記住的選擇。無法辨識的值會退回英文。
- **API**：`GET /api/questionnaire` 與 `POST /api/assess` 也支援查詢參數 `lang`，例如 `/api/questionnaire?lang=zh-TW`。預設是英文。語言只影響文字，不影響分數、等級與金額。

兩種語言的所有文案都在 `app/texts/` 維護（`en.py` 與 `zh_tw.py`）。`static/data.json` 與 `index.html` 裡的 `boot` 區塊由它產生，不要手改。修改文案後執行：

```sh
python -m tools.export_data       # 重新產生 static/data.json 與 index.html 的 boot 區塊
python -m tools.export_expected   # 重新產生 tests/engine_expected.json
pytest                            # 檢查有沒有漏翻，以及 JS 是否仍與 Python 一致
```
兩版 README 的風險屬性表、免責聲明與否決條件都引用了這些文案，改到時要一併更新，不一致時 `pytest` 會失敗。

### 靜態版：本機預覽
只需要 Python 內建的靜態伺服器，不必安裝套件。瀏覽器不允許從 `file://` 載入 JS 模組，所以不能直接點開 `index.html`：

```sh
python3 -m http.server 8001 --bind 127.0.0.1
```
開啟 http://127.0.0.1:8001/ 。

GitHub Pages 的網址帶有子路徑（`/Prompt_for_portfolio/`），要在本機模擬：

```sh
mkdir -p /tmp/pages && ln -sfn "$PWD" /tmp/pages/Prompt_for_portfolio
python3 -m http.server 8001 --bind 127.0.0.1 --directory /tmp/pages
```
開啟 http://127.0.0.1:8001/Prompt_for_portfolio/ 。

### 靜態版：部署到 GitHub Pages
目前已啟用，從 `main` 的 `/ (root)` 發佈，網址是 https://minkuanishere.github.io/Prompt_for_portfolio/ 。需要重新設定時（例如 fork 之後），由 repo 管理者依下列步驟操作，沒有建置步驟：

1. 確認 `static/api.js` 的 `USE_BACKEND` 是 `false`。
2. 把含有根目錄 `index.html` 的版本推送到要發佈的 branch。
3. 在 GitHub 的 Settings → Pages，Source 選 **Deploy from a branch**，選該 branch 與 `/ (root)`。

這種方式會發佈整個 branch 的內容，不只 `index.html` 與 `static/`。

### FastAPI 版：安裝
已在 Python 3.14 上測試。

```sh
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### FastAPI 版：啟動
```sh
uvicorn app.main:app
```
開啟 http://127.0.0.1:8000 ，按 `Ctrl+C` 結束。頁面預設仍在瀏覽器內計算，要走後端見下一節。

### 切換到後端
`static/api.js` 的 `USE_BACKEND` 決定在哪裡計算：

| 值 | 行為 | 何時使用 |
| -------- | -------- | -------- |
| `false`（預設） | 瀏覽器內的 `engine.js` 計算 | 靜態版、GitHub Pages |
| `true` | 呼叫 FastAPI 的 `/api/*` | 要用 LLM 潤飾建議文字時 |

改成 `true` 後以 `uvicorn app.main:app` 啟動，並重新整理頁面。後端失敗時頁面會直接顯示錯誤，刻意不自動退回本地計算，以免把問題藏起來。部署到 GitHub Pages 前要改回 `false`。

### 在本機使用 LLM
**目前尚未接上任何 LLM**：`app/advice.py` 的 `polish()` 原樣回傳文字，設定環境變數還不會有任何效果。要使用的人 clone repo 後，在自己的電腦上：

1. 在 `polish()` 實作 LLM 呼叫，設定一律從環境變數讀取。只能改寫語氣，不可更動數字、風險等級或配置區間；失敗時拋出例外，會自動改用規則引擎的原文。
2. `cp env.example .env`，填入自己的 `LLM_API_KEY` 與 `LLM_MODEL`。`.env` 已被 `.gitignore` 排除，不可 commit。
3. 把 `USE_BACKEND` 改成 `true`，載入環境變數後啟動：`set -a; source .env; set +a; uvicorn app.main:app`

API key 只能放在後端。不要寫進 `static/` 或 `index.html`，那裡的內容所有訪客都看得到。

### 測試
```sh
pytest
```
包含下一節的窮舉比對，實測約 50 秒，依機器而定。沒有安裝 Node.js 時，JS 引擎的比對會標示為 skipped。

### JS 與 Python 的一致性比對
規則有兩份實作：Python（`app/`）與 JS（`static/engine.js`）。以 Python 為準：題庫與規則資料由它匯出，邏輯則以窮舉比對確認一致。

```sh
node tools/verify_engine.mjs
```
只用 Node.js 內建模組，已在 Node.js 26 上測試。

**修改 `app/` 的題庫或規則之後**，依序執行：

```sh
python -m tools.export_data       # 重新產生 static/data.json
python -m tools.export_expected   # 重新產生 tests/engine_expected.json
node tools/verify_engine.mjs      # 確認 JS 仍與 Python 一致
```
如果改的是邏輯而不只是資料，要同步修改 `static/engine.js`。commit 前請看 `tests/engine_expected.json` 的 diff，確認具名案例的變動都在預期中。忘記重新產生時 `pytest` 會失敗。

比對方式（`tools/export_expected.py` 與 `tools/verify_engine.mjs` 必須相同）：

- **順序**：題目與選項都依題庫順序，最後一題變動最快，共 5⁷ = 78,125 組；每組依序計算「不填金額」與「1,234,567 元」，兩種語言各算一次：78,125 組作答 × 2 種金額 × 2 種語言 = 312,500 筆（每種語言 156,250 筆）。
- **每筆內容**：`{"answers", "amount", "result"}`，`result` 是 `POST /api/assess` 的完整回傳。
- **序列化**：JSON 的 key 依字母排序、無空白、不跳脫非 ASCII 字元、UTF-8，每筆以換行字元結尾。
- **digest**：依序餵進 SHA-256。除了總體，還依 `risk_level` 與「觸發了哪些否決條件」分組，不符時可以看出是哪一塊。
- **具名案例與不合法的輸入**：保存完整的預期輸出，不符時會列出是哪個欄位。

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
index.html           頁面，靜態版與 FastAPI 版共用
static/              對話式介面（原生 CSS / JS）
  app.js             對話流程與畫面
  api.js             資料層：loadQuestionnaire()、assess()，UI 只透過這兩個函式取得資料；USE_BACKEND 開關
  engine.js          規則引擎的 JS 版本
  data.json          題庫與規則，由 tools/export_data.py 產生，不要手改
tools/               匯出資料、產生預期結果、比對 JS 與 Python
tests/               pytest 測試；engine_expected.json 由 tools/export_expected.py 產生
env.example          環境變數範例（Milestone 1 不需要設定）
```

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

要增減否決條件，修改 `app/overrides.py` 的 `CAP_RULES`，每條規則為「題目 id、選項 id、最高等級 id」，再依「JS 與 Python 的一致性比對」重新產生資料。

### 示意值說明
**示意用途、非實務建議。** 題目配分與資產配置比例都是示意值（illustrative），沒有研究或回測依據。上方的風險屬性表只提供風險等級、分數區間與描述，以下內容是另外擬定的：

1. **題目與配分**（`app/questionnaire.py`）：總分 7–35 分恰好等於 7 題、每題 1–5 分，因此設計了年齡、投資經驗、動用時間、資金占比、期望報酬、虧損承受度、下跌反應共 7 題。題目文字、選項切點與配分會直接影響使用者落在哪個等級。
2. **資產配置比例**（`app/allocation.py`）：依各等級的描述擬定。

## 授權
本專案以 MIT License 授權，全文請見 [LICENSE](LICENSE)。
