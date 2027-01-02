# AGENTS

**Detox.io（CommentDetoxifier）** 的根層 Agent 指引與**全 repo 不可退化規則**（Python 3 + PyTorch + Hugging Face Transformers，OpenAI API，Sesame/Karen git submodules）。共用術語、Repository Map、日常流程與唯一完整的文件分工表在 [README.md](README.md)；`docs/` 分類與功能導覽在 [docs/README.md](docs/README.md)。

## 指令（Commands）

離線回歸測試使用 Python 內建的 unittest 和專案既有依賴。先跑最小相關檢查；交接或跨模組變更前跑完整檢查：

```bash
python3 -m unittest discover -s tests -v              # 模擬 API 和模型，不下載權重
python3 -m py_compile *.py utils/*.py tests/*.py       # 全模組語法檢查
TOXICITY_BACKEND=classifier python3 main.py             # 最小 smoke：互動式 detect + detoxify（需模型；openai 改寫需 key，先詢問）
git submodule update --init --recursive                 # 初始化 Sesame / Karen 訓練工具
python3 -m bert.train --help                            # Sesame 訓練 CLI（完整範例見 docs/workflows/training-workflow.md）
```

## 邊界（Boundaries）

### 必做（Always）

- 編輯前先讀 `README.md`（術語、Repository Map、文件分工）與 `docs/README.md`（功能導覽）；接續工作時先看 `HANDOFF.md`、`git status --short`，並 `git fetch` 確認未落後 `origin/main`。
- 編輯某區域前先讀對應契約（從 `docs/README.md` 導覽）；介面/契約、模型/產物變更依 [docs/rules/collaboration-rules.md](docs/rules/collaboration-rules.md) 的守門清單同步文件與 `.env.example`。
- 文件保持整體一致：編輯任何文件都先讀周邊段落，避免矛盾、重複或局部補丁；規則見 [docs/rules/documentation-rules.md](docs/rules/documentation-rules.md)，變更後依 [docs/workflows/documentation-sync-workflow.md](docs/workflows/documentation-sync-workflow.md) 同步。
- 完成前檢查 diff 與語法檢查；回報驗證了什麼、沒驗證什麼。
- **合作方式**：把自己當成平等的合作者；不同意或看到風險就直說，並講出理由。不確定的事要標明是推測，看不出目的時先問。解釋原因時從事實一步步講到結論，不跳步。
- 進行中狀態改變或無剩餘工作時更新 `HANDOFF.md`（目標 <= 2,000 tokens，上限 6 KiB UTF-8）；不要把 `TODO.md` 的待辦複製進去。

### 先問（Ask first）

- 安裝新依賴、刪除資料或 checkpoint、push、部署（任務已授權者除外）。
- 啟動訓練（GPU、W&B）或任何會呼叫 OpenAI API 的執行（費用）；升級 submodule 指標。
- 契約不明確或修正會跨模組變成大型重構時：回報已驗證的事實與最小可行選項，再請求決定。

### 禁止（Never）

- 提交任何金鑰/Token/敏感資料（含範例中的真實 key）或 `.env`；所有外部憑證一律以環境變數注入。
- 提交被忽略的產物：`cache/`、`results/`、`wandb/`、`venv/`、`app.log`、原始資料集。
- 把 `TODO.md` 或 `REVIEW.md` 中未指派的項目當作要接續的工作。
- 在 `config.py` 以外寫死路徑、模型名稱、後端或超參數。

## 文件與 Skills（Documentation & Skills）

`docs/` 包含：

- 精確規格與架構（`specs/`）、必守規則與守門（`rules/`）
- Repo 專屬的依序流程（`workflows/`）與判斷用指南（`guide/`）
- 設計理由（`design/`）與可攜 Agent 包（`agents/`）

用 [docs/README.md](docs/README.md) 找到相關文件與子系統契約再編輯。

`skills/` 存放可攜、可獨立使用的 Agent skills；repo 專屬流程放 `docs/workflows/`（放置規則見 `docs/README.md`）。索引見 [skills/README.md](skills/README.md)。

## 全 repo 不可退化規則（Repo-wide non-regression invariants）

- **可插拔後端**：毒性偵測與改寫後端以環境變數（`TOXICITY_BACKEND`、`DETOXIFY_BACKEND`）切換，不允許把某一後端寫死成唯一可用路徑。契約見 [docs/specs/runtime-backends-spec.md](docs/specs/runtime-backends-spec.md)。
- **介面與 Schema 只有一份權威定義**：CLI 輸入/輸出與核心資料結構以 `config.py` 的 Pydantic model（`LLMReply`、`ToxicityReply`）與 `docs/specs/` 為準；API（FastAPI）啟用後以 OpenAPI（`/docs`）與 [docs/specs/api-spec.md](docs/specs/api-spec.md) 的版本化契約為準。
- **Submodule 邊界**：`third_party/sesame`（BERT-family 訓練工具）、`third_party/karen`（LLM 訓練/實驗工具）；本 repo runtime 不依賴 submodule 的內部 Python API，只依賴其輸出產物的目錄與 `from_pretrained` 合約。
- **契約變更同步文件與範例**：新增/改名環境變數、調整 API request/response 或輸出欄位（meta）時，同步更新 `.env.example` 與對應文件（清單見 [docs/rules/collaboration-rules.md](docs/rules/collaboration-rules.md)）。
- **產物不進 repo**：所有模型、tokenizer、資料快取落在 `cache/`，評估輸出落在 `results/`。

## 工程紀律與追蹤（Engineering discipline & tracking）

- **把反覆犯的錯變成可執行的約束**：重現反覆出現的 bug 或審查發現，盡可能收緊模組邊界並加上針對性的自動檢查；只對無法可靠檢查的判斷保留文字規則。陷阱記錄在 [docs/agents/provenance.md](docs/agents/provenance.md)。
- **文件分工**：哪個檔案負責什麼見 [README.md](README.md#文件分工documentation-ownership)；此處不重複逐檔對照或待辦。路由改變時更新 `docs/README.md`；資料夾職責改變時才更新 `README.md` 的 Repository Map。
