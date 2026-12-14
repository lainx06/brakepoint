# T-12 R388 item 2: the listings of committed files, against the step's 4 files (build/t12c/readme-paths.txt)
# by docs/evidence/T-12/lists_search.py, sha256 17c68ff1f56a0811bcdfb89375ada0f4d6dc13fcc3275cd65a71bbf8ae6c0603; 194 files in scope
LS Makefile:303 pathspecs=[] takes=0 (not evaluated: $(CURDIR); not evaluated: $$patch_file=$$patch_file)
LS Makefile:364 pathspecs=[] takes=0 (not evaluated: mutant_patch_blob=$$patch_blob; not evaluated: $(MUTANT))
LS Makefile:781 pathspecs=[] takes=0 (not evaluated: $$RUN_DIR/ktrace.txt)
LS Makefile:808 pathspecs=[] takes=0 (not evaluated: $$RUN_DIR; not evaluated: $$kev; not evaluated: $$kev; not evaluated: $$kev)
WALK checker/check.py:211 NAMES=no for root, dirs, names in os.walk(run_dir):
LS host/a5-check.sh:76 pathspecs=[':!host/a5-check.sh'] takes=4 kinds=.md,.txt (not evaluated: $@)
LS host/a5-check.sh:142 no literal pathspec (read the call): tracked=$(git ls-files -z | tr '\0' '\n' | sed 's/^/T	/')
LS host/a5-check.sh:147 no literal pathspec (read the call): tracked_build=$(git ls-files build/ | head -5)
LS host/a5-check.sh:148 no literal pathspec (read the call): images=$(git ls-files | grep -E '(^|/)ifs\.bin$|\.ifs$|\.vmdk$|\.img$|(^|/)disk-qemu$' | head -5)
LS host/a5-check.sh:150 no literal pathspec (read the call): kev_lines=$(git ls-files | grep -E '\.kev$' | grep -vE "$kev_ok" | sed 's/^/C\ttrace\t/; s/$/\t1/')
LS host/a5-check.sh:162 pathspecs=['*.kev'] takes=0 (not evaluated: $HOME; not evaluated: $f; not evaluated: $login; not evaluated: $f)
LS host/a5-check.sh:175 no literal pathspec (read the call): same=$(git ls-files -z | python3 -I -c '
WALK host/a5-check.sh:184 NAMES=no for d, _, files in os.walk(root):
LS host/a5-check.sh:203 pathspecs=[] takes=0 (not evaluated: $keys)
WALK host/a6_check.py:1640 NAMES=no runs = sorted(d for d in os.listdir(a.runs_dir) if (RUN_RE.match(d) or MATRIX_RUN_RE.match(d)) and
WALK host/baseline_gate.py:199 NAMES=no for top, dirs, names in os.walk(run_dir):
WALK host/baseline_gate.py:215 NAMES=no present = sorted(n for n in os.listdir(os.path.join(root, "checker")) if n.endswith(".py"))
WALK host/baseline_gate.py:394 NAMES=yes hits = sorted(h for h in glob.glob(os.path.join(glob.escape(root), "docs", "evidence", "*", "runs",
WALK host/build_tools.py:135 NAMES=no for f in sorted(glob.glob(os.path.join(base, ".packages", "metadata", "*", "*", "AssetDescriptor.json"))):
WALK host/build_tools.py:510 NAMES=no found = sorted(os.listdir(folder))
WALK host/freeze_check.py:75 NAMES=no for name in (os.listdir(folder) if os.path.isdir(folder) else ()):
LS host/freeze_check.py:147 no literal pathspec (read the call): """T-04c R147 F-2: the index entries under paths with skip-worktree (`git ls-files -v` tag S or s) or
LS host/freeze_check.py:150 no literal pathspec (read the call): for entry in git_text(repo, "ls-files", "-v", "-z", "--", *paths).split("\0"):
LS host/freeze_check.py:203 no literal pathspec (read the call): extra = git_text(repo, "ls-files", "--others", "--exclude-standard", "-z", "--", *paths).split("\0")
LS host/freeze_check.py:206 no literal pathspec (read the call): added = {p for p in git_text(repo, "ls-files", "-z", "--", *paths).split("\0") if p and p not in tree}
WALK host/matrix_input.py:42 NAMES=no own = sorted(os.path.relpath(p, repo) for p in glob.glob(os.path.join(repo, "target", "*", name + ".c")))
LS host/matrix_input.py:51 pathspecs=['surrogateescape'] takes=0
LS host/run_report.py:156 pathspecs=['diff'] takes=0
WALK host/src_stamp.py:267 NAMES=no for d, dirs, files in os.walk(disk_dir):
WALK host/verify_report.py:149 NAMES=no for d, dirs, fs in os.walk(here):
WALK host/verify_report.py:210 NAMES=no for d, ds, fs in os.walk(top):
WALK tests/host/scratch_repo.py:235 NAMES=no for n in sorted(os.listdir(d)):
LS tests/host/test_a5_check.py:31 pathspecs=['build/'] takes=0
WALK tests/host/test_a6_sim.py:56 NAMES=no for f in sorted(os.listdir(d)):
WALK tests/host/test_a6_sim.py:542 NAMES=no for name in os.listdir(HOST):   # this checkout's a6 and the modules it imports
WALK tests/host/test_a6_sim.py:706 NAMES=no dirs = [sorted(glob.glob(os.path.join(self.RUNS, "%s-*" % s)))[-1] for s in ("features", "secpol", "trace")]
WALK tests/host/test_checker_baseline_gate.py:938 NAMES=no for name in os.listdir(os.path.join(cl.REPO, folder)):
WALK tests/host/test_checker_baseline_gate.py:1039 NAMES=no with_v8 = sorted("checker/" + n for n in os.listdir(os.path.join(cl.REPO, "checker"))
WALK tests/host/test_checker_baseline_gate.py:1232 NAMES=no names = sorted(n for n in os.listdir(os.path.join(cl.REPO, "checker")) if n.endswith(".py"))
WALK tests/host/test_checker_independence.py:85 NAMES=no names = sorted(n for n in os.listdir(folder) if n.endswith(".py"))
WALK tests/host/test_checker_recorded_run.py:35 NAMES=no for name in sorted(os.listdir(RECORDED)):
WALK tests/host/test_checker_recorded_t03b.py:124 NAMES=no self.assertEqual({n for n in os.listdir(RUNS) if n.startswith("lab-")}, listed)
WALK tests/host/test_checker_report.py:252 NAMES=no names = sorted(os.listdir(out[0]))
WALK tests/host/test_fixtures.py:122 NAMES=no self.assertEqual(set(os.listdir(FIX)), want)
WALK tests/host/test_fixtures.py:145 NAMES=no for name in os.listdir(FIX):
LS tests/host/test_git_guard.py:235 pathspecs=['target/', 'target/sim/link.h'] takes=0
LS tests/host/test_git_guard.py:305 pathspecs=['target/', 'target'] takes=0
LS tests/host/test_git_guard.py:330 pathspecs=['target/sim/simd.c', 'target', 'MUTANT=m1'] takes=0
WALK tests/host/test_hero_page.py:60 NAMES=no for name in os.listdir(TL):
WALK tests/host/test_ktrace.py:536 NAMES=no self.assertEqual(sorted(os.listdir(d)), ["C7.align.json", "C7.crosscheck.txt"])
WALK tests/host/test_ktrace.py:571 NAMES=no self.assertEqual(os.listdir(d), [])
WALK tests/host/test_ktrace_decode.py:119 NAMES=no self.assertEqual(sorted(f for f in os.listdir(self.r.path(self.out)) if f.endswith(".txt")),
WALK tests/host/test_markers.py:138 NAMES=yes logs = sorted(glob.glob(os.path.join(REPO, "docs", "evidence", "T-01", "runs", "*", "serial.log")))
WALK tests/host/test_matrix_target.py:344 NAMES=no self.assertEqual(sorted(os.listdir(self.r.path("build/image/stage/bin"))),
WALK tests/host/test_matrix_target.py:346 NAMES=no self.assertEqual(sorted(os.listdir(self.r.path("build/image/stage/ham"))), ["ham", "hamctrl", "libham.so.2"])
WALK tests/host/test_mutants.py:50 NAMES=no for p in glob.glob(os.path.join(REPO, f, "*.patch"))), key=lambda m: int(m[1:]))
WALK tests/host/test_mutants.py:53 NAMES=no for p in glob.glob(os.path.join(REPO, FOLDER_T03A, "*.patch"))), sorted(T03A))
WALK tests/host/test_mutants.py:55 NAMES=no for p in glob.glob(os.path.join(REPO, FOLDER_T03B, "*.patch"))), sorted(T03B))
WALK tests/host/test_qemu_run.py:159 NAMES=no for d in os.listdir("/proc"):
WALK tests/host/test_qemu_run.py:189 NAMES=no for d in os.listdir(run_root) if os.path.isdir(run_root) else []:
WALK tests/host/test_qemu_run.py:299 NAMES=no for f in os.listdir(ev):
WALK tests/host/test_qemu_run.py:812 NAMES=no self.assertEqual(os.listdir(os.path.join(ev, "ktrace")), ["C7.kev"])
WALK tests/host/test_sim_core.py:357 NAMES=no patches = sorted(f for f in os.listdir(HOST_MUTANTS) if f.endswith(".patch"))
WALK tests/host/test_sim_core2d.py:372 NAMES=no for name in sorted(os.listdir(d)):
WALK tests/host/test_sim_replay.py:206 NAMES=no for f in sorted(os.listdir(FIXTURES)):
WALK tests/host/test_sim_replay.py:225 NAMES=no self.assertEqual(used, {f for f in os.listdir(FIXTURES) if f.endswith(".scn")})
WALK tests/host/test_simd_source.py:704 NAMES=no for name in sorted(f for f in os.listdir(folder) if re.fullmatch(r"m\d+\.patch", f)):
WALK tests/host/test_t01c_build_chain.py:349 NAMES=no for d, _dirs, files in os.walk(os.path.join(REPO, top)):
WALK tests/host/test_t01d_build_inputs.py:278 NAMES=no for n in sorted(os.listdir(self.r.path("build/target/x86_64"))):
WALK tests/host/test_t01f_scrub.py:184 NAMES=no self.assertEqual(os.listdir(tmp), [], "FB1v: verify.sh left files in its TMPDIR")
WALK tests/host/test_t01g_build_chain.py:158 NAMES=no got = sorted(os.listdir(self.r.path("build/image/stage/bin")))
WALK tests/host/test_t01g_build_chain.py:259 NAMES=no got = sorted(os.listdir(self.r.path("build/image/stage/bin")))
WALK tests/host/test_t04b_r141.py:118 NAMES=no for name in os.listdir(out):
WALK tests/host/test_t04b_r141.py:332 NAMES=yes for card in sorted(os.listdir(os.path.join(REPO, "docs", "evidence"))):
WALK tests/host/test_t04b_r141.py:336 NAMES=no for name in sorted(os.listdir(runs)):
WALK tests/host/test_t04b_r142.py:136 NAMES=no for name in os.listdir(out):
WALK tests/host/test_t04d_r165.py:243 NAMES=yes for card in sorted(os.listdir(os.path.join(REPO, "docs", "evidence"))):
WALK tests/host/test_t04d_r165.py:245 NAMES=no for name in sorted(os.listdir(runs)) if os.path.isdir(runs) else ():
WALK tests/host/test_t04d_r166_decoder.py:265 NAMES=yes for card in sorted(os.listdir(os.path.join(REPO, "docs", "evidence"))):
WALK tests/host/test_t04d_r166_decoder.py:267 NAMES=no for name in sorted(os.listdir(runs)) if os.path.isdir(runs) else ():
WALK tests/host/test_t04e_verify_reports.py:192 NAMES=no self.assertEqual(os.listdir(self.tmp), [], "%s: verify.sh left files in its TMPDIR" % tag)
WALK tests/host/test_t04e_verify_reports.py:268 NAMES=no self.assertEqual(os.listdir(self.tmp), [], "%s: verify.sh left files in its TMPDIR" % tag)
WALK tests/host/test_t04g_verify.py:230 NAMES=no self.assertEqual(os.listdir(self.tmp), [], "%s: verify.sh left files in its TMPDIR" % tag)
WALK tests/host/test_t07_form.py:68 NAMES=no for name in sorted(os.listdir(FIXTURES)):
WALK tests/host/test_t07b_image.py:60 NAMES=no self.assertEqual(sorted(os.listdir(self.r.path("build/image/stage/ham"))), ["ham", "hamctrl", "libham.so.2"],
WALK tests/host/test_t07b_image.py:61 NAMES=no "HI1: stage/ham holds %r" % sorted(os.listdir(self.r.path("build/image/stage/ham"))))
WALK tests/host/test_t11_snapshot.py:97 NAMES=no self.assertEqual(os.listdir(os.path.dirname(path)), ["row.scn"], "N1: the folder holds more than the file")
WALK tests/host/test_t11_snapshot.py:115 NAMES=no self.assertEqual(os.listdir(there), [], "N2: %s: something was written there" % kind)
LS tests/host/test_t11b_grammar.py:463 pathspecs=['*.scn'] takes=0
LS tests/host/test_t11b_unchanged.py:115 pathspecs=['*.scn'] takes=0
LS tests/host/test_t11b_unchanged.py:133 pathspecs=['*.accept'] takes=0
LS tests/host/test_t12_aisle.py:94 pathspecs=['docs/evidence/*matrix.json'] takes=0
LS tests/host/test_t12_aisle.py:119 pathspecs=['docs/evidence/*/runs/*/serial.log'] takes=0
WALK tests/host/test_t12_aisle.py:228 NAMES=no self.assertEqual(sorted(f for f in os.listdir(FIX) if f.startswith("a-f")), list(AISLE),
LS tests/host/test_t12_geometry.py:473 pathspecs=[] takes=0 (not evaluated: /*.scn)
LS tests/host/test_t12_geometry.py:475 pathspecs=[').split('] takes=0
WALK tests/host/test_t12_independence.py:93 NAMES=no names = sorted(n for n in os.listdir(folder) if n.endswith(".py"))
LS tests/host/test_t12_readers.py:84 no literal pathspec (read the call): return subprocess.run(["git", "-C", REPO, "ls-files", "--"] + list(patterns), capture_output=True, text=True,
LS tests/host/test_t12_rule9.py:121 pathspecs=['docs/evidence/T-07/readout/records/*/serial-excerpt.txt', 'docs/evidence/T-07b/*excerpt*.txt', 'docs/evidence/T-07b/*/*excerpt*.txt', 'docs/evidence/T-07b/*/*/*excerpt*.txt', 'docs/evidence/T-11/runs/*/serial-excerpt.txt'] takes=0
LS tests/host/test_t12_rule9.py:127 pathspecs=['latin-1'] takes=0 (not evaluated: /*.scn)
WALK tests/host/test_t12_rules.py:183 NAMES=no return sorted({f.rsplit(".", 1)[0] for f in os.listdir(FIX) if f.endswith((".plan", ".edit"))})
WALK tests/host/test_t12_rules.py:259 NAMES=no scns = sorted(f for f in os.listdir(FIX) if f.endswith(".scn"))
WALK tests/host/test_t12_rules.py:263 NAMES=no self.assertEqual(sorted(f for f in os.listdir(FIX) if not f.endswith((".scn", ".plan", ".edit"))),
LS tests/host/test_t12b_claim.py:152 pathspecs=['latin-1'] takes=0 (not evaluated: /*.scn)
WALK tests/host/test_t12b_doubts.py:76 NAMES=yes return sorted(os.path.dirname(p) for p in glob.glob(os.path.join(REPO, "docs", "evidence", "*", "runs", "*",
WALK tests/host/test_t12b_mutants.py:112 NAMES=no for name in sorted(os.listdir(os.path.join(REPO, d))):
WALK tests/host/test_t12b_mutants.py:121 NAMES=no return {g: sorted(os.listdir(os.path.join(REPO, "target", g))) if os.path.isdir(os.path.join(REPO, "target", g
WALK tests/host/test_t12b_mutants.py:157 NAMES=no self.assertEqual(sorted(os.listdir(os.path.join(REPO, FOLDER))), [n + ".c" for n in NAMES],
LS tests/host/test_t12b_witness.py:141 no literal pathspec (read the call): p = subprocess.run(["git", "--no-replace-objects", "-C", REPO, "ls-files", "-z", "--", pattern],
WALK tests/host/test_t12c_r415.py:128 NAMES=no run = run_copy("g%d" % len(os.listdir(M["tmp"])), text)
WALK tests/host/test_t17_grammar.py:241 NAMES=no names = sorted(n for n in os.listdir(FIX2D) if n.endswith(".scn"))
WALK tests/host/test_verify_sh.py:77 NAMES=no self.assertEqual(os.listdir(self.tmp), [], "R152: verify.sh left files in its TMPDIR")
WALK tests/host/test_verify_sh.py:282 NAMES=no for d, dirs, files in os.walk(scratch):
WALK tools/loop/suite-par.py:151 NAMES=no names = set(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(start, "test_*.py")))
WALK tools/loop/suite-par.py:213 NAMES=no logs = sorted(os.listdir(BLOCK_DIR))
WALK tools/loop/suite-par.py:245 NAMES=no starts = ["tests/host"] + sorted(d for d in glob.glob("docs/evidence/*/tools") if os.path.isdir(d))
WALK tools/loop/suite-par.py:246 NAMES=no return [(s, sorted(os.path.basename(p) for p in glob.glob(os.path.join(s, "test_*.py")) if os.path.isfile(p)))
LS_LINES 34 LS_TAKING 1 WALK_LINES 83 WALK_NAMING 6
