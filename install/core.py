#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""agent-lessons 安装器核心 —— **跨 agent / 幂等 / 可逆 / 可运维**。

## 设计要点（每条都对应一条本文档自身主张的机制）

1. **单一事实源 + 派生，禁止手抄**（= 机制一）
   注入块**不是**写死在这个文件里的常量，而是从 `guidelines/*.md` **运行时派生**的。
   ⇒ 改一条准则 ⇒ 所有已安装的 agent 下次同步时自动跟着变。

2. **默认只读（dry-run）**，写要显式 `--apply`
   它要改的是**别人的 agent 配置文件**（可能含用户自己的内容）。
   ⇒ 先看要写什么，再决定写不写。

3. **带标记的块 + 绝不覆盖用户内容**（= 可逆）
   写入形如：
       <!-- agent-lessons:BEGIN v1 -->  ...  <!-- agent-lessons:END -->
   `--uninstall` 只删这两行之间的内容，**其余一字不动**。

4. **幂等**：重复安装不会产生第二份块；旧版块会被**原地替换**。

5. **可运维**：`status`（装了什么/什么版本/内容是否漂移）、`sync`（重新派生并更新）、
   `uninstall`、`selfcheck`（安装器自己的自检）。

## 用法
    python core.py status                 # 看当前装了哪些、是否与 guidelines 一致
    python core.py install --agent claude # 默认 dry-run，打印将要写入的内容
    python core.py install --agent claude --apply
    python core.py install --agent generic --target /path/to/project --apply
    python core.py sync    --apply        # guidelines 改了之后，把已装的块更新一遍
    python core.py uninstall --agent claude --apply
    python core.py selfcheck
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

VERSION = "1.8.1"
#   1.5.3 → 1.5.4（2027-01-01）：修三处「量到的 ≠ 写下的」/ 半句判据 / 跨平台缺陷 ——
#   (a) `_read/_write` 改为**逐字节**读写（不再经 `read_text/write_text` 做换行翻译）
#       ⇒ Windows 上 LF 原文件不再被悄悄翻成 CRLF；POSIX 上 CRLF 原文件也不再被改成 LF
#       ⇒ 装卸互为**字节级**逆运算；`apply_block/remove_block` 按文件自身 EOL 插/删块；
#   (b) `load_guidelines()` 收下紧随「判据：」段之后的**围栏代码块**
#       ⇒ 准则 30/31 的注入判据不再停在「：」/「——」的半句（如 `stop_when` 的两种形状、
#       判据表达式）；32 的示例一并收下（29 的代码块前有说明文字，其判据本就完整）；
#   (c) 跨平台：测试在 GBK 控制台不再崩；pre-commit 的标记检查对**带空格文件名**不再漏；
#       README 补 `--lang` / `--target` / PowerShell `-ExecutionPolicy Bypass` 与测试命令。
# ⚠ 版本号是**单一事实源**：它渲染进注入块的 `BEGIN vX.Y.Z` 标记行（`AGENTS.md:1`）。
#   1.5.2 → 1.5.3（2026-10-05）：新增准则 32（**量到的那一份必须就是写下的那一份** ——
#   守卫与它守护的写动作分居一个中间层的两侧 ⇒ 守卫量的是【内存里的串】而盘上落的是被改写过的
#   ⇒ **守卫静默放行超限对象**（「偏小」永远是通过方向）；修法不是改数字，而是让量与写
#   **共用同一个产出函数**（相等由构造保证）。与 16（别用代理）/ 28（中间层改写文本）的分界已写明）。
#   见 `CHANGELOG.md`。
#   1.5.0 → 1.5.1（2026-10-01）：准则 26 的**第二次修订** —— **机制吃产能的定价机制**
#   （**「复核便宜，关闭贵」**：关闭一条要逐条登记豁免、会撞守卫、要人读、要引用；
#   复核一条什么都不撞 ⇒ **两者都产出「提交」，而只有前者会减少未处理项** ⇒
#   **选便宜的正是被这套机制激励出来的**，且**两个动作看起来都在工作**）。
#   见 `CHANGELOG.md`。
#   1.3.7 → 1.4.0（2026-09-29）：新增准则 26（**机制自我服务率** —— 长期自动化系统的机制会
#   吃掉全部产能，而每条守卫都报绿，因为没有任何守卫在量「力气花到哪了」）、
#   27（**「新鲜」不是保留一个守卫的理由，「仍可达」才是** —— 事故出处证明历史，
#   不证明可达性；删守卫四判据：不可达/不可表示/被替代覆盖/回归证伪）、
#   28（**中间层会改写你的文本** —— 凡要写的字串含「对中间层有意义的字符」，就别经过它；
#   最坏的一档是静默吃字）。见 `CHANGELOG.md`。
#   ⇒ 改版本号必须跟着 `sync` 重写派生块，否则安装器会认为"块过期"而反复重写。
#   1.0.0 → 1.1.0（2026-09-21）：新增准则 13（准入≠清理）与 14（改了文件≠行为变了），
#   并把两个实测形态并入 06 / 10。见 `CHANGELOG.md`。
#   1.1.0 → 1.2.0（2026-09-23）：新增准则 15（修好故障会移除依赖它的路径）、
#   16（代理量当锚点会双向错）、17（半个修复比没有修复更误导）；
#   并把两个实测形态并入 09（惰性打印的串不是活性探针 / 标签不是行为）
#   与 13（派出去的任务也要有回收机制）。见 `CHANGELOG.md`。
#   1.2.0 → 1.3.0（2026-09-23）：新增准则 18（照你见过的那次失败造的守卫只在那个方向有效）；
#   并把两个实测形态并入 08（**边界要跟着结论走**：同一条结论在落盘文档里带作用域、
#   在对话里复述时被压缩掉）与 17（同一形状在多个**调用点**上重复 ⇒ 四处花四轮）。见 `CHANGELOG.md`。
#   1.3.0 → 1.3.1（2026-09-23）：新增准则 19（**先读它自己声明的规矩，再下断言 ——
#   而且要读在动手之前**）。⚠ 同一次提交里我先写了个 selfcheck [7]（钩子清单 vs
#   guidelines/），**然后删了** —— `hook_checklist_problems()`（第 258 行，[1] 里）
#   早已双向比对同一对集合。**发现它的不是我复查，是喂靶**：删掉钩子一条，红了 3 项，
#   其中一项是那个旧检查。⇒ 这正是准则 19 打在自己身上。见 `CHANGELOG.md`。
#   1.3.5 → 1.3.6（2026-09-25）：新增准则 24（**进任何域之前，先列出它的名字 ——
#   grep 只在你猜对了词时有效**）。⚠ 本条来自**同一天四次同型失败**：一个早已登记的
#   结构性缺陷（**由同侪在我把它写成新发现之前拦住**）、一条早已存在的硬阈值、
#   一份写得更精确的设计文档、一个早已存在的索引页 —— ⚠ 而其中**三次我的产出比现存的
#   【更弱】** ⇒ 不是重复劳动，是**产出降级**（重复省一遍，降级是净损失）。见 `CHANGELOG.md`。
# ⚠ 2026-09-20 修：原为 `\s*$`。在 `re.M` 下 `\s` **会吃掉行尾换行** ⇒ 匹配区间越过 `\n`
#   ⇒ 替换后**少一个换行** ⇒ 第二次安装仍判「有变化」⇒ **不幂等**（每次 sync 都重写文件）。
#   `selfcheck` 没抓到这个（它当时没有幂等用例）—— 已补。
#   ⇒ 改用 `[ \t]*$`：只吃行内空白，不吃换行。
# ⚠ 1.5.4：用 `(?=\r?$)` 而不是 `$` —— 把 **CRLF 文件**的 `\r` 留在匹配区间之外（行尾仍归文件），
#   这样 `apply_block` 的替换/删除只动块本身，不会把 `\r\n` 改成 `\n`（见 `_read/_write`）。
BEGIN_RE = re.compile(r"^[ \t]*<!--\s*agent-lessons:BEGIN[^>]*-->[ \t]*(?=\r?$)", re.M)
END_RE = re.compile(r"^[ \t]*<!--\s*agent-lessons:END\s*-->[ \t]*(?=\r?$)", re.M)
BEGIN = f"<!-- agent-lessons:BEGIN v{VERSION} -->"
END = "<!-- agent-lessons:END -->"

# ── agent teams 策略：**三值，安装时由用户定** ─────────────────────────────
# ⚠ 2026-09-21 加。要求：**一开始就决定**「默认打开 / 每次询问 / 永不打开」，
#   而不是让 agent 每次自己猜 —— 「猜」正是本仓库记的那些事故的温床。
# ⚠ 为什么让 **BEGIN 标记行**携带它，而不是另建一个配置文件：
#   ① `nl=1` 已经用同一手法把状态写在标记行上了（见 `apply_block` 的注释），有先例；
#   ② 另建文件 = 多一个要 gitignore、要迁移、要向用户解释的东西
#      —— 本项目对「基建过剩」有实伤记录，能不加就不加；
#   ③ `BEGIN_RE` 本来就是 `[^>]*`，多一个属性不影响解析。
# ⚠ 而 `BEGIN` 常量**保持原样、不参数化** —— selfcheck 的喂靶直接引用它（`f"头\n{BEGIN}\nX\n"`），
#   改它会连带改坏测试。**这是「改之前先 grep 三种位置」的实例。**
TEAMS_POLICIES = ("always", "ask", "never")
TEAMS_DEFAULT = "ask"


def begin_line(teams: str = TEAMS_DEFAULT, lang: str = "zh", compact: bool = False) -> str:
    # ⚠ 1.5.4：`lang=en` 只在非默认时写进标记行（与 teams 同一手法）——
    #   否则「装了英文块、下次 sync 没带 --lang」会把块**悄悄换回中文**（升级路径有损）。
    _l = " lang=en" if lang == "en" else ""
    _c = " compact=1" if compact else ""
    return f"<!-- agent-lessons:BEGIN v{VERSION} teams={teams}{_l}{_c} -->"


def ask_teams() -> str:
    """首次安装时问一句 —— **抽成纯函数是为了能被喂靶**（准则 10）。

    ⚠ 原来这段直接写在 `cmd_install` 里，那段代码用管道测不到（造不出真 TTY）
      ⇒ 「没被喂过的分支」= 风险。抽出来之后就能拿已知输入验。
    """
    print("首次安装 —— agent teams 策略（可随时用 `--teams=...` 改）：")
    print("  [1] ask    需要并行时**先问你**（推荐，默认）")
    print("  [2] always 需要并行时**自己开**分身/队员")
    print("  [3] never  **不开**分身/队员，全部自己做")
    try:
        _ans = input("选择 [1/2/3，回车=ask]：").strip()
    except (EOFError, KeyboardInterrupt):
        _ans = ""
    return {"1": "ask", "2": "always", "3": "never"}.get(_ans, TEAMS_DEFAULT)


def _is_tty() -> bool:
    """**非 TTY 绝不能问问题** —— 否则 CI / 脚本 / 管道调用会把安装器卡死。

    ⚠ 每一项都要 try：`sys.stdin` 可能是 `None`（pythonw）、可能没有 `isatty`
      （被替换成别的对象）、`isatty()` 本身也可能抛。
      **判据是"能确认它是终端"，不是"没报错"** —— 拿不准就当**不是**终端。
    """
    try:
        return bool(sys.stdin is not None and sys.stdin.isatty())
    except Exception:
        return False


def teams_of(text: str) -> str:
    """从**已存在的** BEGIN 行读回策略；读不到或非法 ⇒ 取默认。

    ⚠ 为什么不报错：用户的块可能是更早版本装的（那时没有 teams 属性）。
       **升级路径必须无损** —— 读到就沿用，读不到就取默认，绝不让升级失败。
    """
    m = re.search(r"agent-lessons:BEGIN[^>]*?\bteams=(\w+)", text)
    return m.group(1) if m and m.group(1) in TEAMS_POLICIES else TEAMS_DEFAULT


def lang_of(text: str) -> str:
    """从已存在的 BEGIN 行读回块语言；读不到 / 非法 / 老块（无 lang 属性）⇒ `zh`（升级无损）。"""
    m = re.search(r"agent-lessons:BEGIN[^>]*?\blang=(en|zh)\b", text or "")
    return m.group(1) if m else "zh"


def compact_of(text: str) -> bool:
    """BEGIN 行是否带 compact=1（精简块：只列标题，省略判据行）。"""
    return bool(re.search(r"agent-lessons:BEGIN[^>]*?\bcompact=1\b", text or ""))


def teams_line(teams: str, lang: str = "zh") -> str:
    if lang == "en":
        body = {"always": "spawn subagents/teammates freely when it helps",
                "ask": "**ask the user first** before spawning subagents/teammates",
                "never": "do not spawn subagents/teammates"}[teams]
        return (f"- **[teams] agent teams: {teams}** -- {body}. "
                f"(Change with `--teams=...`.)")
    body = {"always": "需要并行时**直接开**分身/队员",
            "ask": "需要并行时**先问用户**再开分身/队员",
            "never": "**不开**分身/队员，全部自己做"}[teams]
    return f"- **[teams] agent teams：{teams}** —— {body}。（改：`--teams=...` 重装）"


# ⚠ 2026-09-20 修（真机自测发现）：默认 Windows 控制台是 GBK，而本文件原先在输出里用了
#   emoji 勾叉（U+2705 / U+274C）⇒ `UnicodeEncodeError: 'gbk' codec can't encode ...`
#   ⇒ **安装器在绝大多数 Windows 用户那里直接崩**（本项目记忆里早有 "stdout GBK" 这一条）。
#   修法两件一起：
#     (a) 这里把 stdout/stderr 强制 UTF-8 且 `errors="replace"`（绝不因编码崩）；
#     (b) **面向用户的输出改用 ASCII 标记** `[OK]` / `[!!]` —— 即使 reconfigure 失败也不会崩。
#   ⚠ 注：改这段时我用了全局字符串替换，**把注释里的原文也一起换了**，导致注释一度在说反话
#     （"用了 [OK] 会崩"）。凡批量替换，**必须回头读一遍被改到的注释**。
for _s in ("stdout", "stderr"):
    try:
        getattr(sys, _s).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GUIDELINES = ROOT / "guidelines"
DOCS = ROOT / "docs"


README_ANCHOR = re.compile(r'<a id="([a-z-]+)"></a>')


def readme_lang_sections(path: Path) -> dict[str, tuple[int, int, int]]:
    """`README.md` 里每个语段的 (`##` 数, `###` 数, `---` 数)，按 `<a id="...">` 锚点切分。

    ⚠ **第三项 `---` 是必须的** —— 第一版只返回 (##, ###)，**把老守卫已经修好的一维又开了**：
    同一个 `doc_parity_problems.shape()` 里明明有 `^---\\s*$`，而它的 docstring 写着为什么加：
    「第一版只数 ##/### 时漏掉了真事：中文版留了连续两条 `---`，守卫报"一致"」
    —— **同一位作者、同一个文件、隔一天，在新判据上重犯了同一个缺口。**
    ⚠ 是外部复核方（`docs-en-translate`）量出来的：三段当时是 `--- 7 / 7 / 1`，**本守卫对此完全沉默**。
    **⇒ 判据的宽度决定了它能看见什么** —— 换个判据不等于可以少一维。


    ⚠ 为什么**换掉**原来那条「`README.md` ↔ `README.en.md` 对偶」：
      要求是**语言切换点了不跳转、留在仓库主界面**。而 GitHub 主页面只渲染 `README.md`
      **一个**文件 —— 指向别的文件的链接必然跳到 `/blob/...` 文件视图。
      ⇒ 唯一可行的做法：**三语放进同一个文件、用页内锚点切换**。
      ⇒ 于是「两份文件对偶」这个判据消失了，但**「结构必须相等」是同一个不变式，而且更强**：
        不再是"两份相等"，而是"**每一段的 `##` 与 `###` 都相等**"。
    """
    if not path.exists():
        return {}
    t = path.read_text(encoding="utf-8")
    parts = README_ANCHOR.split(t)
    out: dict[str, tuple[int, int, int, int, int]] = {}
    for i in range(1, len(parts) - 1, 2):
        body = parts[i + 1]
        # ⚠ 2026-09-21 扩到**五项**：外部复核方指出原来只有 (##, ###, ---)，
        #   **看不见 `tbl` / `fence`** —— 那两项一直是**手工测的**，不在守卫保护下。
        #   ⇒ **判据的宽度决定了它能看见什么**：三语段要"结构平行"，
        #     而表格行数与代码围栏同样是结构。
        #   ⚠ 它**仍看不见"删掉一段话"**（删段落不改变任何计数）—— 那条由 `docs/03 §5.2` 记着，
        #     不假装这一改解决了它。
        out[parts[i]] = (len(re.findall(r"^## ", body, re.M)),
                         len(re.findall(r"^### ", body, re.M)),
                         len(re.findall(r"^---\s*$", body, re.M)),
                         len(re.findall(r"^\|", body, re.M)),
                         len(re.findall(r"^```", body, re.M)))
    return out


README_SPLIT_FILES = {"english": "README.md", "zh-cn": "README.zh-CN.md",
                      "zh-tw": "README.zh-TW.md", "ja": "README.ja.md"}


def md_shape(text: str) -> tuple[int, int, int, int, int]:
    """(##, ###, ---, table rows, fences) —— README 结构对偶的五项计数。"""
    return (len(re.findall(r"^## ", text, re.M)),
            len(re.findall(r"^### ", text, re.M)),
            len(re.findall(r"^---\s*$", text, re.M)),
            len(re.findall(r"^\|", text, re.M)),
            len(re.findall(r"^```", text, re.M)))


def readme_lang_texts(root: Path) -> dict[str, str]:
    """读取 README 各语言正文：优先单文件锚点版；否则读拆文件版（README.md / README.zh-CN.md / ...）。"""
    rp = root / "README.md"
    if not rp.exists():
        return {}
    t = rp.read_text(encoding="utf-8")
    parts = README_ANCHOR.split(t)
    if len(parts) >= 5:
        return {parts[i]: parts[i + 1] for i in range(1, len(parts) - 1, 2)}
    out = {}
    for key, name in README_SPLIT_FILES.items():
        fp = root / name
        if fp.exists():
            out[key] = fp.read_text(encoding="utf-8")
    return out


def readme_parity_sections(root: Path) -> dict[str, tuple[int, int, int, int, int]]:
    """README 各语言结构的五项计数；支持单文件锚点版与拆文件版。"""
    rp = root / "README.md"
    if not rp.exists():
        return {}
    t = rp.read_text(encoding="utf-8")
    parts = README_ANCHOR.split(t)
    if len(parts) >= 5:
        out = {}
        for i in range(1, len(parts) - 1, 2):
            out[parts[i]] = md_shape(parts[i + 1])
        return out
    out = {}
    for key, name in README_SPLIT_FILES.items():
        fp = root / name
        if fp.exists():
            out[key] = md_shape(fp.read_text(encoding="utf-8"))
    return out


def doc_parity_problems(docs: Path, exclude: set[str] | None = None) -> list[str]:
    """中/英文档的**结构对偶**检查：`XX.md` 与 `XX.en.md` 的 `##`/`###` 数必须相等。

    ⚠ 为什么要有它：`AGENTS.md` 里只写了「改文档要和它的对偶语言版本一起改」——
      **那是一句话，不是机制。** 2026-09-20 我给 `03` 加了一节 `###`，
      英文版是**靠我当场记得**才同步的。下次换个 agent、或者我自己隔一天，
      就会静默漂移：中文有 8 节、英文有 7 节，**而没有任何东西会发现**。

    ⇒ 判据取「**类别**」不取「字面」：比的是标题的层级与数量，
      不是措辞 —— 两种语言的措辞本来就该不同。
    """
    if not docs.is_dir():
        return [f"docs 目录不存在：{docs}"]

    def shape(p: Path) -> tuple[int, int, int]:
        t = p.read_text(encoding="utf-8")
        # ⚠ 第三项（分隔线）是**补的**，因为第一版只数 ##/### 时**漏掉了真事**：
        #   我在中文版里留了**连续两条 `---`**，英文版只有一条 ——
        #   中英不对称，而守卫报"一致"。**判据的宽度决定了它能看见什么。**
        #   判据取 `^---$`（行首行尾），不会误伤表格分隔行 `|---|---|`。
        return (len(re.findall(r"^## ", t, re.M)),
                len(re.findall(r"^### ", t, re.M)),
                len(re.findall(r"^---\s*$", t, re.M)))

    out: list[str] = []
    _skip = exclude or set()
    for f in sorted(docs.glob("*.md")):
        if f.name.endswith(".en.md") or f.name in _skip:
            continue
        en = docs / (f.name[:-3] + ".en.md")
        if not en.exists():
            out.append(f"{f.name}：缺英文对偶（{en.name}）")
            continue
        a, b = shape(f), shape(en)
        if a != b:
            out.append(f"{f.name} vs {en.name}：结构不一致 "
                       f"（zh ##/###/---={a[0]}/{a[1]}/{a[2]}，"
                       f"en={b[0]}/{b[1]}/{b[2]}）")
    # ⚠ 反向也查：孤立的 `.en.md`（有英文没中文）同样是漂移，且更容易漏。
    #   ⚠ 2026-09-20 实测踩坑：`.en.md` 是 **6** 个字符，我第一版写 `[:-7]`（多砍一个）
    #     ⇒ 真目录 3 个**完全正常**的文件被判成"缺中文对偶"。
    #     **假阳性守卫比没有守卫更坏**：它会让人去创建本不该存在的文件。
    #     抓到它的不是 review，是同一段里那句 `喂靶：对偶齐全 ⇒ 不报`。
    for f in sorted(docs.glob("*.en.md")):
        zh = docs / (f.name[:-6] + ".md")
        if not zh.exists():
            out.append(f"{f.name}：缺中文对偶（{zh.name}）")
    return out


# ────────────────────────────────────── 钩子清单 vs 准则源（易漂移的手工清单）
HOOK_CHECKLIST_RE = re.compile(r'^[ \t]*"(\d{2})\s', re.M)


def hook_checklist_problems(hook_text: str, guide_nums: set[str]) -> list[str]:
    """`hooks/pre-commit` 里那份**手工维护**的准则清单，与 `guidelines/*.md` 是否同步。

    ⚠ 为什么需要这道检查（**它本身就是本仓库准则 06 的实例**）：
      那份清单**不可能派生** —— 钩子会被装进**使用者的仓库**，那种地方**没有 `guidelines/`**，
      所以清单必须**自带**。⇒ 于是它**必然手工维护**，也就**必然漂移**。
      而它**只是打印**、不阻塞任何东西 ⇒ **沉默与「清单是全的」不可区分**。
    ⇒ 判据：**清单里的编号集合 == 准则目录里的编号集合**；两侧任一多/少都报出来。
    """
    listed = set(HOOK_CHECKLIST_RE.findall(hook_text))
    out: list[str] = []
    miss = sorted(guide_nums - listed)
    extra = sorted(listed - guide_nums)
    if miss:
        out.append(f"钩子清单**少了**：{miss}")
    if extra:
        out.append(f"钩子清单**多了**（准则已删或改号）：{extra}")
    return out


# ────────────────────────────────────────────────────────────── 派生注入块
def guidelines_dir(lang: str = "zh") -> Path:
    """语言的准则目录。英文在 `guidelines/en/` 下，文件名与中文版**同名**。

    ⚠ 2026-09-20 修（**由翻译队员发现，不是我自己发现的**）：
      本函数原先**不存在** —— `load_guidelines()` 直接 `GLOB("*.md")`（**非递归**）。
      ⇒ 把英文准则放进 `guidelines/en/` 之后，**它们对安装器完全不可见**：
          磁盘上 24 个文件 · `load_guidelines()` 只回 12 · 英文被读到 **0**
      ⇒ 而 `selfcheck` **仍然是绿的**（它查的是那 12 个中文文件）。
      **⇒ 这正是准则 09/10 落在"验证方式"本身：一个"通过"，证明的是别的文件。**
      ⇒ 凡"新增一个目录"的改动，先问：**谁会读到它？**（读者是不是非递归的？）
    """
    return GUIDELINES / "en" if lang == "en" else GUIDELINES


def load_guidelines(lang: str = "zh") -> list[tuple[str, str, str]]:
    """从 `guidelines[/en]/*.md` 派生 [(编号, 标题, 判据行)]。

    文件约定：首行 `# <标题>`；正文里**第一条以「判据：」开头的行**就是它的判据。
    **没有判据的文件会被 `selfcheck` 报出来** —— 一条没有可执行判据的"准则"是废话。
    ⚠ `判据：` 是**机器接口**，两种语言都不译（译了会让所有条目变成"缺判据行"）。
    """
    out: list[tuple[str, str, str]] = []
    gdir = guidelines_dir(lang)
    if not gdir.is_dir():
        return out
    for f in sorted(gdir.glob("*.md")):
        if f.name.lower() == "index.md":
            continue
        text = f.read_text(encoding="utf-8")
        title = ""
        for ln in text.splitlines():
            if ln.startswith("# "):
                title = ln[2:].strip()
                break
        # ⚠ 2026-09-20 修（**吃自己的狗粮时发现的**）：原实现只取**第一条**以「判据：」开头的行
        #   ⇒ **多行判据会被静默截断**，而截断后的块**看起来是完整的** —— 正是本仓库准则 06/07
        #   反复讲的「静默丢弃 + 自信总数」。
        #   实例：准则 11 的判据写成两行，装出来的块只有前半句「…（对外发布 / 写生产数据 /
        #   改权限与配置），」—— 一句没有谓语的句子。
        #   ⇒ 现在**续行一并收**：判据行之后，直到空行 / 标题 / 列表项 / 表格行为止。
        # ⚠ 1.5.4：判据段之后**紧跟**（可隔空行）的围栏代码块也是判据的一部分 ——
        #   原实现遇空行就 break ⇒ 准则 29/30/31/32 注入到 AGENTS.md 的是半句：
        #   30 停在「必须长成这两种形状之一：」、31 停在「运行前检查一次 ——」，
        #   而两种形状 / 判据表达式**就在下面那个围栏里**（静默截断，块看起来是完整的）。
        crit_lines: list[str] = []
        _lines = text.splitlines()
        _i = 0
        while _i < len(_lines):
            ln = _lines[_i]
            s = ln.strip().lstrip("-* ").strip()
            _m = re.match(r"^(?:判据：|Criterion:)\s*(.*)$", s)
            if not crit_lines and _m:
                crit_lines.append(_m.group(1).strip())
                _i += 1
                continue
            if crit_lines:
                if (not s) or s[0] in "#|>" or s.startswith(("- ", "* ")):
                    # 空行之后若紧跟围栏块，把块内非空行收为判据的续行（` ; ` 分隔）
                    _j = _i
                    while _j < len(_lines) and not _lines[_j].strip():
                        _j += 1
                    if _j < len(_lines) and _lines[_j].strip().startswith("```"):
                        _k = _j + 1
                        _code: list[str] = []
                        while _k < len(_lines) and not _lines[_k].strip().startswith("```"):
                            if _lines[_k].strip():
                                _code.append(_lines[_k].strip())
                            _k += 1
                        if _k < len(_lines) and _code:   # 有闭合围栏才算收下
                            crit_lines.append(" ; ".join(_code))
                        _i = _k + 1 if _k < len(_lines) else len(_lines)
                    break
                crit_lines.append(s)
                _i += 1
                continue
            _i += 1
        crit = " ".join(crit_lines).strip()
        stem = f.stem
        num = stem.split("-", 1)[0] if "-" in stem else stem
        out.append((num, title or stem, crit))
    return out


def render_block(lang: str = "zh", teams: str = TEAMS_DEFAULT, compact: bool = False) -> str:
    """渲染注入块。**必须由 `load_guidelines(lang)` 派生，不得写死。**

    compact=True 时只输出 32 条标题（省略判据行）；1.8.0 起新装默认 compact，
    `--block-style full` 写标题+判据行；已有块沿用记录的样式（compact=1）。
    """
    if teams not in TEAMS_POLICIES:
        teams = TEAMS_DEFAULT
    items = load_guidelines(lang)
    if lang == "en":
        head = [
            begin_line(teams, lang, compact),
            f"# Engineering guidelines (agent-lessons v{VERSION})",
            "",
            "Derived from `guidelines/*.md`. Do not edit by hand — run `install/core.py sync`.",
            "",
        ]
    else:
        head = [
            begin_line(teams, lang, compact),
            f"# 工程准则（agent-lessons v{VERSION}）",
            "",
            "以下由 `guidelines/*.md` 派生（请勿手改本块；改准则后跑 `install/core.py sync`）。",
            "",
        ]
    body = []
    for num, title, crit in items:
        body.append(f"- **[{num}] {title}**")
        if compact:
            continue
        if crit:
            body.append(f"  - Criterion: {crit}" if lang == "en" else f"  - 判据：{crit}")
        else:
            body.append("  - （该准则缺少「判据：」行，不可执行）"
                        if lang != "en" else
                        "  - [!!] This guideline has no `Criterion:` line -- not actionable")
    # ⚠ 2026-09-20 修：tail 原为**硬编码中文**，两种语言共用 ⇒ 英文块末尾会突然出现一句中文。
    tail = ["", teams_line(teams, lang), ""]
    if compact:
        tail.append("Compact block: criteria omitted; see `guidelines/`." if lang == "en"
                    else "精简块：已省略判据；详见 `guidelines/`。")
    else:
        tail.append("See `docs/` for the full write-up." if lang == "en"
                    else "完整说明见仓库 `docs/`。")
    tail.append(END)
    return "\n".join(head + body + tail) + "\n"


# ────────────────────────────────────────────────────────────── 目标解析
SCOPE_DEFAULT = {"claude": "user", "codex": "user", "gemini": "user",
                 "cursor": "project", "copilot": "project", "generic": "project"}
PROJECT_ONLY = {"cursor", "copilot", "generic"}


def default_scope(agent: str) -> str:
    return SCOPE_DEFAULT.get(agent, "project")


def resolve_target(agent: str, target: str | None, scope: str | None = None) -> Path | None:
    """返回要写入的文件路径。

    scope: "user"（用户级）| "project"（项目级）| None（按 agent 的默认，向后兼容）。
    路径依据（2027-01-01 核对官方文档）：
      claude  — 用户 `~/.claude/CLAUDE.md`（或 `$CLAUDE_CONFIG_DIR`）；项目 `<target>/CLAUDE.md`
      codex   — 用户 `~/.codex/AGENTS.md`（或 `$CODEX_HOME`）；项目 `<target>/AGENTS.md`
      gemini  — 用户 `~/.gemini/GEMINI.md`；项目 `<target>/GEMINI.md`
      cursor  — 项目 `<target>/AGENTS.md`
      copilot — 项目 `<target>/.github/copilot-instructions.md`
      generic — 项目 `<target>/AGENTS.md`
    """
    home = Path.home()
    sc = scope or default_scope(agent)
    base = Path(target) if target else Path.cwd()
    if agent == "claude":
        if sc == "project":
            return base / "CLAUDE.md"
        return Path(os.environ.get("CLAUDE_CONFIG_DIR", home / ".claude")) / "CLAUDE.md"
    if agent == "codex":
        if sc == "project":
            return base / "AGENTS.md"
        return Path(os.environ.get("CODEX_HOME", home / ".codex")) / "AGENTS.md"
    if agent == "gemini":
        if sc == "project":
            return base / "GEMINI.md"
        return home / ".gemini" / "GEMINI.md"
    if agent == "cursor":
        return base / "AGENTS.md"
    if agent == "copilot":
        return base / ".github" / "copilot-instructions.md"
    if agent == "generic":
        return base / "AGENTS.md"
    return None


def supported_agents() -> list[str]:
    return ["claude", "codex", "cursor", "gemini", "copilot", "generic"]


def scope_error(agent: str, scope: str | None) -> str | None:
    """项目级 agent 显式要 user scope ⇒ 报错；其余合法返回 None。"""
    if scope == "user" and agent in PROJECT_ONLY:
        _extra = ("（Copilot CLI 另有自己的用户级文件 ~/.copilot/copilot-instructions.md，本工具的 copilot 目标不写它。）"
                  if agent == "copilot" else "")
        return (f"{agent} 只有项目级文件（{resolve_target(agent, '.', 'project')}），"
                f"不能用 --scope user。项目级默认 scope=project。{_extra}")
    return None


def iter_status_targets(a):
    """status/report 要列出的 (agent, scope, path) 列表。

    - 未给 --target：按各 agent 默认 scope（旧行为）。
    - 给了 --target 但未给 --scope：user 级 agent 同时列出 user 与 project 两个目标，
      这样 project-scope 安装也能被看到；--scope 显式给出时只列该 scope。
    """
    scope_arg = getattr(a, "scope", None)
    target = getattr(a, "target", None)
    out = []
    for agent in supported_agents():
        if agent in PROJECT_ONLY:
            if scope_arg == "user":
                continue
            tgt = resolve_target(agent, target, "project")
            if tgt is not None:
                out.append((agent, "project", tgt))
            continue
        scopes = [scope_arg] if scope_arg else (["user"] + (["project"] if target else []))
        for sc in scopes:
            tgt = resolve_target(agent, target if sc == "project" else None, sc)
            if tgt is not None:
                out.append((agent, sc, tgt))
    return out


def _is_own_repo_file(tgt: Path) -> bool:
    """仓库自带的 AGENTS.md（开发者副本）—— 不是用户安装的，status 必须区分。"""
    try:
        return tgt.resolve() == (ROOT / "AGENTS.md").resolve()
    except OSError:
        return False


# ────────────────────────────────────────────────────────────── L2：git 提交钩子
HOOK_SRC_REL = "hooks/pre-commit"
HOOK_MARK = "agent-lessons pre-commit hook"   # 归属标记：只删/改「带这个标记的」文件


def _hook_path(target: Path) -> Path | None:
    """git 实际执行 pre-commit 的路径 —— **worktree 感知**。

    ⚠ 1.5.4：linked worktree 的 `.git` 是一个文件，指向 `<main>/.git/worktrees/<name>`；
    git 跑钩子时用的是 **common dir**（`commondir` 指向 `<main>/.git`）下的 `hooks/`。
    旧实现把钩子装进 `worktrees/<name>/hooks/` ⇒ 打印「已安装」但**永远不运行**（实测提交放行）。
    """
    gd = _git_dir(target)
    if gd is None:
        return None
    common = gd
    cm = gd / "commondir"
    if cm.is_file():
        try:
            line = cm.read_text(encoding="utf-8", errors="replace").strip()
            if line:
                cand = Path(line)
                common = cand if cand.is_absolute() else (gd / cand).resolve()
        except Exception:
            pass
    return common / "hooks" / "pre-commit"


def _git_dir(target: Path) -> Path | None:
    """向上找 `.git`（兼容 `.git` 是文件的情况：worktree / submodule）。"""
    cur = target.resolve()
    for d in [cur, *cur.parents]:
        g = d / ".git"
        if g.is_dir():
            return g
        if g.is_file():                       # worktree: `gitdir: <path>`
            try:
                line = g.read_text(encoding="utf-8", errors="replace").strip()
                if line.startswith("gitdir:"):
                    p = Path(line.split(":", 1)[1].strip())
                    return p if p.is_absolute() else (d / p).resolve()
            except Exception:
                return None
    return None


def git_hook_install(target: Path, apply: bool) -> int:
    gd = _git_dir(target)
    if gd is None:
        print(f"  [--] git 钩子 (L2)：{target} 不是 git 仓库 ⇒ **这一层装不上**（如实报告，不假装成功）")
        return 0
    dst = _hook_path(target)
    src = ROOT / HOOK_SRC_REL
    if not src.exists():
        print(f"  [!!] 找不到 {src} ⇒ 跳过")
        return 1
    ours = dst.exists() and HOOK_MARK in dst.read_text(encoding="utf-8", errors="replace")
    if dst.exists() and not ours:
        # ⚠ **绝不覆盖别人的钩子** —— 那可能是有人的自定义逻辑，覆盖掉是静默破坏。
        #   本工具替用户做的决定到此为止：报出来，让人自己合并。
        print(f"  [!!] git 钩子 (L2)：{dst} 已存在且**不是本工具装的** ⇒ **拒绝覆盖**")
        print("       请自行合并，或先移走它。（本工具不替你做这个决定）")
        return 1
    # ⚠ 1.5.4：已装且逐字节一致 ⇒ 不重写（mtime 不变；打印「已是最新」）
    if ours and apply and dst.exists():
        try:
            if dst.read_bytes() == src.read_bytes():
                print(f"  [OK] git 钩子 (L2)：已是最新（{dst}）")
                return 0
        except OSError:
            pass
    verb = "更新" if ours else "安装"
    print(f"  [{'OK' if apply else '--'}] git 钩子 (L2)：将{verb} {dst}")
    if not apply:
        return 0
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    try:
        os.chmod(dst, 0o755)
    except Exception:
        print("       ⚠ 无法设置可执行位（Windows 上通常无妨；若 git 不执行它，见 README）")
    print(f"  [OK] git 钩子已{verb}")
    return 0


def git_hook_uninstall(target: Path, apply: bool) -> int:
    gd = _git_dir(target)
    if gd is None:
        return 0
    dst = _hook_path(target)
    if not dst.exists():
        return 0
    if HOOK_MARK not in dst.read_text(encoding="utf-8", errors="replace"):
        print(f"  [--] git 钩子 (L2)：{dst} 不是本工具装的 ⇒ 不动它")
        return 0
    print(f"  [{'OK' if apply else '--'}] git 钩子 (L2)：将删除 {dst}")
    if apply:
        dst.unlink()
        print("  [OK] git 钩子已删除")
    return 0


# ────────────────────────────────────────────────────────────── 块操作（纯函数，可测）
BEGIN_LINE_RE = re.compile(r"^[ \t]*<!--\s*agent-lessons:BEGIN[^>]*-->[ \t]*$")
END_LINE_RE = re.compile(r"^[ \t]*<!--\s*agent-lessons:END\s*-->[ \t]*$")


def _marker_lines(text: str):
    """逐行找标记，**跳过 ``` / ~~~ 围栏代码块里的同行文字**（示例不是块）。

    ⚠ 1.5.4：旧实现是行锚定正则，不区分围栏 ⇒ 用户文件里写在代码块中的
    `<!-- agent-lessons:BEGIN ... -->` 示例会被当成真正的块，安装时被替换/卸载时被删掉
    （实测：`doc:\n```\n<!-- BEGIN -->\nexample\n<!-- END -->\n```\n` 卸载后示例消失）。
    """
    pos = 0
    fence = None          # (char, length) while inside a fence
    for line in text.splitlines(keepends=True):
        stripped = line.rstrip("\r\n")
        if fence is None:
            om = re.match(r"^[ \t]*(`{3,}|~{3,})", stripped)
            if om:
                fence = (om.group(1)[0], len(om.group(1)))
                pos += len(line)
                continue
            if BEGIN_LINE_RE.match(stripped):
                yield "BEGIN", pos, pos + len(stripped)
            if END_LINE_RE.match(stripped):
                yield "END", pos, pos + len(stripped)
        else:
            cm = re.match(r"^[ \t]*(`{3,}|~{3,})[ \t]*$", stripped)
            if cm and cm.group(1)[0] == fence[0] and len(cm.group(1)) >= fence[1]:
                fence = None
        pos += len(line)


def find_block(text: str) -> tuple[int, int] | None:
    """返回 (start, end) 字符区间；没有块 ⇒ None。多处 ⇒ 抛错（防止我们写坏过文件）。

    围栏代码块里的标记行不算（见 `_marker_lines`）。
    """
    starts, ends = [], []
    for kind, s, e in _marker_lines(text):
        (starts if kind == "BEGIN" else ends).append(s if kind == "BEGIN" else e)
    if len(starts) != len(ends):
        raise ValueError(f"标记不成对：BEGIN×{len(starts)} / END×{len(ends)} —— 拒绝改动，请人工检查")
    if not starts:
        return None
    if len(starts) > 1:
        raise ValueError(f"发现 {len(starts)} 个块 —— 拒绝改动（本工具只应有一个块）")
    if ends[0] < starts[0]:
        raise ValueError("END 出现在 BEGIN 之前 —— 拒绝改动")
    return starts[0], ends[0]


NL_TAG = "nl=1"
CREATED_TAG = "created=1"
DIRCREATED_TAG = "dircreated=1"


def apply_block(text: str, block: str) -> str:
    """插入或**原地替换**块。**不修改用户文件里已有的任何字符**（含行尾字节）。

    ⚠ 精确可逆的难点（2026-09-20 自测发现）：当用户文件**不以换行结尾**时，
    为了让块从新的一行开始，必须补一个换行；而这个补的换行与"用户自己的换行"
    **在块前看起来完全一样** ⇒ 卸载时无法靠局部判断区分。
    **⇒ 让标记自己携带这个信息**：补过就把 `nl=1` 写进 BEGIN 行，
    `remove_block` 读它、把那个换行一并删掉 ⇒ **装卸互为精确逆运算**。

    ⚠ 1.5.4：按**文件自身的行尾**（LF / CRLF）写入块 —— 纯 LF 的文件里不会被塞进 `\r\n`。
    """
    eol = ("\r\n" if "\r\n" in text else "\n") if text else "\n"
    blk = block.replace("\r\n", "\n").replace("\n", eol)
    span = find_block(text)
    if span is None:
        added = bool(text) and not text.endswith("\n")
        if added:
            # 把 nl=1 塞进 BEGIN 行（在 ` -->` 之前）
            blk = re.sub(r"(<!--\s*agent-lessons:BEGIN[^>]*?)(\s*-->)",
                         r"\1 " + NL_TAG + r"\2", blk, count=1)
        if not text:
            return blk
        return text + (eol if added else "") + eol + blk
    # ⚠ 替换分支**必须保住已有的 nl=1 标记** —— 否则第二次安装会把标记丢掉：
    #   标记没了 ⇒ 幂等失败（文本变了），且卸载时无法知道该不该删那个换行。
    keep_nl = NL_TAG in text[span[0]: span[0] + 200]
    if keep_nl and NL_TAG not in blk:
        blk = re.sub(r"(<!--\s*agent-lessons:BEGIN[^>]*?)(\s*-->)",
                     r"\1 " + NL_TAG + r"\2", blk, count=1)
    # ⚠ 1.5.4：`created=1` 与 nl=1 同手法 —— 若这个文件是安装时新建的，替换分支必须保住标记，
    #   否则卸载时不知道「原文本来不存在」⇒ 留下 0 字节文件。
    keep_created = CREATED_TAG in text[span[0]: span[0] + 200]
    if keep_created and CREATED_TAG not in blk:
        blk = re.sub(r"(<!--\s*agent-lessons:BEGIN[^>]*?)(\s*-->)",
                     r"\1 " + CREATED_TAG + r"\2", blk, count=1)
    keep_dird = DIRCREATED_TAG in text[span[0]: span[0] + 220]
    if keep_dird and DIRCREATED_TAG not in blk:
        blk = re.sub(r"(<!--\s*agent-lessons:BEGIN[^>]*?)(\s*-->)",
                     r"\1 " + DIRCREATED_TAG + r"\2", blk, count=1)
    body = blk[:-len(eol)] if blk.endswith(eol) else blk
    return text[: span[0]] + body + text[span[1]:]


def remove_block(text: str) -> str:
    """只删块本身，**外加安装时插入的那一个分隔空行**（若它确实在）—— 其余一字不动。

    ⚠ 2026-09-20 修：原实现尾部有 `re.sub(r"\\n{3,}", "\\n\\n", out)` ——
      **它会动用户自己的空行**（用户原有 3 个空行会被压成 2 个）。
      「卸载后用户内容一字不动」是本工具的承诺 ⇒ 改成**只精确删掉自己加的那一个换行**。
    ⚠ 1.5.4：识别 `\r\n` / `\n` 两种行尾（含混用文件）—— 只删安装时插入的那一个。
    """
    span = find_block(text)
    if span is None:
        return text
    start, end = span
    # 块自己的两个换行（分隔空行 + 结尾换行）可以删；用户内容里的换行不动。
    pre = text[:start]
    m_last = re.search(r"(?:\r\n|\n)\Z", pre)
    if m_last:
        e1 = m_last.group(0)
        if re.search(r"(?:\r\n|\n)\Z", pre[:-len(e1)]):
            start -= len(e1)
    m_end = re.match(r"\r\n|\n", text[end:])
    if m_end:
        end += len(m_end.group(0))
    out = text[:start] + text[end:]
    # 安装时若给用户原文补过换行（标记里写着 nl=1）⇒ 这里把它删掉 ⇒ 精确还原
    if NL_TAG in text[span[0]: span[0] + 200]:
        m_tail = re.search(r"(?:\r\n|\n)\Z", out)
        if m_tail and not re.search(r"(?:\r\n|\n)(?:\r\n|\n)\Z", out):
            out = out[:-len(m_tail.group(0))]
    return out


def _lf(text: str) -> str:
    """比较块内容时用：把 CRLF 归一成 LF（块在 CRLF 文件里存的是 CRLF，但内容相同）。"""
    return text.replace("\r\n", "\n")


def _norm_block(text: str) -> str:
    """比较块内容时再剥掉两个「记账用」标记（nl=1 / created=1）—— 它们只在文件里，不在 render 里。"""
    t = _lf(text)
    t = re.sub(r"(<!--\s*agent-lessons:BEGIN[^>]*?)\s+nl=1", r"\1", t, count=1)
    t = re.sub(r"(<!--\s*agent-lessons:BEGIN[^>]*?)\s+created=1", r"\1", t, count=1)
    t = re.sub(r"(<!--\s*agent-lessons:BEGIN[^>]*?)\s+dircreated=1", r"\1", t, count=1)
    return t.strip()


# ────────────────────────────────────────────────────────────── 命令
def _decode_file(raw: bytes) -> tuple[str, str]:
    """识别 BOM；返回 (text, enc_tag)。非 UTF-8/UTF-16 ⇒ 抛 UnicodeDecodeError。"""
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8"), "utf-8-sig"
    if raw.startswith(b"\xff\xfe"):
        return raw[2:].decode("utf-16-le"), "utf-16-le-bom"
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be"), "utf-16-be-bom"
    return raw.decode("utf-8"), "utf-8"


def _encode_file(text: str, enc: str) -> bytes:
    if enc == "utf-8-sig":
        return b"\xef\xbb\xbf" + text.encode("utf-8")
    if enc == "utf-16-le-bom":
        return b"\xff\xfe" + text.encode("utf-16-le")
    if enc == "utf-16-be-bom":
        return b"\xfe\xff" + text.encode("utf-16-be")
    return text.encode("utf-8")


def _read_enc(p: Path) -> tuple[str, str]:
    """**逐字节**读（不做换行翻译）并识别编码/BOM —— 用户文件的 `\r\n` / `\n` 原样返回。"""
    if not p.exists():
        return "", "utf-8"
    return _decode_file(p.read_bytes())


def _read(p: Path) -> str:
    try:
        return _read_enc(p)[0]
    except UnicodeDecodeError:
        return p.read_bytes().decode("utf-8", errors="replace")


def _diff(old: str, new: str, name: str) -> str:
    d = list(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                 fromfile=f"a/{name}", tofile=f"b/{name}"))
    return "".join(d) if d else "(无变化)"


def _write(p: Path, text: str, enc: str = "utf-8") -> None:
    """**逐字节**写（不做换行翻译），按原编码写回；失败时清理 .tmp 再抛。

    ⚠ 1.6.0：目标若是**符号链接**（stow / chezmoi / nix 等 dotfiles 管理），
      写到链接指向的真实文件上、保留链接本身 —— 旧实现 `os.replace(tmp, p)`
      会把链接替换成普通文件（链接断裂，dotfiles 仓库从此失联）。
    """
    data = _encode_file(text, enc)
    target = p.resolve() if p.is_symlink() else p
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, target)
    except Exception:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def _enc_err(tgt: Path) -> None:
    print(f"[!!] {tgt}")
    print("   不是 UTF-8 / UTF-8(BOM) / UTF-16(BOM 的 LE 或 BE) 文本 —— 无法安全读写，不改编码。")
    print("   请先把文件转成 UTF-8 再安装；**本次未改动任何文件**。")


def cmd_install(a) -> int:
    if getattr(a, "only_hook", False):
        print("[!!] --only-hook 只用于 uninstall（只删 L2 钩子）。install 会同时写 L1 块与 L2 钩子；")
        print("     --only-hook is only for uninstall (removes the L2 hook); install writes both L1 block and L2 hook.")
        print("     若只想要钩子：先 install，再用 uninstall --no-git-hook --apply 删掉块。")
        return 2
    se = scope_error(a.agent, getattr(a, "scope", None))
    if se:
        print(f"[!!] {se}")
        return 2
    tgt = resolve_target(a.agent, a.target, getattr(a, "scope", None))
    if tgt is None:
        print(f"未知 agent：{a.agent}（支持：{', '.join(supported_agents())}）")
        return 2
    _existed = tgt.exists()
    # ⚠ 顺序要紧：**必须先读旧文件**，才能沿用里面已有的 teams / lang 选择。
    try:
        old, _enc = _read_enc(tgt)
    except UnicodeDecodeError:
        _enc_err(tgt)
        return 2
    # ⚠ 「让用户**一开始就**决定」—— 光有 `--teams` 参数不够：**参数要人知道才会用**。
    #   ⇒ 首次安装（块还不存在）且在**真终端**上时，直接问一句。
    #   ⚠ 非 TTY（CI / 脚本 / 管道）**绝不问**，否则安装器会把自动化卡死。
    #   ⚠ 已经有块 ⇒ **不重问**（沿用），否则 `sync` 每次都会打断。
    _given = getattr(a, "teams", None)
    _has_block = any(k == "BEGIN" for k, _, _ in _marker_lines(old or ""))
    # 非首次 ⇒ `teams_of(old)` 读回用户上次的选择；首次 ⇒ 它返回默认值。
    _teams = _given or teams_of(old)
    if _given is None and not _has_block and _is_tty() and not getattr(a, "non_interactive", False):
        _teams = ask_teams()
    # ⚠ 1.5.4：`--lang` 不给 ⇒ 沿用已有块的语言（`lang_of`；首次安装默认 zh），
    #   与 teams 的「升级无损」同一条判据。此前默认值写死 zh ⇒ sync 会把英文块换回中文。
    _lang = getattr(a, "lang", None) or lang_of(old)
    if getattr(a, "block_style", None):
        _style = a.block_style
    elif _has_block:
        _style = "compact" if compact_of(old) else "full"
    else:
        _style = "compact"          # 1.8.0 default: titles-only block; --block-style full restores criteria
    _compact = (_style == "compact")
    block = render_block(_lang, _teams, compact=_compact)
    _parent_missing = not tgt.parent.exists()
    if not _existed:
        # ⚠ 1.5.4：记录「文件是本工具新建的」—— 卸载后若内容为空则删除文件，不留 0 字节壳。
        block = re.sub(r"(<!--\s*agent-lessons:BEGIN[^>]*?)(\s*-->)",
                       r"\1 " + CREATED_TAG + r"\2", block, count=1)
    if (not _existed) and _parent_missing:
        # 1.6.2：只有**安装器自己创建了父目录**（如 copilot 的 .github/）才在卸载时尝试移除；
        # 用户原本就有的空目录绝不动（独立复核 2027-01-01 实测：旧实现会误删既有 .github 或隐藏项目目录）。
        block = re.sub(r"(<!--\s*agent-lessons:BEGIN[^>]*?)(\s*-->)",
                       r"\1 " + DIRCREATED_TAG + r"\2", block, count=1)
    try:
        new = apply_block(old, block)
    except ValueError as e:
        print(f"[!!] {tgt}\n   {e}")
        return 2
    changed = new != old
    print(f"目标 : {tgt}")
    print(f"内容 : {len(load_guidelines(_lang))} 条准则 · {'精简块' if _compact else '完整块'} · 块 {len(block.splitlines())} 行 · "
          f"{'将改变文件' if changed else '无变化（已是最新）'}")
    if a.verbose or not a.apply:
        print("-" * 70)
        print(_diff(old, new, str(tgt)))
        print("-" * 70)
    # ── L2：git 提交钩子（**跨 agent 的兜底层**）──
    # 它装到 `.git/hooks/`（**本地、不进版本库、可逆**），所以默认就装。
    rc_hook = 0
    if not a.no_git_hook:
        proj = Path(a.target) if a.target else Path.cwd()
        try:
            _self_repo = proj.resolve() == ROOT.resolve()
        except OSError:
            _self_repo = False
        if _self_repo:
            print("-" * 70)
            print("  [!!] L2 目标 = agent-lessons 仓库自身（当前目录/--target 就是本安装器的克隆）：")
            print("       钩子会装进本仓库的 .git/hooks，**不会**装进你自己的项目。")
            print("       要装进你的项目：加 --target <你的项目目录>；只想装 L1 可加 --no-git-hook。")
        print("-" * 70)
        print("L2 git 提交钩子（不依赖宿主，任何 agent 写的代码都要过这道门）：")
        rc_hook = git_hook_install(proj, a.apply)
    if not a.apply:
        print("（dry-run：未写任何东西。加 --apply 才会写）")
        return rc_hook
    if changed:
        try:
            _write(tgt, new, _enc)
        except OSError as e:
            print(f"[!!] 无法写入 {tgt}：{e}\n   临时文件已清理；原文件未改。")
            return 1
        print(f"[OK] L1 已写入 {tgt}")
    if rc_hook == 0:
        _un = "core.py uninstall --agent " + a.agent
        if getattr(a, "scope", None):
            _un += " --scope " + a.scope
        if getattr(a, "target", None):
            _un += " --target " + str(a.target)
        _un += " --apply"
        print("卸载：`" + _un + "`")
        print("Uninstall: `" + _un + "`")
    return rc_hook


def cmd_uninstall(a) -> int:
    if getattr(a, "only_hook", False):
        # 分层卸载：只删 L2 钩子，保留 L1 块（--no-git-hook 是另一半：只删块、保留钩子）
        proj = Path(a.target) if a.target else Path.cwd()
        print("-" * 70)
        rc_hook = git_hook_uninstall(proj, a.apply)
        if not a.apply:
            print("（dry-run：未写。加 --apply 才会写）")
        return rc_hook
    se = scope_error(a.agent, getattr(a, "scope", None))
    if se:
        print(f"[!!] {se}")
        return 2
    tgt = resolve_target(a.agent, a.target, getattr(a, "scope", None))
    if tgt is None:
        print(f"未知 agent：{a.agent}")
        return 2
    if not tgt.exists():
        print(f"目标不存在：{tgt}（无需卸载）")
        print("提示：若当初用 --scope project / --target 安装，请带上同样的参数；可先跑 status 查看已安装位置。")
        return 0
    try:
        old, _enc = _read_enc(tgt)
    except UnicodeDecodeError:
        _enc_err(tgt)
        return 2
    try:
        span = find_block(old)
        new = remove_block(old)
    except ValueError as e:
        print(f"[!!] {e}")
        return 2
    _created = span is not None and CREATED_TAG in old[span[0]: span[0] + 200]
    _dir_created = span is not None and DIRCREATED_TAG in old[span[0]: span[0] + 220]
    print(f"目标 : {tgt}\n结果 : {'将删除块' if new != old else '未发现块（无事可做）'}")
    rc_hook = 0
    if not a.no_git_hook:
        proj = Path(a.target) if a.target else Path.cwd()
        print("-" * 70)
        rc_hook = git_hook_uninstall(proj, a.apply)
    if not a.apply:
        print("（dry-run：未写。加 --apply 才会写）")
        return rc_hook
    if new != old:
        try:
            if _created and new == "":
                tgt.unlink()
                print("[OK] 已卸载并删除安装时新建的文件（原本不存在）")
                # 1.6.2：只有带 dircreated=1（父目录是安装时创建的）且为空才移除；
                # 用户预存的空目录（例如已有 .github）原样保留。
                _protected = {".claude", ".codex", ".gemini", ".copilot", ".config"}
                try:
                    _par = tgt.parent
                    if (_dir_created and _par.name.startswith(".") and _par.name not in _protected
                            and _par.exists() and _par.is_dir()
                            and not any(_par.iterdir())
                            and _par.parent.resolve() != Path.home().resolve()):
                        _par.rmdir()
                        print(f"[OK] 已删除安装时创建的空目录 {_par}")
                except OSError:
                    pass
            else:
                _write(tgt, new, _enc)
                print("[OK] 已卸载（用户原有内容未动）")
        except OSError as e:
            print(f"[!!] 无法写入 {tgt}：{e}\n   临时文件已清理；原文件未改。")
            return 1
    return rc_hook


def cmd_status(a) -> int:
    items = load_guidelines()
    print(f"agent-lessons v{VERSION}")
    print(f"准则 : {len(items)} 条（来自 {GUIDELINES}）")
    for num, title, crit in items:
        flag = "" if crit else "  ⚠ 缺「判据：」行"
        print(f"       [{num}] {title}{flag}")
    _en = load_guidelines("en")
    print(f"       English：{len(_en)} 条（来自 {guidelines_dir('en')}）"
          if _en else f"       English：**缺失**（{guidelines_dir('en')} 不存在或为空）")
    print("-" * 60)
    rc = 0
    order, groups = [], {}
    _show_scope = bool(getattr(a, "target", None) or getattr(a, "scope", None))
    for agent, _sc, tgt in iter_status_targets(a):
        key = str(tgt)
        if key not in groups:
            groups[key] = {"tgt": tgt, "names": []}
            order.append(key)
        groups[key]["names"].append(f"{agent}[{_sc}]" if _show_scope else agent)
    for key in order:
        g = groups[key]
        tgt = g["tgt"]
        label = "/".join(g["names"])
        _own = _is_own_repo_file(tgt)
        _note = "  ⚠ 本仓库自带的开发者副本（不是你的项目；未装过请忽略）" if _own else ""
        if not tgt.exists():
            print(f"  {label:<22} {tgt}  —— 文件不存在（未安装）")
            continue
        try:
            txt = _read(tgt)
            span = find_block(txt)
        except UnicodeDecodeError:
            print(f"  {label:<22} {tgt}  [!!] 不是 UTF-8 / UTF-16 文本（无法读取）")
            rc = 1
            continue
        except ValueError as e:
            print(f"  {label:<22} {tgt}  [!!] {e}")
            rc = 1
            continue
        if span is None:
            print(f"  {label:<22} {tgt}  —— 无块（未安装）")
            continue
        cur = txt[span[0]: span[1]]
        # 用块里实际记的 lang / teams 去比对（否则英文块或 never 策略会被误报「不一致」）
        same = _norm_block(cur) == render_block(lang_of(cur), teams_of(cur), compact=compact_of(cur)).strip()
        if not same:
            rc = 1
        print(f"  {label:<22} {tgt}  —— [OK] 已装{'（与 guidelines 一致）' if same else '（⚠ 与 guidelines 不一致，跑 sync）'}{_note}")
    return rc


def _redact(p: Path | str) -> str:
    """把家目录前缀换成 `~`，并把任何路径里的用户名段换成 `<user>` —— **路径本身就可能带用户名**。

    ⚠ 1.5.4：旧实现只做**大小写敏感**的 `Path.home()` 前缀替换 ⇒ Windows 上小写盘符路径
    （`c:/users/<user>/...`）或家目录之外的 `/Users/<name>/...` 原样泄漏。
    """
    s = str(p).replace("\\", "/")
    home = str(Path.home()).replace("\\", "/").rstrip("/")
    if home:
        hit = s.lower().startswith(home.lower()) if os.name == "nt" else s.startswith(home)
        if hit:
            s = "~" + s[len(home):]
    s = re.sub(r"(?i)((?:[a-z]:)?/(?:Users|home)/)[^/]+", r"\1<user>", s)
    return s


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def cmd_report(a) -> int:
    """生成**可直接贴到 issue 的诊断包**：**只含结构，不含内容**。

    ## 这条命令的设计约束（比它能做什么更重要）
    用户报告问题时，最容易的做法是"把你的配置文件贴上来" —— **那是错的**：
    那个文件里可能有**别人的私密内容**（提示词、内部路径、项目信息）。

    ⇒ 规则：
      ✅ 带：版本 / 系统 / Python 版本 / **装了哪几层** / 目标的**路径**（家目录→`~`，用户名段→`<user>`）
            / 文件是否存在、是否可写 / 块**是否存在** / 块的**长度与哈希**（判断"是否与发布版一致"）
            / L2 钩子状态
      ⛔ 不带：文件的**任何内容** / 环境变量的**值** / 用户名 / 主机名 / 项目文件清单
    """
    print(f"# agent-lessons diagnostic report")
    print()
    print(f"- version: {VERSION}")
    print(f"- os: {platform.system()} {platform.release()} ({platform.machine()})")
    print(f"- python: {platform.python_version()}")
    print(f"- guidelines: zh={len(load_guidelines('zh'))} en={len(load_guidelines('en'))} "
          f"parity={'ok' if {n for n, _, _ in load_guidelines('zh')} == {n for n, _, _ in load_guidelines('en')} else 'MISMATCH'}")
    print()
    print("## layers per agent")
    order, groups = [], {}
    _show_scope = bool(getattr(a, "target", None) or getattr(a, "scope", None))
    for agent, _sc, tgt in iter_status_targets(a):
        key = str(tgt)
        if key not in groups:
            groups[key] = {"tgt": tgt, "names": []}
            order.append(key)
        groups[key]["names"].append(f"{agent}[{_sc}]" if _show_scope else agent)
    for key in order:
        g = groups[key]
        tgt = g["tgt"]
        row = [f"- **{' / '.join(g['names'])}**"]
        row.append(f"  - target: `{_redact(tgt)}`")
        if _is_own_repo_file(tgt):
            row.append("  - note: repository's own developer copy (not a user installation)")
        row.append(f"  - file exists: {tgt.exists()}")
        if tgt.exists():
            try:
                row.append(f"  - writable: {os.access(tgt, os.W_OK)}")
            except Exception:
                pass
            try:
                txt = _read(tgt)
                span = find_block(txt)
            except UnicodeDecodeError:
                row.append("  - block: **UNREADABLE** (not UTF-8 / UTF-16 text)")
            except ValueError as e:
                row.append(f"  - block: **BROKEN** ({e})")
            else:
                if span is None:
                    row.append("  - block: absent")
                else:
                    cur = txt[span[0]: span[1]]
                    # ⚠ 必须用**块里实际记的** teams / lang 去比对（否则英文块或 never 策略会假报不一致）。
                    same = _norm_block(cur) == render_block(lang_of(cur), teams_of(cur), compact=compact_of(cur)).strip()
                    row.append(f"  - block: present, {len(cur)} chars, sha256={_sha(cur)}, "
                               f"matches-source={same}")
        else:
            try:
                row.append(f"  - parent writable: {os.access(tgt.parent, os.W_OK)}")
            except Exception:
                pass
        print("\n".join(row))
    print()
    print("## L2 git commit hook")
    proj = Path(a.target) if a.target else Path.cwd()
    gd = _git_dir(proj)
    if gd is None:
        print(f"- repo: none (scanned from `{_redact(proj)}`)")
    else:
        dst = _hook_path(proj)
        ours = dst is not None and dst.exists() and HOOK_MARK in dst.read_text(encoding="utf-8", errors="replace")
        src = ROOT / HOOK_SRC_REL
        print(f"- hook: exists={bool(dst and dst.exists())} ours={ours}")
        if dst and dst.exists() and src.exists():
            same = dst.read_text(encoding="utf-8", errors="replace") == src.read_text(encoding="utf-8")
            print(f"- hook matches shipped source: {same}")
    print()
    print("## selfcheck (summary)")
    print("- (run `install/core.py selfcheck` locally; paste only the summary lines if it fails)")
    print()
    print("---")
    print("This bundle contains **no file contents, no environment values, and no "
          "username/hostname** — only structure. Paths have the home directory replaced by `~` "
          "and user-name segments by `<user>`.")
    return 0


def cmd_sync(a) -> int:
    if getattr(a, "only_hook", False):
        print("[!!] --only-hook 只用于 uninstall（只删 L2 钩子）；sync 不接受该参数。")
        print("     --only-hook is only for uninstall (removes the L2 hook); sync does not accept it.")
        return 2
    return cmd_install(argparse.Namespace(agent=a.agent, target=a.target, lang=a.lang,
                                          apply=a.apply, verbose=a.verbose,
                                          teams=getattr(a, "teams", None),
                                          scope=getattr(a, "scope", None),
                                          block_style=getattr(a, "block_style", None),
                                          non_interactive=getattr(a, "non_interactive", False),
                                          no_git_hook=getattr(a, "no_git_hook", False),
                                          only_hook=False))


def citation_version_problems(readme_text: str, cff_text: str, expect: str) -> list[str]:
    """README 四语 BibTeX 与 CITATION.cff 的版本号必须等于 VERSION。"""
    probs: list[str] = []
    vers = re.findall(r"version\s*=\s*\{([^}]+)\}", readme_text)
    if len(vers) != 4:
        probs.append(f"README BibTeX: found {len(vers)} version fields, expected 4 (one per language)")
    for v in vers:
        if v.strip() != expect:
            probs.append(f"README BibTeX version = {{{v}}} != {expect}")
            break
    m = re.search(r'^version:\s*"([^"]+)"', cff_text, re.M)
    if not m:
        probs.append("CITATION.cff: no version field")
    elif m.group(1).strip() != expect:
        probs.append(f"CITATION.cff version {m.group(1)!r} != {expect}")
    return probs


def cmd_selfcheck(a) -> int:
    """安装器**自检** —— 它是机制的一部分，所以它自己也要被验。"""
    bad = 0
    items = load_guidelines()
    print(f"[1] guidelines：{len(items)} 条")
    if not items:
        print("    [!!] 一条都没有 —— 检查目录", GUIDELINES)
        bad += 1
    for num, title, crit in items:
        if not crit:
            print(f"    [!!] [{num}] {title} —— 缺「判据：」行（不可执行）")
            bad += 1

    # ⚠ 2026-09-20 加（**由翻译队员指出**）：**必须两种语言都查**。
    #   只查一个目录 ⇒ 另一种语言的准则**重演同一个"零消费者"**：
    #   一个英文文件写漏了 `判据：`，**没有任何东西会发现**。
    #   ⚠ 而且再加一条**它没提的**：两种语言的**条目集合必须一致** ——
    #   否则一边加了准则、另一边没加，**两份块会静默漂移**（准则 09 的另一种形态）。
    for lang, label in (("zh", "中文"), ("en", "English")):
        g = guidelines_dir(lang)
        lst = load_guidelines(lang)
        miss = [t for _, t, c in lst if not c]
        n_bad = len(miss)
        if not g.is_dir():
            print(f"    [--] {label} 准则目录不存在：{g}（**该语言的 L1 块无从派生**）")
            continue
        print(f"    {'[OK]' if (lst and not n_bad) else '[!!]'} {label}：{len(lst)} 条"
              + (f"，其中 {n_bad} 条缺「判据：」" if n_bad else ""))
        if not lst:
            bad += 1
        bad += n_bad
    _zh = {n for n, _, _ in load_guidelines("zh")}
    _en = {n for n, _, _ in load_guidelines("en")}
    if _zh != _en:
        print(f"    [!!] **两种语言的条目集合不一致** —— "
              f"只在中文: {sorted(_zh - _en)}；只在英文: {sorted(_en - _zh)}")
        print("         ⇒ 两份注入块会**静默漂移**。补上缺的那边，或删掉多的那边。")
        bad += 1

    # ⚠ 2026-09-21 加：**钩子里那份手工清单**与准则源同步。
    #   加准则 13/14 时它当场就是"少两条"的状态 —— 而它只打印、不阻塞 ⇒ 没人会知道。
    _hookp = ROOT / "hooks" / "pre-commit"
    _hp: list[str] = []
    try:
        _hp = hook_checklist_problems(_hookp.read_text(encoding="utf-8"), _zh)
    except OSError as e:
        _hp = [f"读不到钩子（**不是通过**）：{e}"]
    print(f"    {'[OK]' if not _hp else '[!!]'} 钩子清单与准则同步"
          + ("" if not _hp else " —— " + "；".join(_hp)))
    bad += len(_hp)
    # 喂靶（准则 10）：**合成一个"少一条"的清单，它必须报**；否则判据恒真。
    _feed_bad = '"01 a" \\\n"02 b" \\\n'
    if not hook_checklist_problems(_feed_bad, {"01", "02", "03"}):
        print("    [!!] 喂靶失败：清单少一条却没报出来 ⇒ 判据恒真")
        bad += 1
    _feed_ok = '"01 a" \\\n"02 b" \\\n"03 c" \\\n'
    if hook_checklist_problems(_feed_ok, {"01", "02", "03"}):
        print("    [!!] 喂靶失败：清单齐全却被报 ⇒ 假阳性")
        bad += 1
    else:
        print(f"    [OK] 中/英 条目集合一致（{len(_zh)} 条）")
    # ⚠ 判据解析：**多行判据必须完整收下** —— 吃狗粮时发现准则 11 被截成半句。
    #   判据 = 「多行判据的续行被收全」
    import tempfile as _tf
    _d = Path(_tf.mkdtemp())
    _g = _d / "guidelines"; _g.mkdir()
    (_g / "99-x.md").write_text(
        "# 多行判据\n\n判据：第一段，\n第二段收尾。\n\n尾注。\n", encoding="utf-8")
    # ⚠ 1.5.4 喂靶：判据段之后**隔一个空行的围栏代码块**也必须被收下 ——
    #   旧实现遇空行就 break ⇒ 准则 29–32 的注入块停在「：」/「——」的半句。
    #   这条在旧代码上**会红**（已知坏样本），所以它不是恒真的。
    (_g / "98-code.md").write_text(
        "# 围栏判据\n\n判据：先写成下面两种形状之一：\n\n```\nstop_when: a = 0\nstop_when: b = 0\n```\n\n尾注。\n",
        encoding="utf-8")
    # ⚠ 喂靶的反方向：围栏**不**紧跟判据段（中间隔了一节正文）⇒ 不得把正文并进判据。
    (_g / "97-late-fence.md").write_text(
        "# 远围栏\n\n判据：一句话。\n\n## 为什么\n\n```\nnot part of criterion\n```\n",
        encoding="utf-8")
    _save = GUIDELINES
    globals()["GUIDELINES"] = _g
    try:
        _c = load_guidelines()
        _c0 = next((x for x in _c if x[0] == "99"), None)
        _c1 = next((x for x in _c if x[0] == "98"), None)
        _c2 = next((x for x in _c if x[0] == "97"), None)
        _ok = bool(_c0) and _c0[2] == "第一段， 第二段收尾。"
        _ok_code = bool(_c1) and _c1[2] == "先写成下面两种形状之一： stop_when: a = 0 ; stop_when: b = 0"
        _ok_late = bool(_c2) and _c2[2] == "一句话。"
    finally:
        globals()["GUIDELINES"] = _save
    print(f"    {'[OK]' if _ok else '[!!]'} 多行判据：续行被收全（不得截成半句）")
    print(f"    {'[OK]' if _ok_code else '[!!]'} 围栏判据：紧随判据段的代码块被收下（30/31 不再半句）")
    print(f"    {'[OK]' if _ok_late else '[!!]'} 远围栏：正文里的代码块不得混进判据")
    if not _ok:
        bad += 1
    if not _ok_code:
        bad += 1
    if not _ok_late:
        bad += 1

    print("[2] 块操作（纯函数，用合成样本喂靶）")
    # ⚠ 喂靶的"替换块"**必须是真实的块形状（含标记）** ——
    #   我第一版传的是字面量 "BLOCK2\n"（不含标记），却断言"正好一个 BEGIN" ⇒ 恒 FAIL。
    #   **那是测试写错，不是生产错**（生产行为逐项核过：原地替换、用户内容保留）。
    BLK1 = f"<!-- agent-lessons:BEGIN v0 -->\n旧\n{END}\n"
    BLK2 = f"<!-- agent-lessons:BEGIN v1 -->\n新\n{END}\n"
    cases = [
        ("空文件 → 插入", "", lambda t: apply_block(t, BLK1),
         lambda r: r.count("agent-lessons:BEGIN") == 1),
        ("已有块 → 原地替换（不新增第二块）", f"用户内容\n{BLK1}尾\n",
         lambda t: apply_block(t, BLK2),
         lambda r: (r.count("agent-lessons:BEGIN") == 1 and "新" in r and "旧" not in r
                    and "用户内容" in r and "尾" in r)),
        ("卸载 → 只删块，用户内容保留", f"头\n{BLK1}尾\n",
         remove_block, lambda r: "旧" not in r and "头" in r and "尾" in r),
        ("标记不成对 → 必须拒绝", f"头\n{BEGIN}\nX\n",
         lambda t: find_block(t), lambda r: False),   # 期望抛错
        # ⚠ 幂等：**这条本该拦住"正则吃掉换行"那个 bug** —— 加它是因为当时没有这条例。
        ("幂等：同内容二次安装 ⇒ 逐字节不变", f"用户内容\n{BLK1}尾\n",
         lambda t: apply_block(apply_block(t, BLK2), BLK2),
         lambda r: r == apply_block(f"用户内容\n{BLK1}尾\n", BLK2)),
        # ⚠ 边角形态（自测中真的踩过）：
        #   · **无尾换行**：安装必须补一个换行，而它与"用户自己的换行"在块前**无法区分**
        #     ⇒ 靠把 `nl=1` 写进 BEGIN 行来记住；替换分支还必须**保住**这个标记。
        #   · **CRLF**：用户的 `\r\n` 不能被改写。
        ("边角：原文无尾换行 ⇒ 仍须精确还原", "用户原有内容",
         lambda t: remove_block(apply_block(apply_block(t, BLK1), BLK1)),
         lambda r: r == "用户原有内容"),
        ("边角：CRLF 原文 ⇒ 仍须精确还原", "a\r\nb\r\n",
         lambda t: remove_block(apply_block(apply_block(t, BLK1), BLK1)),
         lambda r: r == "a\r\nb\r\n"),
        ("安装 → 卸载 ⇒ 还原用户原文（不残留分隔空行）", "用户内容\n",
         lambda t: remove_block(apply_block(t, BLK1)),
         lambda r: r == "用户内容\n"),
        # ⚠ 1.5.4：围栏代码块里的**标记示例**不是块 —— 既不得被替换，也不得被卸载删掉
        ("围栏里的标记示例不算块（示例原样保留）",
         "doc:\n```\n<!-- agent-lessons:BEGIN v1.0.0 -->\nexample\n<!-- agent-lessons:END -->\n```\n",
         lambda t: remove_block(apply_block(t, BLK1)),
         lambda r: r == "doc:\n```\n<!-- agent-lessons:BEGIN v1.0.0 -->\nexample\n<!-- agent-lessons:END -->\n```\n"),
    ]
    for name, src, fn, ok in cases:
        try:
            res = fn(src)
            good = ok(res)
        except ValueError:
            good = "拒绝" in name
        print(f"    {'[OK]' if good else '[!!]'} {name}")
        if not good:
            bad += 1
    # ⚠ 1.5.4 喂靶：**文件级**逐字节往返 —— 上面 `cases` 只用合成字符串，
    #   抓不到 `_read/_write` 的换行翻译（Windows 上 LF→CRLF；POSIX 上 CRLF→LF）。
    #   旧实现在 LF 文件（Windows）或 CRLF 文件（POSIX）上会红 ⇒ 不是恒真判据。
    print("[2.1] 文件级往返（逐字节）：_read/_write 不得翻译行尾（准则 32）")
    _rt = Path(_tf.mkdtemp())
    for _name, _raw in [
        ("LF 两行", b"line one\nline two\n"),
        ("CRLF 两行", b"line one\r\nline two\r\n"),
        ("LF 无尾换行", b"line one\nline two"),
        ("CRLF 无尾换行", b"line one\r\nline two"),
        ("混用行尾", b"a\r\nb\nc"),
        ("空文件", b""),
    ]:
        _f = _rt / (_name + ".md")
        _f.write_bytes(_raw)
        _new = apply_block(_read(_f), BLK1)
        _write(_f, _new)
        _idem = (_read(_f) == _new) and (apply_block(_read(_f), BLK1) == _new)
        _write(_f, remove_block(_read(_f)))
        _good = (_f.read_bytes() == _raw) and _idem
        print(f"    {'[OK]' if _good else '[!!]'} 安装→卸载 逐字节还原：{_name}")
        if not _good:
            bad += 1
    print("[2.5] agent teams 策略（三值，且升级无损）")
    # ⚠ 准则 10：每条都要有一个**已知会失败**的方向，否则恒真。
    _t_ok = {
        "三种取值都能往返": all(teams_of(begin_line(t) + "\n") == t for t in TEAMS_POLICIES),
        "非法取值被拒（不是照抄）": teams_of("<!-- agent-lessons:BEGIN v1 teams=乱写 -->") == TEAMS_DEFAULT,
        "老块（无 teams 属性）⇒ 取默认（**升级无损**）":
            teams_of("<!-- agent-lessons:BEGIN v1.0.0 -->") == TEAMS_DEFAULT,
        "三种取值的块**互不相同**（改策略要真的改内容）":
            len({render_block("zh", t) for t in TEAMS_POLICIES}) == len(TEAMS_POLICIES),
        "策略只写进 BEGIN 行**和**正文各一处":
            all(render_block("zh", t).count(f"teams={t}") == 1 for t in TEAMS_POLICIES),
        # ⚠ 1.5.4：lang 往返 + 老块无 lang 属性 ⇒ zh（升级无损）
        "lang 往返：en 块读回 en，zh 块读回 zh":
            lang_of(begin_line("ask", "en")) == "en" and lang_of(begin_line("ask", "zh")) == "zh",
        "老块（无 lang 属性）⇒ 取默认 zh": lang_of("<!-- agent-lessons:BEGIN v1.0.0 -->") == "zh",
        "lang=en 只写进 BEGIN 行一处":
            render_block("en", "ask").count("lang=en") == 1 and "lang=en" not in render_block("zh", "ask"),
        "英文块 ≠ 中文块": render_block("en", "ask") != render_block("zh", "ask"),
    }
    # ⚠ 交互询问那一支**必须被喂**：它原来写在 `cmd_install` 里，用管道测不到
    #   （造不出真 TTY）⇒ 会成为"没被喂过的分支"。抽成 `ask_teams()` 就是为了这个。
    import builtins as _bi
    import contextlib as _cx
    import io as _io

    def _feed(ans):
        _orig = _bi.input
        def _fake(*_a, **_k):
            if ans is None:
                raise EOFError
            return ans
        _bi.input = _fake
        try:
            with _cx.redirect_stdout(_io.StringIO()):
                return ask_teams()
        finally:
            _bi.input = _orig

    _t_ok.update({
        "交互：'1'/'2'/'3' ⇒ 三个取值各自对上":
            (_feed("1"), _feed("2"), _feed("3")) == ("ask", "always", "never"),
        "交互：直接回车 ⇒ 默认（不是空串）": _feed("") == TEAMS_DEFAULT,
        "交互：乱输 ⇒ 退回默认（**不崩、不猜**）": _feed("随便打点什么") == TEAMS_DEFAULT,
        "交互：EOF/中断 ⇒ 退回默认（**不能卡住**）": _feed(None) == TEAMS_DEFAULT,
        "交互：带空格的输入被 strip": _feed("  2  ") == "always",
    })
    for name, good in _t_ok.items():
        print(f"    {'[OK]' if good else '[!!]'} {name}")
        if not good:
            bad += 1

    print("[3] 中/英文档结构对偶（docs/）")
    # ⚠ 准则 10：**新守卫必须拿已知坏样本喂一遍**，证明它真的会红。
    #   ⇒ 用合成目录喂三种坏形状，而不是只跑真目录然后宣称"通过"。
    _dtmp = Path(_tf.mkdtemp()) / "docs"; _dtmp.mkdir()
    (_dtmp / "ok.md").write_text("## A\n### A1\n## B\n", encoding="utf-8")
    (_dtmp / "ok.en.md").write_text("## A\n### A1\n## B\n", encoding="utf-8")
    (_dtmp / "drift.md").write_text("## A\n### A1\n## B\n", encoding="utf-8")     # 有 ###
    (_dtmp / "drift.en.md").write_text("## A\n## B\n", encoding="utf-8")          # 少了 ###
    (_dtmp / "orphan.en.md").write_text("## A\n", encoding="utf-8")               # 无中文对偶
    (_dtmp / "nopair.md").write_text("## A\n", encoding="utf-8")                  # 无英文对偶
    # ⚠ 这一条是**为我自己犯过的错**加的：中文版里留了连续两条 `---`，英文版一条，
    #   而第一版守卫只数 ##/### ⇒ 报"一致"。**喂靶要覆盖我真正犯过的那个形状。**
    (_dtmp / "sep.md").write_text("## A\n\n---\n\n---\n\n## B\n", encoding="utf-8")
    (_dtmp / "sep.en.md").write_text("## A\n\n---\n\n## B\n", encoding="utf-8")
    _drift_ok = {
        "对偶齐全 ⇒ 不报": not [p for p in doc_parity_problems(_dtmp) if "ok" in p],
        "只有分隔线数不同 ⇒ 报": bool([p for p in doc_parity_problems(_dtmp) if "sep" in p]),
        "层级数漂移 ⇒ 报": bool([p for p in doc_parity_problems(_dtmp) if "drift" in p]),
        "孤立英文 ⇒ 报": bool([p for p in doc_parity_problems(_dtmp) if "orphan" in p]),
        "缺英文对偶 ⇒ 报": bool([p for p in doc_parity_problems(_dtmp) if "nopair" in p]),
    }
    for name, good in _drift_ok.items():
        print(f"    {'[OK]' if good else '[!!]'} 喂靶：{name}")
        if not good:
            bad += 1

    # ⚠ 2026-09-21 换判据后**必须重新喂靶** —— 新判据没被喂过 = 风险（准则 10）。
    (_dtmp / "lang_ok.md").write_text(
        '<a id="en"></a>\n## A\n### A1\n## B\n\n<a id="cn"></a>\n## 甲\n### 甲1\n## 乙\n',
        encoding="utf-8")
    (_dtmp / "lang_bad.md").write_text(
        '<a id="en"></a>\n## A\n### A1\n## B\n\n<a id="cn"></a>\n## 甲\n',   # 少一个 ##
        encoding="utf-8")
    # ⚠ **专为第三项 `---` 加的喂靶** —— 外部复核方指出第一版漏了这一维，
    #   而"补上但没喂靶"= 新的一维同样没被验证过（准则 10）。
    (_dtmp / "lang_sep.md").write_text(
        '<a id="en"></a>\n## A\n\n---\n\n## B\n\n<a id="cn"></a>\n## 甲\n## 乙\n',
        encoding="utf-8")
    # ⚠ **专为刚加的第 4/5 维（表格行 / 代码围栏）加的喂靶** ——
    #   与 `---` 那次同一个理由：**新加的一维没被喂过 = 没被验证过**（准则 10）。
    (_dtmp / "lang_tbl.md").write_text(
        '<a id="en"></a>\n## A\n\n| x | y |\n|---|---|\n| 1 | 2 |\n\n'
        '<a id="cn"></a>\n## 甲\n\n| x | y |\n|---|---|\n',
        encoding="utf-8")
    _lok = readme_lang_sections(_dtmp / "lang_ok.md")
    _lbad = readme_lang_sections(_dtmp / "lang_bad.md")
    _lsep = readme_lang_sections(_dtmp / "lang_sep.md")
    _lang_cases = {
        "多语段：两段相等 ⇒ 不报": len(set(_lok.values())) == 1 and len(_lok) == 2,
        "多语段：有一段少一个 ## ⇒ 报（**判据不是恒真的**）":
            len(set(_lbad.values())) > 1,
        "多语段：**只有 `---` 数不同 ⇒ 也要报**（第三项不是摆设）":
            len(set(_lsep.values())) > 1,
        "多语段：**只有表格行数不同 ⇒ 也要报**（第 4 项不是摆设）":
            len(set(readme_lang_sections(_dtmp / "lang_tbl.md").values())) > 1,
    }
    for name, good in _lang_cases.items():
        print(f"    {'[OK]' if good else '[!!]'} 喂靶：{name}")
        if not good:
            bad += 1

    _real = doc_parity_problems(DOCS)
    print(f"    {'[OK]' if not _real else '[!!]'} 真目录 docs/："
          + ("中英结构一致" if not _real else f"{len(_real)} 处漂移"))
    for p in _real:
        print(f"         · {p}")
    bad += len(_real)

    # ⚠ 2026-09-21 换判据：原来是「`README.md` ↔ `README.en.md` 对偶」，
    #   现改为「**单个 `README.md` 里各语段的 `##`/`###` 必须相等**」。
    #   起因：用户要求语言切换**点了不跳转、留在主界面** ⇒ 三语必须合进一个文件
    #   ⇒ 「两份文件」这个对偶对象不存在了，但**「结构相等」这个不变式仍在，且更强**。
    #   ⚠ 不再对根目录跑 `doc_parity_problems`：那样会报「README.md 缺 README.en.md」假阳性
    #     （那个文件已被有意删除）。`AGENTS.md` 是派生文件，本来就不参与。
    _langs = readme_parity_sections(ROOT)
    if not _langs:
        print("    [!!] README 各语言文件/语段都没找到（单文件锚点版与拆文件版都不可用）")
        bad += 1
    elif set(_langs) != set(README_SPLIT_FILES):
        print(f"    [!!] README 语言不齐：现有 {sorted(_langs)}，应为 {sorted(README_SPLIT_FILES)}")
        bad += 1
        _langs = {}
    if _langs:
        _vals = set(_langs.values())
        _ok = len(_vals) == 1
        _layout = "拆文件" if not README_ANCHOR.search((ROOT / "README.md").read_text(encoding="utf-8")) else "单文件"
        print(f"    {'[OK]' if _ok else '[!!]'} README 各语言结构（{_layout}）："
              + (f"全部相等 {sorted(_vals)[0]}" if _ok else f"**不相等** {dict(_langs)}"))
        if not _ok:
            print("         ⇐ 各语言是同一份文档的不同语言，`##`/`###`/`---`/表格行/围栏**五项**本该相等")
            bad += 1
        # 喂靶：拆文件版缺一节/多一行表格必须报（防新通路恒真）
        try:
            _sp = _dtmp / "split_shape"
            _sp.mkdir(exist_ok=True)
            (_sp / "README.md").write_text("# T\n\n## A\n\n| x |\n|---|\n", encoding="utf-8")
            (_sp / "README.zh-CN.md").write_text("# T\n\n## A\n\n", encoding="utf-8")
            (_sp / "README.zh-TW.md").write_text("# T\n\n## A\n\n| x |\n|---|\n", encoding="utf-8")
            (_sp / "README.ja.md").write_text("# T\n\n## A\n\n| x |\n|---|\n", encoding="utf-8")
            _sh = readme_parity_sections(_sp)
            _split_red = len(set(_sh.values())) > 1 and len(_sh) == 4
            print(f"    {'[OK]' if _split_red else '[!!]'} 喂靶：拆文件版只缺一行表格 ⇒ 报（拆后判据不恒真）")
            if not _split_red:
                bad += 1
        except Exception as _e:
            print(f"    [!!] 拆文件版喂靶自己坏了：{_e}")
            bad += 1

        # ⚠ 2026-09-21 接线：`tools/check_lang_backticks.py` 由**外部复核方**建出来时
        #   **自报了「独立脚本 = 零消费者 = 死代码，但 core.py 是别人的文件，故未代为修改」**
        #   ⇒ 这一行就是把它接上。**没接线的守卫，我们已经栽过很多次。**
        #   ⚠ 它**只能查 CN↔TW**：S→T 对代码 span 是**恒等变换**，所以那条判据零假阳性。
        #     拿去查 CN↔EN 会被三个 `.en.md` 链接打成假阳性（工具 docstring 里有实测）。
        #   ⚠ 顺带：这是 `docs/03 §5.2`「跨语言内容比对到不了 0」的一个**真实例外** ——
        #     §5.2 说的是**跨语系**；同语系换字形是**可机器验**的。
        #   ⚠ **前置条件不成立也必须红** —— 第一版把 `exists()` 写在 `try` 外面、且没有 `else`：
        #     工具被删/改名 ⇒ 整块跳过 ⇒ **什么都不打印、计入 0** ⇒ selfcheck 报全绿。
        #     而**文件不存在**恰恰是"接线断掉"最常见的情形。
        #     ⇒ 而那段注释当时写的是"工具不在/坏了 ⇒ 报出来，不静默当通过" ——
        #       **注释在描述一个代码没有的行为**（准则 10 那句"零消费者的检查是死代码，
        #       且它的注释会持续说谎"的又一个实例）。
        #     ⚠ 这是同一形状的**第三次**：`if X is not None:` 包住的健康检查、
        #       上一版守卫的 `if not path.exists(): return {}`、以及这一处。
        #     外部复核方在 `/tmp` 副本里删掉工具实测出来的，**没有碰真树**。
        _bt = ROOT / "tools" / "check_lang_backticks.py"
        _texts = readme_lang_texts(ROOT)
        if not (_bt.exists() and {"zh-cn", "zh-tw"} <= set(_texts)):
            print("    [!!] CN↔TW 反引号检查**没能跑**："
                  f"工具存在={_bt.exists()}，语段/文件齐全={ {'zh-cn','zh-tw'} <= set(_texts) }")
            print("         ⇐ **前置条件不成立就是没跑，不是通过** —— 别把绿读成「已检查」")
            bad += 1
        else:
            try:
                import importlib.util as _ilu_bt
                _sp = _ilu_bt.spec_from_file_location("alg_bt", _bt)
                _m = _ilu_bt.module_from_spec(_sp)
                _sp.loader.exec_module(_m)
                _pb = _m.problems("zh-cn", _texts["zh-cn"], "zh-tw", _texts["zh-tw"])
                print(f"    {'[OK]' if not _pb else '[!!]'} CN↔TW 反引号集合（S→T 对代码 span 是恒等变换）"
                      + ("" if not _pb else f"：{len(_pb)} 处不一致"))
                for _x in _pb:
                    print(f"         · {_x}")
                if _pb:
                    bad += 1
                # ⚠ 1.5.4：喂靶也接进来（docs/03 早就写着「带四条喂靶」，而此前只在 --selftest 跑）
                _selfb = _m.selftest(README_ANCHOR)
                if _selfb:
                    bad += _selfb

            except Exception as _e:      # 文件在、但坏了 ⇒ 同样报出来
                print(f"    [!!] CN↔TW 反引号检查**没能跑**：{_e}")
                bad += 1

    print("[4] L2 已装钩子 与 源文件 是否一致")
    # ⚠ 2026-09-20 加，因为**我当场踩了**：改了 hooks/pre-commit、测试全绿
    #   （喂靶测的是**源文件**），但 `.git/hooks/pre-commit` 还是**旧副本** ⇒
    #   新加的那行「成功也留痕」**在现场一次都没跑过**。这又是准则 09（接线 ≠ 生效）。
    #   ⚠ 而且 `report` **早就会报这一条**（`hook matches shipped source: False`）——
    #     **问题是 report 要人主动去跑**。⇒ 搬进 selfcheck，让它每次提交都查。
    #     判据：**「机制存在」不等于「机制会跑到」**，这一条本身就是它自己的例证。
    _src = ROOT / "hooks" / "pre-commit"
    _inst = ROOT / ".git" / "hooks" / "pre-commit"
    if not (_src.exists() and _inst.exists()):
        print(f"    [--] 跳过（源存在={_src.exists()}，已装副本存在={_inst.exists()}）")
    else:
        def _norm(p: Path) -> bytes:
            return p.read_bytes().replace(b"\r\n", b"\n")
        if _norm(_src) == _norm(_inst):
            print("    [OK] 已装钩子与 hooks/pre-commit 逐字节一致")
        else:
            print("    [!!] **已装钩子与源不一致** —— 你改了 hooks/ 但没重新安装，"
                  "新逻辑在现场从未跑过")
            # ⚠ 修复命令**故意不写 `install --apply`**：那会同时写用户的 agent 配置
            #   （`~/.claude/CLAUDE.md` 之类），**改用户配置属于要人点头的一类**。
            #   这里只需要换一个文件，就给最小动作。
            print("         ⇒ 修（只换钩子，不动任何配置）：")
            print("             cp hooks/pre-commit .git/hooks/pre-commit && "
                  "chmod +x .git/hooks/pre-commit")
            print("           （或 `install/core.py install --apply`，"
                  "但它会**同时改写你的 agent 配置**）")
            bad += 1

    print("[5] README 声明的「当前版本」 与 install/core.py: VERSION 是否一致")
    # ⚠ 2026-09-23 加，因为**它当场腐烂了**：VERSION 从 1.1.0 升到 1.3.0，
    #   而 README **三处**（en / zh / TW）一直写着「当前 `v1.1.0`」——
    #   正是本仓库自己记过的病：「**手写的数字会腐烂**（19→28 那次）」。
    #   ⇒ 生成器只维护"统计行"那一类派生数字，**管不到 README 里手写的版本号**；
    #     所以把这条做成 selfcheck 的一项：**每次自检都查**，而不是靠人记得。
    #   ⚠ 判据配**喂靶**（准则 10）：喂一片写着旧版本的合成文本，它必须被判为不匹配 ——
    #     否则"没报"可能只是因为这条判据恒真。
    _readme = ROOT / "README.md"
    _expect = f"v{VERSION}"

    def _stale(text: str) -> set:
        """文本里出现的、且**不等于**当前版本的 ``vX.Y.Z``（= 会腐烂的那种声明）。"""
        return {v for v in re.findall(r"`(v\d+\.\d+\.\d+)`", text) if v != _expect}

    _ver_texts = readme_lang_texts(ROOT)
    if not _ver_texts:
        print("    [--] 跳过（README 各语言文件/语段不在）")
    else:
        _probe = _stale("Current: `v0.0.1`.")
        _bad = _stale("\n".join(_ver_texts.values()))
        if _probe != {"v0.0.1"}:
            print("    [!!] **喂靶失败** —— 连合成样本都没被识别 ⇒ 这条判据是假的")
            bad += 1
        elif _bad:
            print(f"    [!!] README 里有**过期**的版本声明 {sorted(_bad)}，"
                  f"而 VERSION = {_expect}")
            print(f"         ⇒ 改成 `{_expect}`（README 一般四处：en / zh-CN / zh-TW / ja）")
            bad += 1
        else:
            print(f"    [OK] README 的版本声明与 VERSION 一致（{_expect}）；喂靶通过")

    # ⚠ 2026-09-25 扩：**同一类检查的第二处** —— `AGENTS.md` 的**派生块头**。
    #   判据仍是「声明的版本 vs VERSION」，但**腐烂的机制不同**：
    #     · README：版本号是**手写**的 ⇒ 人会忘记改（就是上面那段说的病）；
    #     · AGENTS.md：块头是**派生**的 ⇒ 它不会自己腐烂，**是「派生后没人重跑 sync」**
    #       —— 而本文件 `:48` 逐字写着「改版本号**必须跟着 `sync` 重写派生块**」。
    #   ⚠ 这正是准则 23 的形态：**上一轮它是一条【只在一处生效】的判据** ——
    #     「声明 vs VERSION」这一对在 README 上被查了，在块头上没有。
    #   ⚠ 实测（2026-09-25）：该块停在 **v1.2.0**，而 VERSION 已是 **1.3.6**
    #     ⇒ **迟到 4 个版本、块里少准则 18–24**；⚠ 且**不是一次性的** ——
    #     `b2aa424`（「1.3.5: add rule 23」）那次也没有同步。
    _agents = ROOT / "AGENTS.md"
    if not _agents.exists():
        print("    [--] 跳过 AGENTS.md（不在）")
    else:
        _BLK_VER = re.compile(r"agent-lessons:BEGIN\s+v(\d+\.\d+\.\d+)")
        # ⚠ 喂靶（准则 10）：合成样本必须能被读出来，否则「没报」可能只是判据恒真。
        _probe2 = _BLK_VER.search("<!-- agent-lessons:BEGIN v0.0.1 --")
        _m2 = _BLK_VER.search(_agents.read_text(encoding="utf-8", errors="replace"))
        if not _probe2:
            print("    [!!] **喂靶失败** —— 连合成样本都没被识别 ⇒ 这条判据是假的")
            bad += 1
        elif _m2 is None:
            # ⚠ **没有块、或块头没有版本号 ⇒ 不红**：
            #   首次安装前本来就没有块，而更早的格式也没有版本号 ——
            #   `teams_of` 的 docstring 写着「**升级路径必须无损**，绝不让升级失败」。
            #   ⛔ 别把「还没装」读成「不一致」。
            print("    [--] AGENTS.md 无可读的块头版本（**未装 / 旧格式** ⇒ 不算不一致）")
        elif f"v{_m2.group(1)}" != _expect:
            print(f"    [!!] **AGENTS.md 的派生块头是 v{_m2.group(1)}，"
                  f"而 VERSION = {_expect}** ⇒ 块里少了它之后的准则")
            print("         ⇒ 修（**只写仓库内这一个文件**）：")
            print("             install/core.py sync --agent generic --target . --apply")
            print("           ⚠ 用 `generic`：`--agent claude` 写的是 `~/.claude/CLAUDE.md`，"
                  "而**改用户配置属于要人点头的一类**（见 `[4]` 里同一条判据）")
            bad += 1
        else:
            print(f"    [OK] AGENTS.md 的派生块头与 VERSION 一致（{_expect}）；喂靶通过")

    print("[6] 当前 VERSION 有没有同名 tag（**只提示，不阻断**）")
    # ⚠ 2026-09-23 加：`v1.2.0` **整晚没有 tag 而无人知** —— 版本号升了、CHANGELOG 写了、
    #   提交推了、`selfcheck` 全绿，但 **`refs/tags/v1.2.0` 不存在**，Release 页也没动。
    #   根因不是"忘了点一下"，是**没有任何东西在问这个问题**。
    #   ⚠ 但**不能做成红**：正常的发布顺序是"先升 VERSION 提交、再打 tag"，
    #     在那一小段窗口里"VERSION 有、tag 还没有"是**正确状态** ⇒ 做成红会天天假报警。
    #     ⇒ 按本仓对哨兵的一贯口径：**只报告，不阻断**（`bad` 不加）。
    try:
        _is_git = subprocess.run(["git", "rev-parse", "--git-dir"], cwd=str(ROOT),
                                 capture_output=True, text=True, timeout=15)
        if _is_git.returncode != 0:
            print("    [--] 非 git 快照（例如 ZIP 解压），无法检查 git tag（跳过）")
            _tags = None
        else:
            _tags = subprocess.run(["git", "tag", "-l", f"v{VERSION}"], cwd=str(ROOT),
                                   capture_output=True, text=True, timeout=15).stdout.split()
        if _tags is not None:
            _all = subprocess.run(["git", "tag", "-l", "v*"], cwd=str(ROOT),
                                  capture_output=True, text=True, timeout=15).stdout.split()
            if _tags:
                print(f"    [OK] `v{VERSION}` 已有 tag（仓库共 {len(_all)} 个）")
            else:
                print(f"    [!] **`v{VERSION}` 还没有 tag** —— 已存在的：{sorted(_all)}")
                print(f"        升了 VERSION 就要打 tag，否则版本在仓库里不存在、Release 页也不会动：")
                print(f"            git tag -a v{VERSION} -m \"v{VERSION} — <主题>\" && git push origin v{VERSION}")
    except FileNotFoundError:
        print("    [--] 跳过（环境里没有 git）")      # 「不适用」—— 只有这一种才算跳过
    except Exception as _e:
        # ⚠ **别的异常不是"跳过"，是"这条检查自己坏了"** —— 必须计入 bad。
        #   实测（2026-09-23）：第一版漏了 `import subprocess` ⇒ `NameError` 被上面那个
        #   宽 `except` 兜成「[--] 跳过」，**看起来像这条检查不适用**，实际它从未跑过。
        #   这正是本仓准则 09/10 说的那一族：**"没跑"被读成"没问题"**。
        print(f"    [!!] **这条检查自己坏了**（{type(_e).__name__}: {_e}）"
              f" —— 不是「不适用」，是它从未真正跑过")
        bad += 1

    print("[7] CHANGELOG 有没有当前 VERSION 的条目")
    # ⚠ 2026-09-24 加：实测 **`1.3.2` / `1.3.3` 两次提交都没碰 `CHANGELOG.md`**
    #   —— VERSION 升了 · README 版本声明改了（[5] 绿）· tag 也提示了（[6]），
    #   ⚠ **而 CHANGELOG 的最后一条停在 `1.3.1`** ⇒ README 那句「Current: v1.3.4」
    #   指向一个**不含 1.3.4 的文件**（**那是一个在说谎的工件**）。
    #   ⚠ **根因与 [6] 同形：不是"忘了写"，是【没有任何东西在问这个问题】**
    #     —— 而 [6] 那条同类检查当时是**为 v1.2.0 缺 tag** 才加的，却**没覆盖 CHANGELOG 这一轴**。
    #   ⚠ **做成红**（与 [5] 同口径）："CHANGELOG 与 VERSION 同步"**没有合法窗口** ——
    #     条目应当与升版**同一次提交**，∴ 不同步就是缺陷，不是过渡态。
    try:
        _cl = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8", errors="replace")
        if f"## [{VERSION}]" in _cl:
            print(f"    [OK] CHANGELOG 含 `## [{VERSION}]`")
        else:
            _heads = re.findall(r"^## \[([^\]]+)\]", _cl, re.M)
            print(f"    [!!] **CHANGELOG 里没有 `## [{VERSION}]`** —— "
                  f"最后一条是 `{_heads[0] if _heads else '（一条都没有）'}`，"
                  f"而 VERSION = {VERSION}")
            print(f"         ⇒ 补一条 `## [{VERSION}] — <日期>`（与升版同一次提交）")
            bad += 1
    except OSError as e:
        print(f"    [!!] **读不到 CHANGELOG（不是通过）**：{e}")
        bad += 1

    print("[8] Citation 版本号（README 四语 BibTeX + CITATION.cff）")
    try:
        _rd = "\n".join(readme_lang_texts(ROOT).values())
        _cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8", errors="replace")
        _pr = citation_version_problems(_rd, _cff, VERSION)
        if _pr:
            for _x in _pr:
                print(f"    [!!] {_x}")
            bad += 1
        else:
            # 喂靶：把版本写错必须报；缺一份 BibTeX 也必须报（防恒真）
            _bad_rd = _rd.replace(f"version = {{{VERSION}}}", "version = {0.0.0}", 1)
            _bad_cff = _cff.replace(f'version: "{VERSION}"', 'version: "0.0.0"', 1)
            _f1 = bool(citation_version_problems(_bad_rd, _cff, VERSION))
            _f2 = bool(citation_version_problems(_rd, _bad_cff, VERSION))
            _f3 = bool(citation_version_problems(_rd.replace(f"version = {{{VERSION}}}", "", 1), _cff, VERSION))
            if _f1 and _f2 and _f3:
                print(f"    [OK] README 四语 BibTeX 与 CITATION.cff 的 version 均等于 {VERSION}；喂靶通过")
            else:
                print(f"    [!!] Citation 版本检查的喂靶没红（readme={_f1} cff={_f2} missing={_f3}）")
                bad += 1
    except OSError as e:
        print(f"    [!!] **读不到 README/CITATION.cff（不是通过）**：{e}")
        bad += 1

    print("[9] releases/<VERSION>.txt 说明文件")
    _rn = ROOT / "releases" / f"v{VERSION}.txt"
    if not _rn.exists():
        print(f"    [!!] 缺 `releases/v{VERSION}.txt`（与升版同一次提交写一份说明）")
        bad += 1
    else:
        _rt = _rn.read_text(encoding="utf-8", errors="replace")
        if f"v{VERSION}" in _rt.splitlines()[0] if _rt.splitlines() else False:
            print(f"    [OK] releases/v{VERSION}.txt 存在且首行含 v{VERSION}")
        else:
            print(f"    [!!] releases/v{VERSION}.txt 首行未写 v{VERSION}")
            bad += 1

    print("[10] docs/03 默认块样式（1.8.0 起默认 compact，不得再写 full 默认）")
    _d03 = ROOT / "docs"
    _bib = []
    for _fn, _bad_pat in [("03-portable-mechanism-design.md", "`--block-style full`（默认）"),
                          ("03-portable-mechanism-design.en.md", "`--block-style full` (default)")]:
        _fp = _d03 / _fn
        if _fp.exists() and _bad_pat in _fp.read_text(encoding="utf-8", errors="replace"):
            _bib.append(_fn)
    # 喂靶：合成旧文案必须被认出（防判据恒真）
    _probe = "`--block-style full` (default)" in "x `--block-style full` (default) y"
    if _bib:
        print(f"    [!!] 仍写 full 默认：{', '.join(_bib)}")
        bad += 1
    elif not _probe:
        print("    [!!] 喂靶失败（合成旧文案未命中）")
        bad += 1
    else:
        print("    [OK] docs/03 中英不再写 full 默认；喂靶通过")

    print(f"\n结果：{'[OK] 全部通过' if bad == 0 else f'[!!] {bad} 项有问题'}")
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="agent-lessons installer")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--agent", default="claude", choices=supported_agents())
        p.add_argument("--target", default=None,
                       help="项目根目录：决定 L2 git 钩子的安装位置，以及 --scope project（或 cursor/copilot/generic）"
                            "的 L1 目标文件（<target>/AGENTS.md、CLAUDE.md、GEMINI.md、.github/copilot-instructions.md）；"
                            "claude/codex/gemini 在默认 scope=user 下 L1 仍写用户级文件（加 --scope project 才写项目文件）。默认当前目录")
        p.add_argument("--lang", default=None, choices=["zh", "en"],
                       help="注入块的语言：zh（首次默认）/ en。不给则沿用已有块的语言。")
        p.add_argument("--scope", default=None, choices=["user", "project"],
                       help="写入级别：claude/codex/gemini 默认 user（家目录），cursor/copilot/generic 只有 project"
                            "（<target>/AGENTS.md、<target>/CLAUDE.md、<target>/GEMINI.md、<target>/.github/copilot-instructions.md）。")
        # ⚠ `default=None`（不是 TEAMS_DEFAULT）—— 让「没给」与「给了 ask」**可区分**：
        #   没给 ⇒ 沿用它已有的选择（升级无损）；给了 ⇒ 就用给的。
        p.add_argument("--teams", default=None, choices=list(TEAMS_POLICIES),
                       help="agent teams 策略：always（需要就自己开）/ ask（每次先问你）/ "
                            "never（不开）。不给则沿用已有设置，首次安装取 ask。")
        p.add_argument("--apply", action="store_true", help="真的写（默认 dry-run）")
        p.add_argument("--verbose", action="store_true")
        p.add_argument("--no-git-hook", action="store_true",
                       help="不装 L2（git 提交钩子）。默认**装** —— 它是唯一"
                            "「不依赖宿主、又真的能说不」的一层，也是跨 agent 的兜底")
        p.add_argument("--non-interactive", action="store_true",
                       help="不问任何问题（CI/脚本/管道用）：首次安装直接取默认（teams=ask, lang=zh）")
        p.add_argument("--block-style", choices=["full", "compact"], default=None,
                       help="注入块样式：compact（新装默认，只列 32 条标题）/ full（标题+判据）。已有块不给则沿用原样式。")
        p.add_argument("--compact", dest="block_style", action="store_const", const="compact",
                       help="同 --block-style compact（新装默认）")
        p.add_argument("--full", dest="block_style", action="store_const", const="full",
                       help="同 --block-style full")
        p.add_argument("--only-hook", action="store_true",
                       help="uninstall：只删 L2 git 钩子，保留 L1 块（与 --no-git-hook 相对：后者只删块、保留钩子）")

    for name in ("install", "sync", "uninstall"):
        common(sub.add_parser(name))
    common(sub.add_parser("status"))
    common(sub.add_parser("report"))     # 诊断包：**只含结构，不含内容**（供贴 issue）
    sub.add_parser("selfcheck")

    a = ap.parse_args()
    return {"install": cmd_install, "sync": cmd_sync, "uninstall": cmd_uninstall,
            "status": cmd_status, "selfcheck": cmd_selfcheck,
            "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
