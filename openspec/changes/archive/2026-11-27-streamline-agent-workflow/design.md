# Design

## Context

The current process record has ordered task-wide stages and a free-text step table. It checks the broad order of `tests`, `implemented`, `review`, and `acceptance`, but it does not determine whether a particular planned step is ready to start. The test rules require a full suite at the end and invalidate every earlier result after any code change. The review handbook requires a failing test, yet tasks can still route a newly found issue through another test-writing agent. The generic AI test requirement also sends every AI behavior check to DSH, while the DSH runner is a one-prompt headless command.

The local task tool and task records are already installed with the harness. Codex and DSH do not have a reliable hook for blocking arbitrary shell commands or subagent creation, so the shared workflow can validate and record its normal entry points while documenting where platform enforcement ends.

## Goals / Non-Goals

**Goals:**

- Let the plan describe step dependencies and let `task.py` show and validate which step may start.
- Assign each test run one owner and reuse its result while the test command and relevant inputs remain unchanged.
- Make affected tests the default and keep full-suite runs for explicit project policy or an impact area that cannot be bounded.
- Keep one independent code review and one independent acceptance for regular tasks, with separate responsibilities and shared evidence.
- Have the issue discoverer provide the failing test or replayable Agent interaction and return repairs to the original implementation role.
- Use interactive black-box testing against the target project's own Agent. Use a fresh DSH session only to black-box the harness itself.
- Let the acceptance agent diagnose stalled long traces, request an in-scope repair within the same task, and retest in a fresh session.
- Make explanations of failures start with evidence-backed root causes, separate independent causes through counterfactual checks, and link each cause to a reproduction and repair-verification scenario.

**Non-Goals:**

- Add instrumentation to every application that installs the harness.
- Make DSH or Codex block every direct shell command or host-level subagent call.
- Require access to private internal reasoning that the target model or product does not expose.
- Cache test outputs or treat an old result as valid when the command or recorded relevant inputs changed.
- Remove the repository-specific full test requirement in this harness repository's `AGENTS.md`.

## Decisions

### Planned steps form a dependency graph

Extend the existing plan table with stable step IDs and explicit prerequisite IDs. `task.py` validates unique IDs, existing prerequisites, and acyclic dependencies. A readiness command lists eligible steps. Starting a blocked step fails with the unfinished prerequisites; completion records its deliverable and evidence. Work steps do not become formal batches automatically. A plan may add a review gate at a dependency boundary only when it explains a concrete rework risk. The final regular-task review and acceptance stay at the end.

This keeps one source of truth for both human task planning and program checks. Inferring dependencies from prose would make the checker unreliable. A separate workflow file would repeat steps already in `plan.md`.

### Test runs use a scoped shared ledger

Add test-run records keyed by the exact command, test scope, relevant source/test/configuration inputs, and their fingerprints. A task command atomically claims an equivalent run before it starts. A second request sees the current owner or a completed result and reuses it. The runner records command output, exit status, inputs, code version, and owner. Only a change to an input recorded for that test invalidates it. The full-suite scope fingerprints the whole project. A fresh AI black-box attempt always uses a new session and never reuses a prior session as the result of a repair.

The ledger records evidence rather than introducing a general build cache. If a run stops partway, the task can mark its claim abandoned with a reason before another owner retries. A full suite is launched once only when the project explicitly requires it or the plan records why targeted coverage cannot bound the impact. This harness repository keeps its own explicit full-suite rule.

### Dispatch validates the approved role and identity

Before assigning a step, Lead records the planned role, actual agent identity, label, and step in the task record. `task.py` checks that the role owns the step and that a role already bound to an agent continues with that identity. Replacing an unavailable agent requires an explicit handoff reason. The command cannot intercept a host API that creates an unregistered agent, especially on Codex and DSH, so review checks the dispatch record against the actual host activity where available.

### Code review and acceptance have separate evidence

The reviewer examines the diff, contracts, affected callers, edge cases, and test coverage. It can use acceptance criteria to understand intended behavior without generating a second line-by-line AC result. The acceptor exercises the real user entry point and records the actual outcome. Both reuse valid test evidence.

The reviewer or acceptor who finds a defect supplies its failure test or replayable interaction. Lead sends it to the original implementation role. A separate test-writing agent is not introduced for an issue already understood by its discoverer. The original discoverer performs the focused recheck after repair.

### Problem explanations use five-step root-cause analysis

When explaining a behavior mismatch or discovered defect, compare the expected and actual outcomes, then trace the request through known facts, user confirmation, tool actions, and final artifacts to find the first divergence. Explain why it happened, including where the correct fact should come from, who owns the decision, and why the program accepted or lost it. Abstract one level to the mechanism or layer that needs a change. Test independence by assuming one cause is fixed: any failure that remains is a separate cause. Start the answer with confirmed causes and evidence; attach a reproduction and repair-verification scenario to each cause. Mark unsupported causal claims as unverified.

The always-loaded constitution and task-flow page are already at their combined 170-line limit. Keep the communication rule short by extending an existing line with a pointer to `rules/problem-analysis.md`; put the full method in that on-demand rule and have bug-fix/review guidance reference it rather than copy it.

### Black-box ownership follows the target Agent

For a harness change, the repository requires a new DSH session after installing and fingerprint-checking the current harness. This change adds a second, fresh Codex session at the user's request. The two sessions use separate copies of the same anonymous fixture and the same ordinary prompt. Codex receives a project-level harness installation under `.tmp/` so the real `~/.codex` is not changed. Codex can also load user-level instructions before project instructions, so the acceptor records that context and any conflict; if the test cannot confirm the current project-level harness was loaded, it is reported as unverifiable. For another project, the acceptor starts an interactive session through that project's normal product entry point. Fixture preparation may use a helper, but no script sends prompts or drives either conversation.

Where the product exposes them, the acceptor checks turn-by-turn messages, tool names and arguments, tool results, context source/version or retrieval records, state changes, and generated artifacts. Visible reasoning summaries can help diagnose a decision. Acceptance uses observable context and behavior as evidence and records when the product does not expose a requested trace. The code reviewer does not run or judge the black-box test.

The acceptor applies the five-step root-cause method when interpreting and reporting a black-box finding. It does not give that method or the expected verdict to the tested Agent; the tested Agent receives only an ordinary user request, preserving the no-hint test.

When a long conversation stalls, the acceptor decides whether the trace points to an environment issue or a behavior defect, records the evidence, and routes in-scope defects to the existing implementation role in the current task. After the repair, the acceptor starts a clean session on the platform where the issue was found. For a finding that may cross platform boundaries, use a clean session on both DSH and Codex. It does not coach the tested Agent or count waiting for it as progress.

## Risks / Trade-offs

- **A plan can list incomplete test inputs** → Test records include the declared input paths and environment/configuration inputs. Review checks the declared scope against the affected code and direct callers. When impact remains unclear, use the broader test scope and record why.
- **An owner can abandon a claimed run** → Keep the claim visible with owner and state. Allow a documented abandon/retry path instead of silently creating a duplicate.
- **A platform can bypass task commands** → Treat the ledger, readiness output, and dispatch records as the required normal path. Audits can detect departures, but Codex and DSH cannot universally intercept arbitrary shell and subagent tools.
- **Projects expose different levels of Agent tracing** → Use each project's available product trace. Record unavailable context or reasoning events as unverified instead of claiming inspection.
- **Model reasoning is not exposed consistently** → Use a product-provided reasoning summary only as diagnostic evidence; verify decisions through context references, tool activity, state changes, and outputs.
- **Rules and installation files contain existing uncommitted work** → Layer implementation onto the current workspace and preserve unrelated edits. Review the baseline before editing each shared file.

## Migration Plan

1. Update the behavior specifications, global rules, the single-source problem-analysis rule, bug-fix/review guidance, plan and progress templates, and platform appendices.
2. Extend `task.py` and its unit tests for dependency readiness, role dispatch records, and test-run evidence claims.
3. Update the DSH black-box guide and its evaluation scenarios to test interactive dependency-aware work, affected-test selection, distinct review and acceptance, target-specific Agent entry points, and five-step analysis of multiple independent causes.
4. Run the repository's required installation check and full unit suite, then perform fresh interactive DSH and Codex black-box sessions on equivalent anonymous fixtures for this harness change.
5. Fix any in-scope black-box or review findings in this task, repeat focused verification, reinstall the current harness, and use a clean session on the affected platform for each repaired black-box attempt.
6. After independent review and acceptance pass, sync and archive the OpenSpec change and install the verified harness on the supported platforms.
