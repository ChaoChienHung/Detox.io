# 文件同步流程（Documentation sync workflow）

由原 `AGENTS.md`「文檔更新指令處理模塊」移入。目標是降低協作成本：在完成 feature/refactor/任何 repo 變更之後，不必每次把所有文檔全量重讀，而是以 [docs/README.md](../README.md) 作為索引，僅更新「受影響」的文檔並保持一致性。

## 觸發時機

- 當完成任何 repo 變更（feature/refactor/bugfix/文檔調整）後，需主動評估是否要同步更新文檔
- 當使用者提出「請協助更新項目的相關文檔」類需求時，需按下列流程處理

## 流程

1. 變更盤點：先看此次變更影響到哪些面向（CLI/訓練輸出/評估輸出/dataset pipeline/benchmark recipe/目錄結構/檔名/環境變數/API）
2. 以 [docs/README.md](../README.md) 作為入口：根據功能導覽與分類，定位需要更新的最小文件集合；介面/契約與訓練/資料變更另依 [rules/collaboration-rules.md](../rules/collaboration-rules.md) 的守門清單
3. 分段交付：允許分多輪完成，不要求一次性調整完所有文檔
4. 索引同步：每次有文檔新增/遷移/更名/職責變更，必須同步更新 [docs/README.md](../README.md)；資料夾職責改變時再更新根目錄 `README.md` 的 Repository Map 與文件分工
