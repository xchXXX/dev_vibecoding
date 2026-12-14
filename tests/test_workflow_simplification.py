"""精简工作流后的门禁行为（openspec/changes/simplify-workflow-gates）。

只锁本次变化的关键规则，不复制 test_harness.py 里的既有用例：
- 批准后直接登记实现完成，不再经 docs / tests 阶段；
- 旧阶段 docs、tests、batch 被彻底删除，不能再登记；
- 批准后的下一步提示指向实现，不再提测试阶段；
- 审查通过后不再提供 batch 入口；
- GTO 角色表不再接受专职 test-writer；
- 文档预审相关的死代码已删除。
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import core.tools.task as task  # noqa: E402
from tests.test_harness import fill_plan, finish_steps, make_task, set_ac, set_docs, set_roles  # noqa: E402


class WorkflowSimplificationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.d = make_task(self.root)
        fill_plan(self.d)

    def tearDown(self):
        self.tmp.cleanup()

    def approve(self):
        task.register(self.d, "plan-ready", "写好了")
        task.register(self.d, "approved", "批准", quote="可以")

    def test_approved_can_be_followed_by_implemented_directly(self):
        self.approve()
        self.assertIn("已登记 implemented", task.register(self.d, "implemented", "实现完成"))

    def test_removed_stages_are_rejected(self):
        self.approve()
        for stage in ("docs", "tests", "batch"):
            with self.assertRaises(task.TaskError, msg=f"{stage} 应该已被删除"):
                task.register(self.d, stage, "旧阶段")

    def test_approved_hint_points_to_implementation(self):
        self.approve()
        hint = task.next_step_hint(task.current_task(self.root))
        self.assertIn("实现", hint)
        self.assertNotIn("tests", hint)

    def test_review_pass_does_not_offer_batch(self):
        self.approve()
        task.register(self.d, "implemented", "完成")
        task.register(self.d, "review", "通过", result="pass")
        nxt = task.allowed_next("regular", task.stages(
            (self.d / "progress.md").read_text(encoding="utf-8")))
        self.assertNotIn("batch", nxt)

    def test_gto_rejects_dedicated_test_writer(self):
        d = make_task(self.root, "gto", "20261105-gto")
        fill_plan(d)
        set_roles(d, [("lead", "主协调者", "docs/tasks/"), ("test-writer", "测试子代理", "tests/")])
        with self.assertRaises(task.TaskError, msg="GTO 不再接受专职测试代理"):
            task.register(d, "plan-ready", "写好了")

    def test_gto_requires_impl_role(self):
        d = make_task(self.root, "gto", "20261105-gto-noimpl")
        fill_plan(d)
        set_roles(d, [("lead", "主协调者", "docs/tasks/"), ("reviewer", "审查", "只读")])
        with self.assertRaises(task.TaskError, msg="GTO 至少要有一个 impl-* 实现角色"):
            task.register(d, "plan-ready", "写好了")

    def test_acceptance_verdict_accepts_bold_and_notes(self):
        for value in ("通过", "**通过**", "通过：5/5", "`通过`", "待用户"):
            self.assertTrue(task.verdict_passed(value), value)
        for value in ("不通过", "无法验证", "", "**不通过**"):
            self.assertFalse(task.verdict_passed(value), value)

    def test_acceptance_first_column_can_carry_note(self):
        text = ("| 编号 | 结论 | 证据 | 遗留问题 |\n|---|---|---|---|\n"
                "| AC-01 混合列表 | 通过 | 见日志 | 无 |\n")
        self.assertEqual(task.acceptance_results(text), {"AC-01": "通过"})

    def test_done_and_check_accept_formatted_verdicts(self):
        for idx, (verdict, expected_status) in enumerate(
            (("**通过**", "done"), ("通过：5/5", "done"), ("**待用户**", "awaiting-user"))
        ):
            with self.subTest(verdict=verdict):
                d = make_task(self.root, "regular", f"20261207-v{idx}")
                fill_plan(d)
                task.register(d, "plan-ready", "写好了")
                task.register(d, "approved", "批准", quote="可以")
                task.register(d, "implemented", "改完")
                task.register(d, "review", "过", result="pass")
                task.register(d, "acceptance", "过", result="pass")
                finish_steps(d)
                set_ac(d, verdict)
                msg = task.register(d, "done", "完成")
                self.assertIn(f"当前状态：{expected_status}", msg)
                self.assertEqual(task.cmd_check(d), [])

    def test_done_and_check_reject_non_passing_formatted_verdicts(self):
        for idx, verdict in enumerate(("**不通过**", "无法验证：缺环境", "待验")):
            with self.subTest(verdict=verdict):
                d = make_task(self.root, "regular", f"20261207-bad{idx}")
                fill_plan(d)
                task.register(d, "plan-ready", "写好了")
                task.register(d, "approved", "批准", quote="可以")
                task.register(d, "implemented", "改完")
                task.register(d, "review", "过", result="pass")
                task.register(d, "acceptance", "过", result="pass")
                finish_steps(d)
                set_ac(d, verdict)
                with self.assertRaises(task.TaskError):
                    task.register(d, "done", "完成")

    def test_first_docs_checked_at_implemented(self):
        import datetime, os, time
        d = make_task(self.root, "gto", "20261207-gto-first")
        fill_plan(d)
        set_roles(d, [("lead", "主协调者", "docs/"), ("impl-core", "实现", "src/")])
        set_docs(d, [("`docs/api.md`", "先改", "契约")])
        api = self.root / "docs" / "api.md"
        api.parent.mkdir(parents=True, exist_ok=True)
        api.write_text("旧", encoding="utf-8")
        later = datetime.datetime.now() + datetime.timedelta(minutes=5)
        task.register(d, "plan-ready", "写好了")
        task.register(d, "approved", "批准", quote="可以", now=later)
        with self.assertRaises(task.TaskError) as exc:
            task.register(d, "implemented", "做完")
        self.assertIn("docs/api.md", str(exc.exception))
        future = time.time() + 600
        os.utime(api, (future, future))
        self.assertIn("已登记 implemented", task.register(d, "implemented", "做完"))

    def test_docs_review_helpers_are_gone(self):
        for name in ("docs_review_needed", "docs_review_reason", "reviewed_snapshot",
                     "has_first_docs", "first_docs", "parse_reviewed"):
            self.assertFalse(hasattr(task, name), f"{name} 应随旧阶段删除")


if __name__ == "__main__":
    unittest.main()
