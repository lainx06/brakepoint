# Review round 5: new models on the v4.1 plan (lead, 2026-11-18)

Inputs:
- ChatGPT (Astra 6.2, deep research): a full review plus a chat summary of the same content;
- Gemini (Neon).
Rulings land in CONTEXT.md version 4.2 as R191-R197.

| Finding | Source | Ruling |
|---|---|---|
| The biggest gap: everything we grade is our own code, written for our contract. Test a controller we didn't write, and record what its owner decides | ChatGPT (#1), Gemini (single change) | **Accepted:** R191, the flagship evidence. The lead researches candidates (moco/AEGIS authors first); the owner does outreach. |
| R174 overclaims: allowed delays can combine so that no controller could stop and still progress | ChatGPT (#2) | **Accepted:** R192, a feasibility witness is required, else "responsibility not established" |
| "Frozen before the code existed" is untrue for controllers that predate checker-v8 | ChatGPT (#4) | **Accepted:** R193; the positioning sentence changes |
| One incident should carry the video, Devpost and first click; six features compete for 3 minutes | ChatGPT (#5) | **Accepted:** R194, replacing R190's list as the structure |
| An AI "repair" that drops logging is not a repair | ChatGPT (#4) | **Accepted:** R195. ai-patch-1 is this case. |
| Show an INCONCLUSIVE from an interrupted capture; integrity failure as its own exit code; no-move can't PASS | ChatGPT (#4) | **Accepted:** R196 |
| A general `_RESMGR_FLAG_BEFORE` legal-limits proxy for any QNX path | Gemini | **Deferred:** R197; only if the external trial needs it; qshim and Jolt already interpose |
| The 30-second opening shot list | Gemini | **Accepted as draft:** R194, with the calibration caption rule |
| BlinkFlow: biped on QNX, AI repair, contacts 1→0 | ChatGPT | **Checked by the lead.** The AI-fix scene is not novel alone. |
| Deadline Lab: contract checker, INCONCLUSIVE, minimizer, seeded defects, external adapter as future work | ChatGPT | **Unchecked:** the repo page was rate-limited for the lead. Taken as reported. |
| Recheck, Ambre, Tether, Phila, SafePulse, Latewatch, CANopy, DeltaX, rtcollector, SafeFactory | ChatGPT | **Unchecked;** recorded as reported |
| Faultline grades a simulated physical outcome too (dose error) | ChatGPT | **Accepted** as a correction to our "only we grade physical outcome" line. Our distinctions: unseen controllers, allowed-behaviour schedules, feasibility witness, kernel interval. |
| Gemini: "our lab cannot test an existing QNX binary without rewriting it" | Gemini | **True today.** R191 is the answer; a ROS 2 bridge stays out. |
