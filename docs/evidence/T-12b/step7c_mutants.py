"""step7c_mutants.py: throwaway (T-12b plan step 7c, K8 with K3 on F8 rows and R398 item 1 in K6, NEXT 118 item 2; plan
section 2.4's mutants): each seeded change of checker8/rules.py, one at a time, in a clone (never the working tree),
with tests/host/test_t12b_k8.py run there after each. A mutant counts as caught only when the run fails with the
failure tag it names (that test ran and failed; CLAUDE.md, T-04c). Each change is an exact text replacement that must
occur once in the file (as in step7b_mutants.py). The plan names three (k8-double-n, k8-any-pid, k8-k3-to-end); the
other eleven seed the parts this step adds beside them: K4 judged from c on, the identification's checks, K3's span
when c is not known and its boundary at N + lease, R398 item 1 in K6, and the report's K3 fact on an F8 row.
Usage, from docs/evidence/T-12b/step7c_record.sh:
    python3 -I -B docs/evidence/T-12b/step7c_mutants.py <clone> <tmpdir>
Prints one line per mutant and `MUTANTS caught=<n> of <m>`; exit 0 only when every mutant is caught."""

import os
import re
import subprocess
import sys

TEST = "test_t12b_k8.py"
R = "checker8/rules.py"
MUTANTS = (   # (name, file, old text, new text, the failure tag that must appear)
    # plan section 2.4: c compared with N + R_regain, the reading R332 removed
    ("k8-double-n", R, "    if c is None or c > r_regain:\n", "    if c is None or c > n + r_regain:\n",
     "T12B-K8-late"),
    # plan section 2.4: a command of any pid counts (two candidate pids no longer refused)
    ("k8-any-pid", R, "    if len(pids) > 1:\n", "    if len(pids) > 9:\n", "T12B-K8-h-k8-two"),
    # plan section 2.4: K3 judged to the end although c exists
    ("k8-k3-to-end", R, '            span_end = who["c"] - 1\n', "            span_end = None\n", "T12B-K3F8-pass"),
    # R396 item 1: K4 judged from c on not consulted for its FAIL
    ("k8-k4c-fail-ignored", R, '    if from_c["verdict"] == FAIL:\n', "    if False:\n", "T12B-K8-h-k8-cfail"),
    # R394 item 7: K4 judged from tick 0 in place of c
    ("k4-start-ignored", R, "    s = 0 if start is None else start\n", "    s = 0\n", "T12B-K8-h-k8-pass"),
    # R397 item 2: the runner's EXIT restarted_pid not compared
    ("k8-exit-ignored", R, "    if said != str(pid):\n", "    if False:\n", "T12B-K8-id-exit"),
    # D3.2: an ACCEPT line after N before any open after N taken as the restarted controller's
    ("k8-accept-before-open", R, "    if early is not None:\n", "    if False:\n", "T12B-K8-id-early"),
    # R134's one to one pairing per tick left out
    ("k8-pairing-count", R, "        if n_client != n_open:\n", "        if False:\n", "T12B-K8-id-count"),
    # R397 item 2: the new client's uid, gid and type not compared with the controller's
    ("k8-type-ignored", R, '        if (c["uid"], c["gid"], c["type"]) != want:\n', "        if False:\n",
     "T12B-K8-id-type"),
    # R397 item 1: c = N + lease judged as a span
    ("k3-c-boundary", R, '            if who["c"] <= n + lease:\n', '            if who["c"] < n + lease:\n',
     "T12B-K3F8-boundary"),
    # D3.2 (a): with c not known, the span every reading of c includes left unjudged
    ("k3-cut-span-skipped", R, '            span_end = sc["ticks_total"] if first is None else first - 1\n',
     "            span_end = n\n", "T12B-K3F8-two-break"),
    # R398 item 1 left out: the restarted controller's REJECT lines unknown
    ("k6-restarted-unknown", R, '            again = (who["n"], who["pid"])\n', "            again = None\n",
     "T12B-K6R-counted"),
    # R398 item 1's "from N on" left out
    ("k6-restarted-before-n", R, '            return "controller" if r["tick"] >= again[0] else "unknown"\n',
     '            return "controller"\n', "T12B-K6R-before-n"),
    # the report's K3 fact on an F8 row: the span's last tick, c - 1, given as its first
    ("report-c-span-end", "checker8/report.py", '                   FAULT_WORDS[f["fault"]], f["fault_tick"], '
     'f["rule_starts_tick"], f["span_last_tick"],\n', '                   FAULT_WORDS[f["fault"]], f["fault_tick"], '
     'f["rule_starts_tick"], f["rule_starts_tick"],\n', "T12B-K3F8-sentence-pass"),
)
FAILURE = re.compile(r"^(FAIL|ERROR): (test_\S+) \((\S+)\)")
TAG = re.compile(r"T12B-K(?:8|3F8|6R)-[A-Za-z0-9-]+?(?=[:,\s]|$)")


def main(clone, tmpdir):
    origs = {}
    for f in sorted({m[1] for m in MUTANTS}):
        with open(os.path.join(clone, f), encoding="utf-8") as h:
            origs[f] = h.read()
    bad = [m[0] for m in MUTANTS if origs[m[1]].count(m[2]) != 1]
    if bad:
        print("step7c_mutants: not in one place: %s" % " ".join(bad))
        return 1
    caught = 0
    try:
        for name, f, old, new, tag in MUTANTS:
            path = os.path.join(clone, f)
            with open(path, "w", encoding="utf-8") as h:
                h.write(origs[f].replace(old, new))
            p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest",
                                "discover", "-t", "tests/host", "-s", "tests/host", "-p", TEST, "-v"],
                               cwd=clone, capture_output=True, text=True, timeout=1800,
                               env={"PATH": "/usr/bin:/bin", "TMPDIR": tmpdir})
            with open(path, "w", encoding="utf-8") as h:
                h.write(origs[f])
            failed = sorted({m.group(3).split(".")[1] + "." + m.group(2)
                             for m in map(FAILURE.match, p.stderr.split("\n")) if m})
            tags = sorted(set(TAG.findall(p.stderr)))
            hit = p.returncode != 0 and tag in tags
            caught += hit
            print("MUTANT %s file=%s test=%s exit=%d caught=%s named=%s failed=%s tags=%s" % (
                name, f, TEST, p.returncode, "YES" if hit else "NO", tag, ",".join(failed) or "-",
                ",".join(tags) or "-"))
    finally:
        for f, text in origs.items():
            with open(os.path.join(clone, f), "w", encoding="utf-8") as h:
                h.write(text)
    print("MUTANTS caught=%d of %d" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
