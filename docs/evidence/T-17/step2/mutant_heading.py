#!/usr/bin/env python3
"""T-17 close (NEXT 94 item 2), information only, not one of the 15: NEXT 94 glosses m-p4 as "the printed heading
altered", while m-p4 (plan section 6.5, mutants.py) is "only the first contact record printed". This runs that other
change once, m-p4h: the 2D CONTACT line's heading printed one unit high, anchored on the same line as m-p4, against
m-p4's named test (test_t17_sections TestSections.test_fixtures, tag A4-fixture), with mutants.py's own copy and
test runner (loaded from this folder by path) and a control on the unmutated copy first. Throwaway evidence code,
stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/step2/mutant_heading.py

Last line: MUTANT_HEADING=PASS (control ok, the mutant caught by the named tag, as mutants.py counts a catch) or
MUTANT_HEADING=FAIL; exit 0 PASS, 1 FAIL, 2 refused."""

import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
spec = importlib.util.spec_from_file_location("t17_mutants", os.path.join(HERE, "mutants.py"))
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

LINE = "                            (long long)r->x_um, (long long)s->rec2d[k].y_um, s->rec2d[k].theta);\n"
EDIT = (LINE, LINE.replace("s->rec2d[k].theta);", "s->rec2d[k].theta + 1u);"))


def main(argv):
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    if any(k.startswith("GIT_") for k in os.environ):
        print("mutant_heading: refusing: a GIT_* variable is set (R43)")
        return 2
    print("mutant_heading: mutants.py sha256 %s; working tree %s sha256 %s" % (
        M.sha(os.path.join(HERE, "mutants.py")), M.CORE, M.sha(os.path.join(M.REPO, M.CORE))))
    root = M.copy("control-p4h")
    print("control: the unmutated copy, the named test")
    control = M.run_test(root, M.A4_FIX)["ok"]
    print("control: %s" % ("ok" if control else "FAIL"))
    root = M.copy("m-p4h")
    f = os.path.join(root, M.CORE)
    text = open(f, encoding="utf-8").read()
    if text.count(EDIT[0]) != 1:
        print("m-p4h: refusing: its old text occurs %d times in %s" % (text.count(EDIT[0]), M.CORE))
        return 2
    with open(f, "w", encoding="utf-8") as fh:
        fh.write(text.replace(EDIT[0], EDIT[1]))
    print("m-p4h (the 2D CONTACT line's heading printed one unit high): %s sha256 %s" % (M.CORE, M.sha(f)))
    r = M.run_test(root, M.A4_FIX)
    caught = r["ran"] and r["caught"]
    print("m-p4h: %s by test_t17_sections TestSections.test_fixtures" % ("CAUGHT" if caught else "NOT CAUGHT"))
    good = control and caught
    print("MUTANT_HEADING=%s control=%s m-p4h=%s" % ("PASS" if good else "FAIL", "ok" if control else "FAIL",
                                                      "caught" if caught else "not caught"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
