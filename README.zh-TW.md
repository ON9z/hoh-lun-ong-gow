[English](README.md) | [中文](README.zh-CN.md) | 繁體中文 | [日本語](README.ja.md)

[![selfcheck](https://github.com/ON9z/hoh-lun-ong-gow/actions/workflows/selfcheck.yml/badge.svg)](https://github.com/ON9z/hoh-lun-ong-gow/actions/workflows/selfcheck.yml)
[![Release](https://img.shields.io/github/v/release/ON9z/hoh-lun-ong-gow)](https://github.com/ON9z/hoh-lun-ong-gow/releases)
[![License: MIT](https://img.shields.io/github/license/ON9z/hoh-lun-ong-gow)](LICENSE)
![Status](https://img.shields.io/badge/status-engineering%20practice%2C%20not%20a%20benchmark-orange)

---

# Agent 協作的失效模式與機制建設


生命週期：活躍維護，帶版本發布；目前 `v1.8.1`。名稱說明：`hoh-lun-ong-gow` 是專案最初建立時的倉庫名稱（slug）；專案本身叫 agent-lessons。

要求：Python 3.8+（只用標準庫）與 git。

同一作者的其他倉庫（四個已凍結的研究發布與一個封存的遺留快照，各有自己的範圍與主張）：見 https://github.com/ON9z?tab=repositories。

發布歷史說明：若干較早版本（包括最早的兩個帶 tag 的發布）的說明是在 2027-01-01（UTC+8）補發的；它們在 GitHub 上的 `published_at` 時間戳晚於版本日期，所以 Releases 側欄的順序並非嚴格單調，權威順序請以版本號為準。

簡單來說：如果你讓 AI 長時間幹活，不是一問一答，而是幾十上百輪，它會改檔案、跑指令、留下副作用，
你會碰到一些單輪評測裡根本不會出現的毛病：

- 它說「我驗證過了」，**其實沒跑**；
- 它加了一個檢查，而那個檢查**永遠不會報錯**；
- 它以為改完了，**只改了一半**；
- 三樣東西都顯示綠燈，而那個綠**證明的是別的檔案**。

這個倉庫是這些毛病的記錄，以及我們試出來的一套應對辦法。

它能幫你做的三件事：

| 你想 | 用什麼 |
|---|---|
| 認出這些毛病 | `docs/01`：按能力維度分類的失效模式，每條含現象 / 最小重現 / 緩解 |
| 防住它們 | `docs/02` + `install/`：32 條準則，加一個可裝可卸的安裝器，把準則放到 AI 每次都會讀到的地方 |
| 讓它自己露出來 | `docs/03` + `hooks/`：提交鉤子 / 哨兵 / 洩漏掃描，讓「沒做」和「做錯了」都瞞不住 |

證據說明：安裝器與提交鉤子有自測；agent 讀了區塊之後是否表現更好尚未確立（單主機 3 任務 × 2 組 × 2 次，12 次通過 11 次；n=1；該探索性檢查使用的是完整英文區塊，預設的精簡區塊未單獨驗證）。見 FAQ。

什麼時候用得上：你在做 Agent，或者你已經和 AI 長期協作過，並且遇到過「它說『已經做完了』，結果不對」。
什麼時候用不上：你只用 AI 問一兩個問題；或者你要的是模型跑分對比（這裡沒有，見下面的「限制」）。

倉庫裡不含任何具體專案、業務、資料或身分資訊，所有例子都抽象化過。

---

## 倉庫地圖

| 路徑 | 是什麼 | 適合誰先看 |
|---|---|---|
| [`docs/01-failure-modes-in-long-horizon-collaboration.md`](docs/01-failure-modes-in-long-horizon-collaboration.md) | 按能力維度分類的失效模式（指令遵循 / 長上下文檢索 / 工具使用 / 程式碼生成與自我修改 / 推理 / 事實性與自我評估 / 多步與代理協作）。每條含：現象 · 最小重現 · 緩解 · 對模型方的建議 | 想認出這些毛病 |
| [`docs/02-mechanisms-for-ai-assisted-engineering.md`](docs/02-mechanisms-for-ai-assisted-engineering.md) | 把「批評教訓」變成機制的一套做法：四道門判據 / 準則自動注入 / 錯誤類型字典 / 清單對帳鉤子 / 派工模板 / 子 Agent 與團隊的使用判據與反例 / 預測到期 / 授權邊界 / 單一事實源 / 機制自證 | 想看做法與它們的反例 |
| [`docs/03-portable-mechanism-design.md`](docs/03-portable-mechanism-design.md) | 讓機制跨 Agent 生效：宿主能力矩陣 / 五層設計 L0–L4 / 為什麼提交鉤子是跨 Agent 的最大公約數 / 能力偵測 / 逐層自證 / 隱私（只含結構不含內容） | 想把它移植到別的宿主或純 API 迴圈 |
| [`guidelines/`](guidelines/) 與 [`guidelines/en/`](guidelines/en/) | 32 條單檔準則（中文 + 英文；英文用 `Criterion:`）；`guidelines/INDEX.md` 按族分組。`判据：` / `Criterion:` 是安裝器派生注入區塊時讀取的機器可讀行。 | 想讀或提一條準則 |
| [`install/`](install/) | `core.py`（單一事實源：install / status / sync / uninstall / selfcheck / report）+ 薄封裝 `install.sh`、`install.ps1`、`install.cmd` | 想裝上 32 條準則 |
| [`hooks/pre-commit`](hooks/pre-commit) | 可移植的 L2 閘門：攔截憑證樣式字串、絕對家目錄路徑、>5 MB 大檔案、不成對的區塊標記；印出準則清單 | 想要一道能說「不」的閘門 |
| [`tools/`](tools/) | `leak_scan.py`（工作區 + 全歷史 + 提交資訊）與 `check_lang_backticks.py`（簡繁程式碼 span 一致） | 想發布前自檢 |
| [`tests/test_precommit_hook.py`](tests/test_precommit_hook.py) | 鉤子的餵靶測試：已知壞樣本必須被攔，逃生口必須可用 | 改了鉤子 |
| [`CHANGELOG.md`](CHANGELOG.md) | 逐版本的變更記錄，用自己的話講清失效模式、背後的實測、如何被驗證。目前 `v1.8.1`。 | 想看某條準則背後的證據 |

L0–L4 分層（`docs/03` 的設計分層）：L0 文字層（README/文件，靠模型或人自覺讀）、L1 專案檔案層（在 `AGENTS.md` / `CLAUDE.md` 之類檔案裡的標記塊）、L2 提交鉤子層（機器強制、能攔住提交）、L3 會話鉤子層（注入提醒）、L4 外部排程層（CI 或計畫任務告警）。安裝器寫 L0 + L1 + L2 並逐層報告；L3/L4 目前只是設計目標。

餵靶測試（feed-target test）：拿一個構造好的已知壞樣本餵給檢查，確認它真的會紅（並且把守衛拿掉時檢查也會紅）；一個從沒被看到失敗過的檢查，還不能算證據。見 `tests/test_precommit_hook.py` 與 `docs/02`。

---

## 適合誰讀

常見評測把任務切成單輪、無狀態、有唯一正確答案的題。而長期協作的真實特點是：

| 維度 | 常見評測 | 長程工程協作 |
|---|---|---|
| 回合數 | 1 | 數百~數千，上下文會被壓縮 |
| 狀態 | 無 | 有（檔案、資料庫、未提交產物、背景處理程序） |
| 正確性 | 單點 | 過程正確性（「做過了」 ≠ 「做對了」） |
| 回饋 | 立刻 | 延遲且部分 |
| 工具 | 無 / 少量 | 大量，且帶副作用 |

本文記錄的失效，絕大多數在單輪評測裡看不見，甚至會被判為「正確」。

---

## 可以立刻帶走的內容

1. 四道門（來自一次實測的兩個反例）
> 「建了」與「生效」之間隔著四道門：①被呼叫 ②在預算內跑完 ③真正出現在被消費的輸出裡 ④有人會讀它。
> 任一未過，機制等於不存在，而它還會給人「已經有了」的錯覺。
>
> 驗收判據：「它死了 / 它沒跑 / 它被截了，誰知道？」答不出來，就是沒過第三、四道門。

2. 把驗證從第一層推到第二層
> 不是「我做了」，而是「它真的生效了、被看見了、且在反方向上也成立」。
> 實測一天內發現 7 個「判據可被空滿足」的檢查（因次不匹配 / 覆蓋率不足 / 有限次重取樣傳回 0 /
> 解析度不足以達到閾值 / 允許清單形狀 / 終態標記掛在週期任務上 / 翻頁不驗證完整性）。
> 判據：「這個判據在什麼輸入下會為假？」，答不出來，它可能恆真。

3. 要求一個動作，必須同時給出「允許的實作方式」
> 一份任務書只寫「必須拿已知壞版本驗證你的檢查會失敗」，沒寫「怎麼拿」
> 執行方原地修改了生產檔案製造壞版本，指令逾時被移到背景，所以還原那一步沒跑到
> 工作區留在被改壞的狀態且無提示。

---

## 安裝

本倉庫帶一個安裝器，把 32 條工程準則裝進你的 Agent 設定，並冪等、可精確解除安裝。

```bash
# Unix / macOS / Git Bash
sh    install/install.sh    install --agent claude --scope project --target /path/to/your-project            # 先 dry-run，看它要改什麼
sh    install/install.sh    install --agent claude --scope project --target /path/to/your-project --apply    # 真的寫
sh    install/install.sh    status
```
```bat
REM Windows cmd.exe（在倉庫根目錄執行）
install\install.cmd status
install\install.cmd install --agent claude --scope project --target C:\path\to\your-project
install\install.cmd install --agent claude --scope project --target C:\path\to\your-project --apply
```
```powershell
# Windows PowerShell（預設策略是 Restricted —— 只對這一次執行繞過）
powershell -ExecutionPolicy Bypass -File install\install.ps1 status
powershell -ExecutionPolicy Bypass -File install\install.ps1 install --agent claude --scope project --target C:\path\to\your-project --apply
```
`--agent` 支援 `claude` / `codex` / `gemini` / `cursor` / `copilot` / `generic`。`--lang` 選擇注入區塊的語言：`zh`（首次安裝預設）或 `en`；不給則沿用區塊裡已記錄的語言（`--teams` 同理）。`--scope user`（`claude` / `codex` / `gemini` 的預設）寫用戶級檔案；`--scope project` 寫 `--target` 下的專案檔案。`--target <dir>` 同時決定 L2 提交鉤子裝到哪裡：請傳你自己的專案目錄，否則在本克隆倉庫裡執行會把鉤子裝進本倉庫（目標為本倉庫時安裝器會印出警告）。`--non-interactive` 供腳本與 CI 跳過首次安裝提問。新安裝預設寫精簡區塊（只列標題）；`--block-style full` 會加上判據行；既有區塊沿用裡面記錄的樣式。卸載時 `--only-hook` 只刪 L2 鉤子，`--no-git-hook` 只刪區塊。

下載的是 ZIP 而不是 clone？解壓後同樣執行這些指令（`sh install/install.sh ...`、`install.cmd` 或 `install.ps1`）。L1 區塊照常安裝。ZIP 裡沒有 `.git`，所以 L2 鉤子會跳過（安裝器會明說）；要在本倉庫裡用 L2 就改用 `git clone`，或者用 `--target` 指向你自己的 git 專案。自動化環境請把 `CLAUDE_CONFIG_DIR` / `CODEX_HOME` 指到臨時目錄，避免測試動到真實設定；Windows 上 `Path.home()` 讀的是 `USERPROFILE`，不是 `HOME`。

### `--agent` 會改哪些檔案

| `--agent` | 目標檔案 | 說明 |
|---|---|---|
| `claude` | 用戶 `~/.claude/CLAUDE.md`（或 `$CLAUDE_CONFIG_DIR/CLAUDE.md`）；專案 `<target>/CLAUDE.md` | 預設用戶級；`--scope project` 寫專案檔案。沒有 CLAUDE.md 時 Claude Code 也讀專案 `AGENTS.md` |
| `codex` | 用戶 `~/.codex/AGENTS.md`（或 `$CODEX_HOME/AGENTS.md`）；專案 `<target>/AGENTS.md` | 預設用戶級；`--scope project` 寫專案檔案 |
| `gemini` | 用戶 `~/.gemini/GEMINI.md`；專案 `<target>/GEMINI.md` | 預設用戶級；`--scope project` 寫專案檔案（Gemini CLI） |
| `cursor` | `<target>/AGENTS.md`（`--target` 預設目前目錄） | 專案級；Cursor 也讀根目錄 AGENTS.md |
| `copilot` | `<target>/.github/copilot-instructions.md` | 專案級；覆蓋讀倉庫級指令的 GitHub Copilot 入口 |
| `generic` | `<target>/AGENTS.md`（傳 `--target <dir>`） | 專案級；任何會讀根目錄 AGENTS.md 的 Agent（Codex、沒有 CLAUDE.md 的 Claude Code、Cursor、Cline、Windsurf、Copilot 代理入口） |

L2 鉤子裝到 `<target>/.git/hooks/pre-commit`（除非給 `--no-git-hook`；它拒絕覆蓋不是自己裝的鉤子）。上表路徑依據各家官方文件（連結見 `docs/03`）；Aider 不做目標，因為它需要在自己的設定裡 `--read CONVENTIONS.md`。

裝完先驗證安裝本身（全程不連網；工具在任何區域設定下都輸出中文，全部通過時退出碼 0）：

```bash
python -X utf8 install/core.py selfcheck        # 結構 + 中英對偶 + 派生區塊 + 版本/tag/CHANGELOG
python -X utf8 install/core.py status           # 裝了什麼、與準則是否一致
python -X utf8 tests/test_precommit_hook.py     # 提交鉤子的餵靶測試
python -X utf8 tools/leak_scan.py               # 工作區 + 全歷史 + 提交資訊
```
`python -X utf8 install/core.py report` 產生只含結構、不含內容的診斷包，用於貼 issue。

### 安裝選項

| 決定 | 怎麼定 |
|---|---|
| agent teams 策略 | `--teams=always`（需要就自己開分身）/ `ask`（預設：每次先問你） / `never`（不開）。不給則沿用上次的選擇，升級不會把你的設定重設。 |
| 裝哪幾層 | 目前安裝器寫 L0 文字 + L1 區塊 + L2 git 鉤子（見 `docs/03` §4），逐層回報裝上了還是沒有（例如目標不在 git 倉庫裡就沒有 L2）。L3/L4 是設計目標，尚未偵測。 |
| 提交鉤子 | 預設裝（它只寫進 `.git/hooks/`，本機、可逆）。它是唯一不依賴宿主、又能真的說「不」的一層。 |

成本（2027-01-01 實測）。 注入區塊由宿主每會話載入一次，不是每輪都載入。新安裝預設寫精簡區塊（只列標題）：中文（`zh`）約 1,523 字元 / 1.0k tokens，英文（`en`）約 3,694 字元 / 0.9k tokens（Qwen2.5 BPE 代理計數）。完整區塊（`--block-style full`）加上判據行：中文 4,077 字元 / 約 2.8k tokens，英文 10,699 字元 / 約 2.6k tokens；本機真實 Claude Code 呼叫（隔離設定、其預設模型）顯示完整 `zh` 區塊增加 +2,581 input tokens。L2 鉤子不呼叫模型；預設安靜（一次乾淨提交 137–215 B，agent 若讀取 commit 輸出約 40 tokens）；設 `AGENT_LESSONS_QUIET=0` 才會印出 32 行清單（Windows Git Bash 上約 2.2–2.4 KB，agent 若讀取約 600 tokens）。本 README 與 `docs/` 不會被自動載入。

證據基礎。 準則 01–19 大多對應 `docs/01` 的失效模式條目；較後的準則（20–32）由機制推導而來，其證據是 `docs/02`、`tests/` 與 `selfcheck` 裡的論證、反例與自測，而不是 `docs/01` 裡另有一條事故記錄。

## 前置條件

前置：執行安裝器需要 Python 3.8+；`git` 只在安裝 L2 提交鉤子時需要。全程不連網。

明確不依賴（這一欄比上面那欄重要）：

- **不依賴任何特定廠商或模型**，這些觀察來自長期協作，**換模型/換 Agent 依然適用**；
- **不需要 API key、不需要付費服務、不需要連網**；
- **不依賴 superpowers 之類的技能套件**（第三方 AI 程式設計代理技能套件，本專案不需要），本倉庫的機制是**純文字 + git 鉤子**，
  任何能讀專案根目錄檔案的 Agent 都用得上（純 API 呼叫也有對應層，見 `docs/03` 的能力矩陣）；
- **不要求你把工作流程交給它**，解除安裝一行指令，原文精確還原（`selfcheck` 裡有冪等與還原測試案例）。

## 回饋

問題、反例、以及「你這條判據在我這裡不成立」，都歡迎：

- **Bug / 裝不上**：用 [新 issue](../../issues/new?template=bug_report.yml)，
  請貼上 `python -X utf8 install/core.py report` 的輸出（它只含結構與雜湊：版本、系統、裝了哪層、目標的路徑與是否可寫、區塊的長度與雜湊）。
 不要貼設定檔內容，那裡面可能有別人的私密內容。
- **新增/修改一條準則**：用 [準則提案](../../issues/new?template=guideline_proposal.yml)。
  準則必須帶判據行（中文 `判据：`、英文 `Criterion:`；一句可執行、可證偽的話），沒有判據的準則會被 `selfcheck` 標為不可執行。
- **發布前自檢**：`python tools/leak_scan.py`，它掃**工作區 + 全歷史提交 + 提交資訊**，
  三類介質。「工作區乾淨」≠「倉庫乾淨」。

### 給貢獻者與維護者

- **測試**：直接執行，`python -X utf8 tests/test_precommit_hook.py` 與 `python -X utf8 tests/test_installer_roundtrip.py`。`pytest tests/` 在這裡收集不到任何用例（測試檔是普通 `main()` 腳本）並以退出碼 5 結束。
- **改一條準則**：同時改 `guidelines/NN-*.md` **和** `guidelines/en/NN-*.md`（兩邊都要有判據行，中文 `判据：`、英文 `Criterion:`）；新增或改號還要改 `hooks/pre-commit` 裡手工清單；然後 `python -X utf8 install/core.py sync --agent generic --target . --apply`（重新派生 `AGENTS.md`）並跑 `python -X utf8 install/core.py selfcheck`。
- **發版**：改 `install/core.py` 的 `VERSION`（單一事實源）→ 寫 `CHANGELOG.md` 條目 → 更新 README 每個語言段裡的 `vX.Y.Z` 版本聲明 → 跑 `selfcheck` → `git tag -a vX.Y.Z` → 發 GitHub Release（說明格式參照 `releases/v1.3.7.txt` / `releases/v1.5.4.txt`）。
- **發布前**：`python -X utf8 tools/leak_scan.py`（工作區 + 全歷史 + 提交資訊）與 `python -X utf8 tools/check_lang_backticks.py`。

---

## 限制

- **無對照組、無固定任務集、無重複測量**，所以**不能據此做模型間比較。**
- **只記錄失效，不記錄同期大量成功的協作**，所以**明確的選擇偏差。**
- **單一使用者的單一情境**，通用性未驗證。
- **部分失效與 Agent 框架強相關**（上下文壓縮、子 Agent 協作），不完全是模型行為。

### 安裝前須知

- **安裝器會改動你的 agent 設定檔**（`~/.claude/CLAUDE.md`、`AGENTS.md` 之類）。
  它預設 dry-run（不加 `--apply` 不寫任何東西）、冪等、可精確解除安裝（`selfcheck` 裡有還原測試案例），
  但它改的是你的檔案，請先看 diff、自行備份、自負風險（`LICENSE` 的 `AS IS` 條款適用）。
- **本倉庫是使用者個人的觀察記錄，不是任何廠商的官方材料，也不代表任何廠商的立場。**
- **提交鉤子會阻擋提交**（這是它的設計目的）。它有 `--no-verify` 與 `AGENT_LESSONS_STRICT=0` 兩個逃生出口。

---

## 常見問題

<details>
<summary><b>支援哪些 Agent？</b></summary>

`claude`、`codex`、`gemini`、`cursor`、`copilot` 與 `generic`（任何會讀根目錄 `AGENTS.md` 的專案）。純 API 迴圈只能拿到 L0 文字（本 README 與 `docs/`）和 L2 提交鉤子。
</details>

<details>
<summary><b>會有任何東西離開我的機器嗎？</b></summary>

不會。沒有連網、沒有遙測、不需要 API key。安裝器只改你 Agent 設定裡一個帶標記的區塊，並把鉤子複製進 `<target>/.git/hooks/`；鉤子只在本地對你的暫存 diff 執行；`report` 只印出結構（路徑縮短成 `~`）。
</details>

<details>
<summary><b>怎麼撤銷？</b></summary>

`python -X utf8 install/core.py uninstall --agent <agent> --scope project --target <project> --apply` 刪除專案級區塊和鉤子（參數用安裝時的同一組 `--scope` / `--target`）；用戶級預設區塊用 `uninstall --agent <agent> --apply` 即可。你自己的文字會逐位元組還原（LF、CRLF、無尾換行的檔案都在 `tests/test_installer_roundtrip.py` 裡覆蓋）。不加 `--apply` 就是 dry-run。
</details>

<details>
<summary><b>鉤子攔了我的提交，怎麼辦？</b></summary>

修那一行，或在該行加 `agent-lessons:allow`，或用 `git commit --no-verify`，或設 `AGENT_LESSONS_STRICT=0` 讓它只警告不攔。行內 `agent-lessons:allow` 只對家目錄路徑檢查生效，對憑證樣式永不生效；清單預設關閉（`AGENT_LESSONS_QUIET=0` 才顯示）；攔截與錯誤始終印出。鉤子只攔真正可檢測的東西（憑證、絕對家目錄路徑、>5 MB 大檔案、不成對標記）；其餘準則以清單形式印出。
</details>

<details>
<summary><b>為什麼鉤子不檢查全部 32 條準則？</b></summary>

多數工程準則無法機器檢查（「你的斷言雙向夾逼了嗎？」無法從 diff 裡檢測）。假裝檢查它們的鉤子會是一道永遠通過的閘門，比沒有閘門更壞，因為它買走注意力（見 `hooks/pre-commit` 第 9–14 行）。
</details>

<details>
<summary><b>它真的有效果嗎？有對照評測嗎？</b></summary>

沒有對照基準或對照組，本倉庫是個案記錄，`docs/01` 自己也這麼寫。機制層面：L2 鉤子有餵靶測試（`tests/test_precommit_hook.py`），安裝器裝卸逐位元組往返（`tests/test_installer_roundtrip.py`），`selfcheck` 覆蓋結構、漂移與 version/tag/CHANGELOG。agent 讀了 L1 區塊之後是否更常遵守準則，取決於宿主與模型，本倉庫並未確立。一次單主機探索性檢查（2027-01-01；3 個腳本化任務 × 2 組 × 2 次重複，該機預設模型，隔離設定）12 次執行通過 11 次：兩個腳本化程式碼任務兩組都是 2/2，倉庫潔淨任務無區塊組 1/2、完整英文區塊組 2/2，這是 n=1 的訊號，不是效果度量。同一次檢查也確認了 token 成本（見上文「成本」）。
</details>

<details>
<summary><b>git 報 cannot spawn .git/hooks/pre-commit，怎麼辦？</b></summary>

鉤子檔案損壞或沒有可執行權限。刪掉 `.git/hooks/pre-commit` 再執行 `install/core.py install --agent <agent> --apply`（或先跑 `install/core.py status` 看狀態）。如果那裡原本是別的鉤子，安裝器會拒絕覆蓋並印出該路徑。
</details>

---

## 引用

如果你用了這些準則、安裝器或提交鉤子，請引用：

```bibtex
@software{on9z_agent_lessons_2026,
  author  = {{ON9z}},
  title   = {agent-lessons: Failure modes and mechanism-building in agent collaboration},
  year    = {2026},
  version = {1.8.1},
  url     = {https://github.com/ON9z/hoh-lun-ong-gow},
  note    = {32 engineering guidelines, an installer, and a commit hook; a case series, not a benchmark}
}
```

機器可讀中繼資料見 [`CITATION.cff`](CITATION.cff)。

---

## 授權

見 [`LICENSE`](LICENSE)。

---
