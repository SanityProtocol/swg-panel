#!/usr/bin/env python3
"""Self-test: the client-format watch (the Client rosters sheet's commit-drift check) watches the file that decides
whether our link imports, and a watch moved to a new file can fire.

ildarmaga's PWDTT client moved to its own repository (ildarmaga/pwdtt-client); ildarmaga/wdtt main stopped at ef69799,
so the watch on its pkg/sharelink could never fire again. A watch repointed to a new file kept the old paths' baseline,
and the new path — with nothing stored to differ from — read "up to date" forever.

  [1] pwdttilg watches ildarmaga/pwdtt-client main backend/subscription.go (parseWdttLink) and backend/subvalidate.go (the
      sub-URL check), not ildarmaga/wdtt
  [2] a client whose stored baseline names only its OLD paths: the next check seeds the new path, and a later commit on it
      reads "changed"; a path that already had a baseline is never re-seeded — its drift stays "changed" until acknowledged
  [3] qWDTT and qWDTT Legacy watch their files where they are now (settings/SettingsStore.kt, profiles/SubscriptionImport.kt —
      moved 2026-08-19); WDTT-Plus watches its link parser (TransferCodec.kt) too; ildarmaga's PWDTT is downloaded from
      ildarmaga/pwdtt-client, never ildarmaga/wdtt (whose releases are now only its server panel)
  [4] a path gone from its branch: GitHub's commit list still answers with the commit that moved it, so the lookup asks the
      file at the branch head too — a 404 there is no commit (unreadable), never a baseline that reads "up to date"
  [5] a panel with no token reads the published fingerprints: a path CI published as gone reads as no commit (unreadable),
      with no API call; the paths published beside it keep their commits
  [6] the CI job (client-fingerprints.yml's own script, GitHub stubbed): a watched file gone from its branch is published
      as gone and every other path is published with it; a path it cannot read (a server error) still publishes nothing
      and fails the run — a partial file would read the missing clients as "no drift"

Hermetic (GitHub reads are stubbed). Run: python3 tests/client_watch_selftest.py   (0 = pass)
     --perturb-seed     only a client with no baseline at all is seeded again → RED in [2]
     --perturb-gone     the lookup trusts the commit list alone (no check at the branch head) → RED in [4]
     --perturb-pubgone  the panel drops a published gone marker (a tokenless panel asks the commit list again) → RED in [5]
     --perturb-cigone   the CI job fails the run on a gone file, as before (nothing published) → RED in [6]
"""
import atexit, importlib.machinery, importlib.util, io, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER = os.path.abspath(os.path.join(HERE, "..", "swg-panel-server"))
PERTURB_SEED = "--perturb-seed" in sys.argv
PERTURB_GONE = "--perturb-gone" in sys.argv
PERTURB_PUBGONE = "--perturb-pubgone" in sys.argv
PERTURB_CIGONE = "--perturb-cigone" in sys.argv
PERTURBED = PERTURB_SEED or PERTURB_GONE or PERTURB_PUBGONE or PERTURB_CIGONE

FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + json.dumps(detail, default=str)[:500]) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)

TMP = tempfile.mkdtemp(prefix="clientwatch-")
atexit.register(shutil.rmtree, TMP, True)
src = open(SERVER, encoding="utf-8").read()
if PERTURB_SEED:
    a = "        if seed and fresh:\n"
    if src.count(a) != 1:
        print("PERTURB FAILED — the anchor is not in the panel exactly once (%d)" % src.count(a)); sys.exit(1)
    src = src.replace(a, "        if seed and fresh and not prev:\n")
    print("(perturbed: only a client with no baseline is seeded — this run must FAIL)")
if PERTURB_GONE:
    a = "                headers=hdr, method=\"HEAD\"), timeout=10).close()\n"
    if src.count(a) != 1:
        print("PERTURB FAILED — the anchor is not in the panel exactly once (%d)" % src.count(a)); sys.exit(1)
    src = src.replace(a, "                headers=hdr, method=\"HEAD\"), timeout=10) if False else None\n")
    print("(perturbed: the commit list alone decides — this run must FAIL)")
if PERTURB_PUBGONE:
    a = '                    elif isinstance(rec, dict) and rec.get("gone") is True:\n'
    if src.count(a) != 1:
        print("PERTURB FAILED — the anchor is not in the panel exactly once (%d)" % src.count(a)); sys.exit(1)
    src = src.replace(a, '                    elif False:\n')
    print("(perturbed: a published gone marker is dropped — this run must FAIL)")
SRV = os.path.join(TMP, "swg-panel-server")
open(SRV, "w", encoding="utf-8").write(src)
loader = importlib.machinery.SourceFileLoader("swgpanel_clientwatch", SRV)
P = importlib.util.module_from_spec(importlib.util.spec_from_loader("swgpanel_clientwatch", loader))
try:
    loader.exec_module(P)
except SystemExit:
    pass

REAL_LATEST = P._gh_latest_commit                   # [2] stubs it; [4] tests the real one
print("[1] what pwdttilg watches")
srcs = P._client_sources("pwdttilg")
check("[1] ildarmaga/pwdtt-client main backend/subscription.go",
      {"owner": "ildarmaga", "repo": "pwdtt-client", "branch": "main", "path": "backend/subscription.go"} in srcs, srcs)
check("[1] …and backend/subvalidate.go, where a sub-URL is accepted or refused",
      {"owner": "ildarmaga", "repo": "pwdtt-client", "branch": "main", "path": "backend/subvalidate.go"} in srcs, srcs)
check("[1] …and nothing in ildarmaga/wdtt, whose main no longer moves", not any(s["repo"] == "wdtt" for s in srcs), srcs)

print("\n[2] a repointed watch")
P.TURN_ROSTER_PATH = os.path.join(TMP, "turn-roster.json")
P._gh_raw = lambda *a, **k: None
NEW, OLD = "backend/subscription.go", "pkg/sharelink/codec.go"
HEAD = {}                                            # (repo, path) -> sha the stub answers; anything else "fails"
P._gh_latest_commit = lambda owner, repo, branch, path: ({"sha": HEAD[(repo, path)], "date": "", "url": ""}
                                                         if (repo, path) in HEAD else None)
def write_roster(files):
    json.dump({"pwdttilg": {"files": files, "at": 1700000000}}, open(P.TURN_ROSTER_PATH, "w"))
def row():
    return P._turn_roster_check()["clients"]["pwdttilg"]

write_roster({OLD: {"commit": "a" * 40, "at": 1700000000}})   # what a panel acknowledged before the repoint
HEAD[("pwdtt-client", NEW)] = "1" * 40
r1 = row()
stored = json.load(open(P.TURN_ROSTER_PATH))["pwdttilg"]
check("[2] the first check after the repoint seeds the new path", (stored["files"].get(NEW) or {}).get("commit") == "1" * 40, stored)
check("[2] …reads up to date, and drops the old path's baseline", r1["status"] == "up_to_date" and OLD not in stored["files"], [r1["status"], stored])
HEAD[("pwdtt-client", NEW)] = "2" * 40
r2 = row()
check("[2] a later commit on the new path reads changed", r2["status"] == "changed", r2)
check("[2] …and is not re-seeded under the operator: the baseline is still the first commit",
      (json.load(open(P.TURN_ROSTER_PATH))["pwdttilg"]["files"].get(NEW) or {}).get("commit") == "1" * 40, json.load(open(P.TURN_ROSTER_PATH)))
r3 = row()
check("[2] …and it stays changed on the next check, until acknowledged", r3["status"] == "changed", r3)
P._turn_roster_ack("pwdttilg")
check("[2] control: acknowledged, it reads up to date", row()["status"] == "up_to_date")

print("\n[3] where the WDTT apps' files are")
QW = "app/src/main/java/com/wdtt/client/"
for cid, repo in (("qwdtt", "proxy-turn-vk-android"), ("qwdttleg", "qwdtt-legacy-android")):
    paths = {s["path"] for s in P._client_sources(cid) if s["repo"] == repo}
    check("[3] %s watches settings/SettingsStore.kt and profiles/SubscriptionImport.kt" % cid,
          paths == {QW + "settings/SettingsStore.kt", QW + "profiles/SubscriptionImport.kt"}, sorted(paths))
check("[3] WDTT-Plus watches its link parser TransferCodec.kt beside SettingsStore.kt",
      {s["path"] for s in P._client_sources("wdttplus")} == {"app/src/main/java/com/wdtt/plus/SettingsStore.kt",
                                                             "app/src/main/java/com/wdtt/plus/TransferCodec.kt"},
      P._client_sources("wdttplus"))
plat = P.TURN_CLIENTS["pwdttilg"]["platforms"]
check("[3] ildarmaga's PWDTT downloads from ildarmaga/pwdtt-client on every OS it lists",
      plat and all((v or {}).get("github") == "https://github.com/ildarmaga/pwdtt-client/releases" for v in plat.values()), plat)

print("\n[4] a path gone from its branch")
import urllib.error, urllib.request
os.environ["SWG_GH_TOKEN"] = "test-token"            # live answers, not the published fingerprints
GONE = {"old/Moved.kt"}
ASKED = []
class _Resp(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): self.close()
def fake_urlopen(req, timeout=None):
    url = req.full_url
    ASKED.append((req.get_method(), url.split("?")[0].rsplit("/repos/", 1)[-1]))
    if "/contents/" in url:
        if any("/contents/" + g in url for g in GONE):
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b""))
        return _Resp(b"")
    return _Resp(json.dumps([{"sha": "d" * 40, "html_url": "u", "commit": {"committer": {"date": "2026-08-19T10:29:57Z"}}}]).encode())
real_urlopen = urllib.request.urlopen
urllib.request.urlopen = fake_urlopen
try:
    P._GH_COMMIT_CACHE.clear()
    gone = REAL_LATEST("o", "r", "main", "old/Moved.kt")
    here = REAL_LATEST("o", "r", "main", "new/Here.kt")
finally:
    urllib.request.urlopen = real_urlopen
check("[4] a moved file (the commit list still names the commit that moved it) reads as no commit", gone is None, gone)
check("[4] …asked at the branch head with HEAD, no file body fetched",
      ("HEAD", "o/r/contents/old/Moved.kt") in ASKED, ASKED)
check("[4] control: a file that is there gives its commit", (here or {}).get("sha") == "d" * 40, here)

print("\n[5] the published fingerprints, no token")
os.environ.pop("SWG_GH_TOKEN", None)
PUB = {"generated_at": 1, "schema": 1, "clients": {"x": {"o/r@main:old/Moved.kt": {"gone": True},
                                                         "o/r@main:new/Here.kt": {"sha": "e" * 40, "date": "d", "url": "u"}}}}
def fake_pub(req, timeout=None):
    url = req.full_url
    ASKED.append((req.get_method(), url))
    if url == P._GH_FP_URL:
        return _Resp(json.dumps(PUB).encode())
    return fake_urlopen(req, timeout)
ASKED.clear()
urllib.request.urlopen = fake_pub
try:
    P._GH_COMMIT_CACHE.clear(); P._GH_FP.update({"at": 0.0, "map": {}, "ok": False})
    gone = REAL_LATEST("o", "r", "main", "old/Moved.kt")
    here = REAL_LATEST("o", "r", "main", "new/Here.kt")
finally:
    urllib.request.urlopen = real_urlopen
check("[5] a path CI published as gone reads as no commit (unreadable), and the API is not asked",
      gone is None and [m for m, u in ASKED if "api.github.com" in u] == [], (gone, ASKED))
check("[5] …the path published beside it keeps its commit", (here or {}).get("sha") == "e" * 40, here)

print("\n[6] the CI job publishes a gone file and the rest")
import re, subprocess
WF = open(os.path.join(HERE, "..", ".github", "workflows", "client-fingerprints.yml"), encoding="utf-8").read()
m = re.search(r"python3 - <<'PY'\n(.*?)\n\s*PY\n", WF, re.S)
script = "\n".join(l[10:] if l.startswith(" " * 10) else l.strip() for l in (m.group(1).split("\n") if m else []))
if PERTURB_CIGONE:
    a = '        return {"gone": True}\n'
    if script.count(a) != 1:
        print("PERTURB FAILED — the anchor is not in the job's script exactly once (%d)" % script.count(a)); sys.exit(1)
    script = script.replace(a, "        raise\n")
    print("(perturbed: the CI job fails on a gone file — this run must FAIL)")
srcs = [s_ for v in P._CLIENT_SOURCES.values() for s_ in v]
MOVED, BROKEN = srcs[0]["path"], srcs[1]["path"]
RUNNER = r'''
import io, json, sys, urllib.error, urllib.request
MOVED, BROKEN, BREAK = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
class R(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): self.close()
def fake(req, timeout=None):
    url = urllib.request.unquote(req.full_url)
    if "/contents/" in url:
        if "/contents/" + MOVED + "?" in url:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b""))
        return R(b"")
    if BREAK and "path=" + BROKEN + "&" in url:
        raise urllib.error.HTTPError(url, 502, "Bad Gateway", {}, io.BytesIO(b""))
    return R(json.dumps([{"sha": "f" * 40, "html_url": "u", "commit": {"committer": {"date": "d"}}}]).encode())
urllib.request.urlopen = fake
exec(compile(open(sys.argv[4]).read(), "client-fingerprints.yml", "exec"), {"__name__": "__main__"})
'''
def ci_run(brk):
    d = tempfile.mkdtemp(dir=TMP)
    os.symlink(SRV, os.path.join(d, "swg-panel-server"))
    open(os.path.join(d, "job.py"), "w").write(script)
    open(os.path.join(d, "runner.py"), "w").write(RUNNER)
    env = dict(os.environ); env.pop("GH_TOKEN", None)
    r = subprocess.run([sys.executable, "runner.py", MOVED, BROKEN, "1" if brk else "0", "job.py"], cwd=d, env=env,
                       capture_output=True, text=True, timeout=120)
    out = os.path.join(d, "out", "client-fingerprints.json")
    return r.returncode, (json.load(open(out)) if os.path.exists(out) else None), r.stdout + r.stderr
rc, doc, log = ci_run(False)
flat = {k: v for files in ((doc or {}).get("clients") or {}).values() for k, v in files.items()}
gone_keys = [k for k, v in flat.items() if v.get("gone")]
check("[6] the job's script was found in the workflow", bool(m and "def latest(" in script), script[:200])
check("[6] a watched file gone from its branch: the run passes and publishes it as gone",
      rc == 0 and len(gone_keys) == 1 and gone_keys[0].endswith(":" + MOVED), (rc, gone_keys, log[-600:]))
check("[6] …and every other watched path is published with its commit",
      len(flat) == len(srcs) and all(v.get("sha") == "f" * 40 for k, v in flat.items() if not k.endswith(":" + MOVED)),
      (len(flat), len(srcs)))
check("[6] …the run log names it", "::warning::gone from its branch" in log and MOVED in log, log[-400:])
rc2, doc2, log2 = ci_run(True)
check("[6] a path it cannot read (a server error) fails the run and publishes nothing", rc2 == 1 and doc2 is None,
      (rc2, bool(doc2), log2[-300:]))

if FAILS:
    print("\n%d FAIL" % len(FAILS))
    if PERTURBED:
        print("PERTURB OK — %d check(s) went red" % len(FAILS)); sys.exit(0)
    sys.exit(1)
print("\nALL PASS")
if PERTURBED:
    print("PERTURB NOT CAUGHT — nothing went red"); sys.exit(1)
