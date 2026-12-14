"""T-21 scope item 3: docs/evidence/T-21/bash_names_scan.py's forms on single lines. The base's verify.sh line 131
(`mapfile -t LINES < "$RUNS"`) is found; the renamed line and a read of the array are not; the other forms find their
names; a comment is not read."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import bash_names_scan as S  # noqa: E402


def names(line):
    code = __import__("re").sub(r"(^|\s)#.*$", r"\1", line)
    return sorted({m.group("name") for rx in S.FORMS for m in rx.finditer(code)})


class Forms(unittest.TestCase):
    def test_the_base_line_is_found(self):
        self.assertEqual(names('mapfile -t LINES < "$RUNS" || exit 2'), ["LINES"])

    def test_the_renamed_line_and_a_read_are_not(self):
        self.assertEqual(names('mapfile -t RUN_LINES < "$RUNS" || exit 2   # not LINES, which bash sets'), [])
        self.assertEqual(names('for line in "${LINES[@]}"; do'), [])
        self.assertEqual(names('mapfile -t PLINES < "$PLANTED" || exit 2'), [])

    def test_other_forms(self):
        for line, want in [("COLUMNS=80", ["COLUMNS"]), ("local SECONDS=0", ["SECONDS"]), ("read -r a LINES", ["LINES"]),
                           ("for RANDOM in 1 2; do", ["RANDOM"]), ("printf -v UID '%s' 1", ["UID"]),
                           ("getopts ab OPTARG", ["OPTARG"]), ("(( LINENO = 3 ))", ["LINENO"]),
                           ("declare -a FUNCNAME", ["FUNCNAME"]), ("x=1; PPID+=2", ["PPID"]),
                           ("BASH_REMATCH[0]=x", ["BASH_REMATCH"]), ("echo $LINES", []), ("# LINES=3", [])]:
            self.assertEqual(names(line), want, line)


if __name__ == "__main__":
    unittest.main()
