#!/usr/bin/env python3
"""T-04b R146 #5 (owner ruling, privacy): "Re-derive the four committed transcript.redacted.jsonl files from the
owner's originals with that rule (ai-patch-1, -2, -3, contract-only-1; the originals' recorded hashes unchanged) ...
Never print the values."

For each attempt, from the owner's original `build/handback/<A>/transcript.jsonl` (kept on this machine, never
committed):
  1. the original's SHA-256 and size equal the `original` line of the committed `transcript.sha256`;
  2. it is redacted with tools/agent_handback.py's own `redact()`, given the same four rules the owner gave:
     `~agent` (the agent account's home folder), `~` (the owner's home), `<agent>` (the agent account's name), `<owner>`
     (the owner's login). Each TEXT is computed here, on this machine, and never printed or written;
  3. each of those four rules is applied as many times as the committed `transcript.sha256` records;
  4. the new copy equals the committed copy with only the account values replaced by their labels, byte for byte. So
     nothing else changed;
  5. the new copy holds no account value.
Then the new `transcript.redacted.jsonl` and `transcript.sha256` are written in place of the committed ones (with
--write; without it, nothing is written). Last, every file `git ls-files` lists, and every file under
docs/evidence/T-04b, is searched for the account values: the count of files holding one is printed, never a value.

    python3 -I docs/evidence/T-04b/r146/rederive.py [--write]

Exit 0 when every check holds (and, with --write, the four pairs are written and no file holds a value), else 1.
"""

import getpass
import hashlib
import os
import pwd
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.abspath(os.path.join(HERE, ".."))
REPO = os.path.abspath(os.path.join(EV, "..", "..", ".."))
sys.path.insert(0, os.path.join(EV, "tools"))
import agent_handback  # noqa: E402

ATTEMPTS = ("ai-patch-1", "ai-patch-2", "ai-patch-3", "contract-only-1")
AGENT = "crashagent"                     # the role account named in owner-agent-steps.md


def sha(b):
    return hashlib.sha256(b).hexdigest()


def recorded(attempt):
    with open(os.path.join(EV, attempt, "transcript.sha256"), encoding="utf-8") as f:
        lines = f.read().splitlines()
    orig = [ln.split() for ln in lines if ln.startswith("original ")]
    red = [ln.split() for ln in lines if ln.startswith("redacted ")]
    rules = {}
    for ln in lines:
        if ln.startswith("rule "):
            parts = ln.split()
            rules[parts[1]] = int(parts[3])
    assert len(orig) == 1 and len(red) == 1, attempt
    return orig[0][1], int(orig[0][2]), red[0][1], int(red[0][2]), rules


def main(argv):
    write = argv[1:] == ["--write"]
    if argv[1:] not in ([], ["--write"]):
        print(__doc__)
        return 2
    texts = {"~agent": pwd.getpwnam(AGENT).pw_dir, "~": os.path.expanduser("~"), "<agent>": AGENT,
             "<owner>": getpass.getuser()}
    rules = [(label, text) for label, text in texts.items()]
    ok = True
    values = set()
    out = {}

    def expect(cond, what):
        nonlocal ok
        ok = ok and cond
        print("CHECK %s %s" % ("PASS" if cond else "FAIL", what))

    print("rules: ~agent, ~, <agent>, <owner> (their TEXT computed on this machine, not printed), then the account "
          "values (tools/agent_handback.py redact(), R146 #5)")
    for a in ATTEMPTS:
        o_sha, o_size, r_sha, r_size, r_rules = recorded(a)
        src = os.path.join(REPO, "build", "handback", a, "transcript.jsonl")
        with open(src, "rb") as f:
            raw = f.read()
        print("== %s: original build/handback/%s/transcript.jsonl" % (a, a))
        expect(len(raw) == o_size and sha(raw) == o_sha, "%s: the original is the recorded one (%d bytes, sha256 %s)"
               % (a, o_size, o_sha))
        new, counts = agent_handback.redact(raw, rules)
        counts = dict(counts)
        expect(all(counts.get(k) == v for k, v in r_rules.items()) and len(r_rules) == 4,
               "%s: the four recorded rules applied as recorded (%s)" % (a, ", ".join(
                   "%s %d" % (k, v) for k, v in sorted(r_rules.items()))))
        found = agent_handback.account_values(raw.decode("utf-8", "replace"))
        with open(os.path.join(EV, a, "transcript.redacted.jsonl"), "rb") as f:
            old = f.read()
        expect(len(old) == r_size and sha(old) == r_sha, "%s: the committed copy is the recorded one (%d bytes, "
               "sha256 %s)" % (a, r_size, r_sha))
        text = old.decode("utf-8")
        for key, vs in found.items():
            for v in sorted(vs, key=len, reverse=True):
                text = text.replace(v, "<%s>" % key)
                values.add(v)
        expect(text.encode("utf-8") == new, "%s: the new copy is the committed one with only the account values "
               "replaced, byte for byte" % a)
        left = sum(new.count(v.encode()) for vs in found.values() for v in vs)
        expect(left == 0 and all(found.values()), "%s: one value per key found (%s), none left in the new copy" % (
            a, ", ".join("%s %d" % (k, len(v)) for k, v in sorted(found.items()))))
        print("   %s: redacted %d bytes sha256 %s -> %d bytes sha256 %s; <creator_account_id> %d, <creator_user_id> %d"
              % (a, r_size, r_sha, len(new), sha(new), counts["<creator_account_id>"], counts["<creator_user_id>"]))
        rec = "original %s %d\nredacted %s %d transcript.redacted.jsonl\n" % (o_sha, o_size, sha(new), len(new))
        rec += "".join("rule %s applied %d time(s)\n" % (k, n) for k, n in sorted(counts.items()))
        out[a] = (new, rec)
    if write and ok:
        for a, (new, rec) in out.items():
            with open(os.path.join(EV, a, "transcript.redacted.jsonl"), "wb") as f:
                f.write(new)
            with open(os.path.join(EV, a, "transcript.sha256"), "w", encoding="utf-8") as f:
                f.write(rec)
        print("written: the four transcript.redacted.jsonl and transcript.sha256")
    files = set(subprocess.run(["git", "ls-files", "-z"], cwd=REPO, capture_output=True, check=True,
                               timeout=60).stdout.decode().split("\0")) - {""}
    for top, _dirs, names in os.walk(EV):
        files |= {os.path.relpath(os.path.join(top, n), REPO) for n in names}
    holding = []
    for rel in sorted(files):
        p = os.path.join(REPO, rel)
        if os.path.isfile(p) and not os.path.islink(p):
            with open(p, "rb") as f:
                data = f.read()
            if any(v.encode() in data for v in values):
                holding.append(rel)
    print("files searched: %d (git ls-files and docs/evidence/T-04b); holding an account value: %d" % (
        len(files), len(holding)))
    for rel in holding:
        print("  holds a value: %s" % rel)
    if write:
        expect(not holding, "no file holds an account value")
    print("rederive: %s" % ("every CHECK passed" if ok else "a CHECK failed"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
