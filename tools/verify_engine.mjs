/**
 * 用 JS 引擎以每種語言跑完所有作答組合，與 Python 產生的 tests/engine_expected.json 比對。
 * 執行：node tools/verify_engine.mjs（只用 Node 內建模組）。有任何不符時 exit code 為 1。
 * 順序與序列化規則見 README「JS 與 Python 的一致性比對」；與 export_expected.py 必須同步修改。
 */

import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";

import { createEngine } from "../static/engine.js";

const readJson = async (path) => JSON.parse(await readFile(new URL(path, import.meta.url), "utf8"));
const data = await readJson("../static/data.json");
const expected = await readJson("../tests/engine_expected.json");
const langs = Object.keys(expected.languages);
const engines = Object.fromEntries(langs.map((lang) => [lang, createEngine(data, lang)]));

let failures = 0;
const check = (ok, label) => {
  if (!ok) failures += 1;
  console.log(`  ${ok ? "OK  " : "FAIL"} ${label}`);
};

function canonical(value) {
  if (Array.isArray(value)) return `[${value.map(canonical).join(",")}]`;
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  const fields = Object.keys(value)
    .sort()
    .map((key) => `${JSON.stringify(key)}:${canonical(value[key])}`);
  return `{${fields.join(",")}}`;
}

/** 題目與選項都依題庫順序，最後一題變動最快。 */
function* allAnswers([question, ...rest] = data.questions, chosen = {}) {
  if (!question) {
    yield chosen;
    return;
  }
  for (const { id } of question.options) yield* allAnswers(rest, { ...chosen, [question.id]: id });
}

// 依作答分組，條件取自預期檔而不是 data.json：引擎或資料的規則改錯時，分組不會跟著變。
const triggerKey = (answers) =>
  expected.triggers
    .filter(({ question_id, option_id }) => answers[question_id] === option_id)
    .map(({ question_id, option_id }) => `${question_id}=${option_id}`)
    .join("+") || "none";

/** 結果中與語言無關的部分：分數、等級、否決條件、比例與金額。 */
const numbersOnly = (result) =>
  JSON.stringify([
    result.score,
    [result.score_level, result.risk_level].map((l) => [l.id, l.min_score, l.max_score]),
    result.cap_reasons.map((r) => [r.question_id, r.option_id, r.max_level.id, r.decisive]),
    result.allocation.map((r) => [r.min_percent, r.max_percent, r.min_amount, r.max_amount]),
  ]);

class Digest {
  records = 0;
  #hash = createHash("sha256");
  add(line) {
    this.records += 1;
    this.#hash.update(line);
  }
  export() {
    return { records: this.records, sha256: this.#hash.digest("hex") };
  }
}

function runAll() {
  let combinations = 0;
  let mismatches = 0; // 各語言的數值不同的筆數
  const digests = Object.fromEntries(
    langs.map((lang) => [lang, { overall: new Digest(), by_risk_level: {}, by_triggers: {} }]),
  );
  for (const answers of allAnswers()) {
    combinations += 1;
    const triggers = triggerKey(answers);
    for (const amount of expected.amounts) {
      const numbers = new Set();
      for (const lang of langs) {
        const result = engines[lang].assess(answers, amount);
        numbers.add(numbersOnly(result));
        const line = Buffer.from(`${canonical({ answers, amount, result })}\n`);
        const { overall, by_risk_level: byLevel, by_triggers: byTriggers } = digests[lang];
        overall.add(line);
        (byLevel[result.risk_level.id] ??= new Digest()).add(line);
        (byTriggers[triggers] ??= new Digest()).add(line);
      }
      if (numbers.size !== 1) mismatches += 1;
    }
  }
  return { combinations, mismatches, digests };
}

function checkDigest(name, actual, wanted) {
  const same = actual?.records === wanted?.records && actual?.sha256 === wanted?.sha256;
  check(same, `${name}（${actual?.records ?? 0} 筆）${actual?.sha256 ?? "無資料"}`);
  if (!same) console.log(`       預期（${wanted?.records ?? 0} 筆）${wanted?.sha256 ?? "無資料"}`);
}

function checkGroups(title, actual, wanted) {
  console.log(`\n${title}`);
  for (const key of new Set([...Object.keys(wanted), ...Object.keys(actual)])) {
    checkDigest(key, actual[key]?.export(), wanted[key]);
  }
}

function checkNamedCases(lang, cases) {
  console.log(`\n[${lang}] 具名案例`);
  for (const [name, { answers, amount, result: wanted }] of Object.entries(cases)) {
    const actual = engines[lang].assess(answers, amount);
    const wrong = [...new Set([...Object.keys(wanted), ...Object.keys(actual)])].filter(
      (key) => canonical(actual[key] ?? null) !== canonical(wanted[key] ?? null),
    );
    const levels = `${wanted.score_level.name} → ${wanted.risk_level.name}`;
    check(!wrong.length, `${name}：${wanted.score} 分，${levels}`);
    for (const key of wrong) {
      console.log(`       ${key}\n         預期 ${canonical(wanted[key] ?? null)}`);
      console.log(`         實際 ${canonical(actual[key] ?? null)}`);
    }
  }
}

function checkErrorCases(lang, cases) {
  console.log(`\n[${lang}] 不合法的輸入`);
  for (const [name, { answers, amount, error }] of Object.entries(cases)) {
    let message = "沒有拋出錯誤";
    try {
      engines[lang].assess(answers, amount);
    } catch (e) {
      message = e.message;
    }
    check(message === error, `${name}：${message}`);
    if (message !== error) console.log(`       預期 ${error}`);
  }
}

const { combinations, mismatches, digests } = runAll();
const amounts = expected.amounts.map((amount) => amount ?? "不填").join("、");
const total = combinations * expected.amounts.length * langs.length;
console.log(
  `窮舉 ${combinations.toLocaleString("en-US")} 組作答 × ${expected.amounts.length} 種金額（${amounts}）` +
    ` × ${langs.length} 種語言（${langs.join("、")}）= ${total.toLocaleString("en-US")} 筆`,
);

console.log("\n語言之間");
const compared = combinations * expected.amounts.length;
check(!mismatches, `分數、等級、比例與金額相同（${compared} 筆，不同 ${mismatches} 筆）`);

for (const lang of langs) {
  const wanted = expected.languages[lang];
  console.log(`\n[${lang}] 題目與選項`);
  check(canonical(engines[lang].questions) === canonical(wanted.questions), "questions");
  console.log(`\n[${lang}] 總體 digest`);
  checkDigest("overall", digests[lang].overall.export(), wanted.digests.overall);
  for (const [group, title] of [
    ["by_risk_level", "依 risk_level 分組"],
    ["by_triggers", "依觸發的否決條件分組"],
  ]) {
    checkGroups(`[${lang}] ${title}`, digests[lang][group], wanted.digests[group]);
  }
  checkNamedCases(lang, wanted.named_cases);
  checkErrorCases(lang, wanted.error_cases);
}

console.log(failures ? `\n不一致：${failures} 項` : "\n全部一致");
process.exitCode = failures ? 1 : 0;
