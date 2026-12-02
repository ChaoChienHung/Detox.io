# 文件規則（Documentation rules）

編輯專案文件前必讀。由原 `AGENTS.md`「文件優先序（SSOT）」與「文件命名與存放規範」移入，並依可攜文件範式更新。

## 1. 文件優先序（SSOT）

若內容互相矛盾，依下列順序判定誰是「正確版本」；需要修正時，優先修正上游文件，避免規格漂移。

1. `AGENTS.md`：不可退化規則與 Agent 必要指引
2. `docs/specs/`、`docs/rules/`：架構、介面、資料、評估與安全等精確規格與必守規則
3. `docs/workflows/`、`docs/guide/`：依序執行的流程與判斷用指南
4. `README.md`：專案定位、快速開始、術語、地圖與文件分工
5. `docs/design/`：設計哲學與取捨（偏動機/脈絡，不作為規格約束）
6. `TODO.md`：下一步工作清單與交付條件

## 2. 命名與存放

- Root 只保留核心文檔：`AGENTS.md`、`README.md`、`HANDOFF.md`、`TODO.md`、`REVIEW.md`；其餘文件一律放入 `docs/`（原規則只列 AGENTS/README/TODO，採用可攜文件範式後加入 HANDOFF/REVIEW）。
- `docs/` 依用途分子資料夾，檔名使用 kebab-case 小寫連字符並帶分類後綴；分類與放置規則見 [docs/README.md](../README.md)。
- 一個事實只有一個家；其他地方用一句話連過去，不複製。

## 3. 一致性

- 編輯任何文件前先讀周邊段落，避免矛盾、重複或局部補丁。
- 變更完成後依 [workflows/documentation-sync-workflow.md](../workflows/documentation-sync-workflow.md) 同步受影響文件。
