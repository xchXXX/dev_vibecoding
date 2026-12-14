#!/usr/bin/env python3
"""harness 安装与检查。

  python3 install.py check
      检查规则篇幅、格式和引用，失败时退出码非 0。
  python3 install.py install --platform antigravity|claude|codex|dsh [--target 目录] [--dry-run] [--force]
      安装到平台目录（默认 ~/.gemini/config、~/.claude、~/.codex 或 ~/.dsh）。在助手实际运行的那一侧执行：
      Windows 上的 Antigravity/Codex/Claude/DeepSeek Harness 就在 Windows 的 Python 里运行，WSL 里的就在 WSL 里运行。
      - 动到的已有文件先备份到 <目标>/.harness-backup/<时间>/。
      - CLAUDE.md / AGENTS.md 里只替换 harness 标记块，块外内容保留；
        旧版 harness 整体管理的文件（开头有 ai-harness:managed-global-agents）整体替换。
      - 旧版 harness 的 skill（GTO 等）移到备份目录，不再加载。
      - 目标里已有同名、但不是 harness 装的 skill 或子代理时停下来，除非加 --force（仍会先备份）。

只用 Python 标准库。
"""
import argparse
import datetime
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CORE = ROOT / "core"
# 6 个生成的 OpenSpec 技能保持上游原样，不套用 harness 的 150 行手册预算。
VENDORED_SKILLS = ("openspec-explore", "openspec-propose", "openspec-apply-change",
                   "openspec-archive-change", "openspec-sync-specs", "openspec-update-change")
OPENSPEC_SKILLS = ("openspec-workflow", *VENDORED_SKILLS)
SKILLS = ("bugfix", "review", "gto", "project-ops", "ddd", *OPENSPEC_SKILLS)
LEGACY_SKILLS = ("global-task-orchestrator", "gto-standalone", "fix-closure-gate",
                 "command-failure-memory", "pre-dev-benchmark", "long-task")
# 旧版里由用户自己装、内容已收编进 harness 的 skill：没有标记也视为 harness 的。
ADOPTED_SKILLS = ("project-ops", *OPENSPEC_SKILLS)
MARKER = ".harness-managed"
AGENT_MARKER = "<!-- harness-managed -->"
BEGIN, END = "<!-- harness-v2:begin -->", "<!-- harness-v2:end -->"
LEGACY_MARK = "ai-harness:managed-global-agents"
PLATFORM = {
    "antigravity": {"entry": "AGENTS.md", "default": Path.home() / ".gemini" / "config", "extra": None},
    "claude": {"entry": "CLAUDE.md", "default": Path.home() / ".claude", "extra": ("hooks", "拦截器")},
    "codex": {"entry": "AGENTS.md", "default": Path.home() / ".codex", "extra": ("wsl-env", "WSL 环境检查工具")},
    "dsh": {"entry": "AGENTS.md", "default": Path.home() / ".dsh", "extra": None},  # DeepSeek Harness
}

ANTIGRAVITY_FILE_LIMIT = 24000
# 篇幅预算：超出就说明在膨胀，先删再加。守则和任务分级每次都会加载，所以合在一起算。
BUDGET = {
    "always_loaded_lines": 170,
    "rule_file_lines": 60,
    "rules_total_lines": 300,
    "skill_lines": 150,
    "antigravity_entry_bytes": 23600,
}
DATE_RE = re.compile(r"\b20\d{2}-?\d{2}-?\d{2}\b")


class InstallError(Exception):
    pass


# ---------- check ----------

def lines(p):
    return len(p.read_text(encoding="utf-8").splitlines())


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    out = {}
    for line in (m.group(1).splitlines() if m else []):
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def check(root=ROOT):
    core, errors = root / "core", []
    con, lv = core / "CONSTITUTION.md", core / "levels.md"
    for f in (con, lv):
        if not f.is_file():
            return [f"缺少 {f.relative_to(root)}"]
    n = lines(con) + lines(lv)
    if n > BUDGET["always_loaded_lines"]:
        errors.append(f"守则 + 任务分级共 {n} 行，超过 {BUDGET['always_loaded_lines']} 行预算")
    rule_files = sorted((core / "rules").glob("*.md"))
    total = 0
    for f in rule_files:
        n = lines(f)
        total += n
        if n > BUDGET["rule_file_lines"]:
            errors.append(f"{f.relative_to(root)} {n} 行，超过 {BUDGET['rule_file_lines']} 行预算")
    if total > BUDGET["rules_total_lines"]:
        errors.append(f"细则合计 {total} 行，超过 {BUDGET['rules_total_lines']} 行预算")
    if not (core / "rules" / "openspec.md").is_file():
        errors.append("缺少 core/rules/openspec.md（OpenSpec 工作流入口）")
    # 规范里不写日期和实施状态：历史放 archive/ 和 docs/tasks/。
    norm_files = [*core.rglob("*.md"), *(root / "platforms").rglob("*.md"), *(root / "skills").rglob("*.md")]
    for f in norm_files:
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if DATE_RE.search(line):
                errors.append(f"{f.relative_to(root)}:{i} 出现日期；规范里不写日期和实施状态")
    # 守则和分级里提到的 core 文件都要存在。
    for f in (con, lv):
        for ref in re.findall(r"`((?:rules|templates|tools)/[^`\s]+\.(?:md|py)|glossary\.md|levels\.md)`", f.read_text(encoding="utf-8")):
            if not (core / ref).is_file():
                errors.append(f"{f.name} 引用的 {ref} 不存在")
    for name in re.findall(r"skill `([a-z-]+)`", con.read_text(encoding="utf-8")):
        if name not in SKILLS:
            errors.append(f"守则引用的 skill {name} 不在安装清单里")
    for name in SKILLS:
        f = root / "skills" / name / "SKILL.md"
        if not f.is_file():
            errors.append(f"缺少 skills/{name}/SKILL.md")
            continue
        fm = frontmatter(f.read_text(encoding="utf-8"))
        if fm.get("name") != name or not fm.get("description"):
            errors.append(f"skills/{name}/SKILL.md 的 frontmatter 需要 name: {name} 和 description")
        if name != "project-ops" and name not in VENDORED_SKILLS and lines(f) > BUDGET["skill_lines"]:
            errors.append(f"skills/{name}/SKILL.md {lines(f)} 行，超过 {BUDGET['skill_lines']} 行预算")
    for tpl in ("plan.md", "progress.md", "acceptance.md", "flows/tiny.md", "flows/regular.md", "flows/gto.md"):
        if not (core / "templates" / tpl).is_file():
            errors.append(f"缺少 core/templates/{tpl}（阶段登记工具要用）")
    if not (core / "tools" / "task.py").is_file():
        errors.append("缺少 core/tools/task.py")
    for p in sorted(PLATFORM):
        if not (root / "platforms" / p / "appendix.md").is_file():
            errors.append(f"缺少 platforms/{p}/appendix.md")
    if (root / "platforms" / "antigravity" / "appendix.md").is_file():
        rep_hdir = PLATFORM["antigravity"]["default"] / "harness"
        if len(rep_hdir.as_posix()) < 64:
            rep_hdir = Path("/" + "x" * 55) / "harness"
        agy_bytes = len(entry_block("antigravity", rep_hdir, root=root).encode("utf-8"))
        if agy_bytes > BUDGET["antigravity_entry_bytes"] or agy_bytes >= ANTIGRAVITY_FILE_LIMIT:
            errors.append(f"Antigravity 入口块 {agy_bytes} 字节，超过 {BUDGET['antigravity_entry_bytes']} 字节预算"
                          f"（单文件上限 {ANTIGRAVITY_FILE_LIMIT:,} 字节）")
    return errors


# ---------- 合并入口文件和 settings ----------

def entry_block(platform, hdir, root=ROOT):
    core = root / "core"
    con = (core / "CONSTITUTION.md").read_text(encoding="utf-8").strip()
    levels = (core / "levels.md").read_text(encoding="utf-8").strip()
    appendix = (root / "platforms" / platform / "appendix.md").read_text(encoding="utf-8").strip()
    hroot = hdir.as_posix()
    return (f"{BEGIN}\n<!-- 由 harness install.py 生成。要改请改 harness 仓库后重新安装 -->\n"
            f"守则中提到的 `rules/`、`templates/`、`glossary.md` 等文件都在 `{hroot}` 下。\n\n"
            f"{con}\n\n{levels}\n\n{appendix.replace('<HARNESS_ROOT>', hroot)}\n{END}\n")


def merge_entry(existing, block):
    """返回 (新内容, 说明)；标记不完整时抛 InstallError，不猜测。"""
    if existing is None or not existing.strip():
        return block, "新建"
    if LEGACY_MARK in existing.splitlines()[0]:
        return block, "替换旧版 harness 管理的整个文件"
    nb, ne = existing.count(BEGIN), existing.count(END)
    if nb == ne == 0:
        if LEGACY_MARK in existing:
            raise InstallError("入口文件中间有旧版 harness 标记，无法判断哪些是你自己写的内容；请手工整理后重试")
        return existing.rstrip("\n") + "\n\n" + block, "在末尾追加 harness 标记块"
    if nb == ne == 1 and existing.index(BEGIN) < existing.index(END):
        pre, rest = existing.split(BEGIN, 1)
        post = rest.split(END, 1)[1].lstrip("\n")
        return pre + block + post, "更新 harness 标记块"
    raise InstallError(f"入口文件里 harness 标记不完整（开始 {nb} 个、结束 {ne} 个）；请手工修好后重试")


HARNESS_HOOK_SCRIPTS = ("guard.py", "done_check.py")


def is_harness_hook(h):
    cmd = str(h.get("command", "")) if isinstance(h, dict) else ""
    return "harness" in cmd and any(s in cmd for s in HARNESS_HOOK_SCRIPTS)


def merge_settings(existing, python, hdir):
    """把 harness 的钩子登记进 settings.json；只替换 harness 自己的钩子，其他设置原样保留。"""
    if existing and existing.strip():
        try:
            data = json.loads(existing)
        except json.JSONDecodeError as e:
            raise InstallError(f"settings.json 不是标准 JSON（第 {e.lineno} 行），可能带了注释；请先修好再安装")
    else:
        data = {}
    if not isinstance(data, dict):
        raise InstallError("settings.json 顶层不是对象；请先修好再安装")
    hooks = data.get("hooks")
    hooks = {} if hooks is None else hooks
    if not isinstance(hooks, dict):
        raise InstallError("settings.json 的 hooks 不是对象；请先修好再安装")
    frag = json.loads((ROOT / "platforms" / "claude" / "settings.fragment.json").read_text(encoding="utf-8"))
    for entries in frag["hooks"].values():
        for e in entries:
            for h in e["hooks"]:
                h["command"] = h["command"].replace("<PYTHON>", f'"{python}"').replace("<HARNESS_ROOT>", hdir.as_posix())
    for event, entries in frag["hooks"].items():
        current = hooks.get(event)
        current = [] if current is None else current
        if not isinstance(current, list):
            raise InstallError(f"settings.json 的 hooks.{event} 不是列表；请先修好再安装")
        cleaned = []
        for e in current:  # 只去掉 harness 自己的钩子，用户写在同一条目里的保留
            if isinstance(e, dict) and isinstance(e.get("hooks"), list):
                kept = [h for h in e["hooks"] if not is_harness_hook(h)]
                if kept:
                    cleaned.append({**e, "hooks": kept})
            else:
                cleaned.append(e)
        hooks[event] = cleaned + entries
    data["hooks"] = hooks
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


# ---------- 安装 ----------

class Installer:
    def __init__(self, target, dry_run):
        self.target, self.dry = Path(target).expanduser(), dry_run
        self.stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        self.actions = []

    def backup(self, p, move=False):
        if not p.exists():
            return
        b = self.target / ".harness-backup" / self.stamp / p.relative_to(self.target)
        self.actions.append(f"{'移走' if move else '备份'} {p} → {b}")
        if self.dry:
            return
        b.parent.mkdir(parents=True, exist_ok=True)
        if move:
            shutil.move(str(p), str(b))
        else:
            (shutil.copytree if p.is_dir() else shutil.copy2)(p, b)

    def write(self, p, text):
        self.actions.append(f"写入 {p}")
        if not self.dry:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")

    def replace_tree(self, src, dst, marker=True):
        self.backup(dst, move=True)
        self.actions.append(f"复制 {src.relative_to(ROOT)} → {dst}")
        if not self.dry:
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "tests"))
            if marker:
                (dst / MARKER).write_text("由 harness install.py 安装\n", encoding="utf-8")


def antigravity_adjacent_entries(t):
    candidates = [t / "GEMINI.md", t / "rules" / "AGENTS.md", t / "rules" / "GEMINI.md"]
    if t.name == "config" and t.parent.name == ".gemini":
        candidates.extend([t.parent / "AGENTS.md", t.parent / "GEMINI.md"])
    dups = []
    for p in candidates:
        if p.is_file():
            txt = p.read_text(encoding="utf-8", errors="replace")
            if any(m in txt for m in (BEGIN, END, LEGACY_MARK)):
                dups.append(str(p))
    return dups


def plan_conflicts(platform, t, force):
    if platform == "antigravity":
        dups = antigravity_adjacent_entries(t)
        if dups:
            raise InstallError("相邻全局规则文件已含 harness 标记，安装会导致多份 .md 重复注入上下文："
                               + "、".join(dups) + "。请先清理上述重复文件后再安装")
    conflicts = []
    for name in SKILLS:
        d = t / "skills" / name
        if d.exists() and not (d / MARKER).exists() and name not in ADOPTED_SKILLS:
            conflicts.append(f"skills/{name}")
    if platform == "claude":
        for f in sorted((ROOT / "platforms" / "claude" / "agents").glob("*.md")):
            dst = t / "agents" / f.name
            if dst.exists() and AGENT_MARKER not in dst.read_text(encoding="utf-8", errors="replace"):
                conflicts.append(f"agents/{f.name}")
    if conflicts and not force:
        raise InstallError("目标里已有同名、但不是 harness 装的内容：" + "、".join(conflicts)
                           + "。确认可以替换（会先备份）就加 --force 重试")


def install(platform, target, dry_run, force=False):
    errors = check()
    if errors:
        print("检查未通过，不安装：")
        for e in errors:
            print(f"  - {e}")
        return 1
    ins = Installer(target, dry_run)
    t, hdir, spec = ins.target, ins.target / "harness", PLATFORM[platform]
    entry = t / spec["entry"]
    try:
        # 先把所有可能失败的判断做完，再动任何文件。
        plan_conflicts(platform, t, force)
        new_entry, how = merge_entry(entry.read_text(encoding="utf-8") if entry.exists() else None,
                                     entry_block(platform, hdir))
        if platform == "antigravity":
            nbytes = len(new_entry.encode("utf-8"))
            if nbytes >= ANTIGRAVITY_FILE_LIMIT:
                raise InstallError(f"合并后的 AGENTS.md 共 {nbytes} 字节，达到或超过 Antigravity 单文件上限 "
                                   f"{ANTIGRAVITY_FILE_LIMIT:,} 字节；请精简入口文件里的自定义内容后重试")
        if platform == "claude":
            settings = t / "settings.json"
            new_settings = merge_settings(settings.read_text(encoding="utf-8") if settings.exists() else None,
                                          Path(sys.executable).as_posix(), hdir)
    except InstallError as e:
        print(f"未安装：{e}")
        return 1
    # 1. 守则与细则副本，以及平台专属工具
    ins.replace_tree(CORE, hdir, marker=False)
    extra, label = spec["extra"] or ("", "")
    if extra and (ROOT / "platforms" / platform / extra).is_dir():
        ins.actions.append(f"复制{label} → {hdir / extra}")
        if not dry_run:
            shutil.copytree(ROOT / "platforms" / platform / extra, hdir / extra,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    # 2. 入口文件
    ins.backup(entry)
    ins.actions.append(f"入口 {entry.name}：{how}")
    ins.write(entry, new_entry)
    # 3. 旧版 skill 移走，新 skill 装上
    for name in LEGACY_SKILLS:
        ins.backup(t / "skills" / name, move=True)
    for name in SKILLS:
        dst = t / "skills" / name
        ins.replace_tree(ROOT / "skills" / name, dst)
    # 4. Claude 专属：子代理与拦截器登记
    if platform == "claude":
        for f in sorted((ROOT / "platforms" / "claude" / "agents").glob("*.md")):
            dst = t / "agents" / f.name
            ins.backup(dst)
            ins.write(dst, f.read_text(encoding="utf-8").replace("<SKILLS_DIR>", (t / "skills").as_posix()))
        ins.backup(t / "settings.json")
        ins.write(t / "settings.json", new_settings)
    print(("预演（未写入）" if dry_run else "已安装") + f"：{platform} → {t}")
    for a in ins.actions:
        print(f"  - {a}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    p = sub.add_parser("install")
    p.add_argument("--platform", choices=sorted(PLATFORM), required=True)
    p.add_argument("--target")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--force", action="store_true", help="替换同名但不是 harness 装的 skill/子代理（先备份）")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        errors = check()
        for e in errors:
            print(f"问题：{e}")
        print("检查通过" if not errors else f"共 {len(errors)} 个问题")
        return 1 if errors else 0
    return install(a.platform, a.target or PLATFORM[a.platform]["default"], a.dry_run, a.force)


if __name__ == "__main__":
    sys.exit(main())
