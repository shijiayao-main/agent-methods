#!/usr/bin/env python3
"""清理 expert-team 遗留的过期工作产物。

子命令：
    python3 clean_expert_team.py scan    [--root DIR] [--days N]
    python3 clean_expert_team.py archive [--root DIR] [--days N] [--force] [--yes]
    python3 clean_expert_team.py purge   [--root DIR] [--days N] [--yes]

`scan` 只读，输出每个 .expert-team 目录的判定与过期文件；`archive` 把过期产物移动到
`.expert-team/archive/<今天日期>/`（保留相对结构、同名加后缀）；`purge` 清理归档区里
超过阈值的内容。三个子命令默认 dry-run，`--yes` 才真正改动文件。

设计约束（违反会丢掉用户正在用的报告）：
- 活跃任务整目录跳过：台账近期更新或含活跃状态标记时不归档任何产物，`--force` 才覆盖；
- 台账 expert_team_state.md 永不移动，它是产物与任务的唯一对应线索；
- 只改动 .expert-team/ 内部的文件，不碰 out/、.zcode/ 等其他目录；
- 不执行写类 git 命令，只用 ls-files 只读检测产物是否被追踪。

退出码：0=无待处理或执行成功；1=有待处理但停在 dry-run；2=参数或路径错误。
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

LEDGER_NAME = "expert_team_state.md"
DEFAULT_DAYS = 7
DEFAULT_PURGE_DAYS = 30
DAY = 86400.0

# 台账里的活跃状态标记。台账是自由文本，这里按「状态：X」形态匹配，宁可多保护。
ACTIVE_STATE = re.compile(r"状态\s*[:：]\s*(待派|进行中|返工中|BLOCKED|阻塞)", re.IGNORECASE)

# 明显不该进入的目录：依赖、缓存、产物区。避免在巨型树里空转。
PRUNE_DIRS = {
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "env",
    "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache",
    "build", "dist", "out", ".zcode", ".agent",
}


def err(msg):
    print(f"[错误] {msg}", file=sys.stderr)
    sys.exit(2)


def fmt_time(ts):
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")


def fmt_age(seconds):
    if seconds < 3600:
        return f"{int(seconds // 60)} 分钟前"
    if seconds < DAY:
        return f"{int(seconds // 3600)} 小时前"
    return f"{int(seconds // DAY)} 天前"


def resolve_root(arg):
    root = Path(os.path.abspath(arg or os.getcwd()))
    if not root.is_dir():
        err(f"目录不存在：{root}")
    resolved = root.resolve()
    if resolved == Path("/") or resolved == Path.home().resolve():
        err("拒绝扫描：--root 不能是根目录或 home 目录，请指定具体项目目录")
    return root


def find_expert_dirs(root):
    """在 root 内递归定位 .expert-team 目录；不深入它本身（archive 自行处理）。"""
    if root.name == ".expert-team" and root.is_dir():
        return [root]
    hits = []
    for dirpath, dirnames, _ in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in PRUNE_DIRS)
        if ".expert-team" in dirnames:
            hits.append(Path(dirpath) / ".expert-team")
            dirnames.remove(".expert-team")
    return hits


def find_ledger(expert_dir):
    """台账默认在任务根目录（.expert-team 的父目录），也兼容放在 .expert-team 内。"""
    for cand in (expert_dir.parent / LEDGER_NAME, expert_dir / LEDGER_NAME):
        if cand.is_file():
            return cand
    return None


def list_files(base):
    if not base.is_dir():
        return []
    return sorted(p for p in base.rglob("*") if p.is_file())


def active_reason(ledger, days, now):
    """返回活跃原因；不活跃返回 None。"""
    if ledger is None:
        return None
    mtime = ledger.stat().st_mtime
    if now - mtime <= days * DAY:
        return f"台账 {fmt_age(now - mtime)}更新（{fmt_time(mtime)}）"
    try:
        text = ledger.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "台账不可读（保守按活跃处理）"
    m = ACTIVE_STATE.search(text)
    if m:
        return f"台账超阈值但含活跃状态标记「状态：{m.group(1)}」"
    return None


def analyze(expert_dir, days, now):
    artifacts = expert_dir / "artifacts"
    ledger = find_ledger(expert_dir)
    files = list_files(artifacts)
    stale, fresh = [], []
    for f in files:
        (stale if now - f.stat().st_mtime > days * DAY else fresh).append(f)
    return {
        "dir": expert_dir,
        "artifacts": artifacts,
        "ledger": ledger,
        "files": files,
        "stale": stale,
        "fresh": fresh,
        "active": active_reason(ledger, days, now),
    }


def print_analysis(item, idx, total, now):
    print(f"[{idx}/{total}] {item['dir']}")
    if not item["artifacts"].is_dir():
        print("  无 artifacts/ 目录，跳过")
        print()
        return
    if item["files"]:
        oldest = min(item["files"], key=lambda f: f.stat().st_mtime)
        print(f"  产物 {len(item['files'])} 个，最旧 {fmt_time(oldest.stat().st_mtime)}（{fmt_age(now - oldest.stat().st_mtime)}）")
    else:
        print("  产物 0 个")
    if item["ledger"]:
        age = now - item["ledger"].stat().st_mtime
        print(f"  台账 {fmt_time(item['ledger'].stat().st_mtime)}（{fmt_age(age)}更新）")
    else:
        print("  台账 无")
    if item["active"]:
        print(f"  判定：活跃任务，跳过 —— {item['active']}")
    elif item["stale"]:
        names = "、".join(f.name for f in item["stale"][:5])
        more = f" 等 {len(item['stale'])} 个" if len(item["stale"]) > 5 else ""
        print(f"  判定：任务已收尾，可归档 {len(item['stale'])} 个：{names}{more}")
    else:
        print("  判定：无过期产物，保留")
    if item["fresh"]:
        print(f"  近期文件保留 {len(item['fresh'])} 个")
    print()


def collect(root, days):
    now = datetime.now().timestamp()
    dirs = find_expert_dirs(root)
    return dirs, [analyze(d, days, now) for d in dirs], now


def unique_dest(dest):
    if not dest.exists():
        return dest
    stem, suffix = dest.stem, dest.suffix
    i = 2
    while True:
        cand = dest.with_name(f"{stem}-{i}{suffix}")
        if not cand.exists():
            return cand
        i += 1


def prune_empty_dirs(base):
    """删除 base 下的空子目录，保留 base 本身。"""
    dirs = [p for p in base.rglob("*") if p.is_dir()]
    for d in sorted(dirs, key=lambda p: len(p.parts), reverse=True):
        try:
            d.rmdir()
        except OSError:
            pass


def git_tracked(files, root):
    """返回被 git 追踪的文件集合；root 不在 git 仓库内时返回 None。"""
    try:
        top = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True,
        )
    except OSError:
        return None
    if top.returncode != 0:
        return None
    toplevel = Path(top.stdout.strip())
    ls = subprocess.run(
        ["git", "-C", str(toplevel), "ls-files", "-z"],
        capture_output=True,
    )
    if ls.returncode != 0:
        return None
    tracked = set(ls.stdout.decode("utf-8", "replace").split("\0"))
    hits = set()
    for f in files:
        rel = os.path.relpath(os.path.abspath(f), toplevel).replace(os.sep, "/")
        if rel in tracked:
            hits.add(f)
    return hits


def cmd_scan(args):
    root = resolve_root(args.root)
    print(f"[扫描] {root}（阈值 {args.days} 天，今天 {datetime.now():%Y-%m-%d}）\n")
    dirs, items, now = collect(root, args.days)
    if not dirs:
        print("未找到 .expert-team 目录。")
        return 0
    for i, item in enumerate(items, 1):
        print_analysis(item, i, len(items), now)

    candidates = [f for it in items if not it["active"] for f in it["stale"]]
    active_stale = [f for it in items if it["active"] for f in it["stale"]]
    skipped = sum(1 for it in items if it["active"])
    print(f"[汇总] 可归档 {len(candidates)} 个文件；活跃跳过 {skipped} 个目录")
    if active_stale:
        print(f"        另有 {len(active_stale)} 个过期文件属于活跃任务，未列入归档")
    if candidates:
        print("[下一步] 确认后执行：python3 -I scripts/clean_expert_team.py archive --yes")
        return 1
    return 0


def cmd_archive(args):
    root = resolve_root(args.root)
    dirs, items, now = collect(root, args.days)
    if not dirs:
        print("未找到 .expert-team 目录，无需归档。")
        return 0

    today = f"{datetime.now():%Y-%m-%d}"
    plan = []  # (src, dest)
    skipped_active = []
    for item in items:
        if not item["artifacts"].is_dir():
            continue
        if item["active"] and not args.force:
            skipped_active.extend(item["stale"])
            continue
        dest_dir = item["dir"] / "archive" / today
        for f in item["stale"]:
            plan.append((f, unique_dest(dest_dir / f.relative_to(item["artifacts"]))))

    for f in skipped_active:
        print(f"[跳过] {f}（活跃任务）")
    if not plan:
        print("[结果] 没有可归档的过期产物。")
        return 0

    tracked = git_tracked([src for src, _ in plan], root)
    print(f"[归档] 待移动 {len(plan)} 个文件 → .expert-team/archive/{today}/")
    for src, dest in plan:
        print(f"  {src} → {dest}")
    if tracked:
        print(f"[git] 其中 {len(tracked)} 个文件已被 git 追踪，归档会在工作区表现为删除+新增；提交与否由你决定。")

    if not args.yes:
        print("[预演] 未改动任何文件。确认后加 --yes 执行。")
        return 1

    moved = 0
    for src, dest in plan:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dest))
        moved += 1
    for item in items:
        if item["artifacts"].is_dir():
            prune_empty_dirs(item["artifacts"])
    print(f"[完成] 已移动 {moved} 个文件到归档区。")
    return 0


def cmd_purge(args):
    root = resolve_root(args.root)
    dirs = find_expert_dirs(root)
    if not dirs:
        print("未找到 .expert-team 目录。")
        return 0

    now = datetime.now().timestamp()
    doomed = []
    for expert_dir in dirs:
        archive = expert_dir / "archive"
        if not archive.is_dir():
            continue
        for f in list_files(archive):
            if now - f.stat().st_mtime > args.days * DAY:
                doomed.append(f)

    if not doomed:
        print(f"[结果] 归档区没有超过 {args.days} 天的内容。")
        return 0
    print(f"[归档区] 超过 {args.days} 天的内容 {len(doomed)} 个：")
    for f in doomed:
        print(f"  {f}（{fmt_age(now - f.stat().st_mtime)}）")
    if not args.yes:
        print("[预演] 未删除任何文件。确认后加 --yes 执行。")
        return 1

    removed = 0
    for f in doomed:
        f.unlink()
        removed += 1
    for expert_dir in dirs:
        archive = expert_dir / "archive"
        if archive.is_dir():
            prune_empty_dirs(archive)
    print(f"[完成] 已删除 {removed} 个文件。")
    return 0


def positive_int(text):
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"需要正整数：{text}")
    if value <= 0:
        raise argparse.ArgumentTypeError(f"需要正整数：{text}")
    return value


def main(argv=None):
    p = argparse.ArgumentParser(
        description="清理 expert-team 遗留的过期工作产物（scan/archive/purge）",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_common(sp, default_days):
        sp.add_argument("--root", help="扫描根目录（默认当前目录；不能是 / 或 home）")
        sp.add_argument("--days", type=positive_int, default=default_days,
                        help=f"过期阈值天数（默认 {default_days}）")

    sp = sub.add_parser("scan", help="只读扫描并输出判定")
    add_common(sp, DEFAULT_DAYS)
    sp.set_defaults(func=cmd_scan)

    sp = sub.add_parser("archive", help="把过期产物移动到 .expert-team/archive/")
    add_common(sp, DEFAULT_DAYS)
    sp.add_argument("--force", action="store_true",
                    help="连活跃任务的过期产物一起归档（仅用户明确要求时使用）")
    sp.add_argument("--yes", action="store_true", help="真正执行，默认只预演")
    sp.set_defaults(func=cmd_archive)

    sp = sub.add_parser("purge", help="清理归档区内超过阈值的内容")
    add_common(sp, DEFAULT_PURGE_DAYS)
    sp.add_argument("--yes", action="store_true", help="真正删除，默认只预演")
    sp.set_defaults(func=cmd_purge)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
