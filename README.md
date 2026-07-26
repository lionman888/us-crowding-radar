# US Crowding Radar

[简体中文](README.md) | [English](README_EN.md)

[![CI](https://github.com/lionman888/us-crowding-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/lionman888/us-crowding-radar/actions/workflows/ci.yml)

一个本地优先、只读、可解释的美股拥挤交易风险监控工具。

它不预测股票涨跌，也不执行交易。它将做空比例、借券费率、暗池成交、期权结构和 Reddit 热度整理为可检查的拥挤度评分；FTD 在取得可靠的成交额或流通股本分母前只作背景展示。每个分项保留原始值、来源时间、缓存状态、数据年龄、覆盖率和缺失原因。

![US Crowding Radar dashboard](docs/assets/dashboard.png)

当前为公开 Beta。评分用于整理数据和提示拥挤风险，不构成投资建议。

## 当前功能

- 不设产品级硬上限的美股观察名单；默认 30 只是容量提醒线，超过后提示但不阻止保存。
- 观察名单提供热门股票快捷标签，以及“美股七姐妹”“AI / 半导体”“加密概念”“高波动关注”四组便捷模板；模板只是配置捷径，不代表投资推荐。
- 手动输入股票代码时先调用报价接口验证代码、公司名和可用行情响应，验证通过后才加入待保存名单。
- Clawby 只读白名单适配器；看板 Key 首次验证后保存在本机 `data/provider_credentials.json`，文件权限固定为 `600`，CLI 也可从环境变量读取。
- 配置中心支持修改观察名单提醒线，并可选择“按每只最多八次调用自动计算”或自定义单轮请求预算；服务端安全上限不能被页面绕过。
- CLI 默认单次扫描安全上限为 240 次远程调用；可通过环境变量调整，默认缓存 15 分钟。
- 五项拥挤评分：做空、借券、暗池、期权、社区热度；FTD 作为第六项背景数据展示但暂不计分。
- 详情页把 IB 借券费率展开为“做空持仓成本”，按每 $10,000 空仓估算 1 天、7 天和 30 天参考成本，并明确不含股息补偿、佣金与券商差异。
- 明确区分空头拥挤、多头拥挤和双向拥挤。
- 覆盖率低于 40% 显示“数据不足”；覆盖率低于 70%，或做空／借券／期权三个核心维度少于两项有效时显示“待验证”。
- 本地 HTML 看板，提供筛选、搜索、详情和观察名单管理；支持简体中文／纯英文一键切换，并在当前浏览器保存语言选择。
- 没有通过官方 `/api/account` 校验的 Clawby Key 时，不能执行扫描。
- Bark 与通用 Webhook 告警接口，带阈值和冷却去重。
- 平台中立 CLI，以及 Codex、Claude Code、OpenClaw、Hermes 的 `SKILL.md` 入口。

## 快速开始

只需要 Python 3.10 或更新版本，没有第三方运行依赖。

```bash
git clone https://github.com/lionman888/us-crowding-radar.git
cd us-crowding-radar
python3 -m us_crowding_radar serve
```

打开 `http://127.0.0.1:8786`。已有扫描结果和观察名单无需 Key 即可查看；只有刷新扫描时才需要当前支持的数据源 Key。页面首次验证成功后会把 Key 保存到本机专用凭据文件，更新、服务重启和电脑重启后自动恢复；点击“断开数据源”会同时删除该文件。

页面右上角可使用 `ZH / EN` 切换简体中文或纯英文；首次使用导览中也提供相同开关。语言选择只保存在当前浏览器，不会上传到服务端。

没有 Key 的用户可以从页面直接访问 [Clawby X](https://x.com/openclawby) 或 [Clawby 官网](https://www.openclawby.com/)。

全新安装从空观察名单开始。首次进入会自动显示三步使用引导：连接数据源、添加至少一只股票、执行首次扫描。Key 与观察名单都准备完成后，页面会自动运行第一次真实扫描；如果观察名单被清空，下次进入会再次提示配置。

热门标签和模板来自项目内置的常用标的清单，点击时不产生远程调用；手动输入的陌生代码需要先连接数据源，并使用一次 `Quote for a given stock` 请求验证。模板加入后仍需点击“保存”，首次真实扫描才会开始。

CLI 和自动任务使用环境变量：

```bash
cp .env.example .env
# 在 .env 中配置 CLAWBY_API_KEY，文件已被 Git 忽略
python3 -m us_crowding_radar doctor
python3 -m us_crowding_radar scan
python3 -m us_crowding_radar scan --refresh
```

也可以安装为命令：

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
us-crowding-radar serve
```

工作站、Linux 服务和 SSH 隧道部署说明见 [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)。

## CLI

```bash
python3 -m us_crowding_radar doctor
python3 -m us_crowding_radar watchlist list
python3 -m us_crowding_radar watchlist add GME --label GameStop
python3 -m us_crowding_radar watchlist remove GME
python3 -m us_crowding_radar scan
python3 -m us_crowding_radar scan --refresh
python3 -m us_crowding_radar scan --notify
python3 -m us_crowding_radar serve --port 8786
```

## 数据接口

真实扫描只允许调用以下 Clawby relay 接口：

- `Quote for a given stock`
- `Daily Short Interest for a given stock`
- `Cost-to-borrow from Interactive Brokers`
- `FTDs for a given stock`
- `Dark Pool Prints (trades) summary for a given stock`
- `List of option contracts`
- `Option chain summary (max pain, ITM/OTM)`
- `Daily Reddit mention counts for a given stock`

股票代码在 Clawby 请求中统一转换为 `US:TICKER`。暗池查询使用最近一个工作日；期权先查询有效合约，再选最近的未来到期日。官方文档注明普通报价默认延迟 30 分钟，因此界面不会把它标为实时成交价。

网页观察名单没有固定股票数量限制。名单越长，扫描时间和数据源调用量越高：自动预算按“标的数量 × 最多八项请求”计算；需要主动控制调用量时，可在配置中心切换为自定义预算。提醒阈值只是容量提示，不会截断名单。单轮预算仍受服务端 `CLAWBY_MAX_CALLS_PER_SCAN` 安全上限约束；完整强制刷新在预算不足时会在任何远程请求发生前中止。

数据源的参数和返回结构可能发生漂移。真实 Clawby 响应字段已经固化为脱敏契约 fixture；非空响应缺少必需字段时会明确报“contract mismatch”，不能静默算分。缓存中不会写入 API Key。

Clawby 的 `short_interest` 已按百分数点返回，例如 `0.72` 表示 `0.72%`，不会再次乘以 100；兼容旧数据源的比例型别名时才执行 `0—1` 到百分比的转换。评分规则版本变更后，旧结果会自动失效并要求重新计算。

网页中的手动真实扫描会绕过本地缓存，直接刷新远程数据；CLI 默认使用 15 分钟缓存，只有显式加入 `--refresh` 才强制刷新。

## 评分边界

拥挤度是内部可解释规则，不是 Clawby 官方指标，也不是模型预测。当前权重：

| 维度 | 权重 |
| --- | ---: |
| 做空比例与回补天数 | 25% |
| 做空持仓成本（IB 借券费率） | 20% |
| 暗池 bid/mid/ask 失衡 | 25% |
| Put/Call 与 Max Pain 张力 | 20% |
| Reddit 提及量与日变化 | 10% |

FTD 暂不计入权重。只有实际返回且通过字段契约的维度参与加权，覆盖率单独显示。Reddit 下降只显示为“热度回落”，不加分且不参与多空方向。详细阈值、方向判断和限制见 [`docs/SCORING.md`](docs/SCORING.md)。

## 通知

```bash
NOTIFY_PROVIDER=bark
NOTIFY_BASE_URL=https://api.day.app
NOTIFY_KEY=
NOTIFY_TARGET=us-crowding-radar
ALERT_SCORE_THRESHOLD=70
ALERT_COOLDOWN_HOURS=6
```

也支持 `NOTIFY_PROVIDER=webhook`。通知除了分数阈值，还要求覆盖率至少 70%、三个核心维度至少两项有效、可信度通过且不是陈旧核心数据。Bark 和 Webhook 的真实终端发送需要用户自己的配置；默认测试不会发出外部通知。

## Agent 兼容

核心始终是同一个 Python CLI 和本地 HTTP 服务。Agent Skill 不重新实现采集或评分：

- `skills/us-crowding-radar/`：Hermes tap 与 OpenClaw workspace。
- `.agents/skills/us-crowding-radar/`：Codex 与 OpenClaw 项目发现。
- `.claude/skills/us-crowding-radar/`：Claude Code 项目 Skill。

四个平台的权限系统并不完全相同；Skill 只描述共同工作流，不宣称插件系统完全一致。

## 测试

```bash
python3 -m unittest discover -s tests -v
node --check us_crowding_radar/web/app.js
python3 -m compileall -q us_crowding_radar
python3 scripts/release_check.py
```

默认测试全部使用本地 fixture 或 mock，不会调用 Clawby、Bark 或 Webhook。真实调用必须单独记录为 live integration test。

## 安全

- 服务默认且只允许绑定回环地址。
- 浏览器提供密码型 Key 输入框且不回显 Key；通过官方账户接口验证后，只写入 Git 忽略的本机 `data/provider_credentials.json`，权限为 `600`，不会进入缓存、扫描历史或 API 响应。
- 未验证 Key 时扫描按钮不可用且扫描接口拒绝请求，但已有扫描结果和观察名单仍然可以查看。
- 服务端拒绝空观察名单扫描；全新安装不会自动写入示例股票。
- 状态接口只返回是否已连接和套餐名称，不返回 Key 原文。
- 所有外部数据调用经过显式只读白名单。
- 不包含券商、下单、钱包、私钥或交易连接器。
- `.env`、缓存、扫描历史和通知状态均被 Git 忽略。

## 已知限制

- 当前评分阈值是第一版研究规则，尚未经过历史回测或收益验证。
- 美股节假日尚未接入正式交易日历；暗池日期目前只跳过周末。
- Clawby 返回字段存在漂移风险，真实扫描后仍需根据现场 payload 加强映射。
- 手动代码验证确认的是当前数据源能够返回匹配的股票与报价记录，不等同于确认实时可交易状态；官方文档注明普通报价默认可能延迟 30 分钟。
- 内置热门标签和模板不会在点击时逐只远程验证；它们是常用代码的本地配置捷径，不构成选股或投资建议。
- FTD 尚无可靠的 ADV 或流通股本归一化分母，当前只显示原始背景数据，不进入总分、方向或告警。
- 期权维度依赖可用合约列表；无有效到期日时会降低覆盖率。
- Reddit 热度是讨论拥挤度，不代表情绪方向或信息真实性。
- 大型观察名单尚未做持续压力测试；实际可用规模仍受数据源套餐速率、响应时间和本机网络影响。
- 本机凭据文件依赖操作系统账号和 `600` 文件权限保护，并非系统钥匙串加密；共享系统账号、无持久数据卷的容器或高安全部署应改用环境变量或外部密钥管理服务。

## 参与贡献

提交 Issue 或 Pull Request 前请阅读 [`CONTRIBUTING.md`](CONTRIBUTING.md) 和 [`SECURITY.md`](SECURITY.md)。不要在公开内容中提交真实 Key、缓存、扫描历史或未脱敏的数据源响应。

## 许可证

本项目使用 [MIT License](LICENSE)。
