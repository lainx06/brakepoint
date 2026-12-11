# Competitor watch (R210)

Each sweep: date, what is new or changed, a threat rating, and our response. Every rival's description below is the
rival's own description (its README or project page), in the lead's words; none of it was run or checked by us. A page
the lead could not reach is recorded as "not reached". Responses follow R210: before the final freeze, a planned
feature or test through a card; after it, presentation only; never copying a rival's code or text, never speaking of
a rival disrespectfully.

Threat: **High** = same category or the same idea, judged by the same judges; **Medium** = same category, a different
idea, or a strong entry for a bonus we target; **Low** = another category or a different idea.

## Sweep 1: Gate A, 2026-11-29 (lead, web search and page fetches)

### Sources
| Source | Result |
|---|---|
| Devpost project gallery (qnx.devpost.com/project-gallery) | Not published yet: the page says the managers have not published the gallery. |
| GitHub search, repos naming the QNX Global Hackathon | About 30 entries found (below). |
| GitHub `qnx` topic sorted by recent updates | The fetched copy was stale (newest entry dated Sep 22, 2026): not usable. The owner can open it in a browser. |
| The organiser's Reddit thread | Not found by search: not reached. |
| Tracked rivals | Faultline, Blueprint, Jolt, GENESIS RT, rtcollector, SafePulse re-found. The others (qshim, Split Loop, qsentry, deadline-ci, qnx-trace-studio, Timeslice, QNX Test Farm, BlinkFlow, Deadline Lab, Recheck, Ambre, Tether, Phila, Latewatch, CANopy, DeltaX, SafeFactory, moco) were not re-checked in this sweep. |
| Our own outreach issues (AEGIS #1, GUARD #208) | Found in search, both public; their reply status was not reached (rate limited). |

### New or changed: our category (Developer Tooling & Host Tools) or our idea
| Entry (repo) | Their own description, in brief | Threat | Our response |
|---|---|---|---|
| **Shadow Lap** (`lk-nyoka/shadowlap`), new | Tests a brake-controller update in shadow mode on QNX 8.0: the trusted controller keeps the actuator, the candidate sees the same inputs, and a comparer judges physical limits in a car model (grip, battery, torque, heat, braking demand). Verdicts PASS_WITHIN_SCOPE / FAIL / INVALID, fail-closed on missing evidence; the limit monitor is a separate file with a pinned hash, and its README says it is not fully independent. Faults: crashes, hangs, SIGSTOP, CPU floods, attack routes. A resource manager for the actuator, separate users, priority bands, a CPU-budget watchdog; a security policy prepared but not run; no tracelogger mentioned. Its candidates are its own source files with built-in faults written by the same authors, which its README says shows the pipeline works, not that it finds unknown bugs. Codelab, Pages replay, 3-minute video. Category: Automotive & Mobility. | **High** (closest idea; another category) | No new feature. Our differences, as each side describes itself: any unmodified controller binary through a documented device contract; a checker frozen before the code it judges existed; the security policy enforced; a kernel-trace explanation per FAIL. For the claims review (Dec 6): "grades what the robot physically did" is no longer unique on its own; claim the combination, never "the only". The external trial (code we have never seen) is what shows the difference: keep it on the plan. |
| **Faultline** (`zuhairhalawa/faultline`), tracked | Fault-injection and recovery lab for QNX 8.0 with a simulated infusion pump; each campaign step has limits (recovery time, lateness, alarm, dose error); an `expect_fail` step passes only if the breach is caught. Codelab on TimerTimeout and a Pages site. No security policy or tracelogger mentioned; the controller measures its own lateness. 11 commits seen. | **High** (our category) | No change seen since 2026-11-18. No new response. |
| **Blueprint** (`DmitriyTopka/qnx-blueprint`), tracked, changed | Message-passing contracts in YAML, checked against kernel traces in CI and compiled into a security policy. Deterministic checks (unexpected edges, deadlocks, stuck replies, budgets, overruns, denied connections, trace loss); exit 0/1/2. New since the last check: its secure-image codelab offered upstream as a pull request to `qnx/codelabs` (#74, 2026-11-13); a 1:49 video; release v0.2.0; 46 commits. It does not test controllers or control quality. | **High** for the QNX-specific bonus and the codelab bonus | Our codelab must not be a security-policy walkthrough like theirs: keep ours on crash-testing a controller. Option for the final submission card (owner's decision, after publication): offer our codelab to `qnx/codelabs` the same way. |
| **Permute** (`Divyanshu-kumar14/Permute`), new | Deterministic simulation testing for QNX 8.0: a QNX ABI shim (33 symbols), a virtual scheduler and clock on the host, seeded fault injection, invariant oracles (deadlock, pulse loss); a QNX target build. | **Medium** | None: host simulation of concurrency bugs, not plant outcomes. |
| **knotwatch** (`demonjd2026-afk/knotwatch`), new | Finds message-passing deadlocks, including latent ones, from process-manager data; exits 2 so a test fails rather than hangs. | **Medium** | None. |
| **qtraceguard-qnx8** (`mevlanayalcin/qtraceguard-qnx8`), new | Fail-closed `.kev` kernel-trace verifier, an AI patch helper, an HTML trace studio, a QEMU/KVM CI harness, a 7-module codelab, a 2:50 video. | **Medium** | None. Our kernel trace explains a FAIL; it is not the verdict. |
| **QNX Pulse Studio** (`wenizmohamed/qnx-pulse-studio`), new | Real-time diagnostics and priority-inversion auditing, a host CLI that gates CI (exit 0 / 2), a browser workbench, a 7-step codelab; targets the grand prize, our category and the codelab bonus. | **Medium** | None. |
| **secpol-audit** (`anshika-lamba/secpol-audit`), new | Fail-closed security-policy and IFS auditor, multi-hop type-transition grapher, checked against QEMU runs (5/5 mutants matched). | **Medium** for the QNX-specific bonus | None. |
| **GENESIS RT** (`toskaman/genesis-rt`), tracked | Machine description to a generated QNX 8.0 controller, run and broken with seeded faults, with a hash-linked evidence passport; reports a 16/16 on-target matrix. | **Medium** | None new. |
| **Jolt** (`mukeshkbj/QNX`), tracked | Chaos engineering on a running QNX 8.0 target: reads the message-passing graph, injects kill, freeze, starvation and slow replies, gives a resilience score with report.md, JSON and JUnit. | **Medium** | None new. |
| **qnx-rt-probe** (`buahrasa01-hub/qnx-rt-probe`), new | Host CLI that builds a C demo with qcc, boots it in QEMU and reports message-passing latency percentiles with pass/fail. | **Low** | None. |
| **QNXGuard** (`a415635511-alt/qnxguard`), new | Static safety, buildfile and real-time auditor; SARIF and HTML reports. | **Low** | None. |
| **qnx-host-kit**, **qnx-porter**, **QX PORTMAP**, new | Scaffolding and slog2 analysis; an agent that ports C/C++ libraries; kernel symbols mapped to documentation. | **Low** | None. |

### Other categories (runtime controllers and layers)
| Entry (repo) | Their own description, in brief | Threat | Our response |
|---|---|---|---|
| Arbiter (`BalaM-10/arbiter`), Elvrek (`angelraph/elvrek`), Relais (`Tradoooo/relais`), LintasGuard (`Voltatile/lintasguard`), PulseGuard (`Parithosh-Varma/rythmguard`), Grabbit (Devpost), qnx-robot-arm-control (`agarnung/qnx-robot-arm-control`) | Runtime safety controllers or layers on QNX 8.0 (a guardian between an AI planner and an arm, a CPR controller, actuator failover, a level crossing, a medical controller, a robot arm that keeps holding if its AI crashes, a UR20 control core). | **Low** as rivals | They are the kind of runtime layer this lab tests. Candidates for the external-trial list, for a later ruling; no contact without the owner. |
| rtcollector (`Basekick-Labs/rtcollector-qnx`), tracked | Telemetry collector with kernel traces, metrics to Arc or MQTT. | **Low** | None. |
| SafePulse (`Lainholic/qnx-safepulse-lab`), tracked | A telemetry linter and safe-state controller, with a 12/12 verification matrix. | **Low** | None. |

### Summary of this sweep
- Gallery closed; the field is incomplete until it opens (usually after the deadline).
- The positioning sentence (R173) still holds as a combination. One new entry (Shadow Lap) also grades a physical
  outcome with a fail-closed gate, so the claims review checks every "only" or "first" claim.
- No response needs a new card now. Two items go to later decisions: the codelab's topic stays on crash-testing
  (README and codelab cards), and an upstream codelab offer (final submission card, owner's decision).
- Next sweep: the claims review, Dec 6.

## Sweep 2 (2026-12-08 evening ET; lead; due at the claims review, Dec 6, run late)
Method: GitHub repository search "QNX Global Hackathon" sorted by update (30 results) and the `qnx` topic (repos
created on or after Nov 1); two READMEs read through a page fetch. Every rival claim below is the rival's own
description. Devpost pages and the organiser's Reddit thread were not read in this sweep (to do at Gate B's sweep).

| Entry | What it says it is | Threat | Our response |
|---|---|---|---|
| **pathfuzz** (`chainwright/pathfuzz`), new | Fuzzes QNX 8.0 resource managers with malformed messages; prices each finding in missed deadlines of a 1 kHz client; a one-file reproducer, a proposed guard checked by replay; verdicts ACCEPT / REJECT / INCONCLUSIVE with exit codes 0, 1, 2; Developer Tooling; its own three drivers with planted defects; says HAM was not used | **Medium-High** (our category; the same honesty vocabulary) | No new feature. Claim the combination, as each describes itself: we judge a whole machine's motion from the plant's records, test a controller binary through a device contract, inject faults through QNX (HAM, the security policy), explain each FAIL with the kernel trace, and grade AI-written code. Never "the only" |
| **qnx-resmgr-restart-test** (`selenium132`), new | Kills the server of a path in QEMU and checks the path comes back under a new owner; PASS / FAIL, exit codes; resource managers, pulses, timers; HAM named only as a separate package, not used; no robots | Low-Medium | F8 uses QNX HAM on a running controller and grades the machine's motion during the restart (K8): say so plainly |
| Trace tools: `kevscope`, `QNX-Trace-Analyzer`, `qnx-trace-workbench`, `chronoshield-rt`, `rtscope`, `rtbench` | Host-side kernel-trace analysis, determinism benchmarks | Low each; the category is crowded with trace tools | Our trace is one part: the explanation beside a FAIL, not the product |
| `qnx-edu-kit` (`Mizzen-Studios`) | A QNX 8.0 driver codelab in which "a wrong edit FAILs despite exit 0" | **Medium for Best Codelab** | Our codelab's step 7 (the reader inspects a real FAIL with the kernel trace) and its measured time to first PASS are the difference; publish the human test's result |
| Image and policy tools: `secpol-audit`, `channelcheck`, `qnx-imagelens`, `qnx-ifs-lens`, `qnx-buildfile-studio`; agent bridges: `qnx-agent-bridge`, `qnx-developer-assistant` | Static audits of images and policies; MCP servers for agents on QNX | Low | None |
| Runtime layers: `bridle` (a model proposes every arm move, a C gate on QNX decides), `pulseguard-rt` (a robotic cell's protective core), `guardian`, `qnx-aeb-guard`, `qnx-maritime-supervisor` | Runtime safety layers on QNX 8.0 | Low as rivals | The kind of layer the lab grades; external-trial outreach is paused by the owner (R377) |

No response changes the lab or the checker. Presentation only: the README's comparison section states each side's
own description, side by side, with respect.

## 2026-12-11 (lead): QNX agent-skills repositories
- `qnx/qnx-agent-skills` (QNX's own): skills for an agent porting Alpine packages to QNX 8.0 over SSH to a target
  (porting, packaging, patches, port reports). Not a fault-testing tool; no overlap with Brakepoint. QNX merged a
  codelab about it into `qnx/codelabs` (PR #69, 2026-10-28): QNX values codelabs on developer tooling.
- `CalicoNino/qnx-skill` (third party): a QNX 8.0 knowledge skill. It calls QPLMS the HAM replacement. UNVERIFIED
  against QNX's documentation; Brakepoint's F8 uses `ham` on this SDP, measured in T-07b (CONTEXT.md F8 row). The
  README's HAM note says how `ham` was obtained; the claim goes to the final reviewer round.
- Neither is installed in the builder's setup before Dec 15 (their CLAUDE.md/AGENTS.md rules would compete with ours).
