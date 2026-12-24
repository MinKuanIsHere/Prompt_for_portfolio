import { assess, loadQuestionnaire } from "./api.js";
import { fill } from "./engine.js";
import { initialLang, readBoot, rememberLang } from "./lang.js";

const TYPING_MS = 350;

const $ = (id) => document.getElementById(id);
const log = $("log");
const dock = $("dock");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");

const boot = readBoot();
let lang = initialLang(boot);
let t = {}; // 目前語言的介面文字
let questions = [];
let steps = []; // 所有題目，最後加上金額
let picks = []; // picks[i] 是 steps[i] 選的選項 id，與語言無關

const element = (tag, props, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
};

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// 固定 locale：數字格式不跟著瀏覽器設定，各語言都用逗號千分位。
const { format: formatNumber } = new Intl.NumberFormat("zh-TW");

const range = (min, max, unit = "") =>
  min === max
    ? `${formatNumber(min)}${unit}`
    : `${formatNumber(min)}${unit}–${formatNumber(max)}${unit}`;

const pickedOption = (i) => steps[i].options.find(({ id }) => id === picks[i]);

// data-text 是內容、data-label 是 aria-label，值都是介面文字的 key；還沒載入的 key 先略過。
function applyTexts(root) {
  for (const node of root.querySelectorAll("[data-text]")) {
    node.textContent = t[node.dataset.text] ?? node.textContent;
  }
  for (const node of root.querySelectorAll("[data-label]")) {
    const label = t[node.dataset.label];
    if (label) node.setAttribute("aria-label", label);
  }
}

function setTexts(texts) {
  t = texts;
  document.documentElement.lang = lang;
  document.title = t.title;
  applyTexts(document);
}

// 對話區：每個 turn 是一題（題目加回答）或一份結果。
// 「回上一題」、「重新來一次」與切換語言會移除 turn，進行中的流程發現自己的 turn 已不在畫面上就停止。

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
    element("span", { className: "sr-only", textContent: speaker }),
    ...children,
  );
const botBubble = (...children) => bubble(t.assistant, "bot", ...children);
const userBubble = (text) => bubble(t.you, "user", text);

function typingDots() {
  const dots = element("div", { className: "bubble bot typing" }, ...[0, 1, 2].map(() => element("i")));
  dots.setAttribute("aria-hidden", "true");
  return dots;
}

/** 顯示一則助理訊息，content 可以是 Promise。turn 已被移除時回傳 false。 */
async function say(turn, content, { typing = true } = {}) {
  const animate = typing && !reducedMotion.matches;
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
  if (keepSpace) {
    $("options").classList.add("waiting");
  } else {
    $("options").replaceChildren();
    $("options").removeAttribute("aria-label");
  }
}

function updateControls() {
  $("back").disabled = picks.length === 0;
  $("restart").classList.toggle("primary", picks.length === steps.length);
  $("controls").hidden = false;
}

function begin() {
  picks = [];
  dock.focus({ preventScroll: true });
  closeOptions({ keepSpace: false });
  resume();
}

/** 用目前的語言重建整段對話，再從 picks 的進度接下去。 */
async function resume() {
  setTexts(boot.texts[lang]);
  log.replaceChildren();
  $("disclaimer").replaceChildren();
  $("controls").hidden = true;
  const turn = addTurn();
  let questionnaire;
  try {
    questionnaire = await loadQuestionnaire(lang);
  } catch (error) {
    if (!turn.isConnected || !(await say(turn, botBubble(error.message)))) return;
    offer(t.load_failed, [{ label: t.retry }], () => {
      dock.focus({ preventScroll: true });
      closeOptions({ keepSpace: false });
      resume();
    });
    return;
  }
  if (!turn.isConnected) return;

  setTexts(questionnaire.texts);
  questions = questionnaire.questions;
  steps = [...questions, questionnaire.amountStep];
  updateControls();
  const intro = botBubble(fill(t.intro, { count: questions.length }));
  if (!picks.length) {
    if (await say(turn, intro)) ask();
    return;
  }
  turn.append(intro);
  picks.forEach((_, i) => {
    addTurn().append(questionBubble(steps[i]), userBubble(pickedOption(i).label));
  });
  // 重建的舊對話不必由螢幕閱讀器再唸一次，只唸接下來的新內容。
  for (const past of log.children) past.setAttribute("aria-live", "off");
  if (picks.length === steps.length) showResult({ typing: false });
  else ask({ typing: false });
}

function switchLang(next) {
  lang = next;
  rememberLang(lang);
  markCurrentLang();
  closeOptions({ keepSpace: picks.length < steps.length });
  resume();
}

function markCurrentLang() {
  for (const button of $("languages").children) {
    button.setAttribute("aria-pressed", String(button.lang === lang));
  }
}

function questionBubble(step) {
  const position = steps.indexOf(step) + 1;
  return botBubble(
    element("span", {
      className: "progress",
      textContent:
        position > questions.length
          ? t.last_step
          : fill(t.progress, { position, count: questions.length }),
    }),
    element("span", { className: "question", textContent: step.text }),
  );
}

async function ask(how) {
  const step = steps[picks.length];
  if (await say(addTurn(), questionBubble(step), how)) offer(step.text, step.options, pick);
}

function pick(option) {
  picks.push(option.id);
  add(log.lastElementChild, userBubble(option.label));
  updateControls();
  const finished = picks.length === steps.length;
  dock.focus({ preventScroll: true });
  closeOptions({ keepSpace: !finished });
  if (finished) showResult();
  else ask();
}

function back() {
  picks.pop();
  const step = steps[picks.length];
  log.lastElementChild.remove();
  const turn = log.lastElementChild;
  turn.removeAttribute("aria-live");
  turn.replaceChildren(questionBubble(step));
  $("disclaimer").replaceChildren();
  if (picks.length === 0) dock.focus({ preventScroll: true });
  updateControls();
  offer(step.text, step.options, pick);
}

async function showResult(how) {
  const turn = addTurn();
  const answers = Object.fromEntries(questions.map(({ id }, i) => [id, picks[i]]));
  let result;
  try {
    const pending = assess(answers, pickedOption(questions.length).amount, lang);
    if (!(await say(turn, pending.then(levelBubble), how))) return;
    result = await pending;
  } catch (error) {
    if (turn.isConnected && (await say(turn, botBubble(error.message), how))) {
      offer(t.assess_failed, [{ label: t.retry }], () => {
        dock.focus({ preventScroll: true });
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
    if (!(await say(turn, message, how))) return;
  }
  $("disclaimer").replaceChildren(
    element("strong", { textContent: t.disclaimer }),
    element("p", { textContent: result.disclaimer }),
  );
  scrollToLatest();
}

const levelBubble = ({ score, score_level: scoreLevel, risk_level: level }) =>
  botBubble(
    element("h2", { textContent: fill(t.level, { level: level.name }) }),
    fill(t.score, {
      score,
      level: scoreLevel.name,
      min: scoreLevel.min_score,
      max: scoreLevel.max_score,
    }),
  );

function capBubble({ score_level: scoreLevel, risk_level: level, cap_notice: notice }) {
  const node = botBubble(
    element("strong", {
      textContent: fill(t.capped, { score_level: scoreLevel.name, level: level.name }),
    }),
    `\n${notice}`,
  );
  node.classList.add("cap");
  return node;
}

function allocationCard(allocation) {
  const card = $("result").content.cloneNode(true);
  applyTexts(card);
  const hasAmount = allocation.some((item) => item.min_amount !== null);
  card.querySelector(".amount").hidden = !hasAmount;
  card.querySelector("tbody").append(
    ...allocation.map((item) => {
      const fillBar = element("span", { className: "fill" });
      fillBar.style.marginLeft = `${item.min_percent}%`;
      fillBar.style.width = `${item.max_percent - item.min_percent}%`;
      const row = element(
        "tr",
        {},
        element("th", { scope: "row", textContent: item.asset }),
        element(
          "td",
          {},
          range(item.min_percent, item.max_percent, "%"),
          element("span", { className: "bar" }, fillBar),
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

$("languages").append(
  ...Object.entries(boot.languages).map(([code, name]) => {
    const button = element("button", { type: "button", lang: code, textContent: name });
    button.addEventListener("click", () => code !== lang && switchLang(code));
    return button;
  }),
);
markCurrentLang();
$("back").addEventListener("click", back);
$("restart").addEventListener("click", begin);
begin();
