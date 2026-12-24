/**
 * 資料層：UI 只透過 loadQuestionnaire() 與 assess() 取得資料。
 * 失敗時 throw Error，message 會直接顯示給使用者。
 */

import { createEngine } from "./engine.js";

/**
 * 計算在哪裡進行：
 *   false：在瀏覽器內用 engine.js 計算，不需要後端（GitHub Pages 用這個）。
 *   true ：呼叫 FastAPI 的 /api/*，要用 LLM 潤飾建議文字時才需要，見 README「切換到後端」。
 * 刻意不做自動 fallback：後端出錯時應該看得到錯誤，而不是悄悄換成另一種結果。
 */
const USE_BACKEND = false;

async function request(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error(
      USE_BACKEND
        ? "無法連線到伺服器，請確認伺服器已啟動後再試一次。"
        : "無法載入問卷資料，請檢查網路連線後再試一次。",
    );
  }
  const body = await response.json().catch(() => null);
  if (!response.ok || !body) {
    throw new Error(body?.detail ?? `伺服器發生錯誤（${response.status}），請稍後再試。`);
  }
  return body;
}

let engine;

async function localEngine() {
  engine ??= createEngine(await request(new URL("data.json", import.meta.url)));
  return engine;
}

/** @returns {Promise<{id: string, text: string, options: {id: string, label: string}[]}[]>} */
export async function loadQuestionnaire() {
  const { questions } = USE_BACKEND ? await request("api/questionnaire") : await localEngine();
  return questions;
}

/**
 * @param {Record<string, string>} answers {題目 id: 選項 id}，每題必答
 * @param {number | null} amount 投資金額（元），只用來換算配置金額
 * @returns {Promise<object>} 欄位同 README 的 POST /api/assess 回傳
 */
export async function assess(answers, amount) {
  if (!USE_BACKEND) return (await localEngine()).assess(answers, amount);
  return request("api/assess", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ answers, amount }),
  });
}
