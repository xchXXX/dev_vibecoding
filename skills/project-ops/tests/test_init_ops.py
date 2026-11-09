"""CLI contract tests; operate only on disposable, explicitly supplied projects."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "init_ops.py"
# TMPDIR can select the invoking project's allowed scratch directory.
TEMP_ROOT = Path(tempfile.gettempdir()) / "project-ops-tests"
FILES = {
    "ops/README.md", "ops/lessons.md", "ops/.gitignore",
    *(f"ops/{name}/.gitkeep" for name in
      ("environments", "deploy", "scripts", "runbooks", "records", "lessons")),
}


def snapshot(root):
    """Record bytes and mtimes, without following symlinks."""
    state = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            state[relative] = ("link", str(path.readlink()))
        elif path.is_file():
            state[relative] = ("file", path.read_bytes(), path.stat().st_mtime_ns)
        else:
            state[relative] = ("dir",)
    return state


class InitOpsTests(unittest.TestCase):
    def setUp(self):
        TEMP_ROOT.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix="init-ops-test-", dir=TEMP_ROOT)
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.project = self.base / "project with spaces"
        self.project.mkdir()

    def cli(self, *args, success=True):
        process = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *map(str, args)],
            cwd=self.base, text=True, capture_output=True, timeout=15,
        )
        self.assertEqual(process.returncode == 0, success,
                         f"exit={process.returncode}\n{process.stdout}\n{process.stderr}")
        try:
            result = json.loads(process.stdout)
        except json.JSONDecodeError:
            self.fail(f"CLI must emit JSON, got {process.stdout!r}; stderr={process.stderr!r}")
        self.assertIs(result.get("ok"), success)
        return result

    def initialize(self, project=None, *args, success=True):
        return self.cli("--project-root", project or self.project, *args, success=success)

    def test_cli_entry_exists(self):
        self.assertTrue(SCRIPT.is_file(), "Approved initializer CLI has not been implemented")

    def test_create_expected_layout_and_json(self):
        result = self.initialize()
        self.assertEqual(result["project_root"], str(self.project.resolve()))
        self.assertIs(result["dry_run"], False)
        self.assertIsInstance(result["created"], list)
        self.assertIsInstance(result["skipped"], list)
        self.assertTrue(FILES.issubset(set(result["created"])))
        for relative in FILES:
            self.assertTrue((self.project / relative).is_file(), relative)
        self.assertEqual({p.relative_to(self.project).as_posix()
                          for p in self.project.rglob("*") if p.is_file()}, FILES)

    def test_repeat_preserves_binary_and_edited_files(self):
        self.initialize()
        (self.project / "ops/README.md").write_bytes(b"\x00\xffuser-owned README\r\n")
        (self.project / "ops/lessons.md").write_text("Verified user lesson\n", encoding="utf-8")
        (self.project / "ops/lessons/deployment.md").write_text(
            "Project-owned lesson and evidence\n", encoding="utf-8")
        before = snapshot(self.project)
        result = self.initialize()
        self.assertEqual(result["created"], [])
        self.assertTrue(FILES.issubset(set(result["skipped"])))
        self.assertEqual(snapshot(self.project), before)

    def test_only_missing_items_are_added(self):
        ops = self.project / "ops"
        ops.mkdir()
        readme = ops / "README.md"
        readme.write_bytes(b"\xffpreserve me")
        before = snapshot(self.project)["ops/README.md"]
        result = self.initialize()
        self.assertIn("ops/README.md", result["skipped"])
        self.assertNotIn("ops/README.md", result["created"])
        self.assertEqual(snapshot(self.project)["ops/README.md"], before)
        self.assertTrue(all((self.project / item).is_file() for item in FILES))

    def test_dry_run_writes_nothing(self):
        before = snapshot(self.base)
        result = self.initialize(None, "--dry-run")
        self.assertIs(result["dry_run"], True)
        self.assertEqual(result["project_root"], str(self.project.resolve()))
        self.assertEqual(snapshot(self.base), before)

    def test_requires_explicit_existing_directory(self):
        file_root = self.base / "regular-file"
        file_root.write_bytes(b"keep")
        for arguments in ((), ("--project-root", self.base / "missing"),
                          ("--project-root", file_root)):
            with self.subTest(arguments=arguments):
                before = snapshot(self.base)
                self.cli(*arguments, success=False)
                self.assertEqual(snapshot(self.base), before)

    def test_conflicts_are_rejected_before_any_write(self):
        for relative, directory in (("ops", False), ("ops/records", False),
                                    ("ops/lessons", False),
                                    ("ops/lessons.md", True),
                                    ("ops/records/.gitkeep", True)):
            with self.subTest(relative=relative):
                project = self.base / f"conflict-{len(list(self.base.iterdir()))}"
                project.mkdir()
                conflict = project / relative
                conflict.parent.mkdir(parents=True, exist_ok=True)
                conflict.mkdir() if directory else conflict.write_bytes(b"owned")
                before = snapshot(self.base)
                self.initialize(project, success=False)
                self.assertEqual(snapshot(self.base), before)

    def test_symlinks_are_rejected_before_any_write(self):
        outside = self.base / "outside"
        outside.mkdir()
        target_file = outside / "owned"
        target_file.write_bytes(b"outside untouched")
        for relative in ("", "ops", "ops/records", "ops/lessons", "ops/README.md",
                         "ops/records/.gitkeep"):
            with self.subTest(relative=relative):
                project = self.base / f"symlink-{len(list(self.base.iterdir()))}"
                if relative:
                    project.mkdir()
                    link = project / relative
                    link.parent.mkdir(parents=True, exist_ok=True)
                else:
                    link = project
                file_link = relative.endswith((".md", ".gitkeep"))
                link.symlink_to(target_file if file_link else outside,
                                target_is_directory=not file_link)
                before = snapshot(self.base)
                self.initialize(project, success=False)
                self.assertEqual(snapshot(self.base), before)

    def test_two_projects_are_isolated(self):
        other = self.base / "other-project"
        other.mkdir()
        self.initialize()
        (self.project / "ops/lessons.md").write_text("Project A only", encoding="utf-8")
        before = snapshot(self.project)
        result = self.initialize(other)
        self.assertEqual(result["project_root"], str(other.resolve()))
        self.assertEqual(snapshot(self.project), before)
        self.assertNotEqual((other / "ops/lessons.md").read_text(encoding="utf-8"),
                            "Project A only")


if __name__ == "__main__":
    unittest.main()
