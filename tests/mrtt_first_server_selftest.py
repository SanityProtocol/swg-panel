#!/usr/bin/env python3
"""Self-test — a panel's first MRTT server starts on upstream's newest (1.8.14 card 26, docs/CARD26-MRTT-NEWEST-1814.md).

Over HTTP on throwaway panels, with a scripted `curl` first in their PATH: it answers for releases/latest as told and writes down every question.

  [1] first     the version is stored and named to the node with the server's first reply; the second server asks nothing, though a newer one is out
  [2] silent    no answer from GitHub: the server is saved and MRTT_BASE named; the next server asks nothing and nothing moves
  [3] has one   a panel whose record holds an MRTT server: a new one asks nothing, the version stays
  [4] csqtt     a csqtt server asks nothing; switched to MRTT it is the panel's first one
  [6] no server a release without the server's archive (its author adds it later): MRTT_BASE is named
  [5] lock      while the question waits, a node's sync is answered; the question names a limit of MRTT_FIRST_WAIT_S

Run: python3 tests/mrtt_first_server_selftest.py      (0 = pass)     --perturb <name>   plant one defect → its section must go RED; --perturb all"""
import json, os, re, shutil, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); SRV = os.path.join(ROOT, "swg-panel-server")
sys.path.insert(0, HERE)
from _panel_up import start_panel  # noqa: E402

PLANTS = {
    "base": ("[1]", "    if to and not _restore_going():               # a restore", "    if False:               # a restore"),
    "every": ("[1]", '        if any(isinstance(i, dict) and i.get("line") == "mrtt" for i in ((n or {}).get("csqtt") or {}).values()):\n            return\n    t0 =',
              "        pass\n    t0 ="),
    "silent": ("[2]", "    if to and not _restore_going():               # a restore", '    if not to:\n        raise RuntimeError("GitHub did not answer")\n    if to:               # a restore'),
    "anyfork": ("[4]", '    if _csqtt_fork_line(str(body.get("fork") or "").strip()) != "mrtt":\n        return\n    for n', "    for n"),
    "locked": ("[5]", '                if path == "/api/csqtt/set":\n                    _mrtt_first(self.deps, bodyobj)\n                with _api_lock:                   # mutations are read-modify-write; serialize them\n',
               '                with _api_lock:                   # mutations are read-modify-write; serialize them\n                    if path == "/api/csqtt/set":\n                        _mrtt_first(self.deps, bodyobj)\n'),
    "noserver": ("[6]", "    if to and not _mrtt_has_server(", "    if False and not _mrtt_has_server("),
    "limit": ("[5]", "    to = _mrtt_latest(MRTT_FIRST_WAIT_S)", "    to = _mrtt_latest()"),
}
if "--perturb" in sys.argv:
    MODE = sys.argv[sys.argv.index("--perturb") + 1]
    names = list(PLANTS) if MODE == "all" else [MODE]
    missed = 0
    for n in names:
        sec, a, b = PLANTS[n]
        src = open(SRV, encoding="utf-8").read()
        if src.count(a) != 1:
            print("PLANT %s: anchor matched %d times" % (n, src.count(a))); missed += 1; continue
        d = tempfile.mkdtemp(prefix="mrttf-plant-"); p = os.path.join(d, "swg-panel-server")
        open(p, "w", encoding="utf-8").write(src.replace(a, b)); os.chmod(p, 0o755)
        r = subprocess.run([sys.executable, os.path.abspath(__file__)], env={**os.environ, "MRTTF_SERVER": p}, capture_output=True, text=True)
        shutil.rmtree(d, ignore_errors=True)
        red = r.returncode != 0 and re.search(r"^  FAIL " + re.escape(sec) + r".*$", r.stdout, re.M)
        print("PLANT %s: %s" % (n, "RED as expected — " + red.group(0).strip()[:150] if red else "GREEN — NOT CAUGHT\n" + r.stdout[-1500:] + r.stderr[-500:])); missed += not red
    sys.exit(1 if missed else 0)
SRV = os.environ.get("MRTTF_SERVER") or SRV

BASE = re.search(r'^MRTT_BASE = "(.+?)"', open(SRV, encoding="utf-8").read(), re.M).group(1)
WAIT = int((re.search(r"^MRTT_FIRST_WAIT_S = (\d+)", open(SRV, encoding="utf-8").read(), re.M) or [0, "0"])[1])
fails = 0


def check(name, ok, info=""):
    global fails
    fails += not ok
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else "  — %s" % (info,)), flush=True)


class Panel:
    """A throwaway panel with one node, "n", that runs MRTT; `has`: its record holds an MRTT server already."""
    def __init__(self, latest, has=False, sleep=0):
        self.d = tempfile.mkdtemp(prefix="mrttf-"); s = os.path.join(self.d, "state"); os.makedirs(s); os.makedirs(self.d + "/stats"); os.makedirs(self.d + "/bin")
        self.asked, self.ver = os.path.join(self.d, "asked"), os.path.join(s, "mrtt-version.json")
        open(self.asked, "w").close(); self.answer(latest, sleep)
        with open(self.d + "/bin/curl", "w") as f:            # every other address: no answer (a panel must not reach the internet here)
            f.write('#!/bin/sh\n. %s/say\ncase "$*" in */ttrroyy/MRTT/releases/latest) echo "$*" >> %s/asked; sleep "$S"; [ -n "$V" ] || exit 28\n'
                    '  printf "https://github.com/ttrroyy/MRTT/releases/tag/%%s" "$V";;\n */ttrroyy/MRTT/releases/download/"$V"/mrtt_server-"$V".tar.gz.sha256) [ -z "$N" ] || exit 22;; *) exit 7;; esac\n' % (self.d, self.d))
        os.chmod(self.d + "/bin/curl", 0o755)
        node = {"id": "n", "name": "n", "links": {}, "ifaces": {}}
        if has:
            node["csqtt"] = {"m0": {"iface": "m0", "listen": "0.0.0.0:46300", "tun_addr": "10.66.90.1/24", "fork": "mrtt", "line": "mrtt", "password": "p" * 20}}
        json.dump({"n": node}, open(s + "/nodes.json", "w")); open(s + "/users.json", "w").write("{}\n")
        json.dump({"nodes_path": s + "/nodes.json", "roster_path": s + "/users.json", "stats_dir": self.d + "/stats",
                   "panel_settings_path": s + "/panel-settings.json"}, open(self.d + "/fleet.json", "w"))
        self.proc, self.port = start_panel(SRV, {**os.environ, "PATH": self.d + "/bin:" + os.environ["PATH"], "SWG_PANEL_FLEET": self.d + "/fleet.json", "SWG_PANEL_WEB": ROOT,
                                                 "SWG_PANEL_HOST": "127.0.0.1", "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "", "SWG_NO_REEXEC": "1",
                                                 "SWG_PANEL_STATE_TTL": "0"}, self.d + "/panel.log")
        self.tok = self.req("/api/nodes/rotate", {"id": "n"})[1]["data"]["token"]; self.sync()

    def answer(self, latest, sleep=0, bare=""):
        open(os.path.join(self.d, "say"), "w").write("V=%s\nS=%s\nN=%s\n" % (latest, sleep, bare))

    def req(self, path, data, token=None):
        r = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path), data=json.dumps(data).encode(),
                                   headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
        try:
            with urllib.request.urlopen(r, timeout=60) as x:
                return x.status, json.loads(x.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def sync(self):
        """A node's sync, its report empty of servers → {iface: the version the reply names}."""
        code, r = self.req("/api/node/sync", {"snapshot": {"hostname": "n", "generated_at": int(time.time()), "noded_version": "t", "interfaces": {}, "arch": "amd64",
                                                           "csqtt_lines": ["2.1", "2.5", "mrtt"], "csqtt_switches": 1, "node_ips": ["203.0.113.7"], "csqtt": []}}, self.tok)
        assert code == 200, (code, r)
        return {i: v.get("ver") for i, v in (r.get("csqtt") or {}).items()}

    def make(self, iface, k, fork="mrtt"):
        return self.req("/api/csqtt/set", {"node": "n", "iface": iface, "listen": "0.0.0.0:%d" % (46200 + k), "tun_addr": "10.66.%d.1/24" % (80 + k), "max_passwords": 100,
                                           "stopped": False, "fork": fork, **({"line": "2.5"} if fork == "csqtt" else {})})

    def questions(self):
        return open(self.asked).read().splitlines()

    def stored(self):
        return json.load(open(self.ver))["version"] if os.path.exists(self.ver) else ""

    def end(self):
        self.proc.terminate(); self.proc.wait(15); shutil.rmtree(self.d, ignore_errors=True)


def run(panel, body):
    p = Panel(*panel[0], **panel[1])
    try:
        body(p)
    finally:
        p.end()


def one(p):
    n0 = len(p.questions()); code, r = p.make("m1", 1); named = p.sync()
    check("[1] the first MRTT server: upstream's newest is stored, and named to the node", code == 200 and p.stored() == "mrtt-2.97" and named == {"m1": "mrtt-2.97"}, (code, r, p.stored(), named))
    check("[1] …asked for once", n0 == 0 and len(p.questions()) == 1, p.questions())
    p.answer("v2.98"); code, r = p.make("m2", 2); named = p.sync()
    check("[1] the second asks nothing and runs the same, though a newer one is out", code == 200 and len(p.questions()) == 1 and named == {"m1": "mrtt-2.97", "m2": "mrtt-2.97"},
          (code, r, p.questions(), named))


def two(p):
    code, r = p.make("m1", 1); named = p.sync()
    check("[2] no answer from GitHub: the server is saved, and MRTT_BASE is what the node is named", code == 200 and named == {"m1": BASE} and not p.stored(), (code, r, named, p.stored()))
    p.answer("v2.97"); code, r = p.make("m2", 2); named = p.sync()
    check("[2] …and the next server asks nothing: the panel has one, nothing moves", code == 200 and len(p.questions()) == 1 and named == {"m1": BASE, "m2": BASE}, (code, r, p.questions(), named))


def three(p):
    code, r = p.make("m1", 1); named = p.sync()
    check("[3] a panel that has an MRTT server: a new one asks nothing, the version stays", code == 200 and not p.questions() and named == {"m0": BASE, "m1": BASE}, (code, r, p.questions(), named))


def four(p):
    code, r = p.make("c1", 1, "csqtt")
    check("[4] a csqtt server asks nothing", code == 200 and not p.questions() and not p.stored(), (code, r, p.questions()))
    code, r = p.make("c1", 1); named = p.sync()
    check("[4] …switched to MRTT it is the panel's first", code == 200 and len(p.questions()) == 1 and named == {"c1": "mrtt-2.97"}, (code, r, p.questions(), named))


def five(p):
    got = []; t = threading.Thread(target=lambda: got.append(p.make("m1", 1))); t.start()
    end = time.time() + 20
    while not p.questions() and time.time() < end:
        time.sleep(0.05)
    t0 = time.time(); p.sync(); took, still = time.time() - t0, t.is_alive()
    t.join(60)
    check("[5] while GitHub is asked, a node's sync is answered", still and took < 3 and got and got[0][0] == 200, (still, round(took, 1), got))
    check("[5] the question's own limit is MRTT_FIRST_WAIT_S", 0 < WAIT <= 10 and len(p.questions()) == 1 and "--max-time %d " % WAIT in p.questions()[0], (WAIT, p.questions()))


def six(p):
    p.answer("v2.97", bare="1"); code, r = p.make("m1", 1); named = p.sync()
    check("[6] the newest release holds no server yet: MRTT_BASE is named, and nothing is stored", code == 200 and named == {"m1": BASE} and not p.stored(), (code, r, named, p.stored()))


run((("v2.97",), {}), one)
run((("",), {}), two)
run((("v2.97",), {"has": True}), three)
run((("v2.97",), {}), four)
run((("v2.97",), {"sleep": 5}), five)
run((("v2.97",), {}), six)
print("\nALL PASS" if not fails else "\nFAILED %d" % fails)
sys.exit(1 if fails else 0)
