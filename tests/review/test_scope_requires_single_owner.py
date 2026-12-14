"""Review reproduction: each changed path must have one writing role."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core" / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import task  # noqa: E402
from test_harness import make_task, set_dependency_steps, set_roles  # noqa: E402


class ScopeRequiresSingleOwnerTest(unittest.TestCase):
    def test_scope_rejects_path_owned_by_overlapping_roles(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            (project / "core" / "tools").mkdir(parents=True)
            task_dir = make_task(project, "regular", "20261126-review-scope-owner")
            set_roles(task_dir, [
                ("impl-core", "核心规则", "core/"),
                ("impl-task-tool", "登记工具", "core/tools/"),
            ])
            set_dependency_steps(
                task_dir, [("S1", "impl-core", "实现核心行为", "无", "待做")])

            _, exit_code = task.cmd_scope(task_dir, ["core/tools/task.py"])

            self.assertNotEqual(exit_code, 0)


if __name__ == "__main__":
    unittest.main()
