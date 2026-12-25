#!/usr/bin/env python3
"""Self-test — work that is still running is not called failed (1.8.14 card 14, the sign of life).

A run reported "updating" once, at its start, and the panel called it failed when it had heard nothing for 5 minutes: a
kernel module build, a slow mirror or a Docker pull read "update failed" while it was running.

  scripts (lib/common.sh as it is, panel_req replaced by a recorder):
  [1] loop     while a run lasts the panel is told every LC_BEAT_S, on proc-beat only (proc-status goes out twice: the
               start and the end), and host_proc's time moves; at most LC_BEAT_MAX times; nothing after the end of a run that
               succeeded, failed, was interrupted, handed itself on (exec keeps the PID) or was killed (-9); the end is
               never overwritten; the loop holds no descriptor of the script (update.sh's lock is free, the tee ends)
  [2] targets  a file that says another state, or is gone, is left alone; a run that reports by file only posts nothing; a
               node key the panel refuses starts no loop; convert.sh's second file (LC_FILE_ALT) is kept fresh too
  panel (a real one on 127.0.0.1):
  [3] beat     moves the time of the state the panel has, and nothing else; another state, none, an end, an unknown node key:
               nothing changes; an Update request nobody reported on becomes "updating" and keeps its own `at` (swg-noded
               would run a request with a new one again)
  [4] clocks   12 minutes of work with a sign of life is still running for the tag, the button and the request's time-out;
               without one it fails after 5; the panel guesses an end only when the work has gone silent; an "update-failed" the script
               reported stays, whatever version the node runs
  [5] start    a panel that starts in the middle of its own update keeps "updating"; an old one, and an end, are dropped
  [6] 1.8.13   the released panel, sent the same calls: its node store does not change by a byte, also when the server's key
               has changed in between, and it still reports the change
  node:
  [7] nix      swg-noded turns .update-beat into the call, once, and leaves .update-result alone

Run: python3 tests/work_beat_selftest.py      (0 = pass)
     --perturb <name>   plants one regression and expects RED in its section (PLANTS below)
"""
import contextlib, importlib.machinery, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, time
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
REL = "f0e1d6ab"      # 1.8.13-beta as released
PLANTS = {   # name: (section, file, anchor, replacement)
    "asreport":  ("[1]", "lib", 'panel_req POST "${LC_URL%/}/api/node/proc-beat"', 'panel_req POST "${LC_URL%/}/api/node/proc-status"'),
    "nocap":     ("[1]", "lib", "_n < LC_BEAT_MAX; _n++", "1; _n++"),
    "handoff":   ("[1]", "lib", "  lc_beat_stop                                                  # exec keeps", "  :  # exec keeps"),
    "nopid":     ("[1]", "lib", '      kill -0 "$$" || exit 0\n', ""),
    "keepfds":   ("[1]", "lib", '*) eval "exec $_f>&-";;', "*) ;;"),
    "lateend":   ("[1]", "lib", "  lc_beat_stop                                                 # before the end", "  : # before the end"),
    "blindtouch": ("[2]", "lib", '[ "$s" != "$2" ] || touch -c "$1"', 'touch "$1"'),
    "refused":   ("[2]", "lib", '"3:HTTP 403") LC_REFUSED=1; break', '"3:HTTP 403") break'),
    "noalt":     ("[2]", "lib", ' _lc_beat_touch "${LC_FILE_ALT:-}" "$st"', ""),
    "anystate":  ("[3]", "panel", 'or state != (ps.get("state") or ("updating" if c.get("update") else "")):', "or not c:"),
    "sincelost": ("[3]", "panel", 'ps["since"] = (work_since(nodes[nid]) if _proc_inprogress(_was.get("state")) or nodes[nid].get("update") else None) or ps["at"]', 'ps["since"] = ps["at"]'),
    "sincekept": ("[3]", "panel", 'if _proc_inprogress(_was.get("state")) or nodes[nid].get("update") else None) or ps["at"]', 'if True else None) or ps["at"]'),
    "moveat":    ("[3]", "panel", '    c["proc_status"] = dict(ps, state=state, at=int(time.time()))\n    return True',
                  '    c["proc_status"] = dict(ps, state=state, at=int(time.time()))\n    if c.get("update"): c["update"]["at"] = int(time.time())\n    return True'),
    "reqclock":  ("[4]", "panel", '    return max((c.get("update") or {}).get("at") or 0, (ps.get("at") or 0) if ps.get("state") == "updating" else 0)',
                  '    return (c.get("update") or {}).get("at") or 0'),
    "earlyguess": ("[4]", "panel", "PROC_GUESS = 240", "PROC_GUESS = 8"),
    "healfail":  ("[4]", "panel", '(_ps.get("state") == "update-failed" and _ps.get("guess"))', '(_ps.get("state") == "update-failed")'),
    "noheal":    ("[4]", "panel", '(_ps.get("state") == "update-failed" and _ps.get("guess"))', 'False'),
    "dropstart": ("[5]", "panel", "_proc_inprogress(_hpfirst) and time.time()", "False and time.time()"),
    "keepold":   ("[5]", "panel", "os.path.getmtime(_hpp) <= PROC_GRACE", "os.path.getmtime(_hpp) <= 10**9"),
    "asreport13": ("[6]", "self", "", ""),
    "keepbeat":  ("[7]", "noded", "        os.unlink(UPDATE_BEAT_FILE)\n", "        os.stat(UPDATE_BEAT_FILE)\n"),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
SECTION, FAILS = [""], []
def section(s):
    SECTION[0] = s; print(s, flush=True)
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))

SRC = {"lib": "lib/common.sh", "panel": "swg-panel-server", "noded": "swg-noded"}
TXT = {k: open(os.path.join(ROOT, f), encoding="utf-8").read() for k, f in SRC.items()}
for _n, (_s, _w, _o, _r) in PLANTS.items():        # every plant's anchor, on every run: one that moved would plant nothing
    if _w in TXT and TXT[_w].count(_o) != 1:
        sys.exit("plant %s: its anchor is in %s %d times" % (_n, SRC[_w], TXT[_w].count(_o)))
if MODE and PLANTS[MODE][1] in TXT:
    TXT[PLANTS[MODE][1]] = TXT[PLANTS[MODE][1]].replace(PLANTS[MODE][2], PLANTS[MODE][3])
TMP = tempfile.mkdtemp(prefix="work-beat-")
F = {}
for k, name in (("lib", "common.sh"), ("panel", "swg-panel-server"), ("noded", "swg-noded")):
    F[k] = os.path.join(TMP, name)
    with open(F[k], "w", encoding="utf-8") as f:
        f.write(TXT[k])
for extra in ("VERSION",):
    shutil.copy(os.path.join(ROOT, extra), TMP)

RUN = r'''
source "$1" >/dev/null 2>&1; set -euo pipefail; D="$2"; DRYRUN=false
panel_req(){ echo "$(date +%s.%N) ${2##*/} $SWG_BODY" >> "$D/calls"; [ -z "${ANSWER:-}" ] || { echo "$ANSWER"; return 3; }; }
LC_FILE="$D/host_proc"; LC_URL=http://panel; LC_TOKEN=t; LC_BEAT_S=0.3
both(){ lc_emit_file "$1" "${2:-}"; lc_emit_post "$1" "${2:-}"; }
exec 9>"$D/lock"; flock -n 9
'''
def run(body, **env):
    """Runs `body` after a lifecycle set-up; returns (dir, calls after it ended [(t, route, state)], when it ended, rc)."""
    d = tempfile.mkdtemp(dir=TMP); open(os.path.join(d, "calls"), "w").close()
    p = subprocess.run(["bash", "-c", RUN + body, "_", F["lib"], d], env={**os.environ, **env}, stdin=subprocess.DEVNULL,
                       stdout=open(os.path.join(d, "out"), "w"), stderr=subprocess.STDOUT, timeout=60)
    return d, time.time(), p.returncode
def calls(d):
    out = []
    for ln in open(os.path.join(d, "calls")):
        t, route, b = ln.split(" ", 2)
        out.append((float(t), route, json.loads(b)["state"]))
    return out
def lock_free(d):
    return subprocess.run(["flock", "-n", os.path.join(d, "lock"), "true"]).returncode == 0

try:
    section("[1] loop — while it runs, and never after")
    d, t_end, rc = run('lc_init update both; echo "$LC_BEAT" > "$D/pid"; ls -l "/proc/$LC_BEAT/fd" > "$D/fds"; sleep 1.7; exit 0')
    c = calls(d); beats = [x for x in c if x[1] == "proc-beat"]
    check("a run tells the panel it is still going, more than once", len(beats) >= 3 and all(x[2] == "updating" for x in beats), c)
    check("…on proc-beat only: proc-status goes out twice, the start and the end",
          [x[2] for x in c if x[1] == "proc-status"] == ["updating", "updated"], c)
    check("the end is the last word: the file says it, and no call follows it", rc == 0 and c[-1][1:] == ("proc-status", "updated")
          and open(os.path.join(d, "host_proc")).read() == "updated", (rc, c[-1:]))
    time.sleep(0.8)
    check("…nor later", len(calls(d)) == len(c), calls(d)[len(c):])
    fds = [l for l in open(os.path.join(d, "fds")) if "->" in l]
    check("the loop holds nothing of the script's (0–2 on /dev/null, no lock, no tee)",
          len(fds) >= 3 and all("/dev/null" in l or re.search(r" 255 ->", l) for l in fds), fds)
    d, _t, rc = run('LC_BEAT_S=0.1; LC_BEAT_MAX=3; lc_init update both; sleep 1.5; exit 0')
    check("LC_BEAT_MAX ends it: a run that hangs is not quiet for ever", len([x for x in calls(d) if x[1] == "proc-beat"]) == 3, calls(d))
    d, _t, rc = run('lc_init update both; sleep 0.8; exit 4')
    c = calls(d); check("a failed run's end stands", rc == 4 and c[-1][2] == "update-failed" and open(os.path.join(d, "host_proc")).read().startswith("update-failed"), c)
    d, _t, rc = run('lc_init update both; sleep 0.8; kill -INT $$; sleep 3')
    c = calls(d); check("an interrupted one's too", c[-1][2] == "update-aborted", c)
    for label, body in (("handed on (lc_handoff; exec)", 'lc_init convert-docker both; sleep 0.5; lc_handoff; date +%s.%N > "$D/stop"; exec sleep 1.5'),
                        ("killed with -9", 'lc_init update both; sleep 0.5; date +%s.%N > "$D/stop"; kill -9 $$')):
        d, _t, rc = run(body)
        free = lock_free(d) if "killed" in label else True
        time.sleep(1.2)
        stop = float(open(os.path.join(d, "stop")).read()); late = [x for x in calls(d) if x[0] > stop + 0.05]
        check("%s: nothing is said after it" % label, not late, late)
        if "killed" in label:
            check("…and update.sh's lock is free at once", free)
    # a call on its way when the end comes: the end waits for it (a slow panel, 1 s a call)
    d, _t, rc = run('panel_req(){ sleep 0.6; echo "$(date +%s.%N) ${2##*/} $SWG_BODY" >> "$D/calls"; }; LC_BEAT_S=0.2; lc_init update both; sleep 0.5; exit 0')
    time.sleep(1.0)
    check("a call on its way is waited for: the end is still the last word", calls(d)[-1][1:] == ("proc-status", "updated"), calls(d))

    section("[2] targets — which file, which panel")
    old = time.time() - 3600
    d, _t, rc = run('printf updating > "$D/alt"; printf updated > "$D/other"; touch -d @%d "$D/alt" "$D/other"\n'
                    'LC_FILE_ALT="$D/alt"; lc_init update both; touch -d @%d "$D/host_proc"; sleep 0.7; stat -c %%Y "$D/host_proc" > "$D/m"; exit 0' % (old, old))
    check("host_proc's time moves while it says the same state", time.time() - int(open(os.path.join(d, "m")).read()) < 60)
    check("…and the other delivery's copy of it (convert.sh)", time.time() - os.path.getmtime(os.path.join(d, "alt")) < 60)
    d, _t, rc = run('lc_init update both; printf update-failed > "$D/host_proc"; touch -d @%d "$D/host_proc"; LC_EMIT=true; sleep 0.8; exit 0' % old)
    check("a file that says something else is left alone", abs(os.path.getmtime(os.path.join(d, "host_proc")) - int(old)) < 2)
    d, _t, rc = run('lc_init update both; rm -f "$D/host_proc"; LC_EMIT=true; sleep 0.8; exit 0')
    check("…and one that is gone is not made again", not os.path.exists(os.path.join(d, "host_proc")))
    d, _t, rc = run('lc_init update lc_emit_file; sleep 0.8; exit 0')
    check("a run that reports by file only posts nothing", calls(d) == [], calls(d))
    d, _t, rc = run('lc_init update lc_emit_post; sleep 0.8; exit 0', ANSWER="HTTP 401")
    check("a node key the panel refuses: no loop", not [x for x in calls(d) if x[1] == "proc-beat"], calls(d))

    # ── panel ────────────────────────────────────────────────────────────────────────────────────────────────────
    sys.path.insert(0, HERE)
    from _panel_up import start_panel
    KEY1, KEY2 = "A" * 43 + "=", "B" * 43 + "="
    class Panel:
        def __init__(self, src, name, host_proc=None, age=0):
            self.d = os.path.join(TMP, name); st = os.path.join(self.d, "state"); os.makedirs(st, exist_ok=True)
            os.makedirs(os.path.join(self.d, "stats"), exist_ok=True)
            self.nodes_path = os.path.join(st, "nodes.json"); self.hp = os.path.join(st, "host_proc")
            if not os.path.exists(self.nodes_path):
                json.dump({"n1": {"id": "n1", "name": "n1", "links": {}, "ifaces": {}, "endpoint_host": "203.0.113.1"}}, open(self.nodes_path, "w"))
                open(os.path.join(st, "users.json"), "w").write("{}\n")
            if host_proc is not None:
                open(self.hp, "w").write(host_proc); os.utime(self.hp, (time.time() - age,) * 2)
            fleet = os.path.join(self.d, "fleet.json")
            json.dump({"nodes_path": self.nodes_path, "roster_path": os.path.join(st, "users.json"), "stats_dir": os.path.join(self.d, "stats")}, open(fleet, "w"))
            self.proc, self.port = start_panel(src, {**os.environ, "SWG_PANEL_FLEET": fleet, "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1",
                "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "", "SWG_PANEL_STATE_TTL": "0"}, os.path.join(self.d, "panel.log"))
            self.tok = ""
        def req(self, path, data=None, token=None):
            r = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path), data=json.dumps(data).encode() if data is not None else None,
                                       headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
            try:
                with urllib.request.urlopen(r, timeout=30) as resp:
                    raw, code = resp.read(), resp.status
            except urllib.error.HTTPError as e:
                raw, code = e.read(), e.code
            try: return code, json.loads(raw or b"{}")
            except Exception: return code, {}
        def enroll(self): self.tok = self.req("/api/nodes/rotate", {"id": "n1"})[1]["data"]["token"]
        def report(self, state, **kw): return self.req("/api/node/proc-status", {"state": state, **kw}, self.tok)
        def beat(self, state, tok=None): return self.req("/api/node/proc-beat", {"state": state}, tok or self.tok)
        def sync(self, ver="t", kind="baremetal", key=KEY1):
            s = {"hostname": "n1", "generated_at": int(time.time()), "noded_version": ver, "kind": kind,
                 "interfaces": {"awg0": {"meta": {"public_key": key, "listen_port": 51820, "subnet": "10.8.0.0/24"}, "peers": []}}}
            code, r = self.req("/api/node/sync", {"snapshot": s}, self.tok); assert code == 200, (code, r); return r
        def rec(self): return json.load(open(self.nodes_path))["n1"]
        def put(self, **kw):
            n = json.load(open(self.nodes_path))
            for k, v in kw.items():
                if v is None: n["n1"].pop(k, None)
                else: n["n1"][k] = v
            json.dump(n, open(self.nodes_path + ".t", "w")); os.replace(self.nodes_path + ".t", self.nodes_path)
        def view(self): return next(n for n in self.req("/api/state")[1]["data"]["nodes"] if n["id"] == "n1")
        def host(self): return self.req("/api/state")[1]["data"]["host_proc"]
        def stop(self):
            self.proc.terminate()
            with contextlib.suppress(Exception): self.proc.wait(timeout=10)
    ago = lambda s: int(time.time()) - s

    p = Panel(F["panel"], "p14"); p.enroll()
    try:
        ver = p.req("/api/state")[1]["data"].get("panel_version") or open(os.path.join(ROOT, "VERSION")).read().strip()
        section("[3] beat — the time of the state the panel has, nothing else")
        p.sync(); p.report("updating"); p.put(proc_status={"state": "updating", "at": ago(200)})
        before = p.rec(); code, r = p.beat("updating"); after = p.rec()
        check("the same state: its time moves", code == 200 and time.time() - after["proc_status"]["at"] < 10, (code, r, after.get("proc_status")))
        check("…and nothing else in the record", {**before, "proc_status": 0} == {**after, "proc_status": 0}
              and after["proc_status"]["state"] == "updating", after)
        for label, st, ps in (("another state", "reinstalling", {"state": "updating", "at": ago(200)}), ("an end", "updated", {"state": "updating", "at": ago(200)}),
                              ("after the end", "updating", {"state": "updated", "at": ago(5)}), ("after a failure", "updating", {"state": "update-failed", "at": ago(5), "err": "x"}),
                              ("no work at all", "updating", None), ("no state", "", {"state": "updating", "at": ago(200)})):
            p.put(proc_status=ps); raw = open(p.nodes_path, "rb").read(); code, r = p.beat(st)
            check("%s: the store does not change" % label, code == 200 and open(p.nodes_path, "rb").read() == raw, (code, r))
        raw = open(p.nodes_path, "rb").read(); code, r = p.beat("updating", "swgn_wrong")
        check("a key that is no node's: 401, nothing stored", code == 401 and open(p.nodes_path, "rb").read() == raw, (code, r))
        at = ago(100); p.put(proc_status=None, update={"to": "9", "from": "t", "at": at}); p.beat("updating"); n = p.rec()
        check("a request nobody reported on is 'updating' from there on, and keeps its own at",
              (n.get("proc_status") or {}).get("state") == "updating" and n["update"]["at"] == at, n)
        got = []
        for what, st in (p.report, "updating"), (p.beat, "updating"), (p.report, "updated"): what(st); got.append(p.rec()["proc_status"].get("since"))
        check("one piece of work keeps its beginning, through every report to its end", got == [at] * 3, (got, at))
        p.put(proc_status={"state": "updated", "at": ago(900), "since": ago(1000)}, update=None); p.report("reinstalling"); n = p.rec()["proc_status"]
        check("the next piece of work has its own", n["state"] == "reinstalling" and time.time() - n["since"] < 10, n)

        # ⛔ THE WORST THIS COULD DO: swg-noded runs an Update request whose `at` it has not run yet, in every version, so a
        # request that changed under a sign of life would be a second update on top of the first. What the node is SENT is compared.
        p.put(proc_status=None, update={"to": "9", "from": "t", "at": ago(100)}); asked = [p.sync().get("update")]
        for _i in range(3):
            p.beat("updating"); asked.append(p.sync().get("update"))
        check("the request the node is sent is the same, byte for byte, after every sign of life: never a second update",
              asked[0] and all(json.dumps(a) == json.dumps(asked[0]) for a in asked), asked)

        section("[4] clocks — 12 minutes of work")
        p.put(proc_status={"state": "updating", "at": ago(200)}, update={"to": "9", "from": "t", "at": ago(720)}); p.beat("updating")
        p.sync(); v = p.view()
        check("with a sign of life it is still running: the tag, the button, the request", v.get("proc_status") == "updating" and v.get("updating") is True
              and p.rec().get("update"), (v.get("proc_status"), v.get("updating"), p.rec().get("update")))
        p.put(proc_status={"state": "updating", "at": ago(320)}, update={"to": "9", "from": "t", "at": ago(720)}); p.sync(); v = p.view()
        check("without one for 5 minutes it has failed, and the button works again", v.get("proc_status") == "update-failed" and not v.get("updating"), (v.get("proc_status"), v.get("updating")))
        p.put(update=None)
        for label, ps, kw, want in (
                ("updating, the node already on the panel's version, heard 60 s ago: no guess", ("updating", 60), {"ver": ver}, "updating"),
                ("…silent for 4 minutes: updated", ("updating", 250), {"ver": ver}, "updated"),
                ("…silent, but on another version: no guess", ("updating", 250), {}, "updating"),
                ("converting to Docker, reporting as Docker, heard 60 s ago: no guess", ("converting-docker", 60), {"kind": "docker"}, "converting-docker"),
                ("…silent for 4 minutes: converted", ("converting-docker", 250), {"kind": "docker"}, "converted-docker"),
                ("a failure the script reported stays, whatever the node runs", ("update-failed", 60), {"ver": ver}, "update-failed")):
            p.put(proc_status={"state": ps[0], "at": ago(ps[1])}); p.sync(**kw)
            got = p.rec().get("proc_status") or {}
            check(label, got.get("state") == want and bool(got.get("guess")) == (want in ("updated", "converted-docker", "converted-bare")), got)   # a guess is marked as one
        p.put(proc_status=None, update={"to": ver, "from": ver, "at": ago(320)}); p.sync(ver=ver); n = p.rec()
        check("a request that timed out on a node already current is not a failure", n["proc_status"]["state"] == "updated" and n["proc_status"].get("guess") and "update" not in n, n.get("proc_status"))
        p.put(proc_status=None, update={"to": "9", "from": "t", "at": ago(320)}); p.sync(); n = p.rec().get("proc_status") or {}
        check("a request that timed out on an older node: failed, the panel's own guess", n.get("state") == "update-failed" and n.get("guess") and n.get("err"), n)
        p.sync(ver=ver); n = p.rec().get("proc_status") or {}
        check("…the node then reports the panel's version: the guess is taken back, its text too", n.get("state") == "updated" and "err" not in n, n)
    finally:
        p.stop()

    section("[5] start — the panel restarts in the middle of its own update")
    for label, hp, age, want in (("60 s after the last sign", "updating\n", 60, "updating"), ("a re-install too", "reinstalling", 60, "reinstalling"),
                                 ("a run that died an hour ago", "updating", 3600, None), ("an end already shown", "updated", 60, None)):
        q = Panel(F["panel"], "s%d-%s" % (age, hp.strip()), hp, age)
        try: check("%s: %s" % (label, want or "dropped"), q.host() == want and os.path.exists(q.hp) == bool(want), (q.host(), os.path.exists(q.hp)))
        finally: q.stop()

    section("[6] 1.8.13 — the released panel is told the same, and keeps today's behaviour")
    old_src = os.path.join(TMP, "old"); os.makedirs(old_src)
    for f in ("swg-panel-server", "VERSION"):
        with open(os.path.join(old_src, f), "wb") as o:
            o.write(subprocess.run(["git", "-C", ROOT, "show", REL + ":" + f], capture_output=True, check=True).stdout)
    q = Panel(os.path.join(old_src, "swg-panel-server"), "p13"); q.enroll()
    try:
        q.sync(); q.report("reinstalling"); q.sync()
        tell = (lambda: q.report("reinstalling")) if MODE == "asreport13" else (lambda: q.beat("reinstalling"))
        check("the key is blessed after the start report", q.rec()["ifaces"]["awg0"].get("public_key") == KEY1, q.rec()["ifaces"])
        raw = open(q.nodes_path, "rb").read(); code, r = tell()
        check("a sign of life changes no byte of its store", code in (401, 404) and open(q.nodes_path, "rb").read() == raw, (code, r))
        q.sync(key=KEY2); tell(); q.sync(key=KEY2); ov = q.rec()["ifaces"]["awg0"]
        check("the server's key changed in between: the panel still says so", ov.get("public_key") == KEY1 and (ov.get("_drift") or {}).get("public_key"), ov)
    finally:
        q.stop()

    section("[7] nix — a declarative rebuild's sign of life")
    ld = importlib.machinery.SourceFileLoader("noded_beat", F["noded"]); N = importlib.util.module_from_spec(importlib.util.spec_from_loader("noded_beat", ld))
    with contextlib.suppress(SystemExit): ld.exec_module(N)
    sent = []; N.post_json = lambda url, tok, obj, panel, **k: (sent.append((url, obj)), (200, {}))[1]
    N.UPDATE_BEAT_FILE = os.path.join(TMP, ".update-beat"); N.UPDATE_RESULT_FILE = os.path.join(TMP, ".update-result")
    pn = {"url": "https://p/", "token": "t"}; N.report_update_beat(pn)
    check("no file: nothing is said", sent == [], sent)
    open(N.UPDATE_BEAT_FILE, "w").close(); open(N.UPDATE_RESULT_FILE, "w").write("updated\n"); N.report_update_beat(pn); N.report_update_beat(pn)
    check("the file is one call, and gone", sent == [("https://p/api/node/proc-beat", {"state": "updating"})] and not os.path.exists(N.UPDATE_BEAT_FILE), sent)
    check("the verdict is left to its own reader", open(N.UPDATE_RESULT_FILE).read() == "updated\n")
finally:
    shutil.rmtree(TMP, ignore_errors=True)

if MODE:
    hit = [n for s, n in FAILS if s.startswith(PLANTS[MODE][0])]
    print("\nperturb %s: %s" % (MODE, ("caught by %s: %s" % (PLANTS[MODE][0], hit[0])) if hit else "NOT caught by " + PLANTS[MODE][0]))
    sys.exit(0 if hit else 1)
print("\n%s" % ("ALL PASS" if not FAILS else "%d FAIL(S)" % len(FAILS)))
sys.exit(1 if FAILS else 0)
