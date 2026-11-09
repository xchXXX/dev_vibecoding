#!/usr/bin/env python3
"""任务记录与阶段登记。每个会改动文件的任务都有 docs/tasks/<任务号>/ 下的三份文件：
plan.md（方案）、progress.md（进度，含阶段登记）、acceptance.md（验收记录）。

用法：
  task.py new <项目根> <任务号> "<标题>" --level tiny|regular|gto
  task.py stage <任务目录> <阶段> "<说明>" [--result pass|fail] [--quote "<用户批准的原话>"]
  task.py status <任务目录>
  task.py check <任务目录>
  task.py active <项目根>

阶段（按顺序）：
  plan-ready   方案写好了，等用户批准（会检查方案章节是否齐全）
  approved     用户批准了方案（必须用 --quote 记下用户原话）
  docs         仅 GTO：“先改”的文档审查一轮结果，--result pass|fail（有“先改”文档时，tests 之前必须通过）
  tests        测试写好并确认现在失败（写不成测试时，说明里写“不适用：原因”）
  implemented  实现完成、测试通过（返工修完也登记它）
  review       独立审查一轮结果，--result pass|fail
  batch        仅 GTO 分批时：一批审查通过后，开始下一批（之后 implemented → review）
  acceptance   独立验收一轮结果，--result pass|fail
  done         完成，可以向用户汇报
  paused       停下来等用户（三轮未解决、需要用户决定等），说明里写原因
  resume       用户回复后继续，回到暂停前的阶段

能改项目文件的阶段：approved、docs（通过或不通过）、tests、implemented（含等审查时）、batch、review 不通过、
acceptance 不通过。
不能改的阶段：还没批准（plan-ready）、审查已通过在等验收、验收已通过、done、paused。由拦截器检查。
批准后不能改任务级别：要改级别就重新登记 plan-ready，再等用户批准。
"""
import argparse
import datetime
import hashlib
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEVELS = ("tiny", "regular", "gto")
LEVEL_NAMES = {"tiny": "极小任务", "regular": "常规任务", "gto": "GTO 任务"}
ALL_SECTIONS = ("一句话建议", "改前 / 改后", "举个例子", "施工摘要", "涉及的部件", "要同步的文档", "关键前提", "为什么这样做",
                "改造要点", "验收点", "施工流程", "需要你决定", "详细核对区")
TINY_SECTIONS = ("一句话建议", "改造要点", "验收点", "施工流程")
STEP_STATES = ("待做", "进行中", "完成", "阻塞")
AC_RESULTS = ("通过", "不通过", "无法验证", "待验", "待用户")
TASK_ID = re.compile(r"^\d{8}-[a-z0-9][a-z0-9-]*$")
STAGE_LINE = re.compile(r"^- \[阶段\] ([a-z-]+)(?::(pass|fail))? \| ([^|]*) \| (.*)$")
RESULT_STAGES = ("review", "acceptance", "docs")  # 这些阶段要带 --result pass|fail
PLACEHOLDER = re.compile(r"<[…\u4e00-\u9fff][^<>\n]{0,60}>")  # 模板里的占位符都是 <中文…> 或 <…>
LEVEL_NOTE = re.compile(r"（级别：(tiny|regular|gto)）")
EDITABLE = {"approved", "tests", "implemented", "review:fail", "acceptance:fail", "docs:pass", "docs:fail", "batch"}
STATUS = {None: "draft", "plan-ready": "waiting-approval", "approved": "building", "tests": "building",
          "implemented": "building", "review:pass": "accepting", "review:fail": "building",
          "acceptance:pass": "accepted", "acceptance:fail": "building", "paused": "paused",
          "docs:pass": "building", "docs:fail": "building", "batch": "building"}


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


def plan_acs(text):
    return [r[0] for r in table_rows(section(text, "验收点")) if r and re.fullmatch(r"AC-\d+", r[0])]


def plan_steps(text):
    return [r for r in table_rows(section(text, "施工流程")) if r and r[0] and not r[0].startswith("<")]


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
    return {r[0]: (r[1] if len(r) > 1 else "") for r in table_rows(text or "")
            if r and re.fullmatch(r"AC-\d+", r[0])}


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


def plan_problems(text, level):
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
    if level != "tiny":
        if not plan_steps(text):
            problems.append("“施工流程”里的“本次步骤与分工”表是空的")
        if section(text, "涉及的部件") is not None and not table_rows(section(text, "涉及的部件")):
            problems.append("“涉及的部件”表是空的")
        problems += doc_problems(text) + premise_problems(text)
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


def has_first_docs(plan):
    return any(doc_kind(w) == "先改" for _, w, _ in doc_rows(plan))


def first_docs(plan):
    return sorted({x for ps, w, _ in doc_rows(plan) if doc_kind(w) == "先改" for x in ps})


REVIEWED = re.compile(r"（审过的文档：([^）]*)）")


def fingerprint(root, rel):
    """文档的指纹：由全部内容算出，改一个字就变；只打开存一下不变。目录按里面所有文件算（任务记录不算）。"""
    p = Path(rel) if Path(rel).is_absolute() else Path(root) / rel
    skip = ("docs/tasks/", "__pycache__/", ".pyc")  # 任务记录、运行测试产生的缓存不算
    files = sorted(f for f in p.rglob("*") if f.is_file() and not any(s in f.as_posix() for s in skip)) \
        if p.is_dir() else [p] if p.exists() else []
    h = hashlib.sha256()
    for f in files:
        h.update(f.relative_to(p).as_posix().encode() if p.is_dir() else b"")
        h.update(f.read_bytes())
    return h.hexdigest()[:12] if files else "无"


def parse_reviewed(text):
    """“路径#指纹、路径#指纹” → {路径: 指纹}；从最后一个 # 切开，路径里带 # 也不出错；旧记录没有指纹时为空。"""
    out = {}
    for item in filter(None, text.split("、")):
        path, sep, fp = item.rpartition("#")
        out[path if sep else fp] = fp if sep else ""
    return out


def reviewed_snapshot(d, plan):
    root = Path(d).resolve().parents[2]
    return "、".join(f"{x}#{fingerprint(root, x)}" for x in first_docs(plan))


def docs_review_reason(d, plan, events):
    """GTO 写测试前要不要（重新）做文档审查；要的话返回原因，不要返回 None。"""
    if not has_first_docs(plan):
        return None
    last = [(r, n) for st, r, _, n in events if st == "docs"]
    if not last:
        return "GTO 方案里有“先改”的文档，写测试之前要先做文档审查"
    if last[-1][0] != "pass":
        return "上一次文档审查没通过，改好后要再审一次"
    found = REVIEWED.findall(last[-1][1])  # 取最后一处：工具自己加在说明末尾的那段
    reviewed = parse_reviewed(found[-1]) if found else {}
    new = [x for x in first_docs(plan) if x not in reviewed]
    if new:
        return f"“先改”的文档里有上次文档审查没看过的：{'、'.join(new)}，要重新做文档审查"
    root = Path(d).resolve().parents[2]
    changed = [x for x in first_docs(plan) if reviewed[x] and reviewed[x] != fingerprint(root, x)]
    if changed:
        return f"审过的文档内容变了：{'、'.join(changed)}，要重新做文档审查"
    return None


def docs_review_needed(d, plan, events):
    return docs_review_reason(d, plan, events) is not None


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
        "approved": {"tests"} | ({"implemented"} if level == "tiny" else set()) | {"plan-ready"}
        | ({"docs"} if level == "gto" else set()),
        "docs:fail": {"docs", "plan-ready"},
        "docs:pass": {"tests", "docs", "plan-ready"},  # 审过以后文档又改了，可以再审一次
        "batch": {"implemented", "plan-ready"},
        "tests": {"tests", "implemented", "plan-ready"},
        "implemented": {"implemented", "plan-ready"} | ({"review"} if review_levels else {"done"}),
        "review:pass": {"acceptance", "plan-ready"} | ({"batch"} if level == "gto" else set()),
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
    if stage in RESULT_STAGES and result not in ("pass", "fail"):
        raise TaskError(f"{stage} 必须带 --result pass 或 --result fail")
    if stage not in RESULT_STAGES and result:
        raise TaskError("只有 review、acceptance、docs 带 --result")
    locked = locked_level(events)
    if locked and locked != level and stage != "plan-ready":
        raise TaskError(f"方案登记时是{LEVEL_NAMES[locked]}，现在 plan.md 写的是{LEVEL_NAMES[level]}。"
                        "改级别要重新登记 plan-ready，再等用户批准")
    nxt = allowed_next(level, events)
    reason = docs_review_reason(d, plan, events) if stage == "tests" and level == "gto" \
        and effective(events) in ("approved", "docs:pass") else None
    if reason:
        raise TaskError(reason + "：改好这些文档，派独立审查者只审它们（review 手册“文档审查”），再登记 docs --result pass")
    if stage in ("docs", "batch") and level != "gto":
        raise TaskError(f"{stage} 只用于 GTO 任务")
    if stage not in nxt:
        cur = effective(events) or "（还没有登记）"
        raise TaskError(f"现在处于 {cur}，下一步只能登记：{'、'.join(sorted(nxt)) or '（任务已完成，新改动请新建任务）'}")
    if stage in ("plan-ready", "approved"):
        problems = plan_problems(plan, level)
        if problems:
            raise TaskError(f"方案还不完整（{LEVEL_NAMES[level]}）：" + "；".join(problems))
    if stage == "approved" and not (quote or "").strip():
        raise TaskError("登记 approved 必须用 --quote 记下用户批准的原话；用户还没批准就不能登记")
    if stage in ("docs", "tests", "implemented") and level != "tiny":  # 施工中改了文档表，再核一遍
        problems = doc_problems(plan)
        dropped = dropped_docs(plan, events)
        if dropped:
            problems.append(f"这些文档和批准时不一样了（被删掉，或从“先改”推迟成“实现后”）：{'、'.join(dropped)}。"
                            "施工中只能改成“不用改：原因”；要换文档或推迟，属于改方案，重新登记 plan-ready")
        if problems:
            raise TaskError("“要同步的文档”有问题：" + "；".join(problems))
    # “实现后”的文档：常规任务在实现完成时核对；GTO 可能分批，到验收前再核对
    usage_at = "acceptance" if level == "gto" else "implemented"
    for st, kind in (("docs", "先改"), ("tests", "先改"), (usage_at, "实现后")):
        if stage == st and level != "tiny":
            stale = stale_docs(d, plan, events, kind)
            if stale:
                raise TaskError(f"方案里标为“{kind}”的文档在批准之后还没改过：{'、'.join(stale)}。"
                                + ("先把它们改成“改完后应该是什么样”，再照着写测试" if kind == "先改" else
                                   f"按实际结果改好它们，再登记 {stage}")
                                + "；确实不用改的，在“要同步的文档”里写成“不用改：原因”，并在 progress.md 记一笔")
    if stage == "done" and level != "tiny":
        results = acceptance_results(read(d, "acceptance.md"))
        bad = [ac for ac in plan_acs(plan) if results.get(ac) not in ("通过", "待用户")]
        if bad:
            raise TaskError(f"acceptance.md 里这些验收点还没通过：{'、'.join(bad)}")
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
    if stage == "docs" and result == "pass":
        text += f"（审过的文档：{reviewed_snapshot(d, plan)}）"
    if stage in ("plan-ready", "approved"):
        text += f"（级别：{level}）"
    key = f"{stage}:{result}" if result else stage
    progress = read(d, "progress.md") or ""
    (d / "progress.md").write_text(progress.rstrip("\n") + f"\n- [阶段] {key} | {when} | {text}\n", encoding="utf-8")
    events = stages(read(d, "progress.md"))
    status = STATUS.get(effective(events))
    if effective(events) == "done":
        pending = level != "tiny" and "待用户" in acceptance_results(read(d, "acceptance.md")).values()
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
        problems = plan_problems(task["plan"], level)
        return ("方案不符合现在的模板（登记后被改过，或模板新加了章节），补齐后重新登记 plan-ready："
                + "；".join(problems)) if problems else None
    if st is None:
        return "方案写好后用 task.py stage plan-ready 登记，再停下来等用户批准"
    if level == "tiny":
        return "改完并跑过测试后，登记 implemented 和 done 再汇报" if st in ("approved", "tests", "implemented") else None
    return {
        "approved": ("下一步：先改“要同步的文档”里标为“先改”的文档，派独立审查者只审这些文档，结果登记为 docs"
                     if level == "gto" and docs_review_needed(task["dir"], task["plan"], task.get("events", [])) else
                     "下一步：先改“要同步的文档”里标为“先改”的文档，再照着写测试并确认它现在失败，登记 tests"),
        "docs:fail": "下一步：按审查意见改文档，交回同一审查者复查，再登记 docs",
        "docs:pass": ("下一步：" + (docs_review_reason(task["dir"], task["plan"], task.get("events", [])) or "")
                      + "，派审查者再审一次，登记 docs"
                      if docs_review_needed(task["dir"], task["plan"], task.get("events", [])) else
                      "下一步：派测试子代理照着文档写测试，确认现在失败，登记 tests"),
        "batch": "下一步：做这一批，合到一起跑全部测试、对账文档，登记 implemented",
        "tests": "下一步：实现并跑测试，对账文档、补“实现后”的文档，登记 implemented",
        "implemented": "下一步：交独立审查（review 手册），把结果登记为 review",
        "review:fail": "下一步：按审查意见修，修完登记 implemented，再交原审查者复查",
        "review:pass": "下一步：交独立验收（review 手册的验收循环），把结果登记为 acceptance"
                       + ("；还有下一批的话，先登记 batch 再做" if level == "gto" else ""),
        "acceptance:fail": "下一步：按验收意见修，修完登记 implemented，再交原验收者复验",
        "acceptance:pass": "下一步：登记 done，再向用户汇报",
    }.get(st)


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
        problems += [f"方案：{p}" for p in plan_problems(plan, level)]
    acs = plan_acs(plan)
    if len(acs) != len(set(acs)):
        problems.append("plan.md 里有重复的验收点编号")
    results = acceptance_results(read(d, "acceptance.md"))
    for ac, res in results.items():
        if ac not in acs:
            problems.append(f"acceptance.md 里的 {ac} 在方案中不存在")
        elif res not in AC_RESULTS:
            problems.append(f"{ac} 的结论应为 {'/'.join(AC_RESULTS)}，实际为 {res!r}")
    for r in plan_steps(plan):
        if len(r) >= 5 and r[-1] not in STEP_STATES:
            problems.append(f"施工步骤 {r[0]} 的状态应为 {'/'.join(STEP_STATES)}，实际为 {r[-1]!r}")
    if effective(events) == "done" and level != "tiny":
        bad = [ac for ac in acs if results.get(ac) not in ("通过", "待用户")]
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
