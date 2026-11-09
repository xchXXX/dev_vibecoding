"""Create missing ops resources after checking the complete target layout."""

import argparse
import json
from pathlib import Path
import sys


DIRECTORIES = {
    "environments": "非保密环境说明与配置样例",
    "deploy": "经确认的部署资源和发布说明",
    "scripts": "本项目经验证的运维脚本",
    "runbooks": "操作、检查与恢复手册",
    "records": "实际运维任务的操作结论与证据索引",
    "lessons": "按场景分类的已验证经验正文，入口见 lessons.md",
}
README = """# 项目服务器运维入口

服务器运维使用当前可用的 `project-ops` Skill；操作前读取项目适用的 `AGENTS.md`、
相关运行手册和 [经验索引](lessons.md)。资料维护规则按 Skill 执行。
本地开发环境的服务、账号和测试数据操作使用项目自身入口，不调用该 Skill，也不新增服务器运维记录。

## 当前入口

- 操作手册：待核实项目现有入口后补充链接。
- 当前部署记录：尚无；目录初始化不代表部署成功。
- 配置与操作脚本：优先引用项目已有真源，实际使用时再补充入口。

## 资料导航

""" + "\n".join(f"- `{name}/`：{purpose}。" for name, purpose in DIRECTORIES.items()) + """

保密配置由外部注入；凭据、备份和原始日志不入 Git。
"""
LESSONS = """# 运维经验索引

先按场景或关键词定位，再打开对应条目核对适用条件。
正文放在 [lessons/](lessons/)，索引与正文维护规则按 `project-ops` Skill 执行。

## 当前经验

尚无已验证经验。

| 场景 | 检索关键词 | 经验入口 |
| --- | --- | --- |

## 已失效经验

暂无。
"""
IGNORE = """# Local secrets; only non-secret example templates may be committed.
.env
.env.*
*.env
*.local.*
!.env.example
!*.env.example
!*.example.env
# Keep raw logs and backups outside Git.
logs/
backups/
*.log
*.bak
*.dump
"""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def initialize(project_root, dry_run):
    if not project_root.strip():
        raise ValueError("--project-root must name an existing directory")
    supplied = Path(project_root).absolute()
    if any(path.is_symlink() for path in (supplied, *supplied.parents)):
        raise ValueError("Project root and its parents must not be symbolic links")
    root = supplied.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Project root must be an existing directory")

    files = {"ops/README.md": README, "ops/lessons.md": LESSONS,
             "ops/.gitignore": IGNORE}
    files.update({f"ops/{name}/.gitkeep": "" for name in DIRECTORIES})
    directories = ["ops", *(f"ops/{name}" for name in DIRECTORIES)]
    missing = []
    skipped = []
    for relative in [*directories, *files]:
        path = root / relative
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError(f"Symbolic link or outside-root target: {relative}")
        if path.exists():
            valid = path.is_dir() if relative in directories else path.is_file()
            if not valid:
                raise ValueError(f"Conflicting target type: {relative}")
            if relative in files:
                skipped.append(relative)
        else:
            missing.append(relative)

    created = []
    result = dict(ok=True, project_root=str(root), dry_run=dry_run,
                  created=created, skipped=skipped)
    if dry_run:
        result["planned"] = missing
        return result
    for relative in missing:
        path = root / relative
        if relative in directories:
            path.mkdir()
        else:
            with path.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(files[relative])
        created.append(relative)
    return result


def main():
    parser = Parser(description=__doc__)
    parser.add_argument("--project-root", required=True)
    parser.add_argument("--dry-run", action="store_true")
    try:
        args = parser.parse_args()
        result = initialize(args.project_root, args.dry_run)
    except (OSError, ValueError, RuntimeError) as error:
        print(json.dumps({"ok": False, "error": str(error)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
