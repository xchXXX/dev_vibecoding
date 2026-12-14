"""验收聚焦复现：精简工作流门禁（docs/tasks/20261201-simplify-workflow-gates）。

acceptor 独立核对 AC-01、AC-02、AC-03、AC-04、AC-05、AC-06 在工具层可观察的行为：
批准后直接 implemented、旧阶段 docs/tests/batch 被拒、GTO 角色表与无依赖并行/有依赖串行、
“先改”文档不设预审、一次审查 + 一次验收到达 done、常规任务无需实现角色表、
未批准改项目文件被拦、改了代码没跑已有测试被收工检查拦下。

只在系统临时目录里建任务，不写仓库文件，也不重跑仓库测试套件。
运行：<python> tests/acceptance/check_workflow_gates.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _path in (ROOT, ROOT / "platforms" / "claude" / "hooks", ROOT / "core" / "tools"):
    sys.path.insert(0, str(_path))

import done_check  # noqa: E402
import guard  # noqa: E402
import task  # noqa: E402
from tests.test_harness import (fill_plan, finish_steps, make_task, set_ac,  # noqa: E402
                                set_docs, set_roles, set_steps, transcript)

CLI = ROOT / "core" / "tools" / "task.py"
RESULTS = []
BASE = Path(tempfile.mkdtemp(prefix="accept-gates-"))


def cli(*args):
    """跑 task.py 命令行；断言只看退出码和 ASCII 标记，避开控制台编码差异。"""
    run = subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    return run.returncode, (run.stdout or "") + (run.stderr or "")


def stages_of(d):
    return task.stages((Path(d) / "progress.md").read_text(encoding="utf-8"))


def approve(d):
    task.register(d, "plan-ready", "写好了")
    task.register(d, "approved", "批准", quote="可以")


def gto_plan(d):
    """GTO 方案：四个角色（impl-* 顺手写模块测试）、两条并行步骤 + 一条有依赖步骤。"""
    fill_plan(d)
    set_roles(d, [("lead", "主协调者", "docs/tasks/"),
                  ("impl-core", "实现核心模块", "src/、tests/unit/"),
                  ("reviewer", "独立审查", "只读"),
                  ("acceptor", "独立验收", "tests/acceptance/")])
    set_steps(d, [("S1", "impl-core", "后端实现", "无", "待做"),
                  ("S2", "impl-core", "前端实现", "无", "待做"),
                  ("S3", "lead", "整合对账", "S1、S2", "待做")])


# ---------- AC-01 ----------

def a01_removed_stages():
    d = make_task(BASE / "a01", "regular", "20261201-a01")
    fill_plan(d)
    approve(d)
    rejected = {}
    for stage in ("docs", "tests", "batch"):
        try:
            task.register(d, stage, "旧阶段")
        except task.TaskError as exc:
            rejected[stage] = "已删除" in str(exc)
        else:
            rejected[stage] = False
    return all(rejected.values()), f"docs/tests/batch 拒绝并提示已删除：{rejected}"


def a01_implemented_direct():
    d = make_task(BASE / "a01b", "regular", "20261201-a01b")
    fill_plan(d)
    approve(d)
    message = task.register(d, "implemented", "实现完成")
    return "已登记 implemented" in message, message


def a01_cli_path():
    d = make_task(BASE / "a01c", "regular", "20261201-a01c")
    fill_plan(d)
    rc_plan, _ = cli("stage", str(d), "plan-ready", "写好了")
    rc_ok, _ = cli("stage", str(d), "approved", "批准", "--quote", "可以")
    rc_old, out_old = cli("stage", str(d), "docs", "旧阶段")
    rc_status, status = cli("status", str(d))
    ok = (rc_plan == 0 and rc_ok == 0 and rc_old == 1 and "docs" in out_old
          and rc_status == 0 and "implemented" in status
          and "batch" not in status and "tests" not in status)
    return ok, (f"plan-ready={rc_plan} approved={rc_ok} stage-docs={rc_old} status={rc_status}；"
                f"status 含 implemented={'implemented' in status}，含 batch={'batch' in status}")


# ---------- AC-03 ----------

def a03_gto_roles_and_deps():
    d = make_task(BASE / "a03", "gto", "20261201-a03")
    gto_plan(d)
    task.register(d, "plan-ready", "写好了")
    rc_check, out_check = cli("check", str(d))
    task.register(d, "approved", "批准", quote="可以")
    ready_before = task.ready_steps(d)
    for step_id in ("S1", "S2"):
        task.start_step(d, step_id, "impl-core", "impl-core", "impl-core")
        task.complete_step(d, step_id, "impl-core", "impl-core", "受影响测试通过")
    ready_after = task.ready_steps(d)
    ok = (rc_check == 0 and ready_before == ["S1", "S2"] and ready_after == ["S3"])
    return ok, (f"check 退出码={rc_check}；并行可开始={ready_before}；"
                f"前置完成后可开始={ready_after}")


def a03_test_writer_rejected():
    d = make_task(BASE / "a03b", "gto", "20261201-a03b")
    fill_plan(d)
    set_roles(d, [("lead", "主协调者", "docs/tasks/"), ("test-writer", "测试子代理", "tests/")])
    try:
        task.register(d, "plan-ready", "写好了")
    except task.TaskError as exc:
        return "测试代理" in str(exc), str(exc)
    return False, "test-writer 角色没有被拒绝"


def a03_requires_impl_role():
    d = make_task(BASE / "a03c", "gto", "20261201-a03c")
    fill_plan(d)
    set_roles(d, [("lead", "主协调者", "docs/tasks/"), ("reviewer", "审查", "只读")])
    try:
        task.register(d, "plan-ready", "写好了")
    except task.TaskError as exc:
        return "impl-" in str(exc), str(exc)
    return False, "没有 impl-* 的实现角色表没有被拒绝"


# ---------- AC-04 ----------

def a04_no_docs_review_gate():
    d = make_task(BASE / "a04", "gto", "20261201-a04")
    gto_plan(d)
    set_docs(d, [("`docs/modules/x/contract/api.md`", "先改", "冻结接口字段")])
    task.register(d, "plan-ready", "写好了")
    task.register(d, "approved", "批准", quote="可以")
    at_approved = task.allowed_next("gto", stages_of(d))
    task.register(d, "implemented", "实现完成")
    task.register(d, "review", "审查通过", result="pass")
    leaked = {"docs", "tests", "batch"} & at_approved
    return not leaked, f"批准后可登记={sorted(at_approved)}；随后直接 implemented 并 review:pass 成功"


# ---------- AC-05 ----------

def a05_one_review_one_acceptance():
    d = make_task(BASE / "a05", "regular", "20261201-a05")
    fill_plan(d)
    approve(d)
    task.register(d, "implemented", "实现完成")
    task.register(d, "review", "审查通过", result="pass")
    at_review_pass = task.allowed_next("regular", stages_of(d))
    finish_steps(d)
    set_ac(d, "通过")
    task.register(d, "acceptance", "验收通过", result="pass")
    message = task.register(d, "done", "完成")
    ok = "batch" not in at_review_pass and "已登记 done" in message
    return ok, f"review:pass 后可登记={sorted(at_review_pass)}；{message}"


def a05_done_needs_acceptance():
    d = make_task(BASE / "a05b", "regular", "20261201-a05b")
    fill_plan(d)
    approve(d)
    task.register(d, "implemented", "实现完成")
    task.register(d, "review", "审查通过", result="pass")
    finish_steps(d)
    try:  # review 通过后直接 done：门禁不给 done 这个候选阶段
        task.register(d, "done", "跳过验收")
        return False, "review:pass 后可以直接 done"
    except task.TaskError as exc:
        refused_at_review = "done" not in task.allowed_next("regular", stages_of(d))
        first = str(exc)
    task.register(d, "acceptance", "验收通过", result="pass")
    try:  # 登记了 acceptance:pass，但 acceptance.md 里验收点还没写通过
        task.register(d, "done", "验收没过就 done")
        return False, "验收点没写通过也能 done"
    except task.TaskError as exc:
        return refused_at_review and "验收点" in str(exc), f"review:pass 时拒绝 done：{first}；验收点未通过时：{exc}"


# ---------- AC-06 ----------

def a06_regular_without_impl_roles():
    d = make_task(BASE / "a06", "regular", "20261201-a06")
    fill_plan(d)
    plan, _, _ = task.load(d)
    roles = task.role_rows(plan)
    message = task.register(d, "plan-ready", "写好了")
    return not roles and "已登记 plan-ready" in message, f"角色表行数={len(roles)}；{message}"


def a06_unapproved_edit_blocked():
    root = BASE / "a06guard"
    d = make_task(root, "regular", "20261201-a06g")
    fill_plan(d)
    task.register(d, "plan-ready", "写好了")
    target = root / "app.py"
    target.write_text("print(1)\n", encoding="utf-8")
    event = {"tool_name": "Write", "tool_input": {"file_path": str(target)}, "cwd": str(root)}
    blocked = guard.decide(event)
    task.register(d, "approved", "批准", quote="可以")
    allowed = guard.decide(event)
    ok = bool(blocked) and blocked[0] == "ask" and "施工流程" in blocked[1] and allowed is None
    return ok, f"未批准时={blocked[0] if blocked else None}；批准后={allowed}"


# ---------- AC-02 ----------

def a02_done_check_missing_tests():
    root = BASE / "a02"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_a.py").write_text("def test_a():\n    assert True\n", encoding="utf-8")
    (root / "a.py").write_text("x = 1\n", encoding="utf-8")
    why = done_check.problem({"cwd": str(root)},
                             transcript(("user", "只改一处"), ("edit", str(root / "a.py"))))
    ok = bool(why) and "没有跑测试" in why
    return ok, why or "没有被拦下"


def a02_hook_stage_names():
    leaked = {"docs", "tests", "batch"} & done_check.STAGES
    wanted = {"review", "acceptance"} <= set(done_check.WANTED_AGENT)
    return not leaked and wanted, f"收工检查阶段名单={sorted(done_check.STAGES)}"


def a02_rule_text():
    text = (ROOT / "core" / "levels.md").read_text(encoding="utf-8")
    ok = "4 类白名单" in text and "1~3 个快测试" in text and "不设专职测试代理" in text
    return ok, "core/levels.md 写明 4 类白名单、各 1~3 个快测试、不设专职测试代理"


CHECKS = [
    ("AC-01", "旧阶段 docs/tests/batch 被拒绝", a01_removed_stages),
    ("AC-01", "批准后直接登记 implemented", a01_implemented_direct),
    ("AC-01", "命令行同一条路径（status 指向实现，无 batch）", a01_cli_path),
    ("AC-03", "GTO 四角色 + 无依赖并行/有依赖串行", a03_gto_roles_and_deps),
    ("AC-03", "GTO 拒绝 test-writer", a03_test_writer_rejected),
    ("AC-03", "GTO 要求至少一个 impl-* 角色", a03_requires_impl_role),
    ("AC-04", "含“先改”契约文档：批准后直接 implemented 并进入审查", a04_no_docs_review_gate),
    ("AC-05", "一次审查 + 一次验收到达 done，review:pass 无 batch", a05_one_review_one_acceptance),
    ("AC-05", "没登记验收结果不能 done", a05_done_needs_acceptance),
    ("AC-06", "常规任务没有实现角色表也能登记 plan-ready", a06_regular_without_impl_roles),
    ("AC-06", "未批准前改项目文件被 guard 拦下", a06_unapproved_edit_blocked),
    ("AC-02", "改了代码没跑已有测试被收工检查拦下", a02_done_check_missing_tests),
    ("AC-02", "收工检查阶段名单无 docs/tests/batch", a02_hook_stage_names),
    ("AC-02", "规则文本为 4 类测试白名单", a02_rule_text),
]


def main():
    failed = 0
    for ac, name, fn in CHECKS:
        try:
            ok, detail = fn()
        except Exception as exc:  # noqa: BLE001 —— 验收脚本要报出异常而不是中断
            ok, detail = False, f"异常 {type(exc).__name__}: {exc}"
        failed += 0 if ok else 1
        RESULTS.append((ac, name, ok))
        print(f"{'PASS' if ok else 'FAIL'}  {ac}  {name} —— {detail}")
    per_ac = {}
    for ac, _, ok in RESULTS:
        per_ac.setdefault(ac, []).append(ok)
    print("\n汇总：" + "；".join(f"{ac} {sum(v)}/{len(v)}" for ac, v in per_ac.items()))
    print(f"共 {len(RESULTS)} 条，失败 {failed} 条")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
