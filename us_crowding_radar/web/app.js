const state = {
  locale: "zh-CN",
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
  tickerValidation: {
    key: "watchlist.validationHint",
    vars: {},
    type: "",
  },
};

const ONBOARDING_STORAGE_KEY = "lionman-us-crowding-radar-onboarding-v1";
const LOCALE_STORAGE_KEY = "lionman-us-crowding-radar-locale-v1";
const MESSAGES = {
  "zh-CN": {
    "page.title": "Lionman Labs · US Crowding Radar",
    "language.label": "界面语言",
    "brand.subtitle": "LIONMAN LABS · 美股拥挤交易风险终端",
    "provider.aria": "数据服务状态",
    "actions.config": "配置",
    "actions.watchlist": "观察名单",
    "actions.scan": "扫描",
    "actions.close": "关闭",
    "actions.cancel": "取消",
    "actions.save": "保存",
    "actions.saveConfig": "保存配置",
    "key.title": "配置行情数据源",
    "key.description": "首次验证后保存在本机，更新或重启无需重复输入。",
    "key.placeholder": "输入数据服务 API Key",
    "key.connect": "连接数据源",
    "key.disconnect": "断开数据源",
    "key.supported": "当前支持 Clawby。需要数据 Key？",
    "key.visitX": "访问 Clawby X",
    "key.visitWebsite": "打开官方网站",
    "summary.aria": "扫描摘要",
    "summary.covered": "覆盖标的",
    "summary.high": "高风险",
    "summary.short": "空头拥挤",
    "summary.averageCoverage": "平均覆盖",
    "summary.dataTime": "数据时间",
    "filters.aria": "风险筛选",
    "filters.all": "全部标的",
    "filters.high": "高风险",
    "filters.short": "空头拥挤",
    "filters.missing": "数据不足",
    "search.placeholder": "搜索代码或公司",
    "table.asset": "标的 / 公司",
    "table.price": "价格 / 涨跌",
    "table.score": "拥挤评分",
    "table.direction": "结构方向",
    "table.pressure": "关键压力",
    "table.coverage": "数据覆盖",
    "empty.title": "没有匹配的标的",
    "empty.description": "调整筛选条件或观察名单。",
    "detail.select": "选择一个标的",
    "detail.selectDescription": "查看分项得分、来源时间与缺失维度。",
    "detail.crowding": "拥挤度",
    "detail.coverage": "覆盖",
    "detail.shortCost": "做空持仓成本",
    "detail.shortCostRate": "IB参考年化",
    "detail.shortCostBasis": "按 $10,000 空仓估算",
    "detail.shortCostDay": "1天",
    "detail.shortCostWeek": "7天",
    "detail.shortCostMonth": "30天",
    "detail.shortCostLow": "较低",
    "detail.shortCostMedium": "中等",
    "detail.shortCostHigh": "偏高",
    "detail.shortCostExtreme": "极高",
    "detail.shortCostMissing": "当前没有有效借券费率，无法估算持仓成本。",
    "detail.shortCostBoundary": "静态估算采用年化费率÷360；不含做空所得现金利息、股息补偿、佣金及券商差异，借券费率可能随时变化。",
    "detail.metrics": "分项结构",
    "detail.signals": "触发信号",
    "detail.risks": "风险边界",
    "detail.noSignals": "当前没有达到阈值的结构信号。",
    "detail.noPressure": "暂无显著结构信号",
    "footer.disclaimer": "本工具仅提供市场数据整理与风险分析，不构成任何投资建议或交易依据。",
    "footer.xAria": "在 X 查看 lionman888888",
    "config.title": "配置中心",
    "config.subtitle": "扫描容量与提醒",
    "config.threshold": "观察名单提醒阈值",
    "config.budget": "单轮请求预算",
    "config.autoBudget": "自动（每只最多 8 次）",
    "config.custom": "自定义",
    "config.customCalls": "自定义请求数",
    "config.currentWatchlist": "当前名单",
    "config.roundBudget": "本轮预算",
    "config.serverLimit": "服务端安全上限",
    "config.watchlistCount": "{count} 只",
    "config.callCount": "{count} 次",
    "onboarding.title": "开始使用",
    "onboarding.subtitle": "完成三步，建立你的第一份拥挤风险扫描",
    "onboarding.intro": "先连接数据源并添加至少一只股票。准备完成后，系统会自动执行首次扫描。",
    "onboarding.connect": "连接数据源",
    "onboarding.configureKey": "配置 Key",
    "onboarding.watchlist": "配置观察名单",
    "onboarding.firstScan": "执行首次扫描",
    "onboarding.footnote": "以后可随时从顶部修改配置与观察名单。",
    "onboarding.later": "稍后处理",
    "onboarding.notConnected": "尚未连接数据 Key",
    "onboarding.connected": "已连接 · {plan}{persisted}",
    "onboarding.persisted": " · 本机已保存",
    "onboarding.configured": "已配置 {count} 只股票",
    "onboarding.addOne": "至少添加一只股票",
    "onboarding.complete": "首次扫描已完成",
    "onboarding.ready": "准备完成，即将自动扫描",
    "onboarding.waiting": "等待前两步完成",
    "onboarding.editList": "修改名单",
    "onboarding.addStocks": "添加股票",
    "onboarding.scanning": "扫描中...",
    "onboarding.startScan": "开始扫描",
    "watchlist.title": "观察名单",
    "watchlist.assets": "个标的",
    "watchlist.threshold": "提醒阈值",
    "watchlist.popular": "热门股票",
    "watchlist.popularHint": "点击标签直接加入",
    "watchlist.templates": "快速模板",
    "watchlist.templatesHint": "一次加入一组常用标的",
    "watchlist.symbolPlaceholder": "输入代码，如 GME",
    "watchlist.labelPlaceholder": "自定义名称（可选）",
    "watchlist.validateAdd": "验证并添加",
    "watchlist.validationHint": "手动输入会先查询数据源，确认股票有效后再加入。",
    "watchlist.selected": "已选",
    "watchlist.addCount": "加入 {count} 只",
    "watchlist.allAdded": "已全部加入",
    "watchlist.removeAria": "移除 {symbol}",
    "watchlist.titleBelow": "当前 {count} 只，提醒阈值 {threshold}",
    "watchlist.titleReached": "当前 {count} 只，已达到提醒阈值 {threshold}",
    "watchlist.presetAlready": "{source}中的股票已全部加入。",
    "watchlist.presetOnList": "{source}已在观察名单中",
    "watchlist.presetAdded": "{source}已加入 {count} 只股票，点击“保存”后生效。",
    "watchlist.presetAddedToast": "{source} · 已加入 {count} 只",
    "watchlist.invalidFormat": "股票代码格式不正确，请输入如 AAPL、BRK.B。",
    "watchlist.invalidTicker": "请输入有效的美股代码",
    "watchlist.duplicate": "{symbol} 已在本轮观察名单中。",
    "watchlist.duplicateToast": "{symbol} 已在观察名单中",
    "watchlist.connectFirst": "请先连接数据源，再验证手动输入的股票。热门标签和模板可直接使用。",
    "watchlist.connectFirstToast": "请先连接数据源，再验证股票代码",
    "watchlist.validating": "正在验证 {symbol}，请稍候...",
    "watchlist.verified": "已验证 {symbol} · {label}{price}{exchange}，点击“保存”后生效。",
    "watchlist.addedThreshold": "{symbol} 已加入 · 当前 {count} 只",
    "watchlist.added": "{symbol} 验证通过并已加入",
    "watchlist.validationFailed": "{symbol} 验证失败：{error}",
    "watchlist.savedThreshold": "观察名单已保存 · 当前 {count} 只",
    "watchlist.saved": "观察名单已保存",
    "templates.mag7": "美股七姐妹",
    "templates.ai": "AI / 半导体",
    "templates.crypto": "加密概念",
    "templates.volatility": "高波动关注",
    "time.neverScanned": "尚未执行真实扫描",
    "trace.cached": "缓存",
    "trace.fresh": "新取",
    "trace.retrieved": "获取",
    "trace.age": "数据龄",
    "status.invalidKey": "请输入有效的 Clawby API Key",
    "status.validating": "验证中...",
    "status.connected": "数据源已连接 · {plan}",
    "status.disconnected": "数据源已断开，本机保存的 Key 已删除",
    "status.keyFirst": "请先输入并验证 Clawby Key",
    "status.watchlistFirst": "请先在观察名单中添加至少一只股票",
    "status.scanning": "扫描中 {seconds}s",
    "status.firstScanDone": "首次扫描完成 · {seconds}s",
    "status.refreshDone": "远程数据刷新完成 · {seconds}s",
    "status.scanFailed": "扫描未完成：{error}",
    "status.thresholdPositive": "提醒阈值必须大于 0",
    "status.budgetPositive": "自定义请求预算必须大于 0",
    "status.budgetLimit": "自定义请求预算不能超过安全上限 {limit}",
    "status.configSaved": "配置已保存",
  },
  en: {
    "page.title": "Lionman Labs · US Crowding Radar",
    "language.label": "Interface language",
    "brand.subtitle": "LIONMAN LABS · US EQUITY CROWDING RISK TERMINAL",
    "provider.aria": "Data provider status",
    "actions.config": "Settings",
    "actions.watchlist": "Watchlist",
    "actions.scan": "Scan",
    "actions.close": "Close",
    "actions.cancel": "Cancel",
    "actions.save": "Save",
    "actions.saveConfig": "Save settings",
    "key.title": "Connect a market data source",
    "key.description": "Verified credentials stay on this machine and survive updates and restarts.",
    "key.placeholder": "Enter market data API key",
    "key.connect": "Connect",
    "key.disconnect": "Disconnect",
    "key.supported": "Currently supports Clawby. Need a data key?",
    "key.visitX": "Visit Clawby on X",
    "key.visitWebsite": "Open official website",
    "summary.aria": "Scan summary",
    "summary.covered": "Assets covered",
    "summary.high": "High risk",
    "summary.short": "Short crowding",
    "summary.averageCoverage": "Avg. coverage",
    "summary.dataTime": "Data time",
    "filters.aria": "Risk filters",
    "filters.all": "All assets",
    "filters.high": "High risk",
    "filters.short": "Short crowding",
    "filters.missing": "Insufficient data",
    "search.placeholder": "Search ticker or company",
    "table.asset": "Ticker / Company",
    "table.price": "Price / Change",
    "table.score": "Crowding score",
    "table.direction": "Structure",
    "table.pressure": "Key pressure",
    "table.coverage": "Coverage",
    "empty.title": "No matching assets",
    "empty.description": "Adjust the filters or your watchlist.",
    "detail.select": "Select an asset",
    "detail.selectDescription": "Inspect component scores, source times, and missing dimensions.",
    "detail.crowding": "Crowding",
    "detail.coverage": "coverage",
    "detail.shortCost": "Short carrying cost",
    "detail.shortCostRate": "IB reference annual rate",
    "detail.shortCostBasis": "Estimated for a $10,000 short",
    "detail.shortCostDay": "1 day",
    "detail.shortCostWeek": "7 days",
    "detail.shortCostMonth": "30 days",
    "detail.shortCostLow": "Low",
    "detail.shortCostMedium": "Moderate",
    "detail.shortCostHigh": "High",
    "detail.shortCostExtreme": "Extreme",
    "detail.shortCostMissing": "No valid borrow rate is available, so carrying cost cannot be estimated.",
    "detail.shortCostBoundary": "Static estimate uses annual rate ÷ 360. It excludes short-sale proceeds interest, dividend compensation, commissions, and broker-specific terms. Borrow rates can change at any time.",
    "detail.metrics": "Component structure",
    "detail.signals": "Triggered signals",
    "detail.risks": "Risk boundaries",
    "detail.noSignals": "No structural signal currently meets its threshold.",
    "detail.noPressure": "No material structural signal",
    "footer.disclaimer": "This tool organizes market data and crowding risk only. It is not investment advice or a basis for trading.",
    "footer.xAria": "View lionman888888 on X",
    "config.title": "Settings",
    "config.subtitle": "Scan capacity and alerts",
    "config.threshold": "Watchlist warning threshold",
    "config.budget": "Requests per scan",
    "config.autoBudget": "Automatic (up to 8 per ticker)",
    "config.custom": "Custom",
    "config.customCalls": "Custom request count",
    "config.currentWatchlist": "Current watchlist",
    "config.roundBudget": "Scan budget",
    "config.serverLimit": "Server safety limit",
    "config.watchlistCount": "{count} tickers",
    "config.callCount": "{count} calls",
    "onboarding.title": "Get started",
    "onboarding.subtitle": "Three steps to your first crowding-risk scan",
    "onboarding.intro": "Connect a data source and add at least one ticker. The first scan starts automatically when both are ready.",
    "onboarding.connect": "Connect data source",
    "onboarding.configureKey": "Configure key",
    "onboarding.watchlist": "Build watchlist",
    "onboarding.firstScan": "Run first scan",
    "onboarding.footnote": "Settings and the watchlist remain available from the header.",
    "onboarding.later": "Do this later",
    "onboarding.notConnected": "No data key connected",
    "onboarding.connected": "Connected · {plan}{persisted}",
    "onboarding.persisted": " · saved locally",
    "onboarding.configured": "{count} tickers configured",
    "onboarding.addOne": "Add at least one ticker",
    "onboarding.complete": "First scan complete",
    "onboarding.ready": "Ready. The first scan will start shortly",
    "onboarding.waiting": "Waiting for the first two steps",
    "onboarding.editList": "Edit list",
    "onboarding.addStocks": "Add tickers",
    "onboarding.scanning": "Scanning...",
    "onboarding.startScan": "Start scan",
    "watchlist.title": "Watchlist",
    "watchlist.assets": "assets",
    "watchlist.threshold": "warning threshold",
    "watchlist.popular": "Popular tickers",
    "watchlist.popularHint": "Click a tag to add it",
    "watchlist.templates": "Quick templates",
    "watchlist.templatesHint": "Add a common group in one step",
    "watchlist.symbolPlaceholder": "Enter ticker, e.g. GME",
    "watchlist.labelPlaceholder": "Custom label (optional)",
    "watchlist.validateAdd": "Validate and add",
    "watchlist.validationHint": "Manual entries are checked against the data source before being added.",
    "watchlist.selected": "Added",
    "watchlist.addCount": "Add {count}",
    "watchlist.allAdded": "All added",
    "watchlist.removeAria": "Remove {symbol}",
    "watchlist.titleBelow": "{count} tickers · warning at {threshold}",
    "watchlist.titleReached": "{count} tickers · warning threshold {threshold} reached",
    "watchlist.presetAlready": "Every ticker in {source} has already been added.",
    "watchlist.presetOnList": "{source} is already on the watchlist",
    "watchlist.presetAdded": "{count} ticker(s) from {source} added. Save to apply.",
    "watchlist.presetAddedToast": "{source} · added {count}",
    "watchlist.invalidFormat": "Invalid ticker format. Use a symbol such as AAPL or BRK.B.",
    "watchlist.invalidTicker": "Enter a valid US equity ticker.",
    "watchlist.duplicate": "{symbol} is already in this watchlist.",
    "watchlist.duplicateToast": "{symbol} is already on the watchlist",
    "watchlist.connectFirst": "Connect a data source before validating a manual entry. Popular tags and templates remain available.",
    "watchlist.connectFirstToast": "Connect a data source before validating a ticker.",
    "watchlist.validating": "Validating {symbol}...",
    "watchlist.verified": "Validated {symbol} · {label}{price}{exchange}. Save to apply.",
    "watchlist.addedThreshold": "{symbol} added · {count} tickers in the list",
    "watchlist.added": "{symbol} validated and added",
    "watchlist.validationFailed": "{symbol} validation failed: {error}",
    "watchlist.savedThreshold": "Watchlist saved · {count} tickers",
    "watchlist.saved": "Watchlist saved",
    "templates.mag7": "Magnificent Seven",
    "templates.ai": "AI / Semiconductors",
    "templates.crypto": "Crypto-linked equities",
    "templates.volatility": "High-volatility watch",
    "time.neverScanned": "No live scan yet",
    "trace.cached": "Cached",
    "trace.fresh": "Fetched",
    "trace.retrieved": "retrieved",
    "trace.age": "age",
    "status.invalidKey": "Enter a valid Clawby API key.",
    "status.validating": "Validating...",
    "status.connected": "Data source connected · {plan}",
    "status.disconnected": "Data source disconnected and the locally saved key was deleted.",
    "status.keyFirst": "Connect and verify a Clawby key first.",
    "status.watchlistFirst": "Add at least one ticker to the watchlist first.",
    "status.scanning": "Scanning {seconds}s",
    "status.firstScanDone": "First scan complete · {seconds}s",
    "status.refreshDone": "Remote data refreshed · {seconds}s",
    "status.scanFailed": "Scan incomplete: {error}",
    "status.thresholdPositive": "The warning threshold must be greater than zero.",
    "status.budgetPositive": "The custom request budget must be greater than zero.",
    "status.budgetLimit": "The custom request budget cannot exceed the safety limit of {limit}.",
    "status.configSaved": "Settings saved",
  },
};

function t(key, vars = {}) {
  const messages = MESSAGES[state.locale] || MESSAGES["zh-CN"];
  const fallback = MESSAGES["zh-CN"][key] || key;
  return String(messages[key] || fallback).replace(/\{(\w+)\}/g, (_, name) => (
    Object.prototype.hasOwnProperty.call(vars, name) ? String(vars[name]) : `{${name}}`
  ));
}

function storedLocale() {
  try {
    return localStorage.getItem(LOCALE_STORAGE_KEY) === "en" ? "en" : "zh-CN";
  } catch {
    return "zh-CN";
  }
}

function containsChinese(value) {
  return /[\u3400-\u9fff]/.test(String(value || ""));
}

function localizedDataText(value) {
  const text = String(value ?? "");
  if (state.locale !== "en" || !text) return text;
  const exact = {
    "极端": "Extreme",
    "高": "High",
    "升温": "Heating up",
    "正常": "Normal",
    "数据不足": "Insufficient data",
    "待验证": "Needs verification",
    "待重算": "Needs recalculation",
    "双向拥挤": "Two-sided crowding",
    "空头拥挤": "Short crowding",
    "多头拥挤": "Long crowding",
    "结构平衡": "Balanced structure",
    "已验证": "Verified",
    "做空拥挤": "Short-interest crowding",
    "做空持仓成本": "Short carrying cost",
    "FTD 压力": "FTD pressure",
    "暗池失衡": "Dark-pool imbalance",
    "期权张力": "Options tension",
    "社区热度": "Community activity",
    "做空比例与回补压力处于高位": "Short interest and days-to-cover pressure are elevated.",
    "借券成本显著升高，空头承载成本偏紧": "Borrow costs are elevated, tightening short-side carrying capacity.",
    "期权结构与现价存在明显张力": "The options structure shows material tension versus spot.",
    "社区讨论热度快速升温": "Community discussion is accelerating rapidly.",
    "FTD 尚未按成交额或流通股本归一化，当前仅作背景展示": "FTD is not normalized by ADV or float and is shown as context only.",
    "拥挤度反映持仓与交易结构，不是涨跌预测或交易建议": "Crowding reflects positioning and market structure, not a price forecast or trading advice.",
    "背景数据：未按 ADV 或流通股本归一化，暂不计入评分": "Context only: not normalized by ADV or float and excluded from the score.",
    "IB 年化参考借券费率；实际成本因券商、账户与实时供需而异": "IB reference annual borrow rate; actual cost varies by broker, account, and real-time supply and demand.",
    "旧版分项评分已失效；重新扫描后按新版字段契约计算": "Legacy component scores are invalid. Run a new scan using the current data contract.",
    "该结果由旧版字段映射生成，评分已失效，请重新扫描": "This result used a legacy field mapping. Its score is invalid; run a new scan.",
  };
  if (exact[text]) return exact[text];
  const replacements = [
    [/^回补天数 ([\d.—]+) 天$/, "Days to cover $1"],
    [/^日变动 ([\d.+—-]+%)$/, "Daily change $1"],
    [/^热度回落 ([\d.+—-]+%)；不计入拥挤分，不用于判断多空$/, "Activity fell $1; excluded from the crowding score and directional signal."],
    [/^日变动 ([\d.+—-]+%)；只反映讨论升温，不用于判断多空$/, "Daily change $1; discussion activity does not determine market direction."],
    [/^暗池成交明显偏向买侧$/, "Dark-pool prints are materially tilted to the buy side."],
    [/^暗池成交明显偏向卖侧$/, "Dark-pool prints are materially tilted to the sell side."],
    [/^当前数据覆盖率仅 ([\d.]+)%，结论需谨慎$/, "Data coverage is only $1%; interpret the result cautiously."],
    [/^做空、借券、期权三个核心维度仅 (\d+) 项有效，结果待验证$/, "Only $1 of the three core dimensions (short interest, borrow, options) is valid; verification is required."],
    [/^核心数据已陈旧：(.+)$/, (_, fields) => `Core data is stale: ${fields.replaceAll("short", "short interest").replaceAll("borrow", "borrow").replaceAll("options", "options")}.`],
    [/^(\d+) 个数据维度获取失败或为空$/, "$1 data dimensions failed or returned no data."],
  ];
  for (const [pattern, replacement] of replacements) {
    if (pattern.test(text)) return text.replace(pattern, replacement);
  }
  return containsChinese(text)
    ? "Additional source note is available after the next scan."
    : text;
}

function localizedError(value) {
  const text = String(value || "");
  if (state.locale !== "en") return text;
  const known = [
    [/Clawby Key 格式不正确|请输入有效的 Clawby API Key/, "Enter a valid Clawby API key."],
    [/Clawby Key 无效或没有访问权限/, "The Clawby key is invalid or lacks access."],
    [/请先.*Clawby Key|请先连接数据源/, "Connect and verify a Clawby key first."],
    [/请先在观察名单中.*至少一只股票/, "Add at least one ticker to the watchlist first."],
    [/未找到这只美股/, "No matching US equity was found. Check the ticker."],
    [/股票代码不匹配/, "The returned ticker does not match the request."],
    [/本机 Key 保存失败/, "The key could not be saved locally. Check data-directory permissions."],
    [/请求预算|安全上限/, "The request budget exceeds the server safety limit."],
  ];
  for (const [pattern, message] of known) {
    if (pattern.test(text)) return message;
  }
  return containsChinese(text)
    ? "The request failed. Review the current configuration and try again."
    : text;
}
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
    nameKey: "templates.mag7",
    symbols: ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA"],
  },
  {
    nameKey: "templates.ai",
    symbols: ["NVDA", "AMD", "AVGO", "TSM", "ASML", "MU", "SMCI"],
  },
  {
    nameKey: "templates.crypto",
    symbols: ["COIN", "MSTR", "MARA", "RIOT", "CLSK", "HOOD"],
  },
  {
    nameKey: "templates.volatility",
    symbols: ["GME", "AMC", "CVNA", "RIVN", "SOFI", "PLTR"],
  },
];
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

function applyStaticTranslations() {
  document.documentElement.lang = state.locale;
  document.title = t("page.title");
  $$("[data-i18n]").forEach((element) => {
    element.textContent = t(element.dataset.i18n);
  });
  $$("[data-i18n-placeholder]").forEach((element) => {
    element.placeholder = t(element.dataset.i18nPlaceholder);
  });
  $$("[data-i18n-title]").forEach((element) => {
    element.title = t(element.dataset.i18nTitle);
  });
  $$("[data-i18n-aria]").forEach((element) => {
    element.setAttribute("aria-label", t(element.dataset.i18nAria));
  });
  $$(".language-option").forEach((button) => {
    const active = button.dataset.locale === state.locale;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
  });
}

function setLocale(locale, { persist = true } = {}) {
  state.locale = locale === "en" ? "en" : "zh-CN";
  if (persist) {
    try {
      localStorage.setItem(LOCALE_STORAGE_KEY, state.locale);
    } catch {
      // Language switching still works for the current page session.
    }
  }
  applyStaticTranslations();
  if (state.status) {
    renderKeyState();
    renderWatchlist();
    renderSummary();
    renderRows();
    renderDetail();
    renderOnboarding();
  }
  setTickerValidation("watchlist.validationHint");
}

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
  if (!response.ok) {
    throw new Error(localizedError(payload.error || `HTTP ${response.status}`));
  }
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
    ? t("onboarding.connected", {
      plan: String(state.status?.plan || "READY").toUpperCase(),
      persisted: state.status?.key_persisted ? t("onboarding.persisted") : "",
    })
    : t("onboarding.notConnected");
  $("#onboarding-watchlist-status").textContent = hasWatchlist
    ? t("onboarding.configured", { count: state.watchlist.length })
    : t("onboarding.addOne");
  $("#onboarding-scan-status").textContent = completed
    ? t("onboarding.complete")
    : state.onboardingError || (connected && hasWatchlist
      ? t("onboarding.ready")
      : t("onboarding.waiting"));
  $("#onboarding-key-action").hidden = connected;
  $("#onboarding-watchlist-action").textContent = hasWatchlist
    ? t("onboarding.editList")
    : t("onboarding.addStocks");
  $("#onboarding-scan-action").disabled = !connected || !hasWatchlist || state.scanInProgress;
  $("#onboarding-scan-action").textContent = state.scanInProgress
    ? t("onboarding.scanning")
    : t("onboarding.startScan");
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
  return value == null ? "—" : `$${Number(value).toLocaleString("en-US", { maximumFractionDigits: 2 })}`;
}

function formatTime(value) {
  if (!value) return t("time.neverScanned");
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString(state.locale === "en" ? "en-US" : "zh-CN", { hour12: false });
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
    const pressure = row.signals?.[0] || specificRisk || t("detail.noPressure");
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
            <span class="level-badge ${scoreClass(row.level)}">${escapeHtml(localizedDataText(row.level))}</span>
          </div>
        </td>
        <td><span class="direction-badge">${escapeHtml(localizedDataText(row.direction))}</span></td>
        <td><div class="pressure">${escapeHtml(localizedDataText(pressure))}</div></td>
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
        <strong>${escapeHtml(t("detail.select"))}</strong>
        <p>${escapeHtml(t("detail.selectDescription"))}</p>
      </div>`;
    return;
  }
  const metrics = (row.metrics || []).map((metric) => {
    const trace = metric.retrieved_at
      ? `${metric.cached ? t("trace.cached") : t("trace.fresh")} · ${t("trace.retrieved")} ${formatTime(metric.retrieved_at)}`
      : "";
    const age = metric.age_hours == null ? "" : ` · ${t("trace.age")} ${Number(metric.age_hours).toFixed(1)}h`;
    const display = state.locale === "en" && metric.key === "social" && metric.value != null
      ? `${Number(metric.value).toFixed(0)} mentions`
      : metric.display;
    const metricLabel = metric.key === "borrow"
      ? t("detail.shortCost")
      : localizedDataText(metric.label);
    return `
    <div class="metric">
      <div class="metric-line">
        <span>${escapeHtml(metricLabel)}</span>
        <strong>${escapeHtml(display)} · ${metric.score == null ? "—" : Number(metric.score).toFixed(0)}</strong>
      </div>
      <div class="metric-track"><span style="width:${metric.score == null ? 0 : Math.max(0, Math.min(100, metric.score))}%"></span></div>
      <div class="metric-meta">
        ${escapeHtml(metric.source)}${metric.observed_at ? ` · ${escapeHtml(metric.observed_at)}` : ""}
        ${trace ? `<br>${escapeHtml(trace + age)}` : ""}
        ${metric.note ? `<br>${escapeHtml(localizedDataText(metric.note))}` : ""}
      </div>
    </div>
  `}).join("");
  const signals = row.signals?.length
    ? row.signals.map((item) => `<li>${escapeHtml(localizedDataText(item))}</li>`).join("")
    : `<li>${escapeHtml(t("detail.noSignals"))}</li>`;
  const risks = (row.risks || []).map((item) => `<li>${escapeHtml(localizedDataText(item))}</li>`).join("");
  const borrowMetric = (row.metrics || []).find((metric) => metric.key === "borrow");
  const borrowFee = Number(borrowMetric?.value);
  const hasBorrowFee = Number.isFinite(borrowFee) && borrowFee >= 0;
  const shortCostLevel = !hasBorrowFee
    ? ""
    : borrowFee >= 30
      ? t("detail.shortCostExtreme")
      : borrowFee >= 10
        ? t("detail.shortCostHigh")
        : borrowFee >= 3
          ? t("detail.shortCostMedium")
          : t("detail.shortCostLow");
  const costForDays = (days) => (10000 * (borrowFee / 100) * days / 360);
  const shortCostCard = hasBorrowFee
    ? `
      <div class="short-cost-card">
        <div class="short-cost-head">
          <div>
            <span>${escapeHtml(t("detail.shortCost"))}</span>
            <strong>${escapeHtml(t("detail.shortCostRate"))} ${borrowFee.toFixed(2)}%</strong>
          </div>
          <span class="short-cost-level">${escapeHtml(shortCostLevel)}</span>
        </div>
        <div class="short-cost-basis">${escapeHtml(t("detail.shortCostBasis"))}</div>
        <div class="short-cost-grid">
          <div><span>${escapeHtml(t("detail.shortCostDay"))}</span><strong>$${costForDays(1).toFixed(2)}</strong></div>
          <div><span>${escapeHtml(t("detail.shortCostWeek"))}</span><strong>$${costForDays(7).toFixed(2)}</strong></div>
          <div><span>${escapeHtml(t("detail.shortCostMonth"))}</span><strong>$${costForDays(30).toFixed(2)}</strong></div>
        </div>
        <p>${escapeHtml(t("detail.shortCostBoundary"))}</p>
      </div>`
    : `
      <div class="short-cost-card short-cost-missing">
        <div class="short-cost-head"><span>${escapeHtml(t("detail.shortCost"))}</span></div>
        <p>${escapeHtml(t("detail.shortCostMissing"))}</p>
      </div>`;
  panel.innerHTML = `
    <div class="detail-content">
      <div class="detail-head">
        <div class="detail-symbol">
          <strong>${escapeHtml(row.symbol)}</strong>
          <span>${escapeHtml(row.label)} · ${formatPrice(row.price)}</span>
        </div>
        <div class="detail-score">
          <strong>${row.crowding_score ?? "—"}</strong>
          <span>${escapeHtml(t("detail.crowding"))} · ${escapeHtml(t("detail.coverage"))} ${Number(row.coverage || 0).toFixed(0)}% · ${escapeHtml(localizedDataText(row.confidence || "待验证"))}</span>
        </div>
      </div>
      ${shortCostCard}
      <div class="detail-section">
        <h3>${escapeHtml(t("detail.metrics"))}</h3>
        ${metrics}
      </div>
      <div class="detail-section">
        <h3>${escapeHtml(t("detail.signals"))}</h3>
        <ul class="signal-list">${signals}</ul>
      </div>
      <div class="detail-section">
        <h3>${escapeHtml(t("detail.risks"))}</h3>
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
    ? (state.locale === "en"
      ? `Data source connected${plan ? ` · ${plan}` : ""}${state.status?.key_persisted ? " · saved locally" : ""}`
      : `数据源已连接${plan ? ` · ${plan}` : ""}${state.status?.key_persisted ? " · 本机已保存" : ""}`)
    : t("key.placeholder");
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
  $("#config-watchlist-count").textContent = t("config.watchlistCount", {
    count: state.watchlist.length,
  });
  $("#config-budget-preview").textContent = t("config.callCount", {
    count: currentRequestBudget(),
  });
  const hardBudget = Number(state.status?.hard_call_budget || state.status?.default_call_budget || 0);
  $("#config-hard-budget").textContent = hardBudget
    ? t("config.callCount", { count: hardBudget })
    : "—";
  $("#custom-call-budget-input").max = hardBudget || "";
}

function setTickerValidation(key, type = "", vars = {}) {
  state.tickerValidation = { key, type, vars };
  const element = $("#ticker-validation");
  element.textContent = t(key, vars);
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
    setTickerValidation("watchlist.presetAlready", "success", { source: sourceLabel });
    toast(t("watchlist.presetOnList", { source: sourceLabel }));
    return;
  }
  state.watchlist.push(...additions);
  renderWatchlist();
  setTickerValidation("watchlist.presetAdded", "success", {
    source: sourceLabel,
    count: additions.length,
  });
  toast(t("watchlist.presetAddedToast", {
    source: sourceLabel,
    count: additions.length,
  }));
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
      >${symbol}${added ? ` · ${escapeHtml(t("watchlist.selected"))}` : ""}</button>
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
    const templateName = t(template.nameKey);
    return `
      <div class="stock-template">
        <div>
          <strong>${escapeHtml(templateName)}</strong>
          <span>${escapeHtml(template.symbols.join(" · "))}</span>
        </div>
        <button
          class="button secondary"
          type="button"
          data-template-index="${index}"
          ${missing ? "" : "disabled"}
        >${missing ? escapeHtml(t("watchlist.addCount", { count: missing })) : escapeHtml(t("watchlist.allAdded"))}</button>
      </div>
    `;
  }).join("");
  templates.querySelectorAll("[data-template-index]").forEach((button) => {
    button.addEventListener("click", () => {
      const template = STOCK_TEMPLATES[Number(button.dataset.templateIndex)];
      addCuratedStocks(template.symbols, t(template.nameKey));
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
    ? t("watchlist.titleReached", { count: state.watchlist.length, threshold })
    : t("watchlist.titleBelow", { count: state.watchlist.length, threshold });
  $("#watchlist-items").innerHTML = state.watchlist.map((item) => `
    <div class="watch-item">
      <div><strong>${escapeHtml(item.symbol)}</strong><span>${escapeHtml(item.label)}</span></div>
      <button class="remove-button" type="button" data-remove="${escapeHtml(item.symbol)}" aria-label="${escapeHtml(t("watchlist.removeAria", { symbol: item.symbol }))}">×</button>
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
    toast(t("status.invalidKey"), true);
    return;
  }
  button.disabled = true;
  button.textContent = t("status.validating");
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
    toast(t("status.connected", {
      plan: String(result.plan || "ready").toUpperCase(),
    }));
    await continueOnboarding({ autoScan: true });
  } catch (error) {
    input.value = "";
    toast(error.message, true);
  } finally {
    button.disabled = false;
    button.textContent = t("key.connect");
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
    toast(t("status.disconnected"));
  } catch (error) {
    toast(error.message, true);
  }
});

async function runScan({ firstRun = false } = {}) {
  if (state.scanInProgress) return;
  if (!state.status?.has_api_key) {
    toast(t("status.keyFirst"), true);
    if (state.onboardingPending) openOnboarding();
    return;
  }
  if (state.watchlist.length === 0) {
    setOnboardingPending(true);
    toast(t("status.watchlistFirst"), true);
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
  label.textContent = t("status.scanning", { seconds: 0 });
  const timer = setInterval(() => {
    elapsed += 1;
    label.textContent = t("status.scanning", { seconds: elapsed });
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
    toast(t(firstRun ? "status.firstScanDone" : "status.refreshDone", { seconds }));
  } catch (error) {
    if (firstRun || state.onboardingPending) {
      state.onboardingError = t("status.scanFailed", { error: error.message });
      setOnboardingPending(true);
      openOnboarding();
    }
    toast(error.message, true);
  } finally {
    clearInterval(timer);
    label.textContent = t("actions.scan");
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
    toast(t("status.thresholdPositive"), true);
    return;
  }
  if (!Number.isInteger(customBudget) || customBudget < 1) {
    toast(t("status.budgetPositive"), true);
    return;
  }
  const hardBudget = Number(state.status?.hard_call_budget || 0);
  if (hardBudget && customBudget > hardBudget) {
    toast(t("status.budgetLimit", { limit: hardBudget }), true);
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
    toast(t("status.configSaved"));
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
    setTickerValidation("watchlist.invalidFormat", "error");
    toast(t("watchlist.invalidTicker"), true);
    return;
  }
  if (state.watchlist.some((item) => item.symbol === symbol)) {
    setTickerValidation("watchlist.duplicate", "success", { symbol });
    toast(t("watchlist.duplicateToast", { symbol }));
    return;
  }
  if (!state.status?.has_api_key) {
    setTickerValidation("watchlist.connectFirst", "error");
    toast(t("watchlist.connectFirstToast"), true);
    return;
  }

  button.disabled = true;
  button.textContent = t("status.validating");
  setTickerValidation("watchlist.validating", "", { symbol });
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
    setTickerValidation("watchlist.verified", "success", {
      symbol: result.symbol,
      label: result.label,
      price,
      exchange,
    });
    const threshold = Number(state.preferences.watchlist_warning_threshold || 30);
    toast(
      state.watchlist.length >= threshold
        ? t("watchlist.addedThreshold", {
          symbol: result.symbol,
          count: state.watchlist.length,
        })
        : t("watchlist.added", { symbol: result.symbol })
    );
  } catch (error) {
    setTickerValidation("watchlist.validationFailed", "error", {
      symbol,
      error: error.message,
    });
    toast(error.message, true);
  } finally {
    button.disabled = false;
    button.textContent = t("watchlist.validateAdd");
  }
});

$("#ticker-input").addEventListener("input", () => {
  setTickerValidation("watchlist.validationHint");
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
        ? t("watchlist.savedThreshold", { count: state.watchlist.length })
        : t("watchlist.saved")
    );
    await continueOnboarding({ autoScan: true });
  } catch (error) {
    toast(error.message, true);
  }
});

$$(".language-option").forEach((button) => {
  button.addEventListener("click", () => {
    state.onboardingError = "";
    setLocale(button.dataset.locale);
  });
});

state.locale = storedLocale();
applyStaticTranslations();
load();
