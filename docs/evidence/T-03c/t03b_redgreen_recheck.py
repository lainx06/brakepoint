#!/usr/bin/env python3
"""T-03c, ruling R128 #7: T-03b's red/green records re-checked with the fixed test-result parser, in a throwaway clone.
Nothing committed is edited: the scripts are changed only inside the clone, which is deleted at the end.

    python3 -I docs/evidence/T-03c/t03b_redgreen_recheck.py               # run the four scripts, compare, keep outputs
    python3 -I docs/evidence/T-03c/t03b_redgreen_recheck.py --from-saved  # compare the outputs a run kept, no re-run

T-03b's four red/green scripts and their committed records:
  - r103_redgreen.py and r104_redgreen.py read unittest's failure blocks with the parser T-03c's milestone 1 found
    flawed (it expects the dashes right after "FAIL: ...", so a test with a docstring was read as passing). In the
    clone, that parser is replaced by the fixed one (redgreen.py's, `753a429`), with its count check: each module's
    failure blocks must equal its FAIL/ERROR lines and unittest's own FAILED totals, or an ERROR entry is added.
  - m3_redgreen.py and r101_redgreen.py read the failures from the "FAIL: <name> (<id>)" header lines, split on the
    "=====" lines; a docstring line does not change that, so they run as committed.
Each script runs once, in the clone, with its record's own arguments, the GIT_* variables removed (R43); its CHECK
lines and its last line are compared with the committed record's. A difference is printed in full, never hidden.
Each script's whole output is kept in docs/evidence/T-03c/t03b-recheck/<script>.txt (temporary folders masked as
<tmp>); --from-saved compares those kept outputs again, for a change of the comparison alone. Exit 0 if every comparison
is equal.
"""

import difflib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
# script -> (its arguments as the record names them, the record)
SCRIPTS = {
    "r103_redgreen.py": (["259f100", "c3222c3"], "r103-redgreen.txt"),
    "r104_redgreen.py": (["2d3b54a", "7495fb3"], "r104-redgreen.txt"),
    "m3_redgreen.py": (["89ac9b3"], "m3-redgreen.txt"),
    "r101_redgreen.py": (["183c142"], "r101-redgreen.txt"),
}
OLD_PARSER = '''        for m in re.finditer(r"(?ms)^(FAIL|ERROR): \\w+ \\(([\\w.]+)\\)[^\\n]*\\n-+\\n(.*?)(?=^={20,}|^-{20,}\\nRan )", out):
            if status.get(m.group(2)) != "ERROR":
                status[m.group(2)] = m.group(1)
            texts[m.group(2)] = texts.get(m.group(2), "") + m.group(3)
'''
NEW_PARSER = '''        blocks = list(re.finditer(r"(?ms)^(FAIL|ERROR): \\w+ \\(([\\w.]+)\\)[^\\n]*\\n(?:(?!-{20,}\\n)[^\\n]*\\n)?-{20,}\\n"
                                  r"(.*?)(?=^={20,}|^-{20,}\\nRan )", out))   # T-03c R128 #7: the fixed parser
        for m in blocks:
            if status.get(m.group(2)) != "ERROR":
                status[m.group(2)] = m.group(1)
            texts[m.group(2)] = texts.get(m.group(2), "") + m.group(3)
        heads = len(re.findall(r"(?m)^(?:FAIL|ERROR): ", out))
        tot = re.search(r"(?m)^FAILED \\((?:failures=(\\d+))?(?:, )?(?:errors=(\\d+))?\\)", out)
        said = (int(tot.group(1) or 0) + int(tot.group(2) or 0)) if tot else 0
        if not (len(blocks) == heads == said):
            status["%s (failure blocks %d, FAIL/ERROR lines %d, unittest's total %d)" % (mod, len(blocks), heads,
                                                                                         said)] = "ERROR"
'''


def kept(text):
    """The lines a comparison keeps: every CHECK line and the script's own last line (its verdict; a record's trailing
    `exit=N` line, added when the record was saved, is not the script's), with every 40-digit commit hash masked: the
    gate tests name the commits of their own scratch repositories, new on every run."""
    lines = [re.sub(r"\b[0-9a-f]{40}\b", "<commit>", l) for l in text.splitlines() if l.strip()]
    # a record's CHECK line may cut its message short inside such a hash: mask a hash after "commit"/"HEAD"/"previous"
    lines = [re.sub(r"\b(commit|HEAD|previous) [0-9a-f]{7,40}", r"\1 <commit>", l) for l in lines]
    lines = [l for l in lines if not re.fullmatch(r"exit=\d+", l)]
    return [l for l in lines if l.startswith("CHECK ")] + lines[-1:]


SAVED = os.path.join(HERE, "t03b-recheck")


def main():
    from_saved = sys.argv[1:] == ["--from-saved"]
    if sys.argv[1:] not in ([], ["--from-saved"]):
        print(__doc__)
        return 2
    tmp = tempfile.mkdtemp()
    bad = 0
    try:
        clone = os.path.join(tmp, "repo")
        if from_saved:
            print("compared from the outputs a full run kept in docs/evidence/T-03c/t03b-recheck/ (no script re-run)")
        else:
            subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", REPO, clone], check=True, env=ENV)
            head = subprocess.run(["git", "-C", clone, "rev-parse", "HEAD"], capture_output=True, text=True,
                                  env=ENV).stdout.strip()
            print("throwaway clone of %s" % head)
        for name, (args, record) in SCRIPTS.items():
            if from_saved:
                with open(os.path.join(SAVED, name[:-3] + ".txt"), encoding="utf-8") as f:
                    out = f.read()
                rc_line = "kept output sha256 %s" % __import__("hashlib").sha256(out.encode()).hexdigest()[:16]
                with open(os.path.join(REPO, "docs", "evidence", "T-03b", record), encoding="utf-8") as f:
                    then = kept(f.read())
                now = kept(out)
                same = now == then
                print("== %s %s (%s): %d CHECK lines kept, %d in %s: %s" % (
                    name, " ".join(args), rc_line, sum(l.startswith("CHECK ") for l in now),
                    sum(l.startswith("CHECK ") for l in then), record, "the same" if same else "DIFFERENT"))
                if not same:
                    bad = 1
                    for l in difflib.unified_diff(then, now, record, "kept", lineterm="", n=1):
                        print("   " + l)
                continue
            path = os.path.join(clone, "docs", "evidence", "T-03b", name)
            with open(path, encoding="utf-8") as f:
                src = f.read()
            how = "as committed"
            if OLD_PARSER in src:
                assert src.count(OLD_PARSER) == 1, name
                with open(path, "w", encoding="utf-8") as f:
                    f.write(src.replace(OLD_PARSER, NEW_PARSER))
                how = "with the fixed parser and its count check (changed in the clone only)"
            p = subprocess.run([sys.executable, "-I", path] + args, cwd=clone, capture_output=True, text=True,
                               timeout=7200, env=ENV)
            os.makedirs(SAVED, exist_ok=True)
            with open(os.path.join(SAVED, name[:-3] + ".txt"), "w", encoding="utf-8") as f:   # the whole output
                f.write(re.sub(r"/tmp/claude-[0-9]+/tmp[A-Za-z0-9_]+", "<tmp>", p.stdout + p.stderr))
            with open(os.path.join(REPO, "docs", "evidence", "T-03b", record), encoding="utf-8") as f:
                committed = f.read()
            now, then = kept(p.stdout), kept(committed)
            same = now == then
            print("== %s %s, %s: exit %d; %d CHECK lines now, %d in %s: %s" % (
                name, " ".join(args), how, p.returncode, sum(l.startswith("CHECK ") for l in now),
                sum(l.startswith("CHECK ") for l in then), record, "the same" if same else "DIFFERENT"))
            if not same:
                bad = 1
                for l in difflib.unified_diff(then, now, record, "now", lineterm="", n=1):
                    print("   " + l)
    finally:
        shutil.rmtree(tmp)
    print("T-03b red/green re-check: %s" % ("every record reproduced" if not bad else "a record differs (above)"))
    return bad


if __name__ == "__main__":
    sys.exit(main())
