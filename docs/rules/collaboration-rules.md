# 協作規則（Collaboration rules）

角色分工、權責邊界與變更守門流程。由原 `AGENTS.md` 第 3、4 節移入；不可退化的全 repo 規則仍在 [AGENTS.md](../../AGENTS.md)。專案新增功能、調整架構或引入新團隊成員時，以本文件作為協作與決策依據。

## 1. 角色與權責（Who owns what）

### 1.1 角色定義（可由同一人兼任）

- Tech Lead（Owner）
  - 擁有架構決策、介面契約與跨模組協作裁決權
- Backend Engineer（API/Service）
  - 擁有 FastAPI 服務、請求/回應 schema、效能與併發、部署形態
- Frontend Engineer（Demo/UI）
  - 擁有 demo user flow、UI 狀態機、與 API 的整合契約
- ML Engineer（Classifier）
  - 擁有 toxic classifier 的訓練、評估、checkpoint 管理與指標回歸
- LLM Engineer（Detoxify）
  - 擁有 OpenAI prompt/schema、local LLM prompt、以及改寫品質與安全策略
- Data Steward（Data/Privacy）
  - 擁有資料來源、標註/清理、匿名化策略、資料落盤與保存期限
- QA / Safety Reviewer
  - 擁有 golden set、回歸測試、極端內容處理規則與驗收門檻

### 1.2 文件維護人（Maintainers）

各文件「內容負責什麼」見根目錄 [README.md](../../README.md#文件分工documentation-ownership)；此處只記「由誰維護」。

- [specs/architecture-spec.md](../specs/architecture-spec.md)：Tech Lead
- [specs/api-spec.md](../specs/api-spec.md)：Backend Engineer（與 Frontend Engineer 共同維護）
- [specs/runtime-backends-spec.md](../specs/runtime-backends-spec.md)：Tech Lead（與 ML/LLM Engineer 共同維護）
- [workflows/training-workflow.md](../workflows/training-workflow.md)：ML Engineer（Sesame）、LLM Engineer（Karen）
- [specs/data-spec.md](../specs/data-spec.md)：Data Steward（與 ML Engineer 共同維護）
- [rules/evaluation-safety-rules.md](evaluation-safety-rules.md)：QA / Safety Reviewer（與 ML/LLM Engineer 共同維護）
- `.env.example`：Backend Engineer（若無 API 則由 Tech Lead 代理）

## 2. 協作流程（How we change things）

### 2.1 變更分類

- A. 介面/契約變更（高風險）
  - 例：新增/改名環境變數、改輸出欄位、改 API schema、改 prompt 的結構化輸出格式
- B. 模型/產物變更（中風險）
  - 例：換 toxic classifier checkpoint、調整 tokenizer、換 local LLM run dir 結構
- C. 內部實作變更（低風險）
  - 例：重構程式碼、效能優化、不影響外部觀察行為

### 2.2 介面/契約變更守門（A 類必做）

- 新增/改名環境變數 → 更新 `.env.example` 與 [guide/development-guide.md](../guide/development-guide.md)
- 調整 API request/response → 更新 [specs/api-spec.md](../specs/api-spec.md)（含範例與錯誤碼）
- 調整輸出字段（detect/detoxify 的 meta）→ 更新 [specs/architecture-spec.md](../specs/architecture-spec.md) 與 [specs/api-spec.md](../specs/api-spec.md)
- 更新最小範例（README 快速開始或 docs 中的 sample payload）
- 補齊回歸項（至少：一筆固定輸入的 detect + detoxify smoke 能跑通）

### 2.3 訓練/資料變更守門（B 類必做）

- 更新 [workflows/training-workflow.md](../workflows/training-workflow.md) 與 [specs/data-spec.md](../specs/data-spec.md) 中的「資料欄位/來源/切分」與「run directory」約定
- 更新或新增一次評估輸出（metrics/混淆/錯誤案例）並記錄在 [rules/evaluation-safety-rules.md](evaluation-safety-rules.md)（或連到實驗追蹤工具）
