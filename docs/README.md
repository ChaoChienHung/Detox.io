# Docs

本頁依用途對應 `docs/`，並把各功能導向起始文件。術語、資料夾職責與各根目錄檔案負責什麼，見根目錄 [README.md](../README.md)（文件分工）。本頁不是逐檔索引。（由原 `docs/doc-map.md` 與 `docs/index.md` 合併而來。）

## 依任務查找（Find by task）

- 第一次加入專案的閱讀順序：根目錄 `README.md` → `AGENTS.md` → 本頁 → [specs/architecture-spec.md](specs/architecture-spec.md) → [guide/development-guide.md](guide/development-guide.md) → [specs/runtime-backends-spec.md](specs/runtime-backends-spec.md)。
- 編輯專案文件前：讀 [rules/documentation-rules.md](rules/documentation-rules.md) 與受影響文件的周邊段落。
- 改了行為、介面、資料、流程或文件之後：依 [workflows/documentation-sync-workflow.md](workflows/documentation-sync-workflow.md) 同步。
- 介面/契約、模型/產物變更前：讀 [rules/collaboration-rules.md](rules/collaboration-rules.md) 的守門清單。
- 改某個功能前：依下方功能導覽讀它的契約。
- Repo 專屬流程看 `workflows/`；可攜 skills 看 [../skills/README.md](../skills/README.md)。

## 功能導覽（Feature navigation）

| 功能 / 範圍 | 主要資料夾 | 先讀 |
| --- | --- | --- |
| 系統架構、模組邊界、資料流、觀測面 | `main.py`、`config.py` | [specs/architecture-spec.md](specs/architecture-spec.md) |
| Detect/Detoxify 後端契約、切換與回歸建議 | `main.py`、`config.py`、`.env.example` | [specs/runtime-backends-spec.md](specs/runtime-backends-spec.md) |
| API 契約與錯誤碼（FastAPI 落地後需與 OpenAPI 同步） | （尚未實作） | [specs/api-spec.md](specs/api-spec.md) |
| 資料欄位、隱私/匿名化、落盤規範 | `data/`、`dataset.py` | [specs/data-spec.md](specs/data-spec.md) |
| 指標、golden set、拒絕策略與失敗案例 | `eval.py` | [rules/evaluation-safety-rules.md](rules/evaluation-safety-rules.md) |
| Sesame/Karen 訓練工作流與產物目錄約定 | `third_party/`、`train.py` | [workflows/training-workflow.md](workflows/training-workflow.md) |
| 本機開發、環境變數、常用指令與除錯 | `.env.example` | [guide/development-guide.md](guide/development-guide.md) |
| 部署/維運、資源策略、日誌與健康檢查 | — | [guide/operations-guide.md](guide/operations-guide.md) |
| 設計哲學與取捨脈絡 | — | [design/design-notes.md](design/design-notes.md) |
| 角色分工與變更守門 | — | [rules/collaboration-rules.md](rules/collaboration-rules.md) |
| Agent 護欄、Evals、工作流、失敗紀錄 | — | [agents/](agents/) |

## 分類與放置規則（Classification & placement rules）

`docs/` 依「文件回答什麼問題、讀者是否必須遵守」分類，不依作者或讀者。只建立有內容的資料夾。

| 資料夾 | 回答 | 約束力 | 本 repo 範例 |
| --- | --- | --- | --- |
| `specs/` | 系統精確如何運作：架構、schema、資料流、行為 | 描述性；權威 | architecture、api、runtime-backends、data |
| `rules/` | 什麼不能退化；交付前要驗證什麼 | 必須遵守 | evaluation-safety、collaboration、documentation |
| `workflows/` | 如何依序完成一件 repo 任務 | 照步驟做 | training、documentation-sync |
| `guide/` | 判斷用知識：原則、影響範圍、維護與除錯筆記 | 依判斷套用 | development、operations |
| `templates/` | 本 repo 內使用的填寫範本 | 可選 | （尚無） |
| `design/` | 為什麼這樣設計：原則、取捨、決策、演進 | 解釋；不具約束 | design-notes |
| `tech/` | 用了哪些技術、目前如何實作 | 描述性 | （尚無） |
| `agents/` | 可攜的 Agent 護欄、Evals、工作流、失敗紀錄 | 依檔案 | 唯一例外資料夾；見下 |
| `local/` | 只留在這台電腦的私人筆記與草稿 | 不約束；不進 Git，正式文件不連到這裡 | — |

放置規則：

- **流程 vs 知識 vs 條件**：固定的端到端步驟放 `workflows/`；判斷原則與影響範圍放 `guide/`；結果必須滿足的條件放 `specs/` 或 `rules/`。流程與指南連到 spec，不複製 schema。
- **Spec vs rules**：定義只在 `specs/`（一個主題一份）；每條規則寫「什麼不能退化」並連到 spec 細節。
- **Workflow vs skill**：依可攜性決定。可攜、可獨立觸發的任務放 `../skills/`；本 repo 專屬流程放 `workflows/`。一個流程只有一個家。
- **需求 vs 來由**：需求放 `rules/` 或 `guide/`；怎麼來的放 `design/`，雙向連結。
- **`agents/` 例外**：它鏡像可攜的範本包，內容可跨 repo 重用，所以獨立成資料夾；每個檔案仍對應一種用途（guardrails = rules、workflows = workflow、evals = 驗收、provenance = 紀錄）。連到 `AGENTS.md` 與 `rules/`，不重複內容。

## 維護（Maintenance）

- 只更新實際受影響的文件；不維護逐檔索引。
- 路由或分類改變時更新本頁；資料夾職責改變時才更新根目錄 `README.md` 的 Repository Map。
- 使用 kebab-case。檔名帶分類後綴（`README.md` 除外）：`-spec.md`、`-rules.md`、`-workflow.md`、`-guide.md`、`-templates.md`、`-design.md`；跨主題設計文件可改用 `design-` 開頭。`tech/` 無後綴；`agents/` 檔名依範本包。
