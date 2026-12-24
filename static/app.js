const $ = (id) => document.getElementById(id);

const element = (tag, props, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
};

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

function renderQuestion({ id, text, options }, index) {
  return element(
    "fieldset",
    {},
    element("legend", { textContent: `${index + 1}. ${text}` }),
    ...options.map((option) =>
      element(
        "label",
        { className: "option" },
        element("input", { type: "radio", name: id, value: option.id, required: true }),
        element("span", { textContent: option.label }),
      ),
    ),
  );
}

const range = (min, max, unit = "") =>
  min === max
    ? `${min.toLocaleString()}${unit}`
    : `${min.toLocaleString()}${unit}–${max.toLocaleString()}${unit}`;

function renderResult({
  score,
  score_level: scoreLevel,
  risk_level: level,
  cap_notice: capNotice,
  allocation,
  advice,
  disclaimer,
}) {
  const hasAmount = allocation.some((item) => item.min_amount !== null);
  $("level").textContent = level.name;
  $("score").textContent = `總分 ${score} 分（${scoreLevel.name}為 ${scoreLevel.min_score}–${scoreLevel.max_score} 分）`;
  $("cap-notice").textContent = capNotice ?? "";
  $("cap-notice").hidden = !capNotice;
  $("amount-heading").hidden = !hasAmount;
  $("allocation").replaceChildren(
    ...allocation.map((item) => {
      const row = element(
        "tr",
        {},
        element("td", { textContent: item.asset }),
        element("td", { textContent: range(item.min_percent, item.max_percent, "%") }),
      );
      if (hasAmount) {
        row.append(element("td", { textContent: range(item.min_amount, item.max_amount) }));
      }
      return row;
    }),
  );
  $("advice").textContent = advice;
  $("disclaimer").textContent = disclaimer;
  $("result").hidden = false;
  $("result").focus({ preventScroll: true });
  $("result").scrollIntoView();
}

// 修改答案後，舊結果已不適用。
$("form").addEventListener("input", () => {
  $("result").hidden = true;
});

$("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const answers = Object.fromEntries(new FormData($("form")));
  const amount = $("amount").value;
  $("message").textContent = "";
  $("result").hidden = true;
  $("submit").disabled = true;
  try {
    renderResult(
      await request("/api/assess", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers, amount: amount ? Number(amount) : null }),
      }),
    );
  } catch (error) {
    $("message").textContent = error.message;
  } finally {
    $("submit").disabled = false;
  }
});

request("/api/questionnaire")
  .then(({ questions }) => {
    $("questions").replaceChildren(...questions.map(renderQuestion));
    $("form").hidden = false;
  })
  .catch((error) => {
    $("message").textContent = error.message;
  });
