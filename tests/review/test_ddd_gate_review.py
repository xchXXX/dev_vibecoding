"""审查者复现测试：不变量清单格式不对时，规格要求拒绝登记。

对应 openspec/changes/add-ddd-workflow/specs/invariant-gate/spec.md 的
“清单格式不对”场景：表格里有一行没有编号列，或编号不形如 `INV-` 加数字时，
登记 implemented 必须被拒绝，并给出可复制替换的正确表格写法（含表头和分隔行）。

现状（2026-11-18 审查时发现，现已修复）：task.py 的 invariant_problems() 当时会直接跳过
不合格的编号行，登记成功；修复后本文件这些用例已通过，作为回归用例保留。
实现者只改产品代码让它们变绿，不得改本文件。
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import core.tools.task as task  # noqa: E402
from tests.test_harness import (  # noqa: E402
    fill_plan, make_task, register_until_implemented, set_invariants,
)


def write_invariants_raw(root, text):
    p = Path(root) / "docs" / "domain" / "invariants.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


class InvariantFormatGateReviewTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def prepared_task(self):
        d = make_task(self.root)
        fill_plan(d)
        register_until_implemented(d)
        return d

    def assert_rejected_with_example(self, d):
        with self.assertRaises(task.TaskError) as e:
            task.register(d, "implemented", "改完")
        msg = str(e.exception)
        # 规格要求：拒绝，并给出一段可直接复制替换的正确表格写法（含表头和分隔行）
        self.assertIn("| 编号 | 不变量 | 测试 |", msg)
        self.assertIn("|---|", msg)

    def test_bad_id_row_is_rejected(self):
        """编号写成 INV01（少了连字符）时不能静默放过。"""
        d = self.prepared_task()
        write_invariants_raw(self.root, (
            "# 不变量清单\n\n"
            "| 编号 | 不变量 | 测试 |\n"
            "|---|---|---|\n"
            "| INV01 | 订单总额不能为负 | `tests/domain/test_order.py` |\n"))
        self.assert_rejected_with_example(d)

    def test_blank_id_cell_is_rejected(self):
        """表格行有“编号”列但格子是空的，要拒绝。"""
        d = self.prepared_task()
        write_invariants_raw(self.root, (
            "| 编号 | 不变量 | 测试 |\n"
            "|---|---|---|\n"
            "|  | 订单总额不能为负 | `tests/domain/test_order.py` |\n"))
        self.assert_rejected_with_example(d)

    def test_row_without_id_column_is_rejected(self):
        """表格行少一列、没有编号列时，要拒绝。"""
        d = self.prepared_task()
        write_invariants_raw(self.root, (
            "| 编号 | 不变量 | 测试 |\n"
            "|---|---|---|\n"
            "| 订单总额不能为负 | `tests/domain/test_order.py` |\n"))
        self.assert_rejected_with_example(d)


if __name__ == "__main__":
    unittest.main()
