#!/usr/bin/env python3
"""T-11 A2 (spec D6.1 (a); R365 item 2; R366 item 1; plan.md Q-P1, "A2's check"): docs/device-contract.md is version
4's text by its hash, T-07's and T-07b's part, and T-11's clauses, each labelled "new in v5".

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11/contract_check.py [--planted]

Reads version 4 as `git show 1dd684d:docs/device-contract.md` (V4_AT), T-07's and T-07b's part as lines 366-414 of
`git show e7e3210:docs/device-contract.md` (T07_AT), and the working tree's docs/device-contract.md. Prints the sha256
of each input. The checks, each printing one PASS or FAIL line with its tag:
  V4     lines 1-365 equal version 4's byte for byte, but lines 1 and 41, which differ from version 4's and each hold
         "new in v5"; line 41 keeps version 4's words up to "This document is contract version " (D6.1 (a));
  T07    the lines from 366 to the line before the first heading of T-11 ("## Contract version 5") equal T07_AT's
         lines word for word (white space folded: R331 N1's rewrap of the F7 paragraph changes no word);
  CLAUSE every clause of the plan's list (CLAUSES below: the heading, then each clause's first words or table row) is
         found, white space folded, under its one heading, and that heading holds "new in v5";
  WIDTH  no line from 366 to the end is over 120 characters but Markdown table rows (lines starting with "|"), each
         of which is listed with its line number and length (R366 item 1); version 4's lines are carried as they are.
Last line: CONTRACT=PASS when every check passes, else CONTRACT=FAIL; exit 0 PASS, 1 FAIL, 2 an input is missing.
--planted: runs the four checks on planted copies of the working file under build/t11/contract (a fixed path, its
files written fresh): v4word (a word added to line 100), v41 (line 41 without its label), t07word (a word of the
F7 paragraph changed), clause (the prefix section's last bullet removed), heading (the Scan heading's label removed)
and width (a T-11 prose line made 121 characters). Each copy must fail exactly the check it plants (and the clean
copy pass every check); last line PLANTED=PASS or PLANTED=FAIL. Writes nothing else."""

import hashlib
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
DOC = "docs/device-contract.md"
V4_AT = "1dd684d"
T07_AT = "e7e3210"
T11_HEADING = "## Contract version 5"
LABEL = "new in v5"
SCRATCH = os.path.join(REPO, "build", "t11", "contract")

# (heading's start, [clause first words or table rows]); from plan.md Q-P1, "The clause list A2 checks"
CLAUSES = [
    ("## Contract version 5", [
        "This document is contract version 5. Version 4's text is this file at commit `1dd684d`",
        "A run is under the contract its scenario names",
        "**A contract-4 run** is exactly version 4",
        "**A contract-5 run** keeps every rule of version 4's text",
        "**The plant form.** A contract-5 run is of the 1D form"]),
    ("## Motor command version 2", [
        "| Offset | Size | Type | Field | Rule |",
        "| 0 | 2 | `uint16_t` | `magic` |", "| 2 | 2 | `uint16_t` | `version` |", "| 4 | 4 | `uint32_t` | `seq` |",
        "| 8 | 4 | `int32_t` | `velocity_mm_s` |", "| 12 | 4 | `int32_t` | `yaw_rate_mrad_s` |",
        "**Validation order in a contract-5 run**",
        "| # | Condition | `errno` | `last_reject_reason` |",
        "| 1 | the connection is EXPIRED |", "| 2 | the write is neither 12 nor 16 bytes |",
        "| 3 | `magic != 0x4D53` |",
        "| 4 | 12 bytes with `version != 1`, or 16 bytes with `version != 2` |",
        "| 5 | `velocity_mm_s > 2000` or `< -2000` |",
        "| 6 | 16 bytes with `yaw_rate_mrad_s` above the run's yaw limit in magnitude |",
        "| 7 | `seq <=` the last accepted `seq` on this connection |",
        "`SIM_MOTOR_REASON_YAW` (7) and `SIM_MOTOR_WMAX` (2000) are in `target/include/sim_motor.h`",
        "\"A rejected command changes nothing\" holds for both versions",
        "An accepted command of either version does everything",
        "The lease is unchanged (10 ticks). Its expiry sets both cmd and cmd_w to 0",
        "In the 1D form the yaw limit is 0",
        "The version-2 status (\"Status devctl\") of a contract-5 run can show"]),
    ("## Status version 3", [
        "| Offset | Type | Field |",
        "| 104 | `int32_t` | `cmd_w_mrad_s`", "| 108 | `int32_t` | `w`", "| 112 | `uint32_t` | `heading`",
        "| 116 | `uint32_t` | `plant`", "| 120 | `int64_t` | `y_um`", "| 128 | `int32_t` | `wmax_mrad_s`",
        "| 132 | `uint32_t` | `accel_mm_s2`", "| 136 | `uint32_t` | `brake_mm_s2`",
        "| 140 | `uint32_t` | `age_max_ticks`", "| 144 | `uint32_t` | `yaw_accel_mrad_s2`",
        "| 148 | `uint32_t` | `reserved`",
        "The plant fields (`w`, `heading`, `y_um`) are the state at the end of tick",
        "`age_max_ticks` is the scenario's `lidar_latency_ticks`"]),
    ("## Events version 3", [
        "`DCMD_SIM_MOTOR_EVENTS3 = __DIOF(_DCMD_MISC, 0x04, struct sim_motor_events3)`"]),
    ("## Scan: `/dev/sim/scan`", [
        "A read-only device, attached only in a contract-5 run of the 2D form",
        "| Offset | Size | Type | Field | Rule |",
        "| 0 | 2 | `uint16_t` | `magic` |", "| 2 | 2 | `uint16_t` | `version` |",
        "| 4 | 4 | `uint32_t` | `valid` |",
        "| 8 | 8 | `uint64_t` | `measured_tick` |", "| 16 | 2 | `uint16_t` | `beams` |",
        "| 18 | 2 | `uint16_t` | `reserved` |", "| 20 | 4 | `int32_t` | `bearing0` |",
        "| 24 | 4 | `int32_t` | `step` |",
        "| 28 | 132 | `uint32_t[33]` | `range_mm` |",
        "A read during tick k returns the reported scan of tick k",
        "Under F6 the scan is the reported scan of tick `f6_at_tick - 1`",
        "Errors, as the lidar's"]),
    ("## The mount prefix", [
        "simd attaches its devices under a prefix P, a launch parameter",
        "P is 2 to 48 characters",
        "simd records P on its LAUNCH line",
        "The lab's security policy names the default prefix's paths only"]),
]


def git_blob(rev, path):
    r = subprocess.run(["git", "-C", REPO, "--no-replace-objects", "show", "%s:%s" % (rev, path)],
                       capture_output=True, timeout=60)
    if r.returncode != 0:
        raise SystemExit("contract_check: git show %s:%s failed" % (rev, path))
    return r.stdout.decode("utf-8")


def sha(b):
    return hashlib.sha256(b.encode("utf-8")).hexdigest()


def flat(text):
    return " ".join(text.split())


def sections(lines):
    """{line index of each '## ' heading: its text up to the next '## ' heading}."""
    heads = [i for i, l in enumerate(lines) if l.startswith("## ")] + [len(lines)]
    return {heads[k]: "\n".join(lines[heads[k]:heads[k + 1]]) for k in range(len(heads) - 1)}


def check(text, v4, t07):
    """[(tag, ok, detail)] for one copy of the document."""
    out = []
    lines, old = text.split("\n"), v4.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    if old and old[-1] == "":
        old = old[:-1]
    bad = [n for n in range(1, 366) if n not in (1, 41) and (n > len(lines) or lines[n - 1] != old[n - 1])]
    lab = [n for n in (1, 41) if n > len(lines) or LABEL not in lines[n - 1] or lines[n - 1] == old[n - 1]]
    keep = "This document is contract version "
    k41 = len(lines) >= 41 and lines[40].startswith(old[40][:old[40].index(keep) + len(keep)])
    out.append(("V4", not bad and not lab and k41, "lines differing from %s: %s; lines 1/41 without the label or "
                "unchanged: %s; line 41 keeps version 4's first words: %s" % (V4_AT, bad[:10] or "none",
                                                                             lab or "none", k41)))
    starts = [i for i, l in enumerate(lines) if l.startswith(T11_HEADING)]
    if len(starts) != 1:
        out.append(("T07", False, "%d lines start %r" % (len(starts), T11_HEADING)))
    else:
        mine = flat("\n".join(lines[365:starts[0]]))
        theirs = flat("\n".join(t07))
        same = mine == theirs
        where = "equal"
        if not same:
            a, b = mine.split(" "), theirs.split(" ")
            i = next((j for j in range(min(len(a), len(b))) if a[j] != b[j]), min(len(a), len(b)))
            where = "first different word %d: %r against %r" % (i, " ".join(a[i:i + 4]), " ".join(b[i:i + 4]))
        out.append(("T07", same, "lines 366-%d against %s lines 366-414 (white space folded): %s" % (
            starts[0], T07_AT, where)))
    secs = sections(lines)
    missing = []
    for head, clauses in CLAUSES:
        found = [i for i in secs if lines[i].startswith(head)]
        if len(found) != 1:
            missing.append("%s: %d headings" % (head, len(found)))
            continue
        if LABEL not in lines[found[0]]:
            missing.append("%s: heading without %r" % (head, LABEL))
        body = flat(secs[found[0]])
        missing += ["%s: %r" % (head, c) for c in clauses if flat(c) not in body]
    out.append(("CLAUSE", not missing, "clauses %d; missing %d%s" % (
        sum(len(c) for _, c in CLAUSES), len(missing), ("; " + "; ".join(missing[:6])) if missing else "")))
    wide = [(n, len(lines[n - 1])) for n in range(366, len(lines) + 1) if len(lines[n - 1]) > 120]
    prose = [w for w in wide if not lines[w[0] - 1].startswith("|")]
    rows = [w for w in wide if lines[w[0] - 1].startswith("|")]
    out.append(("WIDTH", not prose, "lines 366-%d: over 120 characters, prose %s; table rows (excepted, R366 item 1) "
                "%s" % (len(lines), ["%d:%d" % w for w in prose] or "none", ["%d:%d" % w for w in rows] or "none")))
    return out


def report(results, prefix=""):
    for tag, ok, detail in results:
        print("%s%s %s: %s" % (prefix, tag, "PASS" if ok else "FAIL", detail))
    return all(ok for _, ok, _ in results)


def plant(text):
    """{name: (planted text, the one tag it must fail)}; each change is checked to apply exactly once."""
    lines = text.split("\n")

    def once(t, a, b):
        if t.count(a) != 1:
            raise SystemExit("contract_check: the planted anchor %r is not once in the file" % a)
        return t.replace(a, b)

    out = {}
    l100 = list(lines)
    l100[99] = l100[99] + " planted"
    out["v4word"] = ("\n".join(l100), "V4")
    l41 = list(lines)
    l41[40] = l41[40].replace(" (" + LABEL + ": \"Contract version 5\", below)", "")
    out["v41"] = ("\n".join(l41), "V4")
    out["t07word"] = (once(text, "the hog takes both virtual CPUs", "the hog takes all virtual CPUs"), "T07")
    out["clause"] = (once(text, "- The lab's security policy names the default prefix's paths only.",
                          "- The policy names the default prefix's paths only."), "CLAUSE")
    out["heading"] = (once(text, "## Scan: `/dev/sim/scan` (T-11; spec D6.5 (a), D1.3 (b); new in v5)",
                           "## Scan: `/dev/sim/scan` (T-11; spec D6.5 (a), D1.3 (b))"), "CLAUSE")
    long_line = "- " + "x" * 119
    out["width"] = (text.rstrip("\n") + "\n" + long_line + "\n", "WIDTH")
    return out


def main(argv):
    if argv not in ([], ["--planted"]):
        print(__doc__, file=sys.stderr)
        return 2
    path = os.path.join(REPO, DOC)
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        print("contract_check: %s is missing or empty" % DOC)
        return 2
    with open(path, encoding="utf-8") as f:
        text = f.read()
    v4 = git_blob(V4_AT, DOC)
    t07 = git_blob(T07_AT, DOC).split("\n")[365:414]
    if len(v4.split("\n")) < 366 or len(t07) != 49:
        print("contract_check: an input has fewer lines than expected")
        return 2
    print("contract_check: %s at %s sha256 %s (%d lines)" % (DOC, V4_AT, sha(v4), v4.count("\n")))
    print("contract_check: %s at %s lines 366-414 sha256 %s" % (DOC, T07_AT, sha("\n".join(t07) + "\n")))
    print("contract_check: %s (working tree) sha256 %s (%d lines)" % (DOC, sha(text), text.count("\n")))
    if not argv:
        ok = report(check(text, v4, t07))
        print("CONTRACT=%s" % ("PASS" if ok else "FAIL"))
        return 0 if ok else 1
    os.makedirs(SCRATCH, exist_ok=True)
    good = True
    clean = check(text, v4, t07)
    report(clean, "clean: ")
    if not all(ok for _, ok, _ in clean):
        print("planted: the clean copy does not pass; the planted runs show nothing")
        good = False
    for name, (planted, tag) in plant(text).items():
        with open(os.path.join(SCRATCH, name + ".md"), "w", encoding="utf-8") as f:
            f.write(planted)
        res = check(planted, v4, t07)
        failed = [t for t, ok, _ in res if not ok]
        hit = failed == [tag]
        good = good and hit
        print("planted %s: expected %s FAIL only; failed %s: %s" % (name, tag, failed or "none",
                                                                    "AS-EXPECTED" if hit else "UNEXPECTED"))
        for t, ok, detail in res:
            if not ok:
                print("  %s FAIL: %s" % (t, detail))
    print("PLANTED=%s" % ("PASS" if good else "FAIL"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
