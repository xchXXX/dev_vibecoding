#!/usr/bin/env python3
"""Claude Code Stop 钩子（收工检查）。助手准备结束这一轮时检查：
  - 本轮写过的任务是不是停在半路（该交审查、该验收、该登记完成），登记有没有违规；
  - 本轮是不是在请用户批准改动，却没有把方案写进任务、登记 plan-ready；
  - 改了代码之后有没有跑测试、是不是“0 个测试”。
所有问题合在一条反馈里。已经被叫回来一次（stop_hook_active）时放行，避免死循环。
任何意外（读不到记录等）都放行，不打断助手。拦截器（guard.py）也复用这里读会话记录的函数。
"""
import shlex
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# 阶段登记工具：安装后在 <harness>/tools/，仓库里在 core/tools/
for _tools in (Path(__file__).resolve().parent.parent / "tools",
               Path(__file__).resolve().parents[3] / "core" / "tools"):
    if (_tools / "task.py").is_file():
        sys.path.insert(0, str(_tools))
        break
try:
    import task as task_tool
except ImportError:
    task_tool = None

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
TASK_REF = re.compile(r"((?:[A-Za-z]:)?[^\s\"'`=]*?)docs/tasks/(\d{8}-[a-z0-9][a-z0-9-]*)")
NEW_CMD = re.compile(r"task\.py\S*\s+new\s+(\S+)\s+(\d{8}-[a-z0-9][a-z0-9-]*)")
TASK_ID = re.compile(r"\d{8}-[a-z0-9][a-z0-9-]*")
STAGES = {"plan-ready", "approved", "docs", "tests", "implemented", "review", "batch", "acceptance", "done", "paused",
          "resume"}
# 子代理类型：登记审查结果前要派过审查者，登记验收结果前要派过验收者
# 登记这些结果之前，必须真的派过对应的独立子代理（文档审查也由审查者做）
WANTED_AGENT = {"review": ("reviewer", "审查", "review"), "docs": ("reviewer", "审查", "review"),
                "acceptance": ("acceptor", "验收", "accept")}
# 系统插进来的“用户消息”：后台任务完成通知、提醒等，不是用户新的一轮请求
INJECTED = ("<task-notification>", "Stop hook feedback", "[SYSTEM NOTIFICATION")
REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
# 在请用户批准“改动方案”（不含“强推前请你确认”“两个要求你选一个”这类）
ASKS_APPROVAL = re.compile(r"(等你|请你|你)批准|批准(后|之后)我|批准方案|同意(这个|这份)?方案|"
                           r"同意(后|之后)我(就|再)?(改|修|动手|开始)")
QUOTE = re.compile(r"--quote(?:=|\s+)(?:\"([^\"]*)\"|'([^']*)'|(\S+))")
SUBAGENT_TOOLS = {"Agent", "Task"}
NON_CODE = re.compile(r"\.(md|markdown|txt|rst|adoc|log|csv|png|jpe?g|gif|svg|pdf|lock)$", re.I)
SKIP_DIRS = re.compile(r"(^|/)(\.tmp|\.artifacts|\.claude|docs|node_modules|\.git)/")
TEST_CMD = re.compile(
    r"\b(pytest|py\.test|unittest|nose2|tox|nox|jest|vitest|mocha|rspec|phpunit|ctest)\b"
    r"|\b(npm|pnpm|yarn|bun)\s+(run\s+)?test\b|\bgo\s+test\b|\bcargo\s+test\b"
    r"|\bmake\s+(test|check)\b|\bdotnet\s+test\b|\b(mvn|gradlew?)\b.*\btest\b")
ZERO_TESTS = re.compile(
    r"Ran 0 tests|NO TESTS RAN|no tests ran|collected 0 items|No tests found|No test files found"
    r"|no tests to run|no test files|running 0 tests|\b0 passing\b", re.I)
SOME_TESTS = re.compile(r"Ran [1-9]\d* tests?|\b[1-9]\d* (passed|failed|passing)\b|running [1-9]\d* tests?"
                        r"|collected [1-9]\d* items?|^(ok|FAIL)\s+\S+", re.I | re.M)
# 命令没真正执行：找不到命令、缺模块，或者被权限/用户/拦截器挡下（这几句是 Claude Code 实际给出的原话）。
NOT_RUN = re.compile(r"command not found|No module named|is not recognized as|No such file or directory", re.I)
# 工具调用被挡下、根本没执行（拦截器、权限、用户拒绝）：这些调用当作没发生
# 只看结果开头：测试输出中间出现这些字不算被挡下
BLOCKED = re.compile(r"^\s*(?:Error:\s*)?(?:<tool_use_error>\s*.{0,80}?has not run yet|(?:<tool_use_error>\s*)?"
                     r"(?:harness 拦截|This command requires approval|Permission for this .{0,20}was denied"
                     r"|The user doesn't want to proceed|The tool use was rejected))", re.I | re.S)
# 命令开头是这些的，只是安装、搜索或提交，不算跑测试。
NOT_A_TEST_RUN = {"pip", "pip3", "grep", "rg", "git", "cat", "echo", "ls", "find", "sed",
                  "head", "tail", "less", "vim", "nano", "code", "brew", "apt", "apt-get"}
# 这些工具既能跑测试（uv run pytest）也能装包（uv pip install pytest），看第二个词。
RUNNERS = {"uv", "poetry", "pdm", "hatch", "pipenv", "npm", "pnpm", "yarn", "bun"}
INSTALL_WORDS = {"pip", "add", "install", "i", "sync", "lock", "remove", "update", "upgrade"}
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]+\.py$|_test\.(py|go)$"
                       r"|\.(test|spec)\.[jt]sx?$")


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(text_of(c.get("text") or c.get("content") or "") if isinstance(c, dict) else str(c)
                         for c in content)
    return ""


def user_text(entry):
    """用户消息里用户自己写的话：去掉系统附加的提醒块（时区等）。"""
    return REMINDER.sub("", text_of((entry.get("message") or {}).get("content"))).strip()


def is_user_prompt(entry):
    # isMeta：加载 skill、钩子反馈等系统插入的内容，不是用户的新一轮请求。
    if entry.get("type") != "user" or entry.get("isSidechain") or entry.get("isMeta"):
        return False
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, list) and any(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
        return False
    text = user_text(entry)
    has_media = isinstance(content, list) and any(isinstance(c, dict) and c.get("type") in ("image", "document")
                                                  for c in content)
    # 只剩提醒块（没有用户自己的话，也没有图片等附件），或者是后台完成通知、钩子反馈：不是新的一轮
    return (bool(text) or has_media) and not text.startswith(INJECTED)


def this_turn(transcript):
    entries = []
    for line in transcript.splitlines():
        try:
            entries.append(json.loads(line))
        except ValueError:
            continue
    start = max((i for i, e in enumerate(entries) if is_user_prompt(e)), default=-1)
    return entries[start + 1:]


def this_prompt(transcript):
    """本轮用户发的那条消息的文字。"""
    last = ""
    for line in transcript.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if is_user_prompt(e):
            last = user_text(e)
    return last


def blocked_ids(entries):
    """被挡下、没有执行的工具调用的 id。"""
    out = set()
    for e in entries:
        for block in (e.get("message") or {}).get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_result" and \
                    BLOCKED.search(text_of(block.get("content"))):
                out.add(block.get("tool_use_id"))
    return out


def events(entries):
    """按顺序产出 ('edit', 路径) 和 ('test', 命令, 输出)。被挡下没执行的调用不算。"""
    calls, out = {}, []
    blocked = blocked_ids(entries)
    for e in entries:
        if e.get("isSidechain"):
            continue
        for block in (e.get("message") or {}).get("content") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("id") not in blocked:
                name, tin = block.get("name"), block.get("input") or {}
                if name in EDIT_TOOLS:
                    out.append(["edit", tin.get("file_path") or tin.get("notebook_path") or ""])
                elif name == "Bash":
                    item = ["test", tin.get("command", ""), ""]
                    calls[block.get("id")] = item
                    out.append(item)
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in calls:
                calls[block["tool_use_id"]][2] = text_of(block.get("content"))
    return out


def is_code(path, root):
    """项目目录里的代码文件；项目外的（临时探查脚本等）、文档和临时目录都不算。"""
    p = path.replace("\\", "/")
    if not p:
        return False
    try:
        p = Path(p).resolve().relative_to(Path(root).resolve()).as_posix()
    except (ValueError, OSError):
        return False
    return not NON_CODE.search(p) and not SKIP_DIRS.search("/" + p)


def leading_words(segment):
    words = [w for w in segment.strip().split() if not ("=" in w and not w.startswith("-"))]
    while words and words[0] in ("sudo", "env", "time", "nohup", "command"):
        words = words[1:]
    return [os.path.basename(words[0])] + words[1:2] if words else []


def is_test_segment(segment):
    words = leading_words(segment)
    if not words or not TEST_CMD.search(segment) or words[0] in NOT_A_TEST_RUN:
        return False
    return not (words[0] in RUNNERS and len(words) > 1 and words[1] in INSTALL_WORDS)


def ran_tests(cmd, output, wanted):
    """这条 Bash 命令算不算“真的跑了测试”：按 && ; | 分段，有一段是测试命令即可。"""
    if wanted:
        hit = wanted in cmd
    else:
        hit = any(is_test_segment(seg) for seg in re.split(r"&&|\|\||;|\||\n", cmd))
    return hit and (not NOT_RUN.search(output) or bool(SOME_TESTS.search(output)))


def zero_tests(output):
    return bool(ZERO_TESTS.search(output)) and not SOME_TESTS.search(output)


def declared_command(root):
    f = Path(root) / "config" / "ai" / "harness.json"
    try:
        return (json.loads(f.read_text(encoding="utf-8")).get("test_command") or "").strip()
    except (OSError, ValueError, AttributeError):
        return ""


def project_has_tests(root):
    if declared_command(root):
        return True
    try:
        files = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=root,
                               capture_output=True, text=True, timeout=5).stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        files = []
    if not files:  # 不是 git 仓库：浅层扫描
        for base, dirs, names in os.walk(root):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules", ".venv", "venv", ".tmp")]
            if base[len(str(root)):].count(os.sep) > 3:
                dirs[:] = []
            files += [os.path.relpath(os.path.join(base, n), root).replace(os.sep, "/") for n in names]
            if len(files) > 20000:
                break
    if any(TEST_FILE.search(f) for f in files):
        return True
    try:
        script = json.loads((Path(root) / "package.json").read_text(encoding="utf-8")).get("scripts", {}).get("test", "")
        return bool(script) and "no test specified" not in script
    except (OSError, ValueError, AttributeError):
        return False


AGENT_ID = re.compile(r"agentId[\"'\s:]+([0-9A-Za-z_-]{6,})")
VALID_ID = re.compile(r"[0-9A-Za-z_-]{6,}")  # 工号只许字母、数字、横线、下划线


def tool_results(entries):
    """工具调用编号 → 结果文字。"""
    return {b.get("tool_use_id"): text_of(b.get("content")) for e in entries
            for b in (e.get("message") or {}).get("content") or []
            if isinstance(b, dict) and b.get("type") == "tool_result"}


def resumed_agent(result):
    """给子代理发消息（SendMessage）的结果：发送成功时返回继续干活的那个子代理的编号，否则 None。"""
    try:
        body = json.loads(result)
    except ValueError:
        return None
    aid = body.get("resumedAgentId") if isinstance(body, dict) and body.get("success") is True else None
    return aid if isinstance(aid, str) and VALID_ID.fullmatch(aid) else None  # 格式不对当成没发成功


def launched_ids(entries):
    """派子代理那一步 → 这个子代理自己的编号。优先读系统按固定格式记下的编号字段；
    没有时才从结果文字里找，取最后一个（前台子代理的结果是“报告在前、编号在最后”，报告里提到的别的编号不算）。"""
    out = {}
    for e in entries:
        structured = e.get("toolUseResult") if isinstance(e.get("toolUseResult"), dict) else {}
        for b in (e.get("message") or {}).get("content") or []:
            if isinstance(b, dict) and b.get("type") == "tool_result":
                found = AGENT_ID.findall(text_of(b.get("content")))
                aid = structured.get("agentId") or (found[-1] if found else None)
                if aid:
                    out[b.get("tool_use_id")] = str(aid)
    return out


def card_dirs(transcript_path):
    """子代理档案卡所在的文件夹：对话记录 <目录>/<会话编号>.jsonl 旁边的 <目录>/<会话编号>/subagents。"""
    return [Path(transcript_path).with_suffix("") / "subagents"] if transcript_path else []


def read_card(cards, agent_id):
    """按工号读子代理档案卡（系统给每个子代理存的小文件，不受对话压缩影响），换算成“派它时的调用”；找不到返回 None。"""
    if not (isinstance(agent_id, str) and VALID_ID.fullmatch(agent_id)):
        return None  # 工号带路径符号之类：不认
    for d in cards or ():
        f = Path(d) / f"agent-{agent_id}.meta.json"
        try:
            card = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(card, dict):
            return ("Agent", {"subagent_type": card.get("agentType", ""), "description": card.get("description", "")})
    return None


def tool_calls(entries, include_blocked=False, cards=()):
    """主对话里实际执行了的工具调用：[(调用编号, 工具名, 输入)]（被挡下的不算，除非 include_blocked）。
    复查时给原来的审查者、验收者发消息、而且发送成功的，换算成“又派了一次同样身份的子代理”（review 手册的复查做法）；
    发给不认识的编号、或没发成功的，原样保留，不算派过子代理。
    记录里找不到派它的那一条（例如对话被压缩过）时，按工号查档案卡认人（cards：档案卡文件夹）。"""
    out, blocked = [], set() if include_blocked else blocked_ids(entries)
    results, ids, launched = tool_results(entries), launched_ids(entries), {}  # 子代理编号 → 当初派它时的调用
    for e in entries:
        if e.get("isSidechain"):
            continue
        for block in (e.get("message") or {}).get("content") or []:
            if not (isinstance(block, dict) and block.get("type") == "tool_use") or block.get("id") in blocked:
                continue
            name, tin = block.get("name"), block.get("input") or {}
            if name in SUBAGENT_TOOLS and block.get("id") in ids:
                launched[ids[block.get("id")]] = (name, tin)
            elif name == "SendMessage":
                target = resumed_agent(results.get(block.get("id"), ""))
                found = (launched.get(target) or read_card(cards, target)) if target else None
                if found:
                    name, tin = found
            out.append((block.get("id"), name, tin))
    return out


def tool_uses(entries, include_blocked=False, cards=()):
    """同 tool_calls，只要（工具名, 输入）。"""
    return [(name, tin) for _, name, tin in tool_calls(entries, include_blocked, cards)]


def norm(s):
    return str(s).replace("\\\\", "/").replace("\\", "/")


def task_root(prefix, cwd):
    prefix = prefix.rstrip("/")
    if not prefix:
        return Path(cwd)
    p = Path(prefix)
    return p if p.is_absolute() or re.match(r"^[A-Za-z]:", prefix) else Path(cwd) / p


def parse_stage_cmds(cmd, cwd):
    """从一条 Bash 命令里找出 task.py stage 登记：[(任务号或 "*", 阶段)]。认不出任务号时记为 "*"（按任意任务对待）。"""
    out = []
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()")
        lex.whitespace_split = True
        words = list(lex)
    except ValueError:
        words = cmd.split()
    for i, w in enumerate(words):
        if norm(w).endswith("task.py") and i + 2 < len(words) and words[i + 1] == "stage":
            target, stage = norm(words[i + 2]), words[i + 3] if i + 3 < len(words) else ""
            ids = TASK_ID.findall(target)
            if stage in STAGES:
                out.append((ids[-1] if ids else "*", stage))
    return out


def touched_tasks(uses, cwd):
    """本轮“写过”的任务：建任务、登记阶段、改了任务目录里的文件。只读过的不算。返回 {(项目根, 任务号)}。"""
    found = set()
    for name, tin in uses:
        if name == "Bash":
            cmd = norm(tin.get("command", ""))
            if "task.py" not in cmd:
                continue
            for root, tid in NEW_CMD.findall(cmd):
                found.add((str(task_root(root, cwd).resolve()), tid))
            for tid, _ in parse_stage_cmds(cmd, cwd):
                prefixes = [pre for pre, x in TASK_REF.findall(cmd) if x == tid]
                if prefixes:
                    found.add((str(task_root(prefixes[0], cwd).resolve()), tid))
                elif task_tool:  # 路径写成 . 或变量：算到当前项目最近的任务上
                    root = task_tool.find_project_root(cwd, cwd)
                    cur = task_tool.current_task(root) if root else None
                    if cur:
                        found.add((str(Path(root).resolve()), cur["id"]))
        elif name in EDIT_TOOLS:
            for prefix, tid in TASK_REF.findall(norm(tin.get("file_path", ""))):
                found.add((str(task_root(prefix, cwd).resolve()), tid))
    return found


def agent_kind(tin):
    """派的是哪种子代理：派的时候声明了身份（reviewer / acceptor）就按声明；
    没声明时看描述，按最先出现的那个词定（“独立验收：……GTO 审查”是验收者）。"""
    declared = str(tin.get("subagent_type", "")).lower()
    kinds = {k for k, words in WANTED_AGENT.items() if any(w in declared for w in words)}
    if kinds:
        return kinds
    text = str(tin.get("description", "")).lower()
    first = {k: min((text.find(w) for w in words if w in text), default=-1) for k, words in WANTED_AGENT.items()}
    found = [pos for pos in first.values() if pos >= 0]
    return {k for k, pos in first.items() if found and pos == min(found)}


def compliance(turn_uses, prompt, tid, cwd=".", all_uses=None, report_from=None):
    """对这个任务的登记有没有违规：
    - 登记 review / acceptance 前，自上一次登记这类结果以来没派过对应的子代理（子代理找整个会话，不限本轮）；
    - 同一轮里先登记方案写好、又登记批准；
    - 批准的“用户原话”不在用户本轮消息里。
    只报告 report_from 之后（默认：本轮）的登记，更早的问题已经过去（例如用户点过“允许”），不再翻旧账。"""
    all_uses = all_uses if all_uses is not None else turn_uses
    if report_from is None:
        report_from = len(all_uses) - len(turn_uses)
    def matches(stid):
        return tid == "*" or stid in (tid, "*")

    problems = []
    kinds, other = set(), False  # 自上一次登记结果以来派过的子代理
    for pos, (name, tin) in enumerate(all_uses):
        if name in SUBAGENT_TOOLS:
            k = agent_kind(tin)
            kinds |= k
            other = other or not k
        elif name == "Bash":
            for stid, stage in parse_stage_cmds(norm(tin.get("command", "")), cwd):
                if matches(stid) and stage in WANTED_AGENT:
                    if stage not in kinds and pos >= report_from:
                        who = "验收者（acceptor）" if stage == "acceptance" else "审查者（reviewer）"
                        problems.append(f"登记 {stage} 之前没有派独立的{who}子代理（按 review 手册派发）")
                    kinds, other = set(), False
    plan_ready_this_turn = False
    for name, tin in turn_uses:
        if name != "Bash":
            continue
        cmd = norm(tin.get("command", ""))
        for stid, stage in parse_stage_cmds(cmd, cwd):
            if not matches(stid):
                continue
            if stage == "plan-ready":
                plan_ready_this_turn = True
            elif stage == "approved":
                if plan_ready_this_turn:
                    problems.append("方案写好和批准登记在同一轮里——必须先停下来等用户回复")
                m = QUOTE.search(cmd)
                quote = next((g for g in (m.groups() if m else ()) if g), "")
                if not quote or re.sub(r"\s", "", quote) not in re.sub(r"\s", "", prompt):
                    problems.append("登记批准时记下的“用户原话”不在用户这一轮的消息里")
    if problems:
        problems.append("请登记 plan-ready 重新等用户批准，或补派子代理后重新登记结果")
    return list(dict.fromkeys(problems))


def flow_problem(cwd, entries, prompt, all_entries=None, last_message="", cards=()):
    """本轮写过的任务停在半路或登记不合规，或在请用户批准却没登记方案，就叫回去。"""
    if task_tool is None:
        return []
    uses = tool_uses(entries, cards=cards)
    all_uses = tool_uses(all_entries, cards=cards) if all_entries is not None else uses
    # 被挡下的登记不算违规，但这个任务仍算本轮碰过：收工时照常提示下一步
    touched = touched_tasks(tool_uses(entries, include_blocked=True, cards=cards), cwd)
    # 这一轮改了项目文件（没碰任务文件，例如用户说“继续”）：把那个项目当前的任务也算上
    for name, tin in uses:
        fp = tin.get("file_path") if name in EDIT_TOOLS else None
        if fp and "/docs/tasks/" not in norm(fp):
            root = task_tool.find_project_root(fp, cwd)
            cur = task_tool.current_task(root) if root else None
            if cur:
                touched.add((str(Path(root).resolve()), cur["id"]))
    out = []
    for root, tid in sorted(touched):
        for t in task_tool.project_tasks(root):
            if t["id"] != tid:
                continue
            bad = compliance(uses, prompt, tid, cwd, all_uses)
            hint = task_tool.next_step_hint(t)
            if bad:
                out.append(f"任务 {tid} 的登记不合规：" + "；".join(bad))
            elif hint:
                out.append(f"任务 {tid} 还没走完流程（当前阶段：{t['stage'] or '还没有登记'}）：{hint}；"
                           "需要用户决定时登记 paused 并说明原因")
    asked = ASKS_APPROVAL.search(last_message or "")
    registered_plan = any(stage == "plan-ready" for name, tin in uses if name == "Bash"
                          for _, stage in parse_stage_cmds(norm(tin.get("command", "")), cwd))
    if asked and not registered_plan and not touched:
        out.append("你在请用户批准改动，但还没有把方案写进任务目录的 plan.md 并登记 plan-ready（task.py new / stage plan-ready）。"
                   "只写在对话里的方案，用户回复“可以”也没法登记批准；如果是请用户先做选择、还写不了方案，说明后结束即可")
    return out


def test_problem(root, entries):
    evs = events(entries)
    last_edit = max((i for i, e in enumerate(evs) if e[0] == "edit" and is_code(e[1], root)), default=-1)
    if last_edit < 0 or not project_has_tests(root):
        return None
    edited = sorted({Path(e[1]).name for e in evs if e[0] == "edit" and is_code(e[1], root)})
    wanted = declared_command(root)
    runs = [e for e in evs[last_edit + 1:] if e[0] == "test" and ran_tests(e[1], e[2], wanted)]
    names = "、".join(edited[:3]) + (" 等" if len(edited) > 3 else "")
    if not runs:
        how = f"项目规定的测试命令 `{wanted}`" if wanted else "项目原来的测试命令"
        return f"这一轮改了代码（{names}），但改完之后没有跑测试。请用{how}验证后再汇报"
    if all(zero_tests(r[2]) for r in runs):
        return f"这一轮改了代码（{names}），但改完后跑测试的结果是“0 个测试”，不算验证通过。请查明原因（例如测试被挪走、找不到测试）后再汇报"
    return None


def all_entries(transcript):
    out = []
    for line in transcript.splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def problem(event, transcript):
    """所有问题合在一条反馈里（收工检查同一轮只能叫回一次）。"""
    cwd = event.get("cwd") or "."
    root = (task_tool.find_project_root(cwd, cwd) if task_tool else None) or project_root(cwd)
    entries = this_turn(transcript)
    found = flow_problem(cwd, entries, this_prompt(transcript), all_entries(transcript),
                         event.get("last_assistant_message") or "", card_dirs(event.get("transcript_path")))
    test = test_problem(root, entries)
    if test:
        found.append(test)
    return "\n".join(f"{i}. {x}" for i, x in enumerate(found, 1)) if len(found) > 1 else (found[0] if found else None)


def main():
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if event.get("stop_hook_active"):
            return 0
        transcript = Path(event["transcript_path"]).read_text(encoding="utf-8")
        why = problem(event, transcript)
    except Exception:  # noqa: BLE001 —— 收工检查出任何意外都不能卡住助手
        return 0
    if why:
        reason = f"harness 收工检查：{why}；确实无法或不需要跑测试，就在汇报里说明原因。"
        sys.stdout.buffer.write(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False).encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
