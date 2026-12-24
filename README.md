# Prompt_for_portfolio

[繁體中文](README.zh-TW.md)

**Live demo: https://minkuanishere.github.io/Prompt_for_portfolio/** ([open in Traditional Chinese](https://minkuanishere.github.io/Prompt_for_portfolio/?lang=zh-TW))

Nothing to install: open the link and fill in the risk questionnaire. It is a static page, and everything is calculated in your browser.

Using Large Language Model, MASK Language Model, BERT, FLAN-T5.

## Application
Suppose the user enters "I am a 70-year-old man with a sum of 1 million, how should I invest?", and I have a prompt system for investment suggestions, which will adjust it to the best value based on the user's input. Prompt suitable for chatgpt, so that chatgpt can generate appropriate replies.

## Setup before running the old demo
> **Note: the old demo (`main.py`, `prompt.py` and the two notebooks) no longer works.** The Hugging Face endpoint it uses, `api-inference.huggingface.co`, is no longer available, so you will not get any results even if the environment variable below is set correctly. It does not mean that your setup is wrong.

The old code reads the Hugging Face token from the environment variable `HUGGINGFACE_API_TOKEN`. If it is not set, the code shows an error message and stops. `.env` is not loaded automatically, so you need to load it yourself (bash):

```sh
cp env.example .env      # fill in your own token in .env; .env is excluded by .gitignore, do not commit it
set -a; source .env; set +a
python main.py           # for the notebooks, start Jupyter from the same shell
```

## The used two LLMs description of paper
1. Jacob Devlin, Ming-Wei Chang, Kenton Lee, Kristina Toutanova. (2018). Bert: Pre-training of deep bidirectional transformers for language understanding. arXiv preprint arXiv:1810.04805. https://doi.org/10.48550/arXiv.1810.04805
   
2. Hyung Won Chung, Le Hou, Shayne Longpre, Barret Zoph, Yi Tay, William Fedus, Yunxuan Li, Xuezhi Wang, Mostafa Dehghani, Siddhartha Brahma, Albert Webson, Shixiang Shane Gu, Zhuyun Dai, Mirac Suzgun, Xinyun Chen, Aakanksha Chowdhery, Alex Castro-Ros, Marie Pellat, Kevin Robinson, Dasha Valter, Sharan Narang, Gaurav Mishra, Adams Yu, Vincent Zhao, Yanping Huang, Andrew Dai, Hongkun Yu, Slav Petrov, Ed H. Chi, Jeff Dean, Jacob Devlin, Adam Roberts, Denny Zhou, Quoc V. Le, Jason Wei. (2022). Scaling instruction-finetuned language models. arXiv preprint arXiv:2210.11416. https://doi.org/10.48550/arXiv.2210.11416

## Used two LLMs from hugging face
1. https://huggingface.co/bert-base-uncased
2. https://huggingface.co/google/flan-t5-xxl

## Often used to estimate investors’ risk-return levels
| Risk profile | Risk score | Investment approach |
| -------- | -------- | -------- |
| Conservative | 7 - 10 | This means you are not willing to accept any investment risk. The financial products that suit you tend to be those whose returns come from interest income, even though interest rates may not keep up with inflation. |
| Moderately Conservative | 11 - 15 | This means you can accept low investment risk and hope for an expected return above medium-term deposit rates, so that your principal does not lose value to inflation. |
| Moderate | 16 - 22 | This means you can accept medium investment risk and hope for an expected return above long-term deposit rates, so that your principal does not lose value to inflation. You can accept a somewhat higher degree of volatility. |
| Growth | 23 - 30 | This means you can accept high investment risk, with high volatility over the short, medium and long term. You hope for an expected return well above the inflation rate, and volatile investments suit you. You understand that risk and return go together, and the products that suit you are high-return and high-risk. |
| Aggressive | 31 - 35 | This means you can accept very high investment risk, with high volatility over the short, medium and long term, and you also hope for extremely generous expected returns. Extremely volatile investment products suit you. Expected volatility is extremely high, and you can accept extremely large capital losses. |

## Web MVP (Milestone 1)
After the questionnaire is completed, a rule engine calculates a risk score and shows the risk level, asset allocation ranges and advice in plain language. It does not call any external API. There are two ways to run it, with the same rules and results:

- **Static version**: everything is calculated in the browser, so no backend is needed and it can be hosted on GitHub Pages. It only offers rule-based interaction and does not connect to an LLM or any external service.
- **FastAPI version**: the same page, plus `/api/*` for connecting an LLM on your own machine later.

> **Disclaimer**: This is an illustrative tool built for educational purposes and as a software portfolio project. It does not constitute investment advice and does not guarantee any returns. Investing involves risk. Before making any decision, please carry out your own evaluation or consult a qualified professional.

### Screenshots
**Answering the questions**: choose an option for each question. You can go back to the previous question or start over at any time.

![The questionnaire at question 4: the assistant's introduction, the first three questions and the user's answers at the top, and the option buttons for the current question at the bottom](assets/screenshots/en/01-conversation.png)

**Why the level was lowered**: a total score of 31 would be Aggressive, but the money is needed in less than 1 year, so the level is lowered to Conservative and the reason is explained.

![The result page showing the risk level Conservative, a total score of 31, and the reason the level was lowered from Aggressive to Conservative](assets/screenshots/en/02-risk-capped.png)

**Asset allocation and advice**: the allocation ranges for the same set of answers, converted into amounts for NT$1,000,000, with advice in plain language and the disclaimer.

![The table of asset allocation ranges with converted amounts, the notice that the values are illustrative, the advice and the disclaimer](assets/screenshots/en/03-allocation.png)

**Two languages, same results**: the page opens in English by default and can be switched to Traditional Chinese (繁體中文). The same answers produce exactly the same score and risk level in both languages; only the text is different.

| English (default) | 繁體中文 (Traditional Chinese) |
| -------- | -------- |
| ![The English version of the questionnaire at question 4, with English selected in the language switch at the top right](assets/screenshots/en/01-conversation.png) | ![The Traditional Chinese version of the same screen, with the same three answers and 繁體中文 selected in the language switch](assets/screenshots/zh-TW/01-conversation.png) |

### Languages
The page opens in English by default. Use the buttons at the top of the page to switch to Traditional Chinese (繁體中文) or back; the answers already given are kept.

- **Remembered choice**: the language chosen with the buttons is saved in the browser's localStorage and used on the next visit. The browser's own language setting is not used.
- **Direct links**: add `?lang=en` or `?lang=zh-TW` to the URL to open the page in that language. The URL parameter takes priority over the remembered choice. An unrecognized value falls back to English.
- **API**: `GET /api/questionnaire` and `POST /api/assess` also accept the `lang` query parameter, for example `/api/questionnaire?lang=zh-TW`. The default is English. The language only affects the text, not the scores, levels or amounts.

All text in both languages is maintained in `app/texts/` (`en.py` and `zh_tw.py`). `static/data.json` and the `boot` block in `index.html` are generated from it; do not edit them by hand. After changing any text, run:

```sh
python -m tools.export_data       # regenerate static/data.json and the boot block in index.html
python -m tools.export_expected   # regenerate tests/engine_expected.json
pytest                            # check for missing translations and that JS still matches Python
```
The risk profile table, the disclaimer and the override conditions in both READMEs quote this text, so update them as well if you change it. `pytest` fails if they differ.

### Static version: local preview
You only need Python's built-in static file server; no packages have to be installed. Browsers do not allow JS modules to be loaded from `file://`, so you cannot open `index.html` directly:

```sh
python3 -m http.server 8001 --bind 127.0.0.1
```
Open http://127.0.0.1:8001/ .

GitHub Pages URLs include a subpath (`/Prompt_for_portfolio/`). To simulate this locally:

```sh
mkdir -p /tmp/pages && ln -sfn "$PWD" /tmp/pages/Prompt_for_portfolio
python3 -m http.server 8001 --bind 127.0.0.1 --directory /tmp/pages
```
Open http://127.0.0.1:8001/Prompt_for_portfolio/ .

### Static version: deploying to GitHub Pages
This is enabled: the site is published from `main` and `/ (root)` at https://minkuanishere.github.io/Prompt_for_portfolio/ . To set it up again, for example in a fork, a repo administrator can do the following; there is no build step:

1. Make sure `USE_BACKEND` in `static/api.js` is `false`.
2. Push a version that has `index.html` in the root directory to the branch you want to publish.
3. In GitHub, go to Settings → Pages, set Source to **Deploy from a branch**, and choose that branch and `/ (root)`.

This publishes the contents of the entire branch, not just `index.html` and `static/`.

### FastAPI version: installation
Tested on Python 3.14.

```sh
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### FastAPI version: running
```sh
uvicorn app.main:app
```
Open http://127.0.0.1:8000 , and press `Ctrl+C` to stop. By default the page still calculates in the browser; see the next section to use the backend.

### Switching to the backend
`USE_BACKEND` in `static/api.js` decides where the calculation happens:

| Value | Behavior | When to use |
| -------- | -------- | -------- |
| `false` (default) | Calculated by `engine.js` in the browser | Static version, GitHub Pages |
| `true` | Calls FastAPI's `/api/*` | When you want an LLM to polish the advice text |

After changing it to `true`, start the app with `uvicorn app.main:app` and reload the page. If the backend fails, the page shows the error directly. It deliberately does not fall back to local calculation, so that problems are not hidden. Change it back to `false` before deploying to GitHub Pages.

### Using an LLM on your own machine
**No LLM is connected yet**: `polish()` in `app/advice.py` returns the text unchanged, so setting environment variables has no effect for now. If you want to use one, clone the repo and do the following on your own computer:

1. Implement the LLM call in `polish()`, and read all settings from environment variables. It may only rewrite the tone; it must not change any numbers, the risk level or the allocation ranges. Raise an exception on failure, and the original text from the rule engine is used automatically.
2. Run `cp env.example .env` and fill in your own `LLM_API_KEY` and `LLM_MODEL`. `.env` is already excluded by `.gitignore` and must not be committed.
3. Change `USE_BACKEND` to `true`, then load the environment variables and start the app: `set -a; source .env; set +a; uvicorn app.main:app`

The API key may only be kept in the backend. Do not put it in `static/` or `index.html`, because every visitor can see what is there.

### Tests
```sh
pytest
```
This includes the exhaustive comparison described in the next section and took about 50 seconds when measured; the time depends on your machine. If Node.js is not installed, the JS engine comparison is reported as skipped.

### Checking that JS and Python agree
The rules are implemented twice: in Python (`app/`) and in JS (`static/engine.js`). Python is authoritative: the question bank and rule data are exported from it, and an exhaustive comparison confirms that the logic matches.

```sh
node tools/verify_engine.mjs
```
It uses only modules built into Node.js and has been tested on Node.js 26.

**After changing the question bank or rules in `app/`**, run these in order:

```sh
python -m tools.export_data       # regenerate static/data.json
python -m tools.export_expected   # regenerate tests/engine_expected.json
node tools/verify_engine.mjs      # confirm that JS still matches Python
```
If you changed logic and not just data, update `static/engine.js` as well. Before committing, look at the diff of `tests/engine_expected.json` and confirm that every change to the named cases is expected. `pytest` fails if you forget to regenerate the files.

How the comparison works (`tools/export_expected.py` and `tools/verify_engine.mjs` must do the same):

- **Order**: questions and options follow the order of the question bank, with the last question changing fastest, for a total of 5⁷ = 78,125 combinations. Each combination is calculated first with no amount and then with an amount of 1,234,567, in each of the 2 languages: 78,125 combinations × 2 amounts × 2 languages = 312,500 records (156,250 per language).
- **Contents of each record**: `{"answers", "amount", "result"}`, where `result` is the complete response of `POST /api/assess`.
- **Serialization**: JSON with keys in alphabetical order, no whitespace, non-ASCII characters not escaped, UTF-8, and a newline at the end of each record.
- **Digest**: records are fed into SHA-256 in order. Besides the overall digest, there are digests grouped by `risk_level` and by which override conditions were triggered, so a mismatch shows which part is affected.
- **Named cases and invalid input**: the complete expected output is stored, and a mismatch lists the fields that differ.

### Directory structure
```
app/
  main.py            FastAPI app and routes
  models.py          request / response schema
  questionnaire.py   question bank: questions, options, scores
  scoring.py         answers -> total score -> risk level (pure functions)
  overrides.py       override conditions: cap the risk level (pure functions)
  allocation.py      risk level -> asset allocation ranges (pure functions)
  advice.py          advice text, disclaimer, and polish(), the hook for LLM polishing
index.html           the page, shared by the static and FastAPI versions
static/              conversational interface (plain CSS / JS)
  app.js             conversation flow and display
  api.js             data layer: loadQuestionnaire() and assess(), the only two functions the UI uses to get data; the USE_BACKEND switch
  engine.js          JS version of the rule engine
  data.json          question bank and rules, generated by tools/export_data.py; do not edit by hand
tools/               export data, generate expected results, compare JS with Python
tests/               pytest tests; engine_expected.json is generated by tools/export_expected.py
env.example          example environment variables (no setup needed for Milestone 1)
```
The old tkinter demo is kept in `main.py` / `prompt.py` for reference only.

### API
| Endpoint | Description |
| -------- | -------- |
| `GET /api/questionnaire` | Questions and options |
| `POST /api/assess` | The request is `{"answers": {question id: option id}, "amount": amount}`. Every question must be answered. `amount` is optional, is only used to convert percentages into amounts, and does not affect the score. Invalid input returns a 4xx status and a `detail` message |

`POST /api/assess` returns:

| Field | Description | When the level is not lowered |
| -------- | -------- | -------- |
| `score` | The original total score, unaffected by override conditions | Same |
| `score_level` | The original level based only on the total score | Same |
| `risk_level` | The level actually applied; both `allocation` and `advice` are based on it | Same as `score_level` |
| `cap_reasons` | When the level is lowered, every answer that triggered an override condition. Each item has `question_id`, `question`, `option_id`, `answer`, `max_level` (the cap set by this item alone) and `decisive` (whether this item's cap is the level finally applied; more than one item may be `true`) | `[]` |
| `cap_notice` | An explanation of why the level was lowered, ready to display; contains line breaks when several conditions are triggered | `null` |
| `allocation` | The percentage range for each asset class; includes amounts when `amount` is given, otherwise the amounts are `null` | Same |
| `advice`, `disclaimer` | The advice text and the disclaimer | Same |

### Override conditions (caps on the risk level)
Some answers cannot be offset by high scores on other questions. When one of the following applies, the risk level is capped no matter how high the total score is:

| Question | Triggering answer | Highest level | Stock percentage | Reason |
| -------- | -------- | -------- | -------- | -------- |
| What is the largest loss on this money that you could accept within one year? (`loss_tolerance`) | I cannot accept any loss (`a`) | Conservative | 0% | An absolute limit stated by the user |
| If your investment fell 20% in a short period, what would you most likely do? (`drop_reaction`) | Sell everything (`a`) | Moderately Conservative | 10%–20% | A behavioral tendency |
| How long until you expect to use this money? (`horizon`) | Less than 1 year (`a`) | Conservative | 0% | The time horizon is a hard constraint, not a risk preference |

**Why the caps differ**: "I cannot accept any loss" is an absolute limit, and any allocation to stocks contradicts it. "Less than 1 year" is a hard constraint on the time horizon, because money needed in the short term should not be in stocks. Both therefore lower the level to Conservative, with 0% in stocks. "Sell everything" describes a behavioral tendency when prices fall. It does not mean that the user cannot accept any loss, so lowering the level to 0% in stocks would be too strict, and it is only lowered to Moderately Conservative.

**A loss of "Up to 5%" is not an override condition. This is a deliberate design choice, not an omission**: it is one point on a spectrum of preferences, so reflecting it in the score is enough and no extra override is added. As a result, someone who answers "Up to 5%" for loss tolerance and chooses the highest-scoring option for every other question has a total score of 32 and is still Aggressive (80%–95% in stocks).

How the caps are applied:

- When several conditions apply, the lowest cap is used. The explanation lists every condition that applies, the cap each one sets, and which one was finally applied.
- This is a cap, not an assigned value, and it never raises the level. If the original level is already within the cap, it does not count as lowered and `cap_reasons` is `[]`.
- The total score is not changed, and the result page explains why the level was lowered.

To add or remove override conditions, edit `CAP_RULES` in `app/overrides.py`. Each rule is "question id, option id, highest level id". Then regenerate the data as described in "Checking that JS and Python agree".

### About the illustrative values
**For illustration only, not practical advice.** The question scores and asset allocation percentages are all illustrative values with no research or backtesting behind them. The risk profile table above only provides the risk levels, score ranges and descriptions. The following were drawn up separately:

1. **Questions and scores** (`app/questionnaire.py`): the total score range of 7–35 is exactly 7 questions with 1–5 points each, so 7 questions were designed: age, investment experience, time until the money is used, share of assets, expected return, loss tolerance and reaction to a fall. The wording of the questions, the cut-off points of the options and the scores directly affect which level a user falls into.
2. **Asset allocation percentages** (`app/allocation.py`): drawn up based on the description of each level.
