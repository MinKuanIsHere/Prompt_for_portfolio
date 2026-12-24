/**
 * 資料層：UI 只透過 loadQuestionnaire() 與 assess() 取得資料。
 * 要改成純前端計算時，換掉這個檔案即可。失敗時 throw Error，message 會直接顯示給使用者。
 */

async function request(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("無法連線到伺服器，請確認伺服器已啟動後再試一次。");
  }
  const body = await response.json().catch(() => null);
  if (!response.ok || !body) {
    throw new Error(body?.detail ?? `伺服器發生錯誤（${response.status}），請稍後再試。`);
  }
  return body;
}

/** @returns {Promise<{id: string, text: string, options: {id: string, label: string}[]}[]>} */
export async function loadQuestionnaire() {
  return (await request("api/questionnaire")).questions;
}

/**
 * @param {Record<string, string>} answers {題目 id: 選項 id}，每題必答
 * @param {number | null} amount 投資金額（元），只用來換算配置金額
 * @returns {Promise<object>} 欄位同 README 的 POST /api/assess 回傳
 */
export function assess(answers, amount) {
  return request("api/assess", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ answers, amount }),
  });
}
