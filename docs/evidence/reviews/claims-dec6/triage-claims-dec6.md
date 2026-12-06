# Claims review, Dec 6: triage (R376)

Lead, 2026-12-06. Reviewers: Gemini, DeepSeek, Claude (incognito), ChatGPT, each given only `review-prompt-dec6.md`
and `review-packet-dec6.md` (CONTEXT R310 item 5; WORKFLOW rule 3). Their answers, as pasted by the owner, are the raw
record (`claims-<reviewer>.md`, committed beside this file). Every finding below was checked against a repository
file or a primary source before ruling; only confirmed findings count. Labels: **accepted**, **accepted in part**,
**already planned** (the fix exists in an approved card or CONTEXT; the packet did not show it), **rejected**.

Scores given (TI / Design / Impact / Innovation): Gemini 8/6/6/7, DeepSeek 7/5/6/7, Claude 8/5/5/6, ChatGPT 8/7/6/8.
All four pass Stage One.

## 1. The lead's own errors
- **E1. The review prompt said features stop at the Dec 9 freeze.** Wrong. The freeze is checker-v8 with LAB_FREEZE-4
  (R176). The host commands are engines around the frozen lab, built after it and changing no lab or checker file
  (R177; CONTEXT section 5 step 8; the Dec 10 row). Three reviewers ranked a "freeze conflict" first because of my
  sentence. Fix: the architecture page says "the lab and the checker freeze on Dec 9; the host commands, which read
  records and change neither, follow on Dec 10".
- **E2. The video draft does not open with AI-written code**, against R310 item 3 (owner-approved). The script's own
  header says it should. Fix in C3 below.

## 2. Findings that change wording (README, video, codelab, market case cards)
| # | Finding (who) | Check | Ruling |
|---|---|---|---|
| C1 | "Any controller ... runs unchanged" overclaims (all four) | Only a controller written to the device contract runs unchanged (`docs/device-contract.md`) | **Accepted.** Everywhere: "a controller written to the lab's device contract runs here as the same binary, with no test code inside it". The video shows the same binary hash in both runs once |
| C2 | "QNX's kernel trace explains every failure" (all four) | Explanations exist only for traced FAILs (R177 explain) | **Accepted.** "For each failure, QNX's kernel trace shows what the control loop was doing" |
| C3 | The AI result reads as a checker miss; the cause involves the lab's policy (Claude, ChatGPT, Gemini) | `docs/evidence/T-04b/report.md:28`: ai-patch-1's connect to the pipe manager was refused (EPERM, the security policy); its code ignored the refusal, so its logging never reached `/dev/sim/log`. Open item: that the connect is `pipe()`'s is UNVERIFIED (`open-items.md:25`). ai-patch-2: a background log thread with a bounded queue that drops when full; it opened the log device in every row (`report.md:29`) | **Accepted.** Say what happened: both versions passed the driving rules, which judge motion only; one version's logging was refused by the system, the code ignored the refusal and the requested feature silently disappeared; the lab's device records showed it. ai-patch-2: "kept logging on a separate thread; it drops entries when its queue is full". Both re-run under checker-v8 before use (already in the script's open items). Opening: per R310 item 3, the video opens with AI-written code. If the AI campaign (R178) yields an F5 FAIL, that run is the opening pair; otherwise the opening is the AI logging pair and the slow-log pair follows, labelled "the lab's example controller" |
| C4 | "Frozen" collides with "freezes"; "lease", "process group", "R352", "CONTEXT §6", "committed runs" are jargon or internal (all four) | Confirmed in the packet | **Accepted.** "A checker locked before the test" (defined once); F3: "the controller is paused; the motor stops itself when commands stop arriving"; no R/T/CONTEXT tags in public text |
| C5 | The first screen is too long; the fault table's "QNX mechanism" column pads (Gemini, Claude, ChatGPT) | Confirmed: F1, F6 and F7 are not QNX-specific mechanisms | **Accepted.** First screen: name, one sentence, the hero, a two-sentence finding with "in emulation", the verify command. The table moves below, its column renamed "How the lab does it", with the QNX-native parts (resource managers, security policy, HAM, kernel trace) named |
| C6 | "Too late", "cycles", "before the robot would have needed it" are unclear or unbacked (all four) | K2's FAIL sentence "the robot braked S m too late" is computed from records (`docs/checker-rules.md:418`); K8 is `c <= R_regain`; T-07b measured ticks, not CPU cycles | **Accepted in part.** "Too late" may be said only as K2's sentence for that run, beside a timeline marking the log wait, the last accepted motor command and contact. Every number is said in metres or milliseconds; F8: "the restarted controller took the motor back X ms before the stopping rule's deadline (K8)", with the run count |
| C7 | "Re-checked on any Linux computer" / "every result" / "a changed byte is caught" (all four) | `verify.sh` re-checks committed records against a git tag; it does not re-run QNX. Editing records and the tag together would pass. CONTEXT line 49 forbids third-party trademarks in the video | **Accepted.** "Every published verdict can be re-checked from the saved records, no QNX needed"; the narration names no third-party product (no "Linux", no "QEMU"); terminal banners checked at the cut. "Edit one byte of a published result and the check refuses it" stays, with A2 below |
| C8 | "What the robot actually did" reads as a real robot (Gemini, Claude, ChatGPT) | Confirmed | **Accepted.** "The simulated robot" on first use in each document |
| C9 | "The log disk is slow" suggests storage was measured (ChatGPT, Claude) | F5 delays the log device's replies | **Accepted.** "The log device answers slowly" |
| C10 | The codelab's first run is 1D while the video is 2D; step 7 can find nothing if the reader's step 6 passes (all, ChatGPT) | Confirmed in the outline | **Accepted.** One world in the codelab, chosen at the codelab card after a fact check that a first controller can drive the 2D plan (UNVERIFIED). Step 7 inspects the committed failing example when the reader's run passes |
| C11 | The video never shows the product being used (Claude) | Confirmed | **Accepted.** 2:25-2:40 becomes `grade` on a controller producing the report card; the tamper point moves into the closing line |
| C12 | "Moments that cause accidents" / "a verdict a reviewer can trust" (Claude, ChatGPT, DeepSeek) | No incident data cited | **Accepted.** "Faults that can put a person at risk"; "a verdict a reviewer can re-check" |

## 3. The market case
| # | Finding | Check | Ruling |
|---|---|---|---|
| M1 | Afzal: version mismatch; "the main way" overstates (ChatGPT, Claude) | arXiv 2004.07368 (v1, Apr 2020): 82 developers, 85%, 10 challenges, field testing "manual, and widely used". The ICST 2021 paper is titled "Simulation for Robotics Test Automation: Developer Perspectives" and reports 84% | **Accepted.** Cite the ICST 2021 paper (84%) and say field testing is widely used, not "the main way" |
| M2 | García 82.1% unverified (Claude) | arXiv 2006.10608, section 4.5: "the most common source of data for testing is simulation (82.1%)"; 156 respondents | **Rejected** (the figure holds); cite the section |
| M3 | "Simulators rarely test the OS side" is unsourced (all four) | No source in the packet | **Accepted.** Say it as the lab's own aim: "the surveys above do not cover operating-system faults; this lab tests those" |
| M4 | "More of their code is written with AI coding agents" is unsourced (Claude, DeepSeek, ChatGPT, Gemini) | No source | **Accepted.** Removed; the market case describes our own AI-agent runs instead |
| M5 | Two market figures measure different things; MarketsandMarkets unverified (ChatGPT, Claude) | Interact Analysis 15.6% a year in shipments confirmed by two reviewers and the lead's earlier check | **Accepted.** Keep Interact Analysis only |
| M6 | "The external trials are the first outside use" (all four) | No trial has run (`docs/evidence/external/` holds candidates and notes only) | **Accepted.** See section 5 |
| M7 | Licence wording makes the MIT tool sound unusable (Gemini, ChatGPT) | Confirmed | **Accepted.** "The lab's code is MIT-licensed. It runs on QNX SDP 8.0 under QNX's free non-commercial licence; a company would use its own commercial QNX licence." Expand AMR once |

## 4. Additions
| # | Proposal | Ruling |
|---|---|---|
| P1 | "A never-moving controller could pass" (Claude) | **Rejected:** K4 Progress fails it (`docs/checker-rules.md:151,422`); `standstill` is in T-12's calibration set (`docs/spec-v1.md:770`) |
| P2 | Commit an INCONCLUSIVE run and a one-byte tamper case (Gemini, DeepSeek) | **Already planned:** R196 in T-12's Requirement 2.A. T-12's card adds: both are in `verify.sh`'s run list |
| P3 | Exit codes for CI (Gemini) | **Already planned** (R180: 0 PASS, 1 FAIL, 2 INCONCLUSIVE, 3 tampered). **New, owner-approved Dec 6:** `grade` also writes a JUnit XML and a Markdown summary so a team can block a merge on FAIL or INCONCLUSIVE; in the commands card (Dec 10) |
| P4 | Anchor the evidence outside the repository (Claude) | **Owner-approved Dec 6:** the submission card posts the frozen tag's commit hash and the evidence bundle's sha256 in the README and the Devpost text |
| P5 | AI patch comparison view (Gemini) | **Owner-approved Dec 6:** folded into T-14's `diff`: each version's verdicts beside its device-use facts (log device opened, writes accepted), as facts, never as verdicts |
| P6 | AI fix-and-regrade loop (Claude) | **Already planned:** R178's repair test |
| P7 | Claim-to-evidence index (DeepSeek, ChatGPT) | **Already planned:** R180's criterion-to-evidence map and README numbers generated from evidence |
| P8 | Choose the name now (Gemini, DeepSeek) | **Owner-approved Dec 6:** the name is chosen by Dec 9; the rename card still makes the change |
| P9 | Fall back to v7 1D results if v8 slips (DeepSeek) | **Rejected:** no slip is planned for; the 1D replay fallback for the 0:00 shot already exists |

## 5. External trial
R310 item 2 planned outside trials. Owner, Dec 6: outreach may not be needed for a hackathon. Lead's view: the rules
do not require it, and all four reviewers name the lack of outside use as the main Impact gap. The planned human
codelab test (R179: a person outside the team writes a controller from the codelab alone, time to first PASS,
published whatever happens) answers most of that gap at no extra cost. Until the owner decides otherwise, no outreach is
made, and every public text says "no outside team has run it yet" until someone has.
