"""Review reproduction: dispatch must follow the approved plan snapshot."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core" / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import task  # noqa: E402
from test_harness import fill_plan, make_task, set_dependency_steps, set_roles  # noqa: E402


class ApprovedPlanSnapshotTest(unittest.TestCase):
    def test_steps_start_rejects_before_user_approval(self):
        with tempfile.TemporaryDirectory() as temp:
            task_dir = make_task(Path(temp), "regular", "20261126-review-unapproved-plan")
            fill_plan(task_dir)
            set_roles(task_dir, [("impl-tool", "工具实现", "core/tools/")])
            set_dependency_steps(
                task_dir, [("S1", "impl-tool", "实现工具", "无", "待做")])

            with self.assertRaises(task.TaskError):
                task.start_step(task_dir, "S1", "impl-tool", "impl-1", "impl-tool")

    def test_steps_start_rejects_owner_changed_after_approval(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            task_dir = make_task(project, "regular", "20261126-review-approved-plan")
            fill_plan(task_dir)
            set_roles(task_dir, [("impl-tool", "工具实现", "core/tools/")])
            set_dependency_steps(
                task_dir, [("S1", "impl-tool", "实现工具", "无", "待做")])
            task.register(task_dir, "plan-ready", "方案完成")
            task.register(task_dir, "approved", "用户已批准", quote="可以")

            plan_file = task_dir / "plan.md"
            plan = plan_file.read_text(encoding="utf-8")
            plan_file.write_text(plan.replace("| S1 | impl-tool |", "| S1 | lead |"), encoding="utf-8")

            with self.assertRaises(task.TaskError):
                task.start_step(task_dir, "S1", "lead", "lead-1", "lead")


if __name__ == "__main__":
    unittest.main()
