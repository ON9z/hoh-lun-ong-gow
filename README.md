**language/语言/言語：** [English](#english) · [简体中文](#zh-cn) · [繁體中文](#zh-tw) · [日本語](#ja)

[![selfcheck](https://github.com/ON9z/hoh-lun-ong-gow/actions/workflows/selfcheck.yml/badge.svg)](https://github.com/ON9z/hoh-lun-ong-gow/actions/workflows/selfcheck.yml)
[![Release](https://img.shields.io/github/v/release/ON9z/hoh-lun-ong-gow)](https://github.com/ON9z/hoh-lun-ong-gow/releases)
[![License: MIT](https://img.shields.io/github/license/ON9z/hoh-lun-ong-gow)](LICENSE)
![Status](https://img.shields.io/badge/status-engineering%20practice%2C%20not%20a%20benchmark-orange)

---

<a id="english"></a>
# Failure modes and mechanism-building in agent collaboration


**Lifecycle:** active — versioned releases; current `v1.6.0`. **Name:** `hoh-lun-ong-gow` is the repository slug chosen when the project was first created; the project is called **agent-lessons**.

**Other repositories by the same author** (four frozen research releases and an archived legacy snapshot, each with its own scope and claims): see https://github.com/ON9z?tab=repositories.

**Release history note:** notes for several earlier versions (including the two earliest tagged releases) were published retroactively on 2027-01-01 (UTC+8); their GitHub `published_at` timestamps are later than the versions' dates, so the Releases sidebar order is not strictly monotonic. The authoritative order is the version number itself.

**In plain terms**: if you let an AI work for a long time -- not one question and one answer, but
dozens or hundreds of turns, where it edits files, runs commands and leaves side effects behind --
you will hit problems that **simply do not show up in single-turn evaluation**:

- it says "I verified it", **but never actually ran anything**;
- it adds a check, and that check **can never fail**;
- it thinks it is done, **having changed half of it**;
- three things all show green, and that green **proves something about a different file**.

**This repository is a record of those problems, plus a set of practices we worked out in response.**

**Three things it can do for you:**

| What you want | What to use |
|---|---|
| **Recognise** these failures | `docs/01`: failure modes classified by capability dimension; each has symptom / minimal reproduction / mitigation |
| **Prevent** them | `docs/02` + `install/`: 32 guidelines plus an installer that can be installed and removed cleanly, putting them where the AI **reads them every session** |
| **Make them surface** | `docs/03` + `hooks/`: a commit hook / sentinels / a leak scan, so that "did not do it" and "did it wrong" both become visible |

**When this is useful**: you are building an agent, or you have worked with an AI over a long horizon
and hit "it said it was done, and the result was wrong".
**When it is not**: you only ask an AI one or two questions; or what you want is a **model benchmark
comparison** (there is none here -- see "Boundaries" below).

**No specific project, business, data or identity information appears in this repository** -- every
example has been abstracted.

---

## Repository map — start here if you…

| Path | What it is | Start here if you… |
|---|---|---|
| [`docs/01-failure-modes-in-long-horizon-collaboration.en.md`](docs/01-failure-modes-in-long-horizon-collaboration.en.md) | **Failure modes classified by capability dimension** (instruction following / long-context retrieval / tool use / code generation and self-modification / reasoning / factuality and metacognition / multi-step and agentic collaboration). Each entry: symptom · minimal reproduction · mitigation · suggestion for model developers | want to recognise the failures |
| [`docs/02-mechanisms-for-ai-assisted-engineering.en.md`](docs/02-mechanisms-for-ai-assisted-engineering.en.md) | **Turning "criticism and lessons" into mechanisms**: four-gates criterion / automatic guideline injection / error-type dictionary / checklist-reconciliation hook / dispatch template / **criteria and counterexamples for subagents and teams** / prediction expiry / authorization boundaries / single source of truth / mechanism self-proof | want the practices and their counterexamples |
| [`docs/03-portable-mechanism-design.en.md`](docs/03-portable-mechanism-design.en.md) | **Making mechanisms work across agents**: host capability matrix / **five-layer design L0–L4** / why the **commit hook** is the broadest common ground / capability probing / per-layer self-proof / privacy (structure, not content) | want to port this to another host or a plain API loop |
| [`guidelines/`](guidelines/) and [`guidelines/en/`](guidelines/en/) | 32 one-file guidelines (Chinese + English). `判据：` is the machine-readable criterion line the installer derives from. | want to read or propose a guideline |
| [`install/`](install/) | `core.py` (single source: install / status / sync / uninstall / selfcheck / report) + thin wrappers `install.sh`, `install.ps1`, `install.cmd` | want to install the 32 guidelines |
| [`hooks/pre-commit`](hooks/pre-commit) | The portable L2 gate: blocks credential-shaped strings, absolute home paths, >5 MB blobs and unmatched block markers; prints the guideline checklist | want a gate that can say no |
| [`tools/`](tools/) | `leak_scan.py` (working tree + full history + commit messages) and `check_lang_backticks.py` (CN↔TW code-span parity) | want to check before publishing |
| [`tests/test_precommit_hook.py`](tests/test_precommit_hook.py) | Feed-target tests for the hook: known-bad samples must be blocked; the escape hatches must work | changed the hook |
| [`CHANGELOG.md`](CHANGELOG.md) | **What changed, version by version** — the failure mode in its own words, the measurement behind it, how it was verified. Current: `v1.6.0`. | want the evidence behind a guideline |

**Layers L0–L4** (design layers from `docs/03`): L0 text (README/docs the agent may read), L1 project-file block (a marked block in e.g. `AGENTS.md` / `CLAUDE.md`), L2 commit hook (machine-enforced gate that can block a commit), L3 session hook (injects a reminder), L4 external scheduling (CI or scheduled task that alerts). The installer writes L0 + L1 + L2 and reports each layer; L3/L4 are design targets.

**Feed-target test (喂靶测试):** run a check against a constructed known-bad sample and confirm it really turns red (and that it would also turn red if the guard were absent); a check never observed to fail is not yet evidence. See `tests/test_precommit_hook.py` and `docs/02`.

---

## Why it is worth reading (if you are building agents or doing long-term AI collaboration)

Common evaluations cut tasks into **single-turn, stateless questions with a unique correct
answer**. The real properties of long-term collaboration are different:

| Dimension | Common evaluation | Long-horizon engineering collaboration |
|---|---|---|
| Turns | 1 | hundreds–thousands, **context gets compacted** |
| State | none | **present** (files, databases, uncommitted artifacts, background processes) |
| Correctness | a single point | **process correctness** ("was done" ≠ "was done right") |
| Feedback | immediate | **delayed and partial** |
| Tools | none / few | **many, and with side effects** |

**⇒ Most of the failures recorded here are invisible in single-turn evaluation — some would even
be scored as "correct".**

---

## Three things you can take away immediately

**1. The four gates** (from two real counterexamples in one measurement)
> **Between "built" and "takes effect" stand four gates: ① it is called ② it finishes within
> budget ③ it actually appears in the output that is consumed ④ someone will read it.**
> **If any gate is not passed, the mechanism does not exist — and it still gives people the
> illusion that they "already have it".**
>
> **Acceptance criterion: "If it dies / it doesn't run / it gets cut off, who knows?" If you
> cannot answer, gates three and four are not passed.**

**2. Push verification from the first level to the second**
> Not "I did it", but "**it actually took effect, it was seen, and it also holds in the opposite
> direction**".
> Measured: **7 checks that "a criterion can be vacuously satisfied"** were found in a single day
> (unit mismatch / insufficient coverage / finite resampling returning 0 / resolution
> insufficient to reach the threshold / allowlist shape / a terminal-state marker hung on a
> periodic task / paging without completeness verification).
> **The criterion: "Under what input would this criterion be false?" — if you cannot answer
> that, it may be always true.**

**3. When you require an action, you must also give the "permitted way to implement it"**
> A task brief said only "you must verify with a known-bad version that your check fails",
> **without saying "how to obtain it"**
> ⇒ the executor **modified a production file in place** to manufacture the bad version, the
> command timed out and was moved to the background ⇒ **the restore step never ran**
> ⇒ the working tree was left **in the broken state** with no indication.

---

## Install (**executable, not just documentation**)

This repository ships an installer that puts the 32 engineering guidelines into your agent's
configuration, **idempotently and with exact uninstall**.

```bash
# Unix / macOS / Git Bash
sh    install/install.sh    install --agent claude            # dry-run first; see what it would change
sh    install/install.sh    install --agent claude --apply    # actually write
sh    install/install.sh    status
```
```bat
REM Windows cmd.exe (run from the repository root)
install\install.cmd status
install\install.cmd install --agent claude
install\install.cmd install --agent claude --apply
```
```powershell
# Windows PowerShell (the default policy is Restricted — bypass it for this run only)
powershell -ExecutionPolicy Bypass -File install\install.ps1 status
powershell -ExecutionPolicy Bypass -File install\install.ps1 install --agent claude --apply
```
`--agent` accepts `claude` / `codex` / `gemini` / `cursor` / `copilot` / `generic`. `--lang` chooses the injected block's language: `zh` (default on first install) or `en`; **if omitted, the language already recorded in your block is kept** (same for `--teams`). `--scope user` (default for `claude` / `codex` / `gemini`) writes the user-level file; `--scope project` writes the project file under `--target`. `--target <dir>` also sets where the L2 commit hook is installed: pass your own project directory, otherwise running from this cloned repository installs the hook into this clone (the installer prints a warning when the target is this repository). `--non-interactive` skips the first-install question for scripts and CI.

**Downloaded the ZIP instead of cloning?** Unzip it and run the same commands (`sh install/install.sh ...`, `install.cmd`, or `install.ps1`). The L1 block installs normally. A ZIP has no `.git`, so the L2 hook is skipped (the installer says so); use `git clone` if you want L2 inside this repository, or pass `--target` pointing at your own git project. **In automation**, point `CLAUDE_CONFIG_DIR` / `CODEX_HOME` at a temporary directory so tests never touch your real config; on Windows `Path.home()` reads `USERPROFILE`, not `HOME`.

### What `--agent` edits

| `--agent` | Target file | Notes |
|---|---|---|
| `claude` | user `~/.claude/CLAUDE.md` (or `$CLAUDE_CONFIG_DIR/CLAUDE.md`); project `<target>/CLAUDE.md` | user-level by default; `--scope project` writes the project file. Claude Code also reads a project `AGENTS.md` when no CLAUDE.md exists |
| `codex` | user `~/.codex/AGENTS.md` (or `$CODEX_HOME/AGENTS.md`); project `<target>/AGENTS.md` | user-level by default; `--scope project` writes the project file |
| `gemini` | user `~/.gemini/GEMINI.md`; project `<target>/GEMINI.md` | user-level by default; `--scope project` writes the project file (Gemini CLI) |
| `cursor` | `<target>/AGENTS.md` (`--target` defaults to the current directory) | project-level; Cursor also reads a root AGENTS.md |
| `copilot` | `<target>/.github/copilot-instructions.md` | project-level; covers GitHub Copilot surfaces that read repository-wide instructions |
| `generic` | `<target>/AGENTS.md` (pass `--target <dir>`) | project-level; any agent that reads a root AGENTS.md (Codex, Claude Code without CLAUDE.md, Cursor, Cline, Windsurf, Copilot agent surfaces) |

The L2 hook goes to `<target>/.git/hooks/pre-commit` unless `--no-git-hook` is given (it refuses to overwrite a hook it did not install). Paths above follow each agent's official documentation (see `docs/03` for the links); Aider is not a target because it needs `--read CONVENTIONS.md` in its own config.

**⇒ After installing, verify the install itself** (no network needed; the tool prints in Chinese in every locale and exits 0 when all checks pass):

```bash
python -X utf8 install/core.py selfcheck        # structure + zh/en parity + derived block + version/tag/CHANGELOG
python -X utf8 install/core.py status           # what is installed, and whether it matches guidelines
python -X utf8 tests/test_precommit_hook.py     # feed-target test of the commit hook
python -X utf8 tools/leak_scan.py               # working tree + full history + commit messages
```
`python -X utf8 install/core.py report` generates a diagnostic bundle that is **structure-only and content-free**, for pasting into an issue.

### Three decisions to make from the start

| Decision | How to make it |
|---|---|
| **agent teams policy** | `--teams=always` (spawn subagents/teammates yourself when needed) / **`ask` (the default: ask you first, every time)** / `never` (do not spawn). **If omitted, your previous choice is kept** — upgrading will not reset your setting. |
| **Which layers to install** | The current installer writes L0 text + the L1 block + the L2 git hook where available (see `docs/03` §4); it **reports each layer as installed or not** (e.g. a target that is not a git repository gets no L2). L3/L4 are design targets, not probed yet. |
| **Commit hook** | Installed by default (it only writes into `.git/hooks/`, local and reversible). It is **the only layer that does not depend on the host and can genuinely say "no"**. |

**Cost (measured 2027-01-01).** The injected block is loaded once per session by the host, not per turn: 4,606 characters / about 3.1k tokens in Chinese (`zh`) and 10,897 characters / about 2.9k tokens in English (`en`) under a Qwen2.5 BPE proxy; a real Claude Code call on this machine (isolated config, its configured model) showed +2,854 input tokens for the `zh` block. The L2 hook adds no model tokens; on a clean commit it prints a 32-line checklist (2,353 bytes, about 600 tokens if the agent reads commit output) — set `AGENT_LESSONS_QUIET=1` to keep only the short summary and block messages. This README and `docs/` are not loaded automatically.

**Evidence base.** Most guidelines 01–19 are illustrated by failure-mode entries in `docs/01`; later guidelines (20–32) are mechanism-derived — their evidence is the argument, counterexample and self-tests in `docs/02`, `tests/` and `selfcheck` rather than a separate incident entry in `docs/01`.

## Prerequisites and **what it does not depend on**

**Prerequisites:** Python 3.8+ to run the installer, and `git` only for the L2 commit hook. **Nothing here goes online.**

**Explicitly not depended on** (this column matters more than the one above):

- ⛔ **Not dependent on any particular vendor or model** — these observations come from
  long-term collaboration, and **they still apply if you change model or change agent**;
- ⛔ **No API key, no paid service, no network access**;
- ⛔ **Not dependent on skill packages such as superpowers** (a third-party skill pack for AI coding agents; not required here) — the mechanisms here are **plain
  text plus a git hook**, usable by any agent that can read a file at the project root (plain
  API calls have a corresponding layer too — see the capability matrix in `docs/03`);
- ⛔ **You are not required to hand your workflow over to it** — uninstalling is one command,
  and the original text is restored exactly (`selfcheck` includes idempotence and restore
  cases).

## Feedback

**Problems, counterexamples, and "this criterion of yours does not hold in my setting"** are all
welcome:

- **Bug / cannot install**: use [a new issue](../../issues/new?template=bug_report.yml),
  **and please paste the output of `python -X utf8 install/core.py report`** (it contains only structure and
  hashes: version, OS, which layers are installed, the target's path and whether it is writable,
  the block's length and hash).
  **⚠ Do not paste the contents of your configuration file** — it may contain other people's
  private content.
- **Adding or changing a guideline**: use [a guideline proposal](../../issues/new?template=guideline_proposal.yml).
  **A guideline must carry a `判据：` line** (one executable, falsifiable sentence) — a guideline
  without one is marked not-actionable by `selfcheck`.
- **Pre-publication self-check**: `python tools/leak_scan.py` — it scans the **working tree +
  the entire commit history + commit messages**, three media.
  **"The working tree is clean" ≠ "the repository is clean".**

### For contributors and maintainers

- **Tests**: run them directly — `python -X utf8 tests/test_precommit_hook.py` and `python -X utf8 tests/test_installer_roundtrip.py`. `pytest tests/` collects nothing here (the files are plain `main()` scripts) and exits 5.
- **Changing a guideline**: edit `guidelines/NN-*.md` **and** `guidelines/en/NN-*.md` (each carries a `判据：` line); if you add or renumber one, update the hand-kept list in `hooks/pre-commit`; then `python -X utf8 install/core.py sync --agent generic --target . --apply` (re-derives `AGENTS.md`) and `python -X utf8 install/core.py selfcheck`.
- **Releasing**: bump `VERSION` in `install/core.py` (single source), add the `CHANGELOG.md` entry, update the `vX.Y.Z` string in every README language segment, run `selfcheck`, then `git tag -a vX.Y.Z` and publish a GitHub Release whose notes follow `releases/v1.3.7.txt` / `releases/v1.5.4.txt`.
- **Before publishing**: `python -X utf8 tools/leak_scan.py` (working tree + full history + commit messages) and `python -X utf8 tools/check_lang_backticks.py`.

---

## Boundaries (**discount accordingly**)

- **No control group, no fixed task set, no repeated measurement** ⇒ **no cross-model comparison
  can be made from this.**
- **Only failures are recorded; the large amount of successful collaboration from the same
  period is not** ⇒ **a deliberate selection bias.**
- **A single user's single setting**; generality is unverified.
- **Some failures are strongly tied to the agent framework** (context compaction, subagent
  collaboration) and are not purely model behavior.

### ⚠️ What to know before using it (**disclaimer**)

- **The installer will change your agent configuration files** (`~/.claude/CLAUDE.md`,
  `AGENTS.md` and the like). It **defaults to dry-run** (nothing is written without `--apply`),
  it is **idempotent**, and it is **exactly uninstallable** (`selfcheck` includes restore cases),
  **but it does change your files** — **review the diff first, back up yourself, and use at your
  own risk** (the `AS IS` clause of `LICENSE` applies).
- **This repository is one user's personal record of observations. It is not official material
  from any vendor, and it does not represent any vendor's position.**
- **The commit hook will block commits** (that is its design purpose). It has two escape
  hatches: `--no-verify` and `AGENT_LESSONS_STRICT=0`.

---

## FAQ

<details>
<summary><b>Which agents are supported?</b></summary>

`claude`, `codex`, `gemini`, `cursor`, `copilot` and `generic` (any project that reads a root `AGENTS.md`). A plain API loop gets only the L0 text (this README and `docs/`) and the L2 commit hook.
</details>

<details>
<summary><b>Does anything leave my machine?</b></summary>

No. There is no network access, no telemetry and no API key. The installer edits one marked block in your agent config file and copies the hook into `<target>/.git/hooks/`; the hook runs locally on your staged diff; `report` prints structure only (paths are shortened to `~`).
</details>

<details>
<summary><b>How do I undo it?</b></summary>

`python -X utf8 install/core.py uninstall --agent <agent> --apply` removes only the marked block and the hook it installed; your own text is restored byte for byte (LF, CRLF and no-trailing-newline files are covered by `tests/test_installer_roundtrip.py`). Omit `--apply` for a dry run.
</details>

<details>
<summary><b>The hook blocked my commit — what now?</b></summary>

Fix the line, or put `agent-lessons:allow` on that line, or use `git commit --no-verify`, or set `AGENT_LESSONS_STRICT=0` to make it warn only. The inline `agent-lessons:allow` marker is honoured for the home-path check only — never for credential-shaped strings; `AGENT_LESSONS_QUIET=1` suppresses only the checklist (blocks and errors still print). The hook blocks only what is genuinely detectable (credentials, absolute home paths, >5 MB blobs, unmatched markers); the remaining rules are printed as a checklist.
</details>

<details>
<summary><b>Why doesn't the hook check all 32 rules?</b></summary>

Most engineering guidelines are not machine-checkable ("are your assertions two-sided?" cannot be detected from a diff). A hook that pretended to check them would be a gate that always passes — worse than no gate, because it buys attention (see `hooks/pre-commit`, lines 9–14).
</details>

<details>
<summary><b>Does it actually work? Is there a controlled evaluation?</b></summary>

No controlled benchmark or control group exists — this repository is a case series, and `docs/01` says so. Mechanically, the L2 hook is feed-target tested (`tests/test_precommit_hook.py`), the installer round-trip is byte-exact (`tests/test_installer_roundtrip.py`), and `selfcheck` covers structure, drift and version/tag/CHANGELOG. Whether an agent complies more often after reading the L1 block is host- and model-dependent and is not established here. An exploratory check on one host (2027-01-01; 3 scripted tasks × 2 arms × 2 repetitions, the configured default model, isolated config) passed 11/12 runs: both arms passed the two scripted code tasks 2/2, and the repository-cleanliness task passed 1/2 without the block versus 2/2 with the English block — an n=1 signal, not a measure of effect. The same check confirmed the token cost (see "Cost" above).
</details>

<details>
<summary><b>Git says it cannot spawn .git/hooks/pre-commit — what now?</b></summary>

The hook file is damaged or not executable. Delete `.git/hooks/pre-commit` and re-run `install/core.py install --agent <agent> --apply` (or run `install/core.py status` to inspect it). If a non-agent-lessons hook lives there, the installer refuses to overwrite it and prints the path.
</details>

---

## Citation

If you use these guidelines, the installer or the commit hook, please cite:

```bibtex
@software{on9z_agent_lessons_2026,
  author  = {{ON9z}},
  title   = {agent-lessons: Failure modes and mechanism-building in agent collaboration},
  year    = {2026},
  version = {1.5.4},
  url     = {https://github.com/ON9z/hoh-lun-ong-gow},
  note    = {32 engineering guidelines, an installer, and a commit hook; a case series, not a benchmark}
}
```

Machine-readable metadata is in [`CITATION.cff`](CITATION.cff).

---

## License

See [`LICENSE`](LICENSE).

---

<a id="zh-cn"></a>
# Agent 协作的失效模式与机制建设


**生命周期：** 活跃维护 —— 带版本发布；当前 `v1.6.0`。**名称说明：** `hoh-lun-ong-gow` 是项目最初创建时的仓库名（slug）；项目本身叫 **agent-lessons**。

**同一作者的其他仓库**（四个已冻结的研究发布和一个归档的遗留快照，各有自己的范围与主张）：见 https://github.com/ON9z?tab=repositories。

**发布历史说明：** 若干较早版本（包括最早的两个带 tag 的发布）的说明是在 2027-01-01（UTC+8）补发的；它们在 GitHub 上的 `published_at` 时间戳晚于版本日期，所以 Releases 侧栏的顺序并非严格单调，权威顺序请以版本号为准。

**简单来说**：如果你让 AI 长时间干活 —— 不是一问一答，而是几十上百轮，它会改文件、跑命令、留下副作用 ——
你会碰到一些**单轮评测里根本不会出现**的毛病：

- 它说「我验证过了」，**其实没跑**；
- 它加了一个检查，而那个检查**永远不会报错**；
- 它以为改完了，**只改了一半**；
- 三样东西都显示绿灯，而那个绿**证明的是别的文件**。

**这个仓库是这些毛病的记录，以及我们试出来的一套应对办法。**

**它能帮你做的三件事：**

| 你想 | 用什么 |
|---|---|
| **认出**这些毛病 | `docs/01`：按能力维度分类的失效模式，每条含现象 / 最小复现 / 缓解 |
| **防住**它们 | `docs/02` + `install/`：32 条准则，加一个可装可卸的安装器，把准则放到 AI **每次都会读到**的地方 |
| **让它自己露出来** | `docs/03` + `hooks/`：提交钩子 / 哨兵 / 泄漏扫描，让「没做」和「做错了」都瞒不住 |

**什么时候用得上**：你在做 Agent，或者你已经和 AI 长期协作过，并且遇到过「它说『已经做完了』，结果不对」。
**什么时候用不上**：你只用 AI 问一两个问题；或者你要的是**模型跑分对比**（这里没有，见下面的「边界」）。

**仓库里不含任何具体项目、业务、数据或身份信息** —— 所有例子都抽象化过。

---

## 仓库地图 —— 从这里开始看

| 路径 | 是什么 | 适合谁先看 |
|---|---|---|
| [`docs/01-failure-modes-in-long-horizon-collaboration.md`](docs/01-failure-modes-in-long-horizon-collaboration.md) | **按能力维度分类的失效模式**（指令遵循 / 长上下文检索 / 工具使用 / 代码生成与自我修改 / 推理 / 事实性与自我评估 / 多步与代理协作）。每条含：现象 · 最小复现 · 缓解 · 对模型方的建议 | 想认出这些毛病 |
| [`docs/02-mechanisms-for-ai-assisted-engineering.md`](docs/02-mechanisms-for-ai-assisted-engineering.md) | **把“批评教训”变成机制的一套做法**：四道门判据 / 准则自动注入 / 错误类型字典 / 清单对账钩子 / 派工模板 / **子 Agent 与团队的使用判据与反例** / 预测到期 / 授权边界 / 单一事实源 / 机制自证 | 想看做法与它们的反例 |
| [`docs/03-portable-mechanism-design.md`](docs/03-portable-mechanism-design.md) | **让机制跨 Agent 生效**：宿主能力矩阵 / **五层设计 L0–L4** / 为什么**提交钩子**是跨 Agent 的最大公约数 / 能力探测 / 逐层自证 / 隐私（只含结构不含内容） | 想把它移植到别的宿主或纯 API 循环 |
| [`guidelines/`](guidelines/) 与 [`guidelines/en/`](guidelines/en/) | 32 条单文件准则（中文 + 英文）。`判据：` 是安装器派生注入块时读取的机器可读行。 | 想读或提一条准则 |
| [`install/`](install/) | `core.py`（单一事实源：install / status / sync / uninstall / selfcheck / report）+ 薄封装 `install.sh`、`install.ps1`、`install.cmd` | 想装上 32 条准则 |
| [`hooks/pre-commit`](hooks/pre-commit) | 可移植的 L2 闸门：拦截凭据样式串、绝对家目录路径、>5 MB 大文件、不成对的块标记；打印准则清单 | 想要一道能说“不”的闸门 |
| [`tools/`](tools/) | `leak_scan.py`（工作区 + 全历史 + 提交信息）与 `check_lang_backticks.py`（简繁代码 span 一致） | 想发布前自检 |
| [`tests/test_precommit_hook.py`](tests/test_precommit_hook.py) | 钩子的喂靶测试：已知坏样本必须被拦，逃生口必须可用 | 改了钩子 |
| [`CHANGELOG.md`](CHANGELOG.md) | **逐版本的变更记录** —— 用自己的话讲清失效模式、背后的实测、如何被验证。当前 `v1.6.0`。 | 想看某条准则背后的证据 |

**L0–L4 分层**（`docs/03` 的设计分层）：L0 文本层（README/文档，靠模型或人自觉读）、L1 项目文件层（在 `AGENTS.md` / `CLAUDE.md` 之类文件里的标记块）、L2 提交钩子层（机器强制、能拦住提交）、L3 会话钩子层（注入提醒）、L4 外部调度层（CI 或计划任务告警）。安装器写 L0 + L1 + L2 并逐层报告；L3/L4 目前只是设计目标。

**喂靶测试（feed-target test）：** 拿一个构造好的已知坏样本喂给检查，确认它真的会红（并且把守卫拿掉时检查也会红）；一个从没被看到失败过的检查，还不能算证据。见 `tests/test_precommit_hook.py` 与 `docs/02`。

---

## 为什么值得看（如果你在做 Agent 或做长期 AI 协作）

常见评测把任务切成**单轮、无状态、有唯一正确答案**的题。而长期协作的真实特点是：

| 维度 | 常见评测 | 长程工程协作 |
|---|---|---|
| 回合数 | 1 | 数百~数千，**上下文会被压缩** |
| 状态 | 无 | **有**（文件、数据库、未提交产物、后台进程） |
| 正确性 | 单点 | **过程正确性**（"做过了" ≠ "做对了"） |
| 反馈 | 立刻 | **延迟且部分** |
| 工具 | 无 / 少量 | **大量，且带副作用** |

**⇒ 本文记录的失效，绝大多数在单轮评测里看不见，甚至会被判为"正确"。**

---

## 三条可以立刻带走的

**1. 四道门**（来自一次实测的两个反例）
> **「建了」与「生效」之间隔着四道门：①被调用 ②在预算内跑完 ③真正出现在被消费的输出里 ④有人会读它。**
> **任一未过，机制等于不存在 —— 而它还会给人"已经有了"的错觉。**
>
> **验收判据：「它死了 / 它没跑 / 它被截了，谁知道？」答不出来，就是没过第三、四道门。**

**2. 把验证从第一层推到第二层**
> 不是"我做了"，而是"**它真的生效了、被看见了、且在反方向上也成立**"。
> 实测一天内发现 **7 个"判据可被空满足"**的检查（量纲不匹配 / 覆盖率不足 / 有限次重采样返回 0 /
> 分辨率不足以达到阈值 / 白名单形状 / 终态标记挂在周期任务上 / 翻页不校验完整性）。
> **判据：「这个判据在什么输入下会为假？」—— 答不出来，它可能恒真。**

**3. 要求一个动作，必须同时给出"允许的实现方式"**
> 一份任务书只写「必须拿已知坏版本验证你的检查会失败」，**没写"怎么拿"**
> ⇒ 执行方**原地修改了生产文件**制造坏版本，命令超时被移到后台 ⇒ **还原那一步没跑到**
> ⇒ 工作区留在**被改坏的状态**且无提示。

---

## 安装（**可执行，不只是文档**）

本仓库带一个安装器，把 32 条工程准则装进你的 Agent 配置，并**幂等、可精确卸载**。

```bash
# Unix / macOS / Git Bash
sh    install/install.sh    install --agent claude            # 先 dry-run，看它要改什么
sh    install/install.sh    install --agent claude --apply    # 真的写
sh    install/install.sh    status
```
```bat
REM Windows cmd.exe（在仓库根目录运行）
install\install.cmd status
install\install.cmd install --agent claude
install\install.cmd install --agent claude --apply
```
```powershell
# Windows PowerShell（默认策略是 Restricted —— 只对这一次运行绕过）
powershell -ExecutionPolicy Bypass -File install\install.ps1 status
powershell -ExecutionPolicy Bypass -File install\install.ps1 install --agent claude --apply
```
`--agent` 支持 `claude` / `codex` / `gemini` / `cursor` / `copilot` / `generic`。`--lang` 选择注入块的语言：`zh`（首次安装默认）或 `en`；**不给则沿用块里已记录的语言**（`--teams` 同理）。`--scope user`（`claude` / `codex` / `gemini` 的默认）写用户级文件；`--scope project` 写 `--target` 下的项目文件。`--target <dir>` 同时决定 L2 提交钩子装到哪里：请传你自己的项目目录，否则在本克隆仓库里运行会把钩子装进本仓库（目标为本仓库时安装器会打印警告）。`--non-interactive` 供脚本与 CI 跳过首次安装提问。

**下载的是 ZIP 而不是 clone？** 解压后同样运行这些命令（`sh install/install.sh ...`、`install.cmd` 或 `install.ps1`）。L1 块照常安装。ZIP 里没有 `.git`，所以 L2 钩子会跳过（安装器会明说）；要在本仓库里用 L2 就改用 `git clone`，或者用 `--target` 指向你自己的 git 项目。**自动化环境**请把 `CLAUDE_CONFIG_DIR` / `CODEX_HOME` 指到临时目录，避免测试动到真实配置；Windows 上 `Path.home()` 读的是 `USERPROFILE`，不是 `HOME`。

### `--agent` 会改哪些文件

| `--agent` | 目标文件 | 说明 |
|---|---|---|
| `claude` | 用户 `~/.claude/CLAUDE.md`（或 `$CLAUDE_CONFIG_DIR/CLAUDE.md`）；项目 `<target>/CLAUDE.md` | 默认用户级；`--scope project` 写项目文件。没有 CLAUDE.md 时 Claude Code 也读项目 `AGENTS.md` |
| `codex` | 用户 `~/.codex/AGENTS.md`（或 `$CODEX_HOME/AGENTS.md`）；项目 `<target>/AGENTS.md` | 默认用户级；`--scope project` 写项目文件 |
| `gemini` | 用户 `~/.gemini/GEMINI.md`；项目 `<target>/GEMINI.md` | 默认用户级；`--scope project` 写项目文件（Gemini CLI） |
| `cursor` | `<target>/AGENTS.md`（`--target` 默认当前目录） | 项目级；Cursor 也读根目录 AGENTS.md |
| `copilot` | `<target>/.github/copilot-instructions.md` | 项目级；覆盖读仓库级指令的 GitHub Copilot 入口 |
| `generic` | `<target>/AGENTS.md`（传 `--target <dir>`） | 项目级；任何会读根目录 AGENTS.md 的 Agent（Codex、没有 CLAUDE.md 的 Claude Code、Cursor、Cline、Windsurf、Copilot 代理入口） |

L2 钩子装到 `<target>/.git/hooks/pre-commit`（除非给 `--no-git-hook`；它拒绝覆盖不是自己装的钩子）。上表路径依据各家官方文档（链接见 `docs/03`）；Aider 不做目标，因为它需要在自己的配置里 `--read CONVENTIONS.md`。

**⇒ 装完先验证安装本身**（全程不联网；工具在任何区域设置下都输出中文，全部通过时退出码 0）：

```bash
python -X utf8 install/core.py selfcheck        # 结构 + 中英对偶 + 派生块 + 版本/tag/CHANGELOG
python -X utf8 install/core.py status           # 装了什么、与准则是否一致
python -X utf8 tests/test_precommit_hook.py     # 提交钩子的喂靶测试
python -X utf8 tools/leak_scan.py               # 工作区 + 全历史 + 提交信息
```
`python -X utf8 install/core.py report` 生成**只含结构、不含内容**的诊断包，用于贴 issue。

### 三条你一开始就要做的决定

| 决定 | 怎么定 |
|---|---|
| **agent teams 策略** | `--teams=always`（需要就自己开分身）/ **`ask`（默认：每次先问你）** / `never`（不开）。**不给则沿用上次的选择**，升级不会把你的设置重置。 |
| **装哪几层** | 当前安装器写 L0 文本 + L1 块 + L2 git 钩子（见 `docs/03` §4），**逐层报告装上了还是没有**（例如目标不在 git 仓库里就没有 L2）。L3/L4 是设计目标，尚未探测。 |
| **提交钩子** | 默认装（它只写进 `.git/hooks/`，本地、可逆）。它是**唯一不依赖宿主、又能真的说"不"**的一层。 |

**成本（2027-01-01 实测）。** 注入块由宿主每会话加载一次，不是每轮都加载：中文（`zh`）4,606 字符 / 约 3.1k tokens，英文（`en`）10,897 字符 / 约 2.9k tokens（Qwen2.5 BPE 代理计数）；本机真实 Claude Code 调用（隔离配置、其默认模型）显示 `zh` 块增加 +2,854 input tokens。L2 钩子不增加模型 token；一次干净提交会打印 32 行清单（2,353 字节，agent 若读取 commit 输出约 600 tokens）——设 `AGENT_LESSONS_QUIET=1` 可只保留短摘要与拦截信息。本 README 与 `docs/` 不会被自动加载。

**证据基础。** 准则 01–19 大多对应 `docs/01` 的失效模式条目；较后的准则（20–32）由机制推导而来 —— 其证据是 `docs/02`、`tests/` 与 `selfcheck` 里的论证、反例和自测，而不是 `docs/01` 里另有一条事故记录。

## 前置与**不依赖**

**前置：** 运行安装器需要 Python 3.8+；`git` 只在安装 L2 提交钩子时需要。**全程不联网**。

**明确不依赖**（这一栏比上面那栏重要）：

- ⛔ **不依赖任何特定厂商或模型** —— 这些观察来自长期协作，**换模型/换 Agent 依然适用**；
- ⛔ **不需要 API key、不需要付费服务、不需要联网**；
- ⛔ **不依赖 superpowers 之类的技能包**（第三方 AI 编程代理技能包，本项目不需要） —— 本仓库的机制是**纯文本 + git 钩子**，
  任何能读项目根文件的 Agent 都用得上（纯 API 调用也有对应层，见 `docs/03` 的能力矩阵）；
- ⛔ **不要求你把工作流交给它** —— 卸载一条命令，原文精确还原（`selfcheck` 里有幂等与还原用例）。

## 反馈

**问题、反例、以及"你这条判据在我这里不成立"**，都欢迎：

- **Bug / 装不上**：用 [新 issue](../../issues/new?template=bug_report.yml)，
  **请贴 `python -X utf8 install/core.py report` 的输出**（它只含结构与哈希：版本、系统、装了哪层、目标的路径与是否可写、块的长度与哈希）。
  **⚠ 不要贴配置文件内容** —— 那里面可能有别人的私密内容。
- **新增/修改一条准则**：用 [准则提案](../../issues/new?template=guideline_proposal.yml)。
  **准则必须带「判据：」行**（一句可执行、可证伪的话）—— 没有判据的准则会被 `selfcheck` 标为不可执行。
- **发布前自检**：`python tools/leak_scan.py` —— 它扫**工作区 + 全历史提交 + 提交信息**，
  三类介质。**「工作区干净」≠「仓库干净」。**

### 给贡献者与维护者

- **测试**：直接运行 —— `python -X utf8 tests/test_precommit_hook.py` 与 `python -X utf8 tests/test_installer_roundtrip.py`。`pytest tests/` 在这里收集不到任何用例（测试文件是普通 `main()` 脚本）并以退出码 5 结束。
- **改一条准则**：同时改 `guidelines/NN-*.md` **和** `guidelines/en/NN-*.md`（两边都要有 `判据：` 行）；新增或改号还要改 `hooks/pre-commit` 里手工清单；然后 `python -X utf8 install/core.py sync --agent generic --target . --apply`（重新派生 `AGENTS.md`）并跑 `python -X utf8 install/core.py selfcheck`。
- **发版**：改 `install/core.py` 的 `VERSION`（单一事实源）→ 写 `CHANGELOG.md` 条目 → 更新 README 每个语言段里的 `vX.Y.Z` 版本声明 → 跑 `selfcheck` → `git tag -a vX.Y.Z` → 发 GitHub Release（说明格式参照 `releases/v1.3.7.txt` / `releases/v1.5.4.txt`）。
- **发布前**：`python -X utf8 tools/leak_scan.py`（工作区 + 全历史 + 提交信息）与 `python -X utf8 tools/check_lang_backticks.py`。

---

## 边界（**请据此打折**）

- **无对照组、无固定任务集、无重复测量** ⇒ **不能据此做模型间比较。**
- **只记录失效，不记录同期大量成功的协作** ⇒ **明确的选择偏差。**
- **单一使用者的单一场景**，普适性未验证。
- **部分失效与 Agent 框架强相关**（上下文压缩、子 Agent 协作），不完全是模型行为。

### ⚠️ 使用前请知道的（**免责**）

- **安装器会改动你的 agent 配置文件**（`~/.claude/CLAUDE.md`、`AGENTS.md` 之类）。
  它**默认 dry-run**（不加 `--apply` 不写任何东西）、**幂等**、**可精确卸载**（`selfcheck` 里有还原用例），
  **但它改的是你的文件** —— **请先看 diff、自行备份、自担风险**（`LICENSE` 的 `AS IS` 条款适用）。
- **本仓库是使用者个人的观察记录，不是任何厂商的官方材料，也不代表任何厂商的立场。**
- **提交钩子会阻断提交**（这是它的设计目的）。它有 `--no-verify` 与 `AGENT_LESSONS_STRICT=0` 两个逃生口。

---

## 常见问题

<details>
<summary><b>支持哪些 Agent？</b></summary>

`claude`、`codex`、`gemini`、`cursor`、`copilot` 与 `generic`（任何会读根目录 `AGENTS.md` 的项目）。纯 API 循环只能拿到 L0 文本（本 README 与 `docs/`）和 L2 提交钩子。
</details>

<details>
<summary><b>会有任何东西离开我的机器吗？</b></summary>

不会。没有联网、没有遥测、不需要 API key。安装器只改你 Agent 配置里一个带标记的块，并把钩子复制进 `<target>/.git/hooks/`；钩子只在本地对你的暂存 diff 运行；`report` 只打印结构（路径缩短成 `~`）。
</details>

<details>
<summary><b>怎么撤销？</b></summary>

`python -X utf8 install/core.py uninstall --agent <agent> --apply` 只删那个带标记的块和它装的钩子；你自己的文字会逐字节还原（LF、CRLF、无尾换行的文件都在 `tests/test_installer_roundtrip.py` 里覆盖）。不加 `--apply` 就是 dry-run。
</details>

<details>
<summary><b>钩子拦了我的提交 —— 怎么办？</b></summary>

修那一行，或在该行加 `agent-lessons:allow`，或用 `git commit --no-verify`，或设 `AGENT_LESSONS_STRICT=0` 让它只警告不拦。行内 `agent-lessons:allow` 只对家目录路径检查生效——对凭据样式永不生效；`AGENT_LESSONS_QUIET=1` 只压清单（拦截与错误照旧打印）。钩子只拦真正可检测的东西（凭据、绝对家目录路径、>5 MB 大文件、不成对标记）；其余准则以清单形式打印。
</details>

<details>
<summary><b>为什么钩子不检查全部 32 条准则？</b></summary>

多数工程准则无法机器检查（“你的断言双向夹逼了吗？”无法从 diff 里检测）。假装检查它们的钩子会是一道永远通过的闸门 —— 比没有闸门更坏，因为它买走注意力（见 `hooks/pre-commit` 第 9–14 行）。
</details>

<details>
<summary><b>它真的有效果吗？有对照评测吗？</b></summary>

没有对照基准或对照组 —— 本仓库是个案记录，`docs/01` 自己也这么写。机制层面：L2 钩子有喂靶测试（`tests/test_precommit_hook.py`），安装器装卸逐字节往返（`tests/test_installer_roundtrip.py`），`selfcheck` 覆盖结构、漂移与 version/tag/CHANGELOG。agent 读了 L1 块之后是否更常遵守准则，取决于宿主与模型，本仓库并未确立。一次单主机探索性检查（2027-01-01；3 个脚本化任务 × 2 组 × 2 次重复，该机默认模型，隔离配置）12 次运行通过 11 次：两个脚本化代码任务两组都是 2/2，仓库洁净任务无块组 1/2、英文块组 2/2 —— 这是 n=1 的信号，不是效果度量。同一次检查也确认了 token 成本（见上文「成本」）。
</details>

<details>
<summary><b>git 报 cannot spawn .git/hooks/pre-commit —— 怎么办？</b></summary>

钩子文件损坏或没有可执行权限。删掉 `.git/hooks/pre-commit` 再运行 `install/core.py install --agent <agent> --apply`（或先跑 `install/core.py status` 看状态）。如果那里原本是别的钩子，安装器会拒绝覆盖并打印该路径。
</details>

---

## 引用

如果你用了这些准则、安装器或提交钩子，请引用：

```bibtex
@software{on9z_agent_lessons_2026,
  author  = {{ON9z}},
  title   = {agent-lessons: Failure modes and mechanism-building in agent collaboration},
  year    = {2026},
  version = {1.5.4},
  url     = {https://github.com/ON9z/hoh-lun-ong-gow},
  note    = {32 engineering guidelines, an installer, and a commit hook; a case series, not a benchmark}
}
```

机器可读元数据见 [`CITATION.cff`](CITATION.cff)。

---

## 许可

见 [`LICENSE`](LICENSE)。

---

<a id="zh-tw"></a>
# Agent 協作的失效模式與機制建設


**生命週期：** 活躍維護 —— 帶版本發布；目前 `v1.6.0`。**名稱說明：** `hoh-lun-ong-gow` 是專案最初建立時的倉庫名稱（slug）；專案本身叫 **agent-lessons**。

**同一作者的其他倉庫**（四個已凍結的研究發布與一個封存的遺留快照，各有自己的範圍與主張）：見 https://github.com/ON9z?tab=repositories。

**發布歷史說明：** 若干較早版本（包括最早的兩個帶 tag 的發布）的說明是在 2027-01-01（UTC+8）補發的；它們在 GitHub 上的 `published_at` 時間戳晚於版本日期，所以 Releases 側欄的順序並非嚴格單調，權威順序請以版本號為準。

**簡單來說**：如果你讓 AI 長時間幹活 —— 不是一問一答，而是幾十上百輪，它會改檔案、跑指令、留下副作用 ——
你會碰到一些**單輪評測裡根本不會出現**的毛病：

- 它說「我驗證過了」，**其實沒跑**；
- 它加了一個檢查，而那個檢查**永遠不會報錯**；
- 它以為改完了，**只改了一半**；
- 三樣東西都顯示綠燈，而那個綠**證明的是別的檔案**。

**這個倉庫是這些毛病的記錄，以及我們試出來的一套應對辦法。**

**它能幫你做的三件事：**

| 你想 | 用什麼 |
|---|---|
| **認出**這些毛病 | `docs/01`：按能力維度分類的失效模式，每條含現象 / 最小重現 / 緩解 |
| **防住**它們 | `docs/02` + `install/`：32 條準則，加一個可裝可卸的安裝器，把準則放到 AI **每次都會讀到**的地方 |
| **讓它自己露出來** | `docs/03` + `hooks/`：提交鉤子 / 哨兵 / 洩漏掃描，讓「沒做」和「做錯了」都瞞不住 |

**什麼時候用得上**：你在做 Agent，或者你已經和 AI 長期協作過，並且遇到過「它說『已經做完了』，結果不對」。
**什麼時候用不上**：你只用 AI 問一兩個問題；或者你要的是**模型跑分對比**（這裡沒有，見下面的「邊界」）。

**倉庫裡不含任何具體專案、業務、資料或身分資訊** —— 所有例子都抽象化過。

---

## 倉庫地圖 —— 從這裡開始看

| 路徑 | 是什麼 | 適合誰先看 |
|---|---|---|
| [`docs/01-failure-modes-in-long-horizon-collaboration.md`](docs/01-failure-modes-in-long-horizon-collaboration.md) | **按能力維度分類的失效模式**（指令遵循 / 長上下文檢索 / 工具使用 / 程式碼生成與自我修改 / 推理 / 事實性與自我評估 / 多步與代理協作）。每條含：現象 · 最小重現 · 緩解 · 對模型方的建議 | 想認出這些毛病 |
| [`docs/02-mechanisms-for-ai-assisted-engineering.md`](docs/02-mechanisms-for-ai-assisted-engineering.md) | **把「批評教訓」變成機制的一套做法**：四道門判據 / 準則自動注入 / 錯誤類型字典 / 清單對帳鉤子 / 派工模板 / **子 Agent 與團隊的使用判據與反例** / 預測到期 / 授權邊界 / 單一事實源 / 機制自證 | 想看做法與它們的反例 |
| [`docs/03-portable-mechanism-design.md`](docs/03-portable-mechanism-design.md) | **讓機制跨 Agent 生效**：宿主能力矩陣 / **五層設計 L0–L4** / 為什麼**提交鉤子**是跨 Agent 的最大公約數 / 能力偵測 / 逐層自證 / 隱私（只含結構不含內容） | 想把它移植到別的宿主或純 API 迴圈 |
| [`guidelines/`](guidelines/) 與 [`guidelines/en/`](guidelines/en/) | 32 條單檔準則（中文 + 英文）。`判据：` 是安裝器派生注入區塊時讀取的機器可讀行。 | 想讀或提一條準則 |
| [`install/`](install/) | `core.py`（單一事實源：install / status / sync / uninstall / selfcheck / report）+ 薄封裝 `install.sh`、`install.ps1`、`install.cmd` | 想裝上 32 條準則 |
| [`hooks/pre-commit`](hooks/pre-commit) | 可移植的 L2 閘門：攔截憑證樣式字串、絕對家目錄路徑、>5 MB 大檔案、不成對的區塊標記；印出準則清單 | 想要一道能說「不」的閘門 |
| [`tools/`](tools/) | `leak_scan.py`（工作區 + 全歷史 + 提交資訊）與 `check_lang_backticks.py`（簡繁程式碼 span 一致） | 想發布前自檢 |
| [`tests/test_precommit_hook.py`](tests/test_precommit_hook.py) | 鉤子的餵靶測試：已知壞樣本必須被攔，逃生口必須可用 | 改了鉤子 |
| [`CHANGELOG.md`](CHANGELOG.md) | **逐版本的變更記錄** —— 用自己的話講清失效模式、背後的實測、如何被驗證。目前 `v1.6.0`。 | 想看某條準則背後的證據 |

**L0–L4 分層**（`docs/03` 的設計分層）：L0 文字層（README/文件，靠模型或人自覺讀）、L1 專案檔案層（在 `AGENTS.md` / `CLAUDE.md` 之類檔案裡的標記塊）、L2 提交鉤子層（機器強制、能攔住提交）、L3 會話鉤子層（注入提醒）、L4 外部排程層（CI 或計畫任務告警）。安裝器寫 L0 + L1 + L2 並逐層報告；L3/L4 目前只是設計目標。

**餵靶測試（feed-target test）：** 拿一個構造好的已知壞樣本餵給檢查，確認它真的會紅（並且把守衛拿掉時檢查也會紅）；一個從沒被看到失敗過的檢查，還不能算證據。見 `tests/test_precommit_hook.py` 與 `docs/02`。

---

## 為什麼值得看（如果你在做 Agent 或做長期 AI 協作）

常見評測把任務切成**單輪、無狀態、有唯一正確答案**的題。而長期協作的真實特點是：

| 維度 | 常見評測 | 長程工程協作 |
|---|---|---|
| 回合數 | 1 | 數百~數千，**上下文會被壓縮** |
| 狀態 | 無 | **有**（檔案、資料庫、未提交產物、背景處理程序） |
| 正確性 | 單點 | **過程正確性**（「做過了」 ≠ 「做對了」） |
| 回饋 | 立刻 | **延遲且部分** |
| 工具 | 無 / 少量 | **大量，且帶副作用** |

**⇒ 本文記錄的失效，絕大多數在單輪評測裡看不見，甚至會被判為「正確」。**

---

## 三條可以立刻帶走的

**1. 四道門**（來自一次實測的兩個反例）
> **「建了」與「生效」之間隔著四道門：①被呼叫 ②在預算內跑完 ③真正出現在被消費的輸出裡 ④有人會讀它。**
> **任一未過，機制等於不存在 —— 而它還會給人「已經有了」的錯覺。**
>
> **驗收判據：「它死了 / 它沒跑 / 它被截了，誰知道？」答不出來，就是沒過第三、四道門。**

**2. 把驗證從第一層推到第二層**
> 不是「我做了」，而是「**它真的生效了、被看見了、且在反方向上也成立**」。
> 實測一天內發現 **7 個「判據可被空滿足」**的檢查（因次不匹配 / 覆蓋率不足 / 有限次重取樣傳回 0 /
> 解析度不足以達到閾值 / 允許清單形狀 / 終態標記掛在週期任務上 / 翻頁不驗證完整性）。
> **判據：「這個判據在什麼輸入下會為假？」—— 答不出來，它可能恆真。**

**3. 要求一個動作，必須同時給出「允許的實作方式」**
> 一份任務書只寫「必須拿已知壞版本驗證你的檢查會失敗」，**沒寫「怎麼拿」**
> ⇒ 執行方**原地修改了生產檔案**製造壞版本，指令逾時被移到背景 ⇒ **還原那一步沒跑到**
> ⇒ 工作區留在**被改壞的狀態**且無提示。

---

## 安裝（**可執行，不只是文件**）

本倉庫帶一個安裝器，把 32 條工程準則裝進你的 Agent 設定，並**冪等、可精確解除安裝**。

```bash
# Unix / macOS / Git Bash
sh    install/install.sh    install --agent claude            # 先 dry-run，看它要改什麼
sh    install/install.sh    install --agent claude --apply    # 真的寫
sh    install/install.sh    status
```
```bat
REM Windows cmd.exe（在倉庫根目錄執行）
install\install.cmd status
install\install.cmd install --agent claude
install\install.cmd install --agent claude --apply
```
```powershell
# Windows PowerShell（預設策略是 Restricted —— 只對這一次執行繞過）
powershell -ExecutionPolicy Bypass -File install\install.ps1 status
powershell -ExecutionPolicy Bypass -File install\install.ps1 install --agent claude --apply
```
`--agent` 支援 `claude` / `codex` / `gemini` / `cursor` / `copilot` / `generic`。`--lang` 選擇注入區塊的語言：`zh`（首次安裝預設）或 `en`；**不給則沿用區塊裡已記錄的語言**（`--teams` 同理）。`--scope user`（`claude` / `codex` / `gemini` 的預設）寫用戶級檔案；`--scope project` 寫 `--target` 下的專案檔案。`--target <dir>` 同時決定 L2 提交鉤子裝到哪裡：請傳你自己的專案目錄，否則在本克隆倉庫裡執行會把鉤子裝進本倉庫（目標為本倉庫時安裝器會印出警告）。`--non-interactive` 供腳本與 CI 跳過首次安裝提問。

**下載的是 ZIP 而不是 clone？** 解壓後同樣執行這些指令（`sh install/install.sh ...`、`install.cmd` 或 `install.ps1`）。L1 區塊照常安裝。ZIP 裡沒有 `.git`，所以 L2 鉤子會跳過（安裝器會明說）；要在本倉庫裡用 L2 就改用 `git clone`，或者用 `--target` 指向你自己的 git 專案。**自動化環境**請把 `CLAUDE_CONFIG_DIR` / `CODEX_HOME` 指到臨時目錄，避免測試動到真實設定；Windows 上 `Path.home()` 讀的是 `USERPROFILE`，不是 `HOME`。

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

**⇒ 裝完先驗證安裝本身**（全程不連網；工具在任何區域設定下都輸出中文，全部通過時退出碼 0）：

```bash
python -X utf8 install/core.py selfcheck        # 結構 + 中英對偶 + 派生區塊 + 版本/tag/CHANGELOG
python -X utf8 install/core.py status           # 裝了什麼、與準則是否一致
python -X utf8 tests/test_precommit_hook.py     # 提交鉤子的餵靶測試
python -X utf8 tools/leak_scan.py               # 工作區 + 全歷史 + 提交資訊
```
`python -X utf8 install/core.py report` 產生**只含結構、不含內容**的診斷包，用於貼 issue。

### 三條你一開始就要做的決定

| 決定 | 怎麼定 |
|---|---|
| **agent teams 策略** | `--teams=always`（需要就自己開分身）/ **`ask`（預設：每次先問你）** / `never`（不開）。**不給則沿用上次的選擇**，升級不會把你的設定重設。 |
| **裝哪幾層** | 目前安裝器寫 L0 文字 + L1 區塊 + L2 git 鉤子（見 `docs/03` §4），**逐層回報裝上了還是沒有**（例如目標不在 git 倉庫裡就沒有 L2）。L3/L4 是設計目標，尚未偵測。 |
| **提交鉤子** | 預設裝（它只寫進 `.git/hooks/`，本機、可逆）。它是**唯一不依賴宿主、又能真的說「不」**的一層。 |

**成本（2027-01-01 實測）。** 注入區塊由宿主每會話載入一次，不是每輪都載入：中文（`zh`）4,606 字元 / 約 3.1k tokens，英文（`en`）10,897 字元 / 約 2.9k tokens（Qwen2.5 BPE 代理計數）；本機真實 Claude Code 呼叫（隔離設定、其預設模型）顯示 `zh` 區塊增加 +2,854 input tokens。L2 鉤子不增加模型 token；一次乾淨提交會印出 32 行清單（2,353 位元組，agent 若讀取 commit 輸出約 600 tokens）——設 `AGENT_LESSONS_QUIET=1` 可只保留短摘要與攔截訊息。本 README 與 `docs/` 不會被自動載入。

**證據基礎。** 準則 01–19 大多對應 `docs/01` 的失效模式條目；較後的準則（20–32）由機制推導而來 —— 其證據是 `docs/02`、`tests/` 與 `selfcheck` 裡的論證、反例與自測，而不是 `docs/01` 裡另有一條事故記錄。

## 前置與**不依賴**

**前置：** 執行安裝器需要 Python 3.8+；`git` 只在安裝 L2 提交鉤子時需要。**全程不連網**。

**明確不依賴**（這一欄比上面那欄重要）：

- ⛔ **不依賴任何特定廠商或模型** —— 這些觀察來自長期協作，**換模型/換 Agent 依然適用**；
- ⛔ **不需要 API key、不需要付費服務、不需要連網**；
- ⛔ **不依賴 superpowers 之類的技能套件**（第三方 AI 程式設計代理技能套件，本專案不需要） —— 本倉庫的機制是**純文字 + git 鉤子**，
  任何能讀專案根目錄檔案的 Agent 都用得上（純 API 呼叫也有對應層，見 `docs/03` 的能力矩陣）；
- ⛔ **不要求你把工作流程交給它** —— 解除安裝一行指令，原文精確還原（`selfcheck` 裡有冪等與還原測試案例）。

## 回饋

**問題、反例、以及「你這條判據在我這裡不成立」**，都歡迎：

- **Bug / 裝不上**：用 [新 issue](../../issues/new?template=bug_report.yml)，
  **請貼上 `python -X utf8 install/core.py report` 的輸出**（它只含結構與雜湊：版本、系統、裝了哪層、目標的路徑與是否可寫、區塊的長度與雜湊）。
  **⚠ 不要貼設定檔內容** —— 那裡面可能有別人的私密內容。
- **新增/修改一條準則**：用 [準則提案](../../issues/new?template=guideline_proposal.yml)。
  **準則必須帶「判据：」行**（一句可執行、可證偽的話）—— 沒有判據的準則會被 `selfcheck` 標為不可執行。
- **發布前自檢**：`python tools/leak_scan.py` —— 它掃**工作區 + 全歷史提交 + 提交資訊**，
  三類介質。**「工作區乾淨」≠「倉庫乾淨」。**

### 給貢獻者與維護者

- **測試**：直接執行 —— `python -X utf8 tests/test_precommit_hook.py` 與 `python -X utf8 tests/test_installer_roundtrip.py`。`pytest tests/` 在這裡收集不到任何用例（測試檔是普通 `main()` 腳本）並以退出碼 5 結束。
- **改一條準則**：同時改 `guidelines/NN-*.md` **和** `guidelines/en/NN-*.md`（兩邊都要有 `判据：` 行）；新增或改號還要改 `hooks/pre-commit` 裡手工清單；然後 `python -X utf8 install/core.py sync --agent generic --target . --apply`（重新派生 `AGENTS.md`）並跑 `python -X utf8 install/core.py selfcheck`。
- **發版**：改 `install/core.py` 的 `VERSION`（單一事實源）→ 寫 `CHANGELOG.md` 條目 → 更新 README 每個語言段裡的 `vX.Y.Z` 版本聲明 → 跑 `selfcheck` → `git tag -a vX.Y.Z` → 發 GitHub Release（說明格式參照 `releases/v1.3.7.txt` / `releases/v1.5.4.txt`）。
- **發布前**：`python -X utf8 tools/leak_scan.py`（工作區 + 全歷史 + 提交資訊）與 `python -X utf8 tools/check_lang_backticks.py`。

---

## 邊界（**請據此打折**）

- **無對照組、無固定任務集、無重複測量** ⇒ **不能據此做模型間比較。**
- **只記錄失效，不記錄同期大量成功的協作** ⇒ **明確的選擇偏差。**
- **單一使用者的單一情境**，通用性未驗證。
- **部分失效與 Agent 框架強相關**（上下文壓縮、子 Agent 協作），不完全是模型行為。

### ⚠️ 使用前請知道的（**免責**）

- **安裝器會改動你的 agent 設定檔**（`~/.claude/CLAUDE.md`、`AGENTS.md` 之類）。
  它**預設 dry-run**（不加 `--apply` 不寫任何東西）、**冪等**、**可精確解除安裝**（`selfcheck` 裡有還原測試案例），
  **但它改的是你的檔案** —— **請先看 diff、自行備份、自負風險**（`LICENSE` 的 `AS IS` 條款適用）。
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

`python -X utf8 install/core.py uninstall --agent <agent> --apply` 只刪那個帶標記的區塊和它裝的鉤子；你自己的文字會逐位元組還原（LF、CRLF、無尾換行的檔案都在 `tests/test_installer_roundtrip.py` 裡覆蓋）。不加 `--apply` 就是 dry-run。
</details>

<details>
<summary><b>鉤子攔了我的提交 —— 怎麼辦？</b></summary>

修那一行，或在該行加 `agent-lessons:allow`，或用 `git commit --no-verify`，或設 `AGENT_LESSONS_STRICT=0` 讓它只警告不攔。行內 `agent-lessons:allow` 只對家目錄路徑檢查生效——對憑證樣式永不生效；`AGENT_LESSONS_QUIET=1` 只壓清單（攔截與錯誤照舊印出）。鉤子只攔真正可檢測的東西（憑證、絕對家目錄路徑、>5 MB 大檔案、不成對標記）；其餘準則以清單形式印出。
</details>

<details>
<summary><b>為什麼鉤子不檢查全部 32 條準則？</b></summary>

多數工程準則無法機器檢查（「你的斷言雙向夾逼了嗎？」無法從 diff 裡檢測）。假裝檢查它們的鉤子會是一道永遠通過的閘門 —— 比沒有閘門更壞，因為它買走注意力（見 `hooks/pre-commit` 第 9–14 行）。
</details>

<details>
<summary><b>它真的有效果嗎？有對照評測嗎？</b></summary>

沒有對照基準或對照組 —— 本倉庫是個案記錄，`docs/01` 自己也這麼寫。機制層面：L2 鉤子有餵靶測試（`tests/test_precommit_hook.py`），安裝器裝卸逐位元組往返（`tests/test_installer_roundtrip.py`），`selfcheck` 覆蓋結構、漂移與 version/tag/CHANGELOG。agent 讀了 L1 區塊之後是否更常遵守準則，取決於宿主與模型，本倉庫並未確立。一次單主機探索性檢查（2027-01-01；3 個腳本化任務 × 2 組 × 2 次重複，該機預設模型，隔離設定）12 次執行通過 11 次：兩個腳本化程式碼任務兩組都是 2/2，倉庫潔淨任務無區塊組 1/2、英文區塊組 2/2 —— 這是 n=1 的訊號，不是效果度量。同一次檢查也確認了 token 成本（見上文「成本」）。
</details>

<details>
<summary><b>git 報 cannot spawn .git/hooks/pre-commit —— 怎麼辦？</b></summary>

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
  version = {1.5.4},
  url     = {https://github.com/ON9z/hoh-lun-ong-gow},
  note    = {32 engineering guidelines, an installer, and a commit hook; a case series, not a benchmark}
}
```

機器可讀中繼資料見 [`CITATION.cff`](CITATION.cff)。

---

## 授權

見 [`LICENSE`](LICENSE)。

---


<a id="ja"></a>
# エージェント協働における失敗モードとメカニズム構築


**ライフサイクル：** アクティブ —— バージョン付きリリースを継続。現在 `v1.6.0`。**名前について：** `hoh-lun-ong-gow` はプロジェクト作成当初のリポジトリ名（slug）で、プロジェクト名は **agent-lessons** です。

**同著者による他のリポジトリ**（凍結済みの研究リリース 4 件とアーカイブ済み旧スナップショット 1 件。それぞれ範囲と主張が独立しています）：https://github.com/ON9z?tab=repositories を参照。

**リリース履歴の注記：** いくつかの過去バージョン（最初の 2 つのタグ付きリリースを含む）のノートは 2027-01-01（UTC+8）に遡って公開しました。GitHub 上の `published_at` タイムスタンプはバージョンの日付より後になるため、Releases サイドバーの並びは厳密な単調順ではありません。正式な順序はバージョン番号に従ってください。
**agent-lessons** — 長期的な AI エージェント協働のための、32 条のエンジニアリングガイドライン、ポータブルなインストーラー、git コミットフック。

**やさしく言うと**：AI に長く仕事をさせるとき —— 一問一答ではなく、何十回・何百回とターンを重ね、ファイルを編集し、コマンドを実行し、副作用を残すとき —— **単発の評価ではまったく現れない問題**にぶつかります：

- 「検証しました」と言うが、**実際には何も実行していない**；
- チェックを追加したが、そのチェックは**決して失敗できない**；
- 終わったつもりでいるが、**半分しか直していない**；
- 3 つとも緑になっているが、その緑は**別のファイル**を証明している。

**このリポジトリは、そうした問題の記録と、そこで編み出した一連の実践法です。**

**できること 3 つ：**

| やりたいこと | 使うもの |
|---|---|
| こうした失敗を**見つける** | `docs/01`：能力軸ごとに分類した失敗モード。各項目に 症状 / 最小再現 / 緩和策 |
| 失敗を**防ぐ** | `docs/02` + `install/`：32 条のガイドラインと、きれいに導入・削除できるインストーラー。AI が**毎セッション読む場所**に置きます |
| 失敗を**表面化させる** | `docs/03` + `hooks/`：コミットフック / センチネル / リークスキャン。「やっていない」と「間違ってやった」の両方を見えるようにします |

**役に立つとき**：エージェントを作っている、または AI と長期に協働していて「終わったと言ったのに結果が違う」に遭ったとき。
**役に立たないとき**：AI に 1〜2 個の質問をするだけのとき。または**モデルのベンチマーク比較**が欲しいとき（ここにはありません —— 下の「境界」を参照）。

**このリポジトリには、特定のプロジェクト・業務・データ・個人情報は一切含まれていません** —— 例はすべて抽象化してあります。

---

## リポジトリマップ — まずここから

| パス | 内容 | 向いている人 |
|---|---|---|
| [`docs/01-failure-modes-in-long-horizon-collaboration.en.md`](docs/01-failure-modes-in-long-horizon-collaboration.en.md) | **能力軸ごとの失敗モードの分類**（指示追従 / 長文脈検索 / ツール利用 / コード生成と自己改変 / 推論 / 事実性とメタ認知 / 多段・エージェント協働）。各項目：症状 · 最小再現 · 緩和策 · モデル開発者への提案 | 失敗を見つけたい人 |
| [`docs/02-mechanisms-for-ai-assisted-engineering.en.md`](docs/02-mechanisms-for-ai-assisted-engineering.en.md) | **「批判と教訓」をメカニズムに変える実践**：四つの関門の判定基準 / ガイドラインの自動注入 / エラー型辞書 / チェックリスト照合フック / 派遣テンプレート / **サブエージェントとチームを使う基準と反例** / 予測の期限 / 権限の境界 / 単一の真実の源 / メカニズムの自己証明 | 実践とその反例を読みたい人 |
| [`docs/03-portable-mechanism-design.en.md`](docs/03-portable-mechanism-design.en.md) | **メカニズムをエージェントをまたいで効かせる**：ホスト能力マトリクス / **5 層設計 L0–L4** / なぜ**コミットフック**が最も広い共通基盤か / 能力のプローブ / 層ごとの自己証明 / プライバシー（構造のみ、内容なし） | 別のホストや素の API ループへ移植したい人 |
| [`guidelines/`](guidelines/) と [`guidelines/en/`](guidelines/en/) | 32 本の 1 ファイル 1 ガイドライン（中国語 + 英語）。`判据：` はインストーラーが注入ブロックを生成するときに読む機械可読な基準行です。 | ガイドラインを読みたい・提案したい人 |
| [`install/`](install/) | `core.py`（単一の真実の源：install / status / sync / uninstall / selfcheck / report）+ 薄いラッパー `install.sh`・`install.ps1`・`install.cmd` | 32 条のガイドラインを入れたい人 |
| [`hooks/pre-commit`](hooks/pre-commit) | ポータブルな L2 ゲート：資格情報らしき文字列、絶対ホームパス、>5 MB の大きなファイル、対応の取れないブロックマーカーをブロックし、ガイドラインのチェックリストを表示します | 「いや」と言えるゲートが欲しい人 |
| [`tools/`](tools/) | `leak_scan.py`（作業ツリー + 全履歴 + コミットメッセージ）と `check_lang_backticks.py`（簡体字と繁体字のコード span の一致） | 公開前に確認したい人 |
| [`tests/test_precommit_hook.py`](tests/test_precommit_hook.py) | フックの餌テスト：既知の悪いサンプルは必ずブロックされ、エスケープハッチは必ず動く | フックを変更した人 |
| [`CHANGELOG.md`](CHANGELOG.md) | **バージョンごとの変更履歴** —— 失敗モードを自分の言葉で、背後の計測と検証方法とともに記録。現在 `v1.6.0`。 | ガイドラインの根拠を知りたい人 |

**L0–L4 の層**（`docs/03` の設計層）：L0 テキスト層（README/ドキュメント。モデルまたは人の良心に頼る）、L1 プロジェクトファイル層（`AGENTS.md` / `CLAUDE.md` などのマーク付きブロック）、L2 コミットフック層（機械的に強制しコミットを止められる）、L3 セッションフック層（リマインダーを注入）、L4 外部スケジュール層（CI や定期タスクで通知）。インストーラーは L0 + L1 + L2 を書き、層ごとに報告します。L3/L4 は現時点では設計目標です。

**フィードターゲットテスト（喂靶测试）：** 既知の悪いサンプルを検査に与え、本当に赤くなること（ガードを外せば赤くなること）を確かめるテストです。一度も失敗を観測していないチェックは、まだ証拠になりません。`tests/test_precommit_hook.py` と `docs/02` を参照。

---

## なぜ読む価値があるか（エージェント構築・長期 AI 協働をしているなら）

よくある評価は、タスクを**単発・無状態・正解が一意**な問いに切り分けます。しかし長期協働の本当の性質は違います：

| 次元 | よくある評価 | 長期エンジニアリング協働 |
|---|---|---|
| ターン数 | 1 | 数百〜数千、**文脈が圧縮される** |
| 状態 | なし | **あり**（ファイル、データベース、未コミットの成果物、バックグラウンドプロセス） |
| 正しさ | 単一点 | **プロセスの正しさ**（「やった」≠「正しくやった」） |
| フィードバック | 即時 | **遅延し、部分的** |
| ツール | なし / 少数 | **多数、しかも副作用あり** |

**⇒ ここに記録されている失敗のほとんどは、単発の評価では見えません —— 「正解」と採点されるものさえあります。**

---

## すぐに持ち帰れる 3 つのこと

**1. 四つの関門**（ある計測での 2 つの実例から）
> **「作った」と「効いている」の間には四つの関門があります：①呼ばれる ②予算内に終わる ③消費される出力に実際に現れる ④誰かが読む。**
> **どれか 1 つでも通らなければ、メカニズムは存在しないのと同じ —— しかも「もうある」という錯覚を与えます。**
>
> **受け入れ基準：「それが死んだ / 動かなかった / 途中で切られたとき、誰が気づく？」答えられなければ第 3・第 4 の関門は通っていません。**

**2. 検証を第 1 層から第 2 層へ押し上げる**
> 「やった」ではなく「**実際に効き、見られ、逆向きでも成り立つ**」。
> 計測：ある 1 日で**「基準が空でも満たせてしまう」チェック**が **7 個**見つかりました（単位の不一致 / カバレッジ不足 / 有限回の再サンプリングが 0 を返す / 解像度が閾値に届かない / 許可リストの形 / 周期タスクにぶら下がった終端マーカー / ページングの完全性未検証）。
> **判定基準：「この基準は、どんな入力なら偽になるか？」—— 答えられなければ、それは常に真かもしれません。**

**3. ある動作を要求するなら、「許された実装方法」も一緒に与える**
> 指示書には「既知の悪い版でチェックが失敗することを必ず検証せよ」とだけ書かれ、**「どうやって用意するか」は書かれていなかった**
> ⇒ 実行者は**本番ファイルをその場で書き換えて**悪い版を作り、コマンドはタイムアウトしてバックグラウンドへ ⇒ **元に戻す手順は実行されなかった**
> ⇒ 作業ツリーは**壊れた状態のまま**、何の表示もなく残った。

---

## インストール（**実行可能、文書だけではない**）

このリポジトリには、32 条のエンジニアリングガイドラインをエージェントの設定に**冪等に、かつ正確にアンインストールできる形で**入れるインストーラーが付いています。

```bash
# Unix / macOS / Git Bash
sh    install/install.sh    install --agent claude            # まず dry-run。何が変わるか見る
sh    install/install.sh    install --agent claude --apply    # 実際に書き込む
sh    install/install.sh    status
```
```bat
REM Windows cmd.exe（リポジトリのルートで実行）
install\install.cmd status
install\install.cmd install --agent claude
install\install.cmd install --agent claude --apply
```
```powershell
# Windows PowerShell（既定のポリシーは Restricted —— この 1 回だけバイパスする）
powershell -ExecutionPolicy Bypass -File install\install.ps1 status
powershell -ExecutionPolicy Bypass -File install\install.ps1 install --agent claude --apply
```
`--agent` は `claude` / `codex` / `gemini` / `cursor` / `copilot` / `generic` を受け付けます。`--lang` は注入ブロックの言語を選びます：`zh`（初回インストール時の既定）または `en`。**省略すると、ブロックにすでに記録されている言語を引き継ぎます**（`--teams` も同様）。`--scope user`（`claude` / `codex` / `gemini` の既定）はユーザー単位のファイルに書き、`--scope project` は `--target` 下のプロジェクトファイルに書きます。`--target <dir>` は L2 コミットフックの入れ先も決めます：自分のプロジェクトのディレクトリを渡してください。このクローンしたリポジトリで実行すると、フックはこのクローンに入ります（対象がこのリポジトリ自身のときインストーラーが警告を出します）。`--non-interactive` はスクリプトや CI で初回インストールの質問を飛ばします。

**ZIP をダウンロードした場合（clone ではない）** 解凍して同じコマンド（`sh install/install.sh ...`、`install.cmd`、`install.ps1`）を実行します。L1 ブロックは通常どおり入ります。ZIP には `.git` がないため L2 フックはスキップされます（インストーラーがその旨を表示します）。このリポジトリ内で L2 も使うなら `git clone` を、あるいは `--target` で自分の git プロジェクトを指定してください。**自動化環境**では `CLAUDE_CONFIG_DIR` / `CODEX_HOME` を一時ディレクトリに向け、実際の設定に触れないようにしてください。Windows では `Path.home()` は `HOME` ではなく `USERPROFILE` を読みます。

### `--agent` が編集するファイル

| `--agent` | 対象ファイル | 備考 |
|---|---|---|
| `claude` | ユーザー `~/.claude/CLAUDE.md`（または `$CLAUDE_CONFIG_DIR/CLAUDE.md`）、プロジェクト `<target>/CLAUDE.md` | 既定はユーザー単位。`--scope project` でプロジェクトファイルへ。CLAUDE.md がないとき Claude Code はプロジェクトの `AGENTS.md` も読みます |
| `codex` | ユーザー `~/.codex/AGENTS.md`（または `$CODEX_HOME/AGENTS.md`）、プロジェクト `<target>/AGENTS.md` | 既定はユーザー単位。`--scope project` でプロジェクトファイルへ |
| `gemini` | ユーザー `~/.gemini/GEMINI.md`、プロジェクト `<target>/GEMINI.md` | 既定はユーザー単位。`--scope project` でプロジェクトファイルへ（Gemini CLI） |
| `cursor` | `<target>/AGENTS.md`（`--target` の既定は現在のディレクトリ） | プロジェクト単位。Cursor はルートの AGENTS.md も読みます |
| `copilot` | `<target>/.github/copilot-instructions.md` | プロジェクト単位。リポジトリ全体の指示を読む GitHub Copilot の面をカバー |
| `generic` | `<target>/AGENTS.md`（`--target <dir>` を渡す） | プロジェクト単位。ルートの AGENTS.md を読むエージェントなら何でも（Codex、CLAUDE.md のない Claude Code、Cursor、Cline、Windsurf、Copilot のエージェント面） |

L2 フックは `--no-git-hook` を付けない限り `<target>/.git/hooks/pre-commit` に入ります（自分が入れたものではないフックは上書きしません）。上のパスは各エージェントの公式ドキュメントに基づきます（リンクは `docs/03`）。Aider は自分の設定で `--read CONVENTIONS.md` が必要なため対象外です。

**⇒ インストールの後は、インストール自体を検証する**（ネットワーク不要。ツールはどのロケールでも中国語で出力し、全チェック通過で終了コード 0）：

```bash
python -X utf8 install/core.py selfcheck        # 構造 + 中英の対偶 + 派生ブロック + バージョン/tag/CHANGELOG
python -X utf8 install/core.py status           # 何が入っているか、ガイドラインと一致するか
python -X utf8 tests/test_precommit_hook.py     # コミットフックの餌テスト
python -X utf8 tools/leak_scan.py               # 作業ツリー + 全履歴 + コミットメッセージ
```
`python -X utf8 install/core.py report` は**構造のみ・内容なし**の診断バンドルを出力します（issue に貼る用）。

### 最初に決める 3 つのこと

| 決定 | 決め方 |
|---|---|
| **agent teams の方針** | `--teams=always`（必要なら自分でサブエージェント/チームを起動）/ **`ask`（既定：毎回まずあなたに聞く）** / `never`（起動しない）。**省略すると前回の選択が引き継がれます** —— アップグレードしても設定はリセットされません。 |
| **入れる層** | 現在のインストーラーは L0 テキスト + L1 ブロック + L2 git フックを書きます（`docs/03` §4 参照）。**層ごとに入った／入らなかったを報告します**（例：対象が git リポジトリでなければ L2 なし）。L3/L4 は設計目標で、まだプローブしません。 |
| **コミットフック** | 既定で入ります（`.git/hooks/` に書くだけで、ローカル・可逆）。**ホストに依存せず、本当に「いや」と言える唯一の層**です。 |

**コスト（2027-01-01 実測）。** 注入ブロックはホストがセッションごとに 1 回読み込みます（毎ターンではありません）：中国語（`zh`）は 4,606 文字・約 3.1k tokens、英語（`en`）は 10,897 文字・約 2.9k tokens（Qwen2.5 BPE による代理計数）。このマシンでの実際の Claude Code 呼び出し（隔離設定・その既定モデル）では `zh` ブロックで +2,854 input tokens でした。L2 フックはモデルの token を増やしません。クリーンなコミットでは 32 行のチェックリストを表示します（2,353 バイト、エージェントがコミット出力を読むなら約 600 tokens）。`AGENT_LESSONS_QUIET=1` で短い要約とブロックメッセージだけにできます。この README と `docs/` は自動では読み込まれません。

**根拠の範囲。** ガイドライン 01–19 は主に `docs/01` の失敗モード項目で裏づけられています。後半のガイドライン（20–32）はメカニズムからの導出で、根拠は `docs/02`・`tests/`・`selfcheck` の議論・反例・自己テストであり、`docs/01` に別の事故記録があるわけではありません。

## 前提と**依存しないもの**

**前提：** インストーラーの実行に Python 3.8+、L2 コミットフックにだけ `git` が必要です。**すべてオフラインで動きます**。

**明示的に依存しないもの**（こちらの列のほうが大事です）：

- ⛔ **特定のベンダーやモデルに依存しない** —— これらの観察は長期協働から来ており、**モデルやエージェントを替えても当てはまります**；
- ⛔ **API キー不要、有料サービス不要、ネットワーク不要**；
- ⛔ **superpowers などのスキルパッケージに依存しない**（AI コーディングエージェント向けの第三者製スキルパック。ここでは不要） —— ここでのメカニズムは**プレーンテキスト + git フック**。プロジェクトのルートのファイルを読めるエージェントなら何でも使えます（素の API 呼び出し向けの層もあります —— `docs/03` の能力マトリクス参照）；
- ⛔ **ワークフローを明け渡す必要はありません** —— アンインストールは 1 コマンド、元の文章は正確に復元されます（`selfcheck` に冪等性と復元のケースあり）。

## フィードバック

**問題・反例・「あなたのこの基準は私の環境では成り立たない」**、どれも歓迎します：

- **バグ / インストールできない**：[新しい issue](../../issues/new?template=bug_report.yml) を立て、**`python -X utf8 install/core.py report` の出力を貼ってください**（バージョン、OS、どの層が入っているか、対象のパスと書き込み可否、ブロックの長さとハッシュだけを含む構造のみの情報です）。
  **⚠ 設定ファイルの中身は貼らないでください** —— 他の人の私的な内容が入っている可能性があります。
- **ガイドラインの追加・変更**：[ガイドライン提案](../../issues/new?template=guideline_proposal.yml) を使ってください。
  **ガイドラインには `判据：` 行（実行可能で反証可能な一文）が必須**です —— 基準のないガイドラインは `selfcheck` から実行不能と判定されます。
- **公開前の自己点検**：`python -X utf8 tools/leak_scan.py` —— **作業ツリー + 全履歴 + コミットメッセージ**の 3 媒体をスキャンします。
  **「作業ツリーがきれい」≠「リポジトリがきれい」。**

### コントリビューターとメンテナー向け

- **テスト**：直接実行してください —— `python -X utf8 tests/test_precommit_hook.py` と `python -X utf8 tests/test_installer_roundtrip.py`。`pytest tests/` はここでは何も収集しない（テストファイルは普通の `main()` スクリプト）ので、終了コード 5 で終わります。
- **ガイドラインを変える**：`guidelines/NN-*.md` **と** `guidelines/en/NN-*.md` の両方を編集（両方に `判据：` 行が必要）。追加・番号変更したら `hooks/pre-commit` の手書きリストも更新し、`python -X utf8 install/core.py sync --agent generic --target . --apply`（`AGENTS.md` を再生成）と `python -X utf8 install/core.py selfcheck` を実行します。
- **リリース**：`install/core.py` の `VERSION`（単一の真実の源）を上げ、`CHANGELOG.md` に項目を追加し、README の各言語セグメントの `vX.Y.Z` 宣言を更新し、`selfcheck` を実行してから `git tag -a vX.Y.Z` し、GitHub Release を公開します（説明の書式は `releases/v1.3.7.txt` / `releases/v1.5.4.txt` を参照）。
- **公開前**：`python -X utf8 tools/leak_scan.py`（作業ツリー + 全履歴 + コミットメッセージ）と `python -X utf8 tools/check_lang_backticks.py`。

---

## 境界（**割り引いて読む**）

- **対照群なし、固定のタスク集合なし、反復計測なし** ⇒ **これでモデル間の比較はできません。**
- **失敗だけを記録し、同じ時期の大量の成功した協働は記録していない** ⇒ **明確な選択バイアス。**
- **単一の利用者の単一の環境**。一般性は未検証。
- **一部の失敗はエージェントフレームワークに強く結びついている**（文脈の圧縮、サブエージェント協働）—— 純粋なモデル挙動ではありません。

### ⚠️ 使う前に知っておくこと（**免責**）

- **インストーラーはあなたのエージェント設定ファイルを変更します**（`~/.claude/CLAUDE.md`、`AGENTS.md` など）。**既定は dry-run**（`--apply` なしでは何も書かない）、**冪等**、**正確にアンインストール可能**（`selfcheck` に復元ケースあり）ですが、**あなたのファイルを変えます** —— **先に diff を見て、自分でバックアップし、自己責任で**（`LICENSE` の `AS IS` 条項が適用されます）。
- **このリポジトリは 1 人の利用者の個人的な観察記録です。どのベンダーの公式資料でもなく、どのベンダーの立場も代表しません。**
- **コミットフックはコミットをブロックします**（それが設計目的です）。逃げ道は 2 つ：`--no-verify` と `AGENT_LESSONS_STRICT=0`。

---

## FAQ

<details>
<summary><b>どのエージェントに対応していますか？</b></summary>

`claude`、`codex`、`gemini`、`cursor`、`copilot`、`generic`（ルートの `AGENTS.md` を読むプロジェクトなら何でも）。素の API ループが受け取れるのは L0 のテキスト（この README と `docs/`）と L2 のコミットフックだけです。
</details>

<details>
<summary><b>何かがマシンの外に出ていきますか？</b></summary>

いいえ。ネットワークアクセスもテレメトリも API キーもありません。インストーラーはエージェント設定内の 1 つのマーカー付きブロックを編集し、フックを `<target>/.git/hooks/` にコピーするだけ。フックはローカルのステージ済み diff に対してだけ走り、`report` は構造のみを出力します（パスは `~` に短縮）。
</details>

<details>
<summary><b>元に戻すには？</b></summary>

`python -X utf8 install/core.py uninstall --agent <agent> --apply` はマーカー付きブロックと、それが入れたフックだけを削除します。あなた自身の文章はバイト単位で復元されます（LF・CRLF・末尾改行なしのファイルは `tests/test_installer_roundtrip.py` がカバー）。`--apply` を付けなければ dry-run です。
</details>

<details>
<summary><b>フックにコミットを止められました —— どうすれば？</b></summary>

その行を直す、その行に `agent-lessons:allow` を付ける、`git commit --no-verify` を使う、または `AGENT_LESSONS_STRICT=0` を設定して警告だけにする、のいずれかです。行内の `agent-lessons:allow` が効くのはホームパス検査だけで、資格情報の形には決して効きません。`AGENT_LESSONS_QUIET=1` はチェックリストだけを抑えます（ブロックとエラーは表示されます）。フックがブロックするのは本当に検出できるもの（資格情報、絶対ホームパス、>5 MB のファイル、対応の取れないマーカー）だけで、残りのルールはチェックリストとして表示されます。
</details>

<details>
<summary><b>なぜフックは 32 条すべてをチェックしないのですか？</b></summary>

ほとんどのエンジニアリングガイドラインは機械的にチェックできません（「あなたのアサーションは両側を挟んでいますか？」は diff からは検出できない）。チェックするふりをするフックは常に通るゲートになり、ゲートがないより悪いです —— 注意を買い取ってしまうからです（`hooks/pre-commit` の 9–14 行を参照）。
</details>

<details>
<summary><b>実際に効果はありますか？ 対照評価はありますか？</b></summary>

対照ベンチマークも対照群もありません —— 本リポジトリは事例集であり、`docs/01` もそう書いています。仕組みの面では、L2 フックは餌テスト済み（`tests/test_precommit_hook.py`）、インストーラーの往復はバイト単位（`tests/test_installer_roundtrip.py`）、`selfcheck` が構造・ドリフト・version/tag/CHANGELOG を確認します。エージェントが L1 ブロックを読んだ後により多く準拠するかはホストとモデルに依存し、ここでは確立していません。1 ホストでの探索的チェック（2027-01-01、3 種のスクリプト化タスク × 2 アーム × 2 回反復、そのマシンの既定モデル、隔離設定）は 12 回中 11 回合格しました：スクリプト化コードの 2 タスクは両アームとも 2/2、リポジトリを元の状態に戻すタスクはブロックなし 1/2 対 英語ブロック 2/2 —— n=1 のシグナルで、効果の測定ではありません。同じチェックで token コストも確認しました（上の「コスト」参照）。
</details>

<details>
<summary><b>git が cannot spawn .git/hooks/pre-commit と言う —— どうする？</b></summary>

フックファイルが壊れているか実行可能ではありません。`.git/hooks/pre-commit` を削除し、`install/core.py install --agent <agent> --apply` を再実行してください（`install/core.py status` で状態を確認できます）。そこに別のフックがある場合、インストーラーは上書きを拒否し、そのパスを表示します。
</details>

---

## 引用

これらのガイドライン、インストーラー、コミットフックを使う場合は、次を引用してください：

```bibtex
@software{on9z_agent_lessons_2026,
  author  = {{ON9z}},
  title   = {agent-lessons: Failure modes and mechanism-building in agent collaboration},
  year    = {2026},
  version = {1.5.4},
  url     = {https://github.com/ON9z/hoh-lun-ong-gow},
  note    = {32 engineering guidelines, an installer, and a commit hook; a case series, not a benchmark}
}
```

機械可読メタデータは [`CITATION.cff`](CITATION.cff) にあります。

---

## ライセンス

[`LICENSE`](LICENSE) を参照してください。

---
