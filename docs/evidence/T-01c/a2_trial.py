#!/usr/bin/env python3
"""T-01c: a2_check.py and a2_sections.sh tried once in the builder's sandbox before the owner's A2 (CLAUDE.md: try an
acceptance script once before committing it; every condition a check claims shown failing once).

Usage, from the repository root:
  python3 -I -B docs/evidence/T-01c/a2_trial.py TOOLS_TXT [--check A2_CHECK] [--out DIR]
TOOLS_TXT is a real build/target/tools.txt (the make-id, git-pin, qnx-host and sdp-tool qcc lines a `make target` in
this sandbox wrote; NEXT 18 used the A3 re-run's, committed as a2-trial/tools.txt). --check names the a2_check.py to
try (default: the one beside this file; R270 tries the old one too). Writes only under DIR (default
build/t01c/a2-trial; refused if it exists).

R270 (NEXT 19) added the SDP-make case (the owner's stamp's four make lines: `<QNX_HOST>/usr/bin/make` with
`make_source=sdp <package> <version>`, which must PASS), the two mismatched pairs, and another absolute make path.

The trial stamp is TOOLS_TXT's lines, `src_blob_mismatches=0`, and `host/build_tools.py elf-check` over the programs
in build/target/x86_64/ (the build that matches T-04d's committed sim manifest); the trial manifest is `profile=sim`,
that stamp, and `host/build_tools.py sdp-tool mkqnximage mkifs` on the SDP, as `make image` writes them. Case `base`
must give a2=PASS with every condition PASS. Each other case changes one thing and must give a2=FAIL with exactly
the conditions it names failing. a2_sections.sh: a program against itself must be EQUAL in .text, .rodata and .data;
two different programs must DIFF in .text. Prints one line per case and `trial: <n> cases, <m> as expected`; exit 0
only when every case is as expected.
"""

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BIN = os.path.join(ROOT, "build", "target", "x86_64")
LOCK = os.path.join(ROOT, "locks", "host-tools.lock")
QNX_HOST = os.path.join(os.environ["HOME"], "qnx800", "host", "linux", "x86_64")
STAMP_CONDS = ["git_pin", "qnx_host", "qcc", "make_id", "src_blobs", "elf_check", "image_stamp"]


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e.update(QNX_HOST=QNX_HOST, QNX_TARGET=os.path.join(os.environ["HOME"], "qnx800", "target", "qnx"))
    return e


def tool(*args):
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(ROOT, "host", "build_tools.py")] + list(args),
                       capture_output=True, text=True, env=env(), cwd=ROOT)
    if p.returncode != 0:
        raise SystemExit("trial: build_tools.py %s failed: %s" % (args[0], p.stdout + p.stderr))
    return p.stdout.rstrip("\n").split("\n")


def swap(lines, key, value):
    return [key + "=" + value if l.startswith(key + "=") else l for l in lines]


def main(argv):
    ap = argparse.ArgumentParser(description="T-01c: try a2_check.py and a2_sections.sh", allow_abbrev=False)
    ap.add_argument("tools")
    ap.add_argument("--check", default=os.path.join(HERE, "a2_check.py"))
    ap.add_argument("--out", default=os.path.join(ROOT, "build", "t01c", "a2-trial"))
    a = ap.parse_args(argv)
    OUT, CHECK = os.path.abspath(a.out), os.path.abspath(a.check)
    if os.path.exists(OUT):
        print("trial: refusing: --out exists")
        return 2
    with open(a.tools, encoding="utf-8") as f:
        tools = f.read().rstrip("\n").split("\n")
    progs = sorted(os.listdir(BIN))
    elf = tool("elf-check", *[os.path.join(BIN, p) for p in progs])
    elf = [l.replace(BIN + "/", "") for l in elf]
    stamp = ["mutant=none", "src_blob_mismatches=0"] + tools + elf
    image = tool("sdp-tool", "mkqnximage", "mkifs")
    os.makedirs(OUT)

    def manifest_of(s):
        return ["profile=sim"] + s + ["qcc_flags=(trial)"] + image

    cases = [("base", stamp, None, "0", "0", [])]
    cases.append(("make_target_rc", stamp, None, "2", "0", ["make_target"]))
    sha = [l for l in stamp if l.startswith("git_sha256=")][0]
    cases.append(("git_sha256_changed", swap(stamp, "git_sha256", sha[-64:-1] + ("0" if sha[-1] != "0" else "1")),
                  None, "0", "0", ["git_pin"]))
    cases.append(("git_path_twice", stamp + ["git_path=/usr/bin/git"], None, "0", "0", ["git_pin"]))
    cases.append(("qnx_host_missing", [l for l in stamp if not l.startswith("qnx_host=")], None, "0", "0",
                  ["qnx_host"]))
    cases.append(("qcc_from_path", swap(stamp, "qcc_path", "qcc"), None, "0", "0", ["qcc"]))
    cases.append(("qcc_sha256_short", swap(stamp, "qcc_sha256", "abc"), None, "0", "0", ["qcc"]))
    cases.append(("make_source_other", swap(stamp, "make_source", "planted"), None, "0", "0", ["make_id"]))
    cases.append(("make_path_relative", swap(stamp, "make_path", "make"), None, "0", "0", ["make_id"]))
    # R270: the SDP's make as build_tools.py make-id prints it (the owner's stamp, docs/evidence/T-01c/a2/)
    sdp = swap(swap(swap(swap(stamp, "make_path", "<QNX_HOST>/usr/bin/make"), "make_sha256",
                          "d22477d66ddbf53afb69a65f1a4fb3c02b34fa8d54ab170a1a2e3453a7f7f45e"), "make_version", "4.4.1"),
               "make_source", "sdp com.qnx.qnx800.host.linux.x86_64.build.thirdparty 0.0.1.00282T202404151301L")
    cases.append(("sdp_make", sdp, None, "0", "0", []))
    cases.append(("pair_system_path_sdp_source", swap(sdp, "make_path", "/usr/bin/make"), None, "0", "0",
                  ["make_id"]))
    cases.append(("pair_sdp_path_system_source", swap(sdp, "make_source", "system"), None, "0", "0", ["make_id"]))
    cases.append(("make_path_other_absolute", swap(stamp, "make_path", "/usr/local/bin/make"), None, "0", "0",
                  ["make_id"]))
    cases.append(("src_blob_mismatch", swap(stamp, "src_blob_mismatches", "1"), None, "0", "0", ["src_blobs"]))
    cases.append(("elf_failures_1", swap(stamp, "elf_check_failures", "1"), None, "0", "0", ["elf_check"]))
    cases.append(("elf_programs_short", swap(stamp, "elf_check_programs", str(len(progs) - 1)), None, "0", "0",
                  ["elf_check"]))
    cases.append(("elf_ok_line_missing", [l for l in stamp if l != "elf_check simd ok"], None, "0", "0",
                  ["elf_check"]))
    cases.append(("make_image_rc", stamp, None, "0", "2", ["make_image"]))
    cases.append(("mkifs_from_path", stamp, swap(manifest_of(stamp), "mkifs_path", "mkifs"), "0", "0",
                  ["image_tools"]))
    cases.append(("mkqnximage_package_empty", stamp, swap(manifest_of(stamp), "mkqnximage_package", ""), "0", "0",
                  ["image_tools"]))
    cases.append(("profile_lab", stamp, swap(manifest_of(stamp), "profile", "lab"), "0", "0", ["image_tools"]))
    cases.append(("manifest_lacks_a_stamp_line", stamp, [l for l in manifest_of(stamp) if not l.startswith(
        "git_path=")], "0", "0", ["image_stamp"]))
    cases.append(("no_stamp_file", None, manifest_of(stamp), "0", "0", STAMP_CONDS))
    cases.append(("no_manifest_file", stamp, False, "0", "0", ["image_tools", "image_stamp"]))

    good = 0
    for name, s, m, rc_t, rc_i, want in cases:
        d = os.path.join(OUT, name)
        os.makedirs(d)
        sp, mp = os.path.join(d, "build-stamp.txt"), os.path.join(d, "deploy-manifest.txt")
        if s is not None:
            with open(sp, "w", encoding="utf-8") as f:
                f.write("\n".join(s) + "\n")
        if m is not False:
            with open(mp, "w", encoding="utf-8") as f:
                f.write("\n".join(m if m is not None else manifest_of(s)) + "\n")
        p = subprocess.run([sys.executable, "-I", "-B", CHECK, "--lock", LOCK,
                            "--stamp", sp, "--bin", BIN, "--make-target-rc", rc_t, "--manifest", mp,
                            "--make-image-rc", rc_i], capture_output=True, text=True)
        with open(os.path.join(d, "a2-check.txt"), "w", encoding="utf-8") as f:
            f.write(p.stdout + p.stderr)
        failed = sorted(l.split("=", 1)[0][3:] for l in p.stdout.split("\n") if l.startswith("a2_") and "=FAIL" in l)
        last = p.stdout.rstrip("\n").split("\n")[-1]
        ok = failed == sorted(want) and (last == "a2=PASS") == (not want) and p.returncode == (1 if want else 0)
        good += ok
        print("%-28s %s  exit=%d failed=%s expected=%s  %s" % (name, "as expected" if ok else "NOT AS EXPECTED",
                                                               p.returncode, ",".join(failed) or "none",
                                                               ",".join(sorted(want)) or "none", last))
    objcopy = os.path.join(QNX_HOST, "usr", "bin", "ntox86_64-objcopy")
    for name, a, b, want in (("sections_same_program", "simd", "simd", ".text=EQUAL"),
                             ("sections_two_programs", "hello", "simd", ".text=DIFF")):
        p = subprocess.run(["bash", os.path.join(HERE, "a2_sections.sh"), objcopy, os.path.join(BIN, a),
                            os.path.join(BIN, b), OUT], capture_output=True, text=True)
        line = p.stdout.strip()
        ok = p.returncode == 0 and want in line and "ERROR" not in line and (
            want != ".text=EQUAL" or line.count("=EQUAL") == 3)
        good += ok
        print("%-28s %s  %s %s:%s" % (name, "as expected" if ok else "NOT AS EXPECTED", a, b, line))
    total = len(cases) + 2
    print("trial: %d cases, %d as expected" % (total, good))
    return 0 if good == total else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
