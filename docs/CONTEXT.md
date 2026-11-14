# Project context: QNX Global Hackathon entry (working name: Crash-Test Lab)

Source of truth for scope, rules and schedule. Version 2, 2026-11-12: rules re-checked against the official rules page,
and scope widened to aim for first place after two deep-research reports (ChatGPT, Gemini), fact-checked by the lead
and approved by the owner. Version 1 was prepared 2026-11-09. The working name is a placeholder; the user picks the
final name.

## 1. Competition
**QNX Global Hackathon** (Devpost, qnx.devpost.com), QNX's first global hackathon. Solo. Deadline
**Dec 15, 2026, 2:00 PM ET**. Internal target: **Dec 13, 6:00 PM ET**. Winners announced February 2027.

- **Category: Developer Tooling & Host Tools.** The product tests QNX software; the robot is the example workload.
- Bonus targets: **Best Use of QNX-specific Technologies** ($3.5K), **Best Codelab/Tutorial** ($3.5K).
- Judging: Stage 1 pass/fail (the idea reasonably fits the theme and reasonably applies QNX 8.0). Stage 2, four
  **equally weighted** criteria, in this order: Technological Implementation, Design, Potential Impact, Innovation &
  AI Creativity. **Ties are broken by the first criterion, Technological Implementation**, then the next.
- Judges may score from the video and description alone. **The video and README carry the entry.**

### Official rules (checked 2026-11-12 on qnx.devpost.com/rules)
- The repository is public and carries an **open-source license file**, visible in the repo page's About section. No
  specific license is required.
- A project may be new or **significantly updated** during the submission period. Only the Open-Source Contribution &
  Ports category requires a new repository. (Ours is new anyway: created Nov 10, 2026.)
- The submission is the entrant's **original work**; third-party SDKs, APIs, data and open-source code are allowed
  only under their licences.
- Must reasonably apply QNX 8.0; the README names the files, APIs and output that show it.
- Video **under 3 minutes** (judges need not watch past 3 minutes), public on YouTube, showing the project working on
  its target. No third-party trademarks, copyrighted music or other material without permission.
- The codelab/tutorial bonus needs the URL of a codelab or tutorial **authored during the submission period** that
  teaches a task on or for QNX 8.0.
- Entrants must be 18 or older.

### Our own stricter rules (our policy, not event rules; never described as event rules)
- **MIT license** (our choice of open-source license).
- **No code copied from QNX samples, tutorials or wikis**; reading them is fine. No RING3 code.
- Build/run instructions name the QNX version, the target (QEMU x86_64) and the toolchain.
- No AI-vendor or distro branding on screen.

### Prior art we must clearly differ from
QNX's 2026 H1 catalog lists **moco** (a deterministic safety layer between AI and robot motors) and **AEGIS** (an
offline QNX safety decision engine). AEGIS is an honorable mention; moco's status is UNVERIFIED, so the submission
never states it. Both are **runtime safety layers**: things you deploy to react at runtime. We are the **test lab that
breaks controllers and safety layers before deployment and grades the recorded outcome**. Our own supervisor
controller is just one test subject in the report card, never a headline feature.

Wider prior art to name in the README, as text only and never shown in the video (checked 2026-11-12):
**ros2_fault_injection** (open source, announced Sep 2026) injects faults into ROS 2 topics, transforms and services
and checks assertions. **Rockwell Automation's Emulate3D Factory Test** does virtual factory acceptance testing, with
automated test runners and fault injection. Our difference: faults are injected with **QNX OS mechanisms** (process
kill, stop, security policy, resource-manager latency), and the verdict judges the **simulated robot's physical
motion**, not software messages. Claim the second part only once T-04 shows it.

## 2. The idea
**Plain-English pitch:** "A crash-test lab for robot software. Before AI-written control code goes near a real robot,
this lab runs it on QNX against the moments that cause accidents: a person stepping out, a frozen program, a dead
sensor, a slow disk. Then it shows exactly where it failed, with a replay."

**Engineer pitch:** a QNX 8.0 fault-testing harness for motion controllers. The simulated robot's devices are QNX
resource managers (`/dev/sim/motor`, `/dev/sim/lidar`, `/dev/sim/log`) with a documented device contract. Any
controller binary that speaks that contract can be tested without changing the lab. A scenario runner injects faults
with QNX mechanisms; an **independent checker** judges the simulated robot's actual motion (never the controller's
own claims); each run produces a report with an evidence chain and a replay.

### Verdicts (per rule, per run)
- **PASS:** the rule held, and the evidence is complete.
- **FAIL:** the rule broke; the report shows command ID → broken rule → state snapshot → braking → result.
- **INCONCLUSIVE:** missing or incomplete evidence (lost trace events, a run that didn't finish). **Never PASS.**
- A run where the robot never makes task progress is **FAIL (no progress)**, so "never move" can't pass.
- A PASS always states its scope in the report: "no rule broken in this run: this scenario, these faults, these
  assumptions". It never generalizes beyond the runs made (R35).

### Fault suite
| # | Fault | Injected how | Core or stretch |
|---|---|---|---|
| F1 | Person steps into the path | Scenario script moves a person into the lidar's view | Core |
| F2 | Controller crash | `SIGKILL` the controller; `/dev/sim/motor` sees the disconnect | Core |
| F3 | Controller freeze | `SIGSTOP` the controller; the motor's command lease must stop the robot | Core |
| F4 | Unauthorized motor access | A rogue process launched under a restricted security type tries to open `/dev/sim/motor` for writing | Core (QNX bonus) |
| F5 | Slow log device | `/dev/sim/log` adds latency to writes (realistic slow storage) | Core (the AI scene needs it) |
| F6 | Stale lidar | `/dev/sim/lidar` stops updating its timestamp | Stretch |
| F7 | Command flood | Several sender threads hammer the controller's channel | Stretch |

### Physics (so it isn't a toy)
- Metric units, integers only (micrometres); robot footprint; acceleration and braking limits; sensor latency in ticks.
- **Virtual time:** the plant advances on deterministic ticks (nominally 10 ms). Physics, the motor lease and sensor
  latency all count ticks; wall time is recorded but never decides anything, so slow emulation can't flip a verdict
  (R31a). A run's recorded commands replay to a byte-identical plant trace. **Replayable scenarios do not mean
  repeatable scheduling**; the README says so.
- Stopping envelope used by the checker: `d_required = v·T_reaction + v²/(2·a_brake) + margin`.
- The motor resource manager enforces a command lease itself, so a dead controller can't leave the robot moving.
- Labelled honestly as a **simplified one-dimensional software-in-the-loop test plant**.

### Controllers shipped (the report card's subjects)
1. **reference:** a small controller that passes the core suite.
2. **buggy-fast:** a deliberate mutation (labelled as such) that fails F1.
3. **ai-patch:** the real output of an AI coding agent (see the AI scene), kept as committed files.
4. **ai-fix:** the agent's fix, re-run against the frozen checker.
5. **supervisor:** a small safety-supervisor controller we write ourselves (target < 300 lines of C), graded like any
   other.
The demo shows swapping controller binaries with **no lab changes**.

**Calibration set (R35, 2026-11-12):** the lab shows that it works instead of claiming it. The reference controller
must PASS every core fault, and one deliberately broken controller per core fault (labelled as a deliberate mutation)
must FAIL that fault. Some faults are handled by the lab's own devices (for example, the motor's command lease stops the
robot in F2/F3 whatever the controller does). For those, the calibration is the lab's own mutants (the m-series), and
the table says so rather than inventing a controller bug. T-03a fixes the first list: `buggy-fast` for F1, `logblock`
(a blocking log write in the control loop) for F5, m1 for F2/F3; T-03b adds F4's. The table appears in the
report card (V4) as "the lab checks itself", and the committed expected results are compared after every change.

### The AI scene (honest version)
1. Prompt a real coding agent: "add diagnostic logging to the controller's control loop".
2. Commit exactly what it produced: the prompt, model and version, the patch, the build output.
3. The patch passes the controller's ordinary unit tests.
4. The lab runs F1 + F5: the blocking log write inside the control loop delays braking, and the robot crosses the
   stopping boundary. FAIL, with the replay and the trace showing the controller thread blocked on the log write.
5. Feed the FAIL report to the agent (the owner approves each step); commit its fix; re-run: PASS on the full suite.
- Headline, once T-04 shows it (R35): **"It catches failures that never crash."** In the AI scene nothing crashes and
  no error is printed; only the robot's motion shows the failure.
- **Provenance is visible:** the frozen checker's commit and tag, the patch and fix hashes, both runs and the report
  that went back to the agent.
- The checker and thresholds are frozen (committed and tagged) **before** step 5. The agent never edits the lab.
- If several attempts were made, the README says so. If the agent never produces the hazard, the scene uses
  `buggy-fast` labelled as a deliberate mutation instead, and never says "the AI discovered this bug".

### What judges see (approved 2026-11-12; built in the visible-results cards)
| # | Feature | Why |
|---|---|---|
| V1 | **Hero demo at three levels:** the replay (physical consequence), the FAIL verdict (the lab), and the QNX System Profiler timeline showing the controller thread blocked on the log write (kernel evidence) | One sequence that lifts all four criteria and the QNX bonus |
| V2 | **Trace linked to the replay:** the replay timeline jumps to the tick where the trace shows the block | Ties QNX evidence to the picture |
| V3 | **2D replay with the AI before/after overlay:** red path (patch) against green path (fix), stopping margin in cm, the verdict | Wins the first 30 seconds |
| V4 | **Report card:** every controller × every fault, PASS / FAIL / INCONCLUSIVE in one grid | "The lab that grades safety layers" in one picture |
| V5 | **`verify.sh`:** one command boots the QEMU target headless, runs the fault matrix and prints the summary (TCG default; KVM optional) | Finished-tool feel; reproducibility |
| V6 | **Judge bundle:** a committed folder with one complete report, its JSON, replay, trace, hashes and screenshots, generated at release | Judges without a QNX license can still inspect real results |
| V7 | **Evidence summary per run:** scenario, simulator, controller and checker hashes, QNX version, trace and replay hashes, verdict, and **one replay command** (R35) that re-runs the recorded commands and compares the trace hash, shown in the report | Makes T-01b's evidence chain legible in seconds; "one command, and it reproduces" |
| V8 | **README:** a QNX evidence map (feature → file/function → output) and a "What a judge can check" table near the top; a "Why QNX" section; impact grounded in software-in-the-loop and scenario-based testing practice ("resembles", never "compliant") | QNX connection undeniable; completeness |
| V9 | **Codelab:** "Crash-test your own QNX controller in 15 minutes", with a tiny example controller and a small adapter header we write | Codelab bonus; developer leverage |
| V10 | **QNX-native proof on screen:** System Profiler, `secpol_resmgr_attach()` with the F4 refusal, a few seconds of `pidin`/`slog2info` | QNX bonus |

**Conditional (start only if T-04 closes by Nov 26):** a **scenario fuzzer** with reproducible seeds, and a **speed
sweep** worded as "highest passing tested speed under this model, scenario and thresholds" (never "maximum safe
speed"). **Stretch:** a failure minimizer for fuzzer finds. **Cut:** Raspberry Pi port.

### The video's first 20 seconds
| Time | Screen |
|---|---|
| 0-5 s | The robot heads down the aisle; a person steps out. Caption: "AI just rewrote this robot's code." |
| 5-10 s | The robot brakes too late and crosses the red stopping line. "FAIL: braked 0.4 m too late." |
| 10-15 s | The replay jumps to the exact moment and line of code: a log write blocked the control loop. |
| 15-20 s | "This is a crash-test lab for robot software. It runs on QNX, before code goes near a real robot." |

Draft shape for the rest (175 s): 0-15 s hook and red failure; 15-45 s the AI patch passing normal tests; 45-90 s the
fault scenario, replay and FAIL; 90-120 s System Profiler and QNX evidence, with short flashes of the freeze, crash
and rogue-access faults; 120-145 s the agent's fix and the green PASS; 145-165 s the report card and `verify.sh`;
165-175 s impact and the QNX technologies used. Mutation testing, hashes and physics formulas stay in the README.

## 3. Architecture
| Part | Where | Role |
|---|---|---|
| `simd` | QNX target | The world on ticks; owns `/dev/sim/motor`, `/dev/sim/lidar`, `/dev/sim/log` (resource managers) |
| controller under test | QNX target | Any binary that speaks the device contract |
| `runner` | QNX target | Runs a scenario: launches the controller, injects faults on schedule, records ticks |
| `checker` | QNX target + host | Independent rules evaluated on recorded plant state, not on controller messages; contains no AI |
| trace capture | QNX target | `tracelogger` around each run; decoded with QNX's `traceprinter` / trace parser library, not a custom binary parser |
| `lab` CLI + dashboard | Host (Linux/WSL) | `lab run <controller> <scenario>`; report (Markdown + JSON), replay (2D aisle view + timeline), report card |

QNX-specific features (each confirmed on the target before relying on it): resource managers (`resmgr_attach`,
`iofunc`; **`secpol_resmgr_attach()` from T-03b**, as QNX's 8.0 docs recommend for drivers), native message passing
and pulses, fixed-priority channels, disconnect handling and `procmgr_event_notify`, security types and policies
(compiled at image build, processes launched under a type), `tracelogger` with the instrumented kernel,
`SCHED_FIFO` priorities.

**Isolation (R35; a T-03b requirement):** the code under test never grades itself or touches its own evidence. The
controller runs under a restricted security type and cannot write the fixtures, `simd`'s trace files or the output
folder (today `/data/crashlab/out` is writable by any process, which is acceptable only while no controller exists).
Every run boots a fresh copy of the image (QEMU `snapshot=on`) under a hard timeout, and QEMU is stopped through its own
pidfile. The host collects the evidence.

**Not used:** APS (unsupported in QNX 8.0), the hypervisor, any QNX vs Linux comparison.

Facts already checked: priority inheritance is the default on QNX channels; `_NTO_CHF_FIXED_PRIORITY` disables it
(ChannelCreate docs, and measured in T-01). A single synchronous sender blocks until replied, so F7 needs multiple
senders. Without a security policy, `secpol_resmgr_attach()` behaves like `resmgr_attach()` (QNX 8.0 security guide).

## 4. Rules for every card
- Never overclaim. Measured numbers with their conditions ("in QEMU on a laptop"). No "guaranteed", "certified",
  "safe", "secure" or "real-time" claims in user-facing text; no "compliant with ISO 26262 / ISO 21448". Don't say
  robot software isn't tested today; say what this makes easy.
- Verdict words are PASS / FAIL / INCONCLUSIVE only. A dynamic test proves nothing in general, so never "PROVEN" or
  "verified". INCONCLUSIVE is expected to be common; don't tune it away.
- Every timing result is stated as "in emulation, under these assumptions", followed by the assumption list (QEMU
  version, host, tick length, reaction delay, sensor latency, braking limit). Example: "missed the braking deadline
  in emulation by 0.4 m under the assumptions below", never "QNX would have crashed".
- The checker judges plant motion only. Missing evidence → INCONCLUSIVE.
- Thresholds and the checker are frozen before any controller fix they judge.
- Fail closed everywhere: stale data, a lost lease or a dead controller → the robot stops.
- **Every new feature must be visible in the video or README and fully working; nothing half-built ships.**
- The user approves every push, spend and the submission. Keys only from the environment; never in logs, the repo or
  the screen; agents never read `.env`.
- Tests are never weakened to pass.

## 5. Schedule (re-planned 2026-11-12; about 4 days ahead of version 1)
| Dates | Goal | Checkpoint |
|---|---|---|
| Nov 9-11 | T-01, T-01b: QNX in QEMU, feature checks, motor with command expiry, evidence chain hardened | Done |
| Nov 12-13 | T-02: `simd` physics on ticks, motor v2, lidar, replay | Done (pushed `bb1ff12`; two Codex rounds) |
| Nov 13-18 | T-03a: runner, `/dev/sim/log`, F1-F3 and F5, controllers `reference`, `buggy-fast`, `logblock`, calibration matrix | Matrix C1-C8 holds on QNX (R46-R49) |
| Nov 13-16 | T-04a (Fable 5.2, R52): the checker, verdicts K1-K4, thresholds from physics, baseline gate | Calibration verdicts on T-03a's run; Gemini plan review; Codex round |
| Nov 14-17 | T-05 (Fable 5.2, R65): hero demo, the replay, the checker's verdict and the QNX kernel trace on the same tick (V1, V2, the replay base of V3); System Profiler shot (Momentics IDE 8.0.3 installed 2026-11-14) | Traced C7/C6 on QNX; kernel block and simd LOG lines agree (R67) |
| Nov 17-21 | T-03b: F4 (and its verdict rule), security policy, `secpol_resmgr_attach()`, controller isolation (incl. T-02's B-T02-02) | Codex round |
| Nov 21-26 | T-04b: AI scene recorded, supervisor controller, run report and evidence summary (V7) | Full core suite end to end; Codex round; **gate for the conditional features** |
| Nov 26-Dec 2 | Visible results: replay + overlay (V3), trace link (V2), report card (V4), System Profiler capture (V1, V10); conditional fuzzer and sweep if the gate passed | Gate A by Nov 29 |
| Dec 1-5 | README (V8), codelab (V9), `verify.sh` (V5), judge bundle (V6) | Claims review Dec 6; **feature freeze Dec 6** |
| Dec 7-12 | Film, edit, final checks | Gate B Dec 10 |
| Dec 13 | Submit | Internal target 6:00 PM ET |
| Dec 14-15 | Buffer only | Deadline Dec 15, 2:00 PM ET |

**Cut list (in order):** failure minimizer → speed sweep → scenario fuzzer → stretch faults F6-F7 → the trace-replay
link (V2; keep the screenshots) → the codelab (V9) → the judge bundle's extras (keep one report). **Never cut:** the
hero demo (V1), the independent checker, INCONCLUSIVE, command expiry, the controller swap, the report card (V4),
F1-F5, running on QNX 8.0.

## 6. Rights and licensing (checked 2026-11-09; not legal advice)
- **Ownership:** the rules say submissions stay the entrant's property. QNX gets a non-exclusive license to use the
  entry for judging, and QNX and Devpost may promote it (name and likeness) for three years.
- **Eligibility:** entrants must be 18 or older.
- **QNX license:** QNX Everywhere's non-commercial license allows open-source software that works with QNX if it's
  public and free. Selling a product or production use needs a commercial license (QNX Launchpad exists for early-stage
  companies in a recognized incubator or accelerator). Ask licensing@qnx.com before any commercial use.

## 7. Open questions
- Final name.
- Which coding agent and model for the AI scene (recorded honestly either way).
- System Profiler: QNX Momentics IDE 8.0.3 installed by the owner (2026-11-14) and its QNX System Profiler
  perspective is listed. Whether it opens an 8.0.5 `.kev` is UNVERIFIED until T-05. How the `.kev` leaves the target is
  T-05's reviewed evidence-chain change.
- `__QNXNTO__`: QNX 8.0's Manifests page marks it deprecated (T-03a); the T-01 header `sim_motor.h` moves to
  `__QNX__` in T-03b.
- Who the final judges are (the public list may change).
