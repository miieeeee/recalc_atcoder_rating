import {
  RECALC_START,
  applyRecalculatedData,
  ratingColor,
} from "./rating.mjs";

const API_BASE = "https://kenkoooo.com/atcoder/proxy/users";
const DATA_BASE = "./data";
const USER_PATTERN = /^[A-Za-z0-9_]{1,32}$/;

const form = document.querySelector("#search-form");
const input = document.querySelector("#username");
const submitButton = document.querySelector("#submit-button");
const statusBox = document.querySelector("#status");
const emptyState = document.querySelector("#empty-state");
const result = document.querySelector("#result");
const recent = document.querySelector("#recent-searches");
const chart = document.querySelector("#rating-chart");
const tableBody = document.querySelector("#history-body");
const chartDescription = document.querySelector("#chart-description");

let displayedRows = [];

function formatDate(value) {
  return new Intl.DateTimeFormat("ja-JP", {
    year: "numeric",
    month: "short",
    day: "numeric",
  }).format(new Date(value));
}

function signed(value) {
  return value > 0 ? `+${value}` : String(value);
}

function setStatus(kind, message) {
  statusBox.className = `status ${kind}`;
  statusBox.textContent = message;
  statusBox.hidden = !message;
}

function setLoading(loading) {
  input.disabled = loading;
  submitButton.disabled = loading;
  submitButton.querySelector("span").textContent = loading ? "計算中…" : "再計算する";
  submitButton.classList.toggle("loading", loading);
}

function getRecentUsers() {
  try {
    return JSON.parse(localStorage.getItem("recent-atcoder-users") || "[]");
  } catch {
    return [];
  }
}

function saveRecentUser(user) {
  const users = [user, ...getRecentUsers().filter((item) => item !== user)].slice(0, 5);
  localStorage.setItem("recent-atcoder-users", JSON.stringify(users));
  renderRecentUsers();
}

function renderRecentUsers() {
  const users = getRecentUsers();
  recent.replaceChildren();
  if (!users.length) return;
  const label = document.createElement("span");
  label.textContent = "最近の検索";
  label.className = "recent-label";
  recent.append(label);
  for (const user of users) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = user;
    button.addEventListener("click", () => search(user));
    recent.append(button);
  }
}

async function fetchHistory(user) {
  const response = await fetch(`${API_BASE}/${encodeURIComponent(user)}/history/json`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    if (response.status === 404) throw new Error("ユーザーが見つかりませんでした。");
    throw new Error(`履歴を取得できませんでした（HTTP ${response.status}）。`);
  }
  const data = await response.json();
  if (!Array.isArray(data)) throw new Error("履歴データの形式を確認できませんでした。");
  return data;
}

function dataShard(user) {
  const first = user.slice(0, 1).toLowerCase();
  return /^[a-z0-9]$/.test(first) ? first : "_";
}

async function fetchRecalculatedUser(user) {
  const manifestResponse = await fetch(`${DATA_BASE}/manifest.json`, { cache: "no-cache" });
  if (!manifestResponse.ok) {
    throw new Error("再計算データを準備中です。しばらくしてから再度お試しください。");
  }
  const manifest = await manifestResponse.json();
  const shard = dataShard(user);
  if (!manifest.shards.includes(shard)) return { records: [], manifest };
  const response = await fetch(`${DATA_BASE}/users-${shard}.json`);
  if (!response.ok) throw new Error("再計算データの取得に失敗しました。");
  const users = await response.json();
  const canonical = Object.keys(users).find((name) => name.toLowerCase() === user.toLowerCase());
  return { records: canonical ? users[canonical] : [], manifest };
}

function renderSummary(user, rows) {
  const latest = rows.at(-1);
  const targetRows = rows.filter((row) => row.IsRecalculationPeriod);
  const latestTarget = targetRows.at(-1);
  document.querySelector("#result-user").textContent = user;
  document.querySelector("#result-user-link").href = `https://atcoder.jp/users/${encodeURIComponent(user)}`;
  document.querySelector("#current-rating").textContent = latest.RecalculatedRating.toLocaleString("ja-JP");
  document.querySelector("#current-rating").style.color = ratingColor(latest.RecalculatedRating);
  document.querySelector("#official-rating").textContent = Number(latest.NewRating).toLocaleString("ja-JP");
  document.querySelector("#rating-difference").textContent = signed(latest.Difference);
  document.querySelector("#rating-difference").className = `metric-value difference ${latest.Difference > 0 ? "positive" : latest.Difference < 0 ? "negative" : "neutral"}`;
  document.querySelector("#contest-count").textContent = rows.length.toLocaleString("ja-JP");
  document.querySelector("#target-count").textContent = targetRows.length.toLocaleString("ja-JP");
  document.querySelector("#latest-contest").textContent = latestTarget?.ContestName || "対象コンテストなし";
  document.querySelector("#latest-contest-date").textContent = latestTarget ? formatDate(latestTarget.StartTime) : "ABC430以降の参加記録はありません";
}

function renderTable(rows) {
  tableBody.replaceChildren();
  const visible = [...rows].reverse();
  for (const row of visible) {
    const tr = document.createElement("tr");
    if (row.IsRecalculationPeriod) tr.classList.add("target-row");

    const contestCell = document.createElement("td");
    const contest = document.createElement("a");
    const contestId = String(row.ContestScreenName).split(".")[0];
    contest.href = `https://atcoder.jp/contests/${encodeURIComponent(contestId)}`;
    contest.target = "_blank";
    contest.rel = "noreferrer";
    contest.textContent = row.ContestName;
    const date = document.createElement("small");
    date.textContent = formatDate(row.StartTime);
    contestCell.append(contest, date);

    const performanceCell = document.createElement("td");
    const originalPerformance = Number(row.Performance);
    const recalculatedPerformance = Number(row.RecalculatedPerformance);
    performanceCell.textContent = originalPerformance === recalculatedPerformance
      ? originalPerformance.toLocaleString("ja-JP")
      : `${originalPerformance.toLocaleString("ja-JP")} → ${recalculatedPerformance.toLocaleString("ja-JP")}`;
    if (row.PerformanceDifference > 0) performanceCell.classList.add("positive");
    if (row.PerformanceDifference < 0) performanceCell.classList.add("negative");
    const officialCell = document.createElement("td");
    officialCell.textContent = Number(row.NewRating).toLocaleString("ja-JP");
    const recalculatedCell = document.createElement("td");
    recalculatedCell.textContent = row.RecalculatedRating.toLocaleString("ja-JP");
    recalculatedCell.style.color = ratingColor(row.RecalculatedRating);
    const differenceCell = document.createElement("td");
    differenceCell.textContent = signed(row.Difference);
    differenceCell.className = row.Difference > 0 ? "positive" : row.Difference < 0 ? "negative" : "neutral";
    tr.append(contestCell, performanceCell, officialCell, recalculatedCell, differenceCell);
    tableBody.append(tr);
  }
}

function drawChart(rows) {
  const context = chart.getContext("2d");
  const rect = chart.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  const width = Math.max(rect.width, 320);
  const height = Math.max(rect.height, 280);
  chart.width = width * ratio;
  chart.height = height * ratio;
  context.scale(ratio, ratio);
  context.clearRect(0, 0, width, height);

  const padding = { top: 22, right: 18, bottom: 35, left: 54 };
  const graphWidth = width - padding.left - padding.right;
  const graphHeight = height - padding.top - padding.bottom;
  const maxRating = Math.max(400, ...rows.flatMap((row) => [Number(row.NewRating), row.RecalculatedRating]));
  const ceiling = Math.ceil((maxRating + 200) / 400) * 400;
  const x = (index) => padding.left + (rows.length === 1 ? graphWidth / 2 : (index / (rows.length - 1)) * graphWidth);
  const y = (rating) => padding.top + graphHeight - (rating / ceiling) * graphHeight;

  context.font = "12px system-ui, sans-serif";
  context.textAlign = "right";
  context.textBaseline = "middle";
  for (let rating = 0; rating <= ceiling; rating += 400) {
    const rowY = y(rating);
    context.strokeStyle = "rgba(148, 163, 184, .16)";
    context.lineWidth = 1;
    context.beginPath();
    context.moveTo(padding.left, rowY);
    context.lineTo(width - padding.right, rowY);
    context.stroke();
    context.fillStyle = "#8492a9";
    context.fillText(rating.toLocaleString("ja-JP"), padding.left - 9, rowY);
  }

  const startIndex = rows.findIndex((row) => row.IsRecalculationPeriod);
  if (startIndex >= 0) {
    const startX = x(startIndex);
    context.fillStyle = "rgba(34, 211, 238, .055)";
    context.fillRect(startX, padding.top, width - padding.right - startX, graphHeight);
    context.strokeStyle = "rgba(34, 211, 238, .5)";
    context.setLineDash([4, 5]);
    context.beginPath();
    context.moveTo(startX, padding.top);
    context.lineTo(startX, padding.top + graphHeight);
    context.stroke();
    context.setLineDash([]);
  }

  const line = (values, color, widthValue) => {
    context.strokeStyle = color;
    context.lineWidth = widthValue;
    context.lineJoin = "round";
    context.lineCap = "round";
    context.beginPath();
    values.forEach((value, index) => {
      if (index === 0) context.moveTo(x(index), y(value));
      else context.lineTo(x(index), y(value));
    });
    context.stroke();
  };
  line(rows.map((row) => Number(row.NewRating)), "rgba(148, 163, 184, .9)", 2);
  line(rows.map((row) => row.RecalculatedRating), "#22d3ee", 3);

  const dateIndexes = [...new Set([0, Math.floor((rows.length - 1) / 2), rows.length - 1])];
  context.fillStyle = "#8492a9";
  context.textAlign = "center";
  context.textBaseline = "top";
  for (const index of dateIndexes) {
    const date = new Date(rows[index].StartTime);
    context.fillText(`${date.getFullYear()}/${date.getMonth() + 1}`, x(index), height - padding.bottom + 12);
  }
  chartDescription.textContent = `${formatDate(rows[0].StartTime)}から${formatDate(rows.at(-1).StartTime)}まで。再集計レートは${rows.at(-1).RecalculatedRating}、公式レートは${rows.at(-1).NewRating}です。`;
}

function render(user, historyData, recalculated) {
  const rows = applyRecalculatedData(historyData, recalculated.records);
  if (!rows.length) throw new Error("Algorithm部門のrated参加履歴がありません。");
  const expected = rows.filter((row) => row.IsRecalculationPeriod);
  const missing = expected.filter((row) => !row.HasRecalculatedData);
  if (missing.length) {
    throw new Error("このユーザーの再計算データは更新待ちです。データ更新後に再度お試しください。");
  }
  displayedRows = rows;
  renderSummary(user, rows);
  renderTable(rows);
  drawChart(rows);
  const generated = new Date(recalculated.manifest.generatedAt);
  document.querySelector("#data-updated").textContent = `再計算データ更新: ${new Intl.DateTimeFormat("ja-JP", { dateStyle: "medium", timeStyle: "short" }).format(generated)}`;
  emptyState.hidden = true;
  result.hidden = false;
}

async function search(rawUser) {
  const user = rawUser.trim();
  input.value = user;
  if (!USER_PATTERN.test(user)) {
    setStatus("error", "ユーザー名は半角英数字とアンダースコア、32文字以内で入力してください。");
    input.focus();
    return;
  }
  setLoading(true);
  setStatus("loading-message", `${user} の公開履歴を取得しています…`);
  result.hidden = true;
  try {
    const [historyData, recalculated] = await Promise.all([
      fetchHistory(user),
      fetchRecalculatedUser(user),
    ]);
    render(user, historyData, recalculated);
    saveRecentUser(user);
    setStatus("success", `${user} のレートを再集計しました。`);
    const url = new URL(location.href);
    url.searchParams.set("user", user);
    window.history.replaceState(null, "", url);
  } catch (error) {
    emptyState.hidden = false;
    setStatus("error", error instanceof Error ? error.message : "計算中にエラーが発生しました。");
  } finally {
    setLoading(false);
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  search(input.value);
});

new ResizeObserver(() => {
  if (displayedRows.length) drawChart(displayedRows);
}).observe(chart);

renderRecentUsers();
const initialUser = new URL(location.href).searchParams.get("user");
if (initialUser) search(initialUser);

