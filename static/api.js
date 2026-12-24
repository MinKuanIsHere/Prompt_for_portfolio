/**
 * 資料層：UI 只透過 loadQuestionnaire() 與 assess() 取得資料。
 * 失敗時 throw Error，message 會直接顯示給使用者。
 */

import { createEngine, fill } from "./engine.js";
import { readBoot } from "./lang.js";

/**
 * 計算在哪裡進行：
 *   false：在瀏覽器內用 engine.js 計算，不需要後端（GitHub Pages 用這個）。
 *   true ：呼叫 FastAPI 的 /api/*，要用 LLM 潤飾建議文字時才需要，見 README「切換到後端」。
 * 刻意不做自動 fallback：後端出錯時應該看得到錯誤，而不是悄悄換成另一種結果。
 */
const USE_BACKEND = false;

const boot = readBoot();

async function request(url, lang, options) {
  const messages = boot.texts[lang];
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error(USE_BACKEND ? messages.backend_unreachable : messages.data_unreachable);
  }
  const body = await response.json().catch(() => null);
  if (!response.ok || !body) {
    throw new Error(body?.detail ?? fill(messages.server_error, { status: response.status }));
  }
  return body;
}

let data;
const loadData = async (lang) =>
  (data ??= await request(new URL("data.json", import.meta.url), lang));

const questionnaires = {};

/**
 * 某個語言的問卷：介面文字、題目與金額選項。介面文字一律來自 data.json，題目則依 USE_BACKEND 決定來源。
 * @returns {Promise<{
 *   texts: Record<string, string>,
 *   questions: {id: string, text: string, options: {id: string, label: string}[]}[],
 *   amountStep: {text: string, options: {id: string, label: string, amount: number | null}[]},
 * }>}
 */
export async function loadQuestionnaire(lang) {
  return (questionnaires[lang] ??= await buildQuestionnaire(lang));
}

async function buildQuestionnaire(lang) {
  const { texts, amount_options: amounts } = await loadData(lang);
  const { questions } = USE_BACKEND
    ? await request(`api/questionnaire?lang=${lang}`, lang)
    : createEngine(data, lang);
  const { boot: common, ui, amount_question: amountQuestion } = texts[lang];
  return {
    texts: { ...common, ...ui },
    questions,
    amountStep: {
      text: amountQuestion.text,
      options: amounts.map((option) => ({ ...option, label: amountQuestion.options[option.id] })),
    },
  };
}

/**
 * @param {Record<string, string>} answers {題目 id: 選項 id}，每題必答
 * @param {number | null} amount 投資金額（元），只用來換算配置金額
 * @param {string} lang 回傳文字的語言
 * @returns {Promise<object>} 欄位同 README 的 POST /api/assess 回傳
 */
export async function assess(answers, amount, lang) {
  if (!USE_BACKEND) return createEngine(await loadData(lang), lang).assess(answers, amount);
  return request(`api/assess?lang=${lang}`, lang, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ answers, amount }),
  });
}
