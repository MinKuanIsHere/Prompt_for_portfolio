/**
 * 規則引擎：app/ 的評分、封頂、配置與建議文字的 JS 版本。純函式，無 I/O。
 * 題庫與規則來自 data.json（由 tools/export_data.py 產生）。
 * 修改邏輯時必須與 Python 同步，並執行 node tools/verify_engine.mjs 比對兩者。
 */

// 固定 locale：建議文字不能隨瀏覽器語言改變。
const { format: formatAmount } = new Intl.NumberFormat("zh-TW");

// 外部輸入以跳脫形式放進錯誤訊息，格式比照 Python 的 repr。
const quote = (value) => `'${JSON.stringify(value).slice(1, -1)}'`;

const byId = (items, id) => items.find((item) => item.id === id);

/**
 * @param {object} data data.json 的內容
 * @returns {{
 *   questions: {id: string, text: string, options: {id: string, label: string}[]}[],
 *   assess: (answers: Record<string, string>, amount?: number | null) => object,
 * }} assess 的回傳欄位同 POST /api/assess；輸入不合法時 throw Error，message 可直接顯示給使用者
 */
export function createEngine(data) {
  function checkRequest(answers, amount) {
    const problems = [];
    if (answers === null || typeof answers !== "object" || Array.isArray(answers)) {
      problems.push("body.answers: Input should be a valid dictionary");
    } else {
      for (const [id, answer] of Object.entries(answers)) {
        if (typeof answer !== "string") {
          problems.push(`body.answers.${id}: Input should be a valid string`);
        }
      }
    }
    if (amount !== null) {
      if (!Number.isInteger(amount)) {
        problems.push("body.amount: Input should be a valid integer");
      } else if (amount <= 0) {
        problems.push("body.amount: Input should be greater than 0");
      } else if (amount > data.max_amount) {
        problems.push(`body.amount: Input should be less than or equal to ${data.max_amount}`);
      }
    }
    if (problems.length) throw new Error(`請求格式不正確：${problems.join("；")}`);
  }

  function totalScore(answers) {
    const missing = data.questions.filter(({ id }) => !Object.hasOwn(answers, id));
    if (missing.length) {
      throw new Error(`尚未作答：${missing.map(({ text }) => text).join("、")}`);
    }
    const unknown = Object.keys(answers).filter((id) => !byId(data.questions, id)).sort();
    if (unknown.length) throw new Error(`未知的題目：[${unknown.map(quote).join(", ")}]`);

    return data.questions.reduce((total, question) => {
      const option = byId(question.options, answers[question.id]);
      if (!option) {
        throw new Error(`「${question.text}」沒有 ${quote(answers[question.id])} 這個選項`);
      }
      return total + option.score;
    }, 0);
  }

  function riskLevel(score) {
    const level = data.risk_levels.find((l) => l.min_score <= score && score <= l.max_score);
    if (!level) throw new Error(`分數 ${score} 不在任何風險等級的區間內`);
    return level;
  }

  function applyCaps(level, answers) {
    const triggered = data.cap_rules.filter(
      (rule) => answers[rule.question_id] === rule.option_id,
    );
    const capped = triggered
      .map((rule) => byId(data.risk_levels, rule.max_level_id))
      .reduce((lowest, cap) => (cap.min_score < lowest.min_score ? cap : lowest), level);
    if (capped.id === level.id) return { level, reasons: [] };
    return { level: capped, reasons: triggered.map((rule) => capReason(rule, capped)) };
  }

  function capReason(rule, finalLevel) {
    const question = byId(data.questions, rule.question_id);
    return {
      question_id: question.id,
      question: question.text,
      option_id: rule.option_id,
      answer: byId(question.options, rule.option_id).label,
      max_level: publicLevel(byId(data.risk_levels, rule.max_level_id)),
      decisive: rule.max_level_id === finalLevel.id,
    };
  }

  function allocate(levelId, amount) {
    const share = (percent) => (amount === null ? null : Math.floor((amount * percent) / 100));
    return data.allocations
      .find(({ level_id }) => level_id === levelId)
      .ranges.map((range) => ({
        ...range,
        min_amount: share(range.min_percent),
        max_amount: share(range.max_percent),
      }));
  }

  function buildAdvice(level, score, scoreLevel, allocation, answers) {
    // 等級說明寫的是「您願意／可以接受…」，降級的人未必如此，所以標明是通用說明。
    const result =
      level.id === scoreLevel.id
        ? `屬於「${level.name}」。`
        : `原屬「${scoreLevel.name}」，依您的回答調整為「${level.name}」。` +
          `以下是「${level.name}」的通用說明，不一定符合您的每項回答：`;
    return [
      `您的總分是 ${score} 分，${result}${level.description}`,
      `可以參考的配置方向：${allocation.map(describeRange).join("；")}。`,
      ...data.notes
        .filter((note) => answers[note.question_id] === note.option_id)
        .map((note) => note.text),
    ].join("\n\n");
  }

  return {
    questions: data.questions.map(({ id, text, options }) => ({
      id,
      text,
      options: options.map(({ id, label }) => ({ id, label })),
    })),

    assess(answers, amount = null) {
      checkRequest(answers, amount);
      const score = totalScore(answers);
      const scoreLevel = riskLevel(score);
      const { level, reasons } = applyCaps(scoreLevel, answers);
      const allocation = allocate(level.id, amount);
      return {
        score,
        score_level: publicLevel(scoreLevel),
        risk_level: publicLevel(level),
        cap_reasons: reasons,
        cap_notice: capNotice(score, scoreLevel, level, reasons),
        allocation,
        advice: buildAdvice(level, score, scoreLevel, allocation, answers),
        disclaimer: data.disclaimer,
      };
    },
  };
}

const publicLevel = ({ id, name, min_score, max_score }) => ({ id, name, min_score, max_score });

/** 給使用者看的降級說明，多條觸發時以換行分項；未降級時為 null。 */
function capNotice(score, scoreLevel, level, reasons) {
  if (!reasons.length) return null;
  const intro = `您的總分是 ${score} 分（${scoreLevel.name}），但您`;
  const outcome = `因此我們將您的風險屬性調整為「${level.name}」。`;

  if (reasons.length === 1) {
    const [r] = reasons;
    return (
      `${intro}在「${r.question}」回答「${r.answer}」，` +
      `這項回答的等級上限是「${r.max_level.name}」，${outcome}`
    );
  }

  const deciding = reasons.filter((r) => r.decisive);
  const capsDiffer = deciding.length < reasons.length;
  const items = reasons.map(
    (r) =>
      `・「${r.question}」回答「${r.answer}」：最高「${r.max_level.name}」` +
      (capsDiffer && r.decisive ? "（採用）" : ""),
  );
  const explanation = capsDiffer
    ? `上限不同時採用最低的一個。最低的上限來自${deciding.map((r) => `「${r.answer}」`).join("與")}，`
    : `這些回答的上限都是「${level.name}」，`;
  return [
    `${intro}有 ${items.length} 項回答各自設有等級上限：`,
    ...items,
    explanation + outcome,
  ].join("\n");
}

function describeRange({ asset, min_percent, max_percent, min_amount, max_amount }) {
  if (max_percent === 0) return `${asset}不配置`;
  const text = `${asset} ${min_percent}%–${max_percent}%`;
  return min_amount === null
    ? text
    : `${text}（約 ${formatAmount(min_amount)}–${formatAmount(max_amount)} 元）`;
}
