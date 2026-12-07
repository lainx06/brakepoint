#!/usr/bin/env python3
"""T-11b step 5 (plan.md section 6, "The block"; section 2.2): the block's three new scenarios,
target/tests/fixtures-t11b/b-1d.scn, b-2d.scn and b-flood.scn, through the three readers the plan's A3 compares:
simd's parser (tests/host/sim_host.c `scenario`, sim_scenario_parse), the runner's reader (tests/host/run_reader_host.c,
rf_scenario_check) and the model (tests/host/sim_model.py's scenario_check), as test_t11_reader.py and
test_t11b_grammar.py run them; and each file's form (allowance or fixed-latency, plant, contract) as the model reads it.
Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/step5/fixtures_check.py

Builds the two drivers with gcc into build/t11b/s5/fx/ (a fixed folder, emptied first). One line per file and reader;
last line FIXTURES=PASS when all three readers accept all three files, else FIXTURES=FAIL."""

import os
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
OUT = os.path.join(REPO, "build", "t11b", "s5", "fx")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
FILES = ("b-1d", "b-2d", "b-flood")


def main():
    sys.path.insert(0, os.path.join(REPO, "tests", "host"))
    import sim_model as M
    if os.path.lexists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    exe = {}
    for k, src in (("runner", "tests/host/run_reader_host.c"), ("simd", "tests/host/sim_host.c")):
        exe[k] = os.path.join(OUT, k)
        cmd = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", "target/include", "-o", exe[k], src]
        r = subprocess.run(cmd, cwd=REPO, env=ENV, capture_output=True, timeout=300)
        print("$ %s: exit %d" % (" ".join(cmd).replace(OUT, "build/t11b/s5/fx"), r.returncode))
        if r.returncode != 0:
            print("FIXTURES=FAIL")
            return 0
    good = True
    for n in FILES:
        rel = "target/tests/fixtures-t11b/%s.scn" % n
        data = open(os.path.join(REPO, rel), "rb").read()
        for k, argv in (("runner", [exe["runner"], rel]), ("simd", [exe["simd"], "scenario", rel])):
            r = subprocess.run(argv, cwd=REPO, env=ENV, capture_output=True, timeout=60)
            text = (r.stdout + r.stderr).decode("utf-8", "replace").strip().splitlines()
            line = text[0] if text else "(no output, exit %d)" % r.returncode
            ok = line.startswith("OK")
            good = good and ok
            print("%s %s: %s" % (rel, k, "OK" if ok else line))
        why = M.scenario_check(data.decode("ascii"))   # None when the model takes the file
        ok = why is None
        good = good and ok
        print("%s model: %s" % (rel, "OK" if ok else why))
        if ok:
            s = M.parse_scenario(data.decode("ascii"))
            print("%s form: allowance=%s 2d=%s contract_version=%s ticks_total=%s" % (
                rel, M.is_allow(s), "goal" in s, s.get("contract_version", "none"), s.get("ticks_total", "?")))
    print("FIXTURES=%s" % ("PASS" if good else "FAIL"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
