# External acceptance trial (R191): candidates and outreach (lead, 2026-11-18)

Goal: run the frozen lab on a motion or safety controller **we didn't write**, with its owners' consent, and publish
the result and what they decided, whatever the verdict.

## Candidates (checked on their own pages, 2026-11-18)
| # | Project | What it is | Fit with our lab | Code | Status |
|---|---|---|---|---|---|
| 1 | **moco / SafeGuard** (cuHacking 7, Honourable Mention in QNX's 2026 H1 blog) | "A deterministic safety layer between an untrusted AI and a robot's motors". C99, contracts-first: separation geometry, push-away field, a **stopping-distance gate**, PID, jerk limiter, **simulated motor**, a supervisor with six ordered rules | **Best fit.** It does exactly what our plant tests: decide in time whether a full stop fits. It sits between a planner and the motor, so our reference controller can be the planner and moco the layer in front of `/dev/sim/motor`. A lab-side adapter is likely: its motor output to our motor write, our lidar to its person input. | No public repo or licence found | Team on Devpost: Evan Hu, Caleb Chin, Ray Tan, Isabella Deng. https://devpost.com/software/gg-6zqrfd |
| 2 | **GUARD** (current entrant, Robotics & Medical) | A runtime supervisor for a simulated AMR: checks stopping distance, stale maps and zones, grants short leases; a separate gate stops the robot when a lease expires | **Very good fit** (an AMR, stopping distance, leases). A live entrant in another category: **only with explicit written consent**, and only if they want the evidence for their own entry too | Public: github.com/Tauwho/GUARD (licence not checked) | Contact by a GitHub issue |
| 3 | **AEGIS** (cuHacking 7, Honourable Mention) | A zone interlock: a person crosses a boundary without PPE, the safety process (C++, about 400 lines) cuts a machine-enable relay | **Weaker fit.** It doesn't steer motion; it would grade "did the interlock stop the machine before contact". It needs an adapter from our lidar to its detection input and from its relay to motor enable. | Public: https://github.com/GautamTalksDev/AEGIS (licence not checked: GitHub was rate-limited for the lead) | Team: Rayyan Omar, Adam Jemmali, Abdel El Sayed, Gautam Khosla |
| 4 | **QNX SafeStop Teleop** (current entrant) | A phone drives a simulated differential-drive base (`simplant`, 200 Hz). `teleopd` (C) has a SCHED_FIFO 50 control thread with a 150 ms heartbeat deadline, then SAFE_STOP with a ramp to zero; E-STOP; plant calls with a 5 ms timeout; HAM restarts the plant; `/dev/teleop` resource manager | **Good fit.** Our simd replaces `simplant`, and a lab driver plays the operator. Tests: lost heartbeat, slow plant replies within limits, a frozen controller. A live entrant: consent only | Public: https://github.com/Akar-Samudra-Artifisial/qnx-safestop-teleop (licence not checked) | Team: Bayu Trisnapati, Fandy Rahmat Saputra |
| - | SafeFactory (current entrant) | Forklift auto-brake, C, separate processes | Thin page, no repo, no licence | None found | Skip unless the author shares code |
| - | Reactive-Keeper | A Python goalkeeper simulation; no actuators described | Not a fit | - | - |

**GUARD said yes (2026-11-19)**, on the GitHub decision issue in Tauwho/GUARD: "you can proceed with your test using
our gates. Also feel free to publish the results and tag us as well!" The owner saves the issue URL and a screenshot
into `docs/evidence/external/guard-consent.md` when the trial card starts.
- GUARD's README (checked 2026-11-19) names six processes: planner, supervisor, gate, simulator, bridge, guardctl.
  The frozen interface is `contracts-v1.2` (`INTERFACES.md`); the demo was recorded from `v1.0-rc1`; it has its own
  simulator (`process-sim`) and no real actuators.
- **The likely seam:** replace GUARD's simulator with a lab-side adapter backed by simd. Their planner, supervisor and
  gate stay unchanged; the gate's motion output goes to our motor, and our lidar becomes their measured clearance. To
  confirm from `INTERFACES.md` before any card.

**Outreach sent 2026-11-18** (moco, GUARD, SafeStop Teleop, AEGIS). **Owner's fallback rule:** if none agrees, use
permissively licensed open-source code that needs no approval (MIT, BSD or Apache, outside the contest), with credit
and its licence kept. Code from live entrants is never used without consent, even when MIT-licensed (GUARD is MIT).
Open-source controllers outside hackathons: not yet searched. That is the next research step if 1-3 don't work out.

## Rules for the trial (R191, R192, R193)
- Consent first, in writing, including agreement that the result is published whatever it is.
- **Withdrawal is allowed until the freeze manifest is committed, not after**, so we can't be accused of picking
  results.
- Any adapter is ours, published, with a nominal run showing it behaves the same. Their control logic is unchanged and
  named by file and hash.
- They see the report before we publish it, and their decision ("we changed X", "no change needed") is quoted with
  permission.
- Wording: "frozen before this evaluation". A FAIL under allowed device behaviour counts against them only with a
  feasibility witness (R192).

## Outreach message (draft; the owner sends it and edits freely)
> Subject: Would you let us crash-test [moco / GUARD / AEGIS] in our QNX lab?
>
> Hi [names], I'm Adnan, building a QNX 8.0 test lab for robot control software for the QNX Global Hackathon. It
> runs controllers in an emulated robot on QNX, throws realistic trouble at them (a person stepping out, a frozen
> process, a slow device), and a separate, frozen checker grades what the robot actually did, with the QNX kernel
> trace showing why.
>
> I'd love to test [project] in it: your code unchanged, with any glue on our side and published. You'd see the full
> report before anything is public, and we'd publish the result whatever it shows, with credit to you and a link to
> your project. If it finds something, you'd get the exact replay and kernel trace to reproduce it.
>
> Would you be open to it? If so, which repo or revision should we use, and under what licence?
> Thanks, Adnan
