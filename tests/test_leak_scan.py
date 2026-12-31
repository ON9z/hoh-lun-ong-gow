#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tools/leak_scan.py 的喂靶测试。

为什么要有它（准则 10）：`leak_scan.py` 有一个「合成样本不计」的豁免表。
旧实现拿 **±30 字符上下文**去匹配豁免词，且表里有普通英文词 `someone` ⇒
提交信息「came from /home/<user>/<project>, ask someone before sharing」
被整条**抑制**（实测 6 处真命中 → 0，退出码 0）。本测试：
  · 已知坏样本（真实路径 + 上下文含 someone）必须被报出来（rc=1）；
  · 干净仓库必须放行（rc=0）。
运行：python tests/test_leak_scan.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

for _s in ("stdout", "stderr"):
    try:
        getattr(sys, _s).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).resolve().parent
SCAN = HERE.parent / "tools" / "leak_scan.py"


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(repo), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


def _scan(repo: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-X", "utf8", str(SCAN), "--repo", str(repo),
                           "--patterns", "nonexistent.txt"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="al-leak-"))
    bad = 0
    try:
        # 已知坏样本：真路径 + 上下文里恰好有普通词 someone
        repo = tmp / "bad"
        repo.mkdir()
        _git(repo, "init", "-q")
        _git(repo, "config", "user.email", "t@example.invalid")
        _git(repo, "config", "user.name", "t")
        (repo / "a.txt").write_text("clean\n", encoding="utf-8")
        _git(repo, "add", "a.txt")
        # 路径在运行时拼出来 —— 不让测试文件自己成为仓库里的一条真命中（扫描器扫工作区）
        _secret_path = "/home/" + "alice" + "/" + "secret-project"
        _git(repo, "commit", "-q", "-m",
             "note: file came from " + _secret_path + ", ask someone before sharing")
        r = _scan(repo)
        ok = r.returncode == 1 and "真实命中" in r.stdout and "真实命中 = 0" not in r.stdout
        bad += 0 if ok else 1
        print(f"  {'[OK]' if ok else '[!!]'} 真路径 + 上下文含 someone ⇒ 必须命中（rc=1）   rc={r.returncode}")

        # 干净仓库：放行
        repo2 = tmp / "clean"
        repo2.mkdir()
        _git(repo2, "init", "-q")
        _git(repo2, "config", "user.email", "t@example.invalid")
        _git(repo2, "config", "user.name", "t")
        (repo2 / "a.txt").write_text("nothing sensitive here\n", encoding="utf-8")
        _git(repo2, "add", "a.txt")
        _git(repo2, "commit", "-q", "-m", "clean commit")
        r2 = _scan(repo2)
        ok2 = r2.returncode == 0 and "真实命中 = 0" in r2.stdout
        bad += 0 if ok2 else 1
        print(f"  {'[OK]' if ok2 else '[!!]'} 干净仓库 ⇒ 放行（rc=0）   rc={r2.returncode}")

        # 真实仓库自扫（有 .leak-patterns.txt 时会多跑私词表；没有就只跑内置）
        r3 = _scan(HERE.parent)
        ok3 = r3.returncode == 0
        bad += 0 if ok3 else 1
        print(f"  {'[OK]' if ok3 else '[!!]'} 本仓库自扫 ⇒ 0 真实命中（rc=0）   rc={r3.returncode}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n结果：{'[OK] 全部符合预期' if bad == 0 else f'[!!] {bad} 项不符'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
