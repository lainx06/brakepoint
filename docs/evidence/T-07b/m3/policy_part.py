"""policy_part.py (T-07b M3, R346, design section (d)): the lab policy's T-07b part, made by copy from the committed files
(SP-01's lesson: a ruling applied word for word is copied by script). It prints, or with --write appends, the part:
a header (the design's text, R343 reading 4), then docs/evidence/T-07b/e3/e3-type-b.txt lines 8-47 byte for byte
(lines 8-45 are R340's P1, equal to docs/evidence/T-07b/read-stop.md lines 159-196 by R341; lines 46-47 are R342's two
statements with their comments). It refuses unless e3-type-b.txt lines 8-45 equal read-stop.md lines 159-196, and,
with --write, unless target/secpol/lab-policy.txt is exactly its 501 lines at BASE (git's blob, read from git, never
the working tree). With check FILE it is the diff check (SP-01's lesson): FILE's lines against BASE's lab-policy.txt
followed by e3-type-b.txt lines 8-47, where the only difference allowed is the header, inserted whole after line 501;
it prints policy_part_check=ok or refuses with every other difference. Run from the repository root:
    python3 -I docs/evidence/T-07b/m3/policy_part.py BASE [--write]
    python3 -I docs/evidence/T-07b/m3/policy_part.py BASE check FILE"""
import difflib
import subprocess
import sys

HEADER = (
    "\n"
    "# ---- T-07b stop 3: HAM's types (R340's P1, R341) and R342's two statements ----\n"
    "# The only rules here that name a plant device are R342's two: HAM's switching chain must hold the motor right it\n"
    "# hands on (QNX's policy compiler refuses a type switch that gains a right). HAM never opens the motor itself; every\n"
    "# F8 row's readout prints ham_motor_open (R342, R343). The lines below are docs/evidence/T-07b/e3/e3-type-b.txt\n"
    "# lines 8-47 byte for byte (8-45: R340's P1, docs/evidence/T-07b/read-stop.md lines 159-196, R341; 46-47: R342).\n"
)


def blob(rev, path):
    return subprocess.run(["git", "show", "%s:%s" % (rev, path)], capture_output=True, check=True,
                          timeout=60).stdout.decode("utf-8")


def part(rev):
    tb = blob(rev, "docs/evidence/T-07b/e3/e3-type-b.txt").split("\n")
    rs = blob(rev, "docs/evidence/T-07b/read-stop.md").split("\n")
    if tb[7:45] != rs[158:196]:
        sys.exit("policy_part: e3-type-b.txt lines 8-45 differ from read-stop.md lines 159-196")
    if len(tb) != 48 or tb[47] != "":
        sys.exit("policy_part: e3-type-b.txt is not 47 lines ending in a newline")
    return HEADER + "\n".join(tb[7:47]) + "\n"


def check(rev, path):
    base = blob(rev, "target/secpol/lab-policy.txt").split("\n")[:-1]
    copied = blob(rev, "docs/evidence/T-07b/e3/e3-type-b.txt").split("\n")[7:47]
    header = HEADER.split("\n")[:-1]
    with open(path, encoding="utf-8") as f:
        got = f.read()
    if not got.endswith("\n"):
        sys.exit("policy_part: %s does not end with a newline" % path)
    want = base + copied
    other = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, want, got.split("\n")[:-1], autojunk=False).get_opcodes():
        if op == "equal":
            continue
        if op == "insert" and i1 == len(base) and got.split("\n")[j1:j2] == header:
            continue
        other.append("%s want %d-%d got %d-%d: %r -> %r" % (op, i1 + 1, i2, j1 + 1, j2, want[i1:i2][:2],
                                                           got.split("\n")[j1:j2][:2]))
    if other or got.split("\n")[:-1] == want:
        sys.exit("policy_part: %s differs from the base and the copied lines by more than the header: %s"
                 % (path, "; ".join(other) or "no header"))
    print("policy_part_check=ok")
    return 0


def main():
    args = sys.argv[1:]
    if len(args) == 3 and args[1] == "check":
        part(args[0])   # its refusals first (e3-type-b.txt lines 8-45 against read-stop.md 159-196)
        return check(args[0], args[2])
    if len(args) not in (1, 2) or (len(args) == 2 and args[1] != "--write"):
        sys.exit("usage: policy_part.py BASE [--write]")
    rev = args[0]
    text = part(rev)
    if len(args) == 1:
        sys.stdout.write(text)
        return 0
    base = blob(rev, "target/secpol/lab-policy.txt")
    if base.count("\n") != 501 or not base.endswith("\n"):
        sys.exit("policy_part: lab-policy.txt at %s is not 501 lines" % rev)
    with open("target/secpol/lab-policy.txt", encoding="utf-8") as f:
        now = f.read()
    if now != base:
        sys.exit("policy_part: target/secpol/lab-policy.txt is not its blob at %s (written once, from the base)" % rev)
    with open("target/secpol/lab-policy.txt", "w", encoding="utf-8") as f:
        f.write(base + text)
    print("policy_part: appended %d lines" % text.count("\n"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
