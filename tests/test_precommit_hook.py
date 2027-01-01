#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L2 提交钩子的**喂靶测试** —— 拿已知坏样本证明它真的会拦。

## 为什么必须有它（准则 10：机制要能自证）
一个**从未红过**的钩子与没有钩子不可区分 —— 而它更坏，因为它**买走注意力**。
本文件给每个检查项一个"应该被拦"的样本和一个"不应该被拦"的样本。

## ⚠ 我第一版用 shell 测，harness 自己坏了三处（记下来，因为它正是本仓库在讲的东西）
1. **`rc` 取错了**：`cmd | grep ... ; echo rc=$?` 取到的是 **`grep` 的退出码**（准则 07）。
2. **被拦下的提交会把文件留在暂存区** ⇒ 下一个用例看到**累加**的暂存内容 ⇒ 用例之间互相污染。
   修法：**每个用例一个全新仓库**。
3. **`printf` 转义**：`C:\\Users\\x` 被 shell 解释 ⇒ 样本根本不是我想测的那个。
⇒ **"喂靶的 harness 自己也要校准"** —— 否则你测的是 harness，不是被测物。

## 运行
    python tests/test_precommit_hook.py        # 无需 pytest；退出码 0=全过
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOOK_SRC = HERE.parent / "hooks" / "pre-commit"

# ⚠ 1.5.4：Windows 默认控制台是 GBK，而用例名里有 "⇒" —— 不设 UTF-8 时
#   `python tests/test_precommit_hook.py` 会在打印第 7 个用例时 UnicodeEncodeError 崩掉
#   （与 install/core.py 里 165–177 行的修法一致：reconfigure + errors="replace"）。
for _s in ("stdout", "stderr"):
    try:
        getattr(sys, _s).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _git(cwd: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=e)


def _fresh_repo(tmp: Path) -> Path:
    """**每个用例一个全新仓库** —— 否则被拦下的提交会把文件留在暂存区，污染下一个用例。"""
    d = tmp / f"r{len(list(tmp.iterdir()))}"
    d.mkdir(parents=True)
    _git(d, "init", "-q")
    _git(d, "config", "user.email", "t@example.invalid")
    _git(d, "config", "user.name", "t")
    hooks = d / ".git" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copy2(HOOK_SRC, hooks / "pre-commit")
    os.chmod(hooks / "pre-commit", 0o755)
    return d


def _commit(repo: Path, files: dict[str, str], env: dict | None = None):
    for name, content in files.items():
        p = repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    _git(repo, "add", "-A")
    r = _git(repo, "commit", "-m", "t", env=env)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


# ── 应被拦下的（blocked）────────────────────────────────────────────────────
BLOCK_CASES = [
    ("凭据样式：sk- 前缀", {"a.txt": "token=sk-abcdefghijklmnopqrstuvwx\n"}),
    ("凭据样式：api_key=", {"a.txt": 'api_key = "abcdefghijklmnop1234"\n'}),
    ("凭据样式：私钥头", {"a.txt": "-----BEGIN RSA PRIVATE KEY-----\nMIIE\n"}),
    ("绝对家目录路径：Windows", {"a.txt": "see C:\\Users\\someone\\proj\\f.py\n"}),
    ("绝对家目录路径：POSIX", {"a.txt": "see /home/someone/proj/f.py\n"}),
    ("标记不成对", {"a.md": "# t\n<!-- agent-lessons:BEGIN v1.0.0 -->\nx\n"}),
    # ⚠ 2026-09-20 加：**接线本身要有测试**。我把仓库自检接进钩子时，
    #   差点只测「没装 selfcheck 的项目不受影响」——那半边**恒绿**（跳过分支永远不会红）。
    #   ⇒ 双向夹逼：stub 退 1 **必须拦**，退 0 **必须放**（准则 05）。
    ("仓库自检失败 ⇒ 拦下", {"install/core.py": "import sys\nsys.exit(1)\n"}),
    # ⚠ 1.5.4：带空格的文件名 —— 旧钩子的 `for f in $(staged_files)` 会按空格拆分 ⇒ 静默跳过
    ("带空格文件名：标记不成对", {"a b.md": "# t\n<!-- agent-lessons:BEGIN v1.0.0 -->\nx\n"}),
    # ⚠ 1.5.4：非 ASCII 文件名 —— 旧钩子没带 `-c core.quotepath=false`，git 输出 C-转义路径
    #   （"b/\344\270\255..."），`[ -f "$f" ]` 为假 ⇒ 标记检查/大文件检查静默跳过
    ("中文文件名：标记不成对", {"中文标记.md": "# t\n<!-- agent-lessons:BEGIN v1.0.0 -->\nx\n"}),
    # ⚠ 1.6.0（体验者报告 P1-1）：带后缀键名（aws_secret_access_key）旧正则漏放；逐一喂靶
    ("凭据样式：aws_secret_access_key", {"a.txt": "aws_secret_access_key = " + "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY\n"}),
    ("凭据样式：github_pat_", {"a.txt": "github_pat_" + "A" * 24 + "\n"}),
    ("凭据样式：Slack xoxb", {"a.txt": "xoxb-" + "1234567890-abcdefghijklmnop\n"}),
    ("凭据样式：Google AIza", {"a.txt": "AIza" + "A" * 35 + "\n"}),
    # 1.6.0（P1-2）：allow 标记对凭据类永不生效
    ("凭据样式：带 agent-lessons:allow 仍拦", {"a.txt": "aws_secret_access_key = " + "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY" + " <!-- agent-lessons:allow -->\n"}),
    # ⚠ 1.6.1（体验者 v2：N-1 值字符集 / 前缀缺口）
    ("凭据样式：refresh_token 含点值（ya29.）", {"a.txt": 'refresh_token = "' + "ya29." + "a1b2c3d4e5f6g7h8" + '"\n'}),
    ("凭据样式：JWT（eyJ…）", {"a.txt": "jwt = " + "eyJhbGciOiJIUzI1NiJ9." + "eyJzdWIiOiIxMjM0NTY3ODkwIn0." + "abc123defghijk\n"}),
    ("凭据样式：GitLab glpat-", {"a.txt": "glpat-" + "A" * 20 + "\n"}),
    ("凭据样式：GitHub OAuth gho_", {"a.txt": "gho_" + "A" * 24 + "\n"}),
    ("凭据样式：sk-proj-", {"a.txt": "sk-proj-" + "A" * 24 + "\n"}),
    ("凭据样式：client_secret", {"a.txt": "client_secret = " + "abcdefghijklmnop" + "\n"}),
    ("凭据样式：auth_token", {"a.txt": "auth_token = " + "abcdefghijklmnop" + "\n"}),
    ("凭据样式：aws_access_key_id", {"a.txt": "aws_access_key_id = " + "AKIA" + "IOSFODNN7EXAMPLE" + "\n"}),
]

# ── 不该被拦下的（must pass）────────────────────────────────────────────────
PASS_CASES = [
    ("干净内容", {"a.txt": "hello\n"}),
    ("行内 allow 豁免", {"a.txt": "see C:\\Users\\someone\\f.py <!-- agent-lessons:allow -->\n"}),
    ("中文内容（编码不该误伤）", {"a.md": "# 标题\n\n正文，含中文与标点。\n"}),
    ("成对的标记块", {"a.md": "# t\n<!-- agent-lessons:BEGIN v1.0.0 -->\nx\n<!-- agent-lessons:END -->\n"}),
    ("文档里谈论凭据（短示例不命中正则）", {"a.md": "例如 `api_key = \"...\"` 长这样 <!-- agent-lessons:allow -->\n"}),
    # ⚠ 双向夹逼的另一边（见 BLOCK_CASES 里那句注释）。
    # ⚠ 第三/四项 = 运行时输出里**不该有** / **必须有** 的串。
    #   「必须有」这一项是补的：只查 rc 时，自检通过但**一个字都不打**
    #   与「自检分支根本没跑到」**无法区分**（docs/03 §5.1）。
    ("仓库自检通过 ⇒ 放行且**留痕**",
     {"install/core.py": "import sys\nsys.exit(0)\n", "a.txt": "x\n"},
     None, "repo self-check: passed"),
    # ⚠ 能力探测：**绝大多数用户项目没有 install/core.py**，这一支必须**静默跳过**
    #   且不报任何东西 —— 否则就是给每个用户报假阳性，逼他们去用 --no-verify。
    ("无 install/core.py ⇒ 自检静默跳过", {"a.txt": "普通内容\n"}, "self-check"),
    ("带空格文件名：干净内容", {"a b.txt": "hello\n"}),
]


def main() -> int:
    if not HOOK_SRC.exists():
        print(f"找不到 {HOOK_SRC}")
        return 2
    tmp = Path(tempfile.mkdtemp(prefix="al-hooktest-"))
    bad = 0
    try:
        print("== 应被拦下 ==")
        for name, files in BLOCK_CASES:
            rc, out = _commit(_fresh_repo(tmp), files)
            ok = rc != 0
            bad += 0 if ok else 1
            print(f"  {'[OK]' if ok else '[!!]'} {name}   rc={rc}")

        print("== 不该被拦下 ==")
        for case in PASS_CASES:
            # 可选第三项：`(名字, 文件, 输出里**不该**出现的串)`。
            # ⚠ 加它是因为我只查 rc 时，「静默跳过」这个**声明本身没被验证** ——
            #   打印一行"已跳过"同样 rc=0。**声明必须和断言同形**（准则 08）。
            name, files = case[0], case[1]
            must_not = case[2] if len(case) > 2 else None
            must_have = case[3] if len(case) > 3 else None
            rc, out = _commit(_fresh_repo(tmp), files)
            ok = rc == 0
            if ok and must_not and must_not in out:
                ok = False
                print(f"      ↳ 输出里出现了不该有的 {must_not!r}")
            if ok and must_have and must_have not in out:
                ok = False
                print(f"      ↳ 输出里缺少应有的 {must_have!r}"
                      "（静默的成功与「分支没跑到」不可区分）")
            bad += 0 if ok else 1
            print(f"  {'[OK]' if ok else '[!!]'} {name}   rc={rc}")
            if not ok and out.strip():
                print("      " + out.strip().splitlines()[-1][:120])

        # ⚠ 1.5.4：非 ASCII 文件名的大文件检查（用 AGENT_LESSONS_MAX_KB=1 把阈值降到 1KB，快）
        rc, _ = _commit(_fresh_repo(tmp), {"中文大文件.bin": "x" * 3000},
                        env={"AGENT_LESSONS_MAX_KB": "1"})
        ok = rc != 0
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 中文文件名：大文件被拦（AGENT_LESSONS_MAX_KB=1）   rc={rc}")

        print("== 逃生口 ==")
        repo = _fresh_repo(tmp)
        rc, _ = _commit(repo, {"a.txt": "see C:\\Users\\someone\\f.py\n"},
                        env={"AGENT_LESSONS_STRICT": "0"})
        print(f"  {'[OK]' if rc == 0 else '[!!]'} STRICT=0 只警告不拦   rc={rc}")
        bad += 0 if rc == 0 else 1

        repo = _fresh_repo(tmp)
        for n, c in [("a.txt", "see C:\\Users\\someone\\f.py\n")]:
            (repo / n).write_text(c, encoding="utf-8")
        _git(repo, "add", "-A")
        rc, _ = _git(repo, "commit", "-m", "t", "--no-verify").returncode, ""
        print(f"  {'[OK]' if rc == 0 else '[!!]'} --no-verify 可绕过   rc={rc}")
        bad += 0 if rc == 0 else 1

        # 1.8.0：默认 quiet（AGENT_LESSONS_QUIET 默认=1）；=0 才打印 32 条清单。
        repo = _fresh_repo(tmp)
        rc_def, out_def = _commit(repo, {"a.txt": "hello\n"})
        ok_def = (rc_def == 0 and "Before you push this out" not in out_def and "== ok ==" in out_def
                  and "[quiet]" in out_def)
        bad += 0 if ok_def else 1
        print(f"  {'[OK]' if ok_def else '[!!]'} 默认安静：干净提交无清单、仍打印 ok   rc={rc_def}")

        repo = _fresh_repo(tmp)
        rc_s, out_s = _commit(repo, {"a.txt": "hello\n"}, env={"AGENT_LESSONS_QUIET": "0"})
        ok_s = rc_s == 0 and "Before you push this out" in out_s and "== ok ==" in out_s
        bad += 0 if ok_s else 1
        print(f"  {'[OK]' if ok_s else '[!!]'} QUIET=0 输出含 32 条清单   rc={rc_s}")

        repo = _fresh_repo(tmp)
        rc_q, out_q = _commit(repo, {"a.txt": "hello\n"}, env={"AGENT_LESSONS_QUIET": "1"})
        ok_q = (rc_q == 0 and "Before you push this out" not in out_q and "      - 01 " not in out_q
                and "== ok ==" in out_q and "[quiet]" in out_q)
        bad += 0 if ok_q else 1
        print(f"  {'[OK]' if ok_q else '[!!]'} QUIET=1 干净提交：无清单、仍打印 ok   rc={rc_q}")

        repo = _fresh_repo(tmp)
        rc_dq, out_dq = _commit(repo, {"a.txt": "token=sk-" + "abcdefghijklmnopqrstuvwx" + "\n"})
        ok_dq = rc_dq != 0 and "BLOCKED" in out_dq and "Before you push this out" not in out_dq
        bad += 0 if ok_dq else 1
        print(f"  {'[OK]' if ok_dq else '[!!]'} 默认安静下坏样本仍被拦且打印 BLOCKED   rc={rc_dq}")

        repo = _fresh_repo(tmp)
        rc_qb, out_qb = _commit(repo, {"a.txt": "token=sk-" + "abcdefghijklmnopqrstuvwx" + "\n"},
                                env={"AGENT_LESSONS_QUIET": "1"})
        ok_qb = rc_qb != 0 and "BLOCKED" in out_qb and "Before you push this out" not in out_qb
        bad += 0 if ok_qb else 1
        print(f"  {'[OK]' if ok_qb else '[!!]'} QUIET=1 坏样本：仍被拦且打印 BLOCKED   rc={rc_qb}")

        # ⚠ 1.7.2（P0）：大小与标记检查必须读**暂存 blob**，不是工作区文件
        repo = _fresh_repo(tmp)
        bp = repo / "big.bin"
        bp.write_bytes(b"x" * 3000)
        _git(repo, "add", "big.bin")
        bp.write_bytes(b"xxxxx")   # worktree truncated after staging; index blob is still 3000 B
        r = _git(repo, "commit", "-m", "t", env={"AGENT_LESSONS_MAX_KB": "1"})
        ok = r.returncode != 0
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 暂存 3000 B、工作区截成 5 B ⇒ 仍拦（读暂存 blob）   rc={r.returncode}")

        # 1.8.1：阈值按精确字节比较（MAX_KB=1 ⇒ 1024 B 通过、1025 B 拦截）
        rc_1024, _ = _commit(_fresh_repo(tmp), {"f1024.bin": "x" * 1024},
                             env={"AGENT_LESSONS_MAX_KB": "1"})
        rc_1025, _ = _commit(_fresh_repo(tmp), {"f1025.bin": "x" * 1025},
                             env={"AGENT_LESSONS_MAX_KB": "1"})
        ok = rc_1024 == 0 and rc_1025 != 0
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 阈值按字节：1024 B 过 / 1025 B 拦（MAX_KB=1）   rc={rc_1024}/{rc_1025}")

        repo = _fresh_repo(tmp)
        mp = repo / "bad.md"
        mp.write_text("# t\n<!-- agent-lessons:BEGIN v1.0.0 -->\nx\n", encoding="utf-8")
        _git(repo, "add", "bad.md")
        mp.write_text("# clean\n", encoding="utf-8")  # worktree cleaned; index still has unmatched BEGIN
        r = _git(repo, "commit", "-m", "t")
        ok = r.returncode != 0
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 暂存含未闭合标记、工作区改干净 ⇒ 仍拦（读暂存 blob）   rc={r.returncode}")

        # ⚠ 1.6.1（N-2）：凭据默认只打印 文件:行号，不回显秘密；AGENT_LESSONS_DEBUG=1 才显示原文
        secret_val = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        repo = _fresh_repo(tmp)
        rc_m, out_m = _commit(repo, {"a.txt": "aws_secret_access_key = " + secret_val + "\n"})
        # 默认输出不应含秘密值；且应给出 文件:行号
        ok_m = rc_m != 0 and secret_val not in out_m and "a.txt:1" in out_m
        bad += 0 if ok_m else 1
        print(f"  {'[OK]' if ok_m else '[!!]'} 凭据命中默认只回显 文件:行号（不含秘密值）   rc={rc_m}")
        repo = _fresh_repo(tmp)
        rc_d, out_d = _commit(repo, {"a.txt": "aws_secret_access_key = " + secret_val + "\n"},
                              env={"AGENT_LESSONS_DEBUG": "1"})
        ok_d = rc_d != 0 and secret_val in out_d
        bad += 0 if ok_d else 1
        print(f"  {'[OK]' if ok_d else '[!!]'} AGENT_LESSONS_DEBUG=1 才显示命中原文   rc={rc_d}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"\n结果：{'[OK] 全部符合预期' if bad == 0 else f'[!!] {bad} 项不符'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
