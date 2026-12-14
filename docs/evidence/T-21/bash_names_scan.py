#!/usr/bin/env python3
"""T-21 scope item 3 (R426): every tracked shell script, searched for an assignment to a name bash sets itself.

The names (the card's list; IFS left aside): LINES, COLUMNS, RANDOM, SECONDS, LINENO, HISTCMD, PIPESTATUS, BASH_*,
FUNCNAME, GROUPS, PPID, UID, EUID, OPTIND, OPTARG. The scripts: every tracked file named *.sh, and every other tracked
file whose first line is a sh or bash #! line. An assignment is any of: NAME=, NAME+=, NAME[...]= (alone, or after
local, declare, typeset, export or readonly, or as a command's prefix), `declare/local/... [-opts] NAME`, `read [-opts]
... NAME`, `mapfile/readarray [-opts] NAME`, `for NAME in`, `printf -v NAME`, `getopts OPTSTRING NAME`, `let NAME=`,
`(( NAME = ...))`, `unset NAME`. Comments (a # at a word start, outside quotes is not parsed: the line from an
unquoted-looking `#` on) are cut first; a hit inside a quoted string is still printed (read it by hand).
Prints the scripts' count, one line per hit (file:line, the name, the line), then `HITS=<n>`. Exit 0 always (a scan);
2 when git cannot list the files. Usage (repository root): python3 -I -B docs/evidence/T-21/bash_names_scan.py
"""
import re
import subprocess
import sys

NAMES = r"(?:LINES|COLUMNS|RANDOM|SECONDS|LINENO|HISTCMD|PIPESTATUS|BASH_\w+|BASHPID|FUNCNAME|GROUPS|PPID|UID|EUID" \
        r"|OPTIND|OPTARG)"
N = r"(?P<name>" + NAMES + r")\b"
FORMS = [
    re.compile(r"(?:^|[\s;&|({`])" + N + r"(?:\[[^\]]*\])?\+?="),                                # NAME= NAME+= NAME[i]=
    re.compile(r"\b(?:declare|local|typeset|export|readonly)(?:\s+-\w+)*\s+(?:\w+(?:=\S*)?\s+)*" + N),
    re.compile(r"\bread(?:\s+-\w+(?:\s+\S+)?)*(?:\s+\w+)*\s+" + N),
    re.compile(r"\b(?:mapfile|readarray)(?:\s+-\w+(?:\s+\S+)?)*\s+" + N),
    re.compile(r"\bfor\s+" + N + r"\s+in\b"),
    re.compile(r"\bprintf\s+-v\s+" + N),
    re.compile(r"\bgetopts\s+\S+\s+" + N),
    re.compile(r"\blet\s+" + N + r"\s*="),
    re.compile(r"\(\(\s*" + N + r"\s*[-+*/%]?="),
    re.compile(r"\bunset(?:\s+-\w+)*\s+" + N),
]


def scripts():
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True, timeout=60).stdout
    files = [f for f in out.decode("utf-8", "replace").split("\0") if f]
    picked = []
    for f in files:
        if f.endswith(".sh"):
            picked.append(f)
            continue
        try:
            with open(f, "rb") as fh:
                first = fh.readline(200)
        except OSError:
            continue
        if re.match(rb"#!\s*(?:/usr)?/bin/(?:env\s+)?(?:ba)?sh\b", first):
            picked.append(f)
    return picked


def main():
    try:
        files = scripts()
    except (subprocess.SubprocessError, OSError) as e:
        print("bash_names_scan: git ls-files failed: %s" % e)
        return 2
    print("SCRIPTS %d (tracked *.sh, and tracked files with a sh or bash #! line)" % len(files))
    hits = 0
    for f in files:
        with open(f, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().split("\n")
        for i, line in enumerate(lines, 1):
            code = re.sub(r"(^|\s)#.*$", r"\1", line)
            found = sorted({m.group("name") for rx in FORMS for m in rx.finditer(code)})
            for name in found:
                hits += 1
                print("HIT %s:%d %s: %s" % (f, i, name, line.strip()[:160]))
    print("HITS=%d" % hits)
    return 0


if __name__ == "__main__":
    sys.exit(main())
