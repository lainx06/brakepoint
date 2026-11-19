# Review round 4: the v1.0 plan reviewed (lead, 2026-11-18)

Inputs:
- DeepSeek (QNX correctness; the same answer was attached twice);
- ChatGPT (build order and risks);
- Gemini (judge scores and feature visibility).
Claude incognito: not run.

Rulings land in CONTEXT.md version 4.1 as R183-R190.

## DeepSeek: nothing technically wrong
It confirmed deferred replies, the fixed-priority channel, HAM on 8.0 and the REPLY-state trace events, all against
QNX 8.0 docs.

| Point | Ruling |
|---|---|
| F7: "simd keeps ticking" holds only when the hog's priority is below simd's | **Accepted:** R183, fault table |
| `ham` must be started and configured by the lab | **Accepted:** R183, fault table; the README says how |
| The explain card itself carries "the trace shows the mechanism; the link to distance is first-order" | **Accepted:** R183 |
| No whole-machine rewind claim before S-01 passes | **Already the rule** |

## ChatGPT: freeze only after a full rehearsal
| Finding | Ruling |
|---|---|
| A spec freeze first: rule applicability, evidence, precedence, INCONCLUSIVE semantics; K4 vs faults; F8 windows | **Accepted:** R184 |
| Calibrate the timing gate on real runs (trace on and off) | **Accepted:** R184, R186 |
| K5/K6 observation boundaries; doubts must be closable from pre-freeze records | **Accepted:** R184 |
| Yes/no rules get discrete outcomes, not invented margins | **Accepted:** R185 |
| Micro-experiments before building | **Accepted:** R186 (card S-02) |
| Test what the engines need before the freeze; build them after | **Accepted:** R187 |
| The working command before measurements; the codelab before the human test | **Accepted:** §5 steps 8-9 |
| A full dress rehearsal before the freeze | **Accepted:** R187 |
| Keep calibration and discovery separate; include a known legal-behaviour failure | **Accepted:** R188 (`logblock`) |
| Version the contract text when reworded | **Accepted:** R189 |
| The round-3 triage said "contract v2" | **Accepted:** corrected to version 5 |

## Gemini: 9 / 8 / 8 / 9 if fully built
| Point | Ruling |
|---|---|
| The video risks overload; a ranking of the features by visibility | **Accepted:** R190 (six things carry the video) |
| Real hardware; hosted CI | **Out** (R182; cost; licence question with QNX) |
| Only a synthetic workload; a ROS 2 bridge | **Out.** The README explains how a team adapts the pattern. |
| secpol depth vs Blueprint | **Decided after S-01** (fault-path secpol, if the SDP has the tools) |
| No priority-inheritance showcase | **Rejected:** simd's fixed priority is a design choice that keeps the plant independent of clients; the README states it |
| A live run view; an agent (MCP) interface | **Owner decisions** |
| MCAP is invisible in the video | **Accepted as is:** it stays in the README |
