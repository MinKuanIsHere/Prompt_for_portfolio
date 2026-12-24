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
  allocation.py      風險等級 -> 資產配置區間（純函式）
  advice.py          建議文字、免責聲明、LLM 潤飾接口 polish()
static/              問卷與結果頁（原生 HTML / CSS / JS）
tests/               pytest 測試
env.example          環境變數範例（Milestone 1 不需要設定）
```
舊版 tkinter demo 仍保留在 `main.py` / `prompt.py`，僅供參考。

### API
| Endpoint | 說明 |
| -------- | -------- |
| `GET /api/questionnaire` | 題目與選項 |
| `POST /api/assess` | 請求為 `{"answers": {題目 id: 選項 id}, "amount": 金額}`；每題必答，`amount` 選填，只用來換算金額，不影響評分。不合法的輸入回 4xx 與 `detail` 訊息 |

### 此處為待 Product Owner 確認的假設
上方的風險屬性表只有等級、分數區間與描述，以下內容是另外補上的：

1. **題目與配分**（`app/questionnaire.py`）：總分 7–35 分恰好等於 7 題、每題 1–5 分，因此設計了年齡、投資經驗、動用時間、資金占比、期望報酬、虧損承受度、下跌反應共 7 題。題目文字與選項切點都是假設，會直接影響使用者落在哪個等級。
2. **資產配置比例**（`app/allocation.py`）：依各等級的描述擬定的示意值，沒有研究或回測依據。

