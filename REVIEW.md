# REVIEW

## 待驗收（Awaiting review）

- [ ] 採用可攜文件範式（docs: adopt portable documentation paradigm）
  - **Delivered:** `docs/*.md` 移入 `specs/`、`rules/`、`workflows/`、`guide/`、`design/` 並加分類後綴；`doc-map.md` + `index.md` 合併為 `docs/README.md`；原 `AGENTS.md` 的角色/守門流程移到 `docs/rules/collaboration-rules.md`、SSOT 優先序與命名規則移到 `docs/rules/documentation-rules.md`、文檔更新模塊移到 `docs/workflows/documentation-sync-workflow.md`；README 的 Key Improvements 移到 `docs/design/design-notes.md`。
  - **Evidence:** `python3 -m py_compile *.py utils/*.py` 通過；所有相對連結指向存在的檔案。
  - **Review focus:** (1) SSOT 優先序改寫為新資料夾後的順序是否符合意圖；(2) Root 核心文檔規則從 3 份改為 5 份（加入 HANDOFF/REVIEW）；(3) TODO 的 Agent-friendly / Author-driven 歸類；(4) `skills/README.md` 的 skill 入口檔約定由 README.md 改為 SKILL.md。
