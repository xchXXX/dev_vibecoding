#!/usr/bin/env python3
"""任务记录与阶段登记。每个会改动文件的任务都有 docs/tasks/<任务号>/ 下的三份文件：
plan.md（方案）、progress.md（进度，含阶段登记）、acceptance.md（验收记录）。

用法：
  task.py new <项目根> <任务号> "<标题>" --level tiny|regular|gto
  task.py stage <任务目录> <阶段> "<说明>" [--result pass|fail] [--quote "<用户批准的原话>"]
  task.py status <任务目录>
  task.py check <任务目录>
  task.py scope <任务目录> <路径...>
  task.py steps ready <任务目录>
  task.py steps start <任务目录> <步骤 ID> --role <角色编号> --agent-id <agentId> --label <代理名>
  task.py steps complete <任务目录> <步骤 ID> --role <角色编号> --agent-id <agentId> --evidence <交付或验证证据>
  task.py test-run claim <任务目录> --command <命令> --scope <范围> --inputs <路径...> --owner <agentId>
  task.py test-run finish <任务目录> <run_id> --owner <agentId> --exit-code <数字> --result <结果> --code-version <版本>
  task.py test-run abandon <任务目录> <run_id> --actor <agentId> --reason <原因>
  task.py active <项目根>

登记时会检查（不合格就拒绝并说明原因）：
  方案章节齐全且没有模板占位符；“要同步的文档”表合法；关键前提写清怎么验证的、结果只有三种写法；
  “需要你决定”不能只写“无”；角色表编号格式、不重复、写范围非空；GTO 至少一个 impl- 角色、不含 test-writer；
  步骤 ID 唯一、前置存在且无环；角色表写范围不重叠；批准必须带用户原话；实现完成时核对“先改”和“实现后”文档。
  scope 归属、测试运行证据由审查/验收核对。

阶段（按顺序）：
  plan-ready   方案写好了，等用户批准（会检查方案章节是否齐全）
  approved     用户批准了方案（必须用 --quote 记下用户原话）
  implemented  实现完成、跑过受影响测试（返工修完也登记它；登记时核对“先改”和“实现后”的文档）
  review       独立审查一轮结果，--result pass|fail（P2 修完后的复查也登记 review）
  acceptance   独立验收一轮结果，--result pass|fail
  done         完成，可以向用户汇报
  paused       停下来等用户（三轮未解决、需要用户决定等），说明里写原因
  resume       用户回复后继续，回到暂停前的阶段

能改项目文件的阶段：approved、implemented（含等审查时）、review 不通过、acceptance 不通过。
不能改的阶段：还没批准（plan-ready）、审查已通过在等验收、验收已通过、done、paused。由拦截器检查。
批准后不能改任务级别：要改级别就重新登记 plan-ready，再等用户批准。
旧阶段 docs、tests、batch 已删除：登记它们会被拒绝。
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEVELS = ("tiny", "regular", "gto")
LEVEL_NAMES = {"tiny": "极小任务", "regular": "常规任务", "gto": "GTO 任务"}
ALL_SECTIONS = ("一句话建议", "改前 / 改后", "举个例子", "施工摘要", "涉及的部件", "要同步的文档", "关键前提", "为什么这样做",
                "改造要点", "实现路径", "验收点", "施工流程", "需要你决定", "详细核对区")
TINY_SECTIONS = ("一句话建议", "改造要点", "验收点", "施工流程")
STEP_STATES = ("待做", "进行中", "完成", "阻塞")
DISPATCH_SNAPSHOT = re.compile(r"（步骤派发快照：([0-9a-f]{64})）")
AC_RESULTS = ("通过", "不通过", "无法验证", "待验", "待用户")
TASK_ID = re.compile(r"^\d{8}-[a-z0-9][a-z0-9-]*$")
ROLE_ID = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
# 这些名字看不出做什么，或者像随手起的编号：不能当角色编号
ROLE_BLACKLIST = re.compile(r"^(?:agent|helper|worker|subagent)\d*$|^[abc]$")
STAGE_LINE = re.compile(r"^- \[阶段\] ([a-z-]+)(?::(pass|fail))? \| ([^|]*) \| (.*)$")
RESULT_STAGES = ("review", "acceptance")  # 这些阶段要带 --result pass|fail
REMOVED_STAGES = ("docs", "tests", "batch")  # 已删除的旧阶段，登记时明确拒绝
PLACEHOLDER = re.compile(r"<[…\u4e00-\u9fff][^<>\n]{0,60}>")  # 模板里的占位符都是 <中文…> 或 <…>
LEVEL_NOTE = re.compile(r"（级别：(tiny|regular|gto)）")
EDITABLE = {"approved", "implemented", "review:fail", "acceptance:fail"}
STATUS = {None: "draft", "plan-ready": "waiting-approval", "approved": "building", "implemented": "building",
          "review:pass": "accepting", "review:fail": "building", "acceptance:pass": "accepted",
          "acceptance:fail": "building", "paused": "paused"}


class TaskError(Exception):
    pass


# ---------- 读取 ----------

def template(name):
    for base in (HERE.parent / "templates", HERE.parents[1] / "core" / "templates"):
        p = base / name
        if p.is_file():
            return p.read_text(encoding="utf-8")
    raise TaskError(f"找不到模板 {name}")


def read(d, name):
    p = Path(d) / name
    return p.read_text(encoding="utf-8") if p.is_file() else None


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text or "", re.S)
    out = {}
    for line in (m.group(1).splitlines() if m else []):
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def set_frontmatter(text, key, value):
    if re.search(rf"^{key}:.*$", text, re.M):
        return re.sub(rf"^{key}:.*$", f"{key}: {value}", text, count=1, flags=re.M)
    return text.replace("---\n", f"---\n{key}: {value}\n", 1) if text.startswith("---\n") else text


def section(text, heading):
    m = re.search(rf"^## {re.escape(heading)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else None


def table_rows(block):
    rows = []
    for line in (block or "").splitlines():
        line = line.strip()
        if not line.startswith("|") or re.match(r"^\|[\s:|-]+\|$", line):
            continue
        rows.append([c.strip() for c in line.strip("|").split("|")])
    return rows[1:]


def tables(block):
    """把一节里的 Markdown 表切开：[[表头, 内容行, ...], ...]。空行或其他文字断开一张表。"""
    out, cur = [], []
    for line in (block or "").splitlines():
        line = line.strip()
        if not line.startswith("|"):
            if cur:
                out.append(cur)
                cur = []
            continue
        if re.match(r"^\|[\s:|-]+\|$", line):
            continue
        cur.append([c.strip() for c in line.strip("|").split("|")])
    if cur:
        out.append(cur)
    return out


def find_table(block, header):
    """按表头第一格找表，返回内容行（不含表头）；一节里有好几张表时用。"""
    for t in tables(block):
        if t and t[0] and t[0][0] == header:
            return t[1:]
    return []


def table_rows_with_header(block, header):
    """区分表格不存在与存在但没有数据行。"""
    for t in tables(block):
        if t and t[0] and t[0][0] == header:
            return t[1:]
    return None


def plan_acs(text):
    return [r[0] for r in table_rows(section(text, "验收点")) if r and re.fullmatch(r"AC-\d+", r[0])]


def plan_steps(text):
    flow = section(text, "施工流程") or ""
    rows = table_rows_with_header(flow, "步骤 ID")
    if rows is None:  # 兼容旧任务的“步骤”表，只供 status/check 阅读
        rows = find_table(flow, "步骤")
    return [r for r in rows
            if r and r[0] and not r[0].startswith("<")]


STEP_TABLE_HEADER = "步骤 ID"
STEP_EVENT_MARKER = "<!-- task.py-event -->"


def dependency_step_rows(plan):
    """返回新契约的步骤表行；旧计划没有步骤 ID 表时返回 None。"""
    return table_rows_with_header(section(plan, "施工流程") or "", STEP_TABLE_HEADER)


def step_dependencies(cell):
    raw = clean_cell(cell)
    if not raw or raw.lower() in ("无", "none", "n/a", "-"):
        return []
    return [x for x in (clean_cell(part) for part in re.split(r"[、,，;；\s]+", raw)) if x]


def step_id_is_template_placeholder(step_id):
    return bool(PLACEHOLDER.fullmatch(clean_cell(step_id)))


def step_dependency_problems(plan):
    """检查新版步骤表的唯一 ID、前置关系和无环性；不改变旧任务读取方式。"""
    rows = dependency_step_rows(plan)
    if rows is None:
        return []
    problems, by_id = [], {}
    for row in rows:
        step_id = clean_cell(row[0]) if row else ""
        if step_id_is_template_placeholder(step_id):
            continue
        if not step_id:
            problems.append("步骤 ID 不能为空")
            continue
        if step_id in by_id:
            problems.append(f"施工步骤 ID 重复：{step_id}")
        else:
            by_id[step_id] = row
        if len(row) < 5:
            problems.append(f"施工步骤 {step_id} 缺少负责人、交付物、前置 ID 或状态列")
            continue
        if not clean_cell(row[1]) or row[1].startswith("<"):
            problems.append(f"施工步骤 {step_id} 没有负责人")
        if not clean_cell(row[2]) or row[2].startswith("<"):
            problems.append(f"施工步骤 {step_id} 没有交付物")
        if clean_cell(row[4]) not in STEP_STATES:
            problems.append(f"施工步骤 {step_id} 的状态应为 {'/'.join(STEP_STATES)}")

    graph = {}
    for step_id, row in by_id.items():
        deps = step_dependencies(row[3] if len(row) > 3 else "")
        graph[step_id] = deps
        if len(deps) != len(set(deps)):
            problems.append(f"施工步骤 {step_id} 的前置步骤不能重复登记")
        for dependency in deps:
            if dependency not in by_id:
                problems.append(f"施工步骤 {step_id} 的前置步骤不存在：{dependency}")

    visiting, visited = set(), set()

    def visit(step_id, path):
        if step_id in visiting:
            cycle = path[path.index(step_id):] + [step_id] if step_id in path else [step_id]
            problems.append("施工步骤依赖形成循环：" + " → ".join(cycle))
            return
        if step_id in visited:
            return
        visiting.add(step_id)
        for dependency in graph.get(step_id, []):
            if dependency in graph:
                visit(dependency, path + [dependency])
        visiting.remove(step_id)
        visited.add(step_id)

    for step_id in graph:
        visit(step_id, [step_id])
    return problems


def clean_cell(cell):
    return re.sub(r"[*`]", "", cell or "").strip()


def role_rows(plan):
    """“本次角色与写范围”表：[(角色编号, 做什么, 写范围)]；没有这张表或没填行时为空。"""
    return [[clean_cell(c) for c in r] for r in find_table(section(plan, "施工流程") or "", "角色编号")
            if r and r[0] and not r[0].startswith("<")]


def role_name_problem(name):
    if not ROLE_ID.fullmatch(name):
        return (f"角色编号“{name}”不合规：要用“职责-对象”的小写连字符格式"
                "（小写字母、数字和连字符，例如 impl-backend、reviewer）")
    if ROLE_BLACKLIST.fullmatch(name):
        return f"角色编号“{name}”看不出做什么：换成“职责-对象”格式，例如 impl-backend、reviewer"
    return None


def role_problems(plan, level):
    """角色表（如果存在）和步骤表“谁做”的归属校验。GTO 必须有角色表，regular 可选。"""
    rows = role_rows(plan)
    if not rows:
        return ["GTO 任务的“施工流程”里要有“本次角色与写范围”表（角色编号、做什么、写范围）"] \
            if level == "gto" else []
    problems, seen = [], set()
    for r in rows:
        name = r[0]
        if name == "test-writer":
            problems.append("不再设专职测试代理（test-writer）：必要测试由写这部分代码的角色顺手写，"
                            "漏测由审查者补失败测试打回")
            continue
        bad = role_name_problem(name)
        if bad:
            problems.append(bad)
        if name in seen:
            problems.append(f"角色编号“{name}”重复；每个角色只能登记一次")
        seen.add(name)
        scope = r[2] if len(r) > 2 else ""
        if not re.sub(r"[\s\-—、,，;；/]", "", scope):
            problems.append(f"角色“{name}”的写范围是空的：写目录前缀或文件路径（例如 core/ 或 README.md）")
    if level == "gto" and not any(r[0].startswith("impl-") for r in rows):
        problems.append("GTO 任务的角色表至少要有一个实现角色（编号以 impl- 开头，例如 impl-backend）："
                        "主协调者不代做实现，实现和返工由实现角色完成")
    for r in plan_steps(plan):
        if len(r) < 2 or not r[1] or r[1].startswith("<"):
            continue
        owner = clean_cell(r[1])
        base = re.sub(r"（.*?）|\(.*?\)", "", owner).strip()
        if base == "lead" or base in seen:
            continue
        problems.append(f"施工步骤“{r[0]}”的“谁做”写了“{owner}”，不在角色表里；只能用角色表编号或 lead")
    return problems


# 反引号里含 / 的，或以常见文档扩展名结尾的，才算文件路径（`user.name` 这类字段名不算）
PATH_LIKE = re.compile(r"[^\s`]*/[^\s`]*|[^\s`/]+\.(?:md|markdown|txt|rst|adoc|json|ya?ml|toml|ini|cfg|html?|csv)", re.I)


def doc_rows(text):
    """“要同步的文档”表：[(路径列表, 什么时候改, 改什么)]。只认反引号里的路径。"""
    out = []
    for r in table_rows(section(text, "要同步的文档")):
        if not r or not r[0] or r[0].startswith("<"):
            continue
        paths = [s.strip() for s in re.findall(r"`([^`\n]+)`", r[0]) if PATH_LIKE.fullmatch(s.strip())]
        out.append((paths, r[1] if len(r) > 1 else "", r[2] if len(r) > 2 else ""))
    return out


def doc_kind(when):
    when = when.strip()
    for kind in ("先改", "实现后", "不用改"):
        if when.startswith(kind):
            return kind
    return None


def acceptance_results(text):
    """验收表：首列可以是“AC-01”，也可以是“AC-01 混合列表”这类带说明的写法。"""
    out = {}
    for r in table_rows(text or ""):
        m = re.match(r"(AC-\d+)\b", r[0]) if r else None
        if m:
            out[m.group(1)] = r[1] if len(r) > 1 else ""
    return out


VERDICTS = ("通过", "不通过", "无法验证", "待验", "待用户")


def verdict_text(value):
    """验收结论去掉加粗、反引号和空白，便于接受“**通过**”“通过：5/5”这类写法。"""
    return re.sub(r"[*`\s]", "", value or "")


def verdict_passed(value):
    text = verdict_text(value)
    return text == "待用户" or (text.startswith("通过") and not text.startswith("不通过"))


def stages(progress):
    """返回阶段登记列表 [(阶段, 结果, 时间, 说明)]。"""
    out = []
    for line in (progress or "").splitlines():
        m = STAGE_LINE.match(line.strip())
        if m:
            out.append((m.group(1), m.group(2), m.group(3).strip(), m.group(4).strip()))
    return out


def effective(events):
    """当前所处阶段（暂停时返回 paused；resume 回到暂停前）。形如 'review:fail'。"""
    current, before_pause = None, None
    for st, res, _, _ in events:
        key = f"{st}:{res}" if res else st
        if st == "paused":
            before_pause, current = current, "paused"
        elif st == "resume":
            current = before_pause
        else:
            current = key
    return current


def plan_problems(text, level, root=None):
    """方案缺了哪些必填章节，或者还留着模板占位符。"""
    problems = []
    required = TINY_SECTIONS if level == "tiny" else ALL_SECTIONS
    for name in required:
        body = section(text, name)
        if body is None:
            problems.append(f"缺少“{name}”一节")
            continue
        body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
        if PLACEHOLDER.search(re.sub(r"```.*?```|`[^`\n]*`", "", body, flags=re.S)):
            problems.append(f"“{name}”还留着模板占位符（尖括号里的提示）")
        elif not re.sub(r"[\s|:\-]", "", body):
            problems.append(f"“{name}”是空的（没有内容写“无”）")
    flow = section(text, "施工流程") or ""
    if "```mermaid" not in flow:
        problems.append("“施工流程”里没有流程图")
    if not plan_acs(text):
        problems.append("“验收点”表里没有 AC-编号")
    problems += step_dependency_problems(text)
    if level != "tiny":
        if not plan_steps(text):
            problems.append("“施工流程”里的“本次步骤与分工”表是空的")
        if section(text, "涉及的部件") is not None and not table_rows(section(text, "涉及的部件")):
            problems.append("“涉及的部件”表是空的")
        problems += doc_problems(text) + premise_problems(text) + role_problems(text, level)
    if root is not None and dependency_step_rows(text) is not None:
        problems += scope_overlap_problems(text, root)
    return problems


def premise_rows(text):
    """“关键前提”表：[(前提, 怎么验证的, 结果)]。"""
    return [(r[0], r[1] if len(r) > 1 else "", r[2] if len(r) > 2 else "")
            for r in table_rows(section(text, "关键前提")) if r and r[0] and not r[0].startswith("<")]


# “需要你决定”只写了这些，就等于没交代：单独出现（后面是结尾或标点）才算
NONE_WORDS = ("暂时没有", "目前没有", "目前无", "暂无", "暂不需要", "没有", "不需要", "无需", "无", "略", "空",
              "n/a", "n.a.", "na", "none", "nothing")
# 这些说法不管后面跟什么都算没交代
NONE_PHRASES = ("没有需要", "无需要", "不需要你决定", "无需你决定", "无需决定", "无待决", "无未验证", "没有未验证",
                "无不成立", "没有不成立", "无其他", "没有其他", "none needed", "nothing to decide", "no decision",
                "not needed")


def says_nothing(decide):
    """“需要你决定”是不是只写了“无”之类：先去掉注释、表格边框、编号、列表符号、括号和加粗，再看写了什么。"""
    text = re.sub(r"<!--.*?-->", "", decide or "", flags=re.S)
    lines = [ln for ln in text.splitlines() if ln.strip() and not re.fullmatch(r"\s*\|?[\s:\-|]+\|?\s*", ln)]
    if lines and all(ln.lstrip().startswith("|") for ln in lines):
        lines = lines[1:]  # 表格：去掉表头，只看内容行
    for ln in lines:
        s = re.sub(r"^[\s\-*•>|#]*(\[[ xX]?\]\s*)?(\d+[.、)）]\s*)?", "", ln)
        s = re.sub(r"[*|（）()【】\[\]“”\"~_]", "", s).strip().lower()
        if not s:
            continue
        if s.startswith(NONE_PHRASES) or not any(c.isalnum() for c in s):  # 只有“——”之类的符号也算没写
            return True
        for w in NONE_WORDS:
            if not s.startswith(w):
                continue
            after = s[len(w):]
            rest = after.lstrip()
            if not rest or (not after[0].isspace() and not after[0].isalnum()):
                return True  # 单独一个“无”，或“无”后面紧跟标点
            # “无”后面空一格：接文件名、代码名（英文、数字、反引号、引号）是正常句子，如“没有 `main.py` 一起改……”；
            # 接中文的仍算只写了“无”，如“无 需要你知道的是……”
            if after[0].isspace() and not (rest[0].isascii() and (rest[0].isalnum() or rest[0] in "`'\"")):
                return True
        return False
    return True  # 什么都没写


def premise_problems(text):
    """“关键前提”表写得合不合规（验证得对不对交给审查者）。
    有“不成立”或“未验证”的前提时，“需要你决定”不能只写“无”：要把它摆到用户面前。"""
    problems, flagged = [], []
    for premise, how, result in premise_rows(text):
        result = result.replace("*", "").strip()  # 允许加粗写法
        kind = next((k for k in ("不成立", "成立", "未验证") if result.startswith(k)), None)
        if kind is None:
            problems.append(f"“关键前提”的结果只能写成立、不成立或“未验证：原因”（“{premise}”现在写的是“{result}”）")
        elif kind in ("成立", "不成立") and not how.strip():
            problems.append(f"“关键前提”里“{premise}”写了{kind}，但“怎么验证的”是空的")
        elif kind == "未验证" and not re.sub(r"[\s:：,，、（）()]", "", result)[3:]:
            problems.append(f"“关键前提”里“{premise}”写了未验证，但没写原因（写成“未验证：原因”）")
        if kind in ("不成立", "未验证"):
            flagged.append(f"“{premise}”{kind}")
    if flagged and says_nothing(section(text, "需要你决定")):
        problems.append(f"关键前提里{'、'.join(flagged)}，“需要你决定”不能只写“无”：把它交给用户决定（给选项和建议），"
                        "或者说明为什么不影响用户要做的事")
    return problems


def doc_problems(text):
    """“要同步的文档”表本身写得对不对。"""
    problems = []
    for paths, when, _ in doc_rows(text):
        if doc_kind(when) == "不用改" and not re.sub(r"[\s:：,，、（）()]", "", when)[3:]:
            problems.append("“要同步的文档”里写“不用改”的行要写明原因，例如“不用改：这次不涉及接口”")
        elif doc_kind(when) is None:
            problems.append(f"“要同步的文档”里“什么时候改”只能写先改、实现后或“不用改：原因”（现在写的是“{when}”）")
        elif doc_kind(when) != "不用改" and not paths:
            problems.append("“要同步的文档”里每份要改的文档都要写出路径：用反引号括起来，路径里带 /"
                            "（例如 `docs/modules/x/contract/api.md`，根目录下的写成 `./calc.py`），"
                            "或者是 .md 等文档文件（例如 `README.md`）")
    return problems


DOC_SNAPSHOT = re.compile(r"（要同步的文档：([^）]*)）")


def doc_snapshot(plan):
    return "；".join(f"{doc_kind(w)}:{x}" for ps, w, _ in doc_rows(plan) for x in ps)


def dropped_docs(plan, events):
    """和批准时比，被删掉的文档，或者从“先改”推迟成“实现后”的文档（施工中只允许改成“不用改：原因”）。"""
    notes = [n for st, _, _, n in events if st == "approved"]
    m = DOC_SNAPSHOT.search(notes[-1]) if notes else None
    if not m:
        return []
    now = {x: doc_kind(w) for ps, w, _ in doc_rows(plan) for x in ps}
    out = []
    for item in m.group(1).split("；"):
        kind, _, path = item.partition(":")
        if path and (path not in now or (kind == "先改" and now[path] == "实现后")):
            out.append(path)
    return out


def stale_docs(d, plan, events, kind):
    """方案里标为 kind（先改 / 实现后）的文档，哪些在（第一次）批准之后还没改过。
    用第一次批准：用户改方案重新批准时，之前已经改好的文档不用再碰一次。批准时间只记到分钟。"""
    approved = [tm for st, _, tm, _ in events if st == "approved"]
    if not approved:
        return []
    try:
        since = datetime.datetime.strptime(approved[0], "%Y-%m-%d %H:%M").timestamp()
    except ValueError:
        return []
    root = Path(d).resolve().parents[2]
    out = []
    for paths, when, _ in doc_rows(plan):
        if doc_kind(when) != kind:
            continue
        for rel in paths:
            p = Path(rel) if Path(rel).is_absolute() else root / rel
            # 目录：任务记录由登记工具自己写，不算文档改动
            files = [f for f in p.rglob("*") if f.is_file() and "docs/tasks/" not in f.as_posix()] if p.is_dir() \
                else [p] if p.exists() else []
            if not any(f.stat().st_mtime >= since for f in files):
                out.append(rel)
    return out


# ---------- 不变量清单对账 ----------

INVARIANT_ID = re.compile(r"^INV-\d+$")
# 表格长这样：| 编号 | 不变量 | 测试 |
INVARIANT_EXAMPLE = ("| 编号 | 不变量 | 测试 |\n|---|---|---|\n"
                     "| INV-01 | 订单总额不能为负 | `tests/test_order.py` |")
# 首行出现这些列名，或者首行下面是分隔行，就把它当表头；都不满足时按位置取前三列
INVARIANT_HEADER_CELLS = ("编号", "测试", "测试文件", "测试路径")


def invariant_entries(text):
    """不变量清单里第一张表的表格行：[(是不是分隔行, 单元格列表)]。
    只取第一段连续的“|”行，后面的表格（例如版本记录）不参与核对；表格以外的说明文字跳过。
    分隔行按“去掉 |、-、: 和空格后为空”判断，和 Markdown 那行 |---|---| 一致。"""
    rows = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line.startswith("|"):
            if rows:
                break  # 第一张表到此结束
            continue
        if not re.sub(r"[|\-: \t]", "", line):
            rows.append((True, []))
            continue
        rows.append((False, [c.strip() for c in line.strip("|").split("|")]))
    return rows


def invariant_problems(d, plan, level):
    """项目有 docs/domain/invariants.md 时，列出登记 implemented 前还没落实的不变量（空列表表示通过）。
    只核对文件里第一张表。首行含“编号”“测试”这类列名、或首行下面是分隔行时，把它当表头，
    表头下面必须有分隔行；否则按位置取前三列（编号、不变量、测试）逐行核对。
    先核对表格格式，再核对每个不变量有没有配测试、测试文件在不在、文件里有没有出现编号；
    覆盖得好不好交给审查者。"""
    if level == "tiny":
        return []
    root = Path(d).resolve().parents[2]
    p = root / "docs" / "domain" / "invariants.md"
    if not p.is_file():
        return []
    entries = invariant_entries(p.read_text(encoding="utf-8"))
    if not entries:
        return []
    problems = []
    first_sep, first_cells = entries[0]
    # 表头信号：首行有认识列名，或者首行下面紧跟分隔行；都没有时首行也是数据行
    is_header = not first_sep and (
        (len(entries) > 1 and entries[1][0])
        or any(re.sub(r"[*`\s]", "", c) in INVARIANT_HEADER_CELLS for c in first_cells))
    if is_header:
        header, rest = first_cells, entries[1:]
        data = [cells for is_sep, cells in rest if not is_sep]
        # 表头下面必须是分隔行，否则 Markdown 把整段渲染成纯文本；
        # 空行会把第一张表截断，所以“表头 + 空行 + 数据”也会在这里报出来
        if len(entries) < 2 or not entries[1][0]:
            problems.append("表头下面那行要是分隔行（`|---|---|---|`），否则渲染不出表格")
        id_col = header.index("编号") if "编号" in header else 0
        test_col = header.index("测试") if "测试" in header else 2
    else:
        data = [cells for is_sep, cells in entries if not is_sep]
        id_col, test_col = 0, 2
    for cells in data:
        inv = cells[id_col] if id_col < len(cells) else ""
        if not inv:
            problems.append("表格里有一行的“编号”是空的：每行都要有一个编号，写成 INV- 加数字（例如 INV-01）")
            continue
        if not INVARIANT_ID.fullmatch(inv):
            problems.append(f"“{inv}”不是合规的编号：编号要写成 INV- 加数字（例如 INV-01），"
                            "列数也要对齐表头")
            continue
        raw = cells[test_col] if test_col < len(cells) else ""
        rel = raw.strip().strip("`").strip().replace("\\", "/")
        if not rel:
            problems.append(f"{inv} 没配测试：“测试”列要写覆盖它的测试文件路径"
                            "（相对项目根，例如 tests/test_order.py）")
            continue
        test_file = Path(rel) if Path(rel).is_absolute() else root / rel
        if not test_file.is_file():
            problems.append(f"{inv} 的测试文件不存在：{rel}")
            continue
        if inv not in test_file.read_text(encoding="utf-8", errors="replace"):
            problems.append(f"{inv} 的测试文件里没有出现这个编号：{rel}")
    return problems


def locked_level(events):
    """最近一次登记 plan-ready / approved 时记下的级别。"""
    for st, _, _, note in reversed(events):
        if st in ("approved", "plan-ready"):
            found = LEVEL_NOTE.findall(note)  # 工具把级别写在说明最后；说明或原话里夹带的不算
            return found[-1] if found else None
    return None


def load(d):
    d = Path(d)
    plan = read(d, "plan.md")
    if plan is None:
        raise TaskError(f"{d} 下没有 plan.md")
    level = frontmatter(plan).get("level", "")
    if level not in LEVELS:
        raise TaskError(f"plan.md 顶部的 level 应为 {'/'.join(LEVELS)}，实际为 {level!r}")
    events = stages(read(d, "progress.md"))
    return plan, level, events


@contextmanager
def task_file_lock(d):
    """跨进程串行化同一任务的步骤派发和测试领取。"""
    d = Path(d)
    if not d.is_dir():
        raise TaskError(f"任务目录不存在：{d}")
    lock_path = d / ".task-tool.lock"
    try:
        handle_context = lock_path.open("a+b")
    except OSError as exc:
        raise TaskError(f"无法创建任务锁文件：{lock_path}：{exc}") from exc
    with handle_context as handle:
        if os.name == "nt":
            import msvcrt
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"\0")
                handle.flush()
            handle.seek(0)
            while True:
                try:
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    import time
                    time.sleep(0.05)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def atomic_write_text(path, content):
    path = Path(path)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def task_tool_events(d):
    progress = Path(d) / "progress.md"
    if not progress.is_file():
        raise TaskError(f"{d} 下没有 progress.md")
    events = []
    for line in progress.read_text(encoding="utf-8").splitlines():
        if STEP_EVENT_MARKER not in line:
            continue
        raw = line.split(STEP_EVENT_MARKER, 1)[1].strip()
        try:
            event = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise TaskError(f"progress.md 里的 task.py 执行记录格式损坏：{raw}") from exc
        if isinstance(event, dict):
            events.append(event)
    return events


def append_task_tool_event(d, event):
    progress = Path(d) / "progress.md"
    if not progress.is_file():
        raise TaskError(f"{d} 下没有 progress.md")
    text = progress.read_text(encoding="utf-8")
    if text and not text.endswith("\n"):
        text += "\n"
    if STEP_EVENT_MARKER not in text:
        text += "\n## task.py 执行记录\n"
    rendered = json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    atomic_write_text(progress, text + f"- {STEP_EVENT_MARKER} {rendered}\n")


def project_root_for_task(d):
    d = Path(d).resolve()
    if len(d.parents) < 3:
        raise TaskError(f"无法从任务目录定位项目根目录：{d}")
    return d.parents[2]


def step_records(plan):
    rows = dependency_step_rows(plan)
    if rows is None:
        raise TaskError("这个任务没有新版步骤 ID 表；旧任务仍可 status/check，但不能用步骤派发命令")
    problems = step_dependency_problems(plan)
    if problems:
        raise TaskError("步骤表无效：" + "；".join(problems))
    return {
        clean_cell(row[0]): {
            "id": clean_cell(row[0]),
            "role": re.sub(r"（.*?）|\(.*?\)", "", clean_cell(row[1])).strip(),
            "deliverable": clean_cell(row[2]),
            "dependencies": step_dependencies(row[3]),
            "status": clean_cell(row[4]),
        }
        for row in rows if len(row) >= 5 and clean_cell(row[0])
        and not step_id_is_template_placeholder(row[0])
    }


def ready_steps(d):
    """返回当前所有依赖已完成且状态为待做的步骤 ID。"""
    plan, _, _ = load(d)
    if dependency_step_rows(plan) is None:
        return []
    records = step_records(plan)
    return [step_id for step_id, record in records.items()
            if record["status"] == "待做"
            and all(records[dependency]["status"] == "完成" for dependency in record["dependencies"])]


def update_step_status(plan, step_id, status):
    lines = plan.splitlines(keepends=True)
    in_flow = False
    for index, line in enumerate(lines):
        if re.match(r"^## ", line):
            in_flow = line.strip() == "## 施工流程"
            continue
        if not in_flow or not line.lstrip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and clean_cell(cells[0]) == step_id and cells[4] in STEP_STATES:
            cells[4] = status
            ending = "\n" if line.endswith("\n") else ""
            lines[index] = "| " + " | ".join(cells) + " |" + ending
            return "".join(lines)
    raise TaskError(f"找不到施工步骤：{step_id}")


def step_dispatch_snapshot(plan):
    """对批准时的角色和步骤定义取指纹；执行状态不属于定义。"""
    rows = dependency_step_rows(plan)
    if rows is None:
        return None
    steps = []
    for row in rows:
        if not row or step_id_is_template_placeholder(row[0]):
            continue
        steps.append({
            "id": clean_cell(row[0]),
            "owner": re.sub(r"（.*?）|\(.*?\)", "", clean_cell(row[1])).strip()
            if len(row) > 1 else "",
            "deliverable": clean_cell(row[2]) if len(row) > 2 else "",
            "dependencies": step_dependencies(row[3]) if len(row) > 3 else [],
        })
    snapshot = {"roles": role_rows(plan), "steps": steps}
    encoded = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def approved_step_snapshot(events):
    """取得最近一次方案重提之后的批准快照；重提方案后必须再次获批。"""
    last_plan_ready = max((index for index, event in enumerate(events)
                           if event[0] == "plan-ready"), default=-1)
    for index in range(len(events) - 1, last_plan_ready, -1):
        stage, _, _, note = events[index]
        if stage != "approved":
            continue
        match = DISPATCH_SNAPSHOT.search(note)
        if not match:
            raise TaskError("批准记录没有步骤派发快照；请重新登记 plan-ready 并重新取得用户批准")
        return match.group(1)
    raise TaskError("步骤派发必须在方案登记 plan-ready 并获得用户批准后进行")


def check_approved_step_snapshot(plan, events):
    if dependency_step_rows(plan) is None:
        return
    approved = approved_step_snapshot(events)
    current = step_dispatch_snapshot(plan)
    if approved != current:
        raise TaskError("当前角色表或施工步骤定义与用户批准版本不一致；请重新登记 plan-ready 并取得批准")


def planned_step_role(plan, record, role):
    if record["role"] != role:
        raise TaskError(f"步骤 {record['id']} 计划由角色 {record['role']} 负责，不能由 {role} 启动")
    roles = {row[0] for row in role_rows(plan) if row and row[0]}
    if roles and role not in roles and role != "lead":
        raise TaskError(f"角色 {role} 未登记在方案的本次角色表中")


def last_role_agent(events, role):
    for event in reversed(events):
        if event.get("type") == "step_start" and event.get("role") == role:
            return event.get("agent_id"), event.get("agent_label", "")
    return None, None


def start_step(d, step_id, role, agent_id, agent_label, replacement_reason=None, handoff=None):
    """启动可开始步骤，记录角色与代理；代理替换必须给原因和交接内容。"""
    d = Path(d)
    role, agent_id, agent_label = clean_cell(role), clean_cell(agent_id), clean_cell(agent_label)
    replacement_reason, handoff = clean_cell(replacement_reason), clean_cell(handoff)
    if not role or not agent_id or not agent_label:
        raise TaskError("启动步骤必须提供角色、agentId 和代理 label")
    with task_file_lock(d):
        plan, _, stage_events = load(d)
        check_approved_step_snapshot(plan, stage_events)
        records = step_records(plan)
        record = records.get(step_id)
        if record is None:
            raise TaskError(f"找不到施工步骤：{step_id}")
        planned_step_role(plan, record, role)
        unfinished = [dep for dep in record["dependencies"] if records[dep]["status"] != "完成"]
        if unfinished:
            raise TaskError(f"步骤 {step_id} 还不能开始，未完成的前置步骤：{'、'.join(unfinished)}")
        events = task_tool_events(d)
        bound_id, bound_label = last_role_agent(events, role)
        replacing = bound_id is not None and bound_id != agent_id
        if replacing and (not replacement_reason or not handoff):
            raise TaskError(f"角色 {role} 已绑定 agentId {bound_id}；替换代理必须同时提供原因和完整交接内容")
        if record["status"] == "完成":
            raise TaskError(f"步骤 {step_id} 已完成，不能再次启动")
        if record["status"] == "阻塞":
            raise TaskError(f"步骤 {step_id} 处于阻塞状态，先解决阻塞再启动")
        event = {
            "type": "step_start", "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "step_id": step_id, "role": role, "agent_id": agent_id, "agent_label": agent_label,
        }
        if replacing:
            event["replacement_reason"] = replacement_reason
            event["handoff"] = handoff
        if record["status"] == "待做":
            atomic_write_text(Path(d) / "plan.md", update_step_status(plan, step_id, "进行中"))
            append_task_tool_event(d, event)
            return {"step_id": step_id, "status": "进行中", "role": role, "agent_id": agent_id,
                    "agent_label": agent_label, "replaced_agent_id": bound_id if replacing else None}
        if record["status"] == "进行中":
            if not replacing and bound_id == agent_id:
                return {"step_id": step_id, "status": "进行中", "role": role, "agent_id": agent_id,
                        "agent_label": agent_label, "reused": True}
            if not replacing and bound_id is None:
                # 兼容手工标为“进行中”的步骤：首次接手时建立代理绑定。
                append_task_tool_event(d, event)
                return {"step_id": step_id, "status": "进行中", "role": role, "agent_id": agent_id,
                        "agent_label": agent_label}
            append_task_tool_event(d, event)
            return {"step_id": step_id, "status": "进行中", "role": role, "agent_id": agent_id,
                    "agent_label": agent_label, "replaced_agent_id": bound_id if replacing else None}
        raise TaskError(f"步骤 {step_id} 的状态不能启动：{record['status']}")


def complete_step(d, step_id, role, agent_id, evidence):
    """标记步骤完成，并把交付或验证证据追加到 progress.md。"""
    d = Path(d)
    role, agent_id, evidence = clean_cell(role), clean_cell(agent_id), clean_cell(evidence)
    if not evidence:
        raise TaskError("完成步骤必须提供交付或验证证据")
    with task_file_lock(d):
        plan, _, _ = load(d)
        records = step_records(plan)
        record = records.get(step_id)
        if record is None:
            raise TaskError(f"找不到施工步骤：{step_id}")
        planned_step_role(plan, record, role)
        if record["status"] != "进行中":
            raise TaskError(f"步骤 {step_id} 当前状态是 {record['status']}，只有进行中的步骤可以完成")
        events = task_tool_events(d)
        assignment = next((event for event in reversed(events)
                           if event.get("type") == "step_start" and event.get("step_id") == step_id), None)
        if not assignment or assignment.get("role") != role or assignment.get("agent_id") != agent_id:
            raise TaskError(f"步骤 {step_id} 必须由已登记的角色和 agentId 完成")
        atomic_write_text(Path(d) / "plan.md", update_step_status(plan, step_id, "完成"))
        append_task_tool_event(d, {
            "type": "step_complete", "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "step_id": step_id, "role": role, "agent_id": agent_id, "evidence": evidence,
        })
        return {"step_id": step_id, "status": "完成", "evidence": evidence}


def relevant_input_fingerprints(d, inputs):
    root = project_root_for_task(d).resolve()
    fingerprints = {}
    if isinstance(inputs, str):
        inputs = [inputs]
    for raw in sorted({str(item).strip() for item in inputs if str(item).strip()}):
        candidate = Path(raw)
        candidate = candidate.resolve() if candidate.is_absolute() else (root / candidate).resolve()
        try:
            rel = os.path.normcase(candidate.relative_to(root).as_posix())
        except ValueError as exc:
            raise TaskError(f"相关输入必须位于项目根目录内：{raw}") from exc
        digest = hashlib.sha256()
        if candidate.is_file():
            digest.update(b"file\0")
            digest.update(candidate.read_bytes())
        elif candidate.is_dir():
            digest.update(b"directory\0")
            for child in sorted(p for p in candidate.rglob("*") if p.is_file()):
                digest.update(child.relative_to(candidate).as_posix().encode("utf-8"))
                digest.update(b"\0")
                digest.update(child.read_bytes())
                digest.update(b"\0")
        else:
            digest.update(b"missing\0")
        fingerprints[rel] = digest.hexdigest()
    if not fingerprints:
        raise TaskError("测试运行必须登记至少一个相关代码、测试或配置输入")
    bundle = json.dumps(fingerprints, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return fingerprints, hashlib.sha256(bundle).hexdigest()


def test_run_records(events):
    records = {}
    for event in events:
        run_id = event.get("run_id")
        if not run_id:
            continue
        if event.get("type") == "test_run_claim":
            records[run_id] = dict(event)
        elif event.get("type") in ("test_run_complete", "test_run_abandon", "test_run_invalidate") and run_id in records:
            records[run_id].update(event)
    return records


def claim_test_run(d, command, scope, inputs, owner):
    """跨进程原子领取测试；等价 active run 由原 runner 持有，完成结果可复用。"""
    d = Path(d)
    command, scope, owner = str(command).strip(), str(scope).strip(), str(owner).strip()
    if not command or not scope or not owner:
        raise TaskError("领取测试必须提供 command、scope 和 owner")
    input_fingerprints, fingerprint = relevant_input_fingerprints(d, inputs)
    key_inputs = sorted(input_fingerprints)
    with task_file_lock(d):
        records = test_run_records(task_tool_events(d))
        same_scope = [record for record in records.values()
                      if record.get("command") == command and record.get("scope") == scope
                      and record.get("inputs") == key_inputs]
        active = [record for record in same_scope if record.get("status") == "active"]
        if active:
            record = active[-1]
            return {"run_id": record["run_id"], "status": "active", "owner": record["owner"],
                    "should_run": False, "command": command, "scope": scope,
                    "inputs": record["inputs"], "fingerprint": record["fingerprint"],
                    "input_changed": record["fingerprint"] != fingerprint}
        matching = [record for record in records.values()
                    if record.get("command") == command and record.get("scope") == scope
                    and record.get("inputs") == key_inputs and record.get("fingerprint") == fingerprint
                    and record.get("status") == "complete"]
        if matching:
            record = matching[-1]
            return {"run_id": record["run_id"], "status": "reused", "owner": record["owner"],
                    "should_run": False, "command": command, "scope": scope,
                    "inputs": record["inputs"], "fingerprint": fingerprint,
                    "exit_code": record.get("exit_code"), "result": record.get("result"),
                    "code_version": record.get("code_version")}
        for record in same_scope:
            if record.get("status") == "complete" and record.get("fingerprint") != fingerprint:
                append_task_tool_event(d, {
                    "type": "test_run_invalidate",
                    "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                    "run_id": record["run_id"], "status": "stale", "owner": record["owner"],
                    "command": record["command"], "scope": record["scope"], "inputs": record["inputs"],
                    "fingerprint": record["fingerprint"], "current_fingerprint": fingerprint,
                    "reason": "相关输入指纹变化",
                })
        run_id = "TR-" + uuid.uuid4().hex[:12]
        event = {
            "type": "test_run_claim", "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "run_id": run_id, "status": "active", "command": command, "scope": scope,
            "inputs": key_inputs, "input_fingerprints": input_fingerprints, "fingerprint": fingerprint,
            "owner": owner,
        }
        append_task_tool_event(d, event)
        return {"run_id": run_id, "status": "claimed", "owner": owner, "should_run": True,
                "command": command, "scope": scope, "inputs": key_inputs,
                "input_fingerprints": input_fingerprints, "fingerprint": fingerprint}


def finish_test_run(d, run_id, owner, exit_code, result, code_version):
    d = Path(d)
    owner, result, code_version = str(owner).strip(), str(result), str(code_version).strip()
    if not owner or not result or not code_version:
        raise TaskError("完成测试运行必须提供 owner、result 和 code_version")
    try:
        exit_code = int(exit_code)
    except (TypeError, ValueError) as exc:
        raise TaskError("测试运行 exit_code 必须是整数") from exc
    with task_file_lock(d):
        records = test_run_records(task_tool_events(d))
        record = records.get(run_id)
        if not record or record.get("status") != "active":
            raise TaskError(f"测试运行 {run_id} 不存在或已不是 active 状态")
        if record.get("owner") != owner:
            raise TaskError(f"测试运行 {run_id} 由 {record.get('owner')} 领取，只有原 owner 可以登记结果")
        completed = {
            "type": "test_run_complete", "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "run_id": run_id, "status": "complete", "command": record["command"],
            "scope": record["scope"], "inputs": record["inputs"],
            "input_fingerprints": record["input_fingerprints"], "fingerprint": record["fingerprint"],
            "owner": owner, "exit_code": exit_code, "result": result, "code_version": code_version,
        }
        append_task_tool_event(d, completed)
        return {"run_id": run_id, "status": "complete", "owner": owner, "exit_code": exit_code,
                "result": result, "code_version": code_version}


def abandon_test_run(d, run_id, actor, reason):
    """由当前实际操作者显式放弃卡住的 claim，保留原 owner 与 abandon actor。"""
    d = Path(d)
    actor, reason = str(actor).strip(), str(reason).strip()
    if not actor or not reason:
        raise TaskError("放弃测试运行必须提供实际操作者和非空原因")
    with task_file_lock(d):
        records = test_run_records(task_tool_events(d))
        record = records.get(run_id)
        if not record or record.get("status") != "active":
            raise TaskError(f"测试运行 {run_id} 不存在或已不是 active 状态")
        owner = record.get("owner")
        append_task_tool_event(d, {
            "type": "test_run_abandon", "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "run_id": run_id, "status": "abandoned", "owner": owner,
            "abandoned_by": actor,
            "command": record["command"], "scope": record["scope"], "inputs": record["inputs"],
            "input_fingerprints": record["input_fingerprints"], "fingerprint": record["fingerprint"],
            "reason": reason,
        })
        return {"run_id": run_id, "status": "abandoned", "owner": owner,
                "abandoned_by": actor, "reason": reason}


# ---------- 阶段规则 ----------

def allowed_next(level, events):
    cur = effective(events)
    if cur == "paused":
        return {"resume"}
    if cur in ("done",):
        return set()
    review_levels = level != "tiny"
    nxt = {
        None: {"plan-ready"},
        "plan-ready": {"plan-ready", "approved"},
        "approved": {"implemented", "plan-ready"},
        "implemented": {"implemented", "plan-ready"} | ({"review"} if review_levels else {"done"}),
        "review:pass": {"acceptance", "plan-ready", "review"},
        "review:fail": {"implemented", "plan-ready"},
        "acceptance:pass": {"done", "plan-ready"},
        "acceptance:fail": {"implemented", "plan-ready"},
    }.get(cur, set())
    # 验收返工修完后，回到原验收者复验（不必重新审查；影响审查依据时也可以再审）
    if cur == "implemented" and review_levels:
        last = [f"{s}:{r}" for s, r, _, _ in events if s in ("review", "acceptance")]
        if last and last[-1] == "acceptance:fail":
            nxt |= {"acceptance"}
    return nxt | {"paused"}


def register(d, stage, note, result=None, quote=None, now=None):
    d = Path(d)
    plan, level, events = load(d)
    if not note.strip():
        raise TaskError("说明不能为空")
    if stage in REMOVED_STAGES:
        raise TaskError(f"旧阶段 {stage} 已删除：常规和 GTO 任务批准后直接登记 implemented，"
                        "全部实现完成后统一走一次 review 和一次 acceptance；不再分批，也不单独登记文档审查或前置测试")
    if stage in RESULT_STAGES and result not in ("pass", "fail"):
        raise TaskError(f"{stage} 必须带 --result pass 或 --result fail")
    if stage not in RESULT_STAGES and result:
        raise TaskError("只有 review、acceptance 带 --result")
    locked = locked_level(events)
    if locked and locked != level and stage != "plan-ready":
        raise TaskError(f"方案登记时是{LEVEL_NAMES[locked]}，现在 plan.md 写的是{LEVEL_NAMES[level]}。"
                        "改级别要重新登记 plan-ready，再等用户批准")
    nxt = allowed_next(level, events)
    if stage not in nxt:
        cur = effective(events) or "（还没有登记）"
        raise TaskError(f"现在处于 {cur}，下一步只能登记：{'、'.join(sorted(nxt)) or '（任务已完成，新改动请新建任务）'}")
    if stage in ("plan-ready", "approved"):
        problems = plan_problems(plan, level, project_root_for_task(d))
        if problems:
            raise TaskError(f"方案还不完整（{LEVEL_NAMES[level]}）：" + "；".join(problems))
    if stage == "approved" and not (quote or "").strip():
        raise TaskError("登记 approved 必须用 --quote 记下用户批准的原话；用户还没批准就不能登记")
    if stage == "implemented" and level != "tiny":  # 施工中改了文档表，再核一遍
        problems = doc_problems(plan)
        dropped = dropped_docs(plan, events)
        if dropped:
            problems.append(f"这些文档和批准时不一样了（被删掉，或从“先改”推迟成“实现后”）：{'、'.join(dropped)}。"
                            "施工中只能改成“不用改：原因”；要换文档或推迟，属于改方案，重新登记 plan-ready")
        if problems:
            raise TaskError("“要同步的文档”有问题：" + "；".join(problems))
    # “先改”与“实现后”的文档都在实现完成时核对（不再单设独立文档审查门禁）
    if stage == "implemented" and level != "tiny":
        for kind in ("先改", "实现后"):
            stale = stale_docs(d, plan, events, kind)
            if stale:
                raise TaskError(f"方案里标为“{kind}”的文档在批准之后还没改过：{'、'.join(stale)}。"
                                + ("先把它们改成“改完后应该是什么样”，再登记 implemented" if kind == "先改"
                                   else "按实际结果改好它们，再登记 implemented")
                                + "；确实不用改的，在“要同步的文档”里写成“不用改：原因”，并在 progress.md 记一笔")
    # 项目有不变量清单时，登记 implemented 前逐条对账测试
    if stage == "implemented":
        problems = invariant_problems(d, plan, level)
        if problems:
            raise TaskError("登记 implemented 前要核对 docs/domain/invariants.md 里的不变量："
                            + "；".join(problems)
                            + "。每个不变量都要指向覆盖它的测试文件，表格写成：\n" + INVARIANT_EXAMPLE)
    if stage == "done" and level != "tiny":
        results = acceptance_results(read(d, "acceptance.md"))
        bad = [ac for ac in plan_acs(plan) if not verdict_passed(results.get(ac))]
        if bad:
            raise TaskError(f"acceptance.md 里这些验收点还没写“通过”或“待用户”：{'、'.join(bad)}。"
                            "结论列写“通过”即可（也可以写“通过：5/5”或“**通过**”），不要把操作过程写进结论列")
    if stage == "done":
        open_steps = [r[0] for r in plan_steps(plan) if len(r) >= 5 and r[-1] in ("待做", "进行中")]
        if open_steps:
            raise TaskError(f"plan.md 施工步骤表里这些步骤的状态还是待做/进行中：{'、'.join(open_steps)}。"
                            "按实际情况改成“完成”（或“阻塞”并说明）后再登记 done")
    when = (now or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M")
    text = note.strip().replace("\n", " ")
    if quote:
        text += f"（用户原话：“{quote.strip()}”）"
    if stage == "approved" and level != "tiny" and doc_snapshot(plan):
        text += f"（要同步的文档：{doc_snapshot(plan)}）"
    if stage in ("plan-ready", "approved"):
        text += f"（级别：{level}）"
    if stage == "approved":
        dispatch_snapshot = step_dispatch_snapshot(plan)
        if dispatch_snapshot:
            text += f"（步骤派发快照：{dispatch_snapshot}）"
    key = f"{stage}:{result}" if result else stage
    progress = read(d, "progress.md") or ""
    (d / "progress.md").write_text(progress.rstrip("\n") + f"\n- [阶段] {key} | {when} | {text}\n", encoding="utf-8")
    events = stages(read(d, "progress.md"))
    status = STATUS.get(effective(events))
    if effective(events) == "done":
        pending = level != "tiny" and any(
            verdict_text(v) == "待用户" for v in acceptance_results(read(d, "acceptance.md")).values()
        )
        blocked = any(len(r) >= 5 and r[-1] == "阻塞" for r in plan_steps(plan))
        status = "awaiting-user" if pending or blocked else "done"
    (d / "plan.md").write_text(set_frontmatter(plan, "status", status), encoding="utf-8")
    warn = ""
    if result == "fail":
        fails = 0
        for s, r, _, _ in reversed(events):
            if s != stage and s != "implemented":
                break
            if s == stage:
                if r != "fail":
                    break
                fails += 1
        if fails >= 3:
            warn = f"\n注意：{stage} 已连续 {fails} 轮不通过。同一问题三轮未解决，按 review 手册登记 paused 并停下来问用户。"
    return f"已登记 {key}（当前状态：{status}）" + warn


# ---------- 项目级查询（供拦截器和收工检查使用） ----------

def project_tasks(root):
    base = Path(root) / "docs" / "tasks"
    out = []
    for d in sorted(base.glob("*/")) if base.is_dir() else []:
        try:
            plan, level, events = load(d)
        except (TaskError, OSError, UnicodeDecodeError):
            continue
        try:
            active = (d / "progress.md").stat().st_mtime
        except OSError:
            active = 0
        out.append({"dir": d, "id": d.name, "level": locked_level(events) or level, "stage": effective(events),
                    "plan": plan, "events": events, "active": active})
    return out


def current_task(root):
    """最近有动静的那个任务（按进度文件的修改时间，已完成的也算）。
    最近的任务已经完成时，不会退回去用更早的、停在半路的旧任务。"""
    tasks = project_tasks(root)
    return max(tasks, key=lambda t: t["active"]) if tasks else None


def find_project_root(path, cwd=None):
    """某个文件属于哪个项目：从它往上找最近的含 docs/tasks 的目录，其次 git 根目录，最后 cwd。"""
    p = Path(path).resolve()
    stop = Path(cwd).resolve() if cwd else None
    for d in [p, *p.parents]:
        if (d / "docs" / "tasks").is_dir():
            return d
        if d == stop or d.parent == d:
            break
    start = next((d for d in [p, *p.parents] if d.is_dir()), None)
    if start:
        try:
            r = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=start, capture_output=True,
                               text=True, timeout=5)
            if r.returncode == 0 and r.stdout.strip():
                return Path(r.stdout.strip())
        except (OSError, subprocess.SubprocessError):
            pass
    return stop


def edit_allowed(root):
    """能不能改项目文件：看最近有动静的未完成任务。旧任务停在可改阶段，不能替还没批准的新任务开门。"""
    t = current_task(root)
    return [t] if t and t["stage"] in EDITABLE else []


def next_step_hint(task):
    """任务停在这个阶段时，助手下一步该做什么；可以停下来时返回 None。"""
    st, level = task["stage"], task["level"]
    if st in ("paused", "done"):
        return None
    if st == "plan-ready":
        problems = plan_problems(task["plan"], level, project_root_for_task(task["dir"]))
        return ("方案不符合现在的模板（登记后被改过，或模板新加了章节），补齐后重新登记 plan-ready："
                + "；".join(problems)) if problems else None
    if st is None:
        return "方案写好后用 task.py stage plan-ready 登记，再停下来等用户批准"
    if level == "tiny":
        return "改完并跑过测试后，登记 implemented 和 done 再汇报" if st in ("approved", "implemented") else None
    return {
        "approved": "下一步：按方案实现（方案里标“先改”的文档先改好），改完跑受影响测试、对账“实现后”的文档，登记 implemented",
        "implemented": "下一步：交独立审查（review 手册），把结果登记为 review",
        "review:fail": "下一步：按审查意见修，修完登记 implemented，再交原审查者复查",
        "review:pass": "下一步：交独立验收（review 手册的验收循环），把结果登记为 acceptance"
                       + "；P2 修完后由原审查者复查，复查结果也要登记 review",
        "acceptance:fail": "下一步：按验收意见修，修完登记 implemented，再交原验收者复验",
        "acceptance:pass": "下一步：登记 done，再向用户汇报",
    }.get(st)


# ---------- 归属核对 ----------

def scope_entries(cell, root):
    """角色的写范围格 → [(路径, 是不是目录前缀)]。多个用顿号等分隔；去掉反引号、“只读”这类非路径说明。
    结尾带 / 的是目录；不带 / 的，项目里实际存在同名目录时也按目录前缀。"""
    out = []
    for item in re.split(r"[、,，;；\n]", clean_cell(cell)):
        item = re.split(r"[（(]", item.strip())[0].strip().strip("`").strip()
        if not item or item in ("只读", "无"):
            continue
        item = item.replace("\\", "/")
        is_dir = item.endswith("/") or (Path(root) / item.rstrip("/")).is_dir()
        item = item.rstrip("/")
        if item:
            out.append((item, is_dir))
    return out


def scope_entry_overlaps(left, right):
    left_path, left_is_dir = left
    right_path, right_is_dir = right
    return (left_path == right_path
            or (left_is_dir and right_path.startswith(left_path + "/"))
            or (right_is_dir and left_path.startswith(right_path + "/")))


def scope_overlap_problems(plan, root):
    """发现不同角色的写范围相交；同一角色有多个匹配项仍只有一个 owner。"""
    roles = [(row[0], scope_entries(row[2] if len(row) > 2 else "", root))
             for row in role_rows(plan) if row and row[0]]
    problems = []
    for index, (left_role, left_entries) in enumerate(roles):
        for right_role, right_entries in roles[index + 1:]:
            if left_role == right_role:
                continue
            overlap = next(((left[0], right[0]) for left in left_entries for right in right_entries
                            if scope_entry_overlaps(left, right)), None)
            if overlap:
                problems.append(f"角色“{left_role}”与角色“{right_role}”的写范围重叠："
                                f"{overlap[0]} 与 {overlap[1]}")
    return problems


def norm_path(p):
    p = (p or "").strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p.rstrip("/")


def path_owners(path, roles):
    """路径归哪些角色：目录写范围按前缀匹配，文件写范围按精确匹配。"""
    return [name for name, entries in roles
            for entry, is_dir in entries
            if (path == entry or (is_dir and path.startswith(entry + "/")))]


def cmd_scope(d, paths):
    d = Path(d)
    plan, _, _ = load(d)
    rows = role_rows(plan)
    if not rows:
        return ["任务的方案里没有“本次角色与写范围”表，先补表（角色编号、做什么、写范围）再核对归属"], 1
    root = d.resolve().parents[2]
    roles = [(r[0], scope_entries(r[2] if len(r) > 2 else "", root)) for r in rows]
    lines, ok = [], True
    for raw in paths:
        p = raw.strip()
        if Path(p).is_absolute():
            try:
                p = Path(p).resolve().relative_to(root).as_posix()
            except ValueError:
                pass
        p = norm_path(p)
        owners = list(dict.fromkeys(path_owners(p, roles)))
        if len(owners) > 1:
            ok = False
            lines.append(f"{raw} → 写范围重叠，归属不明确：{'、'.join(owners)}")
        elif owners:
            lines.append(f"{raw} → {'、'.join(owners)}")
        else:
            ok = False
            lines.append(f"{raw} → 不属于任何角色的写范围。检查角色表的写范围是否覆盖这个路径，"
                         "或者任务是否登记了对应的实现角色")
    return lines, 0 if ok else 1


# ---------- 命令 ----------

def cmd_new(root, task_id, title, level):
    if not TASK_ID.match(task_id):
        raise TaskError("任务号格式应为 YYYYMMDD-short-name（小写英文、数字、连字符）")
    if level not in LEVELS:
        raise TaskError(f"--level 应为 {'/'.join(LEVELS)}")
    d = Path(root) / "docs" / "tasks" / task_id
    if d.exists():
        raise TaskError(f"已存在：{d}")
    d.mkdir(parents=True)
    today = datetime.date.today().isoformat()
    plan = template("plan.md").replace("<任务标题>", title, 1)
    flow_comment = re.search(r"<!-- 标准流程图由 task.py new.*?-->\n", plan, re.S)
    if flow_comment:
        plan = plan.replace(flow_comment.group(0), template(f"flows/{level}.md").strip() + "\n\n", 1)
    plan = f"---\nlevel: {level}\nstatus: draft\ncreated: {today}\n---\n" + plan
    (d / "plan.md").write_text(plan, encoding="utf-8")
    (d / "progress.md").write_text(
        template("progress.md").replace("<标题>", title).replace("<YYYY-MM-DD>", today), encoding="utf-8")
    (d / "acceptance.md").write_text(template("acceptance.md").replace("<标题>", title), encoding="utf-8")
    return f"已创建 {d}（{LEVEL_NAMES[level]}）"


def cmd_status(d):
    plan, level, events = load(d)
    fm = frontmatter(plan)
    lines = [f"级别：{LEVEL_NAMES[level]}；状态：{fm.get('status', '?')}；当前阶段：{effective(events) or '还没有登记'}"]
    nxt = sorted(allowed_next(level, events))
    lines.append(f"下一步可登记：{'、'.join(nxt) or '无（已完成）'}")
    steps = plan_steps(plan)
    if steps:
        lines.append("施工步骤：" + "；".join(f"{r[0]} {r[-1]}" for r in steps if len(r) >= 5))
    if dependency_step_rows(plan) is not None:
        lines.append("可开始步骤：" + ("、".join(ready_steps(d)) or "无"))
    results = acceptance_results(read(d, "acceptance.md"))
    lines.append("验收点：" + "；".join(f"{ac} {results.get(ac, '待验')}" for ac in plan_acs(plan)))
    for st, res, when, note in events[-5:]:
        lines.append(f"  {when} {st}{':' + res if res else ''} {note}")
    return "\n".join(lines)


def cmd_check(d):
    problems = []
    for name in ("plan.md", "progress.md", "acceptance.md"):
        if read(d, name) is None:
            problems.append(f"缺少 {name}")
    try:
        plan, level, events = load(d)
    except TaskError as e:
        return [*problems, str(e)]
    if events and effective(events) not in (None, "done"):  # 已完成的任务按当时的模板写，不再查章节
        problems += [f"方案：{p}" for p in plan_problems(plan, level, project_root_for_task(d))]
    elif not events:  # 草稿还没有阶段登记：也查角色表，免得填错了到 plan-ready 才发现
        problems += [f"方案：{p}" for p in role_problems(plan, level)]
        problems += [f"方案：{p}" for p in step_dependency_problems(plan)]
        if dependency_step_rows(plan) is not None:
            problems += [f"方案：{p}" for p in scope_overlap_problems(plan, project_root_for_task(d))]
    acs = plan_acs(plan)
    if len(acs) != len(set(acs)):
        problems.append("plan.md 里有重复的验收点编号")
    results = acceptance_results(read(d, "acceptance.md"))
    for ac, res in results.items():
        if ac not in acs:
            problems.append(f"acceptance.md 里的 {ac} 在方案中不存在")
        elif not any(verdict_text(res).startswith(k) for k in AC_RESULTS):
            problems.append(f"{ac} 的结论应为 {'/'.join(AC_RESULTS)}，实际为 {res!r}")
    for r in plan_steps(plan):
        if len(r) >= 5 and r[-1] not in STEP_STATES:
            problems.append(f"施工步骤 {r[0]} 的状态应为 {'/'.join(STEP_STATES)}，实际为 {r[-1]!r}")
    if effective(events) == "done" and level != "tiny":
        bad = [ac for ac in acs if not verdict_passed(results.get(ac))]
        if bad:
            problems.append(f"已登记 done，但这些验收点没通过：{'、'.join(bad)}")
    return problems


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new")
    p.add_argument("root"), p.add_argument("task_id"), p.add_argument("title")
    p.add_argument("--level", required=True, choices=LEVELS)
    p = sub.add_parser("stage")
    p.add_argument("dir"), p.add_argument("stage"), p.add_argument("note")
    p.add_argument("--result", choices=("pass", "fail"))
    p.add_argument("--quote")
    for name in ("status", "check"):
        sub.add_parser(name).add_argument("dir")
    p = sub.add_parser("scope")
    p.add_argument("dir"), p.add_argument("paths", nargs="+")
    p = sub.add_parser("steps")
    step_cmd = p.add_subparsers(dest="step_cmd", required=True)
    step_cmd.add_parser("ready").add_argument("dir")
    p = step_cmd.add_parser("start")
    p.add_argument("dir"), p.add_argument("step_id")
    p.add_argument("--role", required=True), p.add_argument("--agent-id", required=True)
    p.add_argument("--label", required=True), p.add_argument("--replacement-reason")
    p.add_argument("--handoff")
    p = step_cmd.add_parser("complete")
    p.add_argument("dir"), p.add_argument("step_id")
    p.add_argument("--role", required=True), p.add_argument("--agent-id", required=True)
    p.add_argument("--evidence", required=True)
    p = sub.add_parser("test-run")
    run_cmd = p.add_subparsers(dest="run_cmd", required=True)
    p = run_cmd.add_parser("claim")
    p.add_argument("dir"), p.add_argument("--command", required=True), p.add_argument("--scope", required=True)
    p.add_argument("--inputs", nargs="+", required=True), p.add_argument("--owner", required=True)
    p = run_cmd.add_parser("finish")
    p.add_argument("dir"), p.add_argument("run_id"), p.add_argument("--owner", required=True)
    p.add_argument("--exit-code", required=True), p.add_argument("--result", required=True)
    p.add_argument("--code-version", required=True)
    p = run_cmd.add_parser("abandon")
    p.add_argument("dir"), p.add_argument("run_id")
    p.add_argument("--actor", required=True, help="实际执行 abandon 的角色或 agentId")
    p.add_argument("--reason", required=True, help="确认原进程已停止或不可继续的原因")
    sub.add_parser("active").add_argument("root")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "new":
            print(cmd_new(a.root, a.task_id, a.title, a.level))
        elif a.cmd == "stage":
            print(register(a.dir, a.stage, a.note, a.result, a.quote))
        elif a.cmd == "status":
            print(cmd_status(a.dir))
        elif a.cmd == "check":
            problems = cmd_check(a.dir)
            for x in problems:
                print(f"问题：{x}")
            print("检查通过" if not problems else f"共 {len(problems)} 个问题")
            return 1 if problems else 0
        elif a.cmd == "scope":
            lines, code = cmd_scope(a.dir, a.paths)
            for x in lines:
                print(x)
            return code
        elif a.cmd == "steps":
            if a.step_cmd == "ready":
                ids = ready_steps(a.dir)
                print("可开始步骤：" + ("、".join(ids) or "无"))
            elif a.step_cmd == "start":
                result = start_step(a.dir, a.step_id, a.role, a.agent_id, a.label,
                                    a.replacement_reason, a.handoff)
                print(json.dumps(result, ensure_ascii=False))
            elif a.step_cmd == "complete":
                result = complete_step(a.dir, a.step_id, a.role, a.agent_id, a.evidence)
                print(json.dumps(result, ensure_ascii=False))
        elif a.cmd == "test-run":
            if a.run_cmd == "claim":
                result = claim_test_run(a.dir, a.command, a.scope, a.inputs, a.owner)
            elif a.run_cmd == "finish":
                result = finish_test_run(a.dir, a.run_id, a.owner, a.exit_code, a.result, a.code_version)
            else:
                result = abandon_test_run(a.dir, a.run_id, a.actor, a.reason)
            print(json.dumps(result, ensure_ascii=False))
        else:
            tasks = project_tasks(a.root)
            for t in tasks:
                print(f"{t['id']}  {LEVEL_NAMES[t['level']]}  当前阶段：{t['stage'] or '还没有登记'}")
            if not tasks:
                print("没有用阶段登记管理的任务")
    except TaskError as e:
        print(f"未登记：{e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
