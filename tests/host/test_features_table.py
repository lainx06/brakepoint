"""host/features_table.py: one row per check, each from the run whose profile matches; missing or inconsistent
evidence is INCONCLUSIVE, never PASS."""

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest

HOST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "host")
SCRIPT = os.path.join(HOST_DIR, "features_table.py")
sys.path.insert(0, HOST_DIR)
import features_table  # noqa: E402

PROFILES = sorted({c[4] for c in features_table.CHECKS})
PROGS = {pr: [(c[0], c[1]) for c in features_table.CHECKS if c[4] == pr] for pr in PROFILES}
FEAT = PROGS["features"]


def section(prog, fid, verdict="PASS", rc=None, extra="k=v", feature_lines=1, ended=True):
    rc = features_table.EXIT_FOR[verdict] if rc is None else rc
    s = "=== CRASHLAB BEGIN %s\r\n" % prog
    for _ in range(feature_lines):
        s += "FEATURE %s %s reason=because %s\r\n" % (fid, verdict, extra)
    if ended:
        s += "=== CRASHLAB END %s rc=%d\r\n" % (prog, rc)
    return s


def all_pass_log(profile="features"):
    return "boot noise\r\n" + "".join(section(p, f) for p, f in PROGS[profile]) + "=== CRASHLAB DONE rc=0\r\n"


def log_of(*parts):
    """A complete log around the given text: T-01b scope 3 requires exactly one DONE line (host/evidence.py)."""
    return "boot noise\r\n" + "".join(parts) + "=== CRASHLAB DONE rc=0\r\n"


def rest(start=1):
    return [section(p, f) for p, f in FEAT[start:]]


BIN_SHA = "9" * 64
RAW_SHA = "8" * 64
IMG_SHA = "7" * 64
# The default locks are the repo's (locks/, since T-02); the fixture's QEMU identity is the one the real lock pins.
with open(os.path.join(HOST_DIR, "..", "locks", "host-tools.lock"), encoding="utf-8") as _f:
    QEMU_LINE = [l for l in _f.read().splitlines() if l.startswith("qemu-system-x86_64 ")][0]
QEMU_SHA, QEMU_VER = QEMU_LINE.split(" sha256=", 1)[1].split(" version=", 1)


def sha(text):
    return hashlib.sha256(text.encode("latin-1")).hexdigest()


class Runs:
    """Temporary run folders, each a complete, self-consistent run of the given profile (T-01b scope 2: the evidence
    files must agree, and the build stamp must be clean); add() returns the folder path."""

    def __init__(self):
        self._t = tempfile.TemporaryDirectory()
        self.n = 0

    def add(self, log, profile="features", status="COMPLETE", dumps="OK", change=None):
        """change=(file, old, new[, keep_hashes]) edits one file; the manifest hash records follow the edited
        manifest unless keep_hashes is true."""
        self.n += 1
        suite = profile                       # features, secpol and trace runs: the suite is named after the profile
        run = "%s-20261110T%06dZ" % (suite, self.n)
        path = os.path.join(self._t.name, run)
        os.makedirs(path)
        man = ("profile=%s\nmutant=none\ngit_commit=%s\ngit_modified_tracked_files=0\ngit_untracked_target_files=0\n"
               "src_blob_files=1\nsrc_blob_mismatches=0\nstage_blob_mismatches=0\n# sha256\n%s  stage/bin/fc_x\n"
               "%s  output/ifs.bin\n" % (profile, "a" * 40, BIN_SHA, IMG_SHA))
        files = {"serial.log": "dump /data/crashlab/bin/fc_x: 10 B, sha256 %s, matches manifest: yes\r\n%s"
                               % (BIN_SHA, log),
                 "result.txt": "status=%s\nreason=x\nstopped_by=guest\nqemu_exit=0\ndump_check_rc=0\n"
                               "qemu_binary_after=OK\nimage_check_before=OK\nimage_check_after=OK\n" % status,
                 "image-check.txt": "before launch:\n%s  output/ifs.bin\nafter the run:\n%s  output/ifs.bin\n"
                                    % (IMG_SHA, IMG_SHA),
                 "dumps.txt": "raw_serial_log_sha256=%s\ndump fc_x: yes\noverall=%s\n" % (RAW_SHA, dumps),
                 "serial-raw.sha256": "%s  raw serial log\n" % RAW_SHA,
                 "deploy-manifest.txt": man,
                 "env.txt": "run_id=%s\nsuite=%s\nprofile=%s\nmutant=none\naccelerator=tcg\nmanifest_sha256=@@\n"
                            "qemu_version=%s\nqemu_identity=PINNED sha256=%s version=%s\n"
                            % (run, suite, profile, QEMU_VER, QEMU_SHA, QEMU_VER),
                 "commands.txt": "make: make %s\nqemu-run: host/qemu-run.sh --mode headless --accel tcg --runs-dir "
                                 "docs/evidence/T-01b/runs --suite %s --timeout 1200\n" % (suite, suite)}
        keep = False
        if change:
            name, old, new = change[:3]
            keep = len(change) > 3 and change[3]
            assert old in files[name], (name, old)
            files[name] = files[name].replace(old, new)
        files["env.txt"] = files["env.txt"].replace("@@", sha(man) if keep else sha(files["deploy-manifest.txt"]))
        files["deploy-manifest.sha256"] = (sha(man) if keep else sha(files["deploy-manifest.txt"])) + "\n"
        self.last_sha = files["deploy-manifest.sha256"].strip()
        for name, text in files.items():
            with open(os.path.join(path, name), "w", encoding="utf-8", newline="") as f:
                f.write(text)
        return path

    def close(self):
        self._t.cleanup()


class TestRows(unittest.TestCase):
    def setUp(self):
        self.r = Runs()

    def tearDown(self):
        self.r.close()

    def feature_rows(self, log, **kw):
        rows = features_table.rows([self.r.add(log, **kw)])
        return rows[:len(FEAT)]

    def verdicts(self, log, **kw):
        rows = self.feature_rows(log, **kw)
        return [r[1] for r in rows], [r[2] for r in rows]

    def test_all_pass(self):
        rows = self.feature_rows(all_pass_log())
        self.assertEqual([r[1] for r in rows], ["PASS"] * len(FEAT))
        self.assertEqual(rows[0][2], "reason=because k=v")
        self.assertEqual(rows[0][5], "profile features, manifest %s" % self.r.last_sha[:12])

    def test_fail_and_not_available_are_kept(self):
        log = log_of(section(*FEAT[0], verdict="FAIL"), section(*FEAT[1], verdict="NOT_AVAILABLE"), *rest(2))
        v, _ = self.verdicts(log)
        self.assertEqual(v[:3], ["FAIL", "NOT_AVAILABLE", "PASS"])

    def test_missing_section_is_inconclusive(self):
        v, detail = self.verdicts(log_of(*rest()))
        self.assertEqual(v[0], "INCONCLUSIVE")
        self.assertIn("no complete BEGIN/END", detail[0])

    def test_unended_section_is_inconclusive(self):
        v, detail = self.verdicts(section(*FEAT[0], ended=False))
        self.assertEqual(v, ["INCONCLUSIVE"] * len(FEAT))
        self.assertIn("section %s never ended" % FEAT[0][0], detail[0])   # R41: its own message

    def test_no_feature_line_is_inconclusive(self):
        v, detail = self.verdicts(log_of(section(*FEAT[0], feature_lines=0), *rest()))
        self.assertEqual(v[0], "INCONCLUSIVE")
        self.assertIn("0 FEATURE lines", detail[0])

    def test_two_feature_lines_are_inconclusive(self):
        v, detail = self.verdicts(log_of(section(*FEAT[0], feature_lines=2), *rest()))
        self.assertEqual(v[0], "INCONCLUSIVE")
        self.assertIn("2 FEATURE lines in %s" % FEAT[0][0], detail[0])   # R41: its own message

    # Codex round 2, R2-03 (R42): every FEATURE line must have the whole format, or the row is INCONCLUSIVE naming it
    def test_malformed_feature_line_is_inconclusive_naming_it(self):
        fid = FEAT[0][1]
        good = "FEATURE %s PASS reason=because k=v" % fid
        for what, line, extra in (
                ("a word after the reason value (Codex round 2)", "FEATURE %s PASS reason=because BROKEN k=v" % fid,
                 None),
                ("an extra line without reason= (the wrong-checkout R2-03)", "FEATURE %s PASS" % fid, good),
                ("a verdict that is not PASS, FAIL or NOT_AVAILABLE", "FEATURE %s OK reason=because k=v" % fid, None),
                ("no reason= field", "FEATURE %s PASS k=v" % fid, None),
                ("a field without '='", "FEATURE %s PASS reason=because k=v junk" % fid, None),
                ("trailing space", "FEATURE %s PASS reason=because k=v " % fid, None),
                ("FEATURE alone", "FEATURE", good)):
            with self.subTest(what=what):
                body = (extra + "\r\n" + line) if extra else line
                sec = "=== CRASHLAB BEGIN %s\r\n%s\r\n=== CRASHLAB END %s rc=0\r\n" % (FEAT[0][0], body, FEAT[0][0])
                v, detail = self.verdicts(log_of(sec, *rest()))
                self.assertEqual(v[0], "INCONCLUSIVE")
                self.assertEqual(detail[0], "malformed FEATURE line: %r" % line)
                self.assertEqual(v[1:], ["PASS"] * (len(FEAT) - 1))

    def test_well_formed_feature_lines_still_pass(self):
        fid = FEAT[0][1]
        for line, want in (("FEATURE %s PASS reason=because" % fid, "reason=because"),
                           ("FEATURE %s PASS reason=because k= j=2" % fid, "reason=because k= j=2")):
            with self.subTest(line=line):
                sec = "=== CRASHLAB BEGIN %s\r\n%s\r\n=== CRASHLAB END %s rc=0\r\n" % (FEAT[0][0], line, FEAT[0][0])
                v, detail = self.verdicts(log_of(sec, *rest()))
                self.assertEqual((v[0], detail[0]), ("PASS", want))

    def test_wrong_id_is_inconclusive(self):
        v, detail = self.verdicts(log_of(section(FEAT[0][0], "something_else"), *rest()))
        self.assertEqual(v[0], "INCONCLUSIVE")
        self.assertIn("expected %s" % FEAT[0][1], detail[0])

    def test_pass_with_nonzero_exit_is_inconclusive(self):
        v, detail = self.verdicts(log_of(section(*FEAT[0], verdict="PASS", rc=1), *rest()))
        self.assertEqual(v[0], "INCONCLUSIVE")
        self.assertIn("exit code 1", detail[0])

    def test_feature_line_outside_its_section_does_not_count(self):
        log = log_of("FEATURE %s PASS reason=stray\r\n" % FEAT[0][1], *rest())
        v, detail = self.verdicts(log)
        self.assertEqual(v[0], "INCONCLUSIVE")
        self.assertIn("outside any section", detail[0])

    # T-01b scope 3 (finding E-05): marker forgery makes the affected rows INCONCLUSIVE
    def test_codex_e05_nested_markers(self):
        forged = ("=== CRASHLAB BEGIN fc_resmgr\r\n"
                  "FEATURE resmgr PASS reason=open_read_stat_match path=/dev/fc/rm read_bytes=22 text_match=yes\r\n"
                  "=== CRASHLAB BEGIN fc_msgpass\r\n"
                  "FEATURE msgpass PASS reason=forged_by_fc_resmgr reply_ok=no pulse_rcvid=-1\r\n"
                  "=== CRASHLAB END fc_msgpass rc=0\r\n"
                  "=== CRASHLAB END fc_resmgr rc=1\r\n")
        v, detail = self.verdicts(log_of(forged, *rest(2)))
        self.assertEqual(v[:2], ["INCONCLUSIVE", "INCONCLUSIVE"])
        self.assertEqual(v[2:], ["PASS"] * (len(FEAT) - 2))
        for d in detail[:2]:
            self.assertIn("BEGIN fc_msgpass inside open section fc_resmgr", d)
        self.assertIn("END fc_resmgr with no section open", detail[0])

    def test_end_that_does_not_match_makes_both_inconclusive(self):
        bad = "=== CRASHLAB BEGIN %s\r\nFEATURE %s PASS reason=x\r\n=== CRASHLAB END %s rc=0\r\n" % (
            FEAT[0][0], FEAT[0][1], FEAT[1][0])
        v, detail = self.verdicts(log_of(bad, *rest(2)))
        self.assertEqual(v[:2], ["INCONCLUSIVE", "INCONCLUSIVE"])
        self.assertIn("does not match open section %s" % FEAT[0][0], detail[1])

    def test_feature_line_in_another_programs_section_makes_both_inconclusive(self):
        host = section(FEAT[0][0], FEAT[0][1], extra="k=v\r\nFEATURE %s PASS reason=planted" % FEAT[1][1])
        v, detail = self.verdicts(log_of(host, *rest()))
        self.assertEqual(v[:2], ["INCONCLUSIVE", "INCONCLUSIVE"])
        self.assertIn("for %s inside section %s" % (FEAT[1][0], FEAT[0][0]), detail[1])
        self.assertEqual(v[2:], ["PASS"] * (len(FEAT) - 2))

    def test_duplicate_section_is_inconclusive(self):
        v, detail = self.verdicts(log_of(section(*FEAT[0]), *rest(0)))
        self.assertEqual(v[0], "INCONCLUSIVE")
        self.assertIn("a second section named %s" % FEAT[0][0], detail[0])

    def test_malformed_marker_inside_a_section_is_inconclusive(self):
        v, detail = self.verdicts(log_of(section(*FEAT[0], extra="k=v\r\n=== CRASHLAB BEGINfc_x"), *rest()))
        self.assertEqual(v[0], "INCONCLUSIVE")
        self.assertIn("malformed marker", detail[0])

    def test_second_done_makes_every_row_inconclusive(self):
        v, detail = self.verdicts(all_pass_log() + "=== CRASHLAB DONE rc=0\r\n")
        self.assertEqual(v, ["INCONCLUSIVE"] * len(FEAT))
        self.assertIn("2 '=== CRASHLAB DONE' lines", detail[0])

    def test_feature_line_after_done_is_inconclusive(self):
        v, detail = self.verdicts(all_pass_log() + "FEATURE %s PASS reason=late\r\n" % FEAT[3][1])
        self.assertEqual(v[3], "INCONCLUSIVE")
        self.assertIn("after DONE", detail[3])
        self.assertEqual(v[:3], ["PASS"] * 3)

    # T-02 B-T02-07 (Codex round, R39): a failed guest DONE gives no PASS row
    def test_done_rc_not_zero_makes_its_rows_inconclusive(self):
        log = all_pass_log().replace("=== CRASHLAB DONE rc=0", "=== CRASHLAB DONE rc=1")
        v, detail = self.verdicts(log)
        self.assertEqual(v, ["INCONCLUSIVE"] * len(FEAT))
        self.assertIn("DONE rc=1 (expected 0)", detail[0])

    def test_run_not_complete_makes_its_rows_inconclusive(self):
        v, detail = self.verdicts(all_pass_log(), status="INCONCLUSIVE")
        self.assertEqual(v, ["INCONCLUSIVE"] * len(FEAT))
        self.assertIn("run status INCONCLUSIVE", detail[0])

    def test_dump_problem_makes_its_rows_inconclusive(self):
        v, detail = self.verdicts(all_pass_log(), dumps="PROBLEM")
        self.assertEqual(v, ["INCONCLUSIVE"] * len(FEAT))
        # R41: both checks' own messages (features_table's, and evidence.py's run check)
        self.assertIn("dump check PROBLEM", detail[0])
        self.assertIn("dumps.txt overall=PROBLEM (OK needed)", detail[0])

    # T-01b scope 2 (finding E-03): a run whose evidence files disagree gives no row
    def test_run_cross_check_failure_makes_every_row_inconclusive(self):
        cases = (("deploy-manifest.sha256", None, None, "deploy-manifest.sha256 says"),
                 ("env.txt", "suite=features", "suite=secpol", "env.txt suite=secpol"),
                 ("commands.txt", "make: make features", "make: make trace", "make line(s) ['make trace']"),
                 ("deploy-manifest.txt", "git_modified_tracked_files=0", "git_modified_tracked_files=1", "(R21)"),
                 ("deploy-manifest.txt", "src_blob_mismatches=0", "src_blob_mismatches=1", "src_blob_mismatches=1"),
                 ("serial.log", "matches manifest: yes", "matches manifest: no", "matches manifest: no"),
                 ("result.txt", "stopped_by=guest", "stopped_by=killed", "stopped_by=killed"),
                 ("env.txt", "accelerator=tcg", "accelerator=kvm", "accelerator=kvm"),
                 # T-01b scope 4: a run of an unpinned or differently pinned QEMU gives no row
                 ("env.txt", "qemu_identity=PINNED", "qemu_identity=UNPINNED-TEST", "qemu_identity=UNPINNED-TEST"),
                 ("env.txt", "sha256=" + QEMU_SHA, "sha256=" + "0" * 64, "the lock pins"),
                 ("result.txt", "qemu_binary_after=OK", "qemu_binary_after=CHANGED", "qemu_binary_after=CHANGED"),
                 # T-01b scope 5: a run whose booted copies changed, or weren't checked, gives no row
                 ("result.txt", "image_check_after=OK", "image_check_after=CHANGED", "image_check_after=CHANGED"),
                 ("image-check.txt", "after the run:\n" + IMG_SHA, "after the run:\n" + "0" * 64, "after the run:"))
        for name, old, new, needle in cases:
            with self.subTest(file=name, change=new):
                if old is None:      # a stale manifest hash record: edit the manifest, keep the old records
                    change = ("deploy-manifest.txt", "git_commit=", "git_commit=0", True)
                else:
                    change = (name, old, new)
                v, detail = self.verdicts(all_pass_log(), change=change)
                self.assertEqual(v, ["INCONCLUSIVE"] * len(FEAT))
                self.assertIn(needle, detail[0])

    def test_committed_t01_features_run_lacks_the_t01b_fields(self):
        # Expected (plan section 6): T-01 runs predate the scope-1 stamp, so they are not T-01b evidence.
        run = os.path.join(HOST_DIR, "..", "docs", "evidence", "T-01", "runs", "features-20261110T010410Z")
        rows = features_table.rows([run])[:len(FEAT)]
        self.assertEqual([r[1] for r in rows], ["INCONCLUSIVE"] * len(FEAT))
        self.assertIn("src_blob_files=None", rows[0][2])

    # several runs, one per profile (R8)
    def test_each_row_comes_from_its_profile_run(self):
        runs = [self.r.add(all_pass_log(pr), profile=pr) for pr in PROFILES]
        rows = features_table.rows(runs)
        self.assertEqual([r[1] for r in rows], ["PASS"] * len(features_table.CHECKS))
        for (prog, fid, title, pages, profile), row in zip(features_table.CHECKS, rows):
            self.assertTrue(row[4].startswith(profile + "-"), (fid, row[4]))
            self.assertTrue(row[5].startswith("profile %s," % profile), (fid, row[5]))

    def test_check_without_its_profile_run_is_not_run(self):
        rows = features_table.rows([self.r.add(all_pass_log())])
        for (prog, fid, title, pages, profile), row in zip(features_table.CHECKS, rows):
            if profile != "features":
                self.assertEqual(row[1], "INCONCLUSIVE")
                self.assertIn("not run: no %s-profile run given" % profile, row[2])

    def test_secpol_row_ignores_a_features_run_that_mentions_it(self):
        sec_prog, sec_id = PROGS["secpol"][0]
        log = all_pass_log() + section(sec_prog, sec_id)   # a secpol line in the wrong image must not count
        rows = features_table.rows([self.r.add(log)])
        row = [r for r, c in zip(rows, features_table.CHECKS) if c[1] == sec_id][0]
        self.assertEqual(row[1], "INCONCLUSIVE")
        self.assertEqual(row[2], "not run: no secpol-profile run given")

    def test_two_runs_with_one_profile_are_refused(self):
        a, b = self.r.add(all_pass_log()), self.r.add(all_pass_log())
        with self.assertRaises(ValueError) as cm:
            features_table.rows([a, b])
        self.assertEqual(str(cm.exception), "two runs with profile features: %s and %s" % (a, b))

    def test_a_lab_run_gives_no_row(self):
        """T-03a: features_table refuses a lab-profile run, as it refuses sim runs (it has no feature row)."""
        d = self.r.add(all_pass_log(), profile="lab")
        with self.assertRaises(ValueError) as cm:
            features_table.rows([d])
        self.assertIn("profile lab gives no feature row", str(cm.exception))


class TestCli(unittest.TestCase):
    def setUp(self):
        self.r = Runs()

    def tearDown(self):
        self.r.close()

    def run_cli(self, dirs, *extra):
        return subprocess.run([sys.executable, "-I", SCRIPT, *dirs, *extra], capture_output=True, text=True, timeout=30)

    def test_markdown_and_exit_0_with_all_profiles(self):
        dirs = [self.r.add(all_pass_log(pr), profile=pr) for pr in PROFILES]
        p = self.run_cli(dirs, "--pending", "x:later")
        self.assertEqual(p.returncode, 0, p.stderr)
        lines = p.stdout.splitlines()
        self.assertEqual(len(lines), 2 + len(features_table.CHECKS) + 1)
        self.assertIn("| PASS |", lines[2])
        self.assertIn("https://www.qnx.com/developers/docs/8.0/", lines[2])
        self.assertEqual(lines[-1], "| x | not run yet | later | - | - |")

    def test_exit_3_when_a_profile_is_missing(self):
        p = self.run_cli([self.r.add(all_pass_log())])
        self.assertEqual(p.returncode, 3)
        self.assertIn("| INCONCLUSIVE | `not run: no secpol-profile run given` |", p.stdout)   # R41: its own row

    def test_exit_1_on_duplicate_profile(self):
        p = self.run_cli([self.r.add(all_pass_log()), self.r.add(all_pass_log())])
        self.assertEqual(p.returncode, 1)
        self.assertIn("two runs with profile features", p.stderr)

    # T-02 B-T02-07 (Codex round, R39): Codex's copy of the committed T-02 runs, only the features run's DONE rc changed
    def test_codex_done_rc_1_copy_of_the_committed_runs(self):
        runs = os.path.join(HOST_DIR, "..", "docs", "evidence", "T-02", "runs")
        names = ("features-20261112T153435Z", "secpol-20261112T153549Z", "trace-20261112T153655Z")
        with tempfile.TemporaryDirectory() as d:
            dirs = []
            for n in names:
                dst = os.path.join(d, n)
                subprocess.run(["cp", "-a", os.path.join(runs, n), dst], check=True)
                dirs.append(dst)
            log = os.path.join(dirs[0], "serial.log")
            with open(log, encoding="latin-1") as f:
                text = f.read()
            self.assertEqual(text.count("=== CRASHLAB DONE rc=0"), 1)
            with open(log, "w", encoding="latin-1") as f:
                f.write(text.replace("=== CRASHLAB DONE rc=0", "=== CRASHLAB DONE rc=1"))
            p = self.run_cli(dirs)
            self.assertEqual(p.returncode, 3, p.stdout + p.stderr)
            self.assertIn("DONE rc=1 (expected 0)", p.stdout)
            rows = [l for l in p.stdout.splitlines()[2:]]
            self.assertEqual(sum("| INCONCLUSIVE |" in l and "DONE rc=1 (expected 0)" in l for l in rows), len(FEAT))
            self.assertEqual(sum("| PASS |" in l for l in rows), len(features_table.CHECKS) - len(FEAT))

    def test_committed_t02_and_t01b_feature_runs_still_pass(self):
        ev = os.path.join(HOST_DIR, "..", "docs", "evidence")
        t02 = ("features-20261112T153435Z", "secpol-20261112T153549Z", "trace-20261112T153655Z")
        t01b = ("features-20261110T200839Z", "secpol-20261110T200947Z", "trace-20261110T201045Z")
        for card, names in (("T-02", t02), ("T-01b", t01b)):
            with self.subTest(card=card):
                p = self.run_cli([os.path.join(ev, card, "runs", n) for n in names])
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertEqual(p.stdout.count("| PASS |"), len(features_table.CHECKS))

    def test_every_doc_link_is_qnx_8_docs(self):
        for check in features_table.CHECKS:
            for page in check[3]:
                self.assertTrue((features_table.DOCS + page).startswith("https://www.qnx.com/developers/docs/8.0/"))


if __name__ == "__main__":
    unittest.main()
