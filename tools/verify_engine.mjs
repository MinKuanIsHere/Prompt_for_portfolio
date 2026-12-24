/**
 * 用 JS 引擎跑完所有作答組合，與 Python 產生的 tests/engine_expected.json 比對。
 * 執行：node tools/verify_engine.mjs（只用 Node 內建模組）。有任何不符時 exit code 為 1。
 * 順序與序列化規則見 README「JS 與 Python 的一致性比對」；與 export_expected.py 必須同步修改。
 */

import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";

import { createEngine } from "../static/engine.js";

const readJson = async (path) => JSON.parse(await readFile(new URL(path, import.meta.url), "utf8"));
const data = await readJson("../static/data.json");
const expected = await readJson("../tests/engine_expected.json");
const engine = createEngine(data);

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
  const overall = new Digest();
  const groups = { by_risk_level: {}, by_triggers: {} };
  for (const answers of allAnswers()) {
    combinations += 1;
    for (const amount of expected.amounts) {
      const result = engine.assess(answers, amount);
      const line = Buffer.from(`${canonical({ answers, amount, result })}\n`);
      overall.add(line);
      (groups.by_risk_level[result.risk_level.id] ??= new Digest()).add(line);
      (groups.by_triggers[triggerKey(answers)] ??= new Digest()).add(line);
    }
  }
  return { combinations, overall, groups };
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

const { combinations, overall, groups } = runAll();
console.log(
  `窮舉 ${combinations.toLocaleString("en-US")} 組作答 × ${expected.amounts.length} 種金額` +
    `（${expected.amounts.map((amount) => amount ?? "不填").join("、")}）\n\n總體 digest`,
);
checkDigest("overall", overall.export(), expected.digests.overall);
checkGroups("依 risk_level 分組", groups.by_risk_level, expected.digests.by_risk_level);
checkGroups("依觸發的否決條件分組", groups.by_triggers, expected.digests.by_triggers);

console.log("\n具名案例");
for (const [name, { answers, amount, result: wanted }] of Object.entries(expected.named_cases)) {
  const actual = engine.assess(answers, amount);
  const wrong = [...new Set([...Object.keys(wanted), ...Object.keys(actual)])].filter(
    (key) => canonical(actual[key] ?? null) !== canonical(wanted[key] ?? null),
  );
  check(!wrong.length, `${name}：${wanted.score} 分，${wanted.score_level.name} → ${wanted.risk_level.name}`);
  for (const key of wrong) {
    console.log(`       ${key}\n         預期 ${canonical(wanted[key] ?? null)}`);
    console.log(`         實際 ${canonical(actual[key] ?? null)}`);
  }
}

console.log("\n不合法的輸入");
for (const [name, { answers, amount, error }] of Object.entries(expected.error_cases)) {
  let message = "沒有拋出錯誤";
  try {
    engine.assess(answers, amount);
  } catch (e) {
    message = e.message;
  }
  check(message === error, `${name}：${message}`);
  if (message !== error) console.log(`       預期 ${error}`);
}

console.log(failures ? `\n不一致：${failures} 項` : "\n全部一致");
process.exitCode = failures ? 1 : 0;
