# Agent Workflows

CommentDetoxifier 中設計、評估與排程週期性 Agent 任務的工具無關生命週期（`Scope → Build → Eval → Schedule`）。

## Scope → Build → Eval → Schedule

1. **Scope**：定義最小 v0 邊界——輸入、可寫入路徑、唯讀來源與明確的非目標。
2. **Build**：重用 `config.py`、`CommentDataset` 與既有 backend 介面，不寫臨時腳本。
3. **Eval**：自動化前先依 [evals.md](evals.md) 手動驗證。
4. **Schedule**：手動執行穩定通過 Eval 後，才加上排程或批次頻率，並把摘要輸出到可審查的資料夾（`results/`）。

## Candidate Workflows & Next Directions

- **Golden set 回歸**：輸入：golden set（hash + 期望行為，見 [rules/evaluation-safety-rules.md](../rules/evaluation-safety-rules.md)）。輸出：before/after label 觸發率與失敗案例。Eval gate：toxic labels 下降、無 invalid_llm_output 增加。
- **文件同步**：每次變更後依 [workflows/documentation-sync-workflow.md](../workflows/documentation-sync-workflow.md) 更新受影響文件。
- **Next Directions**：pytest 落地後，把 smoke 與 schema parse 測試接進 CI（見 `TODO.md`）。
