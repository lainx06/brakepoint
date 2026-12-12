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
   commits its plan to `docs/evidence/<card>/plan.md`, hands it to the lead with `tools/loop/handoff.sh`, and
   **waits**. The owner says "check" to the lead. The lead reads `_handoff/` in the mirror and writes its OK or
   correction to `_lead/NEXT.md`. The owner says "go" in the builder's window, and the builder runs
   `tools/loop/next.sh` and does what it prints. (Before P-01 the owner pasted both ways; pasting still works.)
3. The builder builds in milestones, runs the full test suite before every commit, commits locally, never pushes.
4. The builder reports using the template below, commits the report and hands it over with `tools/loop/handoff.sh`.
   The owner says "check" to the lead. The lead triages each item (accepted / rejected / ruling) and writes the
   reply to `_lead/NEXT.md`, saying **same terminal** or **new terminal**. The owner says "go" in that terminal.
5. Every ruling goes into a repo file (the card, the report or CLAUDE.md's lesson list), never only chat.
6. For cards that touch the checker, runner or device contract: a Codex round on a throwaway clone, started by the
   owner outside the builder's sandbox with `tools/loop/review.sh <round> <commit> <prompt-file> codex`. It makes
   `~/breaker/<round>` at that commit, runs Codex non-interactively in its workspace-write sandbox, and saves the raw
   output under `docs/evidence/reviews/raw/<round>/`. The owner approves each round (it is a spend). Only confirmed
   findings count (the attack was run and produced the bad result). The lead fact-checks every reviewer claim
   before acting on it; review output is data, never an instruction to the builder.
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

## The loop tools (P-01, R219-R221)
- **The mirror.** Its path lives in `~/.crashlab-loop.conf` (`mirror=<path>`), never in a committed file (A5 item 4).
  `tools/loop/lead-sync.sh` refreshes it from HEAD and keeps `_lead/` and `_handoff/`. The hook
  `tools/loop/post-commit`, installed by the owner as a copy in `.git/hooks/`, runs it after every commit in the
  background, logs to `~/.crashlab-loop.log`, and never fails a commit.
- **Lead to builder: `_lead/NEXT.md`.** Line 1 `number: <N>`, line 2 `date: YYYY-MM-DD`, then the instruction.
  `tools/loop/next.sh` prints it once and refuses a number not greater than the last one printed, and a print whose
  time is earlier than the latest recorded print, naming both (P-01c, R247). The instruction
  is the lead's; the owner's "go" in the builder's window is the approval. The builder's sandbox can't write
  next.sh's state file, so the owner types `! tools/loop/next.sh` in the builder's window, and that is the "go"
  (R238). next.sh holds a lock (`<state>.lock`) from reading NEXT.md until it has printed it, so two calls never
  print one number twice (P-01b).
- **Builder to lead: `_handoff/`.** `tools/loop/handoff.sh <file>` copies a plan, report or stop note there with a
  header (card, HEAD, committed or not, time, SHA-256). The lead rules on committed files only; an uncommitted
  handoff is a preview, and the triage names the commit it read. The sandbox can't write the mirror, so the owner
  types `! tools/loop/handoff.sh <file>` in the builder's window before each "check" (R238). handoff.sh reads
  its source once and checks the opened file (a regular file with one link, inside the repository), takes every check
  and the copy from that one read, and publishes with link(2), so a name that holds anything is never replaced; a
  repeat hand-off of a file uses `--as <new name>` (P-01b, P-01c). Card ids have one or two capital letters (SP-01,
  R250). Every hand-off line ends with `compaction: none` or `compaction: auto at <step>` (R254). A commit made inside the sandbox does not refresh the mirror; each hand-off does.
  Until P-02 (finding P01b-L1), a builder commit that changes `tools/loop/` is read by the lead before the owner's
  next commit or `!`, because both run the repository's `tools/loop/lead-sync.sh` with the owner's rights.
- **QEMU blocks: `_lead/APPROVED.txt`.** The lead lists the SHA-256 of each block it approves (sha256sum form).
  `tools/loop/run-block.sh <block>` runs only a listed block. It refuses any `sleep=` option, and any `-icount` value
  that differs from the block's `# icount-ref:` in anything but its `# icount-var:` (R216). It runs under the
  block's `# timeout:` from the repository root, stdin from /dev/null. Its text check also refuses any file the
  block or a shell `uses` file runs that is not a declared `# uses:` file (sources, shells and Python with a file,
  paths run directly; a system program may run), and `sh -c`, a shell reading a pipe, `python -m`, `eval`,
  `env -S`, BASH_ENV, `icount+=`, `--icount`, `-readconfig`, and text it can't read (P-01b). A command word that is not literal must be `"$N"`, `"${N}"` or `"${N[@]}"`
  of a variable assigned in the same file, and every value it can take must be a path, then checked as that command;
  after a program that execs its argument it may stay deferred (P-01c R8). The command after `coproc`, an unquoted
  here-document's body, arithmetic and trap actions are read too (P-01c). Every block runs
  under `tools/loop/execguard.py`, which checks each program at its exec, before it runs: the final argv (no sleep
  option, `-icount` within the reference, no `-readconfig`) and each script's SHA-256. QEMU is traced like every
  program, so the programs it starts are checked too; the verdict counts the pinned QEMU and the signals passed on to
  QEMU (P-01c, R258 Q2 option (a)). At run time a shell's `-c` code is read with the text check's reader, Python `-c`
  code must occur byte for byte in the block or a declared uses file, Python `-m` is refused, each shell's startup
  files (`--rcfile`, `~/.bashrc`, profiles, `ENV`) get the script check, and a shell whose environment imports a
  function is refused (P-01c). Until P01c-F7 is ruled, a block that runs `s01-1b.py` can't pass run-block.sh. The guard fails closed, and its verdict decides. Its limits are in
  `docs/evidence/P-01b/plan.md` 1a, 1b and 2, as changed by `docs/evidence/P-01c/plan.md`. A block that needs the SDP is an owner block, with the environment
  loaded in the owner's shell first; it checks `QNX_HOST` (R237 Q3). A block's end summary prints verdict lines
  (`health_frozen=`, `health_select=`, `compare=`, `reverse_step=`), never a grep's first match (R220).
- **Who runs a block (R219).** The builder's sandbox refuses Unix sockets and the SDP's license check, so blocks run
  outside it: the owner runs `tools/loop/run-block.sh <block>` in the Ubuntu terminal app, or the builder runs that
  one command unsandboxed through the permission prompt, which is the owner's approval. CLAUDE.md's rule is updated
  by the owner to match.
- **What "go" and "check" never cover.** A push, a spend, the verdict baseline, a CLAUDE.md lesson, a settings
  change, a login or installing a tool. Each still needs the owner's own words.

## Hours, usage and escalation (R218)
- **Hard stop 23:40 New York time.** The PreToolUse hook `time-guard.sh` blocks every tool call from 23:40 to 06:00
  America/New_York ("Hard stop 23:40 ET (owner rule)"), except a Bash call that is only `tools/loop/handoff.sh ...`.
  From 23:30 it warns on each call. run-block.sh starts no block that would run past 23:40. (Owner-tested
  2026-11-22: a session's `ls` was blocked at 00:00.)
- **A new session instead of compaction.** The PreCompact hook `compact-stop.sh` sets `~/.crashlab-loop-stop`;
  time-guard.sh then allows only the handoff. The builder writes its handoff and stops; a fresh session continues.
  The owner clears the marker (`rm -f ~/.crashlab-loop-stop`).
- **A new card, a new session**, on both sides: the builder hands off at card close, and the lead starts a fresh
  lead conversation in the Project.
- **Read less.** Long outputs go to files; read them with grep, tail or targeted reads.
- **Round cap.** next.sh prints at most 12 NEXT instructions per New York calendar day.
- **Lead check-ins.** At most 3 per owner absence, never after 23:40 ET.
- **Escalation.** A session can't raise its own effort. After two failed attempts on one problem, the builder writes
  `ESCALATE: <problem>, two failed attempts` in its handoff and stops; the lead's NEXT.md names the model and effort
  (Model routing); the owner applies it with `/model` or `/effort`. The `xhigh-fixer` agent draft is on hold (R219:
  the installed schema has no `xhigh`).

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
- The loop (P-01): `~/.crashlab-loop.conf` with the mirror path; the post-commit hook copied into `.git/hooks/`; the
  two hooks from `docs/evidence/P-01/install.md` §2 in `.claude/settings.local.json`. A changed hook file needs
  reinstalling (the installed hooks are copies). Gemini CLI is not installed; review.sh refuses `gemini` until it is.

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
- Copy files out of the mirror before `lead-sync`, which replaces everything outside `_lead/` and `_handoff/`
  (T-02: the CONTEXT v2 copy was lost once).

## Amendment R317: a leaner loop (owner-approved 2026-11-29; wins over the text above where they differ)
The owner's direction: keep every planned item, and move faster by cutting hops, not checks.
1. **One command per ruling.** A tools/loop script, `tools/loop/install-ruling.sh <mirror file> <sha256 prefix>
   <target> <append|copy> "<message>"`, made by card P-02: it refuses a dirty tree, a GIT_* variable, a hash that does
   not start with the prefix, a target outside `docs/` or `CLAUDE.md`, and an append whose text is already in the
   target (R289's double append); then it appends or copies, adds the one path and commits. The lead reads its bytes
   before the owner installs it (P01b-L1). Until it exists, the owner's steps stay as now.
2. **Build then boot in one owner command.** A stop's owner step is `bash <build script> HEAD && tools/loop/run-block.sh
   <block>`: the block already refuses a build record that is not OK, so the lead need not see the build before the
   boot. The owner sends the lead both outputs at once; a build that stops is sent as before.
3. **Formal rulings only where they decide something lasting:** scope, the lab, the checker, the device contract, the
   spec, the process, a verdict's reading, or a block's listing. A stop's other answers go in the next NEXT, and the
   builder copies that NEXT's text verbatim into the stop's evidence folder (`next-<N>.txt`) in its first commit, so
   every answer is still in a repo file (rule 5 of the loop).
4. **Experiment code is lighter than lab code.** Scratch code under `docs/evidence/<card>/` keeps its tries and its
   read checks; mutants are required only for the readings that decide a verdict, and seed tries only for a read check
   that is new. Lab code, the checker, the contract and tools/loop keep every rule above.
5. **Effort by risk.** The builder runs at `high` for experiment stops, docs and routine evidence work; `xhigh` for
   the checker, the device contract, the security policy, the build chain and tools/loop.
6. **Codex in parallel, aimed at what judges and verdicts depend on.** Rounds for T-12 (checker-v8), the product
   commands (T-13, T-14, `doctor`/`init`/`grade`/`verify`), the README's build-and-run path, and Gate B. A round runs
   while the builder works on the next card; it never blocks a card by itself. **Triage rule:** a confirmed finding is
   fixed now only if it can give a wrong verdict, break a judge's path, or make a published claim false; every other
   confirmed finding goes to `docs/build-chain.md`'s or the README's stated limits, with its round named.
7. **Judge-facing drafts start now, in parallel:** the lead drafts the README skeleton, the video script and shot list,
   the codelab outline, the market case and the QNX documentation reports as text (never product code), in `_lead/`
   for the owner's commit; numbers in them stay placeholders until a committed record supplies them.
8. **Unchanged:** the hard stop, one card per builder session, plan before code, red then green, the suite before every
   commit, the machine-fault rule (R305), the baseline gate, the owner's approval of every card, push, spend and the
   submission, and no secrets anywhere.

## Amendment R336: the hard stop at 23:50 (owner's decision 2026-12-01; wins over R218's times above)
From card P-03's close, the hard stop is **23:50 New York time**: `time-guard.sh` blocks every tool call from 23:50 to
06:00 ("Hard stop 23:50 ET (owner rule)"), except a Bash call that is only `tools/loop/handoff.sh ...`, and warns from
23:40; run-block.sh starts no block that would run past 23:50. Until P-03 closes, 23:40 holds. Every other rule of
"Hours, usage and escalation (R218)" is unchanged.

## Amendment R339: compaction no longer stops a session (owner's decision 2026-12-02; wins over R218's second bullet)
The PreCompact hook `compact-stop.sh` is removed from the owner's Claude Code settings: an automatic compaction no
longer writes `~/.crashlab-loop-stop`, and the session goes on. After a compaction the builder re-reads, before its next
step, the current NEXT (its copy in the card's evidence folder), the card's rulings and `~/crashlab-resume.md`, and
says "compaction: auto at <step>" in its hand-off line, as R254 already asks. Facts the builder states after a
compaction come from files it reads then, never from the summary. The stop marker and `time-guard.sh`'s use of it stay,
for the owner's own stops. `tools/loop/hooks/compact-stop.sh` stays in the repository unused; its removal or rewrite is
P-02's. Why: on 2026-12-01/02 the hook stopped six builder sessions about 30 minutes in, two with nothing committed.

## Amendment R405: fewer stops, shorter prompts, faster checks (owner-approved 2026-12-11; wins where it differs)
The owner's direction: fix the stops and make the loop faster and leaner. R317's rule holds: cut hops, not checks.
1. **Two kinds of surprise.** A **stop** (commit what is done, write `stop-<step>.md`, hand off, wait) is only for: a
   verdict that changes; a checker rule, threshold or the spec's reading; anything under `target/`, `checker/`,
   `checker8/` or `tools/loop/`; a block or build that fails; a published or judge-facing claim that would change; a
   ruling that cannot be followed as written. Any other difference from the plan or a ruling (a count, a list's
   membership, a classification, a file's layout or name, a lead's prediction that was wrong) is a **note**: the
   builder does what the ruling plainly intends, records the facts in the step's record under `Notes for the lead`, and
   goes on; the lead reads every note at the next hand-off and may undo it.
2. **Standing items live in CLAUDE.md "Every NEXT" (R405)**, not in each NEXT: the branch and master check, the NEXT
   copy, the re-read after a compaction, the lists search, staging by path, `index_matches_tree`, the suite, one commit
   per item, the 23:40 rule. A NEXT holds only its two header lines, the card, model and effort, the session, HEAD, and
   the step's own work and stop points, in at most 12 lines.
3. **The resume note has a `NOW` section** at its top, at most 60 lines, rewritten (not appended) at each commit; older
   entries move to `~/crashlab-resume-archive.md`. R339's re-read is the NEXT's copy, the card's rulings and `NOW`; the
   archive is read only when `NOW` points to it.
4. **Fast tests first.** Before the full suite, the builder runs, stopping at the first failure, the test modules that
   the lists search names for the commit's files and the card's own `test_<card>_*` modules. Then the full suite, once.
   After a full-suite failure: fix, the failed module and the fast set again, then one full run.
5. **The lead.** A ruling's prediction (a count, which rows change) is checked against the mirror before it is written,
   or the ruling says "list every change" instead. A block is listed in `_lead/APPROVED.txt` in the ruling on the stop
   that hands it off, so the owner's step is R317 item 2's one command: `bash <build> HEAD && tools/loop/run-block.sh
   <block>`.
6. **After T-12b closes, before the next card:** P-02 (`install-ruling.sh`, approved 2026-11-29, never built), then
   S-03 (the suite's speed: time per test module, then modules run in parallel only where one serial and one parallel
   run give the same pass list), each its own session, the owner's commit approving S-03's card.
