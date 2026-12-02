"""T-07b NEXT 73 step 1: the facts behind read-stop.md's fixes, from committed-to-be files only. Throwaway, not
product code; stdlib only. Usage (repository root):
  python3 -I -B docs/evidence/T-07b/e3a/run2/facts.py > docs/evidence/T-07b/e3a/run2/facts.txt
It reads run2/excerpt.txt (byte-equal to a fresh excerpt.py output: rerun.txt), run1/ and run2/readcheck.txt, and the
committed files read-stop.md cites by line; it prints data only, no verdict, and writes nothing but its standard
output. Serial line numbers are the excerpt's."""

import os
import re
import sys

T = "docs/evidence/T-07b"
R2 = T + "/e3a/run2"
N = 150


def die(msg):
    print("facts: " + msg)
    sys.exit(1)


def lines_of(path):
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        die("missing or empty: " + path)
    with open(path, encoding="utf-8") as f:
        return f.read().split("\n")


def excerpt():
    rows = []
    for l in lines_of(R2 + "/excerpt.txt"):
        m = re.match(r"^ *(\d+) \| (.*)$", l)
        if m:
            rows.append((int(m.group(1)), m.group(2)))
    return rows


def section(rows, name):
    out, on = [], False
    for n, t in rows:
        if t.startswith("=== CRASHLAB BEGIN " + name):
            on = True
            continue
        if t.startswith("=== CRASHLAB END " + name):
            return out
        if on:
            out.append((n, t))
    die("no section " + name)


def main():
    rows = excerpt()
    print("# facts.py (NEXT 73): excerpt.txt %d numbered lines" % len(rows))

    # 1. HAM's log section
    hl = section(rows, "e3_ham_log")
    ham = [(n, t) for n, t in hl if re.match(r"^[0-9]+\.[0-9]{9}s: Ham: ", t)]
    rest = [(n, t) for n, t in hl if not re.match(r"^[0-9]+\.[0-9]{9}s: Ham: ", t)]
    nbytes = sum(len(t.encode()) + 1 for _, t in ham)
    print("1 e3_ham_log section lines=%d; HAM log lines (^<s>.<9 digits>s: Ham: ) =%d, serial %d-%d, bytes with one "
          "newline each=%d" % (len(hl), len(ham), ham[0][0], ham[-1][0], nbytes))
    for n, t in rest:
        print("1 other line %d: %r" % (n, t))

    # 2. Process deaths in HAM's log, and the other excerpt lines naming each pid
    for n, t in ham:
        m = re.search(r"Process Pid (\d+) died$", t)
        if not m:
            continue
        p = m.group(1)
        others = [k for k, u in rows if re.search(r"(?<![0-9])%s(?![0-9])" % p, u) and not (ham[0][0] <= k <= ham[-1][0])]
        print("2 pid %s died (HAM log %d): other excerpt lines naming it=%d, first %s" %
              (p, n, len(others), others[0] if others else "none"))
    for n, t in rows:
        if re.search(r"(?<![0-9])778263(?![0-9])", t) and not (ham[0][0] <= n <= ham[-1][0]):
            print("2 line %d: %s" % (n, t.rstrip()))

    # 3. Restart timing on HAM's log clock
    ts = {}
    for n, t in ham:
        s = float(t.split("s:", 1)[0])
        if 'Entity "e3e3l1" with pid: 794650 died' in t:
            ts["entity_died"] = s
        if t.endswith("Process Pid 794650 died"):
            ts["process_died"] = s
        if "Ham: Restarted: " in t:
            ts["restarted"] = s
    print("3 Restarted minus Entity ... 794650 died = %.6f ms; minus Process Pid 794650 died = %.6f ms (HAM's log clock)"
          % ((ts["restarted"] - ts["entity_died"]) * 1e3, (ts["restarted"] - ts["process_died"]) * 1e3))

    # 4. The first view's time against the driver's first sight of the launcher record
    first_seen = view = None
    for n, t in rows:
        m = re.search(r"^ROWEND .* first_seen_ns=(\d+)", t)
        if m:
            first_seen = (n, int(m.group(1)))
        m = re.search(r"^HAMVIEW when=restart mono_ns=(\d+)", t)
        if m:
            view = (n, int(m.group(1)))
    print("4 HAMVIEW when=restart mono_ns (%d) minus ROWEND first_seen_ns (%d) = %d ns" %
          (view[0], first_seen[0], view[1] - first_seen[1]))

    # 5. TRACE after N
    tr = []
    for n, t in rows:
        f = t.split()
        if f and f[0] == "TRACE":
            tr.append((n, int(f[1]), int(f[3]), f[5]))
    after = [x for x in tr if x[1] > N]
    states = sorted(set(x[3] for x in after))
    zero = [x for x in after if x[2] == 0]
    print("5 TRACE lines=%d, ticks %d-%d; ticks after N=%d: %d (%d-%d), states there %s; first v_um_s=0 after N: tick "
          "%d (serial %d); tick N state %s" % (len(tr), tr[0][1], tr[-1][1], N, len(after), after[0][1], after[-1][1],
                                               states, zero[0][1], zero[0][0], [x[3] for x in tr if x[1] == N][0]))

    # 6. HAM's threads and the row's processes in the pidin listings of section e3_rows
    er = section(rows, "e3_rows")
    listings, cur = [], None
    for n, t in er:
        if re.match(r"^ +pid tid name", t):
            cur = [n, None, []]
            listings.append(cur)
        elif t.startswith("PIDIN exit=") and cur is not None and cur[1] is None:
            cur[1] = n
        elif cur is not None and cur[1] is None:
            cur[2].append(t)
    for i, (a, b, ls) in enumerate(listings, 1):
        named = {p: sum(1 for l in ls if l.split()[:1] == [p]) for p in ("782359", "790553", "794650")}
        print("6 pidin listing %d serial %d-%d: %d lines; lines of runner 782359, simd 790553, controller 794650: %s" %
              (i, a, b, len(ls), named))

    # 7. The policy section's line numbering
    pol = section(rows, "secpol_generated_policy")
    print("7 secpol_generated_policy: %d lines, serial %d-%d (policy line k = serial %d + k)" %
          (len(pol), pol[0][0], pol[-1][0], pol[0][0] - 1))

    # 8. readcheck: run 1 and run 2 check labels, digits and hex runs removed
    def labels(p):
        return [re.sub(r"[0-9]+", "", re.sub(r"[0-9a-f]{8,}", "", l)) for l in lines_of(p) if l.startswith("ok ")]
    l1, l2 = labels(T + "/e3a/run1/readcheck.txt"), labels(T + "/e3a/run2/readcheck.txt")
    d = [i + 1 for i, (a, b) in enumerate(zip(l1, l2)) if a != b]
    print("8 readcheck ok lines run1=%d run2=%d; labels differing once digits and hex runs are removed: %s" %
          (len(l1), len(l2), d))
    for i in d:
        print("8   %d run1 %r" % (i, l1[i - 1]))
        print("8   %d run2 %r" % (i, l2[i - 1]))

    # 9. Committed lines read-stop.md cites
    cites = [(T + "/e3/e3-type-a.txt", [8, 9, 10]), (T + "/e3/e3_launch.c", [6, 17, 18, 202, 203, 204, 205]),
             ("target/secpol/lab-policy.txt", [35, 98, 99, 100, 101, 152, 154]),
             ("docs/evidence/S-02/stop-q5r.md", [57])]
    for path, ns in cites:
        ls = lines_of(path)
        for k in ns:
            print("9 %s:%d: %s" % (path, k, ls[k - 1].rstrip()[:150]))
    for path, pat in ((T + "/e3/e3_rows.c", r"cred"), ("docs/evidence/T-03b/policy-audit.md", r"signal:0"),
                      ("docs/evidence/T-03b/policy-audit.md", r"signal:9")):
        ks = [i + 1 for i, l in enumerate(lines_of(path)) if re.search(pat, l, re.I)]
        print("9 %s: lines matching /%s/i: %d %s" % (path, pat, len(ks), ks))
    print("facts=OK")


if __name__ == "__main__":
    main()
