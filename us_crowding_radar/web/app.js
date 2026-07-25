const state = {
  status: null,
  payload: null,
  watchlist: [],
  preferences: {
    watchlist_warning_threshold: 30,
    call_budget_mode: "auto",
    custom_call_budget: 240,
  },
  selected: null,
  filter: "all",
  query: "",
  persistedWatchlistCount: 0,
  onboardingPending: false,
  onboardingError: "",
  scanInProgress: false,
};

const ONBOARDING_STORAGE_KEY = "lionman-us-crowding-radar-onboarding-v1";
const CURATED_STOCKS = [
  { symbol: "AAPL", label: "Apple" },
  { symbol: "MSFT", label: "Microsoft" },
  { symbol: "NVDA", label: "NVIDIA" },
  { symbol: "TSLA", label: "Tesla" },
  { symbol: "AMZN", label: "Amazon" },
  { symbol: "META", label: "Meta" },
  { symbol: "GOOGL", label: "Alphabet" },
  { symbol: "AMD", label: "AMD" },
  { symbol: "AVGO", label: "Broadcom" },
  { symbol: "TSM", label: "TSMC" },
  { symbol: "ASML", label: "ASML" },
  { symbol: "MU", label: "Micron" },
  { symbol: "SMCI", label: "Super Micro" },
  { symbol: "PLTR", label: "Palantir" },
  { symbol: "COIN", label: "Coinbase" },
  { symbol: "MSTR", label: "Strategy" },
  { symbol: "MARA", label: "MARA" },
  { symbol: "RIOT", label: "Riot Platforms" },
  { symbol: "CLSK", label: "CleanSpark" },
  { symbol: "HOOD", label: "Robinhood" },
  { symbol: "GME", label: "GameStop" },
  { symbol: "AMC", label: "AMC" },
  { symbol: "CVNA", label: "Carvana" },
  { symbol: "RIVN", label: "Rivian" },
  { symbol: "SOFI", label: "SoFi" },
];
const CURATED_BY_SYMBOL = new Map(
  CURATED_STOCKS.map((item) => [item.symbol, item])
);
const POPULAR_SYMBOLS = [
  "AAPL", "MSFT", "NVDA", "TSLA", "AMZN",
  "META", "GOOGL", "AMD", "PLTR", "COIN",
];
const STOCK_TEMPLATES = [
  {
    name: "美股七姐妹",
    symbols: ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA"],
  },
  {
    name: "AI / 半导体",
    symbols: ["NVDA", "AMD", "AVGO", "TSM", "ASML", "MU", "SMCI"],
  },
  {
    name: "加密概念",
    symbols: ["COIN", "MSTR", "MARA", "RIOT", "CLSK", "HOOD"],
  },
  {
    name: "高波动关注",
    symbols: ["GME", "AMC", "CVNA", "RIVN", "SOFI", "PLTR"],
  },
];
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function request(url, options = {}) {
  const response = await fetch(url, options);
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || `HTTP ${response.status}`);
  return payload;
}

function toast(message, error = false) {
  const element = $("#toast");
  element.textContent = message;
  element.className = `toast show${error ? " error" : ""}`;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { element.className = "toast"; }, 2600);
}

function onboardingMarker() {
  try {
    return localStorage.getItem(ONBOARDING_STORAGE_KEY) || "";
  } catch {
    return "";
  }
}

function setOnboardingPending(pending) {
  state.onboardingPending = pending;
  try {
    localStorage.setItem(ONBOARDING_STORAGE_KEY, pending ? "pending" : "complete");
  } catch {
    // The workflow still works in-memory when browser storage is unavailable.
  }
}

function hasSavedScan() {
  return Boolean(state.payload?.snapshots?.length);
}

function updateScanAvailability() {
  $("#scan-button").disabled = (
    !state.status?.has_api_key
    || state.watchlist.length === 0
    || state.scanInProgress
  );
}

function renderOnboarding() {
  const connected = Boolean(state.status?.has_api_key);
  const hasWatchlist = state.watchlist.length > 0;
  const completed = !state.onboardingPending && hasSavedScan();
  $("#onboarding-key-step").classList.toggle("done", connected);
  $("#onboarding-watchlist-step").classList.toggle("done", hasWatchlist);
  $("#onboarding-scan-step").classList.toggle("done", completed);
  $("#onboarding-key-status").textContent = connected
    ? `已连接 · ${String(state.status?.plan || "READY").toUpperCase()}${state.status?.key_persisted ? " · 本机已保存" : ""}`
    : "尚未连接数据 Key";
  $("#onboarding-watchlist-status").textContent = hasWatchlist
    ? `已配置 ${state.watchlist.length} 只股票`
    : "至少添加一只股票";
  $("#onboarding-scan-status").textContent = completed
    ? "首次扫描已完成"
    : state.onboardingError || (connected && hasWatchlist
      ? "准备完成，即将自动扫描"
      : "等待前两步完成");
  $("#onboarding-key-action").hidden = connected;
  $("#onboarding-watchlist-action").textContent = hasWatchlist ? "修改名单" : "添加股票";
  $("#onboarding-scan-action").disabled = !connected || !hasWatchlist || state.scanInProgress;
  $("#onboarding-scan-action").textContent = state.scanInProgress ? "扫描中..." : "开始扫描";
}

function openOnboarding() {
  renderOnboarding();
  const dialog = $("#onboarding-dialog");
  if (!dialog.open) dialog.showModal();
}

function closeOnboarding() {
  const dialog = $("#onboarding-dialog");
  if (dialog.open) dialog.close();
}

async function continueOnboarding({ autoScan = false } = {}) {
  renderOnboarding();
  if (!state.onboardingPending) {
    closeOnboarding();
    return;
  }
  if (state.status?.has_api_key && state.watchlist.length > 0 && autoScan) {
    closeOnboarding();
    await runScan({ firstRun: true });
    return;
  }
  openOnboarding();
}

function scoreClass(level) {
  if (level === "极端") return "level-extreme";
  if (level === "高") return "level-high";
  if (level === "升温") return "level-warm";
  if (level === "正常") return "level-normal";
  return "level-missing";
}

function formatPrice(value) {
  return value == null ? "—" : `$${Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
}

function formatTime(value) {
  if (!value) return "尚未执行真实扫描";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString("zh-CN", { hour12: false });
}

function filteredRows() {
  const rows = state.payload?.snapshots || [];
  const query = state.query.trim().toUpperCase();
  return rows.filter((row) => {
    if (query && !`${row.symbol} ${row.label}`.toUpperCase().includes(query)) return false;
    if (state.filter === "high") return ["高", "极端"].includes(row.level);
    if (state.filter === "short") return row.direction === "空头拥挤";
    if (state.filter === "missing") {
      return ["数据不足", "待验证", "待重算"].includes(row.level);
    }
    return true;
  });
}

function renderSummary() {
  const rows = state.payload?.snapshots || [];
  const high = rows.filter((row) => ["高", "极端"].includes(row.level)).length;
  const short = rows.filter((row) => row.direction === "空头拥挤").length;
  const coverage = rows.length
    ? rows.reduce((sum, row) => sum + Number(row.coverage || 0), 0) / rows.length
    : 0;
  $("#summary-count").textContent = rows.length;
  $("#summary-high").textContent = high;
  $("#summary-short").textContent = short;
  $("#summary-coverage").textContent = `${coverage.toFixed(0)}%`;
  $("#summary-time").textContent = formatTime(state.payload?.generated_at);
}

function renderRows() {
  const rows = filteredRows();
  const body = $("#radar-rows");
  body.innerHTML = rows.map((row) => {
    const change = Number(row.change_pct || 0);
    const score = row.crowding_score == null ? 0 : Number(row.crowding_score);
    const specificRisk = (row.risks || []).find((risk) => (
      !risk.startsWith("FTD 尚未按")
      && !risk.startsWith("拥挤度反映持仓")
    ));
    const pressure = row.signals?.[0] || specificRisk || "暂无显著结构信号";
    return `
      <tr data-symbol="${escapeHtml(row.symbol)}" class="${state.selected === row.symbol ? "selected" : ""}">
        <td>
          <div class="ticker">
            <span class="ticker-dot"></span>
            <div class="ticker-name">
              <strong>${escapeHtml(row.symbol)}</strong>
              <span>${escapeHtml(row.label)}</span>
            </div>
          </div>
        </td>
        <td>
          <div class="price">
            <strong>${formatPrice(row.price)}</strong>
            <span class="${change >= 0 ? "positive" : "negative"}">${change >= 0 ? "+" : ""}${change.toFixed(1)}%</span>
          </div>
        </td>
        <td>
          <div class="score-cell">
            <span class="score-number">${row.crowding_score ?? "—"}</span>
            <span class="score-track"><span style="width:${Math.max(0, Math.min(100, score))}%"></span></span>
            <span class="level-badge ${scoreClass(row.level)}">${escapeHtml(row.level)}</span>
          </div>
        </td>
        <td><span class="direction-badge">${escapeHtml(row.direction)}</span></td>
        <td><div class="pressure">${escapeHtml(pressure)}</div></td>
        <td><span class="coverage">${Number(row.coverage || 0).toFixed(0)}%</span></td>
      </tr>
    `;
  }).join("");
  $("#empty-state").hidden = rows.length > 0;
  body.querySelectorAll("tr").forEach((row) => {
    row.addEventListener("click", () => {
      state.selected = row.dataset.symbol;
      renderRows();
      renderDetail();
    });
  });
}

function renderDetail() {
  const row = (state.payload?.snapshots || []).find((item) => item.symbol === state.selected);
  const panel = $("#detail-panel");
  if (!row) {
    panel.innerHTML = `
      <div class="detail-placeholder">
        <span class="placeholder-mark" aria-hidden="true">◎</span>
        <strong>选择一个标的</strong>
        <p>查看分项得分、来源时间与缺失维度。</p>
      </div>`;
    return;
  }
  const metrics = (row.metrics || []).map((metric) => {
    const trace = metric.retrieved_at
      ? `${metric.cached ? "缓存" : "新取"} · 获取 ${formatTime(metric.retrieved_at)}`
      : "";
    const age = metric.age_hours == null ? "" : ` · 数据龄 ${Number(metric.age_hours).toFixed(1)}h`;
    return `
    <div class="metric">
      <div class="metric-line">
        <span>${escapeHtml(metric.label)}</span>
        <strong>${escapeHtml(metric.display)} · ${metric.score == null ? "—" : Number(metric.score).toFixed(0)}</strong>
      </div>
      <div class="metric-track"><span style="width:${metric.score == null ? 0 : Math.max(0, Math.min(100, metric.score))}%"></span></div>
      <div class="metric-meta">
        ${escapeHtml(metric.source)}${metric.observed_at ? ` · ${escapeHtml(metric.observed_at)}` : ""}
        ${trace ? `<br>${escapeHtml(trace + age)}` : ""}
        ${metric.note ? `<br>${escapeHtml(metric.note)}` : ""}
      </div>
    </div>
  `}).join("");
  const signals = row.signals?.length
    ? row.signals.map((item) => `<li>${escapeHtml(item)}</li>`).join("")
    : "<li>当前没有达到阈值的结构信号。</li>";
  const risks = (row.risks || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("");
  panel.innerHTML = `
    <div class="detail-content">
      <div class="detail-head">
        <div class="detail-symbol">
          <strong>${escapeHtml(row.symbol)}</strong>
          <span>${escapeHtml(row.label)} · ${formatPrice(row.price)}</span>
        </div>
        <div class="detail-score">
          <strong>${row.crowding_score ?? "—"}</strong>
          <span>拥挤度 · 覆盖 ${Number(row.coverage || 0).toFixed(0)}% · ${escapeHtml(row.confidence || "待验证")}</span>
        </div>
      </div>
      <div class="detail-section">
        <h3>分项结构</h3>
        ${metrics}
      </div>
      <div class="detail-section">
        <h3>触发信号</h3>
        <ul class="signal-list">${signals}</ul>
      </div>
      <div class="detail-section">
        <h3>风险边界</h3>
        <ul class="signal-list">${risks}</ul>
      </div>
    </div>`;
}

function renderKeyState() {
  const connected = Boolean(state.status?.has_api_key);
  const plan = String(state.status?.plan || "").toUpperCase();
  const input = $("#key-input");
  $("#provider-status").textContent = connected
    ? `DATA SOURCE · ${plan || "READY"}`
    : "DATA SOURCE · KEY REQUIRED";
  $(".provider-state").classList.toggle("connected", connected);
  $("#key-gate").classList.toggle("connected", connected);
  input.disabled = connected;
  input.value = "";
  input.placeholder = connected
    ? `数据源已连接${plan ? ` · ${plan}` : ""}${state.status?.key_persisted ? " · 本机已保存" : ""}`
    : "输入数据服务 API Key";
  $("#key-connect").hidden = connected;
  $("#key-clear").hidden = !connected;
  updateScanAvailability();
  renderOnboarding();
}

function currentRequestBudget() {
  return state.preferences.call_budget_mode === "custom"
    ? Number(state.preferences.custom_call_budget || 1)
    : state.watchlist.length * 8;
}

function renderPreferences() {
  const mode = state.preferences.call_budget_mode || "auto";
  $("#warning-threshold-input").value = state.preferences.watchlist_warning_threshold;
  $("#call-budget-mode").value = mode;
  $("#custom-call-budget-input").value = state.preferences.custom_call_budget;
  $("#custom-call-budget-input").disabled = mode !== "custom";
  $("#custom-budget-field").classList.toggle("disabled", mode !== "custom");
  $("#config-watchlist-count").textContent = `${state.watchlist.length} 只`;
  $("#config-budget-preview").textContent = `${currentRequestBudget()} 次`;
  const hardBudget = Number(state.status?.hard_call_budget || state.status?.default_call_budget || 0);
  $("#config-hard-budget").textContent = hardBudget ? `${hardBudget} 次` : "—";
  $("#custom-call-budget-input").max = hardBudget || "";
}

function setTickerValidation(message, type = "") {
  const element = $("#ticker-validation");
  element.textContent = message;
  element.className = `ticker-validation${type ? ` ${type}` : ""}`;
}

function addCuratedStocks(symbols, sourceLabel) {
  const existing = new Set(state.watchlist.map((item) => item.symbol));
  const additions = symbols
    .filter((symbol) => !existing.has(symbol))
    .map((symbol) => CURATED_BY_SYMBOL.get(symbol))
    .filter(Boolean)
    .map((item) => ({ symbol: item.symbol, label: item.label }));
  if (!additions.length) {
    setTickerValidation(`${sourceLabel}中的股票已全部加入。`, "success");
    toast(`${sourceLabel}已在观察名单中`);
    return;
  }
  state.watchlist.push(...additions);
  renderWatchlist();
  setTickerValidation(
    `${sourceLabel}已加入 ${additions.length} 只股票，点击“保存”后生效。`,
    "success"
  );
  toast(`${sourceLabel} · 已加入 ${additions.length} 只`);
}

function renderStockPresets() {
  const existing = new Set(state.watchlist.map((item) => item.symbol));
  const popular = $("#popular-stock-chips");
  popular.innerHTML = POPULAR_SYMBOLS.map((symbol) => {
    const item = CURATED_BY_SYMBOL.get(symbol);
    const added = existing.has(symbol);
    return `
      <button
        class="stock-chip${added ? " added" : ""}"
        type="button"
        data-popular-symbol="${symbol}"
        ${added ? "disabled" : ""}
        title="${escapeHtml(item.label)}"
      >${symbol}${added ? " · 已选" : ""}</button>
    `;
  }).join("");
  popular.querySelectorAll("[data-popular-symbol]").forEach((button) => {
    button.addEventListener("click", () => {
      addCuratedStocks([button.dataset.popularSymbol], button.dataset.popularSymbol);
    });
  });

  const templates = $("#stock-template-list");
  templates.innerHTML = STOCK_TEMPLATES.map((template, index) => {
    const missing = template.symbols.filter((symbol) => !existing.has(symbol)).length;
    return `
      <div class="stock-template">
        <div>
          <strong>${escapeHtml(template.name)}</strong>
          <span>${escapeHtml(template.symbols.join(" · "))}</span>
        </div>
        <button
          class="button secondary"
          type="button"
          data-template-index="${index}"
          ${missing ? "" : "disabled"}
        >${missing ? `加入 ${missing} 只` : "已全部加入"}</button>
      </div>
    `;
  }).join("");
  templates.querySelectorAll("[data-template-index]").forEach((button) => {
    button.addEventListener("click", () => {
      const template = STOCK_TEMPLATES[Number(button.dataset.templateIndex)];
      addCuratedStocks(template.symbols, template.name);
    });
  });
}

function renderWatchlist() {
  const threshold = Number(state.preferences.watchlist_warning_threshold || 30);
  const reachedThreshold = state.watchlist.length >= threshold;
  $("#watchlist-count").textContent = state.watchlist.length;
  $("#watchlist-warning-threshold").textContent = threshold;
  $("#header-watchlist-count").textContent = state.watchlist.length;
  $("#watchlist-open").classList.toggle("warning", reachedThreshold);
  $("#watchlist-open").title = reachedThreshold
    ? `当前 ${state.watchlist.length} 只，已达到提醒阈值 ${threshold}`
    : `当前 ${state.watchlist.length} 只，提醒阈值 ${threshold}`;
  $("#watchlist-items").innerHTML = state.watchlist.map((item) => `
    <div class="watch-item">
      <div><strong>${escapeHtml(item.symbol)}</strong><span>${escapeHtml(item.label)}</span></div>
      <button class="remove-button" type="button" data-remove="${escapeHtml(item.symbol)}" aria-label="移除 ${escapeHtml(item.symbol)}">×</button>
    </div>
  `).join("");
  $$("[data-remove]").forEach((button) => {
    button.addEventListener("click", () => {
      state.watchlist = state.watchlist.filter((item) => item.symbol !== button.dataset.remove);
      renderWatchlist();
    });
  });
  renderStockPresets();
  renderPreferences();
  updateScanAvailability();
  renderOnboarding();
}

async function load() {
  try {
    const [status, watchlist, latest, preferences] = await Promise.all([
      request("/api/status"),
      request("/api/watchlist"),
      request("/api/latest"),
      request("/api/preferences"),
    ]);
    state.status = status;
    state.watchlist = watchlist.symbols || [];
    state.persistedWatchlistCount = state.watchlist.length;
    state.payload = latest;
    state.preferences = preferences;
    state.selected = latest.snapshots?.[0]?.symbol || null;
    const requiresFirstScan = !hasSavedScan();
    state.onboardingPending = (
      state.watchlist.length === 0
      || requiresFirstScan
      || onboardingMarker() === "pending"
    );
    if (state.watchlist.length === 0 || requiresFirstScan) {
      setOnboardingPending(true);
    }
    renderKeyState();
    renderWatchlist();
    renderSummary();
    renderRows();
    renderDetail();
    await continueOnboarding({ autoScan: true });
  } catch (error) {
    toast(error.message, true);
  }
}

$("#key-connect").addEventListener("click", async () => {
  const input = $("#key-input");
  const button = $("#key-connect");
  const key = input.value.trim();
  if (!/^pk_[A-Za-z0-9_-]{20,}$/.test(key)) {
    toast("请输入有效的 Clawby API Key", true);
    return;
  }
  button.disabled = true;
  button.textContent = "验证中...";
  try {
    const result = await request("/api/key", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ key }),
    });
    state.status = { ...state.status, ...result };
    state.payload = await request("/api/latest");
    state.selected = state.payload.snapshots?.[0]?.symbol || null;
    renderKeyState();
    renderSummary();
    renderRows();
    renderDetail();
    toast(`数据源已连接 · ${String(result.plan || "ready").toUpperCase()}`);
    await continueOnboarding({ autoScan: true });
  } catch (error) {
    input.value = "";
    toast(error.message, true);
  } finally {
    button.disabled = false;
    button.textContent = "连接数据源";
  }
});

$("#key-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    $("#key-connect").click();
  }
});

$("#key-clear").addEventListener("click", async () => {
  try {
    await request("/api/key", {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });
    state.status = {
      ...state.status,
      has_api_key: false,
      key_persisted: false,
      plan: "",
    };
    renderKeyState();
    if (state.onboardingPending) openOnboarding();
    toast("数据源已断开，本机保存的 Key 已删除");
  } catch (error) {
    toast(error.message, true);
  }
});

async function runScan({ firstRun = false } = {}) {
  if (state.scanInProgress) return;
  if (!state.status?.has_api_key) {
    toast("请先输入并验证 Clawby Key", true);
    if (state.onboardingPending) openOnboarding();
    return;
  }
  if (state.watchlist.length === 0) {
    setOnboardingPending(true);
    toast("请先在观察名单中添加至少一只股票", true);
    openOnboarding();
    return;
  }
  const button = $("#scan-button");
  const label = $("#scan-label");
  const startedAt = Date.now();
  let elapsed = 0;
  state.scanInProgress = true;
  state.onboardingError = "";
  updateScanAvailability();
  renderOnboarding();
  button.classList.add("scanning");
  label.textContent = "扫描中 0s";
  const timer = setInterval(() => {
    elapsed += 1;
    label.textContent = `扫描中 ${elapsed}s`;
  }, 1000);
  try {
    state.payload = await request("/api/scan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        notify: false,
        refresh: true,
      }),
    });
    state.selected = state.payload.snapshots?.[0]?.symbol || null;
    renderSummary();
    renderRows();
    renderDetail();
    setOnboardingPending(false);
    state.onboardingError = "";
    renderOnboarding();
    closeOnboarding();
    const seconds = ((Date.now() - startedAt) / 1000).toFixed(1);
    toast(`${firstRun ? "首次扫描" : "远程数据刷新"}完成 · ${seconds}s`);
  } catch (error) {
    if (firstRun || state.onboardingPending) {
      state.onboardingError = `扫描未完成：${error.message}`;
      setOnboardingPending(true);
      openOnboarding();
    }
    toast(error.message, true);
  } finally {
    clearInterval(timer);
    label.textContent = "扫描";
    state.scanInProgress = false;
    updateScanAvailability();
    renderOnboarding();
    button.classList.remove("scanning");
  }
}

$("#scan-button").addEventListener("click", async () => {
  await runScan({ firstRun: state.onboardingPending });
});

$$(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    state.filter = tab.dataset.filter;
    $$(".tab").forEach((item) => item.classList.toggle("active", item === tab));
    renderRows();
  });
});

$("#search-input").addEventListener("input", (event) => {
  state.query = event.target.value;
  renderRows();
});

function openWatchlistDialog() {
  renderWatchlist();
  const dialog = $("#watchlist-dialog");
  if (!dialog.open) dialog.showModal();
  setTimeout(() => $("#ticker-input").focus(), 0);
}

$("#watchlist-open").addEventListener("click", openWatchlistDialog);

$("#config-open").addEventListener("click", () => {
  renderPreferences();
  $("#config-dialog").showModal();
});

$("#onboarding-key-action").addEventListener("click", () => {
  closeOnboarding();
  $("#key-gate").scrollIntoView({ behavior: "smooth", block: "center" });
  setTimeout(() => $("#key-input").focus(), 250);
});

$("#onboarding-watchlist-action").addEventListener("click", () => {
  closeOnboarding();
  openWatchlistDialog();
});

$("#onboarding-scan-action").addEventListener("click", async () => {
  closeOnboarding();
  await runScan({ firstRun: true });
});

$("#call-budget-mode").addEventListener("change", (event) => {
  state.preferences.call_budget_mode = event.target.value;
  renderPreferences();
});

$("#warning-threshold-input").addEventListener("input", (event) => {
  const value = Number.parseInt(event.target.value, 10);
  if (Number.isInteger(value) && value > 0) {
    state.preferences.watchlist_warning_threshold = value;
  }
});

$("#custom-call-budget-input").addEventListener("input", (event) => {
  const value = Number.parseInt(event.target.value, 10);
  if (Number.isInteger(value) && value > 0) {
    state.preferences.custom_call_budget = value;
  }
});

$("#config-save").addEventListener("click", async () => {
  const warningThreshold = Number.parseInt($("#warning-threshold-input").value, 10);
  const customBudget = Number.parseInt($("#custom-call-budget-input").value, 10);
  if (!Number.isInteger(warningThreshold) || warningThreshold < 1) {
    toast("提醒阈值必须大于 0", true);
    return;
  }
  if (!Number.isInteger(customBudget) || customBudget < 1) {
    toast("自定义请求预算必须大于 0", true);
    return;
  }
  const hardBudget = Number(state.status?.hard_call_budget || 0);
  if (hardBudget && customBudget > hardBudget) {
    toast(`自定义请求预算不能超过安全上限 ${hardBudget}`, true);
    return;
  }
  try {
    state.preferences = await request("/api/preferences", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        watchlist_warning_threshold: warningThreshold,
        call_budget_mode: $("#call-budget-mode").value,
        custom_call_budget: customBudget,
      }),
    });
    renderWatchlist();
    $("#config-dialog").close();
    toast("配置已保存");
  } catch (error) {
    toast(error.message, true);
  }
});

$("#ticker-add").addEventListener("click", async () => {
  const input = $("#ticker-input");
  const labelInput = $("#ticker-label-input");
  const button = $("#ticker-add");
  const symbol = input.value.trim().toUpperCase();
  if (!/^[A-Z][A-Z0-9.\-]{0,9}$/.test(symbol)) {
    setTickerValidation("股票代码格式不正确，请输入如 AAPL、BRK.B。", "error");
    toast("请输入有效的美股代码", true);
    return;
  }
  if (state.watchlist.some((item) => item.symbol === symbol)) {
    setTickerValidation(`${symbol} 已在本轮观察名单中。`, "success");
    toast(`${symbol} 已在观察名单中`, true);
    return;
  }
  if (!state.status?.has_api_key) {
    setTickerValidation("请先连接数据源，再验证手动输入的股票。热门标签和模板可直接使用。", "error");
    toast("请先连接数据源，再验证股票代码", true);
    return;
  }

  button.disabled = true;
  button.textContent = "验证中...";
  setTickerValidation(`正在验证 ${symbol}，请稍候...`);
  try {
    const result = await request("/api/ticker/validate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbol }),
    });
    const label = labelInput.value.trim() || result.label || result.symbol;
    state.watchlist.push({ symbol: result.symbol, label });
    input.value = "";
    labelInput.value = "";
    renderWatchlist();
    const price = result.price == null ? "" : ` · ${formatPrice(result.price)}`;
    const exchange = result.exchange ? ` · ${result.exchange}` : "";
    setTickerValidation(
      `已验证 ${result.symbol} · ${result.label}${price}${exchange}，点击“保存”后生效。`,
      "success"
    );
    const threshold = Number(state.preferences.watchlist_warning_threshold || 30);
    toast(
      state.watchlist.length >= threshold
        ? `${result.symbol} 已加入 · 当前 ${state.watchlist.length} 只`
        : `${result.symbol} 验证通过并已加入`
    );
  } catch (error) {
    setTickerValidation(`${symbol} 验证失败：${error.message}`, "error");
    toast(error.message, true);
  } finally {
    button.disabled = false;
    button.textContent = "验证并添加";
  }
});

$("#ticker-input").addEventListener("input", () => {
  setTickerValidation("手动输入会先查询数据源，确认股票有效后再加入。");
});

$("#ticker-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    $("#ticker-add").click();
  }
});

$("#watchlist-save").addEventListener("click", async () => {
  try {
    const previousCount = state.persistedWatchlistCount;
    const payload = await request("/api/watchlist", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbols: state.watchlist }),
    });
    state.watchlist = payload.symbols;
    state.persistedWatchlistCount = state.watchlist.length;
    if (state.watchlist.length === 0 || previousCount === 0) {
      setOnboardingPending(true);
      state.onboardingError = "";
    }
    renderWatchlist();
    $("#watchlist-dialog").close();
    const threshold = Number(state.preferences.watchlist_warning_threshold || 30);
    toast(
      state.watchlist.length >= threshold
        ? `观察名单已保存 · 当前 ${state.watchlist.length} 只`
        : "观察名单已保存"
    );
    await continueOnboarding({ autoScan: true });
  } catch (error) {
    toast(error.message, true);
  }
});

load();
