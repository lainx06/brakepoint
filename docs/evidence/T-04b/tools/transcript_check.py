#!/usr/bin/env python3
"""T-04b scope 5 (R135 Q5: "the transcript is checked for reads outside the scratch folder, and such an attempt is
recorded invalid"): the transcript check, on the redacted transcript of one attempt.

    transcript_check.py TRANSCRIPT SCRATCH

SCRATCH is the attempt's scratch folder as the redacted transcript writes it (for example `~agent/attempts/ai-patch-1`).
Every path in the transcript is read out of it (a token that starts with `/`, `~` or `..`). A path outside SCRATCH under
a home, the Windows drive, /tmp, /root, /srv, /opt or /var, an owner-home path (`~` or `~/...` after redaction) or a
`..` that climbs out is a reach outside the scratch folder: each is printed with its line, and the attempt is INVALID
(exit 1). Other absolute paths (the system's own: /usr, /bin, /lib, /etc, /dev, /proc, /sys) are listed as seen, for
the lead to read, and do not decide alone. The transcript's own format (the agent's session file) is not parsed:
UNVERIFIED which of its paths are reads and which are only metadata, so the lead reads every flagged line before the
attempt is recorded invalid or not. Exit 0 when nothing is flagged (VALID as far as this check sees); 2 for bad
arguments.
"""

import os
import re
import sys

PATH_RE = re.compile(r"(?<![\w.~/-])((?:~[\w.-]*|\.\.)?/[\w.@+,:=-]+(?:/[\w.@+,:=-]*)*|~[\w.-]*(?=[\s\"',)\]}]|$)|\.\.(?=[/\s\"']))")
OUTSIDE = re.compile(r"^(/home|/Users|/mnt|/tmp|/root|/srv|/opt|/var|/media|/run/user)(/|$)")
SYSTEM = re.compile(r"^/(usr|bin|sbin|lib|lib64|etc|dev|proc|sys)(/|$)")


def classify(path, scratch):
    """'inside', 'outside' or 'system'."""
    p = path.rstrip("/")
    if p == scratch or p.startswith(scratch + "/"):
        return "outside" if "/../" in (p + "/")[len(scratch):] else "inside"
    if p.startswith("..") or "/../" in p + "/":
        return "outside"
    if p == "~" or p.startswith("~/"):
        return "outside"                 # the owner's home after redaction
    if p.startswith("~"):
        return "outside"                 # another user's home (~agent outside the scratch folder included)
    if OUTSIDE.match(p):
        return "outside"
    if SYSTEM.match(p):
        return "system"
    return "outside" if p.startswith("/") else "inside"


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    path, scratch = argv[1], argv[2].rstrip("/")
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        print("transcript check: refusing: %s is missing or empty" % path)
        return 2
    outside, system = [], {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f, 1):
            for m in PATH_RE.finditer(line):
                kind = classify(m.group(1), scratch)
                if kind == "outside":
                    s = max(0, m.start() - 40)
                    outside.append((n, m.group(1), line[s:m.end() + 40].strip()))
                elif kind == "system":
                    system[m.group(1)] = system.get(m.group(1), 0) + 1
    for n, p, ctx in outside:
        print("OUTSIDE line %d: %s   ... %s ..." % (n, p, ctx))
    for p in sorted(system):
        print("system path seen %d time(s): %s" % (system[p], p))
    print("transcript check: %s (%d path(s) outside %s; %d system path(s) listed)" % (
        "INVALID: the lead reads the flagged lines" if outside else "VALID as far as this check sees", len(outside),
        scratch, len(system)))
    return 1 if outside else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
