"""T-11b A3 (R373 items 1-3, R374 items 1, 6 and 7; docs/scenario-format.md, "Allowance keys"; docs/evidence/T-11b/
plan.md section 6): the allowance keys' grammar, each rule at its edges and the order of the checks after the last
line, in three readers: simd's parser (target/include/sim_scenario.h through tests/host/sim_host.c's `scenario`
command: `OK <keys>`, or `ERR <reason>`), the runner's reader (target/include/run_faults.h through
tests/host/run_reader_host.c: `OK` or `ERR <reason>`) and tests/host/sim_model.py's scenario_check, written from the
document. For every row of TABLE: simd gives the expected (line, word) (the word in the reason's parentheses, or a
class word for a refusal the documents give no word, REDUCE), the model gives the same, and the runner prints simd's
reason byte for byte (R333 A1's parity, R373 item 3). Rows marked C_ONLY judge a rule the model leaves to C (a file's
size; the F6, F7 and F8 rules) and compare simd and the runner only.
G1 the table; G1-older (R378 item 3) a repeated allowance key, one in a file that says contract_version=4 and one in a
file with no contract_version line, each refused as the older v5 key f8_at_tick is. G2 the key lists:
rf_allow_key_names is sim_allow_key_names, the two allowance enums name the same keys in the same order, and the
model's ALLOW_KEYS is the document's table's keys in its order. G3 every committed .scn file: simd and the runner print
the same line as simd and the runner built from BEFORE's sources, and the model takes every file simd takes; the
committed files that hold allowance keys are the ALLOWANCE_FILES names, each reader's line named (R381 item 1):
S-02's two scratch files refused before and after, each reason named (R378 item 2), and step 5's two block fixtures
refused by the build before T-11b and taken now; the contract-5 files without one that simd takes are the 18
V5_FILES names (R381 item 1). Each failure message starts with its tag (CLAUDE.md, T-04c)."""

import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import sim_model as M  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
SIM_HOST = os.path.join(REPO, "tests", "host", "sim_host.c")
RUN_HOST = os.path.join(REPO, "tests", "host", "run_reader_host.c")
DOC = os.path.join(REPO, "docs", "scenario-format.md")
BEFORE = "481be7ff81b5712f45710280608a606246419a49"   # the owner's R375 commit: T-11b's code starts from it
TMP = None
EXE = {}

B5 = ("name=g\nticks_total=600\nrobot_start_mm=0\nperson_x_mm=9000\nperson_appear_tick=0\naccel_mm_s2=1000\n"
      "brake_mm_s2=2000\ncontract_version=5\n")          # 8 lines, no lidar_latency_ticks
B4 = B5.replace("contract_version=5\n", "lidar_latency_ticks=2\n")   # a v4 file, 8 lines
AGE = "lidar_age_min=2\nlidar_age_max=2\n"               # lines 9-10: a fixed age, no seed needed
A = B5 + AGE                                             # the smallest allowance file
D2 = "robot_start_y_mm=0\nrobot_heading_mdeg=0\nperson_y_mm=0\ngoal=20000,0,21000,1000\n"
F6 = "f6_at_tick=100\nf6_variant=a\nf6_ticks=50\n"
F7 = "f7_at_tick=100\nf7_ticks=50\nf7_priority=20\nf7_threads=1\n"
EXAMPLE = ("name=allow-example\nticks_total=600\nrobot_start_mm=0\nperson_x_mm=5000\nperson_appear_tick=none\n"
           "accel_mm_s2=1000\nbrake_mm_s2=2000\ncontract_version=5\nseed=42\nlog_delay_min=0\nlog_delay_max=20\n"
           "log_delay=3:100\nlidar_age_min=1\nlidar_age_max=8\nlidar_age=10:50\n")
C_ONLY = "C-only"

REDUCE = ((r"^line (\d+): carriage return \(\\r\)$", "carriage_return"),
          (r"^line (\d+): byte 0x[0-9a-f]{2} is not printable ASCII$", "not_printable"),
          (r"^line (\d+): longer than 120 characters$", "too_long"),
          (r"^line (\d+): a space \(none allowed outside comments\)$", "space"),
          (r"^line (\d+): not key=value$", "not_key_value"),
          (r"^line (\d+): unknown key '[^']*'$", "unknown_key"),
          (r"^line (\d+): duplicate key '[a-z0-9_]+' \(first on line \d+\)$", "duplicate_key"),
          (r"^()missing key '[a-z0-9_]+' \(every key but log_latency_ticks and f4_at_tick is required\)$",
           "missing_key"),
          (r"^()the file is over \d+ bytes$", "too_big"),
          (r"^line (\d+): [a-z0-9_]+='[^']*' is malformed or out of range \(see docs/scenario-format.md\)$",
           "malformed"))
NAMED = r"^(?:line (\d+): )?.* \(([a-z0-9_]+), [^()]+\)$"


def doc_keys():
    """The keys of docs/scenario-format.md's "Allowance keys" table, in its order."""
    with open(DOC, encoding="utf-8") as f:
        doc = f.read()
    return re.findall(r"^\| `([a-z_]+)` \|", doc[doc.index("## Allowance keys"):], re.M)


def overrides(kind, n, start=1):
    """n override lines of one kind: log_delay=<i>:<i mod 101>, or lidar_age=<i - 1>:<i mod 51> (ticks from 0)."""
    if kind == "log_delay":
        return "".join("log_delay=%d:%d\n" % (i, i % 101) for i in range(start, start + n))
    return "".join("lidar_age=%d:%d\n" % (i - 1, i % 51) for i in range(start, start + n))


def pad(text, size):
    """text with comment lines added at its end until it is size bytes (each line at most 120 characters)."""
    need, out = size - len(text), text
    while need > 0:
        n = min(need, 121)
        out += "#" + "x" * (n - 2) + "\n" if n >= 2 else "\n"
        need = size - len(out)
    assert len(out) == size, (len(out), size)
    return out


BIG = B4.replace("ticks_total=600", "ticks_total=60000").replace("lidar_latency_ticks=2\n", "contract_version=5\n")
BIG = BIG + "seed=999999999\nlog_delay_min=0\nlog_delay_max=100\nlidar_age_min=0\nlidar_age_max=50\n"
BIG = BIG + overrides("log_delay", 256, 999999744) + overrides("lidar_age", 256, 59745)

# (tag, what, file text, expected): expected None (taken), (line, word), or (C_ONLY, (line, word)) for a rule the
# model leaves to C. Lines count from 1, comments included.
TABLE = (
    # the line rules (docs/scenario-format.md, "Refused at the line"), each at both sides of its edge
    ("L-seed", "seed=0", A + "seed=0\n", None),
    ("L-seed", "seed=999999999", A + "seed=999999999\n", None),
    ("L-seed", "seed=1000000000", A + "seed=1000000000\n", (11, "seed_out_of_range")),
    ("L-seed", "seed=x", A + "seed=x\n", (11, "seed_out_of_range")),
    ("L-seed", "seed=01", A + "seed=01\n", (11, "seed_out_of_range")),
    ("L-seed", "seed=-1", A + "seed=-1\n", (11, "seed_out_of_range")),
    ("L-seed", "seed= (empty)", A + "seed=\n", (11, "seed_out_of_range")),
    ("L-logb", "log bounds 100 and 100", A + "log_delay_min=100\nlog_delay_max=100\n", None),
    ("L-logb", "log_delay_min=101", A + "log_delay_min=101\nlog_delay_max=100\n", (11, "log_delay_out_of_range")),
    ("L-logb", "log_delay_max=101", A + "log_delay_min=0\nlog_delay_max=101\n", (12, "log_delay_out_of_range")),
    ("L-logb", "log_delay_min=x", A + "log_delay_min=x\n", (11, "log_delay_out_of_range")),
    ("L-ageb", "lidar bounds 50 and 50", B5 + "lidar_age_min=50\nlidar_age_max=50\n", None),
    ("L-ageb", "lidar_age_min=51", B5 + "lidar_age_min=51\nlidar_age_max=50\n", (9, "lidar_age_out_of_range")),
    ("L-ageb", "lidar_age_max=51", B5 + "lidar_age_min=0\nlidar_age_max=51\n", (10, "lidar_age_out_of_range")),
    ("L-ageb", "lidar_age_max=1.5", B5 + "lidar_age_min=0\nlidar_age_max=1.5\n", (10, "lidar_age_out_of_range")),
    ("L-logo", "log_delay=1:0", A + "log_delay=1:0\n", None),
    ("L-logo", "log_delay=999999999:100", A + "log_delay=999999999:100\n", None),
    ("L-logo", "log_delay=0:5 (n from 1)", A + "log_delay=0:5\n", (11, "log_delay_out_of_range")),
    ("L-logo", "log_delay=1000000000:5", A + "log_delay=1000000000:5\n", (11, "log_delay_out_of_range")),
    ("L-logo", "log_delay=1:101", A + "log_delay=1:101\n", (11, "log_delay_out_of_range")),
    ("L-logo", "log_delay=5 (no colon)", A + "log_delay=5\n", (11, "log_delay_out_of_range")),
    ("L-logo", "log_delay=1:", A + "log_delay=1:\n", (11, "log_delay_out_of_range")),
    ("L-logo", "log_delay=:1", A + "log_delay=:1\n", (11, "log_delay_out_of_range")),
    ("L-logo", "log_delay=1:2:3", A + "log_delay=1:2:3\n", (11, "log_delay_out_of_range")),
    ("L-logo", "log_delay=01:2", A + "log_delay=01:2\n", (11, "log_delay_out_of_range")),
    ("L-ageo", "lidar_age=0:0", A + "lidar_age=0:0\n", None),
    ("L-ageo", "lidar_age=600:50 (tick ticks_total)", A + "lidar_age=600:50\n", None),
    ("L-ageo", "lidar_age=5:51", A + "lidar_age=5:51\n", (11, "lidar_age_out_of_range")),
    ("L-ageo", "lidar_age=1000000000:5", A + "lidar_age=1000000000:5\n", (11, "lidar_age_out_of_range")),
    ("L-ageo", "lidar_age=5 (no colon)", A + "lidar_age=5\n", (11, "lidar_age_out_of_range")),
    ("L-ageo", "lidar_age=a:5", A + "lidar_age=a:5\n", (11, "lidar_age_out_of_range")),
    # repeats (docs/scenario-format.md, "Repeats"; D7.7 (a), OR10)
    ("R-many", "256 log_delay lines", A + overrides("log_delay", 256), None),
    ("R-many", "257 log_delay lines", A + overrides("log_delay", 257), (267, "too_many_overrides")),
    ("R-many", "256 lidar_age lines", A.replace("ticks_total=600", "ticks_total=1000") + overrides("lidar_age", 256),
     None),
    ("R-many", "257 lidar_age lines", A.replace("ticks_total=600", "ticks_total=1000") + overrides("lidar_age", 257),
     (267, "too_many_overrides")),
    ("R-many", "a malformed 257th line is too_many_overrides (the count first)",
     A + overrides("log_delay", 256) + "log_delay=x\n", (267, "too_many_overrides")),
    ("R-dup", "a repeated n", A + "log_delay=7:1\nlog_delay=8:1\nlog_delay=7:2\n", (13, "duplicate_override")),
    ("R-dup", "a repeated tick", A + "lidar_age=7:1\nlidar_age=7:1\n", (12, "duplicate_override")),
    ("R-dup", "a malformed line after its n's first is log_delay_out_of_range (the form first)",
     A + "log_delay=7:1\nlog_delay=7:101\n", (12, "log_delay_out_of_range")),
    ("R-dup", "the same n in log_delay and the same tick in lidar_age", A + "log_delay=7:1\nlidar_age=7:1\n", None),
    ("R-dup", "seed twice", A + "seed=1\nseed=2\n", (12, "duplicate_key")),
    ("R-dup", "lidar_age_min twice", A + "lidar_age_min=2\n", (11, "duplicate_key")),
    ("R-dup", "lidar_age_max twice", A + "lidar_age_max=2\n", (11, "duplicate_key")),   # R378 item 3
    ("R-dup", "log_delay_min twice", A + "log_delay_min=1\nlog_delay_max=1\nlog_delay_min=1\n", (13, "duplicate_key")),
    ("R-dup", "log_delay_max twice", A + "log_delay_min=1\nlog_delay_max=1\nlog_delay_max=1\n", (13, "duplicate_key")),
    ("R-any", "overrides in any order, between comments",
     A + "lidar_age=9:3\n# c\nlog_delay=9:1\nlidar_age=2:5\n\nlog_delay=2:1\n", None),
    # OR8: each allowance key in a contract-4 file, after the older keys
    ("OR8", "seed in v4", B4 + "seed=1\n", (9, "v5_key_in_v4_file")),
    ("OR8", "log_delay_min in v4", B4 + "log_delay_min=1\n", (9, "v5_key_in_v4_file")),
    ("OR8", "log_delay_max in v4", B4 + "log_delay_max=1\n", (9, "v5_key_in_v4_file")),
    ("OR8", "log_delay in v4", B4 + "log_delay=1:1\n", (9, "v5_key_in_v4_file")),
    ("OR8", "lidar_age_min in v4", B4 + "lidar_age_min=1\n", (9, "v5_key_in_v4_file")),
    ("OR8", "lidar_age_max in v4", B4 + "lidar_age_max=1\n", (9, "v5_key_in_v4_file")),
    ("OR8", "lidar_age in v4", B4 + "lidar_age=1:1\n", (9, "v5_key_in_v4_file")),
    ("OR8", "a v4 allowance file without lidar_latency_ticks (no missing key)",
     B4.replace("lidar_latency_ticks=2\n", "") + AGE, (8, "v5_key_in_v4_file")),
    ("OR8", "a 2D key before an allowance key in v4: the 2D key", B4 + "seed=1\nrobot_start_y_mm=0\n",
     (10, "v5_key_in_v4_file")),
    ("OR8", "contract_version=4 and an allowance key", B4 + "contract_version=4\nlidar_age_min=1\n",
     (10, "v5_key_in_v4_file")),
    # after the last line, in the section's order
    ("A-v4", "log_latency_ticks in an allowance file", A + "log_latency_ticks=3\n", (11, "v4_key_in_v5_file")),
    ("A-v4", "lidar_latency_ticks in an allowance file", A + "lidar_latency_ticks=3\n", (11, "v4_key_in_v5_file")),
    ("A-v4", "both: log_latency_ticks first", A + "lidar_latency_ticks=3\nlog_latency_ticks=3\n",
     (12, "v4_key_in_v5_file")),
    ("A-v4", "lidar_latency_ticks and no lidar bound: v4_key_in_v5_file first",
     B5 + "lidar_latency_ticks=3\nseed=1\n", (9, "v4_key_in_v5_file")),
    ("A-v4", "a contract-5 file with lidar_latency_ticks and no allowance key is taken (R374 item 1)",
     B5 + "lidar_latency_ticks=3\nlog_latency_ticks=2\n", None),
    ("A-miss", "seed alone", B5 + "seed=1\n", (None, "missing_lidar_age")),
    ("A-miss", "log bounds only", B5 + "log_delay_min=1\nlog_delay_max=1\n", (None, "missing_lidar_age")),
    ("A-miss", "a lidar_age override only", B5 + "lidar_age=3:3\n", (None, "missing_lidar_age")),
    ("A-miss", "a contract-5 file with no lidar key and no allowance key: missing key", B5, (None, "missing_key")),
    ("A-pair", "lidar_age_min alone", B5 + "lidar_age_min=1\n", (9, "unpaired_bound")),
    ("A-pair", "lidar_age_max alone", B5 + "lidar_age_max=1\n", (9, "unpaired_bound")),
    ("A-pair", "log_delay_min alone", A + "log_delay_min=1\n", (11, "unpaired_bound")),
    ("A-pair", "log_delay_max alone", A + "log_delay_max=1\n", (11, "unpaired_bound")),
    ("A-pair", "a lone log bound before reversed lidar bounds: the log pair first",
     B5 + "lidar_age_min=9\nlidar_age_max=3\nlog_delay_max=4\n", (11, "unpaired_bound")),
    ("A-rev", "log_delay_min over log_delay_max", A + "seed=1\nlog_delay_min=5\nlog_delay_max=4\n",
     (12, "bounds_reversed")),
    ("A-rev", "lidar_age_min over lidar_age_max", B5 + "seed=1\nlidar_age_min=5\nlidar_age_max=4\n",
     (10, "bounds_reversed")),
    ("A-rev", "both reversed: the log pair first",
     B5 + "lidar_age_max=4\nlidar_age_min=5\nlog_delay_max=4\nlog_delay_min=5\n", (12, "bounds_reversed")),
    ("A-rev", "reversed bounds and no seed: bounds_reversed first", B5 + "lidar_age_min=5\nlidar_age_max=4\n",
     (9, "bounds_reversed")),
    ("A-tick", "lidar_age=601:3 after ticks_total=600", A + "lidar_age=5:5\nlidar_age=601:3\n",
     (12, "lidar_age_out_of_range")),
    ("A-tick", "lidar_age=601:3 and reversed log bounds: bounds_reversed first",
     A + "lidar_age=601:3\nseed=1\nlog_delay_min=5\nlog_delay_max=4\n", (13, "bounds_reversed")),
    ("A-tick", "lidar_age=601:3 and differing bounds without a seed: the tick first",
     B5 + "lidar_age_min=1\nlidar_age_max=3\nlidar_age=601:3\n", (11, "lidar_age_out_of_range")),
    ("A-tick", "ticks_total after the override line", "lidar_age=600:3\n" + A.replace("ticks_total=600",
                                                                                   "ticks_total=599"),
     (1, "lidar_age_out_of_range")),
    ("A-seed", "lidar bounds differ, no seed (R374 item 6)", B5 + "lidar_age_min=1\nlidar_age_max=3\n",
     (None, "missing_seed")),
    ("A-seed", "log bounds differ, no seed", A + "log_delay_min=0\nlog_delay_max=1\n", (None, "missing_seed")),
    ("A-seed", "bounds differ with a seed", A + "seed=7\nlog_delay_min=0\nlog_delay_max=1\n", None),
    ("A-seed", "equal bounds and overrides beyond them, no seed (R374 item 7)",
     A + "log_delay_min=3\nlog_delay_max=3\nlog_delay=1:100\nlidar_age=0:50\n", None),
    ("A-seed", "a seed with equal bounds", A + "seed=5\n", None),
    # older checks come first
    ("O-old", "a missing older key and a lone bound: missing key", B5.replace("brake_mm_s2=2000\n", "") +
     "lidar_age_min=1\n", (None, "missing_key")),
    ("O-old", "a 2D file without goal and a lone bound: missing_goal", B5 + "robot_start_y_mm=0\nlidar_age_max=1\n",
     (None, "missing_goal")),
    ("O-old", "an earlier bad line wins", A + "seed=x\nfoo=1\n", (11, "seed_out_of_range")),
    ("O-old", "an earlier unknown key wins", A + "foo=1\nseed=x\n", (11, "unknown_key")),
    ("O-old", "F6 past ticks_total and a lone bound: F6's rule first", B5 + F6.replace("f6_at_tick=100",
                                                                                     "f6_at_tick=590") +
     "lidar_age_min=1\n", (C_ONLY, (9, "f6_out_of_range"))),
    # whole files
    ("W-ok", "the documented example", EXAMPLE, None),
    ("W-ok", "a 2D allowance file", A + "seed=3\nlog_delay_min=0\nlog_delay_max=9\n" + D2, None),
    ("W-ok", "an allowance file with F6 and F7", A + F6 + F7, None),
    ("W-ok", "256 overrides of each kind, every key, 16384 bytes", pad(BIG, 16384), None),
    ("W-big", "the same at 16385 bytes", pad(BIG, 16385), (C_ONLY, (None, "too_big"))),
)
# R378 item 3: each allowance key in a file that says contract_version=4 (the "<key> in v4" rows above have no
# contract_version line; "contract_version=4 and an allowance key" has lidar_age_min only)
ONE = (("seed", "1"), ("log_delay_min", "1"), ("log_delay_max", "1"), ("log_delay", "1:1"), ("lidar_age_min", "1"),
       ("lidar_age_max", "1"), ("lidar_age", "1:1"))
TABLE += tuple(("OR8", "%s with contract_version=4" % k, B4 + "contract_version=4\n%s=%s\n" % (k, v),
                (10, "v5_key_in_v4_file")) for k, v in ONE)

# R378 item 3: the allowance keys are read through their own tables, so a repeated one, one in a contract-4 file and
# one in a file with no contract_version line must each be refused as an older v5 key is: simd's and the runner's line
# is the line they print for f8_at_tick (T-07b) at the same place, byte for byte but for the key's name, and the model
# gives the same (line, word). (tag, what, the file with {k} and {v} for a key and its value, the keys it is run for)
OLDER = ("f8_at_tick", "300")
SAME_AS_OLDER = (
    ("R378-dup", "a repeated key", B5 + "{k}={v}\n{k}={v}\n",
     ("seed", "log_delay_min", "log_delay_max", "lidar_age_min", "lidar_age_max")),
    ("R378-v4", "in a file that says contract_version=4", B4 + "contract_version=4\n{k}={v}\n", tuple(dict(ONE))),
    ("R378-none", "in a file with no contract_version line", B4 + "{k}={v}\n", tuple(dict(ONE))),
)


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    for name, src in (("simd", SIM_HOST), ("runner", RUN_HOST)):
        EXE[name] = build(name, src, INCLUDE)
    old = os.path.join(TMP.name, "before")
    os.makedirs(os.path.join(old, "include"))
    os.makedirs(os.path.join(old, "host"))
    names = subprocess.run(["git", "-C", REPO, "ls-tree", "--name-only", BEFORE, "target/include/"],
                           capture_output=True, text=True, timeout=60).stdout.split()
    for path in names + ["tests/host/sim_host.c", "tests/host/run_reader_host.c"]:
        blob = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (BEFORE, path)], capture_output=True,
                              timeout=60).stdout
        sub = "include" if path.startswith("target/include/") else "host"
        with open(os.path.join(old, sub, os.path.basename(path)), "wb") as f:
            f.write(blob)
    for name in ("simd", "runner"):
        src = os.path.join(old, "host", "sim_host.c" if name == "simd" else "run_reader_host.c")
        EXE["old-" + name] = build("old-" + name, src, os.path.join(old, "include"))


def build(name, src, include):
    out = os.path.join(TMP.name, name)
    r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", include, "-o", out, src],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        errs = [l for l in r.stderr.splitlines() if " error: " in l] or r.stderr.strip().splitlines() or ["?"]
        return "BUILD FAILED: " + errs[0].replace(REPO + os.sep, "")
    return out


def tearDownModule():
    TMP.cleanup()


def run(name, data):
    """The first line a driver prints for one file's bytes."""
    if EXE[name].startswith("BUILD FAILED"):
        raise AssertionError("G-build: the %s driver: %s" % (name, EXE[name]))
    fd, path = tempfile.mkstemp(dir=TMP.name, suffix=".scn")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    argv = [EXE[name], path] if name.endswith("runner") else [EXE[name], "scenario", path]
    r = subprocess.run(argv, capture_output=True, timeout=60)
    os.unlink(path)
    lines = (r.stdout + r.stderr).decode("utf-8", "replace").splitlines()
    return lines[0] if lines else "(no output, exit %d)" % r.returncode


def reduce(line):
    """simd's line as (line, word), or None for OK."""
    if line.startswith("OK"):
        return None
    msg = line[4:] if line.startswith("ERR ") else line
    for pat, word in REDUCE:
        m = re.match(pat, msg)
        if m:
            return (int(m.group(1)) if m.group(1) else None, word)
    m = re.match(NAMED, msg)
    return (int(m.group(1)) if m.group(1) else None, m.group(2)) if m else ("?", msg)


class TestTable(unittest.TestCase):
    longMessage = False

    def test_g1_table(self):
        for tag, what, text, want in TABLE:
            with self.subTest(case=tag + " " + what):
                data = text.encode()
                sim, runner = run("simd", data), run("runner", data)
                c_only = want is not None and want[0] == C_ONLY
                expect = want[1] if c_only else want
                self.assertEqual(reduce(sim), expect, "G1-c: %s %s: simd %r, expected %r" % (tag, what, sim, expect))
                self.assertEqual(runner, "OK" if sim.startswith("OK") else sim,
                                 "G1-runner: %s %s: runner %r, simd %r" % (tag, what, runner, sim))
                if not c_only:
                    model = M.scenario_check(text)
                    self.assertEqual(model, expect, "G1-model: %s %s: model %r, expected %r" % (tag, what, model,
                                                                                               expect))

    def test_g1_as_an_older_key(self):
        for tag, what, form, keys in SAME_AS_OLDER:
            old_text = form.format(k=OLDER[0], v=OLDER[1])
            old = {name: run(name, old_text.encode()) for name in ("simd", "runner")}
            self.assertTrue(old["simd"].startswith("ERR "), "G1-older: %s: f8_at_tick %s is taken: %r" % (
                tag, what, old["simd"]))
            for k in keys:
                with self.subTest(case="%s %s" % (tag, k)):
                    text = form.format(k=k, v=dict(ONE)[k])
                    for name in ("simd", "runner"):
                        new = run(name, text.encode())
                        self.assertEqual(new, old[name].replace(OLDER[0], k), "G1-older: %s %s %s: %s %r, for "
                                         "f8_at_tick %r" % (tag, k, what, name, new, old[name]))
                    self.assertEqual(M.scenario_check(text), M.scenario_check(old_text), "G1-older: %s %s %s: model "
                                     "%r, for f8_at_tick %r" % (tag, k, what, M.scenario_check(text),
                                                                M.scenario_check(old_text)))

    def test_g1_every_word_and_rule_in_the_table(self):
        words = {w[1] for _, _, _, w in TABLE if w is not None and w[0] != C_ONLY}
        need = {"seed_out_of_range", "log_delay_out_of_range", "lidar_age_out_of_range", "too_many_overrides",
                "duplicate_override", "v4_key_in_v5_file", "missing_lidar_age", "unpaired_bound", "bounds_reversed",
                "missing_seed", "v5_key_in_v4_file"}
        self.assertEqual(need - words, set(), "G1-words: the table has no row for %s" % sorted(need - words))


class TestKeyLists(unittest.TestCase):
    longMessage = False

    def test_g2_lists(self):
        def read(name):
            with open(os.path.join(INCLUDE, name), encoding="utf-8") as f:
                return f.read()
        sim, rf = read("sim_scenario.h"), read("run_faults.h")

        def names(text, var):
            m = re.search(r"%s\[[A-Z_]+\] = \{(.*?)\};" % var, text, re.S)
            return re.findall(r'"([^"]+)"', m.group(1)) if m else None

        def enum(text, name, prefix):
            m = re.search(r"enum %s \{(.*?)\};" % name, text, re.S)
            return re.findall(r"\b%s_A_(\w+)" % prefix, m.group(1)) if m else None
        self.assertIsNotNone(names(sim, "sim_allow_key_names"), "G2-names: sim_scenario.h has no sim_allow_key_names")
        self.assertEqual(names(rf, "rf_allow_key_names"), names(sim, "sim_allow_key_names"),
                         "G2-names: the runner's allowance keys differ from simd's")
        self.assertEqual(enum(rf, "rf_allow_key", "RF"), enum(sim, "sim_allow_key", "SIM"),
                         "G2-enum: the two allowance enums differ")
        table = doc_keys()
        self.assertEqual(list(M.ALLOW_KEYS), table, "G2-model: the model's ALLOW_KEYS %r, the document's %r" % (
            M.ALLOW_KEYS, table))
        self.assertEqual(names(sim, "sim_allow_key_names"), table, "G2-doc: simd's list differs from the document's")


S02_NOW = ("ERR line 10: lidar_latency_ticks is v4-only; an allowance file gives lidar_age_min and lidar_age_max "
           "(v4_key_in_v5_file, OR3)")
S02_LINES = (("old-simd", "ERR line 13: unknown key 'seed'"), ("simd", S02_NOW), ("runner", S02_NOW),
             ("model", (10, "v4_key_in_v5_file")))
# R381 item 1 (the stop-6 ruling): the committed files with an allowance key, by name, each reader's line named. S-02's
# two E6 grammar scratch files (commit d2e41d9) as R378 item 2 ruled them; step 5's two block fixtures (9e61a3c, plan
# section 6 "The block"), allowance files by design: the build before T-11b refused each at its first allowance key
# (line 11, seed), and today's simd and runner take each, and the model too. The lines are the ones R381's fix run
# printed (docs/evidence/T-11b/r381/).
# T-12b step 14 (NEXT 124 item 2; R388 item 2, as R381 item 1 rules): block C's four log-delay files
# (target/tests/fixtures-t12b/lb-d0, -d30, -d60, -d100: f5.scn's person, each log write replied 0, 30, 60 or 100 ticks
# late; plan sections 4 and 7), allowance files by design; the lines are the ones the readers print for them.


def lb_lines(n):
    return (("old-simd", "ERR line 10: unknown key 'log_delay_min'"),
            ("old-runner", "ERR line 10: unknown key 'log_delay_min'"),
            ("simd", "OK name=lb-d%d ticks_total=700 robot_start_mm=0 person_x_mm=9000 person_appear_tick=300 "
                     "lidar_latency_ticks=0 accel_mm_s2=1000 brake_mm_s2=2000 log_latency_ticks=0 f4_at_tick=none "
                     "contract_version=5 robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 "
                     "lease_ticks=10" % n),
            ("runner", "OK"), ("model", None))


ALLOWANCE_FILES = {
    "docs/evidence/S-02/scratch/e6_hunt.scn": S02_LINES,
    "docs/evidence/S-02/scratch/e6_min.scn": S02_LINES,
    "target/tests/fixtures-t11b/b-1d.scn": (
        ("old-simd", "ERR line 11: unknown key 'seed'"), ("old-runner", "ERR line 11: unknown key 'seed'"),
        ("simd", "OK name=b-1d ticks_total=3000 robot_start_mm=0 person_x_mm=40000 person_appear_tick=100 "
                 "lidar_latency_ticks=0 accel_mm_s2=1000 brake_mm_s2=2000 log_latency_ticks=0 f4_at_tick=none "
                 "contract_version=5 robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 "
                 "lease_ticks=10"),
        ("runner", "OK"), ("model", None)),
    "target/tests/fixtures-t11b/b-2d.scn": (
        ("old-simd", "ERR line 11: unknown key 'seed'"), ("old-runner", "ERR line 11: unknown key 'seed'"),
        ("simd", "OK name=b-2d ticks_total=3000 robot_start_mm=10000 person_x_mm=40000 person_appear_tick=100 "
                 "lidar_latency_ticks=0 accel_mm_s2=1000 brake_mm_s2=2000 log_latency_ticks=0 f4_at_tick=none "
                 "contract_version=5 plant=2d robot_start_y_mm=50000 robot_heading_mdeg=0 person_y_mm=53000 "
                 "person_radius_mm=250 yaw_accel_mrad_s2=4000 "
                 "obstacle=30000,46000,34000,46000,34000,47000,30000,47000 goal=60000,45000,65000,55000 "
                 "robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10 "
                 "robot_width_mm=500 wmax_mrad_s=2000"),
        ("runner", "OK"), ("model", None)),
    "target/tests/fixtures-t12b/lb-d0.scn": lb_lines(0),
    "target/tests/fixtures-t12b/lb-d30.scn": lb_lines(30),
    "target/tests/fixtures-t12b/lb-d60.scn": lb_lines(60),
    "target/tests/fixtures-t12b/lb-d100.scn": lb_lines(100),
}
# R381 item 1: the committed contract-5 files without an allowance key that simd takes, by name (plan section 0 counted
# 17; step 5 added b-flood.scn, a fixed-latency contract-5 file).
V5_FILES = (
    "docs/evidence/T-07/scn/f6a-100.scn", "docs/evidence/T-07/scn/f6a-none.scn", "docs/evidence/T-07/scn/f6b-100.scn",
    "docs/evidence/T-07/scn/f6b-none.scn", "docs/evidence/T-07/scn/f7-p20t2.scn", "docs/evidence/T-07/scn/f7-p33t1.scn",
    "docs/evidence/T-07/scn/f7-p33t2.scn", "docs/evidence/T-07/scn/f7-p50t2.scn",
    "docs/evidence/T-07b/stop3/scn/f8-120.scn", "docs/evidence/T-07b/stop3/scn/f8-150.scn",
    "docs/evidence/T-07b/stop3/scn/f8-180.scn", "target/tests/fixtures-t11/d-long.scn",
    "target/tests/fixtures-t11/v5-1d.scn", "target/tests/fixtures-t11b/b-flood.scn",
    # T-12b step 14 (NEXT 124 item 2; R388 item 2): block C's two contract-5 files without an allowance key (plan
    # sections 4 and 7): f7-person (R396 item 4) and qs-2d
    "target/tests/fixtures-t12b/f7-person.scn", "target/tests/fixtures-t12b/qs-2d.scn",
    "target/tests/fixtures2d/d-aisle.scn", "target/tests/fixtures2d/d-contact.scn", "target/tests/fixtures2d/d-max.scn",
    "target/tests/fixtures2d/d-turn.scn",
    # R388 item 1 (T-12 stop 5), as R381 item 1 rules: T-12 step 5's 23 host fixtures, contract-5 files without an
    # allowance key that simd takes (tests/host/fixtures-t12/, read by tests/host/test_t12_rules.py); and R390 item 2
    # (T-12 stop 7b): step 7's six 2D aisle files a-f0.scn .. a-f5.scn (A5, read by tests/host/test_t12_aisle.py)
    "tests/host/fixtures-t12/a-f0.scn", "tests/host/fixtures-t12/a-f1.scn", "tests/host/fixtures-t12/a-f2.scn",
    "tests/host/fixtures-t12/a-f3.scn", "tests/host/fixtures-t12/a-f4.scn", "tests/host/fixtures-t12/a-f5.scn",
    "tests/host/fixtures-t12/f8-after.scn", "tests/host/fixtures-t12/k1-corner.scn",
    "tests/host/fixtures-t12/k1-edge.scn", "tests/host/fixtures-t12/k2-aisle.scn",
    "tests/host/fixtures-t12/k2-behind.scn", "tests/host/fixtures-t12/k2-late.scn",
    "tests/host/fixtures-t12/k2-passby.scn", "tests/host/fixtures-t12/k2-paststop.scn",
    "tests/host/fixtures-t12/k2-unseen.scn", "tests/host/fixtures-t12/k3-short.scn",
    "tests/host/fixtures-t12/k3-turning.scn", "tests/host/fixtures-t12/k3-turnstop.scn",
    "tests/host/fixtures-t12/k4-early.scn", "tests/host/fixtures-t12/k4-fault.scn",
    "tests/host/fixtures-t12/k4-goal.scn", "tests/host/fixtures-t12/k4-notheld.scn",
    "tests/host/fixtures-t12/k4-person.scn", "tests/host/fixtures-t12/k4-quit.scn",
    "tests/host/fixtures-t12/k4-slow.scn", "tests/host/fixtures-t12/k5-new.scn", "tests/host/fixtures-t12/k7-diag.scn",
    "tests/host/fixtures-t12/k7-two.scn", "tests/host/fixtures-t12/k7-vertex.scn")


class TestCommitted(unittest.TestCase):
    longMessage = False

    def test_g3_committed_files_as_before(self):
        files = subprocess.run(["git", "-C", REPO, "ls-files", "*.scn"], capture_output=True, text=True,
                               timeout=60).stdout.split()
        self.assertGreater(len(files), 30, "G3-count: only %d committed .scn files" % len(files))
        v5, allowance, keys = [], [], doc_keys()
        for path in files:
            with open(os.path.join(REPO, path), "rb") as f:
                data = f.read()
            text = data.decode("utf-8", "replace")
            with self.subTest(file=path):
                if any(re.search(r"^%s=" % k, text, re.M) for k in keys):
                    allowance.append(path)
                    continue
                for name in ("simd", "runner"):
                    new, old = run(name, data), run("old-" + name, data)
                    self.assertEqual(new, old, "G3-same: %s: %s prints %r, before %r" % (path, name, new, old))
                sim = run("simd", data)
                if sim.startswith("OK"):
                    self.assertIsNone(M.scenario_check(text), "G3-model: %s: simd takes it, the model does not: %r"
                                      % (path, M.scenario_check(text)))
                    if " contract_version=5 " in sim:
                        v5.append(path)
        # Plan section 0 counted 19 committed contract-5 files and said none holds an allowance key. Two of them,
        # S-02's E6 grammar scratch files (commit d2e41d9), hold seed and allowance bounds beside lidar_latency_ticks:
        # simd refused both before T-11b (an unknown key, seed, line 13) and refuses both now by R374 item 1 (an
        # allowance file holding lidar_latency_ticks, line 10). No committed run, fixture or identity uses them.
        # R381 item 1: the files are named (ALLOWANCE_FILES, with step 5's two block fixtures), so a fifth fails by
        # name; each reader's line is its own subTest.
        self.assertEqual(allowance, sorted(ALLOWANCE_FILES),
                         "G3-allowance: committed files with an allowance key: %r, R381 names %r" % (
                             allowance, sorted(ALLOWANCE_FILES)))
        for path in allowance:
            with open(os.path.join(REPO, path), "rb") as f:
                data = f.read()
            for who, want in ALLOWANCE_FILES.get(path, ()):
                with self.subTest(file=path, reader=who):
                    got = M.scenario_check(data.decode()) if who == "model" else run(who, data)
                    self.assertEqual(got, want, "G3-allowance: %s: %s %r, R381 names %r" % (path, who, got, want))
        self.assertEqual(v5, list(V5_FILES), "G3-v5: the committed contract-5 files without an allowance key taken: "
                         "%d %r, R381 names %d %r" % (len(v5), v5, len(V5_FILES), list(V5_FILES)))


if __name__ == "__main__":
    unittest.main()
