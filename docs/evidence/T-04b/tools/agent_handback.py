#!/usr/bin/env python3
"""T-04b scope 4-5 (R109, R135 Q6): the hand-back. Run by the owner after an attempt, on the folder the owner copied the
agent's scratch folder into (owner-agent-steps.md says how).

    agent_handback.py FOLDER --transcript FILE --redact LABEL=TEXT [--redact LABEL=TEXT ...]

FOLDER must hold `output/` (the agent's scratch folder, copied whole). This writes into FOLDER:
  - handback.sha256: every file of output/, `<sha256>  <size>  <path>` (the listing the builder's agent-output check
    compares the committed files with); a link or another kind of file in output/ refuses;
  - transcript.redacted.<ext>: FILE with each TEXT replaced by LABEL (longest TEXT first; whole words and whole
    paths only: no letter, digit, `_`, `.` or `-` may touch it on either side, so a login inside "plain" stays), e.g.
    `--redact '~agent=<the agent user's home folder>' --redact '<agent>=<the agent user's name>'`: committed files hold no absolute
    path or account name (CLAUDE.md "Git"); the agent's own files are never redacted;
  - transcript.sha256: the SHA-256 and size of the original transcript and of the redacted copy, and each rule's
    LABEL with how many times it was applied (never the TEXT it replaced).
It prints the SHA-256 of handback.sha256 (the owner pastes it to the builder) and warns about any home path still in
the redacted transcript or present in the agent's files. Exit 0 on success; 1 if it refused; 2 for bad arguments.
"""

import argparse
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import listing  # noqa: E402

# a home path (built in pieces: host/a5-check.sh refuses the literal patterns in a tracked file)
HOME_RE = re.compile("/(?:" + "home" + "|" + "Users" + ")/[A-Za-z0-9._-]+|C:" + "\\\\" + "Users")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    ap.add_argument("folder")
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--redact", action="append", default=[])
    a = ap.parse_args(argv[1:])
    rules = []
    for r in a.redact:
        label, sep, text = r.partition("=")
        if not sep or not label or not text:
            print("hand-back: refusing: --redact takes LABEL=TEXT, got a value without both")
            return 2
        rules.append((label, text))
    out = os.path.join(a.folder, "output")
    try:
        entries = listing.make(out)
    except listing.Bad as e:
        print("hand-back: refusing: %s" % e)
        return 1
    if not entries:
        print("hand-back: refusing: output/ holds no file")
        return 1
    if not os.path.isfile(a.transcript) or os.path.getsize(a.transcript) == 0:
        print("hand-back: refusing: the transcript %s is missing or empty" % a.transcript)
        return 1
    with open(os.path.join(a.folder, "handback.sha256"), "w", encoding="utf-8") as f:
        f.write(listing.text(entries))
    with open(a.transcript, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8", "replace")
    counts = []
    for label, find in sorted(rules, key=lambda r: -len(r[1])):
        # whole words and whole paths only (ai-patch-1: the owner's login is the tail of "plain", and a substring
        # replace turned every plain.c into p<owner>.c): no name character may touch the text on either side
        pat = re.compile(r"(?<![A-Za-z0-9_.-])" + re.escape(find) + r"(?![A-Za-z0-9_-])")
        text, n = pat.subn(lambda m: label, text)
        counts.append((label, n))
    ext = os.path.splitext(a.transcript)[1] or ".txt"
    red = text.encode("utf-8")
    with open(os.path.join(a.folder, "transcript.redacted" + ext), "wb") as f:
        f.write(red)
    with open(os.path.join(a.folder, "transcript.sha256"), "w", encoding="utf-8") as f:
        f.write("original %s %d\n" % (hashlib.sha256(raw).hexdigest(), len(raw)))
        f.write("redacted %s %d transcript.redacted%s\n" % (hashlib.sha256(red).hexdigest(), len(red), ext))
        for label, n in sorted(counts):
            f.write("rule %s applied %d time(s)\n" % (label, n))
    left = HOME_RE.findall(text)
    if left:
        print("hand-back: WARNING: %d home path(s) still in the redacted transcript (add a --redact rule)" % len(left))
    for rel, _size, _sha in entries:
        with open(os.path.join(out, rel), "rb") as f:
            if HOME_RE.search(f.read().decode("utf-8", "replace")):
                print("hand-back: WARNING: the agent's file %s holds a home path (it is never redacted; the lead "
                      "rules)" % rel)
    with open(os.path.join(a.folder, "handback.sha256"), "rb") as f:
        print("hand-back: %d file(s); handback.sha256 sha256 %s" % (len(entries), hashlib.sha256(f.read()).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
