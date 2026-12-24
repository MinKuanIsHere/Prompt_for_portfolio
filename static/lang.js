/** 語言選擇：?lang= 優先，其次是上次的選擇，都沒有時用預設語言。刻意不看瀏覽器語言。 */

const STORAGE_KEY = "risk-profile-lang";

/** index.html 內嵌的資料：{default, languages: {代碼: 名稱}, texts: {代碼: 載入前就需要的文字}} */
export const readBoot = () => JSON.parse(document.getElementById("boot").textContent);

/**
 * 代碼不分大小寫。有指定但無法辨識時直接用預設語言，不會改看下一個來源。
 * @param {{param: string | null, stored: string | null, codes: string[], fallback: string}} sources
 */
export function chooseLang({ param, stored, codes, fallback }) {
  const wanted = (param ?? stored ?? "").toLowerCase();
  return codes.find((code) => code.toLowerCase() === wanted) ?? fallback;
}

export function initialLang(boot) {
  return chooseLang({
    param: new URLSearchParams(location.search).get("lang"),
    stored: readStored(),
    codes: Object.keys(boot.languages),
    fallback: boot.default,
  });
}

/** 記住選擇，並同步網址上的 ?lang=，重新整理時才不會被舊的參數蓋掉，網址也可以直接分享。 */
export function rememberLang(lang) {
  try {
    localStorage.setItem(STORAGE_KEY, lang);
  } catch {
    // 瀏覽器禁止儲存時仍可切換，只是下次造訪不會沿用。
  }
  const url = new URL(location.href);
  url.searchParams.set("lang", lang);
  history.replaceState(history.state, "", url);
}

function readStored() {
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}
