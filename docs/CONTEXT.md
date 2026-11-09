# Project context: QNX Global Hackathon entry (working name: Crash-Test Lab)

Source of truth for scope, rules and schedule. Prepared 2026-11-09 by the lead after external reviews (Gemini,
ChatGPT, two rounds each). The working name is a placeholder; the user picks the final name.

## 1. Competition
**QNX Global Hackathon** (Devpost, qnx.devpost.com). Solo. Deadline **Dec 15, 2026, 2:00 PM ET**.
Internal target: **Dec 13, 6:00 PM ET**.

- **Category: Developer Tooling & Host Tools.** The product tests QNX software; the robot is the example workload.
- Bonus targets: **Best Use of QNX-specific Technologies** ($3.5K), **Best Codelab/Tutorial** ($3.5K).
- Judging: Stage 1 pass/fail (fits the theme, really uses QNX 8.0). Stage 2, four criteria, **equal weight**:
  Technological Implementation, Design, Potential Impact, Innovation & AI Creativity.
- Judges may score from the video and description alone. **The video and README carry the entry.**

### Hard rules
- All code in a **new public repo created on or after Nov 2, 2026**. No RING3 code.
- Must **genuinely build for and run on QNX 8.0** (QEMU x86_64). The README names the files, APIs and output that
  prove it.
- MIT license detectable on the repo page.
- Video < 3 min, public on YouTube, showing it running. No third-party trademarks or logos (no AI-vendor or distro
  branding on screen) and no copyrighted music.
- Build/run instructions naming the QNX version, the target (QEMU x86_64) and the toolchain.
- Reading QNX samples and docs is fine; no code pasted from samples, tutorials or wikis.

### Prior art we must clearly differ from
QNX's own 2026 H1 catalog lists **moco** (a deterministic safety layer between an untrusted AI and robot motors) and
**AEGIS** (a QNX safety decision engine), both honorable mentions. Those are **runtime safety layers**. We are the
**test lab that grades safety layers and controllers**. The reference supervisor stays small (target < 300 lines of
C); the lab is the product.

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

### Fault suite
| # | Fault | Injected how | Core or stretch |
|---|---|---|---|
| F1 | Person steps into the path | Scenario script moves a person into the lidar's view | Core |
| F2 | Controller crash | `SIGKILL` the controller; `/dev/sim/motor` sees the disconnect | Core |
| F3 | Controller freeze | `SIGSTOP` the controller; the motor's command-freshness timeout must stop the robot | Core |
| F4 | Unauthorized motor access | A rogue process launched under a restricted security type tries to open `/dev/sim/motor` for writing | Core |
| F5 | Slow log device | `/dev/sim/log` adds latency to writes (realistic slow storage) | Core (the AI scene needs it) |
| F6 | Stale lidar | `/dev/sim/lidar` stops updating its timestamp | Stretch |
| F7 | Command flood | Several sender threads hammer the controller's channel | Stretch |

### Physics (so it isn't a toy)
- Metric units; robot footprint; acceleration and braking limits; reaction delay and sensor latency in ticks.
- Stopping envelope: `d_required = v·T_reaction + v²/(2·a_brake) + margin`.
- The simulation advances on deterministic ticks, so a scenario replays identically. **Replayable scenarios do not
  mean repeatable scheduling**; the README says so.
- The motor resource manager enforces a command-expiry timeout itself, so a dead controller can't leave the robot
  moving.
- Labeled honestly as **software-in-the-loop simulation**.

### Controllers shipped
1. **reference:** a small supervisor that passes the core suite.
2. **buggy-fast:** a deliberate mutation (labeled as such) that fails F1.
3. **ai-patch:** the real output of an AI coding agent (see the AI scene), kept as committed files.
The demo shows swapping controller binaries with **no lab changes**.

### The AI scene (honest version)
1. Prompt a real coding agent: "add diagnostic logging to the controller's control loop".
2. Commit exactly what it produced: the prompt, model and version, the patch, the build output.
3. The patch passes the controller's ordinary unit tests.
4. The lab runs F1 + F5: the blocking log write inside the control loop delays braking, and the robot crosses the
   stopping boundary. FAIL, with the replay and the trace showing the controller thread blocked on the log write.
5. Feed the FAIL report to the agent; commit its fix; re-run: PASS on the full suite.
- The checker and thresholds are frozen (committed and tagged) **before** step 5. The agent never edits the lab.
- If several attempts were made, the README says so. If the agent never produces the hazard, the scene uses
  `buggy-fast` labeled as a deliberate mutation instead.

### The video's first 20 seconds
| Time | Screen |
|---|---|
| 0-5 s | The robot heads down the aisle; a person steps out. Caption: "AI just rewrote this robot's code." |
| 5-10 s | The robot brakes too late and crosses the red stopping line. "FAIL: braked 0.4 m too late." |
| 10-15 s | The replay jumps to the exact moment and line of code: a log write blocked the control loop. |
| 15-20 s | "This is a crash-test lab for robot software. It runs on QNX, before code goes near a real robot." |

## 3. Architecture
| Part | Where | Role |
|---|---|---|
| `simd` | QNX target | Physics and world; owns `/dev/sim/motor`, `/dev/sim/lidar`, `/dev/sim/log` (resource managers) |
| controller under test | QNX target | Any binary that speaks the device contract |
| `runner` | QNX target | Runs a scenario: launches the controller, injects faults on schedule, records ticks |
| `checker` | QNX target + host | Independent rules evaluated on recorded plant state, not on controller messages |
| trace capture | QNX target | `tracelogger` around each run; decoded with QNX's `traceprinter` / trace parser library, not a custom binary parser |
| `lab` CLI + dashboard | Host (Linux/WSL) | `lab run <controller> <scenario>`; report (Markdown + JSON) and replay (simple 2D aisle view + timeline) |

QNX-specific features (each confirmed in T-01 before relying on it): resource managers (`resmgr_attach`, `iofunc`),
native message passing and pulses, disconnect pulses and `procmgr_event_notify`, security types and policies
(compiled at image build, processes launched under a type), `tracelogger` with the instrumented kernel,
`SCHED_FIFO` priorities. **Not used:** APS (unsupported in QNX 8.0), the hypervisor, any QNX vs Linux comparison.

Facts already checked: priority inheritance is the default on QNX channels; `_NTO_CHF_FIXED_PRIORITY` disables it
(ChannelCreate docs). A single synchronous sender blocks until replied, so F7 needs multiple senders.

## 4. Rules for every card
- Never overclaim. Measured numbers with their conditions ("in QEMU on a laptop"). No "guaranteed", "certified",
  "safe" or "real-time guarantee" in user-facing text. Don't say robot software isn't tested today; say what this
  makes easy.
- Verdict words are PASS / FAIL / INCONCLUSIVE only. A dynamic test proves nothing in general, so never "PROVEN" or
  "verified". INCONCLUSIVE is expected to be common; don't tune it away.
- Every timing result is stated as "in emulation, under these assumptions", followed by the assumption list (QEMU
  version, host, tick length, reaction delay, sensor latency, braking limit). Example: "missed the braking deadline
  in emulation by 0.4 m under the assumptions below", never "QNX would have crashed".
- The checker judges plant motion only. Missing evidence → INCONCLUSIVE.
- Thresholds and the checker are frozen before any controller fix they judge.
- Fail closed everywhere: stale data, a lost lease or a dead controller → the robot stops.
- The user approves every push, spend and the submission. Keys only from the environment; never in logs, the repo or
  the screen; agents never read `.env`.
- Tests are never weakened to pass.

## 5. Schedule
| Week | Dates | Goal | Checkpoint |
|---|---|---|---|
| 1 | Nov 9-15 | T-01: QNX in QEMU, feature checks, `/dev/sim/motor` with command expiry | Go/no-go on features by Nov 15 |
| 2 | Nov 16-22 | `simd` physics + lidar + log device, runner, F1-F3, reference controller | F1-F3 PASS/FAIL correctly on reference and buggy-fast |
| 3 | Nov 23-29 | Checker + report, F4-F5, trace capture, host CLI, the AI scene recorded | Full core suite end to end |
| 4 | Nov 30-Dec 6 | Dashboard replay, README, tutorial, reviews | Feature freeze Dec 6 |
| 5 | Dec 7-13 | Film, edit, final checks, submit | Submitted by Dec 13 |

**Cut list (in order):** stretch faults F6-F7 → the 2D aisle view (keep the timeline) → automatic trace
interpretation (keep downloadable traces) → the tutorial → F4. Never cut: the independent checker, INCONCLUSIVE,
command expiry, the controller swap, running on QNX 8.0.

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
