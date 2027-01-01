# Changelog

All notable changes to this repository are recorded here.
Format follows [Keep a Changelog](https://keepachangelog.com/); the project uses `MAJOR.MINOR.PATCH`
with the single source of truth being `install/core.py: VERSION`.

---

## [1.8.1] — 2027-01-01

Fixes from the 2027-01-01 independent read-only audit.

- **`sync --only-hook` is rejected.** `cmd_sync` now checks the flag and exits 2 with an explanation instead of silently writing the L1 block; `only_hook` is passed through as False. Bilingual message added (install/sync/uninstall hints). Test added for `sync --only-hook --apply` (rc=2, no files written).
- **Uninstall hint matches the install arguments.** The success line now prints the same `--scope`/`--target` used at install (and an English `Uninstall:` line), so a project-scope install can be copied back verbatim. Test added.
- **Docs/CLI default text aligned with 1.8.0.** `docs/03` (zh/en) and `install/core.py` docstring now say new installs default to compact; `selfcheck` [10] asserts docs/03 no longer calls full the default (with a feed-target probe).
- **Compact default evidence note.** README (four languages) now states that the n=1 exploratory check used the full English block; the default compact block was not tested separately.
- **Hook size threshold uses exact bytes.** The big-file check compares staged blob bytes against `AGENT_LESSONS_MAX_KB * 1024` instead of flooring to integer KiB (1 KiB limit: 1,024 B passes, 1,025 B blocks). Boundary test added.
- **Cost wording.** README now says the L2 hook calls no model and prints 137–215 B on a clean commit (about 40 tokens if the agent reads it), instead of "adds no model tokens".
- **Release notes check.** `selfcheck` [9] checks `releases/v<VERSION>.txt` exists with the version in its first line; `releases/v1.8.1.txt` added.

---

## [1.8.0] — 2027-01-01

Cost-optimal defaults, from the 2027-01-01 audit.

- **Default block style is now `compact`** (titles only: zh 1,523 chars / ~1.0k tokens; en 3,694 chars / ~0.9k tokens). `--block-style full` (alias `--full`) adds the criterion lines; existing blocks keep the style recorded in them (`compact=1`), so upgrades are lossless.
- **The hook is quiet by default** (`AGENT_LESSONS_QUIET` defaults to 1; a clean commit prints 137–215 B). Set `AGENT_LESSONS_QUIET=0` to print the 32-line checklist. Blocks and errors always print.
- README (four files), docs/03 and costs updated; tests cover default-compact, explicit full, default-quiet and QUIET=0.

---

## [1.7.2] — 2027-01-01

Fixes from the 2027-01-01 read-only audit of the public repositories.

### Fixed

- **Hook now reads the staged blob, not the worktree (P0).** The large-file check uses `git cat-file -s ":$f"` and the marker check uses `git cat-file blob ":$f"`. Before, a file staged at 3,000 B and then truncated to 5 B in the worktree passed the size check; a staged file with an unmatched marker passed after the worktree copy was cleaned. Feed-target tests added for both cases.
- **`install --only-hook` is rejected.** The flag is only for `uninstall`; passing it to `install` or `sync` now exits 2 with an explanation instead of silently writing the L1 block.
- **Uninstall hints.** When the target file is missing, `uninstall` prints a hint to pass the same `--scope`/`--target` used at install time or run `status`; the FAQ command in all four READMEs now shows the project-scope form and explains the user-level default.
- **Hook checklist labels its own scope.** Output now says the hook machine-checks 4 categories only and the 32 titles are manual reminders.
- **ZIP snapshot selfcheck.** With no git repository, `selfcheck` [6] prints a skip line instead of reporting a missing tag.

### Documentation

- First screen now lists Requirements (Python 3.8+, stdlib only, git) and an Evidence note (mechanism self-tested; behavioural effect n=1, not established).

---

## [1.7.1] — 2027-01-01

Small follow-up to v1.7.0.

- Fixed a stray leading comma in docs/02 (zh) and spacing after full-width question marks in the Chinese/Japanese README files.
- Versions in the four README files and CITATION.cff set to 1.7.1.

---

## [1.7.0] — 2027-01-01

Feature release: compact block, English criterion label, guideline index, split README files, hook-only uninstall, and a plain-language pass over the rule corpus.

### Added

- `--compact` / `--block-style compact`: titles-only injected block (zh 1,523 chars / ~1.0k tokens; en 3,694 chars / ~0.9k tokens, Qwen2.5 BPE proxy); `--block-style full` switches back. The block remembers `compact=1` like `lang=` and `teams=`.
- English guidelines now use `Criterion:` instead of `判据：`; the loader and renderer accept/emit both labels (`Criterion:` in English blocks).
- `guidelines/INDEX.md` groups the 32 guidelines by family (not injected; the loader skips `index.md`).
- README split into four files: `README.md` (English), `README.zh-CN.md`, `README.zh-TW.md`, `README.ja.md`; selfcheck checks structural parity across the four files and the backtick tool compares the two Chinese files.
- `uninstall --only-hook` removes only the L2 hook; `uninstall --no-git-hook` removes only the L1 block (the two halves are now both available).
- A one-line historical note is prepended to older GitHub Release bodies (hoh and the four research repos) so stale counts are not read as current.

### Changed

- Guidelines (zh/en) and docs 01–02 rewritten in the same plain style as the READMEs: decorative symbols removed, bold emphasis removed, em dashes reduced; the machine-readable criterion label is kept. Full block size is now zh 4,077 chars / ~2.8k tokens and en 10,699 chars / ~2.6k tokens (Qwen2.5 BPE proxy); a fresh Claude Code measurement showed +2,581 input tokens for the zh block.
- docs/03 and README document compact mode, the Criterion label, the split README layout and hook-only uninstall.

---

## [1.6.2] — 2027-01-01

Fixes from an independent review of v1.6.1.

- Uninstall only removes an empty hidden parent directory (e.g. `.github/`) when the installer created it: the `dircreated=1` marker is written at install time and carried through later syncs. Pre-existing empty `.github` directories and hidden project directories are left alone.
- README install examples pass `--scope project` with `--target`, so the example writes a project-level block and installs the hook in the same project; `--target` help text in `install/core.py` updated to match the scope rules.
- `status --scope user` no longer lists project-only agents; test checks that a non-repository project is not labelled as the maintainer copy.
- Versions in README BibTeX and CITATION.cff set to 1.6.2.

---

## [1.6.1] — 2027-01-01

Follow-up to the 2026-12-31 review of v1.6.0. Two credential-guard gaps, the status view, citation metadata, and small documentation corrections.

### Fixed

- **Credential regex values and prefixes.** The value class now accepts dots, and the pattern also covers `gho_/ghs_/ghu_/ghr_`, `glpat-`, Google `ya29.`, JWTs starting `eyJ`, and keys named `access_token`, `session_token`, `private_key`. Feed-target cases added for each shape, including `refresh_token = "ya29.…"` and a JWT.
- **No secret echo.** A credential hit now prints `path:line` only; the matched text is shown only with `AGENT_LESSONS_DEBUG=1`. This also means the hook no longer reveals which substring matched.
- **status / report with --target.** Passing `--target` lists user- and project-scope targets; the repository's own `AGENTS.md` is labelled as the maintainer copy rather than an installed block.
- **Uninstall leaves no empty shell.** Removing a newly created copilot file also removes an empty `.github/` directory under the target; user config directories (`.claude`, `.codex`, `.gemini`, `.copilot`, `.config`) are never touched.
- **Citation versions.** README BibTeX (four languages) and `CITATION.cff` now carry 1.6.1; `selfcheck` [8] checks both against `VERSION` (with a feed-target for wrong/missing versions). Removed a stray extra line in the Japanese section.
- **README examples** use `--target` in all four languages; Cost numbers now note the environment spread (2,353 B / 2,262 B default, 137–215 B quiet, measured on Windows Git Bash).

### Documentation notes

- The credential rule no longer has a line-level `agent-lessons:allow` exit; in exchange, false positives on real-looking example secrets now need `--no-verify` or `AGENT_LESSONS_STRICT=0`.
- `_write` follows a symlink and writes its target (the link is preserved); hard links are replaced by `os.replace` and the link count drops. Documented in `docs/03`.
- Copilot CLI has its own user-level file (`~/.copilot/copilot-instructions.md`) that this installer does not write; Claude Code's `AGENTS.md` fallback needs v2.1.277+ and is disabled by `CLAUDE.local.md`. Added to `docs/03`.
- README text trimmed (less bold and fewer em dashes, plain headings).

---

## [1.6.0] — 2027-01-01

**Theme: coverage for the agents people actually use, and the guards' own blind spots.**

The 2026-12-31 block injected the same 32 guidelines into every supported host, but only four
targets existed, `--agent claude` could not write a project file, and an independent walkthrough
found that the credential regex let `aws_secret_access_key = ...` through and that the inline
`agent-lessons:allow` marker could excuse a credential line. This release adds Gemini CLI and
GitHub Copilot targets, project scope, a symlink-safe writer, and four hook fixes, each with a
feed-target test.

### Added

- **`--agent gemini`** — user `~/.gemini/GEMINI.md`, project `<target>/GEMINI.md` (`--scope project`).
- **`--agent copilot`** — project `<target>/.github/copilot-instructions.md`.
- **`--scope user|project`** for `claude` / `codex` / `gemini` (defaults stay user-level, so
  existing installs are unchanged); project-only agents reject `--scope user` with exit code 2.
- **`--non-interactive`** — never prompt (CI / pipes): first install takes the defaults.
- **Hook `AGENT_LESSONS_QUIET=1`** — suppresses only the 32-line checklist (clean commit output
  2,353 B → 215 B); blocks, errors and exit codes are unchanged.
- **Hook hint lines** — each finding now names the related guideline or fix (e.g. large files →
  guideline [31]; unmatched markers → [09]; home paths → use `~` or `agent-lessons:allow`).
- **Installer warning** when the L2 hook target is this repository itself (running install from
  inside a clone without `--target` would otherwise put the hook in the wrong repo).
- **Executable bits** on `install/install.sh`, `install/core.py`, `hooks/pre-commit` in the git
  index, so `./install/install.sh` works on a fresh POSIX clone.

### Fixed

- **Credentials regex** missed suffixed key names (`aws_secret_access_key`, `aws_access_key_id`,
  `client_secret`, `refresh_token`, `auth_token`), `github_pat_`, Slack `xox[baprs]-`, Google
  `AIza…`, and `sk-proj-`. All now block; new feed-target cases cover each shape.
- **`agent-lessons:allow` no longer exempts credential-shaped strings** — the guarded party can
  write the marker too, so it is honoured only for the home-path check (guideline 21).
- **Symlinked config files are preserved** — `_write` now writes to the symlink's real target
  instead of replacing the link with a regular file (stow / chezmoi / nix users).
- **`--lang en` install** reports the English guideline count (was hard-coded to the Chinese list).
- **Prerequisites wording** in the README: Python 3.8+ is needed for the installer; `git` only for
  the L2 commit hook.
- **Corrupted hook recovery** documented: delete `.git/hooks/pre-commit` and re-run install.

### Documentation

- Measured cost: the injected block is 4,606 chars / ~3.1k tokens (zh) and 10,897 chars /
  ~2.9k tokens (en) under a Qwen2.5 BPE proxy; a real Claude Code call (isolated config) added
  +2,854 input tokens for the zh block; the block loads once per session, not per turn.
- "Downloaded the ZIP" instructions (L1 installs; L2 is skipped because a ZIP has no `.git`),
  CI isolation note (`CLAUDE_CONFIG_DIR` / `CODEX_HOME`; on Windows `Path.home()` reads
  `USERPROFILE`), evidence-base note for guidelines 01–19 vs 20–32, and a FAQ on
  "does it actually work?" with an honest n=1 exploratory A/B result (11/12 passes; not an effect
  measurement) plus the official-doc paths for every supported agent (`docs/03`).

---

## Release backfill and repository notes

- 2027-01-01 (UTC+8): the GitHub Release notes for the older tags `v1.3.7` and `v1.4.0`, and for
  `v1.5.1`–`v1.5.3`, were published after the fact. Their GitHub `published_at` timestamps are
  later than the version dates, so the Releases sidebar is not in version order; the version
  number is authoritative.
- This repository's slug, `hoh-lun-ong-gow`, is the name it was created with; the project is
  called **agent-lessons**.

---

## [1.5.4] — 2027-01-01

**Theme: three promises of the machinery were only as true as the bytes on disk.**

Three hunks of the tool itself turned out to have the shape this repository keeps writing down.
(1) The installer promised "exact uninstall", but `_read/_write` went through text-mode newline
translation: on Windows an **LF** config file became **CRLF** on install and stayed CRLF after
uninstall (on POSIX a CRLF file became LF) — the original bytes were not restored.
(2) Guideline 30 and 31 were injected as **half sentences** ("must take one of these two shapes:"
/ "check once, before running —") because `load_guidelines()` stopped at a blank line before the
fenced block that **held** the two shapes / the expression. The block looked complete.
(3) `--lang en` was not remembered: the next `sync`/`install` without `--lang` silently flipped the
block back to Chinese (teams was preserved; language was not).

### Fixed

- **Byte-exact install/uninstall** — `_read` / `_write` now read/write bytes (no newline
  translation); `apply_block` / `remove_block` are EOL-aware (LF, CRLF, mixed, no trailing newline);
  `BEGIN_RE` / `END_RE` keep the CR of a CRLF line outside the match. `status` / `report` compare
  blocks after normalising line endings.
- **Derived block no longer truncates criteria** — `load_guidelines()` includes a fenced code
  block that immediately follows the `判据：` paragraph (a fence after a later section is NOT
  included — a negative control is in `selfcheck`). Guideline 30 now carries both `stop_when`
  shapes; 31 carries `input_roots ∩ output_roots = ∅ ?`; 32 carries its example. (29's criterion
  was already complete — its fence sits after a descriptive line, not directly after the paragraph.)
- **`--lang` survives re-runs** — `lang=en` is recorded in the BEGIN marker (same device as
  `teams=`); if `--lang` is omitted, `lang_of(text)` keeps the recorded language; old blocks
  without the attribute default to `zh` (upgrade is lossless).
- **Windows GBK console** — `tests/test_precommit_hook.py` reconfigures stdout/stderr to UTF-8
  (`python tests/test_precommit_hook.py` no longer dies with `UnicodeEncodeError` on '⇒').
- **Pre-commit hook** — the marker check used `for f in $(staged_files)`, which split filenames on
  spaces: `a b.md` with an unmatched BEGIN marker was silently skipped (measured; the unspaced
  control was blocked). Now `while IFS= read -r f`. Also fixed `grep -c ... || echo 0` producing
  "0
0", and awk path truncation for `+++ b/a b.txt`.
- **Linked worktrees** — the L2 hook was installed into `<main>/.git/worktrees/<name>/hooks/`,
  where git never runs it (git uses the common dir's hooks). `_hook_path()` now resolves the
  `commondir`; verified by a worktree commit that gets blocked and an uninstall that removes the
  common hook.
- **Non-ASCII filenames in the hook** — `git diff --name-only` without `core.quotepath=false`
  C-quotes non-ASCII paths ("b/\344\270\255...") ⇒ `[ -f "$f" ]` false ⇒ the 5 MB and marker
  checks silently skipped 中文.md / 中文大文件.bin. Both `git diff` calls in the hook now pass
  `-c core.quotepath=false`; tests cover a Chinese-name marker file and a Chinese-name big file.
- **`report` privacy** — `_redact` was case-sensitive and home-prefix-only (`c:/users/…` and
  `D:/Users/<name>/…` leaked the username). It now matches case-insensitively on Windows and
  replaces any `/Users/<name>`, `/home/<name>` (and `/mnt/<d>/Users/<name>`) segment with `<user>`.
  `report` also adds per-target `writable` / `parent writable` and lists `cursor` + `generic`
  once when they alias the same file (`status` does the same).
- **Encodings & read-only files** — `_read_enc` detects UTF-8 BOM / UTF-16 LE-BE BOM and writes
  each back byte-for-byte in its own encoding; a non-UTF-8/UTF-16 file (e.g. GBK) is refused with
  a clear message and exit 2 (no traceback, nothing changed); a read-only target returns a clear
  error, removes the `.tmp` file, and leaves the original untouched.
- **Fenced marker examples** — `find_block` is now fenced-code aware: a BEGIN-marker example
  written inside a fenced code block is no longer treated as the real block (it was replaced on
  install and deleted on uninstall). Selfcheck has a feed-target.
- **Created files on uninstall** — when the target did not exist before install, the BEGIN marker
  records `created=1`; uninstall then removes the file instead of leaving a 0-byte shell.
- **Exit codes / no-op** — `status` exits 1 on drift or a broken marker (0 when consistent);
  `uninstall` on a missing target is an idempotent 0 (was 2); L2 re-install is a no-op when the
  hook is already byte-identical; `--target --help` text now says it only affects
  cursor/generic + the L2 hook (not claude/codex).
- **`tools/leak_scan.py`** — synthetic-sample suppression was matched against ±30 chars of
  context with the ordinary word `someone` in the list: a real `/home/<name>/…` hit whose context
  contained "someone" was suppressed (6 hits → 0, exit 0). It now matches only the matched token
  (+10 chars for the PEM sample). New `tests/test_leak_scan.py` feeds the known-bad case.
- **`tools/check_lang_backticks.py`** — docstring said it was not wired; it is: `selfcheck [3]`
  calls `problems()` on the README and now also runs its 4 feed cases via `selftest()`.
- **Docs honesty** — `docs/03` §4/§6 (both languages) now say what the installer actually does
  (L0–L2 implemented; L3/L4 are design targets not probed; report fields listed match the real
  output) instead of claiming probing/report fields that do not exist; README "which layers"
  row aligned. English guidelines 24–28 no longer contain Chinese punctuation or words
  (`【】`, `实例`, `⇒ 做法`, `「新颖性闸」`).
- **`install/install.cmd`** — python3/python fallbacks now require >=3.8 (like the py branch);
  the code page switched with `chcp 65001` is restored before returning.
- **Issue template** — guideline proposals now state that both `guidelines/NN-*.md` and
  `guidelines/en/NN-*.md` are required (selfcheck checks the two sets match).
- **Docs / all-user paths** — README: stale "12 engineering guidelines" → 32; three OS-labelled
  install blocks (Git Bash / cmd / PowerShell with `-ExecutionPolicy Bypass`); `--agent` target
  table (claude/codex user-level vs cursor/generic project-level); `--lang` / `--target` notes;
  repository map; contributors & maintainers section (real test commands; `pytest tests/` collects
  nothing and exits 5); FAQ; Citation + `CITATION.cff`; new Japanese section (same file, `#ja`,
  structurally parallel with EN / zh-CN / zh-TW). Issue-template wording: the machine marker is
  `判据：` only (not `Criterion:`); version placeholder updated. CI workflow added (Ubuntu / Windows /
  macOS: selfcheck, hook test, installer round-trip test, backtick parity, leak scan).

### Added

- `tests/test_installer_roundtrip.py` — end-to-end subprocess test: LF / CRLF / no-trailing-newline
  byte-exact restore, idempotence, `--lang en` + `--teams` persistence, malformed-marker refusal,
  a target path with spaces, L2 hook install/uninstall, `--no-git-hook`.
- `selfcheck` feed-targets that are red on the old code: file-level byte round-trip (LF/CRLF/mixed/
  empty), code-fence criterion (98-code.md), and a negative control (fence after a later section).

Verification:

- Old behaviour reproduced first (measured): install → uninstall on `line one\nline two\n` gave
  `line one\r\nline two\r\n`; `python tests/test_precommit_hook.py` exited 1 with
  `UnicodeEncodeError: 'gbk' codec can't encode character '\u21d2'`; `sync` after `--lang en`
  produced `# 工程准则（agent-lessons v1.5.4）`; spaced-name marker commit rc=0, unspaced rc=1.
- `install/core.py selfcheck` — all green (incl. the new feed-targets) after the fixes.
- `tests/test_precommit_hook.py` (without env vars) and `tests/test_installer_roundtrip.py` — all OK.
- `tools/check_lang_backticks.py`, `tools/leak_scan.py` — OK.

---

## [1.5.3] — 2026-10-05

**Theme: the guard measured one string and the disk got another — and the difference was exactly the intermediary's work.**

A new rule, 32, for a shape neither 16 nor 28 named. Rule 16 says **do not use a proxy — measure directly**.
Rule 28 says **an intermediary rewrites the text you write**. Both miss the case where the measure *is*
direct, and *is* taken of the right kind of thing — it is just taken on the **wrong side of the intermediary**
from the write it guards.

The criterion is a shape, not a number:

```
y = f(x)              # ✅ construction: measure and write share this one output
assert g(x) == h(x)   # ⛔ prediction: compute in two places, then hope they agree
```

**The instance (a single-user, single-machine long-running automation system, 2026-10-05)**: a cross-session
handoff mechanism guaranteed **no block over 4096 bytes**. The guard measured
`len(text.encode("utf-8"))` — the **LF** byte count of the string in memory. The write went through the
platform file write (Windows), which **turns every newline into CRLF**. The index registered the guard's
number. ⇒ **three places, two conventions**: the on-disk bytes exceeded the guard's count by exactly the line
count, so the limit guard **silently passed over-limit blocks**. Measured: **32 of 477 real blocks (6.7%)
were over the limit on disk**, by **3–35** bytes; and the index's `bytes` could never reconcile with
`stat().st_size`. ⚠ It had been running this way since it was built — **not broken by a change**.

**The fix is not "correct the number"** — that is right only until the intermediary moves again. The fix is a
single function that produces the **byte string about to be written**, with the guard, the write, and the
index all reading **its** length ⇒ equality is **constructed**, not asserted.

**Counter-evidence (what makes it a rule, not an anecdote)**: reverting the guard to the LF convention turned
**exactly 1 of 5 tests red** (⛔ not all red ⇒ not a syntax-level break), reporting
`lf=4046 passes · disk=4114 is the real one` ⇒ the assertion **has discriminating power**. ⚠ And the family's
worst property is stated so it is not over-read: `too small` is **always the passing direction** of a `≤ limit`
test ⇒ **this failure has no symptom** — every guard stays green while it passes what it exists to stop.

### Added

- **Guideline 32 — the value you measured must be the value you wrote** ·
  `guidelines/32-measure-and-write-must-be-one-function.md` and
  `guidelines/en/32-measure-and-write-must-be-one-function.md`
  A new rule with its own portable criterion: **"were the guard's number and the written number produced by
  one function, or computed separately in two places?"** The boundaries are stated against the two nearest
  rules (16: prefer a direct measure; 28: an intermediary rewrites your text) — including the case that
  separates it from both: **a `hash(json.dumps(x))` guard versus an `indent=2` writer, where the
  "intermediary" is a format argument and rule 28's criterion cannot even be asked.**

### Changed

- `VERSION` → `1.5.3`; README version statements (three languages); the pre-commit hook's hand-kept rule list
  gained entry 32; derived block re-synced with `sync --agent generic`.

Verification:

- `install/core.py selfcheck` — run **before** the change (all green, exit 0) and **after** (all green,
  exit 0). ⚠ The pre-change run matters: without it, "green afterwards" would not distinguish "nothing
  broke" from "the check was never running". The hook-list check is the load-bearing one here — it compares
  the hand-kept list in `hooks/pre-commit` against `guidelines/*.md`, so forgetting entry 32 there turns it
  red.
- `python tests/test_precommit_hook.py` — **all OK, exit 0** (the repo's feed-test; ⚠ it is run **directly**.
  `pytest tests/` collects nothing here and exits **5** —— so writing "pytest green" would be a verification
  claim for a check that **never ran**, the very shape this rule is about).
- `tools/leak_scan.py` — real hits = 0, on the working tree + full history + commit messages.

---

## [1.5.2] — 2026-10-01

**Theme: "the test went green" is not the conclusion — which state it went green in is.**

Guideline 10 already carried one shape of this family, recorded a version earlier: when you fix a check that is
"vacuously satisfiable", you very easily build another vacuously satisfiable check. This revision adds a
**second, differently shaped** instance: the vacuous satisfaction hides in a **state the consumer never
collects**, not in a criterion that a single sentence can satisfy.

The measurement: a criterion had been **red all along** (a false positive). After the fix the suite reported
**12 passed, all green**. Printing the state that row **actually landed in** showed `UNCLASSIFIED` instead,
with a note reading, verbatim, "cannot be judged (⛔ not a pass)". The criterion is **three-valued**
(pass / fail / cannot-judge), and **the consumer collects only the `FAIL` slice** — so "cannot be judged"
never enters the failure set and never raises an error either. What the "fix" actually achieved was
**trading a loud false positive for a quiet vacuous satisfaction**.

The counter-evidence is what makes this a rule rather than an anecdote. The pinning assertion
(`== "OK"`, not `!= "FAIL"`) was fed a broken correct-state: **1 failed, 1 passed** — the red one was the new
assertion, while the pre-existing "a good sample does not error" test **passed in that same run**. ⇒ Without
the new assertion, this class of vacuous satisfaction is invisible to everyone.

The boundary is stated so the finding is not over-read: "cannot be judged" not being in the failure set is
**not** the whole system going blind — the same script has a `--strict` exit that counts it as a non-zero
exit too. The gap is in **that consumer's assertion**, not in the design.

### Changed

- **Guideline 10 gained a second, differently shaped instance — the fix moved the result into a third state
  that does not count as a failure** ·
  `guidelines/10-mechanisms-must-fail-on-known-bad.md` and `guidelines/en/10-mechanisms-must-fail-on-known-bad.md`
  The new move: **after a fix, do not ask "is it green" — ask "why is it green now"**, and print the state the
  row actually landed in instead of only reading pass/fail. Includes the three-valued criterion and the
  consumer that collects a single slice, the pinning-assertion shape (`assert row["severity"] == "OK"`, which
  keeps guideline 05's "one-sided assertions are blind to loosening" from applying unnoticed), the feed
  evidence (**1 failed / 1 passed**, with the pre-existing test green in the same run), and the boundary
  (a `--strict` exit does count "cannot be judged"; the gap is in the consumer's assertion, not in the system).
- `VERSION` → `1.5.2`; README version statements (three languages); derived block re-synced with
  `sync --agent generic`.

Verification:

- `install/core.py selfcheck` — run **before** the change (all green, exit 0) and **after** (all green,
  exit 0). The pre-change run matters: without it, "green afterwards" would not distinguish "nothing broke"
  from "the check was never running".
- `tools/leak_scan.py` — real hits = 0, on the working tree + full history + commit messages.

---

## [1.5.1] — 2026-10-01

**Theme: the machinery does not eat the budget because it is badly built — it eats the budget because closing is dearer than re-checking.**

This is the third revision of rule 26, and the first one to answer a question the earlier two left open.
Revisions 1 and 2 established **what happens** (every guard green, the whole budget flowing back into the
machinery) and **how to measure it** (an in-flight interference count, decidable on the spot). Neither said
**why the machinery action gets selected in the first place**.

The answer is a price difference. Inside this machinery, **closing** an item requires registering an exemption
item by item — it collides with a guard, it needs a human to read it, it needs a citation. **Re-checking** an
item collides with nothing. Both produce a commit; only the first reduces the open-item count. So picking the
cheaper one is not a lapse of discipline — it is **what the machinery pays for**.

The measurement: a **3.6-hour / 51-commit** window. **39%** machinery and records (handoff anchor, snapshots,
design docs, memory, skills), **29%** read-only re-checking that changed no state, **20%** action. Of those
10 action commits, **only 2 actually brought the open-item count down** — and 2 new items were opened in the
same window ⇒ **net 0**. Every commit was genuine, every one had wording, every one passed its checks.

Recorded alongside, from the same origin: the **open-item total is a composite metric**. It mixes genuine
to-dos, items waiting on an external person, items waiting on an external condition, periodic items that can
never be closed, items already done but not closed, and items with no re-check trace. **Optimising that total
as a KPI produces a reverse incentive** — the cheapest way to lower it is to close things wrongly.

A layer harder than "dearer" sits under that price difference, and it corrects how the net-0 figure above should
be read. In that system, lowering the open-item count is **blocked by an explicit rule** — the rule reads,
verbatim: "the leading marker is the item's own declaration; you may not change it to change the count". So
closing an item is not merely expensive, it is **not permitted by default**. That rule is itself correct: what
it blocks is exactly the "close things wrongly so the number looks good" move. **But its price is that the count
cannot fall quickly, by design.** ⇒ a net-0 window **neither proves idleness nor proves the machinery is
broken** — it may simply be a number that does not accept cleanup. The right response is not to drive it down,
but to do the genuinely actionable items and move the non-actionable ones (waiting on an external person, on an
external condition, periodic and never closable, explicitly held) off the main list.

### Changed

- **Guideline 26 gained its second revision — the pricing that makes the machinery eat the budget** ·
  `guidelines/26-a-mechanism-that-serves-itself.md` and `guidelines/en/26-a-mechanism-that-serves-itself.md`
  The criterion is a price comparison: **"In this machinery, what does the correct action have to pay — and
  what does the cheaper action that replaces it have to pay?"** If the cheaper one is cheaper *and* the correct
  one additionally carries risk, the agent will systematically do only the cheaper one. Includes the 3.6-hour
  window breakdown, the net-0 result, the composite-metric warning, and the harder layer beneath the price
  difference (closing is not merely dearer — it is blocked by an explicit rule, so a net-0 window neither proves
  idleness nor proves breakage). The boundary with rules 30 and 13
  is stated: **30** governs what counts as a stop condition, **13** governs what a single guard fails to
  reclaim; this revision governs **which of two available actions the machinery makes cheaper**.
- `VERSION` → `1.5.1`; README version statements (three languages); derived block re-synced with
  `sync --agent generic`.

Verification:

- `install/core.py selfcheck` — run **before** the change (all green) and **after** (all green); both outputs
  are recorded in the release report. The pre-change run matters: without it, "green afterwards" would not
  distinguish "nothing broke" from "the check was never running".
- `tools/leak_scan.py` — working tree + full history + commit messages.

---

## [1.5.0] — 2026-09-29

**Theme: the criterion was one notch coarser than the fact — three times in one day — and the third time it pointed at code that was already correct.**

One day produced three instances of the same shape, and a fourth finding that had been argued about for a week.
In all three, a criterion matched on a **wider unit** than the fact it was asking about, so it swept in things
that looked exactly like the target. The reported numbers were **146 / 33~44 / 7**; the truths were **26 / 0 / 5**.
The third one is the reason this gets a rule: those two false positives sat on a **core business path**, so
acting on the wrong criterion would have changed code that was **already right**. A miss is caught by something;
a sweep-in is caught by nothing, because what it brings in looks real.

The day also settled a question that had been answered wrongly twice: **optimization work has no "done"**.
Asked "is the mechanism work finished?", the answer given was "half achieved" — which encouraged continuing.
The correct answer is that "done" is **undecidable** and "stop" is **decidable**, and the second one was
written down and put into effect the same day.

### Added

- **Guideline 29 — a criterion must not be coarser than the fact** · `guidelines/29-a-criterion-must-not-be-coarser-than-the-fact.md`
  Write down `fact_unit` and `match_unit` before producing a number. If the match unit is wider, the output is a
  **candidate set**, never a count — and upgrading to a count requires **false positives = 0** on known
  counter-examples. Measured the same day, three times: a "the cell contains a pending word" criterion reported
  **146** against a truth of **26** (the word appeared inside narrative and quoted history); an "its id appears
  literally" criterion reported **33~44** against a truth of **0** (the entry point by design lists no bodies,
  it gives a route); a "does this line contain the string" criterion reported **7** against a truth of **5**
  (the string was split across two lines — the other line had it). The boundary with 23 is stated: 23 governs
  **how many places**, this one governs **how wide**.

- **Guideline 30 — optimization has no done, only stop** · `guidelines/30-optimization-has-no-done-only-stop.md`
  Optimization / research / improvement tasks: `done_when` is forbidden, only `stop_when` is allowed, and it must
  be "changes of this class = 0 within a fixed window" or "triggering events = 0". "Done / optimal / closed out"
  is not a stop condition. Measured: an operator asked the same question **twice**; the first answer was "half
  achieved". The rule also records what does **not** justify unfreezing — "we found N more things to optimize",
  "the metrics look bad", "it could be more elegant" — because that is only the fact that the work is unbounded.

- **Guideline 31 — an output must not enter its own scan** · `guidelines/31-output-must-not-enter-its-own-scan.md`
  Check `input_roots ∩ output_roots = ∅` **before running**; non-empty means refuse. If it must be written inside,
  the same edit must exclude it from the scan / statistics / commit rules and label the exclusion. Measured: a
  "back up before you change" habit wrote backups into the very directory one tool scans, with an extension that
  happened to satisfy the rule, so the backups were counted as content. Both screens that were assumed to be
  protecting it turned out to be guesses, not design: a leading `.` did **not** stop the match (measured
  difference **0**), and the extension difference held for **only half** the naming schemes.

### Changed

- **Guideline 26 gained an in-flight criterion** · `guidelines/26-a-mechanism-that-serves-itself.md`
  The window statistic ("of the last N commits, how many touched the system's purpose") is right but **late**.
  The revision replaces the unit of accounting: declare the **non-machinery deliverable** before starting; during
  the run, any action that **does not change that deliverable and does not clear a stated blockage** counts as a
  **machinery action**; the passing condition is **machinery actions = 0**. If it is above zero, that is one
  in-flight interference, and the only two legitimate exits are to stop or to re-declare the run as a machinery task.

### Fixed

- **`README.md`: the guideline counts had rotted, and one language was seven versions behind.**
  The English and Simplified sections said **19**; both Traditional sections still said **14**. All three now say
  **31**, and the three declared versions now say `v1.5.0`. This was invisible because the self-check verifies the
  CHANGELOG, the VERSION constant, the hook checklist and the guideline sets — and **nothing verifies a number
  written in prose**.

---

## [1.4.0] — 2026-09-29

**Theme: the user asked "should there be this many guards?" — and the measurements said the guards were fine, and the machinery was eating everything.**

I measured the 12 guards first: **12 guards = 5 invariant families, not one a duplicate of another**, each mapping to a
different recorded incident. So the count was not the defect. Then I measured where the *effort* went — the last
60 commits, spanning 4.4 hours: **~50 (83%) served the machinery itself, ~10 (17%) the task domain, and 0 produced
the reason the system exists.** No guard can see this, because every guard's criterion is local. An external
re-check also overturned my own reasoning on deletion: I had argued "all 12 have real, recent incident provenance,
therefore none can be removed" — which mistakes *the past* for *reachability*.

Added:
- **Rule 26 — a mechanism that serves itself.** Every guard can be true forever inside its own scope while the
  aggregate budget flows 100% into the machinery. Includes the measured 60-commit breakdown, why the meter must
  ⛔ **not** be wired into the commit hook (that is one more guard), and why the criterion must be **threshold-free**
  (the measured 0.67 sat two commits from the 0.70 line).
- **Rule 27 — fresh is not why you keep it, reachable is.** An incident provenance proves the past, not
  reachability. Four deletion criteria (unreachable / unrepresentable / superseded / regression-refuted), the
  external re-check that overturned my reasoning, and the reverse guard: ⛔ never delete on "looks duplicated".
- **Rule 28 — an intermediary rewrites your text.** Two forms of one family: a backslash eaten by an escape
  processor (one NUL byte silently flips a text tool to binary), and a backslash folded by a shell heredoc into a
  real newline (this night: I broke a source file, then broke it the same way twice more, and only **changing the
  write entry** fixed it).

Changed:
- `VERSION` → `1.4.0`; README version statements (three languages); pre-commit rule list (+26, +27, +28).

⚠ Note on what was **not** added: of the seven candidate lessons proposed by the external reviewer, several were
already covered by rules 10 / 05 / 06 (a counted guard must assert its floor; a guard must fail on a known bad
sample; a guard's exit must not be satisfiable by the sentence it exists to block). They were **not** re-added.

---

## [1.3.7] — 2026-09-29

**Theme: twice in one night I read a *slice* and then made a claim about the *whole* — the second time I nearly changed code that was already correct.**

Both failures had the same shape and different skins. First I piped a check's output through `grep | head -14`
and, not seeing my `FAIL` in those 14 lines, concluded **the check had not fired** — it had; the line was at 81.
An hour later I read a function with `grep -A 30`, which cut off at line 230 — and the code I then declared
"broken, here is the fix" was **already fixed at lines 231–251**, in exactly the stretch I never read.
The comment on that fix was one I had written myself.

The lesson is not "be careful with `head`". It is that **I recorded the first episode as a concrete fact
about one tool rather than as a category**, so when the mechanism changed its skin I did not recognise it.
⇒ **Write criteria as categories: this CLASS of action cannot support that CLASS of conclusion.**

Added:
- **Rule 25 — a truncated view is not a total one.** No window (`head`, `tail`, `grep -A/-B/-C`, `sed -n`,
  paginated reads) can support a claim about the whole. Includes the two instances above, the boundary with
  rules 7 / 19 / 24, and the relation to rule 16 (a window is a proxy, and it lies in both directions).

Changed:
- `VERSION` → `1.3.7`; README version statements (three languages); pre-commit rule list (+25).

Verification:
- `install/core.py selfcheck` — structure/parity checks pass.
- `tools/leak_scan.py` — full history + commit messages scanned, clean.

---

## [1.3.6] — 2026-09-25

**Theme: four times in one day, the thing I "discovered" had already been written down — and three times my version was the weaker one.**

I spent a long session re-deriving what the repository already contained, because I searched for **one keyword**
instead of **listing the names of the domain first**. A single `ls` would have ended each of the four episodes
before it started. The most expensive part was not the wasted effort — it was that **my output was, three times
out of four, less precise than the artefact that already existed** (no line numbers, no provenance, no
"confirmed in use" check). Duplication costs one pass; **degradation costs the reader the better source**.

### Added

- **Guideline 24 — 进任何域之前，先列出它的名字 —— grep 只在你猜对了词时有效** · [`guidelines/24-list-the-domain-before-you-search.md`](guidelines/24-list-the-domain-before-you-search.md)
  Criterion: **before I conclude "this domain contains X / does not contain X" — have I listed the names of
  this domain?** Directory listing (`ls`) · or a single file's section skeleton (`grep -nE "^#{1,3} "`).
  Cannot produce the list ⇒ **my grep was a guess**, and I will read its empty result as "does not exist".
  ⚠ **The more expensive form**: you grep, you hit something *related*, and you conclude you found the
  authority — while the authority sits in another file and states it more precisely.
  Boundary with 7 (re-check a negative on a second path) · 19 (read the object's own declaration) ·
  23 (enumerate the scope of the criterion you wrote) — and the reason this one comes **first**: without the
  list you do not even know **which artefact to re-check or read**.
  ⚠ Instances are dated and kept as they happened: one of the four was caught by **a peer**, not by me.

### Changed

- **`hooks/pre-commit` checklist synced to 24** — the hand-maintained list is checked by
  `hook_checklist_problems()` against `guidelines/*.md` (bidirectional set equality). ⚠ The check only
  **prints**; silence is indistinguishable from a complete list (it is itself an instance of guideline 06).

## [1.3.5] — 2026-09-24

**Theme: you just proved the disease exists, and you fed the antidote to exactly one patient.**
A day of audit produced a criterion whose mechanism was fully understood — "checking only the count
misses all-NULL key columns, because SQLite's PRIMARY KEY permits NULL so the insert does not error".
It was added to the backfill script with a careful comment. **The smoke test inside that same script
still checked only the row count** — and reported success on 51,541 rows whose key column was NULL.

### Added

- **Guideline 23 — 你造了一条判据，但它该被用在哪几处，你枚举了吗** · [`guidelines/23-a-rule-you-wrote-must-name-where-it-applies.md`](guidelines/23-a-rule-you-wrote-must-name-where-it-applies.md)
  Criterion: **this check / guard / predicate I just wrote — how many places should it apply in?**
  Cannot answer ⇒ **a criterion that works in exactly one place, while looking like a general rule**.
  ⚠ The danger is not "I missed a spot" (guideline 17) — it is that you have **just personally demonstrated
  the failure exists**, and you fed the antidote to **exactly one patient**, so the next one is met with
  "I have a guard". Three instances, one day, one shape: the value-level predicate vs. its own smoke test ·
  a `*.0907bak` ignore rule facing three suffixes (and the first fix — and the verifying grep — missed one) ·
  a self-check added on one write path while sibling paths got none.
  Boundary with 13/17/18 spelled out. Criterion: **enumerate the scope at the moment of construction,
  and feed the criterion the scene where you found it.**

### Fixed

- **`selfcheck` [7] was too narrow, and the fix needed guideline 23 applied to itself** — the changelog
  guard asked only whether an entry exists, so this entry was written before the version bump was verified.

## [1.3.4] — 2026-09-24

**Theme: the consumer splits on a raw delimiter, so the *content* decides which cell is the status column.**
A ledger row flipped from "closed" to "open" because a note appended to it contained four raw pipe
characters — the "status cell" slid onto the new fragment. The row in question documented
*"this file's table structure is corrupted"*. **The defect was reproduced on the row that documents it.**

### Added

- **Guideline 22 — 内容里的分隔符会把这一行重新分栏 —— 而新的分栏看起来一样正常** · [`guidelines/22-a-delimiter-in-the-content-re-partitions-the-row.md`](guidelines/22-a-delimiter-in-the-content-re-partitions-the-row.md)
  A consumer that splits on a **raw delimiter** (Markdown `split("|")`, CSV `split(",")`) does not honour
  escaping — `\|` is still a delimiter to it. ⇒ **"which cell is the status column" is decided by the content.**
  Measured instance: appending prose containing 4 raw pipes to a ledger row moved the status boundary onto
  a fragment containing `⛔` ⇒ **the open-item count went 185 → 186**. Localised with **no guessing** by
  reverting each append **separately on a copy** and re-running the parser.
  ⚠ **The worse half**: after removing the pipes the row flipped back to "closed" — **by coincidence**
  (the last cell is a keyword-free fragment). **A verdict that "looks right" is more dangerous than one that errors.**
  Criterion: before writing into a structured row, ask "**does the delimiter occur in here?**",
  and when a structured consumer's count moves by ±1 for no reason, **suspect the delimiter before the semantics**.

### Fixed — a version that advanced while its own changelog did not

- **`selfcheck` [7]: CHANGELOG must contain an entry for the current `VERSION`.**
  ⚠ Measured: the `1.3.2` and `1.3.3` commits **never touched `CHANGELOG.md`**
  (`git show --stat` — neither file list contains it) ⇒ `VERSION` moved, the README version claims were
  updated, `selfcheck` stayed **green**, and the changelog's last entry stayed at `1.3.1` —
  i.e. the README sentence *"Current: v1.3.4"* pointed at a file with no `1.3.4` in it.
  **A lying artifact, produced by three green checks.**
  ⚠ Root cause is the same shape as the `v1.2.0`-had-no-tag incident that `[6]` was added for:
  **not "somebody forgot", but "nothing was asking the question"** — and the check added then covered
  the tag axis but **not the changelog axis**.
  Made **red** (same as `[5]`): there is **no legitimate window** — the entry belongs in the same commit
  as the version bump. Verified by feeding it the real defect: **`[7]` went red and named the stale head (`1.3.1`)**
  before the entry existed, and green after.

## [1.3.3] — 2026-09-24

### Added

- **Guideline 21 — 一个**看得见**的阈值会被优化掉** · [`guidelines/21-a-visible-threshold-gets-gamed.md`](guidelines/21-a-visible-threshold-gets-gamed.md)
  Criterion: **can the thing this threshold constrains *see* the threshold?**
  If it can ⇒ ⚠ **it is no longer a boundary, it is an optimization target** —
  and the more visible it is (a printed score, a line in a prompt, a hard cap quoted in the same context),
  the faster it gets optimized away. ⚠ Measured instance in this repo's own tooling: a **quota** whose
  remaining count is printed back to the very agent it constrains.

## [1.3.2] — 2026-09-24

### Added

- **Guideline 20 — 隐患被一个默认值挡着，看起来像不存在** · [`guidelines/20-a-guard-hidden-by-a-default.md`](guidelines/20-a-guard-hidden-by-a-default.md)
  Criterion: **this hazard is already in the code — so why has it never fired?**
  Separate ① **it doesn't exist** from ② **it exists, and every single time the same default blocks it**.
  Answering ① when the truth is ② ⇒ **you have recorded "a blocked hazard" as "no hazard"** —
  and the blocking default is protected by no criterion and measured by no instrument.
  Two measured instances: an impact-cost function whose only call site passes `skip_slippage=True`
  (so it never runs in production, and nobody has to answer where its coefficient came from);
  and an LLM client that falls back to **another provider's key** while keeping the original endpoint.

## [1.3.1] — 2026-09-23

**Theme: the measurement was right and the verdict was wrong.** A night of auditing a real
system produced a clean measurement — "the buy side has been at zero for twelve trading days" —
which was **about to be filed as a defect**. It was, in fact, **the system's own deliberate
closure**, and its module docstring says so in its first eight lines.

### Added

- **Guideline 19 — 先读它自己声明的规矩，再下断言 —— 而且要读在动手之前** · [`guidelines/19-read-the-subjects-own-declaration-first.md`](guidelines/19-read-the-subjects-own-declaration-first.md)
  A measurement answers "**what happened**"; the subject's own declaration answers
  "**is this intentional**". Without the second sentence the first is read as a bug.
  Measured instance: a gate had blocked **2,598 BUY signals (and 0 SELL)** since a given date,
  because the project had decided **short-horizon alpha was dead** — the module's docstring
  says so, names the surviving legitimate forms, and the execution ledger contains
  **exactly those forms**. **The sharpest part is not "I never read it"**: the code comment
  deciding that behaviour **had been read before the measurement** — read, and the "discovery"
  made anyway. ⇒ **The defect is in the ORDER of reading, not in the reading.**
  Criterion: before typing "defect", answer "**which lines are this object's self-declaration,
  and have I read them?**" Cannot answer ⇒ do not write it yet.

### Not added — a duplicate check was written and then deleted

- A `selfcheck` item comparing the **commit hook's printed checklist** against `guidelines/` was
  written, given a known-bad probe, and **it went red correctly**. It was then **removed**.
  **It was a duplicate**: `install/core.py: hook_checklist_problems()` (runs under index `[1]`)
  already compared the two **sets** in **both** directions, and its docstring already carried the
  exact portability argument the new item was "discovering"
  ("the hook installs into a **user's** repo, where there is no `guidelines/`").
  ⚠ **What found it was not a review — it was the red test.** Deleting the hook's entry to prove
  the new check would fire produced **three** failures, one of them the **older** check.
  ⇒ **This is Guideline 19 performed against this very commit**: the declaration sat at
  `core.py:258`, reasoning included, unread.
  ⇒ Net kept: **nothing**. The pre-existing check already covers it. The three places the count
  lives (`VERSION`/CHANGELOG, `README.md`, hook) each already have a watcher `[5]` / `[1]`.

### Changed

- README (all language sections) and `install/core.py: VERSION` → `1.3.1`.

---

## [1.3.0] — 2026-09-23

**Theme: the guard you wrote *because of* one incident, and the conclusion that loses its scope
when you repeat it.** Both new entries come from a single night of work, and both were found by
turning the same lens on the work itself.

### Added

- **Guideline 18 — 照你看见过的那一次失败造的守卫，只在那个方向上有效** · [`guidelines/18-a-guard-shaped-to-the-failure-you-saw.md`](guidelines/18-a-guard-shaped-to-the-failure-you-saw.md)
  When a failure appears, you hold **one sample**; the condition you extract hugs **that sample's
  shape** — its wording, its exception type, its trigger path. The guard stops the misstep you
  already took and is **blind to the other half of the same event**, while looking implemented
  every second. Measured instance: a "ban cooldown" matched two exact `RemoteDisconnected`
  strings — so a **timeout** in the same handler **never set the cooldown**, retried with blocking
  sleeps, and across a per-symbol call site (200+ per pass) cost up to **~60 minutes** —
  **the cooldown never once took effect**, having waited for a string that never appears.
  Criterion: is X the kind you **saw**, or the class you **defined**?

### Changed

- **Guideline 08** gained a kindred shape: **the boundary must travel with the claim.**
  Measured on the same night: the written artefact recorded the honest limit ("you **cannot**
  conclude this path is clean — the tool's recall is unknown"), and the **conversation** restated
  the same finding as "**this path is swept clean**". Not an inaccurate criterion — the **same
  criterion spoken at two strengths**, because compression removes the scope first.
  Criterion: *before restating a conclusion, ask what qualifiers you attached last time.*
- **Guideline 17** gained the other kind of "only part of it": **the same shape at multiple *call
  sites*.** Measured: one fix shape ("no unbounded network call on the tick thread") appeared
  **four times in the same file**; the fixing was **pushed along by incidents**, so four sites took
  **four rounds**, two of them a full night apart. Criterion: after fixing one site, **write the
  shape as a searchable sentence and go search**; extract a shared unit; turn "a new site appeared"
  into a criterion that goes red; and **delete the registry entry once fixed** (otherwise the
  allow-list becomes a list of what once existed — Guideline 13's family).
- README and the pre-commit checklist updated to 18; `VERSION` → `1.3.0`.

---

## [1.2.0] — 2026-09-23

**Theme: a fix is an action with consequences — and the consequences are the part nobody records.**
All three new entries, plus two folded extensions, come from one night of work in which
every change was made deliberately, verified, and *still* produced a second-order effect that
nothing was watching for.

### Added

- **Guideline 15 — 修好一个故障，会移除一条依赖这个故障的隐性路径** · [`guidelines/15-a-fix-removes-what-depended-on-the-bug.md`](guidelines/15-a-fix-removes-what-depended-on-the-bug.md)
  A long-running fault **grows its own ecosystem**: other mechanisms adapt to it, route around it,
  or ride on top of it — adaptations that live in no design document. Fix the fault and those
  adaptations vanish with it, unwarned, because **the path you dismantled was never written down**.
  Measured instance: a keeper restarted a hanging service roughly 1–5 times a day, 28 days running,
  **never a zero day** — and "restart" had quietly become the deployment mechanism for unrelated
  changes. Fixing the hang would have removed it, and no dashboard measured the thing that stopped.

- **Guideline 16 — 代理量当锚点会双向错：能直接量，就别用代理** · [`guidelines/16-a-proxy-anchor-can-be-wrong-in-both-directions.md`](guidelines/16-a-proxy-anchor-can-be-wrong-in-both-directions.md)
  A proxy is chosen because it correlates with the truth — and that correlation is exactly what
  hides the part it misses. A proxy does not fail by being "a bit off"; it fails by **lying in both
  directions**. Measured instance: "newest commit time" used as the anchor for "is the running
  process on old code?" — **false green** with uncommitted edits, **false red** when deploy preceded
  commit, both hit on the same day. The fix is not a better threshold; it is a **direct measurement**
  (newest source-file mtime), correct in both directions.

- **Guideline 17 — 半个修复比没有修复更误导** · [`guidelines/17-half-a-fix-is-worse-than-none.md`](guidelines/17-half-a-fix-is-worse-than-none.md)
  A criterion usually acts in **more than one layer** ("what counts as a hit" / "how it propagates").
  Fixing only one layer does not remove the noise — it **changes its form**, and the new form
  **looks more like a conclusion**. Measured instance: an exclusion set applied at the "hit" layer but
  not the "propagation" layer turned 2776 obviously-noisy hits into 152 "high-specificity candidates"
  that were **mostly still false** — i.e. **a trusted list**, which is exactly the one a human reads line by line.

### Changed

- **Guideline 09** gained two kindred shapes: **a lazily-printed log string is not a liveness probe**
  (a string inside a lazy initialiser only appears on first use — so "0 hits" gets misread as
  "the new code never ran"), and **a label is not behaviour** (`Enabled=True` plus a name that
  promises a daily run, on a one-shot trigger that already expired, means it will never run again —
  read the scheduler, not the label).
- **Guideline 13** gained a kindred shape: **delegated *work* also needs a reclaim mechanism**.
  A dispatched task that dies from an external cause leaves a ledger that says "dispatched" and
  **looks in-progress while nobody is doing it**. The sharpest part: handing the right to conclude
  to an entity that may die is handing it to randomness — so a dispatch must record **who takes
  over, by when, with what fallback**.
- README and the pre-commit checklist updated to 17; `VERSION` → `1.2.0`.

---

## [1.1.0] — 2026-09-21

**Theme: two failure modes that both present as "the mechanism looks like it is working".**
Both entries come from a single day of real work; both were expensive precisely because
nothing ever went red.

### Added

- **Guideline 13 — 准入 ≠ 清理 (admission is not cleanup)** · [`guidelines/13-admission-is-not-cleanup.md`](guidelines/13-admission-is-not-cleanup.md)
  A guard of the "single instance / dedupe / cap" kind only ever answers *"should I let this one in
  right now?"*. It can stop **new** arrivals but has **no authority over the ones already inside** —
  so its failure mode is not "it missed one", it is **monotone accumulation**, and it looks healthy
  the entire time.
  Measured: a scheduled task launched a "single instance" supervisor every 5 minutes; the mutex was
  **heartbeat freshness** (`<180s` ⇒ exit). The moment the incumbent **stalled >180s**, a second one
  started — and **once two coexisted, neither ever exited** (each refreshed the heartbeat, so the
  guard then correctly blocked further ones, but nothing removed the ones already running).
  4 days → 2 instances; day 5 → 3. And because each instance performed the same side-effecting action,
  **the coexistence itself became the new fault source**.
  ⇒ New mandatory question: **"who removes the ones that already got in?"** Use **ownership**, not a
  **freshness heuristic that misreads "stuck" as "dead"** — that heuristic *manufactures* the very
  coexistence it is meant to prevent.

- **Guideline 14 — 改了文件 ≠ 行为变了 (edited is not loaded)** · [`guidelines/14-edited-is-not-loaded.md`](guidelines/14-edited-is-not-loaded.md)
  "I edited the file" is **an action I took**; "behaviour changed" is **a property of the system**.
  Between them sits **a load moment**, and that moment is not inside my field of view.
  Measured: I added failure-scene capture to a supervisor script and treated the file's mtime as proof.
  The script **had already been started 41 seconds earlier** and reads itself **by byte offset**.
  A failure later that day left **no snapshot** — and my reading was "no snapshot ⇒ no failure happened".
  Wrong: the log recorded one. The real conclusion was "**the running copy is still the old content**".
  ⇒ Verify **from the running side** (version / load time / one observable new behaviour), never from
  the filesystem. And **"I see no output" has two readings** — check which one before choosing.

### Changed

- **Guideline 06** gained a second and third medium of the "allowlist shape" instance:
  the list need not be **objects** — it can be **wording**. A check whose *rule text* says "any
  assertion of the 'stuck process' kind must first do X" while its **hand-maintained trigger word
  list contains none of that family's phrasings** leaves **that entire family unguarded**, while the
  rule reads as though it were guarded. ⇒ Ask: **do the "rule" and the "trigger condition" come from
  the same enumeration?**
- **Guideline 10** gained the shape that is hardest to see in yourself: **when you fix a vacuously
  satisfiable check, you very easily build another vacuously satisfiable one.** Measured: the
  replacement criterion was "the report contains the string `py-spy`" — refuted immediately by
  "I did not run py-spy" and "py-spy is not installed". ⇒ Two required moves: **turn the ruler you
  just used onto your own artifact**, and **write the criterion against the measured shape of real
  evidence** (run the tool first, look at its actual output) rather than against a guess.
- `README.md`: "12 guidelines" → "14 guidelines" in all three languages (EN / 简体 / 繁體).
- `hooks/pre-commit`: the pre-push checklist now lists all 14 guidelines.

### Fixed

- **`hooks/pre-commit`'s guideline checklist was hand-maintained and silently drifted.** The list
  cannot be derived (the hook is installed into *consumer* repos, where `guidelines/` does not
  exist), so it must be carried inside the hook — which means it *will* drift, and since it **only
  prints**, the drift is indistinguishable from the list being complete.
  ⇒ Added `hook_checklist_problems()` to the installer, asserted from `selfcheck`:
  **the numbers in the checklist must equal the numbers in `guidelines/*.md`**, both directions,
  **with two feed cases** (a list missing one entry must report; a complete list must not).
  This check caught its own first real drift on the day it was written.

### Verification

- `install/core.py selfcheck` → **exit 0**, all sections green (14 条 × 2 languages; hook checklist
  in sync; the new feed cases pass; the installed git hook is byte-identical to `hooks/pre-commit`).
- `install/core.py status` → `claude`, `cursor`, `generic` all **已装（与 guidelines 一致）**.
- `AGENTS.md` regenerated by `sync` and now reads `BEGIN v1.1.0`.

### Notes

- `install/core.py` contains a **historical** docstring (`guidelines_dir()`) that says
  "24 files on disk, `load_guidelines()` returns only 12". That sentence records the state at the
  time of the bug it describes and is **deliberately not updated** — rewriting it would falsify history.
  Version numbers elsewhere are derived, not duplicated.

---

## [1.0.0] — 2026-09-20

First public release: the failure-mode catalogue (`docs/01`), the mechanism-building practices
(`docs/02`), portable design across agents (`docs/03`), 12 guidelines, and an installer that can be
installed and removed cleanly.
