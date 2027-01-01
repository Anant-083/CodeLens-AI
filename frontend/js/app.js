const state = {
  findings: [],
  filter: "all",
  history: [],
};

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem("codelens-theme", theme);
  const button = $("#themeToggle");
  button.setAttribute("aria-label", theme === "dark" ? "Switch to light mode" : "Switch to dark mode");
  $('meta[name="theme-color"]').setAttribute("content", theme === "dark" ? "#111713" : "#f3f6f4");
}

function initializeTheme() {
  const saved = localStorage.getItem("codelens-theme");
  const preferred = window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  setTheme(saved || preferred);
}

function switchView(viewName) {
  $$(".nav-item").forEach((item) => {
    const active = item.dataset.view === viewName;
    item.classList.toggle("is-active", active);
    item.toggleAttribute("aria-current", active);
  });
  $$(".view").forEach((view) => {
    const active = view.dataset.viewPanel === viewName;
    view.classList.toggle("is-active", active);
    view.hidden = !active;
  });
  const titles = { analyze: "Analyze repository", history: "Analysis history", compare: "Compare analyses" };
  $("#pageTitle").textContent = titles[viewName];
  $(".sidebar").classList.remove("is-open");
  $("#mobileMenu").setAttribute("aria-expanded", "false");
  if (viewName === "history") loadHistory();
  if (viewName === "compare") loadHistory(true);
}

function formatDate(value) {
  const date = new Date(value);
  if (Number.isNaNaN(date.getTime())) return "Unknown date";
  return new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", year: "numeric" }).format(date);
}

function repositoryName(url) {
  try {
    const parts = new URL(url).pathname.split("/").filter(Boolean);
    return parts.slice(-2).join("/");
  } catch {
    return url;
  }
}

function setLoading(isLoading) {
  $("#loadingState").hidden = !isLoading;
  $("#analyzeButton").disabled = isLoading;
  $("#analyzeButton span").textContent = isLoading ? "Analyzing..." : "Analyze repository";
  if (isLoading) {
    $("#report").hidden = true;
    $("#errorState").hidden = true;
  }
}

function showError(title, message) {
  setLoading(false);
  $("#errorTitle").textContent = title;
  $("#errorMessage").textContent = message;
  $("#errorState").hidden = false;
  $("#report").hidden = true;
}

function severityClass(severity) {
  return String(severity || "LOW").toLowerCase();
}

function renderFindings() {
  const list = $("#findingsList");
  list.replaceChildren();
  const findings = state.filter === "all"
    ? state.findings
    : state.findings.filter((finding) => String(finding.severity).toUpperCase() === state.filter);

  $("#findingsEmpty").hidden = findings.length !== 0;
  findings.forEach((finding) => {
    const row = document.createElement("div");
    row.className = "finding-row";

    const severity = document.createElement("span");
    severity.className = `finding-severity ${severityClass(finding.severity)}`;
    severity.textContent = String(finding.severity || "LOW").toUpperCase();

    const main = document.createElement("div");
    main.className = "finding-main";
    const title = document.createElement("strong");
    title.textContent = finding.message || "Unnamed finding";
    const location = document.createElement("p");
    location.textContent = `${finding.file || "Unknown file"}:${finding.line || "?"}`;
    main.append(title, location);

    const code = document.createElement("span");
    code.className = "finding-code";
    code.textContent = finding.code || finding.tool || "Issue";

    const repositoryUrl = $("#repositoryUrlDisplay").textContent;
    const action = document.createElement("a");
    action.className = "finding-link";
    action.setAttribute("aria-label", `Open ${finding.file || "file"} at line ${finding.line || "unknown"} on GitHub`);
    action.title = `Open ${finding.file || "file"}:${finding.line || "?"} on GitHub`;
    action.target = "_blank";
    action.rel = "noreferrer";

    const normalizedUrl = repositoryUrl.replace(/\/+$/, "").replace(/\.git$/, "");
    const filePath = String(finding.file || "")
      .replace(/\\/g, "/")
      .split("/")
      .filter(Boolean)
      .map(encodeURIComponent)
      .join("/");
    const line = Number.parseInt(finding.line, 10);
    action.href = filePath
      ? `${normalizedUrl}/blob/HEAD/${filePath}${Number.isFinite(line) && line > 0 ? `#L${line}` : ""}`
      : normalizedUrl;
    action.innerHTML = '<span>Open</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 5h5v5M19 5l-8 8"/><path d="M19 14v4a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h4"/></svg>';

    row.append(severity, main, code, action);
    list.append(row);
  });
}

function renderReport(payload) {
  const report = payload.report;
  const scores = report.scores;
  const summary = report.summary;

  $("#projectName").textContent = report.project || repositoryName(payload.repository_url);
  $("#repositoryUrlDisplay").textContent = payload.repository_url;
  $("#overallGrade").textContent = scores.grade;
  $("#overallScore").textContent = scores.overall_score;
  $("#qualityScore").textContent = scores.quality_score;
  $("#securityScore").textContent = scores.security_score;
  $("#qualityBar").style.width = `${scores.quality_score}%`;
  $("#securityBar").style.width = `${scores.security_score}%`;
  $("#issueCount").textContent = summary.total_issues;

  const gradeRing = $("#gradeRing");
  const progress = Math.max(0, Math.min(100, scores.overall_score));
  gradeRing.style.borderTopColor = "var(--accent)";
  gradeRing.style.background = `conic-gradient(var(--accent) ${progress * 3.6}deg, var(--accent-soft) 0deg)`;
  gradeRing.style.border = "0";

  state.findings = report.findings || [];
  state.filter = "all";
  $$(".filter-chip").forEach((chip) => chip.classList.toggle("is-active", chip.dataset.filter === "all"));
  renderFindings();

  const ai = report.ai_analysis;
  $("#aiResult").hidden = !ai || ai.enabled === false;
  if (ai && ai.enabled !== false) {
    $("#aiExplanation").textContent = ai.explanation || ai.message || "";
  }

  $("#report").hidden = false;
  $("#report").scrollIntoView({ behavior: "smooth", block: "start" });
}

async function analyze(event) {
  event.preventDefault();

  const urlInput = $("#repositoryUrl");
  const url = urlInput.value.trim();
  $(".url-field").classList.remove("is-invalid");
  $("#formError").textContent = "";

  if (!/^https:\/\/github\.com\/[^/]+\/[^/]+\/?$/.test(url)) {
    $(".url-field").classList.add("is-invalid");
    $("#formError").textContent = "Enter a valid public GitHub repository URL.";
    urlInput.focus();
    return;
  }

  setLoading(true);
  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ github_url: url, use_ai: $("#useAi").checked }),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || "Repository analysis failed.");
    setLoading(false);
    renderReport(payload);
  } catch (error) {
    showError("We couldn't inspect this repository", error.message);
  }
}

function escapeDisplay(value) {
  return String(value ?? "");
}

async function loadHistory(forCompare = false) {
  const list = $("#historyList");
  if (!forCompare) list.replaceChildren();
  $("#historyEmpty").hidden = true;

  try {
    const response = await fetch("/api/history");
    if (!response.ok) throw new Error("Could not load analysis history.");
    const payload = await response.json();
    state.history = payload.history || [];

    if (forCompare) {
      const first = $("#firstAnalysis");
      const second = $("#secondAnalysis");
      first.replaceChildren();
      second.replaceChildren();
      state.history.forEach((item) => {
        for (const select of [first, second]) {
          const option = document.createElement("option");
          option.value = item.id;
          option.textContent = `#${item.id} · ${repositoryName(item.repository_url)} · ${formatDate(item.analyzed_at)}`;
          select.append(option);
        }
      });
      if (state.history.length < 2) {
        $("#compareButton").disabled = true;
      } else {
        $("#compareButton").disabled = false;
      }
      return;
    }

    if (state.history.length === 0) {
      $("#historyEmpty").hidden = false;
      return;
    }

    state.history.forEach((item) => {
      const row = document.createElement("button");
      row.type = "button";
      row.className = "history-row";
      row.innerHTML = `
        <span class="history-grade">${escapeDisplay(item.grade)}</span>
        <span class="history-repository"><strong>${escapeDisplay(repositoryName(item.repository_url))}</strong><small>#${item.id} · ${escapeDisplay(formatDate(item.analyzed_at))}</small></span>
        <span class="history-stat"><strong>${escapeDisplay(item.overall_score)}</strong><small>overall</small></span>
        <span class="history-stat"><strong>${escapeDisplay(item.quality_score)}</strong><small>quality</small></span>
        <span class="history-stat"><strong>${escapeDisplay(item.total_issues)}</strong><small>issues</small></span>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg>`;
      row.addEventListener("click", () => openHistoryItem(item.id));
      list.append(row);
    });
  } catch (error) {
    $("#historyEmpty").hidden = false;
    $("#historyEmpty h3").textContent = "History unavailable";
    $("#historyEmpty p").textContent = error.message;
  }
}

async function openHistoryItem(id) {
  try {
    const response = await fetch(`/api/history/${id}`);
    if (!response.ok) throw new Error("Could not load this analysis.");
    const reportPayload = await response.json();
    switchView("analyze");
    setLoading(false);
    renderReport({
      repository_url: reportPayload.repository_url,
      report: reportPayload.report,
    });
  } catch (error) {
    showError("Could not open report", error.message);
  }
}

async function compareAnalyses() {
  const firstId = $("#firstAnalysis").value;
  const secondId = $("#secondAnalysis").value;
  if (!firstId || !secondId) return;
  $("#compareButton").disabled = true;
  try {
    const response = await fetch(`/api/compare/${firstId}/${secondId}`);
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || "Comparison failed.");
    const comparison = payload.comparison;
    const change = (value) => `${value > 0 ? "+" : ""}${value}`;
    $("#scoreChange").textContent = change(comparison.score_change);
    $("#qualityChange").textContent = change(comparison.quality_change);
    $("#securityChange").textContent = change(comparison.security_change);
    $("#issueChange").textContent = change(comparison.issue_count_change);
    $("#compareEmpty").hidden = true;
    $("#comparisonResult").hidden = false;
  } catch (error) {
    $("#compareEmpty").hidden = false;
    $("#compareEmpty h3").textContent = "Comparison unavailable";
    $("#compareEmpty p").textContent = error.message;
  } finally {
    $("#compareButton").disabled = false;
  }
}

initializeTheme();

$("#themeToggle").addEventListener("click", () => {
  setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
});
$("#mobileMenu").addEventListener("click", () => {
  const sidebar = $(".sidebar");
  const isOpen = sidebar.classList.toggle("is-open");
  $("#mobileMenu").setAttribute("aria-expanded", String(isOpen));
});
$$(".nav-item").forEach((item) => item.addEventListener("click", () => switchView(item.dataset.view)));
$("#analysisForm").addEventListener("submit", analyze);
$("#refreshHistory").addEventListener("click", () => loadHistory());
$("#compareButton").addEventListener("click", compareAnalyses);
$$(".filter-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    state.filter = chip.dataset.filter;
    $$(".filter-chip").forEach((item) => item.classList.toggle("is-active", item === chip));
    renderFindings();
  });
});
