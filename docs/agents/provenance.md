# Provenance & Failure Log

記錄反覆出現的 Agent 陷阱、失敗的 prompt/實驗，以及因此建立的持久護欄。只增不改。

| 日期 | 工作流 / 變更 | 嘗試了什麼 / 哪裡失敗 | 持久修正 / 護欄 |
| --- | --- | --- | --- |
| 2026-12-02 | 採用可攜文件範式 | 本地 checkout 落後 `origin/main` 6 個 commit，第一版文件重整建立在過期檔案上，push 被拒 | 動文件前先 `git fetch` 並比對 `origin/main`；`AGENTS.md` 的 Always 已要求開工前確認 `git status` |

<!-- Append new rows above as workflows evolve. -->
