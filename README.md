English | [中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md)

[![selfcheck](https://github.com/ON9z/hoh-lun-ong-gow/actions/workflows/selfcheck.yml/badge.svg)](https://github.com/ON9z/hoh-lun-ong-gow/actions/workflows/selfcheck.yml)
[![Release](https://img.shields.io/github/v/release/ON9z/hoh-lun-ong-gow)](https://github.com/ON9z/hoh-lun-ong-gow/releases)
[![License: MIT](https://img.shields.io/github/license/ON9z/hoh-lun-ong-gow)](LICENSE)
![Status](https://img.shields.io/badge/status-engineering%20practice%2C%20not%20a%20benchmark-orange)

---

# Failure modes and mechanism-building in agent collaboration


Lifecycle: active, versioned releases; current `v1.8.1`. Name: `hoh-lun-ong-gow` is the repository slug chosen when the project was first created; the project is called agent-lessons.

Requirements: Python 3.8+ (standard library only) and git.

Other repositories by the same author (four frozen research releases and an archived legacy snapshot, each with its own scope and claims): see https://github.com/ON9z?tab=repositories.

Release history note: notes for several earlier versions (including the two earliest tagged releases) were published retroactively on 2027-01-01 (UTC+8); their GitHub `published_at` timestamps are later than the versions' dates, so the Releases sidebar order is not strictly monotonic. The authoritative order is the version number itself.

In plain terms: if you let an AI work for a long time -- not one question and one answer, but
dozens or hundreds of turns, where it edits files, runs commands and leaves side effects behind --
you will hit problems that simply do not show up in single-turn evaluation:

- it says "I verified it", **but never actually ran anything**;
- it adds a check, and that check **can never fail**;
- it thinks it is done, **having changed half of it**;
- three things all show green, and that green **proves something about a different file**.

The repository records these problems and the practices we worked out in response.

Three things it can do for you:

| What you want | What to use |
|---|---|
| Recognise these failures | `docs/01`: failure modes classified by capability dimension; each has symptom / minimal reproduction / mitigation |
| Prevent them | `docs/02` + `install/`: 32 guidelines plus an installer that can be installed and removed cleanly, putting them where the AI reads them every session |
| Make them surface | `docs/03` + `hooks/`: a commit hook / sentinels / a leak scan, so that "did not do it" and "did it wrong" both become visible |

Evidence note: the installer and the commit hook are self-tested; whether an agent behaves better after reading the block is not established (one host, 3 tasks x 2 arms x 2 runs, 11/12 passed; n=1). The exploratory check used the full English block; the default compact block was not tested separately. See the FAQ.

When this is useful: you are building an agent, or you have worked with an AI over a long horizon
and hit "it said it was done, and the result was wrong".
When it is not: you only ask an AI one or two questions; or what you want is a model benchmark
comparison (there is none here; see "Limitations" below).

No specific project, business, data or identity information appears in this repository -- every
example has been abstracted.

---

## Repository map

| Path | What it is | Start here if you… |
|---|---|---|
| [`docs/01-failure-modes-in-long-horizon-collaboration.en.md`](docs/01-failure-modes-in-long-horizon-collaboration.en.md) | Failure modes classified by capability dimension (instruction following / long-context retrieval / tool use / code generation and self-modification / reasoning / factuality and metacognition / multi-step and agentic collaboration). Each entry: symptom · minimal reproduction · mitigation · suggestion for model developers | want to recognise the failures |
| [`docs/02-mechanisms-for-ai-assisted-engineering.en.md`](docs/02-mechanisms-for-ai-assisted-engineering.en.md) | Turning "criticism and lessons" into mechanisms: four-gates criterion / automatic guideline injection / error-type dictionary / checklist-reconciliation hook / dispatch template / criteria and counterexamples for subagents and teams / prediction expiry / authorization boundaries / single source of truth / mechanism self-proof | want the practices and their counterexamples |
| [`docs/03-portable-mechanism-design.en.md`](docs/03-portable-mechanism-design.en.md) | Making mechanisms work across agents: host capability matrix / five-layer design L0–L4 / why the commit hook is the broadest common ground / capability probing / per-layer self-proof / privacy (structure, not content) | want to port this to another host or a plain API loop |
| [`guidelines/`](guidelines/) and [`guidelines/en/`](guidelines/en/) | 32 one-file guidelines (Chinese + English; English uses `Criterion:`); `guidelines/INDEX.md` groups them by family. `判据：` / `Criterion:` is the machine-readable criterion line the installer derives from. | want to read or propose a guideline |
| [`install/`](install/) | `core.py` (single source: install / status / sync / uninstall / selfcheck / report) + thin wrappers `install.sh`, `install.ps1`, `install.cmd` | want to install the 32 guidelines |
| [`hooks/pre-commit`](hooks/pre-commit) | The portable L2 gate: blocks credential-shaped strings, absolute home paths, >5 MB blobs and unmatched block markers; prints the guideline checklist | want a gate that can say no |
| [`tools/`](tools/) | `leak_scan.py` (working tree + full history + commit messages) and `check_lang_backticks.py` (CN↔TW code-span parity) | want to check before publishing |
| [`tests/test_precommit_hook.py`](tests/test_precommit_hook.py) | Feed-target tests for the hook: known-bad samples must be blocked; the escape hatches must work | changed the hook |
| [`CHANGELOG.md`](CHANGELOG.md) | What changed, version by version, the failure mode in its own words, the measurement behind it, how it was verified. Current: `v1.8.1`. | want the evidence behind a guideline |

Layers L0–L4 (design layers from `docs/03`): L0 text (README/docs the agent may read), L1 project-file block (a marked block in e.g. `AGENTS.md` / `CLAUDE.md`), L2 commit hook (machine-enforced gate that can block a commit), L3 session hook (injects a reminder), L4 external scheduling (CI or scheduled task that alerts). The installer writes L0 + L1 + L2 and reports each layer; L3/L4 are design targets.

Feed-target test (喂靶测试): run a check against a constructed known-bad sample and confirm it really turns red (and that it would also turn red if the guard were absent); a check never observed to fail is not yet evidence. See `tests/test_precommit_hook.py` and `docs/02`.

---

## Who this is for

Common evaluations cut tasks into single-turn, stateless questions with a unique correct
answer. The properties of long-term collaboration are different:

| Dimension | Common evaluation | Long-horizon engineering collaboration |
|---|---|---|
| Turns | 1 | hundreds–thousands, context gets compacted |
| State | none | present (files, databases, uncommitted artifacts, background processes) |
| Correctness | a single point | process correctness ("was done" ≠ "was done right") |
| Feedback | immediate | delayed and partial |
| Tools | none / few | many, and with side effects |

Most of the failures recorded here are invisible in single-turn evaluation, some would even
be scored as "correct".

---

## What you can take away

1. The four gates (from two counterexamples in one measurement)
> Between "built" and "takes effect" stand four gates: ① it is called ② it finishes within
> budget ③ it actually appears in the output that is consumed ④ someone will read it.
> If any gate is not passed, the mechanism does not exist, and it still gives people the
> illusion that they "already have it".
>
> Acceptance criterion: "If it dies / it doesn't run / it gets cut off, who knows?" If you
> cannot answer, gates three and four are not passed.

2. Push verification from the first level to the second
> Not "I did it", but "it actually took effect, it was seen, and it also holds in the opposite
> direction".
> Measured: 7 checks that "a criterion can be vacuously satisfied" were found in a single day
> (unit mismatch / insufficient coverage / finite resampling returning 0 / resolution
> insufficient to reach the threshold / allowlist shape / a terminal-state marker hung on a
> periodic task / paging without completeness verification).
> The criterion: "Under what input would this criterion be false?", if you cannot answer
> that, it may be always true.

3. When you require an action, you must also give the "permitted way to implement it"
> A task brief said only "you must verify with a known-bad version that your check fails",
> without saying "how to obtain it"
> the executor modified a production file in place to manufacture the bad version, the
> command timed out and was moved to the background, so the restore step never ran
> the working tree was left in the broken state with no indication.

---

## Install

This repository ships an installer that puts the 32 engineering guidelines into your agent's
configuration, idempotently and with exact uninstall.

```bash
# Unix / macOS / Git Bash
sh    install/install.sh    install --agent claude --scope project --target /path/to/your-project            # dry-run first; see what it would change
sh    install/install.sh    install --agent claude --scope project --target /path/to/your-project --apply    # actually write
sh    install/install.sh    status
```
```bat
REM Windows cmd.exe (run from the repository root)
install\install.cmd status
install\install.cmd install --agent claude --scope project --target C:\path\to\your-project
install\install.cmd install --agent claude --scope project --target C:\path\to\your-project --apply
```
```powershell
# Windows PowerShell (the default policy is Restricted — bypass it for this run only)
powershell -ExecutionPolicy Bypass -File install\install.ps1 status
powershell -ExecutionPolicy Bypass -File install\install.ps1 install --agent claude --scope project --target C:\path\to\your-project --apply
```
`--agent` accepts `claude` / `codex` / `gemini` / `cursor` / `copilot` / `generic`. `--lang` chooses the injected block's language: `zh` (default on first install) or `en`; if omitted, the language already recorded in your block is kept (same for `--teams`). `--scope user` (default for `claude` / `codex` / `gemini`) writes the user-level file; `--scope project` writes the project file under `--target`. `--target <dir>` also sets where the L2 commit hook is installed: pass your own project directory, otherwise running from this cloned repository installs the hook into this clone (the installer prints a warning when the target is this repository). `--non-interactive` skips the first-install question for scripts and CI. New installs use the compact block (titles only) by default; `--block-style full` adds the criterion lines; existing blocks keep the style recorded in them. On uninstall, `--only-hook` removes only the L2 hook and `--no-git-hook` removes only the block.

Downloaded the ZIP instead of cloning? Unzip it and run the same commands (`sh install/install.sh ...`, `install.cmd`, or `install.ps1`). The L1 block installs normally. A ZIP has no `.git`, so the L2 hook is skipped (the installer says so); use `git clone` if you want L2 inside this repository, or pass `--target` pointing at your own git project. In automation, point `CLAUDE_CONFIG_DIR` / `CODEX_HOME` at a temporary directory so tests never touch your real config; on Windows `Path.home()` reads `USERPROFILE`, not `HOME`.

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

After installing, verify the install itself (no network needed; the tool prints in Chinese in every locale and exits 0 when all checks pass):

```bash
python -X utf8 install/core.py selfcheck        # structure + zh/en parity + derived block + version/tag/CHANGELOG
python -X utf8 install/core.py status           # what is installed, and whether it matches guidelines
python -X utf8 tests/test_precommit_hook.py     # feed-target test of the commit hook
python -X utf8 tools/leak_scan.py               # working tree + full history + commit messages
```
`python -X utf8 install/core.py report` generates a diagnostic bundle that is structure-only and content-free, for pasting into an issue.

### Setup choices

| Decision | How to make it |
|---|---|
| agent teams policy | `--teams=always` (spawn subagents/teammates yourself when needed) / `ask` (the default: ask you first, every time) / `never` (do not spawn). If omitted, your previous choice is kept, upgrading will not reset your setting. |
| Which layers to install | The current installer writes L0 text + the L1 block + the L2 git hook where available (see `docs/03` §4); it reports each layer as installed or not (e.g. a target that is not a git repository gets no L2). L3/L4 are design targets, not probed yet. |
| Commit hook | Installed by default (it only writes into `.git/hooks/`, local and reversible). It is the only layer that does not depend on the host and can refuse a commit. |

Cost (measured 2027-01-01). The injected block is loaded once per session by the host, not per turn. New installs default to the compact block (titles only): 1,523 characters / about 1.0k tokens in Chinese (`zh`) and 3,694 characters / about 0.9k tokens in English (`en`) under a Qwen2.5 BPE proxy. The full block (`--block-style full`) adds the criterion lines: 4,077 characters / about 2.8k tokens (zh) and 10,699 characters / about 2.6k tokens (en); a Claude Code call on this machine (isolated config, its configured model) showed +2,581 input tokens for the full `zh` block. The L2 hook calls no model; it is quiet by default (137–215 B on a clean commit, about 40 tokens if the agent reads commit output). Set `AGENT_LESSONS_QUIET=0` to print the 32-line checklist (about 2.2–2.4 KB on Windows Git Bash, roughly 600 tokens if the agent reads commit output). This README and `docs/` are not loaded automatically.

Evidence base. Most guidelines 01–19 are illustrated by failure-mode entries in `docs/01`; later guidelines (20–32) are mechanism-derived, their evidence is the argument, counterexample and self-tests in `docs/02`, `tests/` and `selfcheck` rather than a separate incident entry in `docs/01`.

## Prerequisites

Prerequisites: Python 3.8+ to run the installer, and `git` only for the L2 commit hook. The installer does not use the network.

Explicitly not depended on (this column matters more than the one above):

- **Not dependent on any particular vendor or model**, these observations come from
  long-term collaboration, and they still apply if you change model or change agent;
- **No API key, no paid service, no network access**;
- **Not dependent on skill packages such as superpowers** (a third-party skill pack for AI coding agents; not required here), the mechanisms here are plain
  text plus a git hook, usable by any agent that can read a file at the project root (plain
  API calls have a corresponding layer too, see the capability matrix in `docs/03`);
- **You are not required to hand your workflow over to it**, uninstalling is one command,
  and the original text is restored exactly (`selfcheck` includes idempotence and restore
  cases).

## Feedback

Problems, counterexamples, and "this criterion of yours does not hold in my setting" are all
welcome:

- **Bug / cannot install**: use [a new issue](../../issues/new?template=bug_report.yml),
  and please paste the output of `python -X utf8 install/core.py report` (it contains only structure and
  hashes: version, OS, which layers are installed, the target's path and whether it is writable,
  the block's length and hash).
 Do not paste the contents of your configuration file, it may contain other people's
  private content.
- **Adding or changing a guideline**: use [a guideline proposal](../../issues/new?template=guideline_proposal.yml).
  A guideline must carry a criterion line (`判据：` in Chinese files, `Criterion:` in English files; one executable, falsifiable sentence), a guideline
  without one is marked not-actionable by `selfcheck`.
- **Pre-publication self-check**: `python tools/leak_scan.py`, it scans the working tree +
  the entire commit history + commit messages, three media.
  "The working tree is clean" ≠ "the repository is clean".

### For contributors and maintainers

- **Tests**: run them directly, `python -X utf8 tests/test_precommit_hook.py` and `python -X utf8 tests/test_installer_roundtrip.py`. `pytest tests/` collects no tests here (the files are plain `main()` scripts) and exits 5.
- **Changing a guideline**: edit `guidelines/NN-*.md` **and** `guidelines/en/NN-*.md` (each carries the criterion line, `判据：` or `Criterion:`); if you add or renumber one, update the hand-kept list in `hooks/pre-commit`; then `python -X utf8 install/core.py sync --agent generic --target . --apply` (re-derives `AGENTS.md`) and `python -X utf8 install/core.py selfcheck`.
- **Releasing**: bump `VERSION` in `install/core.py` (single source), add the `CHANGELOG.md` entry, update the `vX.Y.Z` string in every README language segment, run `selfcheck`, then `git tag -a vX.Y.Z` and publish a GitHub Release whose notes follow `releases/v1.3.7.txt` / `releases/v1.5.4.txt`.
- **Before publishing**: `python -X utf8 tools/leak_scan.py` (working tree + full history + commit messages) and `python -X utf8 tools/check_lang_backticks.py`.

---

## Limitations

- **No control group, no fixed task set, no repeated measurement**, so no cross-model comparison
  can be made from this.
- **Only failures are recorded**; successful collaboration from the same period is not, so the
  record has a selection bias.
- **A single user's single setting**; generality is unverified.
- **Some failures are strongly tied to the agent framework** (context compaction, subagent
  collaboration) and are not purely model behavior.

### Before you install

- **The installer will change your agent configuration files** (`~/.claude/CLAUDE.md`,
  `AGENTS.md` and the like). It defaults to dry-run (nothing is written without `--apply`),
  it is idempotent, and it is exactly uninstallable (`selfcheck` includes restore cases),
  but it does change your files, review the diff first, back up yourself, and use at your
  own risk (the `AS IS` clause of `LICENSE` applies).
- This repository is one user's personal record of observations. It is not official material
  from any vendor, and it does not represent any vendor's position.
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

`python -X utf8 install/core.py uninstall --agent <agent> --scope project --target <project> --apply` removes a project-level block and the hook (pass the same `--scope` / `--target` you installed with); for the default user-level block, `uninstall --agent <agent> --apply` is enough. Your own text is restored byte for byte (LF, CRLF and no-trailing-newline files are covered by `tests/test_installer_roundtrip.py`). Omit `--apply` for a dry run.
</details>

<details>
<summary><b>The hook blocked my commit, what now?</b></summary>

Fix the line, or put `agent-lessons:allow` on that line, or use `git commit --no-verify`, or set `AGENT_LESSONS_STRICT=0` to make it warn only. The inline `agent-lessons:allow` marker is honoured for the home-path check only, never for credential-shaped strings; The checklist is off by default (`AGENT_LESSONS_QUIET=0` shows it); blocks and errors always print. The hook blocks only what is detectable (credentials, absolute home paths, >5 MB blobs, unmatched markers); the remaining rules are printed as a checklist.
</details>

<details>
<summary><b>Why doesn't the hook check all 32 rules?</b></summary>

Most engineering guidelines are not machine-checkable ("are your assertions two-sided?" cannot be detected from a diff). A hook that pretended to check them would be a gate that always passes, worse than no gate, because it buys attention (see `hooks/pre-commit`, lines 9–14).
</details>

<details>
<summary><b>Does it actually work? Is there a controlled evaluation?</b></summary>

No controlled benchmark or control group exists; the repository is a case series, and `docs/01` says so. Mechanically, the L2 hook is feed-target tested (`tests/test_precommit_hook.py`), the installer round-trip is byte-exact (`tests/test_installer_roundtrip.py`), and `selfcheck` covers structure, drift and version/tag/CHANGELOG. Whether an agent complies more often after reading the L1 block is host- and model-dependent and is not established here. An exploratory check on one host (2027-01-01; 3 scripted tasks × 2 arms × 2 repetitions, the configured default model, isolated config) passed 11/12 runs: both arms passed the two scripted code tasks 2/2, and the repository-cleanliness task passed 1/2 without the block versus 2/2 with the full English block, an n=1 signal, not a measure of effect. The same check confirmed the token cost (see "Cost" above).
</details>

<details>
<summary><b>Git says it cannot spawn .git/hooks/pre-commit, what now?</b></summary>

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
  version = {1.8.1},
  url     = {https://github.com/ON9z/hoh-lun-ong-gow},
  note    = {32 engineering guidelines, an installer, and a commit hook; a case series, not a benchmark}
}
```

Machine-readable metadata is in [`CITATION.cff`](CITATION.cff).

---

## License

See [`LICENSE`](LICENSE).

---
