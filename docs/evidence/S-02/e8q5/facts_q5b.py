#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, R186). NEXT 57 step 2: facts about E8's block-B records, as data beside the
readout (e8q5/readout.txt), for the note e8q5/e8q5b.md. It decides no verdict and changes no reading: E8's verdict is
the readout's (R311's readings, unchanged).

Prints, from the two run folders' serial.log (read in place; a trailing CR removed; no dump line is printed), from
block A's committed excerpt (e8q5/records/e8l/serial-excerpt.txt), from E8's first record (e8/readout.txt) and from
git (HEAD's target/sim/simd.c and target/secpol/lab-policy.txt, the copy's parts at ec84d47):
 1. each run's monitor lines (E8MON, e8_monitor) and the count of lines holding "failed to attach";
 2. each run's custom_perm events, by denied, ptype, class:perm and program, counted; block A's the same way;
 3. each run's simd DENIED lines by device, type and pid, counted; per pid, the monitor's denied custom_perm events
    by class:perm;
 4. which custom permission each process type holds in the policy (the `allow <type> default:<class> { ... };` rules
    of the lab policy, the copy's first part) and the permission simd checks for each device (simd.c's lines);
 5. the events between two anchors present in both runs: the EV of pid 1101847 (reference, before C9's simd) and the
    first EV of lab_test (after C9): the seq numbers, and the printed events between them by kind, program and denied;
 6. each run's AB lines (ability tests counted after END) for default__unapproved, and the EV lines naming the
    monitor's program or e8mon_t.
Read only; no QEMU, no network, no AI; stdlib only; git by its absolute path with an environment built for it.
Usage (repository root): python3 -I -B docs/evidence/S-02/e8q5/facts_q5b.py
"""

import collections
import hashlib
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
S = os.path.join(HOME, "s02-scratch", "q5b")
RUNS = {"e8a": "e8a-20261201T163625Z", "e8b": "e8b-20261201T164044Z"}
BLOCK_A = "docs/evidence/S-02/e8q5/records/e8l/serial-excerpt.txt"
FIRST = "docs/evidence/S-02/e8/readout.txt"
KV = re.compile(r"(\w+)=(\S+)")


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def git_show(spec):
    p = subprocess.run(["/usr/bin/git", "show", spec], stdin=subprocess.DEVNULL, capture_output=True,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, timeout=60)
    return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None


def serial_lines(path):
    with open(path, "rb") as f:
        b = f.read()
    print("  read %s sha256=%s bytes=%d" % (t(path), hashlib.sha256(b).hexdigest(), len(b)))
    out = []
    for raw in b.decode("latin-1").split("\n"):
        out.append(raw[:-1] if raw.endswith("\r") else raw)
    return out


def ev(line):
    return dict(KV.findall(line)) if line.startswith("EV seq=") else None


def custom_table(lines, label):
    c = collections.Counter()
    for l in lines:
        e = ev(l)
        if e and e.get("kind") == "custom_perm":
            c[(e["denied"], e["ptype"], "%s:%s" % (e.get("class"), e.get("perm")), e["name"])] += 1
    print("  %s: custom_perm events by denied, ptype, class:perm, program (%d events):" % (label, sum(c.values())))
    for k in sorted(c):
        print("    %3d denied=%s ptype=%s %s %s" % (c[k], k[0], k[1], k[2], k[3]))
    return c


def main():
    me = open(os.path.realpath(__file__), "rb").read()
    print("facts_q5b: script sha256=%s; HOME written as ~" % hashlib.sha256(me).hexdigest())
    runs = {}
    for x, r in RUNS.items():
        runs[x] = serial_lines(os.path.join(S, "runs", r, "serial.log"))

    print("1. the monitor's lines")
    for x, lines in runs.items():
        for l in lines:
            if l.startswith(("E8MON ", "e8_monitor ")):
                print("  %s: %s" % (x, l))
        print("  %s: lines holding 'failed to attach': %d" % (x, len([l for l in lines if "failed to attach" in l])))
    first = open(FIRST, encoding="utf-8").read().split("\n")
    for l in first:
        if ".init=" in l or l.startswith("E8"):
            print("  E8's first record (%s): %s" % (FIRST, l[:240]))

    print("2. custom_perm events")
    for x, lines in runs.items():
        custom_table(lines, x)
    exc = [re.sub(r"^ *\d+: ", "", l) for l in open(BLOCK_A, encoding="latin-1").read().split("\n")]
    custom_table(exc, "block A, e8l (open mode; %s)" % BLOCK_A)

    print("3. simd's DENIED lines, and the monitor's denied custom_perm events per pid")
    for x, lines in runs.items():
        d = collections.Counter()
        for l in lines:
            if l.startswith("DENIED "):
                k = dict(KV.findall(l))
                d[(k.get("device"), k.get("type"), k.get("pid"))] += 1
        print("  %s: DENIED lines by device, type, pid (%d lines):" % (x, sum(d.values())))
        for k in sorted(d):
            evs = collections.Counter("%s:%s" % (e["class"], e["perm"]) for e in map(ev, lines)
                                      if e and e.get("kind") == "custom_perm" and e["denied"] == "1"
                                      and e["pid"] == k[2])
            print("    %3d device=%s type=%s pid=%s; the monitor's denied events for that pid: %s" % (
                d[k], k[0], k[1], k[2], dict(evs) or "none"))

    print("4. the policy's custom permissions, and simd's checks")
    pol = git_show("HEAD:target/secpol/lab-policy.txt") or ""
    for m in re.finditer(r"^class (\w+) \{([^}]*)\};", pol, re.M):
        print("  lab-policy.txt (HEAD): class %s {%s}" % (m.group(1), m.group(2)))
    for m in re.finditer(r"^allow (\S+) default:(sim_\w+) \{([^}]*)\};", pol, re.M):
        print("  lab-policy.txt (HEAD): allow %s default:%s { %s }" % (m.group(1), m.group(2),
                                                                       " ".join(m.group(3).split())))
    for spec in ("ec84d47:docs/evidence/S-02/q5/e8mon-type.txt", "ec84d47:docs/evidence/S-02/q5/e8mon-learned.txt"):
        txt = git_show(spec) or ""
        print("  %s: sim_ rules: %d" % (spec, len(re.findall(r"sim_(motor|ctl)", txt))))
    simd = (git_show("HEAD:target/sim/simd.c") or "").split("\n")
    for n, l in enumerate(simd, 1):
        if re.search(r"(motor|ctl)_perm = p_get_permission|p_check_permission\(&ctp->info", l):
            print("  simd.c (HEAD) line %d: %s" % (n, l.strip()))

    print("5. between two anchors: the EV of pid 1101847 (reference) and the first EV of lab_test")
    for x, lines in runs.items():
        evs = [(e, l) for e, l in ((ev(l), l) for l in lines) if e]
        try:
            a = max(i for i, (e, _) in enumerate(evs) if e["pid"] == "1101847")
            b = min(i for i, (e, _) in enumerate(evs) if e["name"].endswith("/lab_test") and i > a)
        except ValueError:
            print("  %s: an anchor is missing" % x)
            continue
        sa, sb = int(evs[a][0]["seq"]), int(evs[b][0]["seq"])
        mid = collections.Counter((e["kind"], e["name"].rsplit("/", 1)[-1], e["denied"]) for e, _ in evs[a + 1:b])
        print("  %s: anchor seq %d .. %d: %d events counted between them by the monitor's seq, %d printed:" % (
            x, sa, sb, sb - sa - 1, sum(mid.values())))
        for k in sorted(mid):
            print("    %3d kind=%s program=%s denied=%s" % (mid[k], k[0], k[1], k[2]))

    print("6. AB lines for default__unapproved, and events naming the monitor")
    for x, lines in runs.items():
        ab = [l for l in lines if l.startswith("AB ptype=default__unapproved ")]
        print("  %s: %d AB line(s) for default__unapproved%s" % (x, len(ab), "".join("\n    " + l for l in ab)))
        own = [l for l in lines if l.startswith("EV ") and ("/e8_monitor " in l or "ptype=e8mon_t" in l)]
        print("  %s: EV lines naming e8_monitor or e8mon_t: %d" % (x, len(own)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
