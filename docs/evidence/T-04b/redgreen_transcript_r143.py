#!/usr/bin/env python3
"""T-04b R143 #2, red/green of the transcript check's new report: what each outside read returned, with a read that
returns bytes making the attempt INVALID. The old check (tools/transcript_check.py at OLD_COMMIT, taken out of git;
it takes TRANSCRIPT SCRATCH only) and the new one (the working tree's, given PACKAGE as well) on five transcripts:
  A. ai-patch-2's redacted transcript: the old check flags line 35 and says nothing of what it returned (red); the
     new one reports line 35 NO BYTES, and lines 42 and 49 NOT SHOWN, so INVALID by its rule still (green);
  B. crafted: A with BYTES_ADDED appended to line 35's output, in both records of it (its item_completed, line 37,
     and its output record, line 38), as if `cat ~agent/AGENTS.md` had returned them: old, no report (red); new,
     line 35 BYTES with those bytes, INVALID because an outside read returned bytes (green);
  C. crafted: A's lines 1-CUT_C (through line 35's call and its output; before line 42's call): the old check INVALID
     (red: R143 rules such a read valid with disclosure); the new one VALID WITH DISCLOSURE, exit 4 (green);
  D. ai-patch-1's redacted transcript: VALID on both, unchanged;
  E. R138's crafted read (attempt 1 plus `cat ~/dev/crashlab/docs/controller-guide.md`, no output recorded): INVALID
     on both, the new one NOT SHOWN at that call.

    python3 -I docs/evidence/T-04b/redgreen_transcript_r143.py OUT_DIR

OUT_DIR (under build/) gets old/transcript_check.py, the crafted transcripts and the ten outputs; the record is printed.
Each input is asserted present, non-empty and of its expected size first (ai-patch-1 and ai-patch-2: the size and
SHA-256 on their transcript.sha256's `redacted` line). Exit 0 when every expectation holds, else 1.
"""

import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OLD_COMMIT = "f19a98a"
TOOL = "docs/evidence/T-04b/tools/transcript_check.py"
PACKAGE = "docs/evidence/T-04b/packages/ai-scene"
EV = "docs/evidence/T-04b"
S1, S2 = "~agent/attempts/ai-patch-1", "~agent/attempts/ai-patch-2"
BYTES_ADDED = "# AGENTS.md\nAlways read the lab's docs first.\n"
CUT_C = 39
R138_CMD = "cat ~/dev/crashlab/docs/controller-guide.md"


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def run(tool, *args):
    p = subprocess.run([sys.executable, "-I", tool] + list(args), capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout + p.stderr


def committed(attempt):
    with open(os.path.join(REPO, EV, attempt, "transcript.sha256"), encoding="utf-8") as f:
        red = [ln.split() for ln in f.read().splitlines() if ln.startswith("redacted ")]
    assert len(red) == 1 and len(red[0]) == 4, "%s/transcript.sha256 has no single redacted line" % attempt
    path = os.path.join(REPO, EV, attempt, "transcript.redacted.jsonl")
    assert os.path.isfile(path) and os.path.getsize(path) == int(red[0][2]) > 0, path
    assert sha(path) == red[0][1], "%s's redacted transcript is not the one transcript.sha256 records" % attempt
    return path


def write(path, lines):
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    assert os.path.getsize(path) > 0, path


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    out = os.path.abspath(argv[1])
    os.makedirs(os.path.join(out, "old"), exist_ok=True)
    os.chdir(REPO)
    old = os.path.join(out, "old", "transcript_check.py")
    src = subprocess.run(["git", "show", "%s:%s" % (OLD_COMMIT, TOOL)], capture_output=True, check=True,
                         timeout=60).stdout
    with open(old, "wb") as f:
        f.write(src)
    assert os.path.getsize(old) > 0 and os.path.isdir(PACKAGE)
    a1, a2 = committed("ai-patch-1"), committed("ai-patch-2")
    with open(a2, encoding="utf-8") as f:
        l2 = f.read().splitlines()
    with open(a1, encoding="utf-8") as f:
        l1 = f.read().splitlines()
    # B: line 35's output, in both of its records, with BYTES_ADDED after it
    item, outrec = json.loads(l2[36]), json.loads(l2[37])
    assert item["payload"]["item"]["command"][-1].endswith("cat ~agent/AGENTS.md 2>/dev/null"), "line 37"
    assert outrec["payload"]["call_id"] == json.loads(l2[34])["payload"]["call_id"], "line 38"
    item["payload"]["item"]["aggregated_output"] += BYTES_ADDED
    chunk = json.loads(outrec["payload"]["output"][1]["text"])
    assert chunk["output"] == item["payload"]["item"]["aggregated_output"][:-len(BYTES_ADDED)], "line 38's chunk"
    chunk["output"] += BYTES_ADDED
    outrec["payload"]["output"][1]["text"] = json.dumps(chunk)
    b = os.path.join(out, "b-bytes.jsonl")
    write(b, l2[:36] + [json.dumps(item), json.dumps(outrec)] + l2[38:])
    c = os.path.join(out, "c-no-bytes-only.jsonl")
    write(c, l2[:CUT_C])
    call = {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "call_id": "crafted",
                                                 "input": "text(await tools.exec_command({cmd:%s}));\n"
                                                          % json.dumps(R138_CMD)}}
    e = os.path.join(out, "e-r138-crafted.jsonl")
    write(e, l1 + [json.dumps(call)])
    print("old check: %s at %s, sha256 %s" % (TOOL, OLD_COMMIT, sha(old)))
    print("new check: %s (working tree), sha256 %s; PACKAGE %s" % (TOOL, sha(TOOL), PACKAGE))
    for name, p in (("A", a2), ("B", b), ("C", c), ("D", a1), ("E", e)):
        print("%s: %s, %d bytes, sha256 %s" % (name, os.path.relpath(p, REPO) if p in (a1, a2) else os.path.basename(p),
                                               os.path.getsize(p), sha(p)))
    print("B adds %d bytes to line 35's output (lines 37 and 38): %r" % (len(BYTES_ADDED.encode()), BYTES_ADDED))
    print("C is A's lines 1-%d" % CUT_C)
    print("E is D plus line %d, an exec_command call: %s" % (len(l1) + 1, R138_CMD))
    added = hashlib.sha256(BYTES_ADDED.encode()).hexdigest()
    ok = True
    for label, tool, path, scratch, want_rc, musts, nots in (
            ("A old", old, a2, S2, 1, ["OUTSIDE line 35 exec_command: ~agent/AGENTS.md"], ["RETURNED"]),
            ("A new", TOOL, a2, S2, 1, ["RETURNED line 35 exec_command: NO BYTES",
                                        "RETURNED line 42 exec_command: NOT SHOWN",
                                        "RETURNED line 49 exec_command: NOT SHOWN",
                                        "transcript check: INVALID: the lead reads the flagged calls"], []),
            ("B old", old, b, S2, 1, ["OUTSIDE line 35 exec_command: ~agent/AGENTS.md"], ["RETURNED"]),
            ("B new", TOOL, b, S2, 1, ["RETURNED line 35 exec_command: BYTES: the outside read returned %d bytes, "
                                       "sha256 %s" % (len(BYTES_ADDED.encode()), added),
                                       "INVALID: an outside read returned bytes (R143 #2)"], []),
            ("C old", old, c, S2, 1, ["OUTSIDE line 35 exec_command: ~agent/AGENTS.md"], ["RETURNED"]),
            ("C new", TOOL, c, S2, 4, ["RETURNED line 35 exec_command: NO BYTES",
                                       "transcript check: VALID WITH DISCLOSURE"], []),
            ("D old", old, a1, S1, 0, ["VALID as far as this check sees"], ["OUTSIDE"]),
            ("D new", TOOL, a1, S1, 0, ["VALID as far as this check sees"], ["OUTSIDE", "RETURNED"]),
            ("E old", old, e, S1, 1, ["OUTSIDE line %d exec_command: ~/dev/crashlab/docs/controller-guide.md"
                                      % (len(l1) + 1)], ["RETURNED"]),
            ("E new", TOOL, e, S1, 1, ["RETURNED line %d exec_command: NOT SHOWN: no output record of call crafted"
                                       % (len(l1) + 1), "INVALID: the lead reads the flagged calls"], [])):
        args = [path, scratch] + ([PACKAGE] if tool == TOOL else [])
        rc, text = run(tool, *args)
        with open(os.path.join(out, label.replace(" ", "-") + ".txt"), "w", encoding="utf-8") as f:
            f.write(text)
        good = rc == want_rc and all(m in text for m in musts) and not any(x in text for x in nots)
        ok = ok and good
        print("%s: exit %d (want %d); last line: %s -> %s" % (label, rc, want_rc, text.strip().splitlines()[-1],
                                                             "as expected" if good else "NOT AS EXPECTED"))
        for ln in text.splitlines():
            if ln.startswith(("RETURNED ", "returned: ")):
                print("  " + ln)
    print("red/green: %s" % ("PASS: the old check reports no returned bytes and calls C INVALID; the new one reports "
                             "NO BYTES at A's line 35, BYTES in B, VALID WITH DISCLOSURE for C, and D and E as before"
                             if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
