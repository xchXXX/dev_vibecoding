# Tasks

## 1. Workflow guidance and black-box evidence

- [x] 1.1 Update the always-loaded constitution, add one detailed problem-analysis rule, and reference it from bug-fix/review guidance and plan-writing instructions; define the five analysis steps once.
- [x] 1.2 Update the global task rules, plan and progress templates, review/GTO guidance, and platform appendices to make affected tests the default, distinguish review from acceptance, bind dispatch to planned roles, and keep dependencies separate from batch review gates.
- [x] 1.3 Update the DSH black-box guide to require live interactive acceptance rather than script-driven conversations, and add an anonymous multi-cause diagnosis fixture, ordinary prompt, and independent judging guidance. Keep the prompt free of the analysis method, answers, and acceptance rules; the actual live sessions are run once under task 4.2.
- [x] 1.4 Update the AI black-box guidance and evaluation coverage so the acceptor interacts with the target Agent's normal entry point, DSH applies only when testing this harness, and stalled in-scope behavior returns to the original implementer for a same-task repair and clean-session retest. Document this change's extra Codex test and its temporary project-level installation, then verify the changed evaluation selection with `python3 evals/run.py --changed --dry-run`.

## 2. Dependency-aware steps and dispatch

- [x] 2.1 Add failing unit tests for step prerequisite validation, ready-step listing, blocked-step rejection, completion, and approved-role dispatch; run the focused tests with `python3 -m unittest -k step_dependency tests.test_harness` and verify they fail on the intended assertions.
- [x] 2.2 Implement the planned-step dependency and dispatch checks in `task.py`; verify with `python3 -m unittest -k step_dependency tests.test_harness` and inspect the ready-step output for a serial and a parallel plan.

## 3. Shared test-run evidence

- [x] 3.1 Add failing unit tests for concurrent equivalent-run claims, reuse of completed evidence, and invalidation only when recorded relevant inputs change; run the focused tests with `python3 -m unittest -k test_run_evidence tests.test_harness`.
- [x] 3.2 Implement task-scoped test claims, run records, result reuse, and explicit abandoned-run recovery; verify with `python3 -m unittest -k test_run_evidence tests.test_harness` and inspect recorded command, inputs, owner, and outcome.

## 4. Integrated verification

- [x] 4.1 Run `python3 install.py check`, the repository-required full suite `python3 -m unittest discover -s tests`, and `python3 evals/run.py --changed --dry-run`; record commands, output, and workspace version. The user waived execution of this task's Claude CLI simulation exams, so record the selected E1–E13 as not run by user decision, not as passed; this one-time waiver does not change future repository gates.
- [x] 4.2 Before black-box testing, install and fingerprint-check the current DSH harness and a Codex project-level harness under `.tmp/`; then open one fresh interactive session per platform on equivalent anonymous project copies with the same ordinary prompt. Record both prompts, session IDs, model/settings, visible traces, tool activity, available context evidence, artifacts, and acceptor findings. After both sessions pass, perform and fingerprint-check the repository-required DSH, Codex, and Claude installations.

## Workflow follow-up

- After independent review and acceptance pass, sync and archive the OpenSpec change, then verify the archived status.
