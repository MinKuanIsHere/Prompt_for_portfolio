import { assess, loadQuestionnaire } from "./api.js";

const TYPING_MS = 350;

const AMOUNT_STEP = {
  text: "要順便把配置比例換算成金額嗎？（選填，不影響評分）",
  options: [
    { label: "不用，看比例就好", amount: null },
    { label: "10 萬元", amount: 100_000 },
    { label: "50 萬元", amount: 500_000 },
    { label: "100 萬元", amount: 1_000_000 },
    { label: "500 萬元", amount: 5_000_000 },
    { label: "1,000 萬元", amount: 10_000_000 },
  ],
};

const $ = (id) => document.getElementById(id);
const log = $("log");
const dock = $("dock");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");

let questions = [];
let steps = []; // 所有題目，最後加上金額
let picks = []; // picks[i] 是 steps[i] 選的選項

const element = (tag, props, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
};

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// 固定 locale：數字格式跟著介面語言，不跟著瀏覽器設定。
const { format: formatNumber } = new Intl.NumberFormat("zh-TW");

const range = (min, max, unit = "") =>
  min === max
    ? `${formatNumber(min)}${unit}`
    : `${formatNumber(min)}${unit}–${formatNumber(max)}${unit}`;

// 對話區：每個 turn 是一題（題目加回答）或一份結果。
// 「回上一題」與「重新來一次」會移除 turn，進行中的流程發現自己的 turn 已不在畫面上就停止。

function addTurn() {
  const turn = element("div", { className: "turn" });
  log.append(turn);
  return turn;
}

// 捲到最新內容；內容比畫面長時停在這個 turn 的開頭，不把還沒讀的部分捲過去。
function scrollToLatest() {
  log.scrollTop = log.lastElementChild.offsetTop - 12;
}

function add(turn, node) {
  turn.append(node);
  scrollToLatest();
}

const bubble = (speaker, className, ...children) =>
  element(
    "div",
    { className: `bubble ${className}` },
    element("span", { className: "sr-only", textContent: `${speaker}：` }),
    ...children,
  );
const botBubble = (...children) => bubble("助理", "bot", ...children);
const userBubble = (text) => bubble("您", "user", text);

function typingDots() {
  const dots = element("div", { className: "bubble bot typing" }, ...[0, 1, 2].map(() => element("i")));
  dots.setAttribute("aria-hidden", "true");
  return dots;
}

/** 顯示一則助理訊息，content 可以是 Promise。turn 已被移除時回傳 false。 */
async function say(turn, content) {
  const animate = !reducedMotion.matches;
  const dots = typingDots();
  if (animate) add(turn, dots);
  let node;
  try {
    [node] = await Promise.all([content, animate && sleep(TYPING_MS)]);
  } finally {
    dots.remove();
  }
  if (!turn.isConnected) return false;
  add(turn, node);
  return true;
}

function offer(label, options, onPick) {
  const shownAt = performance.now();
  $("options").setAttribute("aria-label", label);
  $("options").replaceChildren(
    ...options.map((option) => {
      const button = element("button", { type: "button", textContent: option.label });
      button.addEventListener("click", (event) => {
        // 連點兩下時，第二下會落在剛換上的下一題選項，不能算數。
        if (event.detail > 1 && performance.now() - shownAt < 300) return;
        onPick(option);
      });
      return button;
    }),
  );
  $("options").classList.remove("waiting");
  scrollToLatest();
}

// 等待下一題時，選項隱藏但保留高度，版面才不會跳動。
function closeOptions({ keepSpace }) {
  dock.focus({ preventScroll: true });
  if (keepSpace) $("options").classList.add("waiting");
  else $("options").replaceChildren();
}

function updateControls() {
  $("back").disabled = picks.length === 0;
  $("restart").classList.toggle("primary", picks.length === steps.length);
  $("controls").hidden = false;
}

async function begin() {
  picks = [];
  log.replaceChildren();
  $("disclaimer").replaceChildren();
  closeOptions({ keepSpace: false });
  const turn = addTurn();
  try {
    if (!questions.length) {
      questions = await loadQuestionnaire();
      steps = [...questions, AMOUNT_STEP];
    }
  } catch (error) {
    await say(turn, botBubble(error.message));
    offer("載入失敗", [{ label: "再試一次" }], begin);
    return;
  }
  updateControls();
  const intro =
    "您好，我是風險屬性評估的問卷助理。我依照固定規則計分，不是 AI 對話，請直接點選下方的選項回答。\n" +
    `共 ${questions.length} 題，選錯了可以按「回上一題」。`;
  if (await say(turn, botBubble(intro))) ask();
}

function questionBubble(step) {
  const position = steps.indexOf(step) + 1;
  return botBubble(
    element("span", {
      className: "progress",
      textContent:
        position > questions.length ? "最後一步" : `第 ${position} 題，共 ${questions.length} 題`,
    }),
    element("span", { className: "question", textContent: step.text }),
  );
}

async function ask() {
  const step = steps[picks.length];
  if (await say(addTurn(), questionBubble(step))) offer(step.text, step.options, pick);
}

function pick(option) {
  picks.push(option);
  add(log.lastElementChild, userBubble(option.label));
  updateControls();
  const finished = picks.length === steps.length;
  closeOptions({ keepSpace: !finished });
  if (finished) showResult();
  else ask();
}

function back() {
  picks.pop();
  const step = steps[picks.length];
  log.lastElementChild.remove();
  log.lastElementChild.replaceChildren(questionBubble(step));
  $("disclaimer").replaceChildren();
  if (picks.length === 0) dock.focus({ preventScroll: true });
  updateControls();
  offer(step.text, step.options, pick);
}

async function showResult() {
  const turn = addTurn();
  const answers = Object.fromEntries(questions.map(({ id }, i) => [id, picks[i].id]));
  let result;
  try {
    const pending = assess(answers, picks.at(-1).amount);
    if (!(await say(turn, pending.then(levelBubble)))) return;
    result = await pending;
  } catch (error) {
    if (turn.isConnected && (await say(turn, botBubble(error.message)))) {
      offer("計算失敗", [{ label: "再試一次" }], () => {
        closeOptions({ keepSpace: false });
        turn.remove();
        showResult();
      });
    }
    return;
  }
  const messages = [
    ...(result.cap_notice ? [capBubble(result)] : []),
    allocationCard(result.allocation),
    ...result.advice.split("\n\n").map((paragraph) => botBubble(paragraph)),
  ];
  for (const message of messages) {
    if (!(await say(turn, message))) return;
  }
  $("disclaimer").replaceChildren(
    element("strong", { textContent: "免責聲明" }),
    element("p", { textContent: result.disclaimer }),
  );
  scrollToLatest();
}

const levelBubble = ({ score, score_level: scoreLevel, risk_level: level }) =>
  botBubble(
    element("h2", { textContent: `您的風險等級：${level.name}` }),
    `總分 ${score} 分（${scoreLevel.name}為 ${scoreLevel.min_score}–${scoreLevel.max_score} 分）`,
  );

function capBubble({ score_level: scoreLevel, risk_level: level, cap_notice: notice }) {
  const node = botBubble(
    element("strong", { textContent: `等級已調降：${scoreLevel.name} → ${level.name}` }),
    `\n${notice}`,
  );
  node.classList.add("cap");
  return node;
}

function allocationCard(allocation) {
  const card = $("result").content.firstElementChild.cloneNode(true);
  const hasAmount = allocation.some((item) => item.min_amount !== null);
  card.querySelector(".amount").hidden = !hasAmount;
  card.querySelector("tbody").append(
    ...allocation.map((item) => {
      const fill = element("span", { className: "fill" });
      fill.style.marginLeft = `${item.min_percent}%`;
      fill.style.width = `${item.max_percent - item.min_percent}%`;
      const row = element(
        "tr",
        {},
        element("th", { scope: "row", textContent: item.asset }),
        element(
          "td",
          {},
          range(item.min_percent, item.max_percent, "%"),
          element("span", { className: "bar" }, fill),
        ),
      );
      if (hasAmount) {
        row.append(
          element("td", { className: "amount", textContent: range(item.min_amount, item.max_amount) }),
        );
      }
      return row;
    }),
  );
  return card;
}

$("back").addEventListener("click", back);
$("restart").addEventListener("click", begin);
begin();
