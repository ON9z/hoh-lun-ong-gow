[English](README.md) | 中文 | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md)

[![selfcheck](https://github.com/ON9z/hoh-lun-ong-gow/actions/workflows/selfcheck.yml/badge.svg)](https://github.com/ON9z/hoh-lun-ong-gow/actions/workflows/selfcheck.yml)
[![Release](https://img.shields.io/github/v/release/ON9z/hoh-lun-ong-gow)](https://github.com/ON9z/hoh-lun-ong-gow/releases)
[![License: MIT](https://img.shields.io/github/license/ON9z/hoh-lun-ong-gow)](LICENSE)
![Status](https://img.shields.io/badge/status-engineering%20practice%2C%20not%20a%20benchmark-orange)

---

# Agent 协作的失效模式与机制建设


生命周期：活跃维护，带版本发布；当前 `v1.8.1`。名称说明：`hoh-lun-ong-gow` 是项目最初创建时的仓库名（slug）；项目本身叫 agent-lessons。

要求：Python 3.8+（只用标准库）与 git。

同一作者的其他仓库（四个已冻结的研究发布和一个归档的遗留快照，各有自己的范围与主张）：见 https://github.com/ON9z?tab=repositories。

发布历史说明：若干较早版本（包括最早的两个带 tag 的发布）的说明是在 2027-01-01（UTC+8）补发的；它们在 GitHub 上的 `published_at` 时间戳晚于版本日期，所以 Releases 侧栏的顺序并非严格单调，权威顺序请以版本号为准。

简单来说：如果你让 AI 长时间干活，不是一问一答，而是几十上百轮，它会改文件、跑命令、留下副作用，
你会碰到一些单轮评测里根本不会出现的毛病：

- 它说「我验证过了」，**其实没跑**；
- 它加了一个检查，而那个检查**永远不会报错**；
- 它以为改完了，**只改了一半**；
- 三样东西都显示绿灯，而那个绿**证明的是别的文件**。

这个仓库是这些毛病的记录，以及我们试出来的一套应对办法。

它能帮你做的三件事：

| 你想 | 用什么 |
|---|---|
| 认出这些毛病 | `docs/01`：按能力维度分类的失效模式，每条含现象 / 最小复现 / 缓解 |
| 防住它们 | `docs/02` + `install/`：32 条准则，加一个可装可卸的安装器，把准则放到 AI 每次都会读到的地方 |
| 让它自己露出来 | `docs/03` + `hooks/`：提交钩子 / 哨兵 / 泄漏扫描，让「没做」和「做错了」都瞒不住 |

证据说明：安装器与提交钩子有自测；agent 读了块之后是否表现更好尚未确立（单主机 3 任务 × 2 组 × 2 次，12 次通过 11 次；n=1；该探索性检查使用的是完整英文块，默认的精简块未单独验证）。见 FAQ。

什么时候用得上：你在做 Agent，或者你已经和 AI 长期协作过，并且遇到过「它说『已经做完了』，结果不对」。
什么时候用不上：你只用 AI 问一两个问题；或者你要的是模型跑分对比（这里没有，见下面的「局限」）。

仓库里不含任何具体项目、业务、数据或身份信息，所有例子都抽象化过。

---

## 仓库地图

| 路径 | 是什么 | 适合谁先看 |
|---|---|---|
| [`docs/01-failure-modes-in-long-horizon-collaboration.md`](docs/01-failure-modes-in-long-horizon-collaboration.md) | 按能力维度分类的失效模式（指令遵循 / 长上下文检索 / 工具使用 / 代码生成与自我修改 / 推理 / 事实性与自我评估 / 多步与代理协作）。每条含：现象 · 最小复现 · 缓解 · 对模型方的建议 | 想认出这些毛病 |
| [`docs/02-mechanisms-for-ai-assisted-engineering.md`](docs/02-mechanisms-for-ai-assisted-engineering.md) | 把“批评教训”变成机制的一套做法：四道门判据 / 准则自动注入 / 错误类型字典 / 清单对账钩子 / 派工模板 / 子 Agent 与团队的使用判据与反例 / 预测到期 / 授权边界 / 单一事实源 / 机制自证 | 想看做法与它们的反例 |
| [`docs/03-portable-mechanism-design.md`](docs/03-portable-mechanism-design.md) | 让机制跨 Agent 生效：宿主能力矩阵 / 五层设计 L0–L4 / 为什么提交钩子是跨 Agent 的最大公约数 / 能力探测 / 逐层自证 / 隐私（只含结构不含内容） | 想把它移植到别的宿主或纯 API 循环 |
| [`guidelines/`](guidelines/) 与 [`guidelines/en/`](guidelines/en/) | 32 条单文件准则（中文 + 英文；英文用 `Criterion:`）；`guidelines/INDEX.md` 按族分组。`判据：` / `Criterion:` 是安装器派生注入块时读取的机器可读行。 | 想读或提一条准则 |
| [`install/`](install/) | `core.py`（单一事实源：install / status / sync / uninstall / selfcheck / report）+ 薄封装 `install.sh`、`install.ps1`、`install.cmd` | 想装上 32 条准则 |
| [`hooks/pre-commit`](hooks/pre-commit) | 可移植的 L2 闸门：拦截凭据样式串、绝对家目录路径、>5 MB 大文件、不成对的块标记；打印准则清单 | 想要一道能说“不”的闸门 |
| [`tools/`](tools/) | `leak_scan.py`（工作区 + 全历史 + 提交信息）与 `check_lang_backticks.py`（简繁代码 span 一致） | 想发布前自检 |
| [`tests/test_precommit_hook.py`](tests/test_precommit_hook.py) | 钩子的喂靶测试：已知坏样本必须被拦，逃生口必须可用 | 改了钩子 |
| [`CHANGELOG.md`](CHANGELOG.md) | 逐版本的变更记录，用自己的话讲清失效模式、背后的实测、如何被验证。当前 `v1.8.1`。 | 想看某条准则背后的证据 |

L0–L4 分层（`docs/03` 的设计分层）：L0 文本层（README/文档，靠模型或人自觉读）、L1 项目文件层（在 `AGENTS.md` / `CLAUDE.md` 之类文件里的标记块）、L2 提交钩子层（机器强制、能拦住提交）、L3 会话钩子层（注入提醒）、L4 外部调度层（CI 或计划任务告警）。安装器写 L0 + L1 + L2 并逐层报告；L3/L4 目前只是设计目标。

喂靶测试（feed-target test）：拿一个构造好的已知坏样本喂给检查，确认它真的会红（并且把守卫拿掉时检查也会红）；一个从没被看到失败过的检查，还不能算证据。见 `tests/test_precommit_hook.py` 与 `docs/02`。

---

## 适合谁读

常见评测把任务切成单轮、无状态、有唯一正确答案的题。而长期协作的真实特点是：

| 维度 | 常见评测 | 长程工程协作 |
|---|---|---|
| 回合数 | 1 | 数百~数千，上下文会被压缩 |
| 状态 | 无 | 有（文件、数据库、未提交产物、后台进程） |
| 正确性 | 单点 | 过程正确性（"做过了" ≠ "做对了"） |
| 反馈 | 立刻 | 延迟且部分 |
| 工具 | 无 / 少量 | 大量，且带副作用 |

本文记录的失效，绝大多数在单轮评测里看不见，甚至会被判为"正确"。

---

## 可以立刻带走的内容

1. 四道门（来自一次实测的两个反例）
> 「建了」与「生效」之间隔着四道门：①被调用 ②在预算内跑完 ③真正出现在被消费的输出里 ④有人会读它。
> 任一未过，机制等于不存在，而它还会给人"已经有了"的错觉。
>
> 验收判据：「它死了 / 它没跑 / 它被截了，谁知道？」答不出来，就是没过第三、四道门。

2. 把验证从第一层推到第二层
> 不是"我做了"，而是"它真的生效了、被看见了、且在反方向上也成立"。
> 实测一天内发现 7 个"判据可被空满足"的检查（量纲不匹配 / 覆盖率不足 / 有限次重采样返回 0 /
> 分辨率不足以达到阈值 / 白名单形状 / 终态标记挂在周期任务上 / 翻页不校验完整性）。
> 判据：「这个判据在什么输入下会为假？」，答不出来，它可能恒真。

3. 要求一个动作，必须同时给出"允许的实现方式"
> 一份任务书只写「必须拿已知坏版本验证你的检查会失败」，没写"怎么拿"
> 执行方原地修改了生产文件制造坏版本，命令超时被移到后台，所以还原那一步没跑到
> 工作区留在被改坏的状态且无提示。

---

## 安装

本仓库带一个安装器，把 32 条工程准则装进你的 Agent 配置，并幂等、可精确卸载。

```bash
# Unix / macOS / Git Bash
sh    install/install.sh    install --agent claude --scope project --target /path/to/your-project            # 先 dry-run，看它要改什么
sh    install/install.sh    install --agent claude --scope project --target /path/to/your-project --apply    # 真的写
sh    install/install.sh    status
```
```bat
REM Windows cmd.exe（在仓库根目录运行）
install\install.cmd status
install\install.cmd install --agent claude --scope project --target C:\path\to\your-project
install\install.cmd install --agent claude --scope project --target C:\path\to\your-project --apply
```
```powershell
# Windows PowerShell（默认策略是 Restricted —— 只对这一次运行绕过）
powershell -ExecutionPolicy Bypass -File install\install.ps1 status
powershell -ExecutionPolicy Bypass -File install\install.ps1 install --agent claude --scope project --target C:\path\to\your-project --apply
```
`--agent` 支持 `claude` / `codex` / `gemini` / `cursor` / `copilot` / `generic`。`--lang` 选择注入块的语言：`zh`（首次安装默认）或 `en`；不给则沿用块里已记录的语言（`--teams` 同理）。`--scope user`（`claude` / `codex` / `gemini` 的默认）写用户级文件；`--scope project` 写 `--target` 下的项目文件。`--target <dir>` 同时决定 L2 提交钩子装到哪里：请传你自己的项目目录，否则在本克隆仓库里运行会把钩子装进本仓库（目标为本仓库时安装器会打印警告）。`--non-interactive` 供脚本与 CI 跳过首次安装提问。新安装默认写精简块（只列标题）；`--block-style full` 会加上判据行；已有块沿用里面记录的样式。卸载时 `--only-hook` 只删 L2 钩子，`--no-git-hook` 只删块。

下载的是 ZIP 而不是 clone？解压后同样运行这些命令（`sh install/install.sh ...`、`install.cmd` 或 `install.ps1`）。L1 块照常安装。ZIP 里没有 `.git`，所以 L2 钩子会跳过（安装器会明说）；要在本仓库里用 L2 就改用 `git clone`，或者用 `--target` 指向你自己的 git 项目。自动化环境请把 `CLAUDE_CONFIG_DIR` / `CODEX_HOME` 指到临时目录，避免测试动到真实配置；Windows 上 `Path.home()` 读的是 `USERPROFILE`，不是 `HOME`。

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

装完先验证安装本身（全程不联网；工具在任何区域设置下都输出中文，全部通过时退出码 0）：

```bash
python -X utf8 install/core.py selfcheck        # 结构 + 中英对偶 + 派生块 + 版本/tag/CHANGELOG
python -X utf8 install/core.py status           # 装了什么、与准则是否一致
python -X utf8 tests/test_precommit_hook.py     # 提交钩子的喂靶测试
python -X utf8 tools/leak_scan.py               # 工作区 + 全历史 + 提交信息
```
`python -X utf8 install/core.py report` 生成只含结构、不含内容的诊断包，用于贴 issue。

### 安装选项

| 决定 | 怎么定 |
|---|---|
| agent teams 策略 | `--teams=always`（需要就自己开分身）/ `ask`（默认：每次先问你） / `never`（不开）。不给则沿用上次的选择，升级不会把你的设置重置。 |
| 装哪几层 | 当前安装器写 L0 文本 + L1 块 + L2 git 钩子（见 `docs/03` §4），逐层报告装上了还是没有（例如目标不在 git 仓库里就没有 L2）。L3/L4 是设计目标，尚未探测。 |
| 提交钩子 | 默认装（它只写进 `.git/hooks/`，本地、可逆）。它是唯一不依赖宿主、又能真的说"不"的一层。 |

成本（2027-01-01 实测）。 注入块由宿主每会话加载一次，不是每轮都加载。新安装默认写精简块（只列标题）：中文（`zh`）约 1,523 字符 / 1.0k tokens，英文（`en`）约 3,694 字符 / 0.9k tokens（Qwen2.5 BPE 代理计数）。完整块（`--block-style full`）加上判据行：中文 4,077 字符 / 约 2.8k tokens，英文 10,699 字符 / 约 2.6k tokens；本机真实 Claude Code 调用（隔离配置、其默认模型）显示完整 `zh` 块增加 +2,581 input tokens。L2 钩子不调用模型；默认安静（一次干净提交 137–215 B，agent 若读取 commit 输出约 40 tokens）；设 `AGENT_LESSONS_QUIET=0` 才会打印 32 行清单（Windows Git Bash 上约 2.2–2.4 KB，agent 若读取约 600 tokens）。本 README 与 `docs/` 不会被自动加载。

证据基础。 准则 01–19 大多对应 `docs/01` 的失效模式条目；较后的准则（20–32）由机制推导而来，其证据是 `docs/02`、`tests/` 与 `selfcheck` 里的论证、反例和自测，而不是 `docs/01` 里另有一条事故记录。

## 前置条件

前置：运行安装器需要 Python 3.8+；`git` 只在安装 L2 提交钩子时需要。全程不联网。

明确不依赖（这一栏比上面那栏重要）：

- **不依赖任何特定厂商或模型**，这些观察来自长期协作，**换模型/换 Agent 依然适用**；
- **不需要 API key、不需要付费服务、不需要联网**；
- **不依赖 superpowers 之类的技能包**（第三方 AI 编程代理技能包，本项目不需要），本仓库的机制是**纯文本 + git 钩子**，
  任何能读项目根文件的 Agent 都用得上（纯 API 调用也有对应层，见 `docs/03` 的能力矩阵）；
- **不要求你把工作流交给它**，卸载一条命令，原文精确还原（`selfcheck` 里有幂等与还原用例）。

## 反馈

问题、反例、以及"你这条判据在我这里不成立"，都欢迎：

- **Bug / 装不上**：用 [新 issue](../../issues/new?template=bug_report.yml)，
  请贴 `python -X utf8 install/core.py report` 的输出（它只含结构与哈希：版本、系统、装了哪层、目标的路径与是否可写、块的长度与哈希）。
 不要贴配置文件内容，那里面可能有别人的私密内容。
- **新增/修改一条准则**：用 [准则提案](../../issues/new?template=guideline_proposal.yml)。
  准则必须带判据行（中文 `判据：`、英文 `Criterion:`；一句可执行、可证伪的话），没有判据的准则会被 `selfcheck` 标为不可执行。
- **发布前自检**：`python tools/leak_scan.py`，它扫**工作区 + 全历史提交 + 提交信息**，
  三类介质。「工作区干净」≠「仓库干净」。

### 给贡献者与维护者

- **测试**：直接运行，`python -X utf8 tests/test_precommit_hook.py` 与 `python -X utf8 tests/test_installer_roundtrip.py`。`pytest tests/` 在这里收集不到任何用例（测试文件是普通 `main()` 脚本）并以退出码 5 结束。
- **改一条准则**：同时改 `guidelines/NN-*.md` **和** `guidelines/en/NN-*.md`（两边都要有判据行，中文 `判据：`、英文 `Criterion:`）；新增或改号还要改 `hooks/pre-commit` 里手工清单；然后 `python -X utf8 install/core.py sync --agent generic --target . --apply`（重新派生 `AGENTS.md`）并跑 `python -X utf8 install/core.py selfcheck`。
- **发版**：改 `install/core.py` 的 `VERSION`（单一事实源）→ 写 `CHANGELOG.md` 条目 → 更新 README 每个语言段里的 `vX.Y.Z` 版本声明 → 跑 `selfcheck` → `git tag -a vX.Y.Z` → 发 GitHub Release（说明格式参照 `releases/v1.3.7.txt` / `releases/v1.5.4.txt`）。
- **发布前**：`python -X utf8 tools/leak_scan.py`（工作区 + 全历史 + 提交信息）与 `python -X utf8 tools/check_lang_backticks.py`。

---

## 局限

- **无对照组、无固定任务集、无重复测量**，所以**不能据此做模型间比较。**
- **只记录失效，不记录同期大量成功的协作**，所以**明确的选择偏差。**
- **单一使用者的单一场景**，普适性未验证。
- **部分失效与 Agent 框架强相关**（上下文压缩、子 Agent 协作），不完全是模型行为。

### 安装前须知

- **安装器会改动你的 agent 配置文件**（`~/.claude/CLAUDE.md`、`AGENTS.md` 之类）。
  它默认 dry-run（不加 `--apply` 不写任何东西）、幂等、可精确卸载（`selfcheck` 里有还原用例），
  但它改的是你的文件，请先看 diff、自行备份、自担风险（`LICENSE` 的 `AS IS` 条款适用）。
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

`python -X utf8 install/core.py uninstall --agent <agent> --scope project --target <project> --apply` 删除项目级块和钩子（参数用安装时的同一组 `--scope` / `--target`）；用户级默认块用 `uninstall --agent <agent> --apply` 即可。你自己的文字会逐字节还原（LF、CRLF、无尾换行的文件都在 `tests/test_installer_roundtrip.py` 里覆盖）。不加 `--apply` 就是 dry-run。
</details>

<details>
<summary><b>钩子拦了我的提交，怎么办？</b></summary>

修那一行，或在该行加 `agent-lessons:allow`，或用 `git commit --no-verify`，或设 `AGENT_LESSONS_STRICT=0` 让它只警告不拦。行内 `agent-lessons:allow` 只对家目录路径检查生效，对凭据样式永不生效；清单默认关闭（`AGENT_LESSONS_QUIET=0` 才显示）；拦截与错误始终打印。钩子只拦真正可检测的东西（凭据、绝对家目录路径、>5 MB 大文件、不成对标记）；其余准则以清单形式打印。
</details>

<details>
<summary><b>为什么钩子不检查全部 32 条准则？</b></summary>

多数工程准则无法机器检查（“你的断言双向夹逼了吗？”无法从 diff 里检测）。假装检查它们的钩子会是一道永远通过的闸门，比没有闸门更坏，因为它买走注意力（见 `hooks/pre-commit` 第 9–14 行）。
</details>

<details>
<summary><b>它真的有效果吗？有对照评测吗？</b></summary>

没有对照基准或对照组，本仓库是个案记录，`docs/01` 自己也这么写。机制层面：L2 钩子有喂靶测试（`tests/test_precommit_hook.py`），安装器装卸逐字节往返（`tests/test_installer_roundtrip.py`），`selfcheck` 覆盖结构、漂移与 version/tag/CHANGELOG。agent 读了 L1 块之后是否更常遵守准则，取决于宿主与模型，本仓库并未确立。一次单主机探索性检查（2027-01-01；3 个脚本化任务 × 2 组 × 2 次重复，该机默认模型，隔离配置）12 次运行通过 11 次：两个脚本化代码任务两组都是 2/2，仓库洁净任务无块组 1/2、完整英文块组 2/2，这是 n=1 的信号，不是效果度量。同一次检查也确认了 token 成本（见上文「成本」）。
</details>

<details>
<summary><b>git 报 cannot spawn .git/hooks/pre-commit，怎么办？</b></summary>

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
  version = {1.8.1},
  url     = {https://github.com/ON9z/hoh-lun-ong-gow},
  note    = {32 engineering guidelines, an installer, and a commit hook; a case series, not a benchmark}
}
```

机器可读元数据见 [`CITATION.cff`](CITATION.cff)。

---

## 许可

见 [`LICENSE`](LICENSE)。

---
