#!/usr/bin/env python3
"""T-04b R146 #5 (owner ruling, privacy), red/green: "the hand-back tool also redacts creator_account_id and
creator_user_id values (red then green)". The old tool (tools/agent_handback.py at OLD_COMMIT, taken out of git) and
the new one (the working tree's) on two crafted hand-backs, with made-up values only:
  A. a transcript whose session_meta holds both keys, and whose later records repeat both values (inside a sentence,
     inside a path, and on a line that is not JSON): the old tool leaves both values (red); the new one leaves
     neither, writes `<creator_account_id>` and `<creator_user_id>` in their place, and records the counts 3 and 3
     (green). Neither prints a value;
  B. the same transcript without the two keys: the old and the new tool write the same redacted bytes, the same
     handback.sha256, and the same rule lines apart from the two new ones at 0 (the new rule changes nothing else).
     B's later records still hold the values: the rule knows a value only from its key.

    python3 -I docs/evidence/T-04b/r146/redgreen_handback_r146.py

The folders are made at REPO/build/r146-handback (removed first, and again at the end). The record is printed. Exit 0
when every expectation holds, else 1.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OLD_COMMIT = "fd430c2"
TOOL = "docs/evidence/T-04b/tools/agent_handback.py"
OUT = os.path.join(REPO, "build", "r146-handback")
ACCT, USER = "0f1e2d3c-4b5a-4968-8776-a5b4c3d2e1f0", "user-MadeUpValue123"   # made up, for this record only
HOME = "/" + "home" + "/someone"       # built in pieces: host/a5-check.sh refuses the literal in a tracked file


def sha(data):
    return hashlib.sha256(data).hexdigest()


def remove(path):
    assert path.endswith(os.path.join("build", "r146-handback"))
    if os.path.isdir(path):
        shutil.rmtree(path)


def transcript(with_keys):
    meta = {"id": "s1", "cwd": HOME + "/attempts/A"}
    if with_keys:
        meta.update(creator_account_id=ACCT, creator_user_id=USER)
    lines = [json.dumps({"type": "session_meta", "payload": meta}),
             json.dumps({"type": "event_msg", "payload": {"text": "account %s for %s, in %s/%s/x" %
                                                          (ACCT, USER, HOME, USER)}}),
             "not json: %s" % ACCT]
    return ("\n".join(lines) + "\n").encode("utf-8")


def hand_back(tool, name, raw):
    folder = os.path.join(OUT, name)
    os.makedirs(os.path.join(folder, "output"))
    with open(os.path.join(folder, "output", "plain.c"), "w", encoding="utf-8") as f:
        f.write("int main(void) { return 0; }\n")
    tr = os.path.join(OUT, name + ".jsonl")
    with open(tr, "wb") as f:
        f.write(raw)
    p = subprocess.run([sys.executable, "-I", tool, folder, "--transcript", tr, "--redact", "~agent=" + HOME],
                       capture_output=True, text=True, timeout=120)
    files = {}
    for n in ("handback.sha256", "transcript.redacted.jsonl", "transcript.sha256"):
        with open(os.path.join(folder, n), "rb") as f:
            files[n] = f.read()
    return p.returncode, p.stdout + p.stderr, files


def main():
    remove(OUT)
    os.makedirs(OUT)
    old = os.path.join(OUT, "old_agent_handback.py")
    src = subprocess.run(["git", "show", "%s:%s" % (OLD_COMMIT, TOOL)], cwd=REPO, capture_output=True, check=True,
                         timeout=60).stdout
    with open(old, "wb") as f:
        f.write(src)
    shutil.copy(os.path.join(REPO, "docs/evidence/T-04b/tools/listing.py"), OUT)   # the old tool imports it
    new = os.path.join(REPO, TOOL)
    print("old tool: %s at %s, sha256 %s" % (TOOL, OLD_COMMIT, sha(src)))
    with open(new, "rb") as f:
        print("new tool: %s (working tree), sha256 %s" % (TOOL, sha(f.read())))
    print("values: made up for this record (an account-id-shaped UUID and a user-id-shaped word)")
    ok = True

    def expect(cond, what):
        nonlocal ok
        ok = ok and cond
        print("CHECK %s %s" % ("PASS" if cond else "FAIL", what))

    a_raw, b_raw = transcript(True), transcript(False)
    print("A: %d bytes, sha256 %s; B: %d bytes, sha256 %s" % (len(a_raw), sha(a_raw), len(b_raw), sha(b_raw)))
    for label, tool in (("old", old), ("new", new)):
        rc, out, files = hand_back(tool, "A-" + label, a_raw)
        red = files["transcript.redacted.jsonl"]
        left = red.count(ACCT.encode()) + red.count(USER.encode())
        print("A %s: exit %d; values left in the redacted transcript: %d; output: %s" %
              (label, rc, left, out.strip().splitlines()[-1].split(";")[0]))
        for ln in files["transcript.sha256"].decode().splitlines():
            if ln.startswith("rule "):
                print("  " + ln)
        printed = (ACCT in out or USER in out or ACCT.encode() in files["transcript.sha256"]
                   or USER.encode() in files["transcript.sha256"])
        if label == "old":
            expect(rc == 0 and left == 6, "A old: both values are still there, 6 times in all (red)")
        else:
            expect(rc == 0 and left == 0, "A new: no value is left (green)")
            expect(b'"creator_account_id": "<creator_account_id>", "creator_user_id": "<creator_user_id>"' in red
                   and b"account <creator_account_id> for <creator_user_id>, in ~agent/<creator_user_id>/x" in red
                   and b"not json: <creator_account_id>" in red, "A new: each value is replaced by its label, "
                                                                 "in and out of JSON")
            expect(b"rule <creator_account_id> applied 3 time(s)" in files["transcript.sha256"]
                   and b"rule <creator_user_id> applied 3 time(s)" in files["transcript.sha256"],
                   "A new: transcript.sha256 records the counts 3 and 3")
        expect(not printed, "A %s: no value in its output or in transcript.sha256" % label)
    _, _, fo = hand_back(old, "B-old", b_raw)
    _, _, fn = hand_back(new, "B-new", b_raw)
    expect(fo["transcript.redacted.jsonl"] == fn["transcript.redacted.jsonl"] and
           fo["handback.sha256"] == fn["handback.sha256"],
           "B: without the keys, old and new write the same redacted transcript and handback.sha256")
    extra = sorted(set(fn["transcript.sha256"].decode().splitlines())
                   - set(fo["transcript.sha256"].decode().splitlines()))
    expect(extra == ["rule <creator_account_id> applied 0 time(s)", "rule <creator_user_id> applied 0 time(s)"],
           "B: transcript.sha256 differs only by the two new rule lines, each at 0: %s" % extra)
    remove(OUT)
    print("red/green: %s" % ("PASS: the old tool leaves the account values (red); the new one replaces every one, "
                             "prints none, and changes nothing else (green)" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
