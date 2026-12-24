/**
 * 規則引擎：app/ 的評分、封頂、配置與建議文字的 JS 版本。純函式，無 I/O。
 * 題庫、規則與各語言的文案來自 data.json（由 tools/export_data.py 產生）。
 * 修改邏輯時必須與 Python 同步，並執行 node tools/verify_engine.mjs 比對兩者。
 */

// 固定 locale：建議文字的數字格式不能隨瀏覽器設定改變，各語言都用逗號千分位。
const { format: formatAmount } = new Intl.NumberFormat("zh-TW");

/** 把 template 的 {name} 換成 values.name，規則同 Python 的 str.format（只支援單純的名稱）。 */
export const fill = (template, values) => template.replace(/\{(\w+)\}/g, (_, name) => values[name]);

// 外部輸入以跳脫形式放進錯誤訊息，格式比照 Python 的 repr。
const quote = (value) => `'${JSON.stringify(value).slice(1, -1)}'`;

const byId = (items, id) => items.find((item) => item.id === id);

/**
 * @param {object} data data.json 的內容
 * @param {string} lang data.texts 裡的語言代碼，只影響文字，不影響分數、等級與配置
 * @returns {{
 *   questions: {id: string, text: string, options: {id: string, label: string}[]}[],
 *   assess: (answers: Record<string, string>, amount?: number | null) => object,
 * }} assess 的回傳欄位同 POST /api/assess；輸入不合法時 throw Error，message 可直接顯示給使用者
 */
export function createEngine(data, lang) {
  const texts = data.texts[lang];

  const questionText = (id) => texts.questions[id].text;
  const optionText = (questionId, optionId) => texts.questions[questionId].options[optionId];
  const levelName = ({ id }) => texts.risk_levels[id].name;
  const publicLevel = (level) => ({ ...level, name: levelName(level) });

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
    if (problems.length) {
      const { invalid_request: template, problem_separator: separator } = texts.errors;
      throw new Error(fill(template, { problems: problems.join(separator) }));
    }
  }

  function totalScore(answers) {
    const { errors } = texts;
    const missing = data.questions.filter(({ id }) => !Object.hasOwn(answers, id));
    if (missing.length) {
      const listed = missing.map(({ id }) => questionText(id)).join(errors.question_separator);
      throw new Error(fill(errors.missing, { questions: listed }));
    }
    const unknown = Object.keys(answers).filter((id) => !byId(data.questions, id)).sort();
    if (unknown.length) {
      throw new Error(fill(errors.unknown_questions, { ids: `[${unknown.map(quote).join(", ")}]` }));
    }

    return data.questions.reduce((total, { id, options }) => {
      const option = byId(options, answers[id]);
      if (!option) {
        throw new Error(
          fill(errors.unknown_option, { question: questionText(id), answer: quote(answers[id]) }),
        );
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
    return {
      question_id: rule.question_id,
      question: questionText(rule.question_id),
      option_id: rule.option_id,
      answer: optionText(rule.question_id, rule.option_id),
      max_level: publicLevel(byId(data.risk_levels, rule.max_level_id)),
      decisive: rule.max_level_id === finalLevel.id,
    };
  }

  /** 給使用者看的降級說明，多條觸發時以換行分項；未降級時為 null。 */
  function capNotice(score, scoreLevel, finalLevel, reasons) {
    if (!reasons.length) return null;
    const templates = texts.cap_notice;
    const total = { score, score_level: levelName(scoreLevel) };
    const level = levelName(finalLevel);
    const describe = ({ question, answer, max_level }) => ({
      question,
      answer,
      max_level: max_level.name,
    });

    if (reasons.length === 1) {
      return fill(templates.single, { ...total, ...describe(reasons[0]), level });
    }

    const deciding = reasons.filter((r) => r.decisive);
    const capsDiffer = deciding.length < reasons.length;
    const items = reasons.map((r) =>
      fill(capsDiffer && r.decisive ? templates.item_applied : templates.item, describe(r)),
    );
    const answers = deciding
      .map(({ answer }) => fill(templates.quoted_answer, { answer }))
      .join(templates.answer_separator);
    return [
      fill(templates.multiple, { ...total, count: items.length }),
      ...items,
      capsDiffer
        ? fill(templates.caps_differ, { answers, level })
        : fill(templates.caps_equal, { level }),
    ].join("\n");
  }

  function allocate(levelId, amount) {
    const share = (percent) => (amount === null ? null : Math.floor((amount * percent) / 100));
    return data.allocations
      .find(({ level_id }) => level_id === levelId)
      .ranges.map((range) => ({
        ...range,
        asset: texts.assets[range.asset],
        min_amount: share(range.min_percent),
        max_amount: share(range.max_percent),
      }));
  }

  function buildAdvice(level, score, scoreLevel, allocation, answers) {
    const templates = texts.advice;
    const summary = level.id === scoreLevel.id ? templates.summary : templates.summary_capped;
    const chosen = new Set(Object.entries(answers).map(([id, option]) => `${id}=${option}`));
    return [
      fill(summary, {
        score,
        score_level: levelName(scoreLevel),
        level: levelName(level),
        description: texts.risk_levels[level.id].description,
      }),
      fill(templates.allocation, {
        items: allocation.map(describeRange).join(templates.item_separator),
      }),
      ...Object.keys(texts.notes)
        .filter((key) => chosen.has(key))
        .map((key) => texts.notes[key]),
    ].join("\n\n");
  }

  function describeRange({ asset, min_percent: min, max_percent: max, min_amount, max_amount }) {
    const templates = texts.advice;
    if (max === 0) return fill(templates.item_none, { asset });
    if (min_amount === null) return fill(templates.item, { asset, min, max });
    return fill(templates.item_amount, {
      asset,
      min,
      max,
      min_amount: formatAmount(min_amount),
      max_amount: formatAmount(max_amount),
    });
  }

  return {
    questions: data.questions.map(({ id, options }) => ({
      id,
      text: questionText(id),
      options: options.map((option) => ({ id: option.id, label: optionText(id, option.id) })),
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
        disclaimer: texts.disclaimer,
      };
    },
  };
}
