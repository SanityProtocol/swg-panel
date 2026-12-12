#!/usr/bin/env python3
"""Self-test — third-party notices for the Go binaries we publish (forks/go-notices.py, fork-binaries.yml; PRE-RELEASE §X,
usque-pin backlog F4). A Go binary carries the Go standard library and every module it links; BSD-3 and Apache-2.0 ask for
their notices with a binary copy, so each Go release gets <asset>.NOTICES.txt beside its binary.

A fake `go` on PATH answers `version -m` with a fixture build info, `env GOROOT` with a fixture root and `mod download -json`
with fixture module directories, so no toolchain and no network are needed.

  [1] the Go standard library: named with the binary's Go version, GOROOT's LICENSE and PATENTS in full.
  [2] every module the build info lists, by path and version, with every licence file it holds (LICENSE, PATENTS,
      LICENSE.md, COPYING) in full.
  [3] a replaced module (a `=>` line) is read from its replacement, never from the module it replaced.
  [4] a module with no licence file is named and said so, with a warning, and the run still succeeds; a local
      replacement is named and never downloaded.
  [5] a file with no Go build info fails the run; so does a module go cannot fetch (a proxy or sum.golang.org timeout),
      with go's own reason (from its JSON `Error`), and no file is written — never "no licence file" for it (review F1, F3).
      The intro names THIRD-PARTY.md for the program's own licence, never the release notes (only usque's carry it, F2).
  [6] the workflow: the notices step runs after the pin check, for Go builds only, from the module cache alone
      (GOPROXY=off, GOSUMDB=off: no network lookup to time out, verify F4), and writes out/<asset>.NOTICES.txt;
      publishing keeps it (only the .sha256 files go), leaves it out of the checksum table, and names it in the notes in
      English and Russian.

Run: python3 tests/go_notices_selftest.py    (0 = pass)
     --perturb-norepl   the script ignores `=>` lines — [3] goes RED
     --perturb-nostd    the script skips GOROOT's licence — [1] goes RED
     --perturb-onelic   the script keeps only a module's first licence file — [2] goes RED
     --perturb-nostep   the workflow loses its notices step — [6] goes RED
     --perturb-fetchok  a module go cannot fetch is written up as one with no licence file again — [5] goes RED
     --perturb-online   the notices step asks the network again — [6] goes RED
"""
import json, os, re, shutil, subprocess, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PLANT = next((a for a in sys.argv[1:] if a.startswith("--perturb-")), "")
FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)) if detail and not cond else ""))
    if not cond: FAILS.append(name)

script = open(os.path.join(ROOT, "forks", "go-notices.py"), encoding="utf-8").read()
wf = open(os.path.join(ROOT, ".github", "workflows", "fork-binaries.yml"), encoding="utf-8").read()
def plant(text, old, new, what):
    if old not in text:
        sys.exit("PERTURB FAILED — anchor missing for %s: %r" % (what, old))
    return text.replace(old, new, 1)
if PLANT == "--perturb-norepl":
    script = plant(script, 'elif len(f) >= 2 and f[0] == "=>" and mods:', 'elif False:', PLANT)
elif PLANT == "--perturb-nostd":
    script = plant(script, "std = licence_files(goroot)", "std = []", PLANT)
elif PLANT == "--perturb-onelic":
    script = plant(script, "    return out\n\n\ndef module_dir", "    return out[:1]\n\n\ndef module_dir", PLANT)
elif PLANT == "--perturb-fetchok":
    script = plant(script, '''        sys.exit("go-notices: %s@%s could not be read: %s" % (path, ver, why or (e.stderr or "").strip() or e))''',
                   "        return ''", PLANT)
elif PLANT == "--perturb-online":
    wf = plant(wf, '        env: { GOPROXY: "off", GOSUMDB: "off" }\n', "", PLANT)
elif PLANT == "--perturb-nostep":
    wf = plant(wf, "      - name: third-party notices (Go)\n", "      - name: (gone)\n", PLANT)

T = tempfile.mkdtemp(prefix="gonotices.")
try:
    def put(rel, text):
        p = os.path.join(T, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh: fh.write(text)
        return p
    put("goroot/LICENSE", "Copyright 2009 The Go Authors.\nGO-STD-LICENCE-TEXT\n")
    put("goroot/PATENTS", "GO-STD-PATENTS-TEXT\n")
    put("goroot/README.md", "not a licence\n")
    put("mods/example.com/alpha@v1.2.3/LICENSE", "ALPHA-LICENSE-TEXT\n")
    put("mods/example.com/alpha@v1.2.3/PATENTS", "ALPHA-PATENTS-TEXT\n")
    put("mods/example.com/alpha@v1.2.3/main.go", "package alpha\n")
    put("mods/example.com/beta@v0.0.0-20260101000000-abcdef123456/LICENSE.md", "BETA-LICENSE-MD-TEXT\n")
    put("mods/example.com/gamma@v2.0.0/COPYING", "GAMMA-ORIGINAL-SHOULD-NOT-APPEAR\n")
    put("mods/example.com/gamma-fork@v2.0.1/COPYING", "GAMMA-FORK-COPYING-TEXT\n")
    put("mods/example.com/nolicence@v0.1.0/doc.go", "package nolicence\n")
    BI = ("{bin}: go1.27.1\n\tpath\texample.com/prog\n\tmod\texample.com/prog\t(devel)\t\n"
          "\tdep\texample.com/alpha\tv1.2.3\th1:aaa=\n"
          "\tdep\texample.com/beta\tv0.0.0-20260101000000-abcdef123456\th1:bbb=\n"
          "\tdep\texample.com/gamma\tv2.0.0\n\t=>\texample.com/gamma-fork\tv2.0.1\th1:ccc=\n"
          "\tdep\texample.com/nolicence\tv0.1.0\th1:ddd=\n"
          "\tdep\texample.com/local\tv0.0.0\n\t=>\t./third_party/local\t\n"
          "\tbuild\t-trimpath=true\n\tbuild\tCGO_ENABLED=0\n")
    put("bi.txt", BI)
    fake = put("bin/go", r'''#!/usr/bin/env python3
import json, os, sys
T = %r
a = sys.argv[1:]
open(os.path.join(T, "calls.log"), "a").write(" ".join(a) + "\n")
if a[:2] == ["version", "-m"]:
    if a[2].endswith("notgo"):
        sys.stderr.write(a[2] + ": could not read Go build info\n"); sys.exit(1)
    print(open(os.path.join(T, "bi.txt")).read().format(bin=a[2]), end="")
    if a[2].endswith("offline"):
        print("\tdep\texample.com/unreachable\tv9.9.9\th1:eee=")
elif a[:2] == ["env", "GOROOT"]:
    print(os.path.join(T, "goroot"))
elif a[:3] == ["mod", "download", "-json"]:
    d = os.path.join(T, "mods", a[3])
    if not os.path.isdir(d):   # as go does with -json: the error in the JSON on stdout
        print(json.dumps({"Path": a[3].split("@")[0], "Version": a[3].split("@")[1],
                          "Error": "lookup sum.golang.org: i/o timeout"})); sys.exit(1)
    print(json.dumps({"Path": a[3].split("@")[0], "Version": a[3].split("@")[1], "Dir": d}))
else:
    sys.exit("fake go: " + " ".join(a))
''' % T)
    os.chmod(fake, 0o755)
    sp = put("go-notices.py", script)
    env = dict(os.environ, PATH=os.path.join(T, "bin") + ":" + os.environ.get("PATH", ""))
    def run(binary, dest):
        return subprocess.run([sys.executable, sp, binary, dest, "prog (prog-linux-amd64)"], env=env, capture_output=True,
                              text=True, timeout=60)
    put("prog-linux-amd64", "\x7fELF fake")
    r = run(os.path.join(T, "prog-linux-amd64"), os.path.join(T, "out.txt"))
    out = open(os.path.join(T, "out.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(T, "out.txt")) else ""
    calls = open(os.path.join(T, "calls.log")).read() if os.path.exists(os.path.join(T, "calls.log")) else ""

    # [1] the standard library
    check("[1] the run succeeds", r.returncode == 0, (r.returncode, r.stderr[-300:]))
    check("[1] the Go standard library is named with the binary's Go version", "Go standard library — go1.27.1" in out)
    check("[1] …with GOROOT's LICENSE and PATENTS in full, and nothing else of GOROOT",
          "GO-STD-LICENCE-TEXT" in out and "GO-STD-PATENTS-TEXT" in out and "not a licence" not in out)
    # [2] every module, every licence file
    check("[2] each module is named by path and version",
          all(h in out for h in ("example.com/alpha v1.2.3", "example.com/beta v0.0.0-20260101000000-abcdef123456",
                                 "example.com/nolicence v0.1.0")), out[:400])
    check("[2] …with every licence file it holds (LICENSE and PATENTS, LICENSE.md), never its code",
          "ALPHA-LICENSE-TEXT" in out and "ALPHA-PATENTS-TEXT" in out and "BETA-LICENSE-MD-TEXT" in out
          and "package alpha" not in out)
    check("[2] the intro counts the modules the build info lists", "the 5 module(s) below" in re.sub(r"\s+", " ", out))
    # [3] a replacement
    check("[3] a replaced module is read from its replacement",
          "example.com/gamma-fork v2.0.1" in out and "GAMMA-FORK-COPYING-TEXT" in out
          and "GAMMA-ORIGINAL-SHOULD-NOT-APPEAR" not in out)
    # [4] no licence, a local replacement
    nl = out.split("example.com/nolicence v0.1.0", 1)[-1][:200]
    check("[4] a module with no licence file is said so, with a warning, and the run succeeds",
          "(no licence file found in this module)" in nl and "example.com/nolicence@v0.1.0 has no licence file" in r.stderr
          and r.returncode == 0, (nl, r.stderr[-300:]))
    check("[4] a local replacement is named and never downloaded",
          "./third_party/local" in out and "local replacement" in out and "third_party" not in calls, calls)
    # [5] not a Go binary
    r5 = run(os.path.join(T, "notgo"), os.path.join(T, "out5.txt"))
    check("[5] a file with no Go build info fails the run", r5.returncode != 0, r5.returncode)
    r5b = run(os.path.join(T, "offline"), os.path.join(T, "out5b.txt"))
    check("[5] a module go cannot fetch fails the run, with go's own reason, and writes no file",
          r5b.returncode != 0 and "example.com/unreachable@v9.9.9" in r5b.stderr and "i/o timeout" in r5b.stderr
          and not os.path.exists(os.path.join(T, "out5b.txt")), (r5b.returncode, r5b.stderr[-300:]))
    intro = re.sub(r"\s+", " ", out.split("=" * 78, 1)[0])
    check("[5] the intro names THIRD-PARTY.md for the program's own licence, not the release notes",
          "THIRD-PARTY.md" in intro and "release notes" not in intro, intro)

    # [6] the workflow, as written
    def step(name):
        m = re.search(r"^      - name: %s\n((?:        .*\n|\n)+)" % re.escape(name), wf, re.M)
        return m.group(1) if m else ""
    st = step("third-party notices (Go)")
    order = [wf.find("- name: verify against the installer's pin"), wf.find("- name: third-party notices (Go)"),
             wf.find("- uses: actions/upload-artifact@v4")]
    check("[6] the notices step runs after the pin check and before the upload", st != "" and -1 not in order
          and order == sorted(order), order)
    check("[6] …for Go builds only", "if: steps.f.outputs.kind == 'go'" in st, st[:200])
    check("[6] …from the module cache alone (GOPROXY and GOSUMDB off)", 'env: { GOPROXY: "off", GOSUMDB: "off" }' in st, st[:300])
    check("[6] …and writes out/<asset>.NOTICES.txt with forks/go-notices.py",
          'python3 forks/go-notices.py "out/${{ steps.f.outputs.asset }}" "out/${{ steps.f.outputs.asset }}.NOTICES.txt"' in st)
    keep = step("keep only the binaries")
    check("[6] publishing removes only the .sha256 files (the notices are published)",
          "rm -f dl/*.sha256" in keep and "NOTICES" not in keep.replace("echo", ""), keep[:300])
    rel = step("create the release")
    check("[6] the checksum table leaves the notices out", "*.sha256|*.NOTICES.txt) continue" in rel)
    check("[6] the notes name the notices file in English and Russian",
          "notices en" in rel and "notices ru" in rel and "Third-party notices:" in rel and "Сторонние лицензии:" in rel)
finally:
    shutil.rmtree(T, ignore_errors=True)

print()
if PLANT:
    ok = bool(FAILS)
    print(("PERTURB OK — %s went red (%d check(s))" % (PLANT, len(FAILS))) if ok else "PERTURB FAILED — %s and every check still passed" % PLANT)
    sys.exit(0 if ok else 1)
print("ALL PASS" if not FAILS else "%d FAIL" % len(FAILS))
sys.exit(1 if FAILS else 0)
