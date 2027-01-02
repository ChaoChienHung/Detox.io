# CommentDetoxifier

**CommentDetoxifier**（Detox.io）is a system designed to detect and neutralize harmful online comments. It identifies hateful, abusive, or threatening speech and transforms it into socially acceptable language — preserving the original context and intent. A pluggable toxicity detector (local classifier, OpenAI, or local LLM) flags comments, and a pluggable rewriter (OpenAI or local LLM) detoxifies them; training is delegated to the Sesame and Karen submodules.

## 快速開始（Quick start）

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
cp .env.example .env
python3 main.py
```

若你需要訓練工具（推薦），再初始化 submodules：

```bash
git submodule update --init --recursive
python3 -m pip install -e third_party/sesame
python3 -m pip install -e third_party/karen
```

環境變數與除錯見 [docs/guide/development-guide.md](docs/guide/development-guide.md)。

CLI 只輸出通過偵測的文字。預設最多改寫 3 次，最後一次仍會複查。若偵測失敗或改寫後仍未通過，請讀取標準錯誤輸出與結束碼 1。例如 `Detection failed` 表示無法完成判定。詳見[停止條件](docs/specs/runtime-backends-spec.md#停止條件)。

## 離線測試

在已安裝專案依賴的環境執行 `python3 -m unittest discover -s tests -v`。測試使用暫存目錄、合成資料與模擬的模型及 API 回應，不需要金鑰或模型權重。這些檢查涵蓋程式行為，真實模型的改寫品質另見[評估規則](docs/rules/evaluation-safety-rules.md)。

## 術語（Terminology）

共用詞彙（精確 schema 在 `docs/specs/`）：

- **Detect**：對輸入文字輸出 6 類毒性標籤 `toxic`、`severe_toxic`、`obscene`、`threat`、`insult`、`identity_hate`（可含信心分數與 `THRESHOLD` 判定）。
- **Detoxify**：在盡量保留語意前提下產出「社會可接受」的 revised comment，並附處理 meta。
- **Backend**：Detect（`TOXICITY_BACKEND`：`classifier` 預設、`openai`、`local_llm`）與 Detoxify（`DETOXIFY_BACKEND`：`openai` 預設、`local_llm`）各自可替換的實作。Local LLM 設定：`LOCAL_LLM_RUN_DIR`、`LOCAL_LLM_MODEL_DIR`、`LOCAL_LLM_MAX_NEW_TOKENS`。契約見 [docs/specs/runtime-backends-spec.md](docs/specs/runtime-backends-spec.md)。
- **`LLMReply` / `ToxicityReply`**：`config.py` 中跨後端共用的 Pydantic 結構化輸出 schema。
- **Run directory**：Sesame/Karen 訓練產物的目錄約定（tokenizer 在根目錄、權重在 `model/`），runtime 也支援 flat layout。
- **Sesame / Karen**：`third_party/` 下的 git submodule，分別是分類器（BERT-family）與 LLM 訓練工具。

## Repository Map

```text
CommentDetoxifier/
├── config.py               # Project constants, hyperparameters, paths, device setup, backend selection, schemas
├── dataset.py              # Custom PyTorch Dataset for multi-label toxicity detection
├── main.py                 # Main inference & detoxification pipeline (pluggable backends)
├── train.py                # Legacy: train a multi-label classifier (AutoModel*), prefer Sesame CLI
├── eval.py                 # Legacy: evaluate a trained model (AutoModel*), prefer Sesame CLI
├── model.py                # Legacy module kept for reference
├── utils/                  # Tokenizer helpers and shared classifier inference
├── tests/                  # Offline runtime and dataset regression tests
├── data/                   # Static CSV datasets (some raw files are git-ignored)
├── third_party/sesame/     # Git submodule: Sesame (BERT-family training framework)
├── third_party/karen/      # Git submodule: Karen (LLM training framework)
├── .env.example            # Environment variables template
├── requirements.txt        # Python dependencies
│
├── docs/                   # specs/, rules/, workflows/, guide/, design/, agents/
│   ├── agents/             # Portable agent pack: guardrails, failure log, Evals, workflows
│   └── README.md           # docs/ classification, placement rules, and feature navigation
├── skills/                 # Portable agent skills (repo-specific procedures live in docs/workflows/)
│
├── AGENTS.md               # Root agent instructions and repo-wide invariants
├── HANDOFF.md              # Latest stopping point for agent handoff
├── TODO.md                 # Unfinished and long-term tasks
├── REVIEW.md               # Completed work awaiting human review
└── README.md               # Project overview and usage instructions
```

Git-ignored local folders: `cache/`（models, tokenizers, dataset cache）, `results/`（evaluation output）, `wandb/`, `venv/`, `app.log`.

- **`config.py`**  
  Centralized configuration for the project. Defines constants, hyperparameters, directory paths, device setup, and data schemas, ensuring consistency and easy maintenance across scripts.

- **`dataset.py`**  
  Defines a custom PyTorch `CommentDataset` class for multi-label comment toxicity classification. Integrates Hugging Face tokenizers and provides optional caching for faster repeated usage.

- **`eval.py`**  
  Performs inference and evaluation on a pre-trained multi-label classifier. Uses `AutoTokenizer` / `AutoModelForSequenceClassification` so model architecture can be swapped without code changes.

- **`main.py`**  
  Orchestrates the complete detoxification pipeline. Combines a Transformer-based toxicity detector with an OpenAI LLM to automatically transform toxic comments into acceptable language. Includes model loading, tokenization, toxicity inference, LLM-based detoxification, logging, and robust retry mechanisms.

- **`model.py`**  
  Legacy module kept for reference. The current runtime uses Hugging Face `AutoModel*` loaders.

- **`train.py`**  
  Trains a multi-label classifier across six categories: `toxic`, `severe_toxic`, `obscene`, `threat`, `insult`, and `identity_hate`. Uses Hugging Face’s `Trainer` API and integrates with W&B for experiment tracking and logging.

## 日常流程（Everyday workflow）

1. 調整 `config.py` 或 `.env`（後端選擇、模型路徑）。
2. 需要新分類器時，用 Sesame 訓練（[docs/workflows/training-workflow.md](docs/workflows/training-workflow.md)），把 `MODEL_PATH` 指向產物 run directory。
3. 跑 `python3 -m py_compile *.py utils/*.py`，再用 `python3 main.py` 對固定輸入做 smoke。
4. 介面/契約或模型變更時，依 [docs/rules/collaboration-rules.md](docs/rules/collaboration-rules.md) 同步文件。

### 常用指令（Common commands）

```bash
python3 main.py                                                   # 互動式 CLI demo
TOXICITY_BACKEND=classifier DETOXIFY_BACKEND=openai python3 main.py # 指定後端
python3 -m py_compile *.py utils/*.py                             # 語法檢查
git submodule update --init --recursive                           # 初始化訓練工具
```

完整步驟與進階選項見 [docs/guide/development-guide.md](docs/guide/development-guide.md) 與 [docs/workflows/training-workflow.md](docs/workflows/training-workflow.md)。設計理由與取捨見 [docs/design/design-notes.md](docs/design/design-notes.md)。

## 部署（Deploy）

目前以本機 CLI demo 為主；服務化（FastAPI）的部署與維運原則見 [docs/guide/operations-guide.md](docs/guide/operations-guide.md)。

## 文件分工（Documentation ownership）

這是全 repo 唯一完整的文件分工表；其他文件只用一句話指向這裡，不另寫一份。`docs/` 內部的分類與放置規則見 [docs/README.md](docs/README.md)。各文件「由誰維護」見 [docs/rules/collaboration-rules.md](docs/rules/collaboration-rules.md)。

- **專案與文件入口**
  - `README.md`：共用的專案入口（快速開始、術語、地圖、日常流程、本表）。
  - [docs/README.md](docs/README.md)：`docs/` 分類、放置規則與功能導覽（新同學閱讀順序）。
  - [skills/README.md](skills/README.md)：可攜 Skills 的用途與入口；本 repo 專屬流程在 `docs/workflows/`。

- **Agent 指引與詳細文件**
  - [AGENTS.md](AGENTS.md)：Agent 必要指引、全 repo 不可退化規則與文件入口。
  - [docs/agents/](docs/agents/)：工具無關的 Agent 護欄、Provenance、Evals 與工作流。
  - `docs/specs/`：架構、API、runtime 後端、資料與隱私的精確規格。
  - `docs/rules/`：評估與安全守門、協作（角色/變更守門）、文件規則。
  - `docs/workflows/`：訓練流程、文件同步流程。
  - `docs/guide/`：本機開發與除錯、部署與維運。
  - `docs/design/`：設計哲學與取捨脈絡（不作為契約）。
  - `.env.example`：環境變數範本。

- **工作追蹤**
  - [HANDOFF.md](HANDOFF.md)：最近停點。
  - [TODO.md](TODO.md)：未完成與長期待辦。
  - [REVIEW.md](REVIEW.md)：已完成、待人工驗收的工作。

## License

Project code is licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE). Git submodules and other third-party code, models, and datasets retain their own licenses.
