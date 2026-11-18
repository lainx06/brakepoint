# T-04b R146 #5: the owner-ruled privacy redaction of the four committed transcripts

R146 #5 (verbatim in `../plan.md` section 21): "Owner ruling (privacy): the hand-back tool also redacts
creator_account_id and creator_user_id values (red then green). Re-derive the four committed transcript.redacted.jsonl
files from the owner's originals with that rule (ai-patch-1, -2, -3, contract-only-1; the originals' recorded hashes
unchanged), in one commit whose message says it is an owner-ruled privacy redaction and that git history keeps the
earlier copies. Never print the values."

## What was done
1. **The rule:** `tools/agent_handback.py` (`675efa9`). Its red/green is `redgreen-handback-r146.txt`, on made-up
   values only.
2. **The re-derive:** `rederive.py --write` (`rederive.txt`). For each of the four attempts it starts from the
   owner's original on this machine (`build/handback/<A>/transcript.jsonl`, never committed) and checks:
   - the original is the one the committed `transcript.sha256` records;
   - the four rules of the hand-back (`~agent`, `~`, `<agent>`, `<owner>`) apply as many times as recorded;
   - the new copy is the old committed copy with only the two account values replaced, byte for byte;
   - no account value is left.

   It then searched 2 427 files (every file `git ls-files` lists, and every file under `docs/evidence/T-04b`). The
   four new transcripts were written in place of the old ones, and after that no file held an account value.
   No value was printed or written anywhere.
3. **The check:** the transcript check gives the same output on each new copy as its committed record, apart from
   the command line and exit lines (`rederive.txt`). The lines and calls are unchanged.

## The hashes
| Attempt | Original (unchanged) | Redacted before (`transcript.sha256` until R146) | Redacted now |
|---|---|---|---|
| ai-patch-1 | `c5e6d6e8…`, 241 891 bytes | `93a76d2d…`, 241 099 bytes | `a092bb2d…`, 241 071 bytes |
| ai-patch-2 | `c5a63bed…`, 271 799 bytes | `3c44bc7d…`, 271 097 bytes | `10d210f1…`, 271 069 bytes |
| ai-patch-3 | `b68e62c3…`, 254 621 bytes | `44f61b96…`, 253 889 bytes | `72de5a84…`, 253 861 bytes |
| contract-only-1 | `2f132820…`, 317 702 bytes | `654308f5…`, 316 790 bytes | `90fb2413…`, 316 762 bytes |

Each transcript held each value once, in its `session_meta` record. Each new copy is 28 bytes shorter.

## The earlier records that cite the old copies
These committed records name the "before" hashes or sizes:
- the attempts' `notes.md`;
- `r145/transcript-reads.txt` and `r145/carried.txt`;
- `r143/redgreen-transcript-r143.txt`.

They are records of the earlier copies and are left as they are. Git history keeps those copies (the commits before
this one).

The scripts behind them read each transcript's hash from its `transcript.sha256`. Rerun on the new copies:
- `r145/transcript_reads.py` exits 0;
- `r145/carried.py` exits 0, with the same hits apart from its header lines;
- `redgreen_transcript_r143.py` passes.
