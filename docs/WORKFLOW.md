# Workflow (adapted from the Laingate playbook, 2026-11-09)

CONTEXT.md wins on scope; this file wins on process.

## Roles
| Role | Who | Does | Never does |
|---|---|---|---|
| Owner | The human | Approves every card, push, publication and spend; writes the verdict baseline; re-runs key checks personally; films and submits | Delegates approval |
| Lead | Claude in the claude.ai Project | Architecture, task cards with binary acceptance, triage of every report and review, rulings | Writes product code; moves a verdict (owner only) |
| Builder | Claude Code in WSL (VS Code terminal inside tmux), sandboxed | One card per fresh session; plan first, then build; reports with evidence | Pushes, uses sudo, reads secrets, edits `.claude/`, `CLAUDE.md` or `tests/baseline/` |
| Breaker | Codex, run by the owner against a throwaway clone | Adversarial attacks at the end of cards that touch the checker, the runner or the device contract; Gate A and Gate B | Edits the real repo |
| Top-issues reviewer | Gemini (the owner's "Argon" setting), run by the owner | Reads named files at the checkpoints below and returns the top 10 issues, ranked | Drives changes without the lead fact-checking them |
| Claims reviewers | Gemini and Codex (read-only, no code changes) | Check the README, video script and on-screen text against the evidence | Drive changes without the lead fact-checking them |

## The loop for every card
1. The lead writes the card; the owner approves it and commits it (`lead: <summary>`).
2. The builder starts in a **new terminal, fresh session**, reads CLAUDE.md, CONTEXT.md, this file and the card,
   posts a plan, and **waits**. The owner pastes the plan to the lead; the lead OKs or corrects it.
3. The builder builds in milestones, runs the full test suite before every commit, commits locally, never pushes.
4. The builder reports using the template below. The owner pastes it to the lead. The lead triages each item
   (accepted / rejected / ruling) and writes a ready-to-paste reply saying **same terminal** or **new terminal**.
5. Every ruling goes into a repo file (the card, the report or CLAUDE.md's lesson list), never only chat.
6. For cards that touch the checker, runner or device contract: an owner-run Codex round on a throwaway clone. Only
   confirmed findings count (the attack was run and produced the bad result). The lead fact-checks every reviewer
   claim before acting on it.
7. Card close: the owner re-runs the acceptance commands, checks the baseline gate, commits, then pushes (repo stays
   private until submission).

## Standing rules
- Follow-ups within a card: same terminal. A new card: new terminal, fresh session.
- An unrequested change may only refuse more (stricter), always with tests.
- Every fix is shown red first, then green.
- Changing an expected output needs a stated reason, not just the new output.
- "Caught by reading the report" is not a guard; a guard fails mechanically.
- Scenarios, thresholds and reference fixtures are never edited to make a check pass.
- The lead names the model and effort for each card and each builder step (see Model routing).

## Model routing (lead ruling, 2026-11-09; Fable notes 2026-11-12; Fable use R127, 2026-11-16)
| Model / effort | Use for | Examples |
|---|---|---|
| Sonnet 5.5 / medium | Mechanical runs, no design decisions | Re-running suites, classifying results, determinism and second-clone runs, Gate B clean-clone check, evidence formatting |
| Sonnet 5.5 / high | Low-risk building | Dashboard replay UI, host CLI wrappers, tutorial formatting |
| Opus 5.5 / high (default) | All product code | T-01, `simd` physics, lidar/log devices, runner, reference and buggy-fast controllers, README first draft |
| Opus 5.5 / xhigh | Trust boundaries and stubborn bugs | Checker card, device-contract changes, F4 security policy, fixes after Codex findings, a bug that survived two tries |
| Fable 5.2 / high | Scarce: where the work most decides the score (owner ruling R127, 2026-11-16: use it on whatever matters most for winning, never on security work) | Used: the checker card (T-04a), the hero-demo card (T-05). Next, in order: the visible-results card (report card V4, AI before/after overlay V3, trace-replay link V2); any non-security blocker Opus xhigh failed twice; then the README and codelab polish if usage remains. Never: F4, the security policy, isolation, fault injection, Codex-attack work |

Rules:
- Switch models at card boundaries. Exception: escalate in the **same terminal** after two failed attempts on the
  same problem; the report notes the switch.
- Escalate one step at a time: Opus high → Opus xhigh → Fable. Max effort only when the lead names it for a step.
- The coding agent used in the AI scene is a separate decision (CONTEXT §7), recorded honestly either way.

### Fable 5.2 sessions (checked 2026-11-12 against Anthropic's "Prompting Claude Fable 5.2" guide)
- **Effort high**, not xhigh: the guide says most of the gain comes at high and gains above it are uneven. To make a
  step cheaper, lower the effort; an instruction to "think less" no longer works, per the guide.
- **Approvals name the action** ("Yes: run U1-U3, then stop"), never a bare "go". Our rulings already do this.
- **No ownership sentence.** Per the guide, telling Fable it owns the codebase raises output tokens by about 70-80%
  and brings changes nobody asked for. We want small, reviewable diffs.
- **"Never" is read as absolute.** Keep it only for real hard limits (push, sudo, secrets, the baseline, committed
  evidence). For anything with exceptions, write the condition ("ask before deleting files").
- **Refusals:** Fable runs safety classifiers that can decline even benign cybersecurity work. No Fable on F4,
  security policy, fault injection or Codex-attack work; those steps stay on Opus 5.5. Describe work plainly as testing
  our own software in an emulator. If a Fable step is declined, redo it on Opus 5.5 / xhigh and note it in the report.
- A Fable session starts fresh (new terminal) at a card boundary, never by switching models mid-session.
- Pricing and plan limits: UNVERIFIED; check docs.claude.com before relying on them.

## Review gates
| Gate | When | Who | Scope |
|---|---|---|---|
| Top-issues: T-02 plan | When the T-02 plan is committed, in parallel with the lead's review | Gemini | Contract v2, physics formulas, scenario and trace formats |
| Codex round: T-02 | End of T-02 | Codex | `simd`, contract v2, lidar, replay, the evidence chain |
| Codex round: T-03 | End of T-03 | Codex | Runner, fault injection, controller isolation, baseline gate |
| Top-issues: T-04 plan | When the checker plan is committed | Gemini | Checker design: independence, missing evidence, thresholds |
| Codex round: T-04 | End of T-04 | Codex | The checker |
| A | Nov 29 at the latest (end of week 3) | Codex, plus Gemini top-issues over the README and architecture docs | Trust boundaries: checker independence, device contract, fault injection, secpol; the open Gate A list |
| Claims | Dec 6 at the latest | Gemini + Codex (read-only) | README, video script, on-screen text: every claim matched to evidence, plain English, no banned words |
| B | Dec 10 at the latest | Codex | Release: clean clone builds and runs from the README; baseline matches; no secrets |

Gates may run earlier when cards finish early; the dates are the latest acceptable.

### How a review round runs
- **Codex:** a throwaway clone at the reviewed commit, inside Linux (`~/breaker/<card>`), Codex started in that folder
  in its workspace-write sandbox mode, Daybreak Blue at xhigh effort, the report written inside the clone. Writes
  outside the clone are refused. The ChatGPT desktop app works too: give it the path that
  `wslpath -w ~/breaker/<card>` prints, check with `uname -a` and `pwd` that its commands run in Linux inside the
  clone, and use the permission mode that limits writes to the workspace.
- **Gemini top-issues:** the owner gives Gemini only the files the lead names (from the mirror folder), with the lead's
  prompt: the top 10 issues, ranked by how much each would hurt the entry, each with file and line, what is wrong,
  and why it matters; no style comments.
- **Every finding** comes back to the lead, who checks it against the code and docs before anything reaches the
  builder. Only confirmed findings count. A reviewer's suggestion is never pasted to the builder directly.

## Baseline gate (built in T-03; lead ruling R31e)
`tests/baseline/verdicts.json` holds the expected verdict for every controller × scenario. Only the owner writes it.
A script fails on any verdict moving toward PASS, any removed or renamed test, or any changed scenario or threshold
file, until the owner regenerates the baseline. The script runs from outside what it checks.
Built in T-04a (R55, hardened in R63): `host/baseline_gate.py`, always run as a copy taken from the baseline commit,
outside the tree, with the commit given explicitly (the gate refuses a branch name, a working copy that differs from
that commit, and an incomplete row grid; it judges a snapshot and rehashes every guarded file afterwards):
```
B=<the owner's baseline commit hash>; D=$(mktemp -d)
git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"; echo "exit=$?"; rm -rf -- "${D:?}"
```
Exit 0: every row equal. Exit 1: a verdict moved toward PASS, a row is missing or renamed, or a guarded file changed.
Exit 3: any other difference.

## Task card template
```markdown
# <ID> <Title: what this card delivers>
Builder: <model> / <effort> · new terminal, fresh session · starts after <card>

**Goal:** <what is true when the card is done, stated so it can be checked>. This card does not change <...>.
Read first: CLAUDE.md, docs/CONTEXT.md, docs/WORKFLOW.md, <other docs>. Post a plan and wait for the OK.
Background: <why this card exists>.

## Scope
1. <deliverable, specific enough to test>
## Sequencing
<order of work; any point where the builder stops and hands the owner commands>
## Don't
<off-limits files, weakening checks, network, pushing>
## Acceptance (binary)
- A1 <condition met or not, with the command that shows it>
## Evidence
docs/evidence/<ID>/: plan, outputs, test output, report.md.
## What this card does not answer
<limits, so nobody reads more into the result>
```

## Builder report template
```markdown
## <ID> report
| Step | Exit code | Result |
|---|---|---|
Acceptance:
- A1 PASS / FAIL: <exact command> -> <output>
Tests: <suite summary: passed, failed, skipped>
Tool versions and exact command lines: <QNX SDP, QEMU, qcc, host OS>
Hashes: <SHA-256 of binaries and inputs that produced the evidence>
Commit: <hash> (not pushed)
Model / effort used, and any escalation: <list>
Assumptions every verdict depends on: <list>
UNVERIFIED (not run or not checked): <list>
Deviations from the card and open questions: <list>
Mistakes this round: <what went wrong, how it was caught, what was redone>
Lessons for CLAUDE.md (owner applies): <list>
The owner's first step: <one line>
```

## Evidence checks
| Check | Rule |
|---|---|
| Red then green | The failing case reproduced on the old code first, then passing on the new, both from clean builds |
| Determinism | Same scenario twice → byte-identical plant trace and verdicts; assert inputs non-empty first |
| Mutation | Deliberately break a controller or the checker; every mutant is caught, justified in one line, or killed with a new test |
| Second clone | Re-run from a different path to catch path-dependent results |
| Owner re-runs | The owner personally re-runs acceptance commands |
| Wording | Reports separate PASS / FAIL / INCONCLUSIVE / UNVERIFIED |

## Machine setup (already done for Laingate; check once)
- `~/.wslconfig`: `memory=20GB`, `swap=8GB`, `processors=10`; sparse disk on.
- `tmux new -s crashlab` for builder sessions; `tmux attach -t crashlab` after a disconnect.
- Plugins (official only): `clangd-lsp@claude-plugins-official`, `security-guidance@claude-plugins-official`.
- `/sandbox` on from the first session. Network allowlist: none until a card names a host.
- Always clone and unzip inside the Linux terminal, never from Windows (CRLF changes hashes).

## Lessons carried over from Laingate
- No stdin reads; `timeout` on background jobs (a stray `cat` hung a shell for 2 hours).
- Stop jobs by PID (`pkill -f` killed the builder's own shell).
- Clean rebuilds for red/green and mutation runs (reused builds silently invalidated results).
- Assert inputs are non-empty before any comparison (an empty patch "matched").
- Run the gate from outside what it checks (7 bypasses were found when it ran from inside).
- Write rulings into files; long sessions get compacted.
- Commit evidence before stopping; shut WSL down cleanly.
- Fact-check every reviewer claim (one invented a reference; Gemini got a QNX flag backwards on this project).
- Run Codex inside its clone with writes limited to it (T-01: it wrote its report into the real repo).
- Copy files out of the mirror before `lead-sync`, which wipes it (T-02: the CONTEXT v2 copy was lost once).
