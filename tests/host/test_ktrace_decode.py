"""T-05 (rulings R66, R70): `make ktrace-decode RUN=<lab run>` in a scratch repository (tests/host/scratch_repo.py: the
real Makefile, a fake traceprinter in the fake SDP's host tree; no QNX, no license).

It decodes the kernel traces of one traced lab run of the current card: every row of the run's ktrace.txt with
match=yes, each twice, into build/ktrace/<run>/. It refuses a run that is not COMPLETE, a trace report that is not
OK, a .kev that is missing, empty or not the file the report records, a decoder that fails or writes nothing, and
two passes that differ. decode.txt records the tool, its hash, the commands and every input and output hash, with
the home folder as ~. It writes nothing outside build/. The real traceprinter's behaviour is UNVERIFIED here."""

import hashlib
import os
import re
import tempfile
import unittest

from scratch_repo import ScratchRepo

RUN = "lab-20261114T000000Z"
RUN_DIR = "docs/evidence/T-02/runs/" + RUN
KEV = {"C6": b"\x00\x01kernel trace of C6\xff" * 30, "C7": b"\x00\x02kernel trace of C7\xfe" * 40}
# The stand-in writes two version lines and one line per 16 input bytes to the -o file, like a decoder would.
FAKE_TRACEPRINTER = r'''#!/bin/sh
in='' out=''
while [ $# -gt 0 ]; do
  case "$1" in -f) in=$2; shift 2 ;; -o) out=$2; shift 2 ;; *) shift ;; esac
done
[ -n "${FAKE_TP_FAIL:-}" ] && { echo "traceprinter: cannot decode" >&2; exit 1; }
[ -n "${FAKE_TP_EMPTY:-}" ] && { : > "$out"; exit 0; }
{
  echo "TRACEPRINTER version 1.02"
  echo "TRACEPARSER LIBRARY version 1.02"
  od -An -tx1 -v "$in"
  [ -n "${FAKE_TP_COUNTER:-}" ] && { echo x >> "$FAKE_TP_COUNTER"; wc -l < "$FAKE_TP_COUNTER"; }
} > "$out"
exit 0
'''


def sha(data):
    return hashlib.sha256(data).hexdigest()


def report(rows, overall="OK", usable=None):
    usable = usable or {}
    lines = ["ktrace_rows=%s" % " ".join(sorted(rows))]
    for r, (data, match) in sorted(rows.items()):
        lines.append("row=%s state=ok tracelogger_exit=0 kev_bytes=%d kev_sha256=%s dump_bytes=%d dump_sha256=%s "
                     "match=%s tracelogger_sha256=%s sdp_tracelogger_sha256=%s tracelogger_match=yes logger_lines=0 "
                     "usable=%s" % (r, len(data), sha(data), len(data), sha(data), match, "7" * 64, "7" * 64,
                                    usable.get(r, "yes" if match == "yes" else "no")))
    return "\n".join(lines) + "\noverall=%s\n" % overall


class KtraceDecodeTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._tmp.name)
        self.tp = os.path.join(self.r.sdp, "host", "linux", "x86_64", "usr", "bin", "traceprinter")
        os.makedirs(os.path.dirname(self.tp), exist_ok=True)   # T-01c: the helper's SDP layout makes usr/bin
        with open(self.tp, "w", encoding="utf-8") as f:
            f.write(FAKE_TRACEPRINTER)
        os.chmod(self.tp, 0o755)
        # T-01e (R282 Q8, the stated reason): ktrace-decode checks its host traceprinter against the SDP's package
        # descriptors, so the fake SDP lists it, as the real SDP's descriptor lists its own (T-01e host-tp-fact.txt)
        self.r.write_descriptor()
        self.out = "build/ktrace/" + RUN

    def tearDown(self):
        self._tmp.cleanup()

    def run_folder(self, rows=None, overall="OK", status="COMPLETE", usable=None, skip=()):
        rows = rows if rows is not None else {r: (d, "yes") for r, d in KEV.items()}
        self.r.write(RUN_DIR + "/ktrace.txt", report(rows, overall, usable))
        self.r.write(RUN_DIR + "/result.txt", "status=%s\nreason=x\n" % status)
        os.makedirs(self.r.path(RUN_DIR + "/ktrace"), exist_ok=True)
        for r, (data, _) in rows.items():
            if r not in skip:
                with open(self.r.path(RUN_DIR + "/ktrace/%s.kev" % r), "wb") as f:
                    f.write(data)
        self.r.git("add", "-f", "docs/evidence/T-02/runs")
        self.r.commit("a traced run")

    def decode(self, run=RUN, env=None):
        return self.r.make("ktrace-decode", "RUN=%s" % run, extra_env=env)

    def read_bytes(self, rel):
        with open(self.r.path(rel), "rb") as f:
            return f.read()

    def test_both_rows_are_decoded_twice_and_recorded(self):
        self.run_folder(usable={"C6": "no"})          # a row need not be usable to be decoded, only be the guest's file
        home = self._tmp.name                           # the fake SDP is under it, so its path must show as ~
        rc, out = self.decode(env={"HOME": home})
        self.assertEqual(rc, 0, out)
        rec = self.r.read(self.out + "/decode.txt")
        self.assertIn("run=%s\n" % RUN, rec)
        self.assertIn("traceprinter=~/sdp/host/linux/x86_64/usr/bin/traceprinter\n", rec)
        self.assertIn("traceprinter_sha256=%s\n" % sha(FAKE_TRACEPRINTER.encode()), rec)
        self.assertNotIn(home, rec)
        self.assertNotIn(home, out)
        for r, data in KEV.items():
            text = self.read_bytes("%s/%s.txt" % (self.out, r))
            self.assertTrue(text.startswith(b"TRACEPRINTER version 1.02\nTRACEPARSER LIBRARY version 1.02\n"))
            self.assertIn("row=%s usable=%s\n" % (r, "no" if r == "C6" else "yes"), rec)
            self.assertIn("kev=%s/ktrace/%s.kev kev_bytes=%d kev_sha256=%s\n" % (RUN_DIR, r, len(data), sha(data)), rec)
            self.assertIn("text=%s/%s.txt text_bytes=%d text_sha256=%s second_pass=identical\n"
                          % (self.out, r, len(text), sha(text)), rec)
            self.assertIn("command=timeout 300 ~/sdp/host/linux/x86_64/usr/bin/traceprinter -f %s/ktrace/%s.kev -o "
                          "%s/%s.txt\n" % (RUN_DIR, r, self.out, r), rec)
            self.assertFalse(os.path.exists(self.r.path("%s/%s.pass2.txt" % (self.out, r))))
        self.assertEqual(rec.count("text_head=TRACEPRINTER version 1.02|TRACEPARSER LIBRARY version 1.02|\n"), 2)
        self.assertEqual(rec.count("console_bytes=0\n"), 2)
        self.assertEqual(self.r.git("status", "--porcelain"), "")      # nothing written outside build/

    def test_a_row_whose_dump_is_not_the_guests_file_is_not_decoded(self):
        self.run_folder({"C6": (KEV["C6"], "no"), "C7": (KEV["C7"], "yes")}, skip=("C6",))
        rc, out = self.decode()
        self.assertEqual(rc, 0, out)
        self.assertEqual(sorted(f for f in os.listdir(self.r.path(self.out)) if f.endswith(".txt")),
                         ["C7.txt", "decode.txt"])
        self.assertNotIn("row=C6", self.r.read(self.out + "/decode.txt"))

    def test_two_passes_that_differ_are_refused(self):
        self.run_folder()
        rc, out = self.decode(env={"FAKE_TP_COUNTER": os.path.join(self._tmp.name, "counter")})
        self.assertNotEqual(rc, 0, out)
        self.assertRegex(out, r"two decodes of %s/ktrace/C6\.kev differ" % re.escape(RUN_DIR))

    def test_a_failing_or_silent_decoder_is_refused(self):
        self.run_folder()
        rc, out = self.decode(env={"FAKE_TP_FAIL": "1"})
        self.assertNotEqual(rc, 0, out)
        self.assertIn("traceprinter failed on %s/ktrace/C6.kev (pass 1;" % RUN_DIR, out)
        self.assertIn("traceprinter: cannot decode", self.r.read(self.out + "/C6.pass1.console"))
        rc, out = self.decode(env={"FAKE_TP_EMPTY": "1"})
        self.assertNotEqual(rc, 0, out)
        self.assertIn("traceprinter wrote no text for %s/ktrace/C6.kev (pass 1)" % RUN_DIR, out)

    def test_the_trace_file_must_be_the_one_the_report_records(self):
        self.run_folder()
        with open(self.r.path(RUN_DIR + "/ktrace/C7.kev"), "ab") as f:
            f.write(b"x")
        rc, out = self.decode()
        self.assertNotEqual(rc, 0, out)
        self.assertIn("%s/ktrace/C7.kev (%d %s) is not the file ktrace.txt records (%d %s)" % (
            RUN_DIR, len(KEV["C7"]) + 1, sha(KEV["C7"] + b"x"), len(KEV["C7"]), sha(KEV["C7"])), out)
        for data, needle in ((None, "missing or empty"), (b"", "missing or empty")):
            with self.subTest(data=data):
                path = self.r.path(RUN_DIR + "/ktrace/C7.kev")
                if os.path.exists(path):
                    os.remove(path)
                if data is not None:
                    with open(path, "wb") as f:
                        f.write(data)
                rc, out = self.decode()
                self.assertNotEqual(rc, 0, out)
                self.assertIn("%s %s/ktrace/C7.kev" % (needle, RUN_DIR), out)

    def test_runs_that_are_not_evidence_are_refused(self):
        self.run_folder(overall="PROBLEM")
        rc, out = self.decode()
        self.assertNotEqual(rc, 0, out)
        self.assertIn("ktrace.txt does not say overall=OK", out)
        self.run_folder(status="INCONCLUSIVE")
        rc, out = self.decode()
        self.assertNotEqual(rc, 0, out)
        self.assertIn("%s is not a COMPLETE run" % RUN_DIR, out)
        self.run_folder({"C7": (KEV["C7"], "no")})
        rc, out = self.decode()
        self.assertNotEqual(rc, 0, out)
        self.assertIn("ktrace.txt has no row with match=yes", out)
        self.assertFalse(os.path.exists(self.r.path(self.out)))

    def test_run_names(self):
        self.run_folder()
        for run in ("", "lab", "sim-20261114T000000Z", "lab-m1-20261114T000000Z", "../x", "lab-20261114T000000Z/..",
                    "lab-20261114T000000"):
            with self.subTest(run=run):
                rc, out = self.decode(run)
                self.assertNotEqual(rc, 0, out)
                self.assertIn("RUN must be a lab run id of the current card", out)
        rc, out = self.decode("lab-20261114T010101Z")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("no docs/evidence/T-02/runs/lab-20261114T010101Z/ktrace.txt (not a traced lab run)", out)

    def test_no_traceprinter_is_refused(self):
        self.run_folder()
        os.remove(self.tp)
        rc, out = self.decode()
        self.assertNotEqual(rc, 0, out)
        self.assertIn("no traceprinter in the SDP host tree", out)

    def test_a_stale_result_is_removed_first(self):
        self.run_folder()
        self.r.write(self.out + "/old.txt", "left over\n")
        rc, out = self.decode()
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(self.r.path(self.out + "/old.txt")))


if __name__ == "__main__":
    unittest.main()


class KtraceDecodeRunDir(unittest.TestCase):
    """T-04c (plan.md 2.2): `make ktrace-decode RUN_DIR=docs/evidence/<card>/runs/<run>` decodes a committed lab or
    matrix run of any card: its ktrace.txt and each .kev it decodes must be tracked files; RUN keeps its meaning."""
    setUp = KtraceDecodeTest.setUp            # the same scratch repository and fake traceprinter, not its tests
    tearDown = KtraceDecodeTest.tearDown
    OTHER = "docs/evidence/T-01/runs/matrix-ctl-20261114T000000Z"
    M5 = b"\x00\x05kernel trace of M5\xfd" * 20

    def other_run(self, commit=True, kev_tracked=True):
        self.r.write(self.OTHER + "/ktrace.txt", report({"M5": (self.M5, "yes")}))
        self.r.write(self.OTHER + "/result.txt", "status=COMPLETE\nreason=x\n")
        os.makedirs(self.r.path(self.OTHER + "/ktrace"), exist_ok=True)
        with open(self.r.path(self.OTHER + "/ktrace/M5.kev"), "wb") as f:
            f.write(self.M5)
        if commit:
            self.r.git("add", "-f", self.OTHER + "/ktrace.txt", self.OTHER + "/result.txt")
            if kev_tracked:
                self.r.git("add", "-f", self.OTHER + "/ktrace/M5.kev")
            self.r.commit("another card's matrix run")

    def test_a_committed_matrix_run_of_another_card(self):
        self.other_run()
        rc, out = self.r.make("ktrace-decode", "RUN_DIR=" + self.OTHER)
        self.assertEqual(rc, 0, out)
        rec = self.r.read("build/ktrace/matrix-ctl-20261114T000000Z/decode.txt")
        self.assertIn("run=matrix-ctl-20261114T000000Z\n", rec)
        self.assertIn("kev=%s/ktrace/M5.kev kev_bytes=%d kev_sha256=%s\n" % (self.OTHER, len(self.M5), sha(self.M5)),
                      rec)
        self.assertEqual(self.r.git("status", "--porcelain"), "")

    def test_red_an_uncommitted_run_or_trace_is_refused(self):
        self.other_run(commit=False)
        rc, out = self.r.make("ktrace-decode", "RUN_DIR=" + self.OTHER)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("%s/ktrace.txt is not a committed file" % self.OTHER, out)

    def test_red_an_untracked_trace_file_is_refused(self):
        self.other_run(kev_tracked=False)
        rc, out = self.r.make("ktrace-decode", "RUN_DIR=" + self.OTHER)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("%s/ktrace/M5.kev is not a committed file" % self.OTHER, out)

    def test_red_bad_arguments(self):
        self.other_run()
        for args, needle in ((("RUN_DIR=" + self.OTHER, "RUN=" + RUN), "give RUN or RUN_DIR, not both"),
                             (("RUN_DIR=build/" + self.OTHER,), "RUN_DIR must be docs/evidence/<card>/runs/"),
                             (("RUN_DIR=docs/evidence/T-01/runs/../runs/matrix-ctl-20261114T000000Z",),
                              "RUN_DIR must be docs/evidence/<card>/runs/"),
                             (("RUN_DIR=docs/evidence/T-01/runs/sim-20261114T000000Z",),
                              "RUN_DIR must be docs/evidence/<card>/runs/")):
            with self.subTest(args=args):
                rc, out = self.r.make("ktrace-decode", *args)
                self.assertNotEqual(rc, 0, out)
                self.assertIn(needle, out)
