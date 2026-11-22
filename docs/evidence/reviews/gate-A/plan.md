# Gate A plan (R224, lead, 2026-11-22)
Repo path: `docs/evidence/reviews/gate-A/plan.md`. Gate A is due Nov 29 (WORKFLOW Review gates). Its scope: trust
boundaries (checker independence, device contract, fault injection, secpol), the open Gate A list, the T-04d round
(T-04d R201), S01-2 (S-01 R215) and the P-01 loop tools. Three parts; findings are triaged in
`docs/evidence/reviews/gate-A/triage.md` (R225 onward).

## Part 1: the Codex round `gateA-r1`
- **Reviewer:** Codex, Daybreak Blue at xhigh (WORKFLOW), through `tools/loop/review.sh` (P-01).
- **Commit:** the owner's commit that adds this file, R223 and `codex-prompt.md`. Round name `gateA-r1`; never reused.
- **Prompt:** `docs/evidence/reviews/gate-A/codex-prompt.md`. Targets, in priority order:
  - A. the checker and the run gate (T-04d: run gate, decoder, markers), with S01-2;
  - B. the P-01 loop tools and hooks;
  - C. the device contract, fault injection and secpol (reading plus host tests; QNX-only attacks come back as
    "needs a QNX run");
  - D. the open Gate A list: the Makefile's unpinned tool lookups (`git`, `python3`, `sha256sum`, `qcc`), the SDP's
    `make` on PATH (T-01b R28, R29), the Makefile's git calls following replace refs (T-02 R44);
  - E. the S-01 numbers: each number in R217, R220 and `a1-record-replay.md` against `readout-1c.txt` and
    `readout-1d.txt`.
- **Output:** review.sh keeps Codex's final message as `docs/evidence/reviews/raw/gateA-r1/codex-last-message.txt`.
  The prompt asks for the whole report in that message. The owner commits the raw folder; the lead reads it through
  the mirror.
- **Only confirmed findings count:** the attack ran and showed the bad result. A suspicion is triaged as one.
- **Before the round (recommended, owner):** remove the real repo from Codex's trusted folders in
  `~/.codex/config.toml` (open since P-01).

## Part 2: Gemini top-issues (manual, through the app)
- **Reviewer:** Gemini, the owner's "Argon" setting (WORKFLOW). The Gemini CLI is not installed, so review.sh is not
  used.
- **Files** (from the mirror folder, at the same commit as part 1): `README.md`, `docs/CONTEXT.md`,
  `docs/device-contract.md`, `docs/checker-rules.md`, `docs/isolation.md`, `docs/trace-format.md`,
  `docs/scenario-format.md`, `docs/controller-guide.md`.
- **Prompt (the owner pastes it as is):**
  > You are reviewing a QNX Global Hackathon entry, Crash-Test Lab: a QNX 8.0 test lab that runs robot controller
  > programs against a simulated robot in QEMU, injects faults with QNX mechanisms, and has a separate frozen checker
  > that judges the robot's recorded motion as PASS, FAIL or INCONCLUSIVE. Read only the attached files. Return the
  > top 10 issues, ranked by how much each would hurt the entry with judges or weaken a verdict. For each: the file
  > and line, what is wrong, and why it matters. Focus on trust boundaries (is the checker independent of what it
  > judges; can a controller or the lab change the evidence; can missing evidence produce a PASS), contradictions
  > between documents, and claims a judge could not check. No style comments. Do not invent file names, flags or
  > QNX behaviour; if unsure, say "unsure".
- **Return:** the owner saves Gemini's reply, unedited, as `C:\Users\Lain\crashlab-mirror\_handoff\gateA-gemini.md`
  and says "check".
- Gemini got a QNX flag backwards on this project before (WORKFLOW lessons): every claim is fact-checked.

## Part 3: the first competitor sweep (R210)
- **Who:** the lead, with web search, in a fresh lead conversation on Nov 28 or 29.
- **Covers:** GitHub repos naming the QNX Global Hackathon, and the `qnx` topic sorted by recent updates; Devpost
  project pages naming the event; the organiser's Reddit thread; every tracked rival (CONTEXT §1 and round 5:
  moco, AEGIS, qshim, Split Loop, qsentry, Faultline, Blueprint, Jolt, GENESIS RT, deadline-ci, qnx-trace-studio,
  Timeslice, QNX Test Farm, BlinkFlow, Deadline Lab, Recheck, Ambre, Tether, Phila, SafePulse, Latewatch, CANopy,
  DeltaX, rtcollector, SafeFactory).
- **Record:** `docs/evidence/competition/watch.md` (new): date, what's new or changed, a threat rating, our response.
  Every rival claim is marked as the rival's own description. A page the lead can't reach is recorded as "not
  reached", never guessed; the owner can open it instead.
- **Responses** follow R210: before the final freeze, a planned feature or test through a card; never copying.

## Gate A closes when
1. every Codex and Gemini item has a triage line (accepted / rejected / ruling) in `triage.md`;
2. every confirmed finding has a card, a spec-card item, or a ruling that defers it with a reason;
3. `watch.md` has its first entry;
4. the owner commits and pushes.
