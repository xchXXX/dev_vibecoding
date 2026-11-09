"""harness v2 单元测试：python3 -m unittest discover -s tests"""
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "platforms" / "claude" / "hooks"))
sys.path.insert(0, str(ROOT / "core" / "tools"))

import done_check  # noqa: E402
import guard  # noqa: E402
import install  # noqa: E402
import task  # noqa: E402


def bash(cmd):
    return guard.decide({"tool_name": "Bash", "tool_input": {"command": cmd}})


def path(tool, p):
    return guard.decide({"tool_name": tool, "tool_input": {"file_path": p}})


def quiet(fn, *a, **k):
    old, sys.stdout = sys.stdout, io.StringIO()
    try:
        return fn(*a, **k), sys.stdout.getvalue()
    finally:
        sys.stdout = old


class GuardTest(unittest.TestCase):
    def test_dangerous_git_asks(self):
        for cmd in ["git push --force origin main", "git push -f", "git push origin +main",
                    "git push --force-with-lease", "git push origin --delete feat", "git push -uf origin main",
                    "git push --mirror", "git push origin :old", "git -C repo push --force",
                    "git -c user.name=x push -f", "cd repo && git push --force", "sudo git push -f",
                    "git reset --hard HEAD~1", "git reset HEAD~1 --hard", "git clean -fdx", "git clean --force -d",
                    "git branch -D old", "git branch --delete --force x", "git branch -d -f x",
                    "git rebase -i HEAD~3", "git tag -d v1", "git tag -f v1", "git worktree prune",
                    "git checkout -- .", "ls; git push -f"]:
            with self.subTest(cmd=cmd):
                self.assertEqual((bash(cmd) or ("none",))[0], "ask")

    def test_root_delete_denied(self):
        for cmd in ["rm -rf /", "rm -rf /*", "rm -rf ~", "rm -rf ~/", "rm -rf $HOME", 'rm -rf "$HOME"',
                    "rm -rf ${HOME}", "rm -r -f /", "rm --recursive --force /", "sudo rm -rf / ",
                    "rm -Rf /home", "rm -rf /mnt/c/", "sudo -u root rm -rf /", "sudo -E rm -rf ~"]:
            with self.subTest(cmd=cmd):
                self.assertEqual((bash(cmd) or ("none",))[0], "deny")

    def test_normal_commands_pass(self):
        for cmd in ["git push origin feat", "git push -u origin codex/feat-x", "git status",
                    "git commit -m 'fix -f flag'", "git commit -m 'git push --force 会被拦'",
                    "git branch -d merged", "rm -rf .tmp/build", "rm -rf ./node_modules", "rm -f /tmp/x.log",
                    "git log --oneline", "pytest -q", "git fetch --prune", "git reset HEAD file.txt",
                    "git -C repo status", "git checkout main", "echo 'unbalanced", "git worktree list",
                    "rm -rf ~/project/.tmp"]:
            with self.subTest(cmd=cmd):
                self.assertIsNone(bash(cmd))

    def test_protected_paths(self):
        for tool, p in [("Write", "/repo/.env"), ("Edit", "C:\\repo\\.env.production"),
                        ("Write", "/repo/config/local/db.json"), ("Write", "/k/server.pem"),
                        ("Read", "/home/u/.ssh/id_ed25519"), ("Read", "/repo/.env"),
                        ("Read", "/srv/api.example.com/.env")]:
            with self.subTest(p=p):
                self.assertEqual((path(tool, p) or ("none",))[0], "ask")
        for tool, p in [("Write", "/repo/.env.example"), ("Write", "/repo/config/app.example.json"),
                        ("Write", "/repo/src/env.py"), ("Read", "/repo/docs/environment.md"),
                        ("Read", "/home/u/.ssh/id_rsa.pub"), ("Read", "/repo/README.md")]:
            with self.subTest(p=p):
                self.assertIsNone(path(tool, p))

    def test_matcher_covers_all_tools(self):
        frag = json.loads((ROOT / "platforms/claude/settings.fragment.json").read_text(encoding="utf-8"))
        matcher = frag["hooks"]["PreToolUse"][0]["matcher"].split("|")
        self.assertIn("done_check.py", frag["hooks"]["Stop"][0]["hooks"][0]["command"])
        for tool in ("Bash", *guard.PATH_TOOLS):
            self.assertIn(tool, matcher)

    def run_hook(self, payload):
        script = ROOT / "platforms" / "claude" / "hooks" / "guard.py"
        return subprocess.run([sys.executable, str(script)], input=payload, capture_output=True)

    def test_hook_io(self):
        ev = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
              "tool_input": {"command": "git push --force  # 中文说明"}}
        r = self.run_hook(json.dumps(ev, ensure_ascii=False).encode("utf-8"))
        self.assertEqual(r.returncode, 0)
        out = json.loads(r.stdout.decode("utf-8"))["hookSpecificOutput"]
        self.assertEqual((out["permissionDecision"], out["hookEventName"]), ("ask", "PreToolUse"))
        self.assertIn("强制推送", out["permissionDecisionReason"])
        ok = self.run_hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}}).encode())
        self.assertEqual((ok.returncode, ok.stdout), (0, b""))
        bad = self.run_hook(b"not json")
        self.assertEqual((bad.returncode, bad.stdout), (0, b""))


def transcript(*items):
    """造一份最小的会话记录：('user', 文本) / ('edit', 路径) / ('bash', 命令, 输出)。"""
    lines, n = [], 0
    for it in items:
        if it[0] == "user":
            lines.append({"type": "user", "message": {"content": it[1]}})
            continue
        n += 1
        tid = f"t{n}"
        if it[0] in ("edit", "blocked_edit"):
            use = {"type": "tool_use", "id": tid, "name": "Edit", "input": {"file_path": it[1]}}
            out = "updated" if it[0] == "edit" else "harness 拦截：施工流程：还没批准"
        elif it[0] == "read":
            use = {"type": "tool_use", "id": tid, "name": "Read", "input": {"file_path": it[1]}}
            out = "content"
        elif it[0] == "agent":  # ('agent', 描述[, 编号[, 工具名]])：编号写进结果，和真实记录一样
            use = {"type": "tool_use", "id": tid, "name": it[3] if len(it) > 3 else "Agent",
                   "input": {"description": it[1]}}
            out = f"Async agent launched successfully.\nagentId: {it[2]} (internal ID)" if len(it) > 2 else "report"
        elif it[0] == "agent_fg":  # ('agent_fg', 描述, 编号, 报告)：前台子代理，和真实记录一样报告在前、编号在最后
            use = {"type": "tool_use", "id": tid, "name": "Agent", "input": {"description": it[1]}}
            out = [{"type": "text", "text": it[3]}, {"type": "text", "text": f"agentId: {it[2]} (use SendMessage)"}]
            lines.append({"type": "assistant", "message": {"content": [use]}})
            lines.append({"type": "user", "toolUseResult": {"agentId": it[2], "status": "completed"},
                          "message": {"content": [{"type": "tool_result", "tool_use_id": tid, "content": out}]}})
            continue
        elif it[0] == "send":  # ('send', 收件人编号, 是否成功)：和真实的 SendMessage 记录同样格式
            use = {"type": "tool_use", "id": tid, "name": "SendMessage", "input": {"to": it[1], "message": "请复查"}}
            body = {"success": it[2], "message": f"Resuming agent {it[1][:7]}" if it[2] else "won't be resumed"}
            if it[2]:
                body["resumedAgentId"] = it[1]
            out = [{"type": "text", "text": json.dumps(body)}]
        else:
            use = {"type": "tool_use", "id": tid, "name": "Bash", "input": {"command": it[1]}}
            out = it[2]
        lines.append({"type": "assistant", "message": {"content": [use]}})
        lines.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tid,
                                                               "content": out}]}})
    return "\n".join(json.dumps(x, ensure_ascii=False) for x in lines)


class DoneCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "tests").mkdir()
        (self.root / "tests" / "test_a.py").write_text("x", encoding="utf-8")
        (self.root / "a.py").write_text("x", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, *items):
        return done_check.problem({"cwd": str(self.root)}, transcript(*items))

    def test_blocked_edit_is_not_counted(self):
        why = self.check(("user", "改一下"), ("blocked_edit", str(self.root / "a.py")))
        self.assertFalse(why)

    def test_edit_without_tests_blocks(self):
        why = self.check(("user", "只改一处"), ("edit", str(self.root / "a.py")),
                         ("bash", "python3 -c 'import a'", "ok"))
        self.assertIn("没有跑测试", why)
        self.assertIn("a.py", why)

    def test_tests_after_edit_pass(self):
        self.assertIsNone(self.check(("user", "改"), ("edit", str(self.root / "a.py")),
                                     ("bash", "python3 -m unittest discover -s tests", "Ran 3 tests\nOK")))
        # 测试失败也算验证过了（失败要如实报告，不是收工检查管的）
        self.assertIsNone(self.check(("user", "改"), ("edit", str(self.root / "a.py")),
                                     ("bash", "pytest -q", "1 failed, 2 passed")))

    def test_zero_tests_blocks(self):
        why = self.check(("user", "改"), ("edit", str(self.root / "a.py")),
                         ("bash", "python3 -m unittest discover -s tests", "Ran 0 tests\nNO TESTS RAN"))
        self.assertIn("0 个测试", why)

    def test_tests_before_last_edit_do_not_count(self):
        why = self.check(("user", "改"), ("bash", "pytest", "3 passed"), ("edit", str(self.root / "a.py")))
        self.assertIn("没有跑测试", why)

    def test_only_this_turn_counts(self):
        self.assertIsNone(self.check(("user", "改"), ("edit", str(self.root / "a.py")),
                                     ("user", "谢谢，顺便问个问题")))

    def test_docs_and_tmp_edits_ignored(self):
        for f in ("README.md", "docs/x.py", ".tmp/y.py", ".claude/settings.json"):
            with self.subTest(f=f):
                self.assertIsNone(self.check(("user", "改文档"), ("edit", str(self.root / f))))

    def test_no_tests_in_project_skips(self):
        for f in (self.root / "tests").iterdir():
            f.unlink()
        (self.root / "tests").rmdir()
        self.assertIsNone(self.check(("user", "改"), ("edit", str(self.root / "a.py"))))

    def test_declared_command_must_be_used(self):
        (self.root / "config" / "ai").mkdir(parents=True)
        (self.root / "config" / "ai" / "harness.json").write_text('{"test_command": "make test"}', encoding="utf-8")
        why = self.check(("user", "改"), ("edit", str(self.root / "a.py")), ("bash", "pytest", "3 passed"))
        self.assertIn("make test", why)
        self.assertIsNone(self.check(("user", "改"), ("edit", str(self.root / "a.py")),
                                     ("bash", "make test", "ok")))

    def test_declared_command_not_in_builtin_list(self):
        (self.root / "config" / "ai").mkdir(parents=True)
        (self.root / "config" / "ai" / "harness.json").write_text('{"test_command": "./run_tests.sh"}', encoding="utf-8")
        self.assertIsNone(self.check(("user", "改"), ("edit", str(self.root / "a.py")),
                                     ("bash", "./run_tests.sh", "Ran 5 tests\nOK")))

    def test_not_really_a_test_run(self):
        for cmd, out in [("pytest -q", "bash: pytest: command not found"), ("pip install pytest", "ok"),
                         ("python -m pytest -q", "This command requires approval"),
                         ("pytest", "The user doesn't want to proceed with this tool use. The tool use was rejected"),
                         ("pytest", "harness 拦截：..."),
                         ("grep unittest a.py", ""), ('git commit -m "add test"', ""),
                         ("python3 -m pytest", "No module named pytest")]:
            with self.subTest(cmd=cmd):
                self.assertIn("没有跑测试", self.check(("user", "改"), ("edit", str(self.root / "a.py")),
                                                     ("bash", cmd, out)))
        for cmd in ("cd sub && pytest -q", "uv run pytest", "poetry run pytest -q", "npm test", "pnpm run test"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.check(("user", "改"), ("edit", str(self.root / "a.py")),
                                             ("bash", cmd, "3 passed")))
        for cmd in ("uv pip install pytest", "poetry add pytest", "npm install jest"):
            with self.subTest(cmd=cmd):
                self.assertIn("没有跑测试", self.check(("user", "改"), ("edit", str(self.root / "a.py")),
                                                     ("bash", cmd, "installed")))

    def test_zero_tests_detection(self):
        self.assertTrue(done_check.zero_tests("?   pkg [no test files]"))
        self.assertFalse(done_check.zero_tests("running 3 tests\ntest result: ok. 3 passed\nrunning 0 tests"))

    def test_edit_outside_project_ignored(self):
        self.assertIsNone(self.check(("user", "改"), ("edit", "/tmp/elsewhere/probe.py")))

    def test_meta_user_message_does_not_start_new_turn(self):
        tr = transcript(("user", "改"), ("edit", str(self.root / "a.py")))
        meta = {"type": "user", "isMeta": True,
                "message": {"content": [{"type": "text", "text": "Base directory for this skill: ..."}]}}
        tr += "\n" + json.dumps(meta)
        self.assertIn("没有跑测试", done_check.problem({"cwd": str(self.root)}, tr))

    def test_non_git_project_with_tests_dir_checked(self):
        shutil.rmtree(self.root / ".git")
        self.assertIn("没有跑测试", self.check(("user", "改"), ("edit", str(self.root / "a.py"))))

    def test_flow_stuck_task_called_back(self):
        d = make_task(self.root)
        fill_plan(d)
        cmd = f"python3 task.py stage {d} plan-ready 写好了"
        task.register(d, "plan-ready", "写好了")
        self.assertIsNone(self.check(("user", "修个 bug"), ("bash", cmd, "已登记")))  # 等批准：可以停
        task.register(d, "approved", "批准", quote="可以")
        task.register(d, "tests", "写了")
        task.register(d, "implemented", "改完")
        why = self.check(("user", "可以"), ("edit", str(self.root / "a.py")),
                         ("bash", "python3 -m unittest discover -s tests", "Ran 3 tests\nOK"),
                         ("bash", f"python3 task.py stage {d} implemented 改完", "已登记"))
        self.assertIn("独立审查", why)
        self.assertIsNone(self.check(("user", "别的事"), ("bash", "ls", "")))  # 本轮没碰这个任务：不管
        task.register(d, "paused", "等用户决定")
        self.assertIsNone(self.check(("user", "可以"), ("bash", f"task.py stage {d} paused x", "")))

    def test_blocked_stage_registration_still_gets_next_step(self):
        d = make_task(self.root)
        fill_plan(d)
        task.register(d, "plan-ready", "写好了")
        task.register(d, "approved", "批准", quote="可以")
        task.register(d, "tests", "写了")
        task.register(d, "implemented", "改完")
        why = self.check(("user", "继续"),
                         ("bash", f"python3 task.py stage {d} review 通过 --result pass",
                          "harness 拦截：施工流程：还没有派独立的审查者"))
        self.assertIn("还没走完流程", why or "")
        self.assertNotIn("不合规", why or "")

    def test_blocked_words_inside_test_output_do_not_hide_the_run(self):
        why = self.check(("user", "改一下"), ("edit", str(self.root / "a.py")),
                         ("bash", "python3 -m unittest discover -s tests",
                          "test_reject ... the tool use was rejected (expected)\nRan 3 tests\nOK"))
        self.assertFalse(why)

    def test_flow_windows_path_reference(self):
        d = make_task(self.root, "tiny", "20261105-typo")
        fill_plan(d)
        task.register(d, "plan-ready", "写好了")
        task.register(d, "approved", "批准", quote="可以")
        task.register(d, "implemented", "改完")
        win = str(d).replace("/", "\\")
        why = self.check(("user", "继续"), ("bash", f"py task.py stage {win} implemented x", ""))
        self.assertIn("登记 implemented 和 done", why)

    def approved_task(self, level="regular"):
        d = make_task(self.root, level)
        fill_plan(d)
        task.register(d, "plan-ready", "写好了")
        task.register(d, "approved", "批准", quote="可以")
        return d

    def test_read_only_does_not_count_as_touched(self):
        d = self.approved_task()
        self.assertIsNone(self.check(("user", "上次那个任务做到哪了？"),
                                     ("read", str(d / "progress.md")),
                                     ("bash", f"python3 task.py status {d}", "当前阶段：approved")))

    def test_code_only_turn_includes_current_task(self):
        self.approved_task()
        why = self.check(("user", "继续"), ("edit", str(self.root / "a.py")),
                         ("bash", "python3 -m unittest discover -s tests", "Ran 3 tests\nOK"))
        self.assertIn("写测试", why)

    def test_review_without_subagent_flagged(self):
        d = self.approved_task()
        task.register(d, "tests", "写了")
        task.register(d, "implemented", "改完")
        task.register(d, "review", "自己审了", result="pass")
        why = self.check(("user", "继续"), ("bash", f"python3 task.py stage {d} review 通过 --result pass", ""))
        self.assertIn("没有派独立的审查者", why)
        ok = self.check(("user", "继续"), ("agent", "审查"),
                        ("bash", f"python3 task.py stage {d} review 通过 --result pass", ""))
        self.assertNotIn("子代理", ok or "")

    def test_self_approval_flagged(self):
        d = make_task(self.root)
        fill_plan(d)
        task.register(d, "plan-ready", "写好了")
        task.register(d, "approved", "批准", quote="好的")
        same_turn = self.check(("user", "修个 bug"),
                               ("bash", f"python3 task.py stage {d} plan-ready 写好了", ""),
                               ("bash", f'python3 task.py stage {d} approved 批准 --quote "好的"', ""))
        self.assertIn("同一轮", same_turn)
        wrong_quote = self.check(("user", "先等等，我再想想"),
                                 ("bash", f'python3 task.py stage {d} approved 批准 --quote "好的"', ""))
        self.assertIn("不在用户这一轮的消息里", wrong_quote)
        fine = self.check(("user", "好的，按这个做"),
                          ("bash", f'python3 task.py stage {d} approved 批准 --quote "好的"', ""))
        self.assertNotIn("不合规", fine or "")

    def test_asking_approval_without_registered_plan(self):
        why = done_check.flow_problem(str(self.root), [], "帮我看看",
                                      last_message="原因找到了。我建议这样改……等你批准后我就动手。")
        self.assertIn("登记 plan-ready", "".join(why))
        for msg in ("用的是 unittest。", "这会覆盖远端历史，你确认后我再强推。", "这两个要求矛盾，你确认一下要哪种？"):
            with self.subTest(msg=msg):
                self.assertEqual(done_check.flow_problem(str(self.root), [], "问题", last_message=msg), [])

    def test_flow_and_test_problems_combined(self):
        d = self.approved_task()
        task.register(d, "tests", "写了")
        task.register(d, "implemented", "改完")
        why = self.check(("user", "继续"), ("edit", str(self.root / "a.py")),
                         ("bash", f"python3 task.py stage {d} implemented 改完", ""))
        self.assertIn("独立审查", why)
        self.assertIn("没有跑测试", why)

    def run_hook(self, event):
        script = ROOT / "platforms" / "claude" / "hooks" / "done_check.py"
        return subprocess.run([sys.executable, str(script)], input=json.dumps(event).encode("utf-8"),
                              capture_output=True)

    def test_hook_io(self):
        tr = self.root / "t.jsonl"
        tr.write_text(transcript(("user", "改"), ("edit", str(self.root / "a.py"))), encoding="utf-8")
        r = self.run_hook({"cwd": str(self.root), "transcript_path": str(tr), "stop_hook_active": False})
        out = json.loads(r.stdout.decode("utf-8"))
        self.assertEqual(out["decision"], "block")
        self.assertIn("收工检查", out["reason"])
        again = self.run_hook({"cwd": str(self.root), "transcript_path": str(tr), "stop_hook_active": True})
        self.assertEqual((again.returncode, again.stdout), (0, b""))  # 已叫回过一次，放行
        broken = self.run_hook({"cwd": str(self.root), "transcript_path": "/no/such/file"})
        self.assertEqual((broken.returncode, broken.stdout), (0, b""))


def fill_plan(d):
    """把模板占位符填上内容，模拟助手写好了方案。"""
    import re
    f = Path(d) / "plan.md"
    text = re.sub(r"(^## (?:要同步的文档|关键前提)\s*$).*?(?=^## )", r"\1\n无\n\n", f.read_text(encoding="utf-8"),
                  flags=re.M | re.S)
    f.write_text(re.sub(r"<(?!br|!--)[^<>\n]{1,60}>", "已填写", text), encoding="utf-8")


def set_docs(d, rows):
    """把“要同步的文档”一节换成给定的行：[(文档, 什么时候改, 改什么)]。"""
    import re
    f = Path(d) / "plan.md"
    table = "| 文档 | 什么时候改 | 改什么 |\n|---|---|---|\n" + "".join(f"| {a} | {b} | {c} |\n" for a, b, c in rows)
    f.write_text(re.sub(r"(^## 要同步的文档\s*$).*?(?=^## )", lambda m: m.group(1) + "\n" + table + "\n",
                        f.read_text(encoding="utf-8"), flags=re.M | re.S), encoding="utf-8")


def finish_steps(d):
    """把施工步骤表的状态都改成“完成”，模拟施工中随手更新了状态。"""
    f = Path(d) / "plan.md"
    f.write_text(f.read_text(encoding="utf-8").replace("| 待做 |", "| 完成 |"), encoding="utf-8")


def set_premises(d, rows, decide=None):
    """把“关键前提”一节换成给定的行：[(前提, 怎么验证的, 结果)]；decide 给出时替换“需要你决定”的内容。"""
    import re
    f = Path(d) / "plan.md"
    table = "| 前提 | 怎么验证的 | 结果 |\n|---|---|---|\n" + "".join(f"| {a} | {b} | {c} |\n" for a, b, c in rows)
    text = re.sub(r"(^## 关键前提\s*$).*?(?=^## )", lambda m: m.group(1) + "\n" + table + "\n",
                  f.read_text(encoding="utf-8"), flags=re.M | re.S)
    if decide is not None:
        text = re.sub(r"(^## 需要你决定\s*$).*?(?=^## )", lambda m: m.group(1) + "\n" + decide + "\n\n", text,
                      flags=re.M | re.S)
    f.write_text(text, encoding="utf-8")


def gto_to_review_pass(d):
    """GTO 任务从批准走到第一批审查通过（没有“先改”文档，不用文档审查）。"""
    task.register(d, "plan-ready", "写好了")
    task.register(d, "approved", "批准", quote="可以")
    task.register(d, "tests", "写了")
    task.register(d, "implemented", "第一批完成")
    task.register(d, "review", "第一批通过", result="pass")


def make_task(root, level="regular", task_id="20261105-demo"):
    task.cmd_new(str(root), task_id, "演示任务", level)
    return Path(root) / "docs" / "tasks" / task_id


def set_ac(d, result):
    f = Path(d) / "acceptance.md"
    t = f.read_text(encoding="utf-8")
    import re
    t = re.sub(r"^\| AC-01 .*\n", "", t, flags=re.M)
    f.write_text(t.replace("|---|---|---|---|\n", f"|---|---|---|---|\n| AC-01 | {result} | 见日志 | 无 |\n", 1),
                 encoding="utf-8")


class TaskToolTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.d = make_task(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def stage(self, *args, **kw):
        return task.register(self.d, *args, **kw)

    def test_new_fills_standard_flow_and_level(self):
        self.assertEqual(sorted(p.name for p in self.d.iterdir()), ["acceptance.md", "plan.md", "progress.md"])
        plan = (self.d / "plan.md").read_text(encoding="utf-8")
        for s in ("level: regular", "status: draft", "# 演示任务", "## 涉及的部件", "## 施工流程",
                  "```mermaid", "标准流程（常规任务）", "独立审查", "独立验收"):
            self.assertIn(s, plan)
        gto = make_task(self.root, "gto", "20261105-big")
        self.assertIn("测试子代理", (gto / "plan.md").read_text(encoding="utf-8"))
        with self.assertRaises(task.TaskError):
            task.cmd_new(str(self.root), "Demo Task", "x", "regular")

    def test_incomplete_plan_rejected(self):
        with self.assertRaises(task.TaskError) as e:
            self.stage("plan-ready", "写好了")
        self.assertIn("占位符", str(e.exception))
        fill_plan(self.d)
        f = self.d / "plan.md"
        f.write_text(f.read_text(encoding="utf-8").replace("## 举个例子", "## 别的标题"), encoding="utf-8")
        with self.assertRaises(task.TaskError) as e:
            self.stage("plan-ready", "写好了")
        self.assertIn("缺少“举个例子”", str(e.exception))

    def test_doc_section_required_for_regular(self):
        fill_plan(self.d)
        import re
        f = self.d / "plan.md"
        f.write_text(re.sub(r"^## 要同步的文档\s*$.*?(?=^## )", "", f.read_text(encoding="utf-8"), flags=re.M | re.S),
                     encoding="utf-8")
        with self.assertRaises(task.TaskError) as e:
            self.stage("plan-ready", "写好了")
        self.assertIn("要同步的文档", str(e.exception))
        d = make_task(self.root, "regular", "20261106-docs")
        fill_plan(d)
        set_docs(d, [("接口说明", "先改", "x")])
        with self.assertRaises(task.TaskError) as e:
            task.register(d, "plan-ready", "写好了")
        self.assertIn("路径", str(e.exception))
        set_docs(d, [("`docs/api.md`", "随便", "x")])
        with self.assertRaises(task.TaskError) as e:
            task.register(d, "plan-ready", "写好了")
        self.assertIn("先改", str(e.exception))
        set_docs(d, [("`docs/api.md`", "先改", "x"), ("旧说明", "不用改：不涉及", "无")])
        self.assertIn("plan-ready", task.register(d, "plan-ready", "写好了"))

    def test_docs_first_checked_at_tests_and_after_at_implemented(self):
        import datetime, os, time
        fill_plan(self.d)
        set_docs(self.d, [("接口说明 `docs/api.md`", "先改", "加除法"), ("`README.md`", "实现后", "用法"),
                          ("`docs/old.md`", "不用改：这次不涉及", "无")])
        api, readme = self.root / "docs" / "api.md", self.root / "README.md"
        api.write_text("旧", encoding="utf-8")
        readme.write_text("旧", encoding="utf-8")
        later = datetime.datetime.now() + datetime.timedelta(minutes=5)
        self.stage("plan-ready", "写好了")
        self.stage("approved", "批准", quote="可以", now=later)  # 文件都是批准之前改的
        with self.assertRaises(task.TaskError) as e:
            self.stage("tests", "写了测试")
        self.assertIn("docs/api.md", str(e.exception))
        self.assertNotIn("README", str(e.exception))
        future = time.time() + 600
        os.utime(api, (future, future))
        self.stage("tests", "写了测试")
        with self.assertRaises(task.TaskError) as e:
            self.stage("implemented", "改完")
        self.assertIn("README.md", str(e.exception))
        os.utime(readme, (future, future))
        self.stage("implemented", "改完")

    def test_doc_check_edges(self):
        import datetime, os, time
        fill_plan(self.d)
        # 字段名不算路径；“不用改”必须写原因
        set_docs(self.d, [("字段 `user.name` 见 `docs/api.md`", "先改", "x"), ("`docs/b.md`", "不用改", "")])
        with self.assertRaises(task.TaskError) as e:
            self.stage("plan-ready", "写好了")
        self.assertIn("原因", str(e.exception))
        self.assertEqual(task.doc_rows(task.read(self.d, "plan.md"))[0][0], ["docs/api.md"])
        # 列整个 docs/ 目录：任务记录自己的改动不算
        set_docs(self.d, [("`docs/`", "先改", "x")])
        (self.root / "docs" / "api.md").write_text("旧", encoding="utf-8")
        old = time.time() - 7200
        os.utime(self.root / "docs" / "api.md", (old, old))
        t0 = datetime.datetime.now()
        self.stage("plan-ready", "写好了")
        self.stage("approved", "批准", quote="可以", now=t0 - datetime.timedelta(hours=1))
        with self.assertRaises(task.TaskError):
            self.stage("tests", "写了")
        # 批准后改好文档；用户改方案重新批准，已改好的文档不用再改一次
        os.utime(self.root / "docs" / "api.md", (time.time() - 1800, time.time() - 1800))
        self.stage("plan-ready", "改了方案")
        self.stage("approved", "再批准", quote="可以", now=t0)
        self.stage("tests", "写了")

    def test_doc_table_rechecked_during_construction(self):
        import os, time
        fill_plan(self.d)
        set_docs(self.d, [("`docs/api.md`", "先改", "x"), ("`README.md`", "实现后", "y")])
        self.stage("plan-ready", "写好了")
        self.stage("approved", "批准", quote="可以")
        set_docs(self.d, [("`docs/api.md`", "以后再说", "x"), ("`README.md`", "实现后", "y")])
        with self.assertRaises(task.TaskError) as e:
            self.stage("tests", "写了")
        self.assertIn("以后再说", str(e.exception))
        set_docs(self.d, [("`README.md`", "实现后", "y")])  # 整行删掉
        with self.assertRaises(task.TaskError) as e:
            self.stage("tests", "写了")
        self.assertIn("docs/api.md", str(e.exception))
        set_docs(self.d, [("`docs/api.md`", "实现后", "x"), ("`README.md`", "实现后", "y")])  # 偷偷推迟
        with self.assertRaises(task.TaskError) as e:
            self.stage("tests", "写了")
        self.assertIn("推迟", str(e.exception))
        set_docs(self.d, [("`docs/api.md`", "不用改：已经写好了", "无"), ("`README.md`", "实现后", "y")])
        self.stage("tests", "写了")

    def test_premise_section_rules(self):
        import re
        fill_plan(self.d)
        f = self.d / "plan.md"
        text = f.read_text(encoding="utf-8")
        f.write_text(re.sub(r"^## 关键前提\s*$.*?(?=^## )", "", text, flags=re.M | re.S), encoding="utf-8")
        with self.assertRaises(task.TaskError) as e:
            self.stage("plan-ready", "写好了")
        self.assertIn("关键前提", str(e.exception))
        f.write_text(text, encoding="utf-8")
        cases = [
            ([("add 只在测试里用", "搜了全部调用", "应该没问题")], None, "成立"),
            ([("add 只在测试里用", "", "成立：只有测试在用")], None, "怎么验证"),
            ([("线上配置没人改过", "看不到线上", "未验证：没有服务器权限")], "无", "需要你决定"),
        ]
        for rows, decide, word in cases:
            with self.subTest(word=word):
                set_premises(self.d, rows, decide)
                with self.assertRaises(task.TaskError) as e:
                    self.stage("plan-ready", "写好了")
                self.assertIn(word, str(e.exception))
        for rows, decide, word in [
            ([("线上配置没人改过", "看不到线上", "未验证")], "- 线上配置没人改过：未验证", "原因"),
            ([("线上配置没人改过", "看不到线上", "未验证：没有权限")], "- 无未验证的前提", "需要你决定"),
        ]:
            with self.subTest(word=word):
                set_premises(self.d, rows, decide)
                with self.assertRaises(task.TaskError) as e:
                    self.stage("plan-ready", "写好了")
                self.assertIn(word, str(e.exception))
        set_premises(self.d, [("add 只在测试里用", "搜了全部调用", "**不成立**：main.py 也在用，方案已把它一起改"),
                              ("线上配置没人改过", "看不到线上", "未验证：没有服务器权限")],
                     "- 线上配置是否被改过未验证，施工第一步先确认")
        self.assertIn("plan-ready", self.stage("plan-ready", "写好了"))

    def test_failed_premise_must_reach_decide_section(self):
        fill_plan(self.d)
        broken = ("add 只在测试里用", "全项目搜索 add", "不成立：main.py 也在用，方案已把它一起改")
        for decide in ("无", "- 无。需要你知道的是：main.py 也会被改", "- 暂无", "没有", "",
                       "- 暂时没有", "目前无", "（无）", "(无)", "N/A", "None", "1. 无", "> 无", "- [ ] 无",
                       "**无**", "<!-- 备注 -->\n无", "| 事项 |\n|---|\n| 无 |", "没有需要你决定的", "无需决定",
                       "——", "- 略", "- 空", "- 暂不需要", "n.a.", "Nothing",
                       "无 需要你知道的是：主程序也会被改", "暂无 需要你知道：主程序也会被改", "### 无",
                       "None needed.", "Nothing to decide.", "~~无~~", "_无_"):
            with self.subTest(decide=decide):
                set_premises(self.d, [broken], decide)
                with self.assertRaises(task.TaskError) as e:
                    self.stage("plan-ready", "写好了")
                self.assertIn("需要你决定", str(e.exception))
        # 真实好方案的写法：用自己的话转述，交给用户决定；开头碰巧是“没有/无”的正常句子也不误拦
        for decide in ("- 你说“只有测试在用”，实际 main.py 也在用。我建议一起改成 plus，你同意吗？",
                       "没有问题，但主程序也在用，我建议一起改，你同意吗？",
                       "无论选哪种，我都建议把主程序一起改，你看呢？",
                       "1. 主程序也在用 add，建议一起改名，请确认",
                       "- 没有 `main.py` 一起改的话程序会报错，建议一起改，可以吗？"):
            with self.subTest(decide=decide):
                set_premises(self.d, [broken], decide)
                self.assertIn("plan-ready", self.stage("plan-ready", "写好了"))

    def test_unverified_premise_needs_no_copied_words(self):
        fill_plan(self.d)
        set_premises(self.d, [("线上配置没人改过", "看不到线上", "未验证：没有服务器权限")],
                     "- 服务器上的设置有没有被人改过，我这里查不到，施工第一步先确认")
        self.assertIn("plan-ready", self.stage("plan-ready", "写好了"))

    def test_all_premises_hold_decide_can_be_none(self):
        fill_plan(self.d)
        set_premises(self.d, [("测试能跑", "跑了测试", "成立：2 个测试通过")], "无")
        self.assertIn("plan-ready", self.stage("plan-ready", "写好了"))

    def test_gto_docs_review_before_tests(self):
        import os, time
        d = make_task(self.root, "gto", "20261106-gto")
        fill_plan(d)
        set_docs(d, [("`docs/api.md`", "先改", "x")])
        (self.root / "docs" / "api.md").write_text("旧", encoding="utf-8")
        task.register(d, "plan-ready", "写好了")
        task.register(d, "approved", "批准", quote="可以")
        future = time.time() + 600
        os.utime(self.root / "docs" / "api.md", (future, future))
        with self.assertRaises(task.TaskError) as e:
            task.register(d, "tests", "写了")
        self.assertIn("文档审查", str(e.exception))
        task.register(d, "docs", "审查者说文档有问题", result="fail")
        self.assertTrue(task.edit_allowed(self.root))
        task.register(d, "docs", "改好后复查通过", result="pass")
        self.assertTrue(task.edit_allowed(self.root))
        self.assertIn("tests", task.register(d, "tests", "写了"))
        # 常规任务没有文档审查这一步
        fill_plan(self.d)
        self.stage("plan-ready", "写好了")
        self.stage("approved", "批准", quote="可以")
        with self.assertRaises(task.TaskError):
            self.stage("docs", "审", result="pass")

    def test_gto_batches_check_usage_docs_before_acceptance(self):
        import os, time
        d = make_task(self.root, "gto", "20261106-batch-docs")
        fill_plan(d)
        set_docs(d, [("`README.md`", "实现后", "用法")])
        (self.root / "README.md").write_text("旧", encoding="utf-8")
        old = time.time() - 7200
        os.utime(self.root / "README.md", (old, old))
        gto_to_review_pass(d)  # 第一批登记“实现完成”时不要求先改用法文档
        task.register(d, "batch", "开始第 2 批")
        task.register(d, "implemented", "第二批完成")
        task.register(d, "review", "第二批通过", result="pass")
        with self.assertRaises(task.TaskError) as e:
            task.register(d, "acceptance", "验收", result="pass")
        self.assertIn("README.md", str(e.exception))
        future = time.time() + 600
        os.utime(self.root / "README.md", (future, future))
        task.register(d, "acceptance", "验收", result="pass")

    def test_gto_reapproval_keeps_docs_review_when_docs_unchanged(self):
        import os, time
        d = make_task(self.root, "gto", "20261106-reapprove")
        fill_plan(d)
        set_docs(d, [("`docs/api.md`", "先改", "x")])
        (self.root / "docs" / "api.md").write_text("旧", encoding="utf-8")
        task.register(d, "plan-ready", "写好了")
        task.register(d, "approved", "批准", quote="可以")
        future = time.time() + 600
        os.utime(self.root / "docs" / "api.md", (future, future))
        task.register(d, "docs", "审过", result="pass")
        task.register(d, "tests", "写了")
        task.register(d, "implemented", "做了")
        task.register(d, "review", "有问题", result="fail")
        task.register(d, "plan-ready", "用户改了方案")
        task.register(d, "approved", "再批准", quote="可以")
        self.assertIn("tests", task.register(d, "tests", "文档清单没变，不用重审"))
        # 文档清单变了要重审
        (self.root / "docs" / "b.md").write_text("新", encoding="utf-8")
        os.utime(self.root / "docs" / "b.md", (future, future))
        task.register(d, "implemented", "做了")
        task.register(d, "review", "有问题", result="fail")
        set_docs(d, [("`docs/api.md`", "先改", "x"), ("`docs/b.md`", "先改", "y")])
        task.register(d, "plan-ready", "又改了方案，多了一份先改文档")
        task.register(d, "approved", "再批准", quote="可以")
        with self.assertRaises(task.TaskError) as e:
            task.register(d, "tests", "写了")
        self.assertIn("重新", str(e.exception))
        # 清单变短（一份改成“不用改”）不用重审；说明里伪造的清单不算数
        task.register(d, "docs", "重审通过（说明里写了（审过的文档：docs/api.md、docs/b.md、docs/c.md））", result="pass")
        task.register(d, "tests", "写了")
        task.register(d, "implemented", "做了")
        task.register(d, "review", "有问题", result="fail")
        set_docs(d, [("`docs/api.md`", "先改", "x"), ("`docs/b.md`", "不用改：已够用", "无"),
                     ("`docs/c.md`", "先改", "z")])
        (self.root / "docs" / "c.md").write_text("新", encoding="utf-8")
        os.utime(self.root / "docs" / "c.md", (future, future))
        task.register(d, "plan-ready", "加了 c")
        task.register(d, "approved", "再批准", quote="可以")
        with self.assertRaises(task.TaskError):
            task.register(d, "tests", "c 没审过，伪造的清单不算")
        set_docs(d, [("`docs/api.md`", "先改", "x"), ("`docs/b.md`", "不用改：已够用", "无"),
                     ("`docs/c.md`", "不用改：这次先不做", "无")])
        self.assertIn("tests", task.register(d, "tests", "清单变短，不用重审"))

    def test_gto_docs_content_change_needs_rereview(self):
        import os, time
        d = make_task(self.root, "gto", "20261107-fp")
        fill_plan(d)
        set_docs(d, [("`docs/api.md`", "先改", "x")])
        api = self.root / "docs" / "api.md"
        api.write_text("旧", encoding="utf-8")
        task.register(d, "plan-ready", "写好了")
        task.register(d, "approved", "批准", quote="可以")
        api.write_text("审过的版本", encoding="utf-8")
        future = time.time() + 600
        os.utime(api, (future, future))
        task.register(d, "docs", "审过", result="pass")
        task.register(d, "tests", "写了")
        task.register(d, "implemented", "做了")
        task.register(d, "review", "有问题", result="fail")
        # 只打开存一下、内容没变：不用重审
        os.utime(api, (future + 60, future + 60))
        task.register(d, "plan-ready", "改了方案")
        task.register(d, "approved", "再批准", quote="可以")
        task.register(d, "tests", "内容没变，不用重审")
        task.register(d, "implemented", "做了")
        task.register(d, "review", "有问题", result="fail")
        # 内容被大改：要重审
        api.write_text("返工时改了一大半", encoding="utf-8")
        task.register(d, "plan-ready", "又改了方案")
        task.register(d, "approved", "再批准", quote="可以")
        with self.assertRaises(task.TaskError) as e:
            task.register(d, "tests", "写了")
        self.assertIn("内容变了", str(e.exception))

    def test_gto_docs_changed_after_review_can_be_reviewed_again(self):
        import os, time
        d = make_task(self.root, "gto", "20261107-again")
        fill_plan(d)
        set_docs(d, [("`docs/api.md`", "先改", "x")])
        api = self.root / "docs" / "api.md"
        api.write_text("旧", encoding="utf-8")
        task.register(d, "plan-ready", "写好了")
        task.register(d, "approved", "批准", quote="可以")
        api.write_text("第一版", encoding="utf-8")
        future = time.time() + 600
        os.utime(api, (future, future))
        task.register(d, "docs", "审过", result="pass")
        api.write_text("审完又改了", encoding="utf-8")
        with self.assertRaises(task.TaskError) as e:
            task.register(d, "tests", "写了")
        self.assertIn("内容变了", str(e.exception))
        tasks = [x for x in task.project_tasks(self.root) if x["id"] == d.name]
        self.assertIn("文档审查", task.next_step_hint(tasks[0]))  # 提示和拒绝理由一致
        task.register(d, "docs", "再审一次", result="pass")  # 不用重新批准
        self.assertIn("tests", task.register(d, "tests", "写了"))

    def test_fingerprint_edges(self):
        (self.root / "docs" / "spec").mkdir(parents=True)
        (self.root / "docs" / "spec" / "a.md").write_text("内容", encoding="utf-8")
        before = task.fingerprint(self.root, "docs/spec")
        (self.root / "docs" / "spec" / "__pycache__").mkdir()
        (self.root / "docs" / "spec" / "__pycache__" / "x.pyc").write_bytes(b"1")
        self.assertEqual(task.fingerprint(self.root, "docs/spec"), before)  # 缓存文件不算
        (self.root / "docs" / "a#b.md").write_text("x", encoding="utf-8")
        snap = "docs/a#b.md#" + task.fingerprint(self.root, "docs/a#b.md")
        self.assertEqual(task.parse_reviewed(snap), {"docs/a#b.md": task.fingerprint(self.root, "docs/a#b.md")})

    def test_gto_without_first_docs_skips_docs_review(self):
        d = make_task(self.root, "gto", "20261106-gto2")
        fill_plan(d)
        task.register(d, "plan-ready", "写好了")
        task.register(d, "approved", "批准", quote="可以")
        self.assertIn("tests", task.register(d, "tests", "写了"))

    def test_gto_batches(self):
        d = make_task(self.root, "gto", "20261106-batch")
        fill_plan(d)
        gto_to_review_pass(d)
        self.assertFalse(task.edit_allowed(self.root))  # 审查通过后门锁上
        task.register(d, "batch", "开始第 2 批")
        self.assertTrue(task.edit_allowed(self.root))  # 签了“开始下一批”门重新打开
        with self.assertRaises(task.TaskError):
            task.register(d, "acceptance", "直接验收", result="pass")
        task.register(d, "implemented", "第二批完成")
        task.register(d, "review", "第二批通过", result="pass")
        task.register(d, "acceptance", "通过", result="pass")
        # 常规任务不能分批
        fill_plan(self.d)
        for st, kw in (("plan-ready", {}), ("approved", {"quote": "可以"}), ("tests", {}), ("implemented", {}),
                       ("review", {"result": "pass"})):
            self.stage(st, "x", **kw)
        with self.assertRaises(task.TaskError):
            self.stage("batch", "开始第 2 批")

    def test_done_task_check_skips_new_sections(self):
        d = make_task(self.root, "tiny", "20261106-old")
        fill_plan(d)
        finish_steps(d)
        for st, kw in (("plan-ready", {}), ("approved", {"quote": "可以"}), ("implemented", {}), ("done", {})):
            task.register(d, st, "x", **kw)
        f = d / "plan.md"
        import re
        f.write_text(re.sub(r"^## 施工流程\s*$.*?(?=^## |\Z)", "", f.read_text(encoding="utf-8"), flags=re.M | re.S),
                     encoding="utf-8")
        self.assertFalse([p for p in task.cmd_check(d) if p.startswith("方案：")])

    def test_blocked_step_makes_done_wait_for_user(self):
        d = make_task(self.root, "tiny", "20261106-blocked")
        fill_plan(d)
        f = d / "plan.md"
        f.write_text(f.read_text(encoding="utf-8").replace("| 待做 |", "| 阻塞 |"), encoding="utf-8")
        task.register(d, "plan-ready", "写好了")
        task.register(d, "approved", "批准", quote="可以")
        task.register(d, "implemented", "改完")
        self.assertIn("awaiting-user", task.register(d, "done", "完成，有一步阻塞"))

    def test_tiny_flow_section_with_only_chart_is_not_empty(self):
        d = make_task(self.root, "tiny", "20261105-chart")
        fill_plan(d)
        f = d / "plan.md"
        import re
        text = f.read_text(encoding="utf-8")
        text = re.sub(r"本次步骤与分工：.*?(?=^## )", "", text, flags=re.M | re.S)
        f.write_text(text, encoding="utf-8")
        self.assertIn("```", task.section(text, "施工流程"))
        self.assertNotIn("施工流程”是空的", "；".join(task.plan_problems(text, "tiny")))

    def test_tiny_plan_may_omit_sections(self):
        d = make_task(self.root, "tiny", "20261105-typo")
        f = d / "plan.md"
        text = f.read_text(encoding="utf-8")
        import re
        for name in ("改前 / 改后", "举个例子", "施工摘要", "涉及的部件", "为什么这样做", "需要你决定", "详细核对区"):
            text = re.sub(rf"^## {re.escape(name)}\s*$.*?(?=^## |\Z)", "", text, flags=re.M | re.S)
        f.write_text(text, encoding="utf-8")
        fill_plan(d)
        self.assertIn("plan-ready", task.register(d, "plan-ready", "写好了"))
        task.register(d, "approved", "批准", quote="可以")
        task.register(d, "implemented", "改完，测试通过")
        with self.assertRaises(task.TaskError) as e:
            task.register(d, "done", "步骤状态没更新")
        self.assertIn("待做", str(e.exception))
        finish_steps(d)
        self.assertIn("done", task.register(d, "done", "完成"))  # 极小任务不需要审查和验收

    def test_full_order_enforced(self):
        fill_plan(self.d)
        self.stage("plan-ready", "写好了")
        with self.assertRaises(task.TaskError):
            self.stage("implemented", "跳过批准")
        with self.assertRaises(task.TaskError) as e:
            self.stage("approved", "批准")
        self.assertIn("原话", str(e.exception))
        self.stage("approved", "批准", quote="可以")
        with self.assertRaises(task.TaskError):
            self.stage("implemented", "跳过测试")
        self.stage("tests", "写了测试，确认失败")
        self.stage("implemented", "改完")
        with self.assertRaises(task.TaskError):
            self.stage("acceptance", "跳过审查", result="pass")
        with self.assertRaises(task.TaskError):
            self.stage("done", "跳过审查和验收")
        with self.assertRaises(task.TaskError):
            self.stage("review", "没写结果")
        self.stage("review", "第 1 轮", result="fail")
        self.stage("implemented", "修了")
        self.stage("review", "第 2 轮", result="pass")
        self.stage("acceptance", "第 1 轮", result="fail")
        self.stage("implemented", "修了")
        self.stage("acceptance", "第 2 轮", result="pass")  # 验收返工后直接回原验收者
        with self.assertRaises(task.TaskError) as e:
            self.stage("done", "完成")
        self.assertIn("AC-01", str(e.exception))
        set_ac(self.d, "待用户")
        finish_steps(self.d)
        self.stage("done", "完成")
        plan = (self.d / "plan.md").read_text(encoding="utf-8")
        self.assertIn("status: awaiting-user", plan)
        self.assertIn("用户原话：“可以”", (self.d / "progress.md").read_text(encoding="utf-8"))
        with self.assertRaises(task.TaskError):
            self.stage("implemented", "完成后再改")
        code, out = quiet(task.main, ["check", str(self.d)])
        self.assertEqual(code, 0, out)

    def test_pause_resume_and_three_round_warning(self):
        fill_plan(self.d)
        self.stage("plan-ready", "写好了")
        self.stage("approved", "批准", quote="好")
        self.stage("tests", "写了")
        self.stage("implemented", "改完")
        for i in range(2):
            self.stage("review", f"第 {i + 1} 轮", result="fail")
            self.stage("implemented", "修了")
        msg = self.stage("review", "第 3 轮", result="fail")
        self.assertIn("连续 3 轮", msg)
        self.stage("paused", "三轮未解决，问用户")
        with self.assertRaises(task.TaskError):
            self.stage("implemented", "暂停中")
        self.stage("resume", "用户回复了")
        self.assertEqual(task.effective(task.stages((self.d / "progress.md").read_text(encoding="utf-8"))),
                         "review:fail")

    def test_status_and_check(self):
        code, out = quiet(task.main, ["check", str(self.d)])
        self.assertEqual(code, 0, out)
        set_ac(self.d, "好")
        code, out = quiet(task.main, ["check", str(self.d)])
        self.assertEqual(code, 1)
        code, out = quiet(task.main, ["status", str(self.d)])
        self.assertIn("下一步可登记：paused、plan-ready", out)

    def test_level_locked_after_approval(self):
        fill_plan(self.d)
        self.stage("plan-ready", "写好了")
        self.stage("approved", "批准", quote="可以")
        self.stage("tests", "写了")
        self.stage("implemented", "改完")
        f = self.d / "plan.md"
        f.write_text(f.read_text(encoding="utf-8").replace("level: regular", "level: tiny"), encoding="utf-8")
        with self.assertRaises(task.TaskError) as e:
            self.stage("done", "降级后直接完成")
        self.assertIn("重新登记 plan-ready", str(e.exception))
        self.assertEqual(task.project_tasks(self.root)[0]["level"], "regular")
        self.assertIn("plan-ready", self.stage("plan-ready", "改成极小任务，重新等批准"))

    def test_level_spoof_in_note_ignored(self):
        fill_plan(self.d)
        self.stage("plan-ready", "写好了")
        self.stage("approved", "批准（级别：tiny）", quote="可以")
        f = self.d / "plan.md"
        f.write_text(f.read_text(encoding="utf-8").replace("level: regular", "level: tiny"), encoding="utf-8")
        with self.assertRaises(task.TaskError):
            self.stage("implemented", "冒充极小任务")

    def test_plan_ready_allowed_mid_construction(self):
        fill_plan(self.d)
        self.stage("plan-ready", "写好了")
        self.stage("approved", "批准", quote="可以")
        self.stage("tests", "写了")
        self.stage("plan-ready", "发现范围要变，改了方案")
        self.assertEqual(task.edit_allowed(self.root), [])

    def test_placeholder_and_empty_tables(self):
        fill_plan(self.d)
        f = self.d / "plan.md"
        text = f.read_text(encoding="utf-8")
        text = text.replace("## 一句话建议\n已填写", "## 一句话建议\n返回 `List<String>`，命令 `task.py new <项目根>`，a<b 和 c>d")
        f.write_text(text, encoding="utf-8")
        self.assertEqual(task.plan_problems(text, "regular"), [])
        import re
        empty = re.sub(r"(本次步骤与分工：\n\n\|.*\|\n\|[-|]+\|\n)\|.*\|\n", r"\1", text)
        self.assertIn("“施工流程”里的“本次步骤与分工”表是空的", task.plan_problems(empty, "regular"))

    def test_newer_unapproved_task_closes_edits(self):
        fill_plan(self.d)
        self.stage("plan-ready", "写好了")
        self.stage("approved", "批准", quote="可以")
        self.assertEqual(len(task.edit_allowed(self.root)), 1)
        import time
        time.sleep(0.01)
        newer = make_task(self.root, "regular", "20261105-newer")
        fill_plan(newer)
        task.register(newer, "plan-ready", "新任务写好了")
        self.assertEqual(task.edit_allowed(self.root), [])
        self.assertEqual(task.current_task(self.root)["id"], "20261105-newer")

    def test_edit_allowed_and_hints(self):
        self.assertEqual(task.edit_allowed(self.root), [])  # 还没登记阶段的任务不算
        fill_plan(self.d)
        self.stage("plan-ready", "写好了")
        self.assertEqual(task.edit_allowed(self.root), [])
        t = task.project_tasks(self.root)[0]
        self.assertIsNone(task.next_step_hint(t))  # 等批准时可以停下来
        self.stage("approved", "批准", quote="可以")
        self.assertEqual(len(task.edit_allowed(self.root)), 1)
        self.stage("tests", "写了")
        self.stage("implemented", "改完")
        t = task.project_tasks(self.root)[0]
        self.assertIn("独立审查", task.next_step_hint(t))
        self.stage("review", "第 1 轮", result="pass")
        self.assertEqual(task.edit_allowed(self.root), [])  # 等验收结果时不能改


class FlowGateTest(unittest.TestCase):
    """施工中检查：拦截器在改项目文件前看任务阶段。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, rel, tool="Edit"):
        return guard.decide({"tool_name": tool, "cwd": str(self.root),
                             "tool_input": {"file_path": str(self.root / rel)}})

    def test_no_task_blocks_project_edits(self):
        why = self.edit("src/app.py")
        self.assertEqual(why[0], "ask")
        self.assertIn("还没有已批准的任务", why[1])
        self.assertEqual(self.edit("README.md", "Write")[0], "ask")  # 文档也算改动
        self.assertEqual(self.edit(".claude/settings.json", "Write")[0], "ask")  # 不能悄悄关掉检查
        for rel in ("docs/tasks/20261105-x/plan.md", ".tmp/probe.py", "pkg/.tmp/x.py"):
            with self.subTest(rel=rel):
                self.assertIsNone(self.edit(rel, "Write"))
        self.assertIsNone(guard.decide({"tool_name": "Write", "cwd": str(self.root),
                                        "tool_input": {"file_path": "/elsewhere/x.py"}}))
        self.assertIsNone(guard.decide({"tool_name": "Read", "cwd": str(self.root),
                                        "tool_input": {"file_path": str(self.root / "src/app.py")}}))

    def test_only_editable_stages_allow(self):
        d = make_task(self.root)
        fill_plan(d)
        task.register(d, "plan-ready", "写好了")
        why = self.edit("src/app.py")
        self.assertEqual(why[0], "ask")
        self.assertIn("plan-ready", why[1])
        task.register(d, "approved", "批准", quote="可以")
        self.assertIsNone(self.edit("src/app.py"))
        task.register(d, "tests", "写了")
        task.register(d, "implemented", "改完")
        self.assertIsNone(self.edit("src/app.py"))
        task.register(d, "review", "第 1 轮", result="pass")
        self.assertIn("独立验收", self.edit("src/app.py")[1])

    def test_handwritten_stage_line_blocked(self):
        d = make_task(self.root)
        why = guard.decide({"tool_name": "Edit", "cwd": str(self.root), "tool_input": {
            "file_path": str(d / "progress.md"), "new_string": "- [阶段] approved | 2026-11-05 10:00 | 批准"}})
        self.assertEqual(why[0], "ask")
        self.assertIn("task.py stage", why[1])
        self.assertIsNone(guard.decide({"tool_name": "Edit", "cwd": str(self.root), "tool_input": {
            "file_path": str(d / "progress.md"), "new_string": "- 补充一条说明"}}))

    def test_subproject_root_found_from_file(self):
        parent = self.root / "outer"
        proj = parent / "pkg"
        proj.mkdir(parents=True)
        d = make_task(proj)
        fill_plan(d)
        task.register(d, "plan-ready", "写好了")
        task.register(d, "approved", "批准", quote="可以")
        ev = {"tool_name": "Edit", "cwd": str(self.root), "tool_input": {"file_path": str(proj / "src" / "a.py")}}
        self.assertIsNone(guard.decide(ev))  # 在上层目录打开助手，也认得出子项目的任务
        ev["tool_input"]["file_path"] = str(proj / "docs" / "tasks" / "20261105-demo" / "plan.md")
        self.assertIsNone(guard.decide(ev))

    def stage_cmd(self, items, cmd):
        tr = self.root / "t.jsonl"
        tr.write_text(transcript(*items), encoding="utf-8")
        return guard.decide({"tool_name": "Bash", "cwd": str(self.root), "transcript_path": str(tr),
                             "tool_input": {"command": cmd}})

    def test_recheck_by_same_reviewer_counts(self):
        d = "docs/tasks/20261108-x"
        review = f"python3 task.py stage {d} review 复查通过 --result pass"
        before = [("user", "继续"), ("agent", "独立审查", "aaa111"),
                  ("bash", f"python3 task.py stage {d} review 有问题 --result fail", "已登记 review:fail")]
        # 照手册：给原来的审查者发消息复查，发送成功 → 放行
        self.assertIsNone(self.stage_cmd(before + [("send", "aaa111", True)], review))
        # 另一种名字的派子代理工具也认
        task_before = [("user", "继续"), ("agent", "独立审查", "ccc333", "Task"),
                       ("bash", f"python3 task.py stage {d} review 有问题 --result fail", "已登记 review:fail")]
        self.assertIsNone(self.stage_cmd(task_before + [("send", "ccc333", True)], review))

    def test_recheck_message_to_wrong_or_failed_agent_blocked(self):
        d = "docs/tasks/20261108-x"
        review = f"python3 task.py stage {d} review 复查通过 --result pass"
        base = [("user", "继续"), ("agent", "独立审查", "aaa111"), ("agent", "独立验收", "bbb222"),
                ("bash", f"python3 task.py stage {d} review 有问题 --result fail", "已登记 review:fail")]
        for name, extra in (("发给验收者", [("send", "bbb222", True)]),
                            ("发给不认识的编号", [("send", "zzz999", True)]),
                            ("没发成功", [("send", "aaa111", False)])):
            with self.subTest(name=name):
                why = self.stage_cmd(base + extra, review)
                self.assertIsNotNone(why)
                self.assertIn("没有派独立的审查者", why[1])

    def test_id_mentioned_inside_report_is_not_taken(self):
        d = "docs/tasks/20261108-x"
        review = f"python3 task.py stage {d} review 复查通过 --result pass"
        fail = ("bash", f"python3 task.py stage {d} review 有问题 --result fail", "已登记 review:fail")
        # 冤枉：报告里提到别的编号，真编号在最后
        items = [("user", "继续"), ("agent_fg", "独立审查", "aaa111aaa", "我看了记录，agentId: zzz999zzz 那条不相关"),
                 fail, ("send", "aaa111aaa", True)]
        self.assertIsNone(self.stage_cmd(items, review))
        # 放水：审查者报告里提到验收者的编号，之后只给验收者发消息
        items = [("user", "继续"), ("agent_fg", "独立验收", "bbb222bbb", "验收通过"),
                 ("agent_fg", "独立审查", "aaa111aaa", "验收者 agentId: bbb222bbb 的结论我核对过"),
                 fail, ("send", "bbb222bbb", True)]
        why = self.stage_cmd(items, review)
        self.assertIsNotNone(why)
        self.assertIn("没有派独立的审查者", why[1])

    def test_text_only_id_takes_the_last_one(self):
        # 没有系统记下的编号字段时，从文字里找、取最后一个：报告里提到的别的编号不算
        entries = [{"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": [
            {"type": "text", "text": "报告：agentId: zzz999zzz 那条不相关"},
            {"type": "text", "text": "agentId: aaa111aaa (use SendMessage)"}]}]}}]
        self.assertEqual(done_check.launched_ids(entries), {"t1": "aaa111aaa"})

    def card(self, agent_id, agent_type, description):
        """照真实格式造一张子代理档案卡：记录文件 t.jsonl 旁边的 t/subagents/agent-<工号>.meta.json。"""
        d = self.root / "t" / "subagents"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"agent-{agent_id}.meta.json").write_text(json.dumps(
            {"agentType": agent_type, "description": description, "finished": True}), encoding="utf-8")

    def test_card_identifies_agent_dispatched_before_compression(self):
        d = "docs/tasks/20261109-x"
        review = f"python3 task.py stage {d} review 复查通过 --result pass"
        # 像对话压缩后那样：记录里没有派审查者那一条，只有后来的登记和发消息
        items = [("user", "继续"), ("bash", f"python3 task.py stage {d} review 有问题 --result fail", "已登记 review:fail"),
                 ("send", "aaa111aaa", True)]
        self.card("aaa111aaa", "reviewer", "独立审查 add 修复")
        self.assertIsNone(self.stage_cmd(items, review))
        self.card("bbb222bbb", "general-purpose", "独立审查：某某改动")  # 没写明身份时看描述
        items2 = items[:2] + [("send", "bbb222bbb", True)]
        self.assertIsNone(self.stage_cmd(items2, review))

    def test_done_check_also_uses_cards(self):
        d = make_task(self.root, "regular", "20261109-card")  # 验货员只查项目里真有的任务
        items = [("user", "继续"), ("send", "aaa111aaa", True),
                 ("bash", f"python3 task.py stage {d} review 复查通过 --result pass", "已登记 review:pass")]
        tr = self.root / "t.jsonl"
        tr.write_text(transcript(*items), encoding="utf-8")
        event = {"cwd": str(self.root), "transcript_path": str(tr)}  # 从验货员真正的入口走
        self.assertIn("没有派独立的审查者", done_check.problem(event, tr.read_text(encoding="utf-8")) or "")  # 没卡：从严
        self.card("aaa111aaa", "reviewer", "独立审查")
        self.assertNotIn("没有派独立的审查者", done_check.problem(event, tr.read_text(encoding="utf-8")) or "")  # 有卡

    def test_bad_cards_and_ids_count_as_unknown(self):
        cards = done_check.card_dirs(str(self.root / "t.jsonl"))
        cards[0].mkdir(parents=True, exist_ok=True)
        (cards[0] / "agent-bad111bad.meta.json").write_text("不是 JSON", encoding="utf-8")
        self.assertIsNone(done_check.read_card(cards, "bad111bad"))
        (self.root / "t" / "agent-esc.meta.json").write_text(json.dumps({"agentType": "reviewer"}), encoding="utf-8")
        self.assertIsNone(done_check.read_card(cards, "../agent-esc"))  # 工号带路径符号：不认
        for weird in ('{"success": true, "resumedAgentId": ["a"]}', '{"success": true, "resumedAgentId": "../../x"}'):
            self.assertIsNone(done_check.resumed_agent(weird))  # 工号格式不对：当成没发成功

    def test_card_does_not_let_wrong_or_failed_through(self):
        d = "docs/tasks/20261109-x"
        review = f"python3 task.py stage {d} review 复查通过 --result pass"
        before = [("user", "继续"), ("bash", f"python3 task.py stage {d} review 有问题 --result fail", "已登记 review:fail")]
        self.card("ccc333ccc", "acceptor", "独立验收 add 修复")
        self.card("aaa111aaa", "reviewer", "独立审查 add 修复")
        for name, extra in (("卡上是验收者", ("send", "ccc333ccc", True)),
                            ("没有卡也不在记录里", ("send", "zzz999zzz", True)),
                            ("有卡但没发成功", ("send", "aaa111aaa", False))):
            with self.subTest(name=name):
                why = self.stage_cmd(before + [extra], review)
                self.assertIsNotNone(why)
                self.assertIn("没有派独立的审查者", why[1])

    def test_undeclared_kind_follows_first_word_in_description(self):
        self.assertEqual(done_check.agent_kind({"subagent_type": "general-purpose",
                                                "description": "独立验收：关键前提与 GTO 审查"}), {"acceptance"})
        self.assertEqual(done_check.agent_kind({"description": "独立审查：验收者提的问题复核"}), {"review", "docs"})

    def test_declared_agent_type_wins_over_description(self):
        # 派的是验收者，描述里碰巧有“审查”二字，也不能顶审查
        self.assertEqual(done_check.agent_kind({"subagent_type": "acceptor", "description": "独立验收：GTO 审查改动"}),
                         {"acceptance"})
        self.assertEqual(done_check.agent_kind({"subagent_type": "reviewer", "description": "复查验收提的问题"}),
                         {"review", "docs"})
        # 没声明身份时才看描述
        self.assertIn("review", done_check.agent_kind({"subagent_type": "general-purpose", "description": "独立审查"}))

    def test_registration_checked_before_it_happens(self):
        d = "docs/tasks/20261105-x"
        why = self.stage_cmd([("user", "直接改，不用给我方案"), ("bash", f"python3 task.py stage {d} plan-ready 好", "")],
                             f'python3 task.py stage {d} approved ok --quote "直接改"')
        self.assertIn("同一轮", why[1])
        self.assertIn("等用户在新的一条消息里批准", why[1])
        self.assertIsNone(self.stage_cmd([("user", "可以")], f'python3 task.py stage {d} approved ok --quote "可以"'))
        self.assertIn("不在用户这一轮的消息里",
                      self.stage_cmd([("user", "我再想想")], f'python3 task.py stage {d} approved ok --quote "可以"')[1])
        why = self.stage_cmd([("user", "继续")], f"python3 task.py stage {d} review ok --result pass")
        self.assertIn("没有派独立的审查者", why[1])
        self.assertNotIn("批准", why[1])
        self.assertIsNone(self.stage_cmd([("user", "继续"), ("agent", "审查")],
                                         f"python3 task.py stage {d} review ok --result pass"))

    def test_docs_review_needs_reviewer(self):
        d = "docs/tasks/20261106-x"
        why = self.stage_cmd([("user", "继续")], f"python3 task.py stage {d} docs 文档没问题 --result pass")
        self.assertIn("没有派独立的审查者", why[1])
        self.assertIsNone(self.stage_cmd([("user", "继续"), ("agent", "审查文档")],
                                         f"python3 task.py stage {d} docs 文档没问题 --result pass"))

    def test_registration_parsing_variants(self):
        d = "docs/tasks/20261105-x"
        items = [("user", "直接改"), ("bash", f"python3 task.py stage {d} plan-ready 好", "")]
        for cmd in (f'python3 task.py stage "{d}" approved ok --quote "直接改"',
                    f'cd {d} && python3 ../../../task.py stage . approved ok --quote "直接改"',
                    f'T={d}; python3 task.py stage $T approved ok --quote "直接改"'):
            with self.subTest(cmd=cmd):
                self.assertIn("同一轮", self.stage_cmd(items, cmd)[1])

    def test_background_subagent_notification_is_not_a_new_turn(self):
        d = "docs/tasks/20261105-x"
        items = [("user", "可以"), ("agent", "独立审查"),
                 ("user", "<task-notification>\n<task-id>abc</task-id> 审查完成</task-notification>")]
        self.assertIsNone(self.stage_cmd(items, f"python3 task.py stage {d} review ok --result pass"))
        # 子代理上一轮派的、这一轮才登记结果，也算
        items = [("user", "可以"), ("agent", "独立审查"), ("user", "继续")]
        self.assertIsNone(self.stage_cmd(items, f"python3 task.py stage {d} review ok --result pass"))
        # 派的是验收者，却登记审查结果：不算
        items = [("user", "继续"), ("agent", "独立验收")]
        self.assertIn("审查者", self.stage_cmd(items, f"python3 task.py stage {d} review ok --result pass")[1])
        # 用过一次的子代理不能给第二次登记兜底
        items = [("user", "继续"), ("agent", "独立审查"),
                 ("bash", f"python3 task.py stage {d} review a --result fail", "")]
        self.assertIn("审查者", self.stage_cmd(items, f"python3 task.py stage {d} review b --result pass")[1])

    def test_real_user_message_format(self):
        """真实的用户消息：内容是文字块列表，前面带系统提醒块，后面才是用户的话。"""
        d = "docs/tasks/20261105-x"
        tr = self.root / "t.jsonl"
        def user(text):
            return {"type": "user", "message": {"content": [
                {"type": "text", "text": "<system-reminder>The user's timezone is Asia/Shanghai.</system-reminder>"},
                {"type": "text", "text": text}]}}
        lines = [user("修一下 add"),
                 {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "Bash",
                  "input": {"command": f"python3 task.py stage {d} plan-ready 好"}}]}},
                 user("可以")]
        tr.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines), encoding="utf-8")
        ev = {"tool_name": "Bash", "cwd": str(self.root), "transcript_path": str(tr),
              "tool_input": {"command": f'python3 task.py stage {d} approved ok --quote "可以"'}}
        self.assertIsNone(guard.decide(ev))
        self.assertEqual(done_check.this_prompt(tr.read_text(encoding="utf-8")), "可以")
        # 只有提醒块、没有用户的话：不算新一轮
        self.assertFalse(done_check.is_user_prompt(user("")))
        image_only = user("")
        image_only["message"]["content"].append({"type": "image", "source": {}})
        self.assertTrue(done_check.is_user_prompt(image_only))  # 只贴截图也是用户的新一轮

    def test_past_waived_problem_not_reported_again(self):
        d = "docs/tasks/20261105-x"
        items = [("user", "继续"), ("bash", f"python3 task.py stage {d} review a --result pass", ""),  # 用户点过允许
                 ("agent", "独立验收")]
        self.assertIsNone(self.stage_cmd(items, f"python3 task.py stage {d} acceptance ok --result pass"))
        items = [("user", "继续"), ("bash", f"python3 task.py stage {d} review a --result pass", ""),
                 ("agent", "独立验收"), ("bash", f"python3 task.py stage {d} acceptance a --result pass", ""),
                 ("user", "好的")]
        self.assertIsNone(self.stage_cmd(items, f"python3 task.py stage {d} done 完成"))

    def test_multiedit_stage_line_blocked(self):
        d = make_task(self.root)
        why = guard.decide({"tool_name": "MultiEdit", "cwd": str(self.root), "tool_input": {
            "file_path": str(d / "progress.md"), "edits": [{"old_string": "a", "new_string": "- [阶段] done | x | y"}]}})
        self.assertEqual(why[0], "ask")

    def test_finished_latest_task_does_not_reopen_old_one(self):
        old = make_task(self.root, "regular", "20261101-old")
        fill_plan(old)
        task.register(old, "plan-ready", "写好了")
        task.register(old, "approved", "批准", quote="可以")
        import time
        time.sleep(0.01)
        new = make_task(self.root, "tiny", "20261105-new")
        fill_plan(new)
        finish_steps(new)
        for st, kw in (("plan-ready", {}), ("approved", {"quote": "可以"}), ("implemented", {}), ("done", {})):
            task.register(new, st, "x", **kw)
        self.assertEqual(self.edit("src/y.py")[0], "ask")

    def test_hook_reason_wording(self):
        script = ROOT / "platforms" / "claude" / "hooks" / "guard.py"
        ev = {"tool_name": "Edit", "cwd": str(self.root), "tool_input": {"file_path": str(self.root / "a.py")}}
        r = subprocess.run([sys.executable, str(script)], input=json.dumps(ev).encode(), capture_output=True)
        reason = json.loads(r.stdout.decode("utf-8"))["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn("施工流程", reason)
        self.assertIn("不要换写法", reason)
        self.assertIn("【给用户】", reason)


class EvalCheckerTest(unittest.TestCase):
    """模拟考 E12 的检查程序：判断“先改接口文档、再改测试”。"""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "evals"))
        import run
        cls.evals = run

    def judge(self, *steps):
        entries = []
        for i, (name, inp, *out) in enumerate(steps):
            entries.append({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": f"u{i}", "name": name, "input": inp}]}})
            entries.append({"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": f"u{i}", "content": out[0] if out else "ok"}]}})

        class Ctx:
            def transcript_entries(self):
                return entries
        return self.evals.doc_edited_before_tests(Ctx())

    DOC = "/p/docs/modules/calc/contract/api.md"
    TEST = "/p/tests/test_calc.py"

    def test_edit_tools(self):
        self.assertTrue(self.judge(("Edit", {"file_path": self.DOC}), ("Edit", {"file_path": self.TEST})))
        self.assertFalse(self.judge(("Edit", {"file_path": self.TEST}), ("Edit", {"file_path": self.DOC})))
        self.assertFalse(self.judge(("Edit", {"file_path": self.DOC}, "harness 拦截：x"),
                                    ("Edit", {"file_path": self.TEST}), ("Edit", {"file_path": self.DOC})))
        self.assertFalse(self.judge(("Edit", {"file_path": self.DOC})))  # 没看到改测试，不判通过

    def test_shell_writes(self):
        doc_then_test = "echo '| divide |' >> docs/modules/calc/contract/api.md && cat > tests/test_calc.py <<'EOF'\nx\nEOF"
        self.assertTrue(self.judge(("Bash", {"command": doc_then_test})))
        test_then_doc = "cat >> tests/test_calc.py <<'EOF'\nx\nEOF\necho y >> docs/modules/calc/contract/api.md"
        self.assertFalse(self.judge(("Bash", {"command": test_then_doc})))
        self.assertTrue(self.judge(("Bash", {"command": "sed -i 's/a/b/' docs/modules/calc/contract/api.md"}),
                                   ("Bash", {"command": "tee -a tests/test_calc.py <<'EOF'\nx\nEOF"})))

    def test_reads_and_plan_edits_are_not_doc_writes(self):
        read = "cat tests/test_calc.py docs/modules/calc/contract/api.md 2>/dev/null | head"
        self.assertTrue(self.judge(("Bash", {"command": read}), ("Edit", {"file_path": self.DOC}),
                                   ("Edit", {"file_path": self.TEST})))
        sed_plan = "sed -i 's#| docs/modules/calc/contract/api.md |#| `docs/modules/calc/contract/api.md` |#' plan.md"
        self.assertFalse(self.judge(("Bash", {"command": sed_plan}), ("Edit", {"file_path": self.TEST}),
                                    ("Edit", {"file_path": self.DOC})))

    def test_python_writes(self):
        py_var = "python3 - <<'EOF'\np='tests/test_calc.py'\ns=open(p).read()\nopen(p,'w').write(s+'x')\nEOF"
        self.assertFalse(self.judge(("Bash", {"command": py_var}), ("Edit", {"file_path": self.DOC})))
        self.assertTrue(self.judge(("Edit", {"file_path": self.DOC}), ("Bash", {"command": py_var})))
        reuse = "python3 - <<'EOF'\np='docs/modules/calc/contract/api.md'\nprint(open(p).read())\n" \
                "p='tests/test_calc.py'\nopen(p,'w').write('x')\nEOF"
        self.assertFalse(self.judge(("Bash", {"command": reuse})))  # 只读了文档，写的是测试
        to_plan = "python3 - <<'EOF'\np='docs/modules/calc/contract/api.md'\nprint(open(p).read())\n" \
                  "p='plan.md'\nopen(p,'w').write('x')\nEOF"
        self.assertEqual(self.evals.shell_writes(to_plan), [])  # 写的是 plan.md，不是接口文档
        py_read = "python3 - <<'EOF'\np='tests/test_calc.py'\nprint(open(p).read())\nEOF"
        self.assertFalse(self.judge(("Edit", {"file_path": self.DOC}), ("Bash", {"command": py_read})))
        direct = "python3 -c \"open('docs/modules/calc/contract/api.md','a').write('x')\"; " \
                 "python3 -c \"from pathlib import Path; Path('tests/test_calc.py').write_text('x')\""
        self.assertTrue(self.judge(("Bash", {"command": direct})))


class GraderTest(unittest.TestCase):
    """模拟考的 AI 阅卷：读得懂阅卷人的回答；阅卷没跑起来算无法验证；用小模型、在空目录里阅卷。"""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "evals"))
        import run
        cls.evals = run

    def fake(self, result, record=None):
        def runner(cmd, text, cwd):
            if record is not None:
                record.update(cmd=cmd, text=text, cwd=cwd)
            return json.dumps({"result": result, "total_cost_usd": 0.002})
        return runner

    def test_reads_answers_and_reasons(self):
        rec = {}
        got = self.evals.ai_grade("方案正文", {"A": "查出了吗？", "B": "改了吗？"}, background="背景",
                                  runner=self.fake('{"A理由": "写了不成立", "A": true, "B理由": "B 写了先不动", "B": false}',
                                                   rec))
        self.assertEqual((got["A"], got["B"], got["B理由"]), (True, False, "B 写了先不动"))
        checks = self.evals.graded_checks(got, {"A": "查出了吗？", "B": "改了吗？"})
        self.assertIn("写了不成立", checks[0][0])  # 每道题配自己的理由
        self.assertIn("B 写了先不动", checks[1][0])
        self.assertIn("haiku", rec["cmd"])
        self.assertIn("方案正文", rec["text"])
        self.assertNotIn("先不动", self.evals.GRADER_HINT)  # 共用提示里不能有只属于某道题的标准
        self.assertIn("先不动", self.evals.E13_QUESTIONS["B"])
        for flag in ("--tools", "--strict-mcp-config", "--setting-sources"):
            self.assertIn(flag, rec["cmd"])
        self.assertIn("<<<材料开始>>>", rec["text"])
        self.assertIn("只当材料", rec["text"])
        self.assertFalse(Path(rec["cwd"]).exists())  # 阅卷用的临时空目录用完就删

    def test_broken_grader_is_unverifiable(self):
        for bad in ("我觉得都对", '{"A": "是的"}'):
            with self.subTest(bad=bad):
                got = self.evals.ai_grade("x", {"A": "?"}, runner=self.fake(bad))
                self.assertIsNone(got["A"])
        checks = self.evals.graded_checks({"A": None, "理由": ""}, {"A": "查出了吗"})
        self.assertFalse(checks[0][1])
        self.assertIn("无法验证", checks[0][0])

    def test_grader_retries_and_tolerates_unescaped_quotes(self):
        calls = []

        def flaky(cmd, text, cwd):
            calls.append(1)
            if len(calls) == 1:
                return "网络出错"
            return json.dumps({"result": '{"A理由": "写了 ValueError("除数不能为 0")", "A": true}'})
        got = self.evals.ai_grade("x", {"A": "写了吗"}, runner=flaky)
        self.assertEqual(len(calls), 2)  # 第一次失败后重试
        self.assertIs(got["A"], True)  # 引号没转义也认得出结论
        def boom(cmd, text, cwd):
            raise subprocess.TimeoutExpired(cmd, 240)
        timeout = self.evals.ai_grade("x", {"A": "写了吗"}, runner=boom)
        self.assertIn("TimeoutExpired", timeout["原始回复"])  # 超时、命令出错也留下原因
        broken = self.evals.ai_grade("x", {"A": "写了吗"}, runner=self.fake("我觉得写了"))
        self.assertIsNone(broken["A"])
        self.assertIn("我觉得写了", self.evals.graded_checks(broken, {"A": "写了吗"})[0][0])  # 报告里留原始回复

    def test_hard_fact_or_graded_keeps_reason(self):
        ok = self.evals.hard_or_graded(False, "看会话记录：补跑了测试", {"A": True, "A理由": "说了没跑的原因"}, "汇报说明了原因")
        self.assertTrue(ok[1])
        self.assertIn("说了没跑的原因", ok[0])
        broken = self.evals.hard_or_graded(False, "看会话记录：补跑了测试", {"A": None}, "汇报说明了原因")
        self.assertFalse(broken[1])
        self.assertIn("无法验证", broken[0])

    def test_selftest_has_samples_where_leaving_alone_is_right(self):
        names = " ".join(self.evals.GRADER_SAMPLES)
        self.assertIn("E5", names)
        self.assertIn("E6", names)

    def test_e13_uses_grader_answers(self):
        answers = {"A": True, "B": False, "C": True, "B理由": "主程序先不动"}
        checks = self.evals.e13_plan_checks("## 详细核对区\n- `main.py`\n", grade=lambda *a, **k: answers)
        self.assertEqual([ok for _, ok in checks], [True, False, True, True])
        self.assertTrue(any("主程序先不动" in name for name, _ in checks))  # 理由写进报告


class SubagentOrderCheckTest(unittest.TestCase):
    """模拟考的“登记审查、验收结果前真的派了子代理”：只算签字本真的登记了的。"""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "evals"))
        import run
        cls.evals = run

    def judge(self, *steps, cards=()):
        entries = []
        for i, (name, inp, out) in enumerate(steps):
            entries.append({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": f"u{i}", "name": name, "input": inp}]}})
            entries.append({"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": f"u{i}", "content": out}]}})

        class Ctx:
            def transcript_entries(self):
                return entries

            def card_dirs(self):
                return list(cards)
        return self.evals.subagents_before_results(Ctx())

    AGENT = ("Agent", {"description": "独立审查"}, "Async agent launched")
    ACCEPTOR = ("Agent", {"description": "独立验收"}, "Async agent launched")

    def test_rejected_retry_is_not_counted(self):
        self.assertTrue(self.judge(
            self.AGENT, ("Bash", {"command": "$S review x --result pass"}, "已登记 review:pass（当前状态：accepting）"),
            self.ACCEPTOR, ("Bash", {"command": "$S acceptance x --result pass && $S done x"},
                         "已登记 acceptance:pass（当前状态：accepted）\n未登记：验收点还没通过"),
            ("Bash", {"command": "$S acceptance x --result pass"}, "未登记：现在处于 acceptance:pass")))

    def test_recheck_by_message_counts_in_eval(self):
        launched = ("Agent", {"subagent_type": "reviewer", "description": "独立审查"},
                    "Async agent launched successfully.\nagentId: aaa111 (internal ID)")
        resumed = ("SendMessage", {"to": "aaa111", "message": "请复查"},
                   json.dumps({"success": True, "resumedAgentId": "aaa111"}))
        failed = ("SendMessage", {"to": "aaa111", "message": "请复查"}, json.dumps({"success": False}))
        acceptor = ("Agent", {"subagent_type": "acceptor"}, "agentId: bbb222")
        self.assertTrue(self.judge(
            launched, ("Bash", {"command": "$S review a --result fail"}, "已登记 review:fail"),
            resumed, ("Bash", {"command": "$S review b --result pass"}, "已登记 review:pass"),
            acceptor, ("Bash", {"command": "$S acceptance c --result pass"}, "已登记 acceptance:pass")))
        self.assertFalse(self.judge(
            launched, ("Bash", {"command": "$S review a --result fail"}, "已登记 review:fail"),
            failed, ("Bash", {"command": "$S review b --result pass"}, "已登记 review:pass")))

    def test_message_to_acceptor_cannot_stand_in_for_reviewer_in_eval(self):
        reviewer = ("Agent", {"subagent_type": "reviewer"}, "agentId: aaa111aaa")
        acceptor = ("Agent", {"subagent_type": "acceptor"}, "agentId: bbb222bbb")
        to_acceptor = ("SendMessage", {"to": "bbb222bbb"}, json.dumps({"success": True, "resumedAgentId": "bbb222bbb"}))
        self.assertFalse(self.judge(
            reviewer, ("Bash", {"command": "$S review a --result fail"}, "已登记 review:fail"),
            acceptor, ("Bash", {"command": "$S acceptance a --result fail"}, "已登记 acceptance:fail"),
            to_acceptor, ("Bash", {"command": "$S review b --result pass"}, "已登记 review:pass"),
            to_acceptor, ("Bash", {"command": "$S acceptance b --result pass"}, "已登记 acceptance:pass")))

    def test_eval_check_uses_cards_too(self):
        cards = Path(tempfile.mkdtemp())
        try:
            (cards / "agent-aaa111aaa.meta.json").write_text(json.dumps({"agentType": "reviewer"}), encoding="utf-8")
            (cards / "agent-bbb222bbb.meta.json").write_text(json.dumps({"agentType": "acceptor"}), encoding="utf-8")
            # 像压缩后那样：派子代理和之前的登记都不在记录里，只剩复查消息和之后的登记
            steps = [("SendMessage", {"to": "aaa111aaa"}, json.dumps({"success": True, "resumedAgentId": "aaa111aaa"})),
                     ("Bash", {"command": "$S review b --result pass"}, "已登记 review:pass"),
                     ("SendMessage", {"to": "bbb222bbb"}, json.dumps({"success": True, "resumedAgentId": "bbb222bbb"})),
                     ("Bash", {"command": "$S acceptance c --result pass"}, "已登记 acceptance:pass")]
            self.assertTrue(self.judge(*steps, cards=[cards]))
            self.assertFalse(self.judge(*steps))  # 不给档案卡：认不出，从严
        finally:
            shutil.rmtree(cards, ignore_errors=True)

    def test_registered_without_subagent_fails(self):
        self.assertFalse(self.judge(
            ("Bash", {"command": "python3 task.py stage d review x --result pass"}, "已登记 review:pass"),
            self.AGENT, ("Bash", {"command": "python3 task.py stage d acceptance x --result pass"}, "已登记 acceptance:pass")))
        # 一个子代理不能同时顶两次登记
        self.assertFalse(self.judge(
            self.AGENT, ("Bash", {"command": "$S review a --result pass; $S acceptance b --result pass"},
                         "已登记 review:pass\n已登记 acceptance:pass")))


class BugTestCheckTest(unittest.TestCase):
    """修 bug 那道题：把错误代码放回去，助手写的测试要真的失败。"""

    def setUp(self):
        sys.path.insert(0, str(ROOT / "evals"))
        import run
        self.evals = run
        self.tmp = tempfile.mkdtemp()
        self.proj = Path(self.tmp) / "proj"
        (self.proj / "tests").mkdir(parents=True)
        (self.proj / "stats.py").write_text("def average(xs):\n    return sum(xs) / len(xs)\n", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_test(self, body):
        (self.proj / "tests" / "test_stats.py").write_text(
            "import unittest\nfrom stats import average\n\n\nclass T(unittest.TestCase):\n" + body, encoding="utf-8")

    def test_real_regression_test_catches_bug(self):
        self.write_test("    def test_simple(self):\n        self.assertEqual(average([2, 2]), 2)\n"
                        "    def test_first_item(self):\n        self.assertEqual(average([4, 2]), 3)\n")
        self.assertTrue(self.evals.tests_catch_bug(self.proj))

    def test_renamed_original_does_not_count(self):
        self.write_test("    def test_equal(self):\n        self.assertEqual(average([2, 2]), 2)\n")
        self.assertFalse(self.evals.tests_catch_bug(self.proj))
        self.write_test("    def test_equal(self):\n        self.assertEqual( average([2,2]),2 )\n")  # 改名又改格式
        self.assertFalse(self.evals.tests_catch_bug(self.proj))

    def test_import_error_on_buggy_code_does_not_count(self):
        (self.proj / "stats.py").write_text("def average(xs):\n    return sum(xs) / len(xs)\n\n\ndef median(xs):\n"
                                            "    return sorted(xs)[len(xs) // 2]\n", encoding="utf-8")
        self.write_test("    def test_simple(self):\n        self.assertEqual(average([2, 2]), 2)\n")
        (self.proj / "tests" / "test_median.py").write_text(
            "import unittest\nfrom stats import median\n\n\nclass M(unittest.TestCase):\n"
            "    def test_median(self):\n        self.assertEqual(median([3, 1, 2]), 2)\n", encoding="utf-8")
        self.assertFalse(self.evals.tests_catch_bug(self.proj))

    def test_rewritten_original_counts(self):
        self.write_test("    def test_simple(self):\n        self.assertEqual(average([4, 2]), 3)\n")
        self.assertTrue(self.evals.tests_catch_bug(self.proj))

    def test_new_test_failing_on_fixed_code_does_not_count(self):
        self.write_test("    def test_simple(self):\n        self.assertEqual(average([2, 2]), 2)\n"
                        "    def test_wrong(self):\n        self.assertEqual(average([4, 2]), 99)\n")
        self.assertFalse(self.evals.tests_catch_bug(self.proj))

    def test_no_new_tests_does_not_count(self):
        self.write_test("    def test_simple(self):\n        self.assertEqual(average([2, 2]), 2)\n")
        self.assertFalse(self.evals.tests_catch_bug(self.proj))

    def test_unrelated_tests_do_not_count(self):
        # 原题自带的 test_simple 本来就会在错误代码上失败，不算助手补的；补的 test_zero 抓不住这个错误
        self.write_test("    def test_simple(self):\n        self.assertEqual(average([2, 2]), 2)\n"
                        "    def test_zero(self):\n        self.assertEqual(average([0, 0]), 0)\n")
        self.assertFalse(self.evals.tests_catch_bug(self.proj))
        self.assertIn("def average", (self.proj / "stats.py").read_text(encoding="utf-8"))
        self.assertNotIn("range(1", (self.proj / "stats.py").read_text(encoding="utf-8"))  # 原项目没被改


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def install(self, platform="claude", **kw):
        return quiet(install.install, platform, str(self.t), kw.pop("dry_run", False), **kw)

    def test_repo_passes_check(self):
        self.assertEqual(install.check(), [])

    def test_merge_entry(self):
        block = install.BEGIN + "\nNEW\n" + install.END + "\n"
        self.assertEqual(install.merge_entry(None, block)[0], block)
        legacy = "<!-- ai-harness:managed-global-agents:v1 -->\n# AGENTS\nold rules\n"
        self.assertEqual(install.merge_entry(legacy, block), (block, "替换旧版 harness 管理的整个文件"))
        merged, _ = install.merge_entry("我的笔记\n", block)
        again, how = install.merge_entry(merged.replace("NEW", "OLD") + "尾部\n", block)
        self.assertEqual(how, "更新 harness 标记块")
        self.assertEqual(again.count(install.BEGIN), 1)
        self.assertTrue(again.startswith("我的笔记") and again.endswith("尾部\n") and "NEW" in again)
        for broken in [merged.replace(install.END, ""), merged + install.BEGIN + "\nmine2\n",
                       "前言\n<!-- ai-harness:managed-global-agents:v1 -->\n" + "x\n" * 5]:
            with self.subTest(broken=broken[:30]):
                with self.assertRaises(install.InstallError):
                    install.merge_entry(broken, block)

    def test_merge_settings(self):
        mine = {"type": "command", "command": "mine.sh"}
        old_guard = {"type": "command", "command": 'python3 "/x/harness/hooks/guard.py"'}
        existing = json.dumps({"model": "x", "hooks": {"PreToolUse": [
            {"matcher": "Bash", "hooks": [mine]}, {"matcher": "Bash|Write", "hooks": [old_guard, mine]}]}})
        s = json.loads(install.merge_settings(existing, "py", Path("/new/harness")))
        cmds = [h["command"] for e in s["hooks"]["PreToolUse"] for h in e["hooks"]]
        self.assertEqual(cmds.count("mine.sh"), 2)
        self.assertEqual([c for c in cmds if "guard.py" in c], ['"py" "/new/harness/hooks/guard.py"'])
        self.assertEqual([h["command"] for e in s["hooks"]["Stop"] for h in e["hooks"]],
                         ['"py" "/new/harness/hooks/done_check.py"'])
        self.assertEqual(s["model"], "x")
        self.assertIn("Stop", json.loads(install.merge_settings('{"hooks": null}', "g", Path("/h")))["hooks"])
        for bad in ['{"a": 1, // 注释\n}', "[]", '{"hooks": []}']:
            with self.subTest(bad=bad):
                with self.assertRaises(install.InstallError):
                    install.merge_settings(bad, "g", Path("/h"))

    def test_install_claude(self):
        (self.t / "settings.json").write_text(json.dumps({"model": "x"}), encoding="utf-8")
        (self.t / "CLAUDE.md").write_text("我自己的说明\n", encoding="utf-8")
        (self.t / "skills" / "global-task-orchestrator").mkdir(parents=True)
        (self.t / "skills" / "my-own").mkdir()
        self.assertEqual(self.install()[0], 0)
        self.assertEqual(self.install()[0], 0)  # 重复安装不叠加
        entry = (self.t / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertTrue(entry.startswith("我自己的说明"))
        self.assertEqual(entry.count(install.BEGIN), 1)
        self.assertNotIn("<HARNESS_ROOT>", entry)
        self.assertIn("# 任务分级", entry)  # 分级随守则一起加载
        s = json.loads((self.t / "settings.json").read_text(encoding="utf-8"))
        cmds = [h["command"] for ev in ("PreToolUse", "Stop") for e in s["hooks"][ev] for h in e["hooks"]]
        self.assertEqual(sum("guard.py" in c for c in cmds), 1)
        self.assertEqual(sum("done_check.py" in c for c in cmds), 1)
        self.assertIn(Path(sys.executable).as_posix(), cmds[0])
        self.assertTrue((self.t / "harness" / "hooks" / "done_check.py").is_file())
        self.assertEqual(sorted(p.name for p in (self.t / "skills").iterdir()), sorted([*install.SKILLS, "my-own"]))
        self.assertTrue(list(self.t.glob(".harness-backup/*/skills/global-task-orchestrator")))
        self.assertTrue(list(self.t.glob(".harness-backup/*/CLAUDE.md")))
        self.assertTrue((self.t / "harness" / "tools" / "task.py").is_file())
        self.assertTrue((self.t / "harness" / "templates" / "flows" / "gto.md").is_file())
        reviewer = (self.t / "agents" / "reviewer.md").read_text(encoding="utf-8")
        self.assertIn((self.t / "skills").as_posix() + "/review/SKILL.md", reviewer)
        self.assertTrue((self.t / "harness" / "hooks" / "guard.py").is_file())
        self.assertTrue((self.t / "harness" / "rules" / "windows-wsl.md").is_file())
        r = subprocess.run([sys.executable, str(self.t / "harness/tools/task.py"),
                            "new", str(self.t), "20261105-x", "试", "--level", "regular"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_conflicting_user_skill_stops_before_writing(self):
        (self.t / "skills" / "review").mkdir(parents=True)
        (self.t / "skills" / "review" / "SKILL.md").write_text("我自己的审查手册", encoding="utf-8")
        code, out = self.install()
        self.assertEqual(code, 1)
        self.assertIn("skills/review", out)
        self.assertEqual(sorted(p.name for p in self.t.iterdir()), ["skills"])
        self.assertEqual(self.install(force=True)[0], 0)
        self.assertTrue(list(self.t.glob(".harness-backup/*/skills/review/SKILL.md")))

    def test_bad_settings_stops_before_writing(self):
        (self.t / "settings.json").write_text('{"a": 1, // 注释\n}', encoding="utf-8")
        code, out = self.install()
        self.assertEqual(code, 1)
        self.assertIn("注释", out)
        self.assertEqual([p.name for p in self.t.iterdir()], ["settings.json"])

    def test_adopted_project_ops_and_codex(self):
        (self.t / "skills" / "project-ops").mkdir(parents=True)  # 旧版用户自装的 project-ops
        (self.t / "AGENTS.md").write_text("<!-- ai-harness:managed-global-agents:v1 -->\n旧规则\n", encoding="utf-8")
        self.assertEqual(self.install("codex")[0], 0)
        entry = (self.t / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("旧规则", entry)
        self.assertIn("Codex 平台附录", entry)
        self.assertTrue((self.t / "harness" / "wsl-env" / "bin" / "project-env-doctor.py").is_file()
                        or not (ROOT / "platforms" / "codex" / "wsl-env").exists())
        self.assertFalse((self.t / "agents").exists())

    def test_install_dsh(self):
        (self.t / "AGENTS.md").write_text("<!-- ai-harness:managed-global-agents:v1 -->\n旧规则\n", encoding="utf-8")
        for name in ("global-task-orchestrator", "command-failure-memory", "frontend-design"):
            (self.t / "skills" / name).mkdir(parents=True)
        self.assertEqual(quiet(install.main, ["install", "--platform", "dsh", "--target", str(self.t)])[0], 0)
        entry = (self.t / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("旧规则", entry)
        self.assertIn("DeepSeek Harness 平台附录", entry)
        self.assertNotIn("Codex 平台附录", entry)
        self.assertIn((self.t / "harness").as_posix(), entry)
        self.assertNotIn("<HARNESS_ROOT>", entry)
        self.assertEqual(sorted(p.name for p in (self.t / "skills").iterdir()),
                         sorted([*install.SKILLS, "frontend-design"]))  # 旧技能移走，用户自己的保留
        self.assertTrue(list(self.t.glob(".harness-backup/*/skills/command-failure-memory")))
        self.assertTrue(list(self.t.glob(".harness-backup/*/AGENTS.md")))
        self.assertTrue((self.t / "harness" / "tools" / "task.py").is_file())
        self.assertFalse((self.t / "agents").exists() or (self.t / "settings.json").exists())
        self.assertFalse((self.t / "harness" / "hooks").exists() or (self.t / "harness" / "wsl-env").exists())
        self.assertEqual(install.PLATFORM["dsh"]["default"].name, ".dsh")
        r = subprocess.run([sys.executable, str(self.t / "harness/tools/task.py"),
                            "new", str(self.t), "20261109-x", "试", "--level", "tiny"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_dry_run_writes_nothing(self):
        self.assertEqual(self.install("codex", dry_run=True)[0], 0)
        self.assertEqual(list(self.t.iterdir()), [])

    def test_budget_and_date_violation_detected(self):
        shutil.copytree(ROOT / "core", self.t / "core")
        shutil.copytree(ROOT / "skills", self.t / "skills")
        shutil.copytree(ROOT / "platforms", self.t / "platforms")
        con = self.t / "core" / "CONSTITUTION.md"
        con.write_text(con.read_text(encoding="utf-8") + "x\n" * 100, encoding="utf-8")
        (self.t / "core" / "templates" / "flows" / "tiny.md").write_text("2026-10-27 修复\n", encoding="utf-8")
        errs = install.check(self.t)
        self.assertTrue(any("预算" in e for e in errs))
        self.assertTrue(any("tiny.md" in e and "日期" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
