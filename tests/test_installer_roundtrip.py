#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""端到端安装器测试：真子进程、真文件、真退出码。

为什么与 selfcheck 的 [2.1] 分开：selfcheck 测的是纯函数 + `_read/_write`；
这里从**命令行**再走一遍 —— 中间还隔着参数解析、`resolve_target`、环境变量与退出码。
覆盖的已知坏形状（每条都对应一个修过的缺陷）：
  · LF 原文件在 Windows 上被 `read_text/write_text` 翻成 CRLF（装卸不能逐字节还原）
  · CRLF 原文件在 POSIX 上被翻成 LF
  · `--lang en` 之后一次不带 `--lang` 的 `sync/install` 把块悄悄换回中文
  · 畸形标记（只有 BEGIN）必须被拒绝、文件不得被改动
  · 项目路径带空格
  · L2 钩子：装进 `<target>/.git/hooks/pre-commit`；`--no-git-hook` 不写

运行：python tests/test_installer_roundtrip.py   （退出码 0 = 全过）
"""
from __future__ import annotations

import os
import shutil
import stat
import subprocess
import shlex
import sys
import tempfile
from pathlib import Path

for _s in ("stdout", "stderr"):
    try:
        getattr(sys, _s).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
CORE = HERE.parent / "install" / "core.py"
import re as _re
_M = _re.search(r'^VERSION = "([^"]+)"', CORE.read_text(encoding="utf-8"), _re.M)
CUR_VER = _M.group(1) if _M else "0.0.0"


def run(args, env_extra=None, cwd=None):
    e = dict(os.environ)
    if env_extra:
        e.update(env_extra)
    return subprocess.run([sys.executable, "-X", "utf8", str(CORE), *args],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=e, cwd=str(cwd) if cwd else None)


def fresh():
    d = Path(tempfile.mkdtemp(prefix="al-inst-"))
    (d / "claude").mkdir()
    (d / "codex").mkdir()
    (d / "proj space").mkdir()
    env = {"CLAUDE_CONFIG_DIR": str(d / "claude"), "CODEX_HOME": str(d / "codex")}
    return d, env


def main() -> int:
    bad = 0
    d, env = fresh()
    try:
        target = d / "claude" / "CLAUDE.md"

        # 1) 逐字节往返：dry-run 不写；apply 写入；二次 apply 幂等；uninstall 逐字节还原
        for name, raw in [
            ("LF 两行", b"line one\nline two\n"),
            ("CRLF 两行", b"line one\r\nline two\r\n"),
            ("LF 无尾换行", b"line one\nline two"),
            ("CRLF 无尾换行", b"line one\r\nline two"),
            ("空文件", b""),
        ]:
            target.write_bytes(raw)
            r0 = run(["install", "--agent", "claude", "--no-git-hook"], env, d)
            dry_same = target.read_bytes() == raw
            r1 = run(["install", "--agent", "claude", "--no-git-hook", "--apply"], env, d)
            after = target.read_bytes()
            has_blk = b"agent-lessons:BEGIN" in after and b"# \xe5\xb7\xa5\xe7\xa8\x8b\xe5\x87\x86\xe5\x88\x99" in after
            r2 = run(["install", "--agent", "claude", "--no-git-hook", "--apply"], env, d)
            idem = target.read_bytes() == after
            r3 = run(["uninstall", "--agent", "claude", "--no-git-hook", "--apply"], env, d)
            restored = target.read_bytes() == raw
            ok = (r0.returncode == 0 and dry_same and r1.returncode == 0 and has_blk
                  and r2.returncode == 0 and idem and r3.returncode == 0 and restored)
            bad += 0 if ok else 1
            print(f"  {'[OK]' if ok else '[!!]'} 安装→幂等→卸载 逐字节还原：{name}")
            if not ok:
                print("       dry_same", dry_same, "has_blk", has_blk, "idem", idem,
                      "restored", restored, "rc", r0.returncode, r1.returncode,
                      r2.returncode, r3.returncode)

        # 2) --lang en 生效；之后不带 --lang 的 sync/install 沿用英文；--teams=never 同样被沿用
        target.write_bytes(b"user\n")
        r1 = run(["install", "--agent", "claude", "--no-git-hook", "--lang", "en",
                  "--teams", "never", "--apply"], env, d)
        txt1 = target.read_text(encoding="utf-8")
        ok1 = (r1.returncode == 0 and "# Engineering guidelines" in txt1
               and "teams=never" in txt1 and "agent teams: never" in txt1
               and "lang=en" in txt1)
        r2 = run(["install", "--agent", "claude", "--no-git-hook", "--apply"], env, d)
        txt2 = target.read_text(encoding="utf-8")
        ok2 = r2.returncode == 0 and txt2 == txt1
        r3 = run(["uninstall", "--agent", "claude", "--no-git-hook", "--apply"], env, d)
        ok3 = r3.returncode == 0 and target.read_bytes() == b"user\n"
        ok = ok1 and ok2 and ok3
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} --lang en 生效且被沿用（sync 不换回中文）+ teams=never 沿用 + 卸载还原")
        if not ok:
            print("       ", ok1, ok2, ok3)

        # 3) 畸形标记（只有 BEGIN）⇒ 拒绝（退出码 2）且文件原样
        bad_bytes = b"# t\n<!-- agent-lessons:BEGIN v1.0.0 -->\nx\n"
        target.write_bytes(bad_bytes)
        r = run(["install", "--agent", "claude", "--no-git-hook", "--apply"], env, d)
        ok = r.returncode == 2 and target.read_bytes() == bad_bytes
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 畸形标记（只有 BEGIN）⇒ 拒绝且文件未改 rc={r.returncode}")

        # 4) 带空格的项目路径：generic 安装/卸载
        proj = d / "proj space"
        g = proj / "AGENTS.md"
        g.write_bytes(b"own\n")
        r1 = run(["install", "--agent", "generic", "--target", str(proj), "--no-git-hook", "--apply"], env, d)
        r2 = run(["uninstall", "--agent", "generic", "--target", str(proj), "--no-git-hook", "--apply"], env, d)
        ok = r1.returncode == 0 and r2.returncode == 0 and g.read_bytes() == b"own\n"
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 带空格的项目路径：generic 安装/卸载逐字节还原")

        # 5) L2 钩子：装进 <target>/.git/hooks/pre-commit，卸载删除
        repo = d / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=str(repo), check=True)
        hk = repo / ".git" / "hooks" / "pre-commit"
        r = run(["install", "--agent", "generic", "--target", str(repo), "--apply"], env, d)
        ok1 = (r.returncode == 0 and hk.exists()
               and "agent-lessons pre-commit hook" in hk.read_text(encoding="utf-8", errors="replace"))
        r = run(["uninstall", "--agent", "generic", "--target", str(repo), "--apply"], env, d)
        ok2 = r.returncode == 0 and not hk.exists()
        ok = ok1 and ok2
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} L2 钩子：装入 <target>/.git/hooks 且卸载删除")

        # 6) --no-git-hook 不写钩子
        repo2 = d / "repo2"
        repo2.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=str(repo2), check=True)
        run(["install", "--agent", "generic", "--target", str(repo2), "--no-git-hook", "--apply"], env, d)
        ok = not (repo2 / ".git" / "hooks" / "pre-commit").exists()
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} --no-git-hook 不写钩子")

        # 7) 原文件不存在：安装新建；卸载连文件一起删（不留 0 字节壳）
        env_new = {"CLAUDE_CONFIG_DIR": str(d / "cfg_new"), "CODEX_HOME": str(d / "codex_new")}
        tnew = d / "cfg_new" / "CLAUDE.md"
        r1 = run(["install", "--agent", "claude", "--no-git-hook", "--apply"], env_new, d)
        ok1 = r1.returncode == 0 and tnew.exists() and b"created=1" in tnew.read_bytes()
        r2 = run(["uninstall", "--agent", "claude", "--no-git-hook", "--apply"], env_new, d)
        ok = ok1 and r2.returncode == 0 and not tnew.exists()
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 原本不存在 ⇒ 安装新建；卸载删除文件（不留 0 字节）")

        # 8) 编码：UTF-8 BOM / UTF-16LE BOM / UTF-16BE BOM 逐字节往返
        for name, raw in [
            ("UTF-8 BOM", b"\xef\xbb\xbfline one\nline two\n"),
            ("UTF-16LE BOM", "line one\nline two\n".encode("utf-16")),
            ("UTF-16BE BOM", b"\xfe\xff" + "line one\nline two\n".encode("utf-16-be")),
        ]:
            target.write_bytes(raw)
            r1 = run(["install", "--agent", "claude", "--no-git-hook", "--apply"], env, d)
            r2 = run(["uninstall", "--agent", "claude", "--no-git-hook", "--apply"], env, d)
            ok = r1.returncode == 0 and r2.returncode == 0 and target.read_bytes() == raw
            bad += 0 if ok else 1
            print(f"  {'[OK]' if ok else '[!!]'} 编码往返：{name}")

        # 9) 非 UTF-8/UTF-16 文本（GBK）⇒ 明确拒绝（rc=2）、不打印堆栈、文件未改
        gbk_raw = "第一行\n第二行\n".encode("gbk")
        target.write_bytes(gbk_raw)
        r = run(["install", "--agent", "claude", "--no-git-hook", "--apply"], env, d)
        blob = r.stdout + r.stderr
        ok = r.returncode == 2 and target.read_bytes() == gbk_raw and "Traceback" not in blob and "UTF-8" in blob
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} GBK 文件：明确拒绝（无堆栈），文件未改")
        if not ok:
            print("       ", r.returncode, "Traceback" in blob, r.stdout[-200:])

        # 10) 只读 / 不可写 ⇒ 清晰报错（无堆栈）、不残留 .tmp、原文件未改
        ro_dir = d / "ro"
        ro_dir.mkdir()
        rot = ro_dir / "CLAUDE.md"
        rot.write_bytes(b"keep\n")
        env_ro = {"CLAUDE_CONFIG_DIR": str(ro_dir), "CODEX_HOME": str(d / "codex")}
        if os.name == "nt":
            os.chmod(rot, stat.S_IREAD)
        else:
            os.chmod(ro_dir, 0o555)
        try:
            r = run(["install", "--agent", "claude", "--no-git-hook", "--apply"], env_ro, d)
            blob = r.stdout + r.stderr
            leftover = list(ro_dir.glob("*.tmp"))
            ok = r.returncode != 0 and "Traceback" not in blob and not leftover and rot.read_bytes() == b"keep\n"
        finally:
            if os.name == "nt":
                os.chmod(rot, stat.S_IWRITE | stat.S_IREAD)
            else:
                os.chmod(ro_dir, 0o755)
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 只读目标：清晰报错（无堆栈）、无 .tmp 残留、原文件未改")

        # 11) report 不泄漏用户名（家目录外 / Users/<name> 段也要脱敏）
        leakdir = d / "Users" / "alice" / "secret-client"
        leakdir.mkdir(parents=True)
        r = run(["report", "--agent", "generic", "--target", str(leakdir)], env, d)
        ok = r.returncode == 0 and "alice" not in r.stdout and "<user>" in r.stdout
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} report 脱敏：家目录外的 Users/<name> 段变成 <user>")

        # 12) status 退出码：一致 ⇒ 0；漂移 ⇒ 1
        env_s = {"CLAUDE_CONFIG_DIR": str(d / "cfg_s"), "CODEX_HOME": str(d / "codex_s")}
        ts = d / "cfg_s" / "CLAUDE.md"
        run(["install", "--agent", "claude", "--no-git-hook", "--apply"], env_s, d)
        r_ok = run(["status", "--agent", "claude"], env_s, d)
        ts.write_bytes(ts.read_bytes().replace(("v" + CUR_VER).encode(), b"v0.0.0", 1))
        r_drift = run(["status", "--agent", "claude"], env_s, d)
        ok = r_ok.returncode == 0 and r_drift.returncode == 1
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} status 退出码：一致=0，漂移=1   rc_ok={r_ok.returncode} rc_drift={r_drift.returncode}")
        if not ok:
            print("        ok-problems:", [l for l in r_ok.stdout.splitlines() if ("不一致" in l or "[!!]" in l or "CLAUDE" in l)])

        # 13) 围栏里的标记示例：经命令行安装/卸载后示例仍在
        fp = d / "proj space" / "AGENTS.md"
        fenced = b"doc:\n```\n<!-- agent-lessons:BEGIN v1.0.0 -->\nexample\n<!-- agent-lessons:END -->\n```\n"
        fp.write_bytes(fenced)
        r1 = run(["install", "--agent", "generic", "--target", str(d / "proj space"), "--no-git-hook", "--apply"], env, d)
        r2 = run(["uninstall", "--agent", "generic", "--target", str(d / "proj space"), "--no-git-hook", "--apply"], env, d)
        ok = r1.returncode == 0 and r2.returncode == 0 and fp.read_bytes() == fenced
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 围栏标记示例：安装/卸载后原样保留")

        # 14) linked worktree：钩子必须装进 common dir（git 实际执行的位置）
        mainrepo = d / "wtrepo"
        mainrepo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=str(mainrepo), check=True)
        (mainrepo / "seed.txt").write_text("seed\n", encoding="utf-8")
        subprocess.run(["git", "add", "seed.txt"], cwd=str(mainrepo), check=True)
        subprocess.run(["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t",
                        "commit", "-q", "-m", "init"], cwd=str(mainrepo), check=True)
        wt = d / "wt"
        subprocess.run(["git", "worktree", "add", "-q", str(wt), "-b", "wtbranch"],
                       cwd=str(mainrepo), check=True)
        r = run(["install", "--agent", "generic", "--target", str(wt), "--apply"], env, d)
        common_hook = mainrepo / ".git" / "hooks" / "pre-commit"
        wrong_hook = mainrepo / ".git" / "worktrees" / "wt" / "hooks" / "pre-commit"
        ok1 = r.returncode == 0 and common_hook.exists() and not wrong_hook.exists()
        # 凭据样式在运行时拼接 —— 避免测试源码自己成为仓库里的一条「凭据样式」命中
        (wt / "bad.txt").write_text("token=sk-" + "abcdefghijklmnopqrstuvwx" + "\n", encoding="utf-8")
        subprocess.run(["git", "add", "bad.txt"], cwd=str(wt), check=True)
        rc = subprocess.run(["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t",
                             "commit", "-m", "bad"], cwd=str(wt), capture_output=True).returncode
        r2 = run(["uninstall", "--agent", "generic", "--target", str(wt), "--apply"], env, d)
        ok2 = rc != 0 and r2.returncode == 0 and not common_hook.exists()
        ok = ok1 and ok2
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} linked worktree：钩子装进 common dir 且真的拦截（并随卸载删除）")
        if not ok:
            print("       ", ok1, ok2, r.returncode, rc, r.stdout[-200:])

        # 15) 符号链接目标：写到链接指向的真实文件，链接本身保留（stow/chezmoi/nix 用户）
        real_dir = d / "dotfiles"
        real_dir.mkdir()
        real = real_dir / "CLAUDE.real.md"
        real.write_bytes(b"dotfile\n")
        ldir = d / "linkcfg"
        ldir.mkdir()
        link = ldir / "CLAUDE.md"
        try:
            link.symlink_to(real)
            can_symlink = link.is_symlink()
        except OSError:
            can_symlink = False
        if can_symlink:
            env_l = {"CLAUDE_CONFIG_DIR": str(ldir), "CODEX_HOME": str(d / "codex_l")}
            r1 = run(["install", "--agent", "claude", "--no-git-hook", "--apply"], env_l, d)
            still_link = link.is_symlink()
            blk_in_real = b"agent-lessons:BEGIN" in real.read_bytes()
            r2 = run(["uninstall", "--agent", "claude", "--no-git-hook", "--apply"], env_l, d)
            restored = real.read_bytes() == b"dotfile\n" and link.is_symlink()
            ok = r1.returncode == 0 and still_link and blk_in_real and r2.returncode == 0 and restored
            bad += 0 if ok else 1
            print(f"  {'[OK]' if ok else '[!!]'} 符号链接 CLAUDE.md：写真实目标、保留链接、卸载还原")
            if not ok:
                print("       ", r1.returncode, still_link, blk_in_real, r2.returncode, restored, r1.stdout[-300:])
        else:
            print("  [--] 符号链接用例：本机不允许创建符号链接 ⇒ 跳过（未计失败）")

        # 16) 新 agent / scope / 目标路径
        proj2 = d / "proj2"
        proj2.mkdir()
        cases = [
            ("claude --scope project", ["install", "--agent", "claude", "--scope", "project",
                                        "--target", str(proj2), "--no-git-hook", "--apply"], proj2 / "CLAUDE.md"),
            ("codex --scope project", ["install", "--agent", "codex", "--scope", "project",
                                       "--target", str(proj2), "--no-git-hook", "--apply"], proj2 / "AGENTS.md"),
            ("gemini --scope project", ["install", "--agent", "gemini", "--scope", "project",
                                        "--target", str(proj2), "--no-git-hook", "--apply"], proj2 / "GEMINI.md"),
            ("copilot（项目级）", ["install", "--agent", "copilot",
                                  "--target", str(proj2), "--no-git-hook", "--apply"], proj2 / ".github" / "copilot-instructions.md"),
        ]
        for label, args, expect in cases:
            r = run(args, env, d)
            txt = expect.read_text(encoding="utf-8", errors="replace") if expect.exists() else ""
            ok = r.returncode == 0 and expect.exists() and "agent-lessons:BEGIN" in txt
            bad += 0 if ok else 1
            print(f"  {'[OK]' if ok else '[!!]'} 新目标路径：{label} → {expect.name}   rc={r.returncode}")
            if not ok:
                print("       ", r.stdout[-300:])

        # 16a-2) 1.6.1：copilot 卸载不得留下空的 .github 目录壳
        r = run(["uninstall", "--agent", "copilot", "--target", str(proj2),
                 "--no-git-hook", "--apply"], env, d)
        ok = r.returncode == 0 and not (proj2 / ".github").exists()
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} copilot 卸载后 .github 目录不残留   rc={r.returncode}")

        # 16a-2b) 1.6.2：用户预存的空 .github / 隐藏项目目录不得被卸载删除
        proj_pre = d / "proj_pre"
        (proj_pre / ".github").mkdir(parents=True)
        r1 = run(["install", "--agent", "copilot", "--target", str(proj_pre), "--no-git-hook", "--apply"], env, d)
        r2 = run(["uninstall", "--agent", "copilot", "--target", str(proj_pre), "--no-git-hook", "--apply"], env, d)
        ok = r1.returncode == 0 and r2.returncode == 0 and (proj_pre / ".github").is_dir() and not (proj_pre / ".github" / "copilot-instructions.md").exists()
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 预存的空 .github 目录卸载后保留（只删文件）   rc={r2.returncode}")

        ws = d / "ws_hidden"
        (ws / ".nestedproj").mkdir(parents=True)
        r1 = run(["install", "--agent", "cursor", "--target", str(ws / ".nestedproj"), "--no-git-hook", "--apply"], env, d)
        r2 = run(["uninstall", "--agent", "cursor", "--target", str(ws / ".nestedproj"), "--no-git-hook", "--apply"], env, d)
        ok = r1.returncode == 0 and r2.returncode == 0 and (ws / ".nestedproj").is_dir()
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 预存的隐藏项目目录卸载后保留   rc={r2.returncode}")

        # 16a-3) 1.6.1：status 感知 --target / --scope；仓库自带 AGENTS.md 要标成开发者副本
        proj3 = d / "proj3"
        proj3.mkdir()
        run(["install", "--agent", "claude", "--scope", "project", "--target", str(proj3),
             "--no-git-hook", "--apply"], env, d)
        r = run(["status", "--target", str(proj3)], env, d)
        out = r.stdout
        ok = (r.returncode == 0 and "claude[project]" in out
              and str(proj3 / "CLAUDE.md") in out and "claude[user]" in out
              and "开发者副本" not in out)
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} status --target 同时列出 user 与 project 目标   rc={r.returncode}")
        if not ok:
            print("       ", out[-400:])
        repo_root = CORE.parent.parent
        r = run(["status", "--target", str(repo_root)], env, d)
        ok = r.returncode == 0 and "开发者副本" in r.stdout
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} status 把仓库自带 AGENTS.md 标为开发者副本   rc={r.returncode}")

        # 16b) gemini 用户级路径走假 HOME；copilot --scope user 必须 rc=2 且不写文件
        fake_home = d / "fakehome"
        fake_home.mkdir()
        env_g = {"CLAUDE_CONFIG_DIR": str(d / "claude_g"), "CODEX_HOME": str(d / "codex_g"),
                 "HOME": str(fake_home), "USERPROFILE": str(fake_home)}
        r = run(["install", "--agent", "gemini", "--no-git-hook", "--apply"], env_g, d)
        gpath = fake_home / ".gemini" / "GEMINI.md"
        ok = r.returncode == 0 and gpath.exists() and "agent-lessons:BEGIN" in gpath.read_text(encoding="utf-8", errors="replace")
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} gemini 用户级：~/.gemini/GEMINI.md   rc={r.returncode}")
        if not ok:
            print("       ", r.stdout[-300:])
        r = run(["install", "--agent", "copilot", "--scope", "user", "--target", str(proj2),
                 "--no-git-hook", "--apply"], env, d)
        ok = r.returncode == 2 and "scope" in (r.stdout + r.stderr).lower()
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} copilot --scope user ⇒ 清晰报错 rc=2   rc={r.returncode}")

        # 17) 英文块打印的准则数用英文目录（32=32；用缺失目录的喂靶无法从 CLI 造，查输出含 32）
        r = run(["install", "--agent", "claude", "--no-git-hook", "--lang", "en", "--apply"],
                {"CLAUDE_CONFIG_DIR": str(d / "cfg_en"), "CODEX_HOME": str(d / "codex_en")}, d)
        ok = r.returncode == 0 and "32 条准则" in r.stdout
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} --lang en 安装：打印 32 条准则   rc={r.returncode}")

        # 18) 1.8.0：新装默认 compact（只列标题）；已有块沿用；--block-style full 切回完整块
        env_c = {"CLAUDE_CONFIG_DIR": str(d / "cfg_c"), "CODEX_HOME": str(d / "codex_c")}
        tc = d / "cfg_c" / "CLAUDE.md"
        r = run(["install", "--agent", "claude", "--no-git-hook", "--apply"], env_c, d)
        txt_def = tc.read_text(encoding="utf-8", errors="replace") if tc.exists() else ""
        ok_def_c = (r.returncode == 0 and "compact=1" in txt_def and "  - 判据：" not in txt_def
                    and "- **[32] " in txt_def)
        bad += 0 if ok_def_c else 1
        print(f"  {'[OK]' if ok_def_c else '[!!]'} 新装默认 compact（只列标题）   rc={r.returncode}")
        r = run(["install", "--agent", "claude", "--no-git-hook", "--compact", "--apply"], env_c, d)
        txtc = tc.read_text(encoding="utf-8", errors="replace") if tc.exists() else ""
        ok_c1 = (r.returncode == 0 and "compact=1" in txtc and "  - 判据：" not in txtc
                 and "- **[32] " in txtc)
        r = run(["status", "--agent", "claude"], env_c, d)
        ok_c2 = r.returncode == 0
        r = run(["install", "--agent", "claude", "--no-git-hook", "--apply"], env_c, d)
        txtc2 = tc.read_text(encoding="utf-8", errors="replace") if tc.exists() else ""
        ok_c3 = r.returncode == 0 and txtc2 == txtc
        r = run(["install", "--agent", "claude", "--no-git-hook", "--block-style", "full", "--apply"], env_c, d)
        txtc3 = tc.read_text(encoding="utf-8", errors="replace") if tc.exists() else ""
        ok_c4 = r.returncode == 0 and "compact=1" not in txtc3 and "  - 判据：" in txtc3
        ok = ok_c1 and ok_c2 and ok_c3 and ok_c4
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} --compact 精简块：只列标题、沿用、可切回 full   rc={r.returncode}")
        if not ok:
            print("       ", ok_c1, ok_c2, ok_c3, ok_c4)

        # 19) 1.7.0：uninstall --only-hook 只删钩子、保留块；--no-git-hook 只删块
        repo_g = d / "repo_g2"
        repo_g.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=str(repo_g), check=True)
        hk = repo_g / ".git" / "hooks" / "pre-commit"
        ag = repo_g / "AGENTS.md"
        r = run(["install", "--agent", "generic", "--target", str(repo_g), "--apply"], env, d)
        ok_i = r.returncode == 0 and hk.exists() and ag.exists()
        r = run(["uninstall", "--agent", "generic", "--target", str(repo_g), "--only-hook", "--apply"], env, d)
        ok_h = r.returncode == 0 and not hk.exists() and ag.exists() and "agent-lessons:BEGIN" in ag.read_text(encoding="utf-8", errors="replace")
        r = run(["uninstall", "--agent", "generic", "--target", str(repo_g), "--no-git-hook", "--apply"], env, d)
        ok_b = r.returncode == 0 and not ag.exists()
        ok = ok_i and ok_h and ok_b
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} uninstall --only-hook 只删钩子、--no-git-hook 只删块   rc={r.returncode}")
        if not ok:
            print("       ", ok_i, ok_h, ok_b)

        # 19b) 1.7.2：install --only-hook 必须报错退出（rc=2），不得静默写块
        env_oh = {"CLAUDE_CONFIG_DIR": str(d / "cfg_oh"), "CODEX_HOME": str(d / "codex_oh")}
        r = run(["install", "--agent", "claude", "--no-git-hook", "--only-hook", "--apply"], env_oh, d)
        toh = d / "cfg_oh" / "CLAUDE.md"
        ok = r.returncode == 2 and not toh.exists()
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} install --only-hook ⇒ 报错 rc=2 且不写块   rc={r.returncode}")

        # 19c) 1.8.1：sync --only-hook 也必须报错 rc=2 且不写块（与 CHANGELOG 一致）
        env_soh = {"CLAUDE_CONFIG_DIR": str(d / "cfg_soh"), "CODEX_HOME": str(d / "codex_soh")}
        r = run(["sync", "--agent", "claude", "--no-git-hook", "--only-hook", "--apply"], env_soh, d)
        tsoh = d / "cfg_soh" / "CLAUDE.md"
        ok = r.returncode == 2 and not tsoh.exists()
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} sync --only-hook ⇒ 报错 rc=2 且不写块   rc={r.returncode}")

        # 19d) 1.8.1：项目级安装的成功提示必须给出同样的 --scope/--target，照抄可卸载
        proj_h = d / "proj_hint"
        proj_h.mkdir()
        r = run(["install", "--agent", "claude", "--scope", "project", "--target", str(proj_h), "--apply", "--non-interactive"], env, d)
        hint_lines = [ln for ln in r.stdout.splitlines() if ln.startswith("卸载：")]
        hint = hint_lines[-1] if hint_lines else ""
        ok_hint = (r.returncode == 0 and "--scope project" in hint and str(proj_h) in hint
                   and (proj_h / "CLAUDE.md").exists())
        if ok_hint:
            cmd_txt = hint.split("`")[1].strip()
            parts = shlex.split(cmd_txt, posix=False)
            if parts and parts[0].endswith("core.py"):
                parts = parts[1:]
            r2 = run(parts, env, d)
            ok_hint = r2.returncode == 0 and not (proj_h / "CLAUDE.md").exists()
        bad += 0 if ok_hint else 1
        print(f"  {'[OK]' if ok_hint else '[!!]'} 项目级安装提示含 --scope/--target 且照抄可卸载   rc={r.returncode}")

        # 20) 1.7.0：英文块使用 Criterion: 标签（不再混中文「判据：」）
        env_e = {"CLAUDE_CONFIG_DIR": str(d / "cfg_e"), "CODEX_HOME": str(d / "codex_e")}
        r = run(["install", "--agent", "claude", "--no-git-hook", "--lang", "en", "--block-style", "full", "--apply"], env_e, d)
        te = (d / "cfg_e" / "CLAUDE.md").read_text(encoding="utf-8", errors="replace") if (d / "cfg_e" / "CLAUDE.md").exists() else ""
        ok = r.returncode == 0 and "  - Criterion: " in te and "判据：" not in te
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 英文块用 Criterion: 标签（无中文「判据：」）   rc={r.returncode}")
    finally:
        for _r, _ds, _fs in os.walk(d):
            for _n in _fs:
                try: os.chmod(os.path.join(_r, _n), stat.S_IWRITE | stat.S_IREAD)
                except OSError: pass
        shutil.rmtree(d, ignore_errors=True)

    print(f"\n结果：{'[OK] 全部符合预期' if bad == 0 else f'[!!] {bad} 项不符'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
