# 官方资料依据

核对日期：2026-07-25。

## Clawby

- 官方站点：<https://www.openclawby.com/>
- 官方 API 基址：<https://api.openclawby.com>
- 官方 Skill 包：<https://www.openclawby.com/clawby-data.zip>
- 本项目使用 Skill 包中的 `api/catalog/equities/` 作为接口名称和参数依据。

已核对的官方说明：

- Relay 通过 `POST /api/relay` 调用。
- 认证头为 `X-API-Key`。
- 美股代码格式为 `US:TICKER`。
- 普通股票报价默认延迟 30 分钟。
- 暗池汇总要求真实交易日。
- 期权汇总要求有效到期日，需要先读取可用合约。
- IB 借券费、FTD、每日做空和 Reddit 每日提及属于只读数据接口。

## Agent Skill 兼容

- Codex Manual：<https://developers.openai.com/codex/codex-manual.md>
- Claude Code：<https://code.claude.com/docs/>
- OpenClaw：<https://docs.openclaw.ai/skills>
- Hermes Agent：<https://hermes-agent.nousresearch.com/docs/>
- Agent Skills 规范：<https://agentskills.io/specification>

平台兼容仅指可以由 Agent 调用同一 CLI 工作流，不代表各平台拥有完全相同的权限、插件或调度系统。
