// Calculator frontend: all calculations go through the backend API.
"use strict";

const display = document.getElementById("display");
const errorBox = document.getElementById("error");
const historyList = document.getElementById("history-list");
const refreshButton = document.getElementById("refresh-history");

let current = "0";
let justEvaluated = false;

function formatNumber(value) {
  const num = Number(value);
  if (!Number.isFinite(num)) return String(value);
  // Trim floating point noise like 0.30000000000000004
  return String(Math.round(num * 1e10) / 1e10);
}

function updateDisplay() {
  display.textContent = current;
}

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = false;
}

function clearError() {
  errorBox.textContent = "";
  errorBox.hidden = true;
}

function appendToken(token) {
  clearError();
  if (justEvaluated) {
    if (/[0-9.]/.test(token)) {
      current = "0";
    }
    justEvaluated = false;
  }
  if (current === "0" && /[0-9]/.test(token)) {
    current = token;
  } else if (current === "0" && token === ".") {
    current = "0.";
  } else {
    current += token;
  }
  updateDisplay();
}

function clearAll() {
  current = "0";
  justEvaluated = false;
  clearError();
  updateDisplay();
}

function backspace() {
  clearError();
  if (justEvaluated) return;
  current = current.length > 1 ? current.slice(0, -1) : "0";
  updateDisplay();
}

async function postJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data && data.detail ? data.detail : "Calculation failed";
    throw new Error(typeof detail === "string" ? detail : "Invalid input");
  }
  return data;
}

async function evaluate() {
  clearError();
  try {
    const data = await postJson("/calculate", { expression: current });
    current = formatNumber(data.result);
    justEvaluated = true;
    updateDisplay();
    loadHistory();
  } catch (err) {
    showError(err.message || "Could not evaluate this expression");
  }
}

async function loadHistory() {
  try {
    const response = await fetch("/history");
    if (!response.ok) throw new Error("History unavailable");
    const data = await response.json();
    renderHistory(data.history || []);
  } catch (err) {
    // Keep whatever is shown; silently ignore refresh failures.
  }
}

function renderHistory(entries) {
  historyList.innerHTML = "";
  if (entries.length === 0) {
    const li = document.createElement("li");
    li.className = "history-empty";
    li.textContent = "No calculations yet.";
    historyList.appendChild(li);
    return;
  }
  for (const entry of entries) {
    const li = document.createElement("li");
    const expr = document.createElement("span");
    expr.className = "expr";
    expr.textContent = entry.expression;
    const res = document.createElement("span");
    res.className = "res";
    res.textContent = "= " + formatNumber(entry.result);
    li.appendChild(expr);
    li.appendChild(res);
    historyList.appendChild(li);
  }
}

document.querySelectorAll(".key").forEach((button) => {
  button.addEventListener("click", () => {
    const key = button.dataset.key;
    const action = button.dataset.action;
    if (action === "clear") clearAll();
    else if (action === "backspace") backspace();
    else if (action === "equals") evaluate();
    else if (key) appendToken(key);
  });
});

document.addEventListener("keydown", (event) => {
  const key = event.key;
  if (/[0-9.]/.test(key) || ["+", "-", "*", "/", "(", ")"].includes(key)) {
    appendToken(key);
  } else if (key === "Enter" || key === "=") {
    event.preventDefault();
    evaluate();
  } else if (key === "Backspace") {
    backspace();
  } else if (key === "Escape") {
    clearAll();
  }
});

refreshButton.addEventListener("click", loadHistory);
loadHistory();