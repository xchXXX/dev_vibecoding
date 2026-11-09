#!/usr/bin/env python3
"""Claude Code PreToolUse 拦截器：常见的危险操作先请用户确认。

读取 stdin 上的钩子 JSON；命中规则时输出 permissionDecision，否则不输出，交回正常权限流程。
它拦的是常见写法，不保证拦住所有变体（例如藏在脚本文件或 eval 里的命令）。
"""
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path, PurePath

# 阶段登记工具：安装后在 <harness>/tools/，仓库里在 core/tools/
for _tools in (Path(__file__).resolve().parent.parent / "tools",
               Path(__file__).resolve().parents[3] / "core" / "tools"):
    if (_tools / "task.py").is_file():
        sys.path.insert(0, str(_tools))
        break
try:
    import task as task_tool
except ImportError:  # 找不到工具时不做施工中检查，避免误拦
    task_tool = None

SEPARATORS = {";", "&&", "||", "|", "&", "\n", "(", ")"}
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}


def segments(cmd):
    """把命令按 ; && || | 切成若干段，每段是一串参数（尊重引号）。"""
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()")
        lex.whitespace_split = True
        lex.commenters = ""
        tokens = list(lex)
    except ValueError:  # 引号不配对：退回按空白切
        tokens = cmd.replace(";", " ; ").replace("&&", " && ").replace("|", " | ").split()
    seg = []
    for t in tokens:
        if t in SEPARATORS or set(t) <= set(";&|()"):
            if seg:
                yield seg
            seg = []
        else:
            seg.append(t)
    if seg:
        yield seg


def short_flags(args):
    """收集所有短选项字母：-uf → {'u','f'}。"""
    out = set()
    for a in args:
        if a.startswith("-") and not a.startswith("--") and len(a) > 1:
            out.update(a[1:])
    return out


def has(args, *names):
    return any(a == n or a.startswith(n + "=") for a in args for n in names)


def git_rule(args):
    """args 是 git 之后的全部参数。返回说明或 None。"""
    i = 0
    while i < len(args) and args[i].startswith("-"):  # 跳过 git -C x -c k=v 等全局选项
        i += 2 if args[i] in GIT_OPTS_WITH_VALUE else 1
    if i >= len(args):
        return None
    sub, rest = args[i], args[i + 1:]
    sf = short_flags(rest)
    if sub == "push":
        if has(rest, "--force", "--force-with-lease", "--force-if-includes", "--mirror") or "f" in sf:
            return "强制推送会覆盖远端历史"
        if any(a.startswith("+") for a in rest):
            return "带 + 的推送会强制覆盖远端分支"
        if has(rest, "--delete", "--prune") or "d" in sf or any(a.startswith(":") and len(a) > 1 for a in rest):
            return "推送会删除远端分支或标签"
    if sub == "reset" and has(rest, "--hard", "--merge", "--keep"):
        return "git reset --hard 会丢弃未提交的改动"
    if sub == "clean" and (has(rest, "--force") or "f" in sf):
        return "git clean 会删除未跟踪的文件"
    if sub == "branch" and ("D" in sf or (("d" in sf or has(rest, "--delete")) and ("f" in sf or has(rest, "--force")))):
        return "强制删除分支可能丢失未合并的提交"
    if sub in ("rebase", "filter-branch", "filter-repo"):
        return "改写提交历史"
    if sub == "tag" and (has(rest, "--delete", "--force") or sf & {"d", "f"}):
        return "删除或移动标签"
    if sub == "worktree" and rest[:1] == ["prune"]:
        return "清理工作区登记；当前环境看不到的路径会被误删"
    if sub == "checkout" and ("--" in rest and rest[-1:] == ["."] or has(rest, "--force") or "f" in sf):
        return "checkout 会丢弃未提交的改动"
    return None


DANGEROUS_RM_TARGETS = re.compile(r"^(/|/\*|~|~/|~/\*|\$HOME|\$\{HOME\}|\$HOME/\*?|\$\{HOME\}/\*?|[A-Za-z]:[\\/]?|/home/?|/root/?|/mnt/[a-z]/?)$")


def rm_rule(args):
    sf = short_flags(args)
    recursive = bool(sf & {"r", "R"}) or "--recursive" in args
    if not recursive:
        return None
    targets = [a for a in args if not a.startswith("-")]
    if any(DANGEROUS_RM_TARGETS.match(t) for t in targets):
        return "递归删除根目录、整个磁盘或家目录"
    return None


def bash_decision(cmd):
    for seg in segments(cmd):
        while seg and (seg[0] in ("sudo", "env", "nohup", "time", "command") or "=" in seg[0] and not seg[0].startswith("-")):
            wrapper, seg = seg[0], seg[1:]  # 去掉 sudo、环境变量赋值等前缀
            if wrapper == "sudo":  # 连同 sudo 的选项一起去掉，如 sudo -u x
                while seg and seg[0].startswith("-"):
                    seg = seg[2:] if seg[0] in ("-u", "-g", "-C", "-D", "-h", "-p", "-r", "-t", "-U") else seg[1:]
        if not seg:
            continue
        prog = PurePath(seg[0]).name
        if prog == "git":
            why = git_rule(seg[1:])
            if why:
                return "ask", why
        elif prog == "rm":
            why = rm_rule(seg[1:])
            if why:
                return "deny", why
        elif prog in ("docker", "podman") and "prune" in seg and any(a in seg for a in ("system", "image", "volume", "builder")):
            return "ask", "全局清理容器资源"
    return None


SECRET_NAMES = [
    (re.compile(r"^\.env(\..+)?$"), ".env 文件存放密钥"),
    (re.compile(r".*\.(pem|key|p12|pfx)$"), "密钥或证书文件"),
    (re.compile(r"^id_(rsa|ed25519|ecdsa|dsa)$"), "SSH 私钥"),
]


def path_decision(path):
    p = path.replace("\\", "/")
    name = p.rsplit("/", 1)[-1]
    if ".example" in name or name.endswith(".sample") or name.endswith(".template"):
        return None
    if re.search(r"(^|/)config/local/", p):
        return "ask", "config/local/ 存放本机配置和密钥"
    for pattern, why in SECRET_NAMES:
        if pattern.match(name):
            return "ask", why
    return None


PATH_TOOLS = ("Read", "Write", "Edit", "MultiEdit", "NotebookEdit")


WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
# 这些地方不算“改项目”：写方案和任务记录、临时文件。路径里任何一段匹配都算（子项目也适用）。
FREE_PARTS = ("/docs/tasks/", "/.tmp/", "/.artifacts/")
PROGRESS_FILE = re.compile(r"/docs/tasks/[^/]+/progress\.md$")


def flow_decision(path, cwd, tin=None):
    """施工中检查：改项目文件前，最近的那个未完成任务必须已经批准、且停在允许改动的阶段。"""
    if task_tool is None or not cwd:
        return None
    full = "/" + Path(path).resolve().as_posix().lstrip("/")
    tin = tin or {}
    new_text = str(tin.get("new_string", "")) + str(tin.get("content", "")) + "".join(
        str(x.get("new_string", "")) for x in tin.get("edits") or [] if isinstance(x, dict))
    if PROGRESS_FILE.search(full) and "[阶段]" in new_text:
        return "ask", "施工流程：阶段只能用 task.py stage 登记，不能手写到 progress.md"
    if any(part in full for part in FREE_PARTS):
        return None
    root = task_tool.find_project_root(path, cwd)
    try:
        Path(path).resolve().relative_to(Path(cwd).resolve())
    except (ValueError, OSError):
        if root is None or not (root / "docs" / "tasks").is_dir():
            return None  # 当前项目外、也不属于任何用流程管理的项目的文件（临时探查脚本等）不管
    if root is None:
        return None
    try:
        if task_tool.edit_allowed(root):
            return None
        t = task_tool.current_task(root)
    except Exception:  # noqa: BLE001 —— 检查本身出错时不拦
        return None
    if t:
        hint = task_tool.next_step_hint(t) or "方案还没批准，先等用户批准"
        why = f"施工流程：最近的任务 {t['id']} 处于 {t['stage'] or '刚建、还没登记方案'}，这个阶段不能改项目文件（{hint}）"
    else:
        why = ("施工流程：还没有已批准的任务。任何改动都要先建任务、写方案（task.py new / stage plan-ready），"
               "等用户批准后登记 approved 再动手")
    return "ask", why


def stage_decision(cmd, event):
    """登记阶段之前先查：批准是不是用户在这一轮说的、审查验收前有没有派对应的子代理。在登记发生前就拦下。"""
    if "task.py" not in cmd or "stage" not in cmd or not event.get("transcript_path"):
        return None
    try:
        import done_check  # 同目录的收工检查，复用它读会话记录的函数
        transcript = Path(event["transcript_path"]).read_text(encoding="utf-8")
        cards = done_check.card_dirs(event["transcript_path"])  # 记录里找不到派它那条时，按档案卡认人
        turn = done_check.tool_uses(done_check.this_turn(transcript), cards=cards)
        whole = done_check.tool_uses(done_check.all_entries(transcript), cards=cards)
        prompt = done_check.this_prompt(transcript)
    except Exception:  # noqa: BLE001 —— 读不到记录时不拦
        return None
    cwd = event.get("cwd") or "."
    pending = [("Bash", {"command": cmd})]
    for tid, stage in done_check.parse_stage_cmds(done_check.norm(cmd), cwd):
        bad = [x for x in done_check.compliance(turn + pending, prompt, tid, cwd, whole + pending,
                                                report_from=len(whole))  # 只查正要执行的这一条
               if not x.startswith("请登记")]
        if bad:
            if stage == "approved":
                user = "【给用户】如果你确实已经批准了这份方案，可以点“允许”。"
                tail = "。方案写好后要停下来，等用户在新的一条消息里批准"
            else:
                user = "【给用户】点“允许”表示你认可这次没有独立子代理的结果。"
                tail = ""
            return "ask", "施工流程：" + "；".join(bad) + tail + "|" + user
    return None


def decide(event):
    tool = event.get("tool_name", "")
    tin = event.get("tool_input") or {}
    if tool == "Bash":
        return bash_decision(tin.get("command", "")) or stage_decision(tin.get("command", ""), event)
    if tool in PATH_TOOLS:
        path = tin.get("file_path") or tin.get("notebook_path") or ""
        if path:
            result = path_decision(path)
            if result is None and tool in WRITE_TOOLS:
                result = flow_decision(path, event.get("cwd"), tin)
            return result
    return None


def main():
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return 0  # 读不懂输入就不干预，避免误拦
    result = decide(event)
    if result:
        decision, why = result
        if why.startswith("施工流程："):
            why, _, user = why.partition("|")
            user = user or "【给用户】如果你同意这次不走流程、直接改，可以点“允许”。"
            reason = f"harness 拦截：{why}。请按流程补齐前面的步骤；不要换写法（如 shell 命令）绕过。{user}"
        else:
            reason = f"harness 拦截：{why}。请先向用户说明影响并取得明确同意，不要换写法绕过。"
        out = json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }}, ensure_ascii=False)
        sys.stdout.buffer.write(out.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
