# Agent Guardrails

本文件補充 [AGENTS.md](../../AGENTS.md)，列出適用於任何 AI coding agent（Antigravity、Claude Code、Codex、Cursor 等）的工具無關邊界。

## Soft Rules vs. Hard Guardrails

判斷型偏好留在 Markdown 文字；不可退化的不變量用確定性的腳本、schema、hook 或自動測試守住。

| 層級 | 目的 | 在 CommentDetoxifier 的位置 |
| --- | --- | --- |
| **Soft Rules（文字）** | 寫作風格、設計取捨、審查習慣 | `AGENTS.md`、[rules/collaboration-rules.md](../rules/collaboration-rules.md)、[design/](../design/) |
| **Hard Guardrails（確定性）** | 抓語法錯誤、schema 漂移、產物外洩 | `python3 -m py_compile *.py utils/*.py`、`config.py` 的 Pydantic schema（`LLMReply`、`ToxicityReply`）、`.gitignore`；pytest 尚未引入（見 `TODO.md`） |

## Non-Negotiable Boundaries

全 repo 不可退化規則見 [AGENTS.md](../../AGENTS.md#全-repo-不可退化規則repo-wide-non-regression-invariants)；以下只補 Agent 協作與自動化特有的邊界。

- **憑證**：不把 `OPENAI_API_KEY` 或任何 key 寫入檔案、log、commit；`.env` 不提交。
- **本地產物**：不提交 `cache/`、`results/`、`wandb/`、`venv/`、`app.log` 與被忽略的原始資料集。
- **有成本的執行**：未經同意不啟動訓練（GPU、W&B）或 OpenAI 呼叫（計費）。
- **Submodule**：不直接修改 `third_party/sesame`、`third_party/karen` 的內容；升級只動 submodule 指標，且需先詢問。
