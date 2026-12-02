# Agent Evals

CommentDetoxifier 中由 Agent 進行的修改與自動化流程之驗收標準與守門。

## Baseline Engineering Gates

逐項指令見 [AGENTS.md](../../AGENTS.md#指令commands)。目前沒有自動測試套件。

- `python3 -m py_compile *.py utils/*.py` — 所有模組可編譯。
- 最小 smoke（需模型或 OpenAI key，需先詢問）：`TOXICITY_BACKEND=classifier python3 main.py` 對一筆固定輸入能跑完 detect（+ 若 toxic，detoxify）。

## Workflow Eval Criteria

1. **Correctness / Schema**：LLM 回覆能解析為 `config.py` 的 schema；六個毒性標籤在訓練、評估、推理的順序一致。
2. **Boundary safety**：diff 不含憑證或被忽略的產物；不改 submodule 內容。
3. **Degradation & Reviewability**：後端失敗時回傳可辨識的 error type 並 fallback（見 [specs/runtime-backends-spec.md](../specs/runtime-backends-spec.md)）；失敗案例記錄到 [rules/evaluation-safety-rules.md](../rules/evaluation-safety-rules.md)。
