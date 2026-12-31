#!/usr/bin/env python3
"""Self-test — a slow program download no longer holds up a node (1.8.14 card 17, docs/NODE-DOWNLOADS-1814-DESIGN.md).

A server's program used to be downloaded INSIDE the sync pass: on a slow line the node read offline, and a block or a new device
waited for its end. Now it comes down beside the pass (swg-noded _dl_get) and is taken on a later one.

REAL: swg-noded's reconcilers, its mirror fetch (_panel_get) and curl with its own flags, against a loopback server that is the
panel's mirror and GitHub at once; it can hold a transfer half-way (a slow line), cut it there, and serve the rest (Range). A
server's "program" is a shell script that really runs. Stubbed: the tunnel (lo), docker for a proxy, 3 s between curl's tries.

  [1] update    csqtt: the pass returns at once, the old program runs on (same process, whole file), a user added meanwhile is
                written, a Stop is obeyed; two servers of one line share ONE download; the swap comes when the file is in
  [2] cut       a transfer cut half-way goes on where it stopped, in this walk and the next, after a mirror that failed too, after
                503s and connections closed with no answer (neither for ever) and after any time without a network; a failed one says why, the server runs on and its users are written; what another address or an earlier
                noded left is never gone on from
  [3] change    another version asked for in the middle: the first is never installed, the second is
  [4] deleted   the server removed in the middle: gone, nothing is installed for it
  [5] new       a new server says «downloading», starts by itself, and a Stop from while it waited is obeyed
  [6] WDTT      the same for an update, a switch, a new server and a failed download (its record is kept); one recreated after a wipe is no
                longer held while it waits, only then; servers that share a failed download all say why, one that runs and has a reason of
                its own keeps that beside it, a new one's earlier reason is over when its program comes; only a server that asked for
                its program is named, whichever fork it asks for: never one that was refused, removed or switched back
  [7] take-over the foreign server is stopped only when the program that replaces it is here; a WDTT one is not looked at, nor its data
                copied, before that
  [8] proxy     a new call proxy's request stays open while its program comes, then installs without the network
  [9] mirror    the panel's file goes to the disk as it comes; one cut short is not used

Run: python3 tests/node_downloads_selftest.py   (0 = pass; SWG_NODED=<file> runs another swg-noded)
     --plant NAME    the defect it names, planted → RED  (names: see PLANTS)
"""
import contextlib, hashlib, importlib.machinery, importlib.util, json, os, shutil, socket, subprocess, sys, tempfile, threading, time
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NODED = os.environ.get("SWG_NODED") or os.path.join(ROOT, "swg-noded")
for k in [k for k in os.environ if k.lower().endswith("_proxy")]:
    os.environ.pop(k)                             # a desktop's proxy would stand between curl and 127.0.0.1
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else ""
PLANTS = {
    "inpass":   ('        job["thread"].start()\n    except Exception as e:', '        job["thread"].run()\n    except Exception as e:'),
    "early":    ('                    if err and not _dl_busy(err):\n                        _CSQTT_FETCH_LATER[(_cur, _run_ver)]',
                 '                    if err:\n                        have[iface] = inst; continue\n                    if False:\n                        _CSQTT_FETCH_LATER[(_cur, _run_ver)]'),
    "nofetch":  ('        snap["fetch"] = _fetch  ', '        pass  '),
    "nocont":   ('*more, "-C", "-", url, "-o", tmp]', '*more, url, "-o", tmp]'),
    "onepart":  ('    return tmp + (str(n) if n else "")\n', "    return tmp\n"),
    "busygone": (' and code[:1] == "4" and code != "429")', ")"),
    "refusedkept": (' or (r.returncode == 22 and code[:1] == "4" and code != "429"):', ":"),
    "stuck":    (" or part[1] >= 3:", ":"),
    "soongone": (" or part[1] >= 3:", " or part[1] >= 1:"),
    "netcounts": ('    elif (r.returncode == 22 and code[:1] == "5") or (r.returncode in (52, 56, 92) and code[:1] in ("0", "3")):', "    elif True:"),
    "closedkept": (' or (r.returncode in (52, 56, 92) and code[:1] in ("0", "3")):', ":"),
    "wolderr":  ('            _wdtt_drop_old_error(iface, inst, {_wfork, _cur}, res["errors"])\n', ""),
    "wolderryoung": ("            and _csqtt_up_s(_wdtt_main_pid(iface)) >= 5):", "            and _wdtt_main_pid(iface)):"),
    "wolderrfork": (' and not inst.get("fork_failed") and not any(e.startswith(iface', ' and not any(e.startswith(iface'),
    "wolderrwait": (" and time.monotonic() < t and not _dl_why(_wdtt_bin_shared(k[0][5:]), k)\n", " and False\n"),
    "closedthere": ('code[:1] in ("0", "3")):', 'code == "000"):'),
    "nogain":   ("    if size() > was:\n        part[1] = 0\n", "    if False:\n        part[1] = 0\n"),
    "no33":     ("if r.returncode in (33, 36) or (", "if r.returncode in (36,) or ("),
    "no36":     ("if r.returncode in (33, 36) or (", "if r.returncode in (33,) or ("),
    "leftparts": ("        _dl_drop(tmp, n, len(urls))\n", ""),
    "held":     ('        if inst.get("await_restore") and iface not in waits:', '        if inst.get("await_restore"):'),
    "heldnot":  ('                        have[iface] = dict(have[iface], restart=inst.get("restart"))   # not prev',
                 '                        have[iface] = dict(have[iface], restart=inst.get("restart")); have[iface].pop("await_restore", None)   # not prev'),
    "wrefuse":  ("        if isinstance(_e, DlWait):\n            return _e                                  # no refusal", "        if _dl_busy(_e):\n            return _e                                  # no refusal"),
    "wtakenow": ("        _e = _wdtt_have_bin(inst, new=True)\n        if isinstance(_e, DlWait):", "        _e = _wdtt_fetch_bin(_fk, inst, _bs)\n        if isinstance(_e, DlWait):"),
    "wtakerec": ("                if aerr and not inst.get(\"_seeded\"):", "                if aerr: have[iface] = inst\n                if aerr and not inst.get(\"_seeded\"):"),
    "wclear":   ("    for iface, req in want.items():\n        _DL_ASKED.clear()\n        try:\n            inst = dict(req or {}); inst[\"iface\"] = iface\n",
                 "    for iface, req in want.items():\n        try:\n            inst = dict(req or {}); inst[\"iface\"] = iface\n"),
    "cclear":   ("        _DL_ASKED.clear()\n        try:\n            if not _CSQTT_NAME_RE", "        try:\n            if not _CSQTT_NAME_RE"),
    "waitnote": ("    _DL_ASKED.add((slot, key))\n    return True\n", "    return True\n"),
    "asknote":  ("    _DL_ASKED.add((slot, key))\n    job, bg", "    job, bg"),
    "wturn":    ('                    _DL_ASKED.add((_wdtt_bin_shared(_wfork), ("wdtt:" + _wfork, _want_ver)))   # one', "                    pass   # one"),
    "cturn":    ("                    _DL_ASKED.add((_csqtt_bin_shared(_line), (_line, _want_ver)))", "                    pass"),
    "wgone":    ('    _FETCH_WATCH["wdtt"] = {}\n', ""),
    "cgone":    ('    _FETCH_WATCH["csqtt"] = {}\n', ""),
    "winst":    ("_srv_err(res, iface, err, start=True); continue\n                if _cutf:", "_srv_err(res, iface, err); continue\n                if _cutf:"),
    "wtake":    ("_srv_err(res, iface, aerr, start=True)", "_srv_err(res, iface, aerr)"),
    "cinst":    ("_srv_err(res, iface, err, start=True); have[iface]", "_srv_err(res, iface, err); have[iface]"),
    "ctake":    ("_srv_err(res, iface, _e, start=True)", "_srv_err(res, iface, _e)"),
    "runstart": ("    elif start and _dl_busy(err):\n", "    elif _dl_busy(err):\n"),
    "waitdrops": ("    elif start and _dl_busy(err):\n", "    elif start:\n"),
    "ownhides": ("                if bad[1] and bad[0] == key and bad[1] not in", "                if name not in NODE_ERRORS and bad[1] and bad[0] == key and bad[1] not in"),
    "dlerr":    ("    if not isinstance(err, DlWait):\n        res[", "    if True:\n        res["),
    "ownlost":  ("    if not isinstance(err, DlWait):\n        res[", "    if False:\n        res["),
    "plainwhy": ("    return why if why == MRTT_GONE else DlWait(why or", "    return str(why or"),
    "prepfirst": ("    if stop and not os.path.exists(_bs):  ", "    wdtt_foreign_probe(iface)\n    if stop and not os.path.exists(_bs):  "),
    "oneshot":  ("    for n in range(4):\n", "    for n in range(1):\n"),
    "anypart":  ("    if not part or part[0] != url or part[1] >= 3:", "    if part and part[1] >= 3:"),
    "anyver":   ('    if t is not None and job["key"] == key:\n', "    if t is not None:\n"),
    "nowhy":    ("                if bad[1] and bad[0] == key and bad[1] not in", "                if False and bad[1] not in"),
    "keepfail": ("bad[1] not in (MRTT_GONE, TURN_KEEPS):", "bad[1] != MRTT_GONE:"),
    "whygap":   ("                if bad[1] and bad[0] == key and bad[1] not in (MRTT_GONE, TURN_KEEPS):", "                if bad[1] and bad[0] == key and bad[1] not in (MRTT_GONE, TURN_KEEPS) and time.monotonic() < _CSQTT_FETCH_LATER.get(key, 0):"),
    "whylate":  ('job.get("failed") or (job.get("key"), job.get("err"))', 'job.get("failed") or (None, "")'),
    "loststop": ("                    prev = dict(prev, stopped=False)  # the install started it", "                    pass  # the install started it"),
    "wearly":   ('                    if err and not _dl_busy(err):   # a failed fetch walks',
                 '                    if err:\n                        res["errors"].append(iface + ": " + err); continue\n                    if False:   # a failed fetch walks'),
    "wreconf":  ("    _err = _wdtt_have_bin(inst)                             # fork swap", '    _err = "" if os.path.exists(binshared) else "couldn\'t fetch"   # fork swap'),
    "wblank":   ("    if not err and (ver or new):", "    if not err:"),
    "wkeeps":   ("    if not err and (ver or new):", "    if not err and ver:"),
    "wstamp":   ("        _wdtt_write_ver(fork, ver)                            # stamp", "        pass                            # stamp"),
    "wrestart": ('                        have[iface] = dict(have[iface], restart=inst.get("restart"))   # not prev', "                        pass   # not prev"),
    "wnew":     ('            if prev and inst.get("restart") != prev.get("restart"):   # one not recorded', '            if inst.get("restart") != prev.get("restart"):   # one not recorded'),
    "terr":     ("                if _turn_fetch(svc, req):\n                    continue", '                if _turn_fetch(svc, req):\n                    fail(svc, "x"); continue'),
    "stopfirst": ("                _e = _csqtt_have_bin(dict(inst, line=_line))   # its program first", '                _e = ""   # its program first'),
    "closed":   ("                if _turn_fetch(svc, req):\n                    continue", '                if _turn_fetch(svc, req):\n                    good(svc, "ins:" + svc); continue'),
    "proxybg":  ('    _FETCH_WATCH["turn"][svc] = [(slot, key)]\n', ""),
    "short":    ("            if not n or (size and int(size) != n):", "            if not n:"),
    "inmem":    ("        if to and resp.status == 200:", "        if False:"),
}
FAILS = []
SLOW = 15        # seconds: a pass that waits for a held transfer takes 30 (HOLD), one that does not takes a few on a loaded box
def section(s): print("\n" + s, flush=True)
def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail != "" and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)

src = open(NODED, encoding="utf-8").read()
if PLANT:
    a, b = PLANTS[PLANT]
    assert src.count(a) == 1, "plant anchor matched %d times — this run would measure nothing: %s" % (src.count(a), PLANT)
    src = src.replace(a, b)
TMP = tempfile.mkdtemp(prefix="node-downloads-")
p = os.path.join(TMP, "swg-noded"); open(p, "w", encoding="utf-8").write(src)
os.environ["SWG_NO_REEXEC"] = "1"
ld = importlib.machinery.SourceFileLoader("swgnoded_downloads", p)
N = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld))
with contextlib.suppress(SystemExit):
    ld.exec_module(N)
sys.excepthook = sys.__excepthook__

# ── the panel's mirror and GitHub, one loopback server ───────────────────────────────────────────────────────────────
FILES, MIRROR = {}, {}                            # tag -> bytes: what GitHub has, what the panel's mirror has
HITS = []                                         # ("gh" | "mirror", tag, the byte asked from)
HOLD, CUT, SHORT = threading.Event(), [0], set()  # set = served whole; CUT: so many GitHub transfers stop half-way; SHORT: mirror files cut
BUSY = [0]                                        # so many requests for the REST of a file get a 503
CLOSED, WHOLE = [0], [0]                          # so many requests for the REST are closed with no answer / answered with the whole file, never the rest
GONE = threading.Event(); GONE.set()               # cleared: the answer "no such file" waits, so that a download is still on when it is looked at
HOLD.set()
lsn = socket.socket(); lsn.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); lsn.bind(("127.0.0.1", 0)); lsn.listen(32)
BASE = "http://127.0.0.1:%d" % lsn.getsockname()[1]
def answer(c):
    with c:
        with contextlib.suppress(OSError):
            head = c.recv(65536).decode("latin-1")
            u = urlparse(head.split(" ", 2)[1]); gh = u.path.startswith("/gh/")
            if u.path.startswith("/to/"):            # as GitHub's release address: a redirect to where the file is
                c.sendall(("HTTP/1.1 302 Found\r\nLocation: %s/gh/%s\r\nContent-Length: 0\r\nConnection: close\r\n\r\n" % (BASE, u.path.rsplit("/", 1)[1])).encode()); return
            tag = u.path.rsplit("/", 1)[1] if gh else parse_qs(u.query)["tag"][0]
            frm = next((int(l.split("=", 1)[1].split("-")[0]) for l in head.split("\r\n") if l.lower().startswith("range: bytes=")), 0)
            HITS.append(("gh" if gh else "mirror", tag, frm))
            body = (FILES if gh else MIRROR).get(tag)
            if body is None:
                GONE.wait(20); c.sendall(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"); return
            if gh and frm and CLOSED[0]:
                CLOSED[0] -= 1; return
            if gh and WHOLE[0]: WHOLE[0] -= 1; frm = 0
            if gh and frm and BUSY[0]:
                BUSY[0] -= 1; c.sendall(b"HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"); return
            c.sendall(("HTTP/1.1 " + ("206 Partial Content\r\nContent-Range: bytes %d-%d/%d" % (frm, len(body) - 1, len(body)) if frm else "200 OK")
                       + "\r\nContent-Length: %d\r\nConnection: close\r\n\r\n" % (len(body) - frm)).encode())
            rest = body[frm:]
            half = rest[:len(rest) // 2]
            c.sendall(half)
            if (gh and CUT[0]) or (not gh and tag in SHORT):
                if gh: CUT[0] -= 1
                return
            HOLD.wait(30)
            c.sendall(rest[len(half):])
def serve():
    while True:
        try: c, _ = lsn.accept()
        except OSError: return
        threading.Thread(target=answer, args=(c,), daemon=True).start()
threading.Thread(target=serve, daemon=True).start()
def program(ver):
    return ("#!/bin/sh\ntrap '' HUP\nexec sleep 300\n# " + ver + "\n").encode() + b"#" * 60000 + b"\n"   # lives on, and reloads its users as a real one
def asked(tag, where="gh"):
    return [h[2] for h in HITS if h[0] == where and h[1] == tag]

# ── the node's sandbox ───────────────────────────────────────────────────────────────────────────────────────────────
N.log = lambda *a: None
N.NODE_KIND = "docker"; N.TURN_DOCKER = True; N.TURN_MANAGE_ON = True
N.DL_PAUSE_S = 0
N._TURN_PANEL = {"url": BASE, "token": "t"}
N._turn_arch = lambda: "amd64"; N._turn_arch_ok = lambda: True
N._turn_dl_urls = lambda owner, arch, tag=None: [BASE + "/gh/" + (tag or "none")]
N.CSQTT_ROOT = TMP + "/csqtt"; N.CSQTT_BIN_DIR = N.CSQTT_ROOT + "/.bin"; N.CSQTT_RECORD = TMP + "/csqtt.json"
N.WDTT_ROOT = TMP + "/wdtt"; N.WDTT_BIN_DIR = N.WDTT_ROOT + "/.bin"; N.WDTT_RECORD = TMP + "/wdtt.json"
class R: returncode, stdout, stderr = 0, "", ""
def guard(cmd, *a, **k):
    if "link" in str(cmd) and "del" in str(cmd):
        raise AssertionError("the test reached a link delete: " + str(cmd))
    return R()
N.host_sh = guard
N._csqtt_clear_stale_tun = lambda iface: None
N.bind_heal_due = lambda *a, **k: False
N._csqtt_scan_ok = lambda: True
N._csqtt_foreign_pid = N._wdtt_foreign_pid = lambda iface: None
N._csqtt_argv = lambda inst, binp: [binp, N._csqtt_dir(inst["iface"])]
N._wdtt_argv = lambda inst, binp: [binp, N._wdtt_dir(inst["iface"])]
N._csqtt_adopted_users = N._wdtt_adopted_users = lambda *a, **k: {}
N._csqtt_env_drifted = N._wdtt_env_drifted = lambda *a, **k: False
N._wdtt_takes_dns = lambda fork, force=False: None
N._csqtt_up_s = lambda p: 2.0 if p else 0.0      # never by the clock: on a slow machine a server here got older than 5 s between two passes
N._csqtt_verify_stable = lambda iface: ""         # its 5 s and the tunnel are mrtt_upstream_node's

def sync(what, want, remove=None):
    """One pass of a reconciler, each server's error put on its card as the main loop does: (seconds it took, the result)."""
    t0 = time.monotonic(); res = (N.reconcile_csqtt if what == "csqtt" else N.reconcile_wdtt)(want, remove)
    for e in res["errors"]:
        k, _, m = e.partition(": "); N.NODE_ERRORS[k] = m or e
    return time.monotonic() - t0, res
def ended(slot):
    HOLD.set(); t = (N._DL_JOBS.get(slot) or {}).get("thread")
    if t: t.join(20)
def fresh():
    HOLD.set(); CUT[0] = 0; HITS.clear(); N._CSQTT_FETCH_LATER.clear(); N.NODE_ERRORS.clear()
def half_way(tag, where="gh"):
    for _ in range(100):
        if asked(tag, where): time.sleep(0.2); return True
        time.sleep(0.05)
    return False
def users(kind, iface):
    d = N._csqtt_dir(iface) if kind == "csqtt" else N._wdtt_dir(iface)
    return open(d + "/desired.json").read()
cq = lambda ver, port=46000, net=67, **kw: dict({"listen": "0.0.0.0:%d" % port, "tun_addr": "10.66.%d.1/24" % net, "passwords": {"pw1": {}},
                                                  "line": "2.5", "ver": ver}, **kw)
wd = lambda ver, port=56000, net=70, **kw: dict({"listen": "0.0.0.0:%d" % port, "wg_addr": "10.66.%d.1/24" % net, "wg_port": port + 1, "fork": "amurcanov",
                                                  "ver": ver, "passwords": {"pw1": {}}}, **kw)
SLOT, WSLOT = N._csqtt_bin_shared("2.5"), N._wdtt_bin_shared("amurcanov")
pid, wpid = N._csqtt_docker_pid, N._wdtt_docker_pid

try:
    section("[5] a new server")
    FILES["csqtt-2.5.0-1"] = program("one"); HOLD.clear()
    dt, res = sync("csqtt", {"c1": cq("2.5.0-1")})
    check("the pass does not wait for the download", dt < SLOW, dt)
    check("…the snapshot's own field says it is downloading; it is no error, and it is recorded (a 1.8.13 panel reads «starting»)",
          not res["errors"] and N._fetch_state() == {"c1": ""} and "c1" in N._csqtt_load(), (res, N._fetch_state()))
    check("…no 5-minute wait is set for a download that goes on", not N._CSQTT_FETCH_LATER, N._CSQTT_FETCH_LATER)
    half_way("csqtt-2.5.0-1")
    check("…nothing in the program's place half-way", not os.path.exists(SLOT))
    snap = N.build_snapshot({"node_id": "n", "interfaces": {}}, 180, {})
    check("the snapshot carries it", snap.get("fetch") == {"c1": ""}, snap.get("fetch"))
    sync("csqtt", {"c1": cq("2.5.0-1", stopped=True)})
    ended(SLOT)
    dt, res = sync("csqtt", {"c1": cq("2.5.0-1", stopped=True)})
    check("it installs when the file is in, and a Stop pressed while it waited is obeyed", N._csqtt_present("c1") and not pid("c1")
          and open(SLOT, "rb").read() == FILES["csqtt-2.5.0-1"], (N._csqtt_present("c1"), pid("c1")))
    check("…nothing left on its card or in the snapshot", "c1" not in N.NODE_ERRORS and N._fetch_state() == {}, (N.NODE_ERRORS, N._fetch_state()))
    sync("csqtt", {"c1": cq("2.5.0-1")})
    check("…and it starts when it is started", bool(pid("c1")))

    section("[1] an update of a server that runs")
    fresh(); FILES["csqtt-2.5.0-2"] = program("two"); HOLD.clear()
    two = lambda ver, **kw: {"c1": cq(ver, **kw), "c2": cq(ver, 46010, 68)}
    sync("csqtt", two("2.5.0-1")); p1, p2 = pid("c1"), pid("c2"); old = open(SLOT, "rb").read()
    dt, res = sync("csqtt", two("2.5.0-2"))
    check("the pass does not wait, and it is no error", dt < SLOW and not res["errors"] and "c1" not in N.NODE_ERRORS, (dt, res))
    check("both servers are named as downloading", N._fetch_state() == {"c1": "", "c2": ""}, N._fetch_state())
    half_way("csqtt-2.5.0-2")
    dt, res = sync("csqtt", {"c1": cq("2.5.0-2", passwords={"pw1": {}, "pw-new": {}}), "c2": cq("2.5.0-2", 46010, 68, stopped=True)})
    check("a user added meanwhile is written in that pass", dt < SLOW and "pw-new" in users("csqtt", "c1"), (dt, users("csqtt", "c1")))
    check("…a Stop of the other one is obeyed", not pid("c2"), pid("c2"))
    check("…the first runs on, the same process on the same whole program", pid("c1") == p1 and open(SLOT, "rb").read() == old, (p1, pid("c1")))
    check("two servers, one download", len(asked("csqtt-2.5.0-2")) == 1, HITS)
    ended(SLOT)
    dt, res = sync("csqtt", {"c1": cq("2.5.0-2", passwords={"pw1": {}, "pw-new": {}}), "c2": cq("2.5.0-2", 46010, 68, stopped=True)})
    check("when it is in, the server runs the new one", open(SLOT, "rb").read() == FILES["csqtt-2.5.0-2"] and pid("c1") not in (None, p1)
          and N._csqtt_installed_ver("2.5") == "2.5.0-2", (p1, pid("c1"), N._csqtt_installed_ver("2.5"), res))
    check("…the stopped one stays stopped, nothing is left beside the program", not pid("c2") and N._fetch_state() == {}
          and not [f for f in os.listdir(os.path.dirname(SLOT)) if f.endswith((".bg", ".dl", ".pdl", ".prev"))], os.listdir(os.path.dirname(SLOT)))

    section("[2] a transfer that is cut")
    one = lambda ver, **kw: {"c1": cq(ver, **kw)}
    sync("csqtt", one("2.5.0-2"), ["c2"])
    fresh(); FILES["csqtt-2.5.0-3"] = program("three"); size = len(FILES["csqtt-2.5.0-3"]); CUT[0] = 1
    sync("csqtt", one("2.5.0-3")); ended(SLOT); sync("csqtt", one("2.5.0-3"))
    check("cut once: it goes on from where it stopped, and the program is whole", asked("csqtt-2.5.0-3") == [0, size // 2]
          and open(SLOT, "rb").read() == FILES["csqtt-2.5.0-3"], (HITS, size))
    fresh(); FILES["csqtt-2.5.0-4"] = program("four"); size = len(FILES["csqtt-2.5.0-4"]); CUT[0] = 4; p1 = pid("c1"); had = open(SLOT, "rb").read()
    sync("csqtt", one("2.5.0-4")); ended(SLOT); at_once = N._fetch_state().get("c1", "")
    dt, res = sync("csqtt", one("2.5.0-4", passwords={"pw1": {}, "pw-late": {}}))
    why = N._fetch_state().get("c1", "")
    check("cut every time: it says why, in the download's own field and nowhere else", "curl" in why and not res["errors"] and "c1" not in N.NODE_ERRORS, (why, res))
    check("…from the moment it failed, not a sync later", at_once == why, (at_once, why))
    check("…the server runs on with the program it has, and its users are written", pid("c1") == p1 and open(SLOT, "rb").read() == had
          and "pw-late" in users("csqtt", "c1"), (p1, pid("c1")))
    n = len(HITS); sync("csqtt", one("2.5.0-4"))
    check("…it is not asked for again before 5 minutes are over, and says why until then", len(HITS) == n and N._fetch_state().get("c1") == why, (HITS, N._fetch_state()))
    N._CSQTT_FETCH_LATER.clear()                  # the 5 minutes are over
    check("…and still says why until the next try has started", N._fetch_state().get("c1") == why, N._fetch_state())
    sync("csqtt", one("2.5.0-4")); ended(SLOT); sync("csqtt", one("2.5.0-4"))
    last = asked("csqtt-2.5.0-4")[-1]
    check("…then it goes on from where the last one stopped", last > size // 2 and open(SLOT, "rb").read() == FILES["csqtt-2.5.0-4"], (HITS, size))
    fresh(); FILES["csqtt-2.5.0-5"] = program("five"); FILES["csqtt-2.5.0-6"] = program("six"); CUT[0] = 4
    sync("csqtt", one("2.5.0-5")); ended(SLOT); sync("csqtt", one("2.5.0-5"))
    sync("csqtt", one("2.5.0-6")); ended(SLOT); sync("csqtt", one("2.5.0-6"))
    check("half of ANOTHER version is not gone on from", asked("csqtt-2.5.0-6") == [0] and open(SLOT, "rb").read() == FILES["csqtt-2.5.0-6"], HITS)
    fresh(); FILES["csqtt-2.5.0-7"] = program("seven"); open(SLOT + ".bg.dl", "wb").write(b"half a file of a noded before this one")
    sync("csqtt", one("2.5.0-7")); ended(SLOT); sync("csqtt", one("2.5.0-7"))
    check("…nor what a noded before this one left", asked("csqtt-2.5.0-7") == [0] and open(SLOT, "rb").read() == FILES["csqtt-2.5.0-7"], HITS)

    d = TMP + "/parts/server"; os.makedirs(TMP + "/parts"); FILES["two-ways"] = program("two ways"); size = len(FILES["two-ways"])
    urls = [BASE + "/gh/two-ways", BASE + "/gh/a-mirror-without-it"]; HITS.clear(); CUT[0] = 4
    ok1 = N._dl_direct(urls, d, "", "x")[0]; at = asked("two-ways"); ok2 = N._dl_direct(urls, d, "", "x")[0]
    check("a mirror tried after GitHub does not cost what GitHub gave: the next try goes on", not ok1 and ok2 and at[0] == 0 and asked("two-ways")[4] > max(at)
          and open(d, "rb").read() == FILES["two-ways"], (HITS, size))
    with open(d + ".dl1", "wb") as f: f.write(b"half of a mirror's")
    N._dl_direct(urls, d, "", "x")
    check("…and once it is in, nothing of any address is left", os.listdir(TMP + "/parts") == ["server"], os.listdir(TMP + "/parts"))
    HITS.clear(); CUT[0] = 1; BUSY[0] = 2; ok1 = N._dl_direct(urls[:1], d, "", "x")[0]
    check("a 503 for the rest: what is here stays, and it goes on from there", ok1 and asked("two-ways") == [0, size // 2, size // 2, size // 2]
          and open(d, "rb").read() == FILES["two-ways"], (HITS, size))
    HITS.clear(); CUT[0] = 1; BUSY[0] = 3; ok1 = N._dl_direct(urls[:1], d, "", "x")[0]; ok2 = N._dl_direct(urls[:1], d, "", "x")[0]
    check("…also when the 503 ends the walk: the next one goes on from there", not ok1 and ok2 and asked("two-ways") == [0] + [size // 2] * 4, (HITS, size))
    HITS.clear(); CUT[0] = 1; BUSY[0] = 99; oks = [N._dl_direct(urls[:1], d, "", "x")[0] for _ in range(5)]
    check("…an address that refuses every request for the rest: after 3 walks that brought nothing it starts anew", oks == [False] * 4 + [True]
          and asked("two-ways") == [0] + [size // 2] * 15 + [0], (oks, HITS, size))
    HITS.clear(); BUSY[0] = 0; CUT[0] = 1; CLOSED[0] = 99; oks = [N._dl_direct(urls[:1], d, "", "x")[0] for _ in range(5)]; CLOSED[0] = 0
    check("…one that closes the connection on every such request, with no answer: the same", oks == [False] * 4 + [True]
          and asked("two-ways") == [0] + [size // 2] * 15 + [0] and open(d, "rb").read() == FILES["two-ways"], (oks, HITS, size))
    HITS.clear(); CUT[0] = 1; CLOSED[0] = 99; oks = [N._dl_direct([BASE + "/to/two-ways"], d, "", "x")[0] for _ in range(5)]; CLOSED[0] = 0
    check("…also behind a redirect, as GitHub's own files are", oks == [False] * 4 + [True] and asked("two-ways") == [0] + [size // 2] * 15 + [0], (oks, HITS, size))
    HITS.clear(); CUT[0] = 1; runs, real_run = [0], N.run
    def off(cmd, **k):                        # the first request is served half-way, then there is no network
        runs[0] += 1
        return real_run(cmd, **k) if runs[0] == 1 else subprocess.CompletedProcess(cmd, 7, "000", "curl: (7) Failed to connect")
    N.run = off; oks = [N._dl_direct(urls[:1], d, "", "x")[0] for _ in range(7)]; N.run = real_run
    oks.append(N._dl_direct(urls[:1], d, "", "x")[0])
    check("no network for seven walks: what is here stays, and it goes on from there", oks == [False] * 7 + [True] and runs[0] == 28 and asked("two-ways") == [0, size // 2], (oks, runs, HITS, size))
    HITS.clear(); CUT[0] = 1; walk5 = lambda: (BUSY.__setitem__(0, 4), N._dl_direct(urls[:1], d, "", "x")[0])[1]
    BUSY[0] = 3; oks = [N._dl_direct(urls[:1], d, "", "x")[0], walk5(), walk5()]; CUT[0] = 1; BUSY[0] = 0; n = len(HITS)
    real_run, N.run = N.run, lambda *a, **k: (real_run(*a, **k), BUSY.__setitem__(0, 3))[0]; oks.append(N._dl_direct(urls[:1], d, "", "x")[0]); N.run = real_run
    oks += [walk5(), walk5()]; BUSY[0] = 0; oks.append(N._dl_direct(urls[:1], d, "", "x")[0])
    check("…a walk that brings something starts the count of refusals anew", oks == [False] * 6 + [True] and HITS[-1][2] > size // 2 and HITS[n][2] == size // 2, (oks, HITS, size))
    HITS.clear(); CUT[0] = 1; WHOLE[0] = 0; real_run, N.run = N.run, lambda *a, **k: (real_run(*a, **k), WHOLE.__setitem__(0, 1))[0]
    ok1 = N._dl_direct(urls[:1], d, "", "x")[0]; N.run = real_run; WHOLE[0] = 0
    check("…an address that cannot go on from the middle (curl 33): it starts anew at once", ok1 and asked("two-ways") == [0, size // 2, 0]
          and open(d, "rb").read() == FILES["two-ways"], (HITS, size))
    src_f = TMP + "/parts-src"; open(src_f, "wb").write(b"short"); open(d + ".x", "wb").write(b"longer than the file itself"); N._DL_PART[d + ".x"] = ["file://" + src_f, 0]
    err = N._dl_curl("file://" + src_f, d + ".x")
    check("…what is here is no part of that file (curl 36): the same", err == "" and open(d + ".x", "rb").read() == b"short", (err, os.listdir(TMP + "/parts")))
    os.remove(d + ".x"); FILES.pop("two-ways")
    open(d + ".x", "wb").write(b"half"); N._DL_PART[d + ".x"] = [urls[0], 0]; N._dl_curl(urls[0], d + ".x")
    check("…refused for good (404): nothing is kept", not os.path.exists(d + ".x"), os.listdir(TMP + "/parts"))
    CUT[0] = 0

    section("[3] another version asked for in the middle")
    fresh(); FILES["csqtt-2.5.0-8"] = program("eight"); FILES["csqtt-2.5.0-9"] = program("nine"); HOLD.clear(); had = open(SLOT, "rb").read()
    sync("csqtt", one("2.5.0-8")); half_way("csqtt-2.5.0-8")
    dt, res = sync("csqtt", one("2.5.0-9"))
    check("the first ends before the second starts", dt < SLOW and not asked("csqtt-2.5.0-9") and N._fetch_state() == {"c1": ""}, HITS)
    ended(SLOT); sync("csqtt", one("2.5.0-9"))
    check("the first is not installed", open(SLOT, "rb").read() == had, N._csqtt_installed_ver("2.5"))
    ended(SLOT); sync("csqtt", one("2.5.0-9"))
    check("the second is", open(SLOT, "rb").read() == FILES["csqtt-2.5.0-9"] and N._csqtt_installed_ver("2.5") == "2.5.0-9", N._csqtt_installed_ver("2.5"))

    section("[4] the server deleted in the middle")
    fresh(); FILES["csqtt-2.5.0-10"] = program("ten"); HOLD.clear(); had = open(SLOT, "rb").read()
    sync("csqtt", one("2.5.0-10")); half_way("csqtt-2.5.0-10")
    dt, res = sync("csqtt", {}, ["c1"])
    check("it is gone at once", dt < SLOW and not pid("c1") and "c1" not in N._csqtt_load(), (dt, res))
    check("…and named no longer, though the download still runs", N._fetch_state() == {}, N._fetch_state())
    ended(SLOT); sync("csqtt", {})
    check("…nothing takes the file, nothing is said of it", (not os.path.exists(SLOT) or open(SLOT, "rb").read() == had) and N._fetch_state() == {}, N._fetch_state())

    section("[7] taking over a csqtt server")
    fresh(); shutil.rmtree(N.CSQTT_BIN_DIR, ignore_errors=True); N._DL_JOBS.clear(); FILES["csqtt-2.5.0-11"] = program("eleven"); HOLD.clear()
    STOPS = []; N._csqtt_stop_foreign = lambda iface, src_: (STOPS.append(iface), (True, ""))[1]
    N._csqtt_procs = lambda *a, **k: []
    take = {"c9": cq("2.5.0-11", 46090, 90, adopt_foreign=True, adopt_config_dir=TMP + "/theirs")}
    N.NODE_ERRORS["c9"] = "couldn't stop the existing csqtt server (an earlier try)"
    dt, res = sync("csqtt", take)
    check("a take-over that failed for a reason that is over: not said while its program comes", "c9" not in N.NODE_ERRORS, N.NODE_ERRORS)
    check("while the program comes down the other server is left running", dt < SLOW and not STOPS and not res["errors"] and N._fetch_state() == {"c9": ""} and "c9" not in N._csqtt_load(),
          (STOPS, N._fetch_state(), res))
    ended(SLOT); sync("csqtt", take)
    check("…then it is stopped and ours starts", STOPS == ["c9"] and bool(pid("c9")), (STOPS, pid("c9"), N.NODE_ERRORS))

    section("[6] WDTT")
    fresh(); T = "wdtt-amurcanov-"; FILES[T + "1.4.1"] = program("w1"); FILES[T + "1.4.2"] = program("w2"); FILES[T + "1.4.3"] = program("w3"); HOLD.clear()
    dt, res = sync("wdtt", {"w1": wd("1.4.1")})
    check("a new server: the pass does not wait, and it says it is downloading", dt < SLOW and not res["errors"] and "w1" not in N.NODE_ERRORS and N._fetch_state().get("w1") == "",
          (dt, N.NODE_ERRORS, N._fetch_state()))
    ended(WSLOT); sync("wdtt", {"w1": wd("1.4.1")})
    check("…it starts when the file is in", bool(wpid("w1")) and "w1" not in N.NODE_ERRORS, (wpid("w1"), N.NODE_ERRORS))
    HOLD.clear(); p1 = wpid("w1"); owner = N._wdtt_load()["w1"].get("password")
    dt, res = sync("wdtt", {"w1": wd("1.4.2")}); half_way(T + "1.4.2")
    dt2, res2 = sync("wdtt", {"w1": wd("1.4.2", passwords={"pw1": {}, "pw-new": {}})})
    check("an update: no pass waits, no error, the old one runs on, a user added meanwhile is written",
          dt < SLOW and dt2 < SLOW and not res["errors"] and not res2["errors"] and wpid("w1") == p1 and "pw-new" in users("wdtt", "w1") and N._fetch_state().get("w1") == "",
          (dt, dt2, res, res2, users("wdtt", "w1")))
    ended(WSLOT); sync("wdtt", {"w1": wd("1.4.2")})
    check("…and the new one when it is in", open(WSLOT, "rb").read() == FILES[T + "1.4.2"] and wpid("w1") not in (None, p1), (p1, wpid("w1")))
    CUT[0] = 4; p1 = wpid("w1")
    sync("wdtt", {"w1": wd("1.4.3")}); ended(WSLOT)
    dt, res = sync("wdtt", {"w1": wd("1.4.3", passwords={"pw1": {}, "pw-late": {}})})
    check("a failed one: said, the server runs on and its users are written", "curl" in N._fetch_state().get("w1", "") and wpid("w1") == p1
          and "pw-late" in users("wdtt", "w1"), (N._fetch_state(), users("wdtt", "w1")))
    fresh(); N._wdtt_docker_stop("w1"); os.remove(N._wdtt_dir("w1") + "/server"); os.remove(WSLOT); HOLD.clear()
    sync("wdtt", {"w1": wd("1.4.2")})
    check("its program gone from the disk: while it comes again the record keeps the server's own password",
          (N._wdtt_load().get("w1") or {}).get("password") == owner and bool(owner), N._wdtt_load().get("w1"))
    ended(WSLOT); sync("wdtt", {"w1": wd("1.4.2")})
    check("…and it runs again", bool(wpid("w1")), N.NODE_ERRORS)
    fresh(); N._wdtt_docker_stop("w1"); os.remove(N._wdtt_dir("w1") + "/server"); os.remove(WSLOT); CUT[0] = 99
    again = {"w1": wd("1.4.2", restart=7), "w9": wd("1.4.2", 56090, 79, restart=8)}   # one that ran, and one never recorded; Restart pressed on both
    sync("wdtt", again); ended(WSLOT); sync("wdtt", again); n = len(HITS)
    for _ in range(3): sync("wdtt", again); time.sleep(0.2)
    check("a Restart asks again once, not at every pass after it failed", len(HITS) == n and n > 0, HITS[n:])
    CUT[0] = 0; sync("wdtt", {"w1": wd("1.4.2", restart=9)}); ended(WSLOT); sync("wdtt", {"w1": wd("1.4.2", restart=9)})
    check("…and the next Restart does", bool(wpid("w1")), N.NODE_ERRORS)

    # the other caller of _wdtt_have_bin: a server that runs is reconfigured while its fork's slot is empty (the link leads elsewhere, as after a move)
    away = TMP + "/moved/server"; os.makedirs(TMP + "/moved"); link = N._wdtt_dir("w1") + "/server"
    def slot_gone():
        shutil.copy2(WSLOT, away); os.remove(link); os.symlink(away, link); os.remove(WSLOT); fresh()
    slot_gone(); HOLD.clear(); p1 = wpid("w1"); moved = {"w1": wd("1.4.2", 56002)}
    N.NODE_ERRORS["w1"] = "a word of its own"; dt, res = sync("wdtt", moved); half_way(T + "1.4.2"); dt2, res2 = sync("wdtt", moved)
    check("a server that runs keeps an error of its own while its program comes", N.NODE_ERRORS.pop("w1", "") == "a word of its own", N.NODE_ERRORS)
    check("a server that runs, its Listen changed and its program's place empty: no pass waits, no error, it runs on as it was", max(dt, dt2) < SLOW
          and not res["errors"] + res2["errors"] and wpid("w1") == p1 and N._fetch_state() == {"w1": ""} and N._wdtt_load()["w1"]["listen"].endswith(":56000"),
          (dt, dt2, res, res2, N._fetch_state(), N._wdtt_load().get("w1")))
    ended(WSLOT); sync("wdtt", moved)
    check("…it moves when the file is in, on that version", wpid("w1") not in (None, p1) and N._wdtt_load()["w1"]["listen"].endswith(":56002")
          and open(WSLOT, "rb").read() == FILES[T + "1.4.2"] and N._wdtt_installed_ver("amurcanov") == "1.4.2" and N._fetch_state() == {}, (wpid("w1"), N._wdtt_load().get("w1")))
    slot_gone(); CUT[0] = 4; p1 = wpid("w1"); moved = {"w1": wd("1.4.2", 56004)}
    sync("wdtt", moved); ended(WSLOT); dt, res = sync("wdtt", moved); n = len(HITS); sync("wdtt", moved)
    check("…its download failed: it says why, runs on as it was, and is not asked for again at once", "curl" in N._fetch_state().get("w1", "") and wpid("w1") == p1
          and not res["errors"] and len(HITS) == n and N._wdtt_load()["w1"]["listen"].endswith(":56002"), (N._fetch_state(), res, HITS[n:]))
    N._CSQTT_FETCH_LATER.clear(); sync("wdtt", moved); ended(WSLOT); sync("wdtt", moved)
    check("…and moves after the next try", wpid("w1") not in (None, p1) and N._wdtt_load()["w1"]["listen"].endswith(":56004") and N._fetch_state() == {}, N._wdtt_load().get("w1"))
    # a panel that names no version (an older one): its mirror gives the current build
    def quiet(want, i):
        """Four more passes: no request, no restart, nothing said."""
        n, p = len(HITS), wpid(i); rs = [sync("wdtt", want)[1] for _ in range(4)]
        return bool(p) and len(HITS) == n and wpid(i) == p and not any(r["errors"] or r["changed"] for r in rs) and N._fetch_state() == {}
    shown = lambda i: next((r["version"] for r in N.wdtt_snapshot() if r["iface"] == i), None)
    slot_gone(); MIRROR["wdtt"] = program("w2 of the mirror"); p1 = wpid("w1"); none = {"w1": wd("", 56006)}
    sync("wdtt", none); ended(WSLOT); sync("wdtt", none)
    check("no version named, a server that ran: its place is filled, it shows the version it had, and the next passes do nothing", wpid("w1") not in (None, p1)
          and open(WSLOT, "rb").read() == MIRROR["wdtt"] and shown("w1") == "1.4.2" and quiet(none, "w1"), (shown("w1"), HITS, N.NODE_ERRORS))
    N._wdtt_docker_stop("w1"); sync("wdtt", {}, ["w1"]); os.path.exists(WSLOT) and os.remove(WSLOT); N._wdtt_write_ver("amurcanov", "0.9"); fresh()
    none = {"w1": wd("")}; sync("wdtt", none); ended(WSLOT); sync("wdtt", none)
    check("…a new server: no version is shown, not one left from before, and the next passes do nothing", shown("w1") == "" and quiet(none, "w1"), (shown("w1"), HITS, N.NODE_ERRORS))
    n, p1 = len(HITS), wpid("w1"); sync("wdtt", {"w1": wd("1.4.2")})
    check("…named later, it is stamped with no download and no restart", shown("w1") == "1.4.2" and len(HITS) == n and wpid("w1") == p1, (shown("w1"), HITS[n:]))
    MIRROR.pop("wdtt")

    fresh(); T9 = "wdtt-wdttplus-"; FILES[T9 + "1.0"] = program("plus"); PSLOT = N._wdtt_bin_shared("wdttplus")
    plus = lambda **kw: {"w5": wd("1.0", 56050, 75, fork="wdttplus", **kw)}
    seen = lambda i: next((r for r in N.wdtt_snapshot() if r["iface"] == i), {})
    sync("wdtt", plus(key_blob={"ct": "x"})); held = seen("w5").get("await_restore"); HOLD.clear()
    sync("wdtt", dict(plus(key_blob={"ct": "x"}), w8=wd("1.0", 56080, 78, fork="wdttplus")))
    check("a wiped server that waits for the operator is not named beside another that downloads the same program", N._fetch_state() == {"w8": ""}
          and seen("w5").get("await_restore") is True, (N._fetch_state(), seen("w5")))
    sync("wdtt", plus()); half_way(T9 + "1.0"); row = seen("w5")
    check("a wiped server is held; recreated, it waits for its program and is held no more", held is True and row and not row.get("await_restore")
          and N._fetch_state().get("w5") == "", (held, row, N._fetch_state()))
    wr0 = N._wdtt_write_cfgdir
    def full(*a, **k): raise OSError(28, "No space left on device")
    ended(PSLOT); N._wdtt_write_cfgdir = full; sync("wdtt", plus()); N._wdtt_write_cfgdir = wr0
    check("…the file is in and the install fails for a reason of its own: it is held again, with that reason", seen("w5").get("await_restore") is True
          and "No space" in N.NODE_ERRORS.get("w5", "") and N._fetch_state() == {}, (seen("w5"), N.NODE_ERRORS, N._fetch_state()))
    sync("wdtt", plus())
    check("…and it starts when it can", bool(wpid("w5")) and not seen("w5").get("await_restore") and "w5" not in N.NODE_ERRORS, N.NODE_ERRORS)

    disk = lambda **kw: {"w7": wd("1.0", 56070, 77, fork="wdttplus", **kw)}
    sync("wdtt", disk(key_blob={"ct": "x"})); N._wdtt_write_cfgdir = full; sync("wdtt", disk()); N._wdtt_write_cfgdir = wr0
    check("…one whose install fails for another reason stays held: its page keeps the reason to act", (N._wdtt_load().get("w7") or {}).get("await_restore") is True
          and "No space" in N.NODE_ERRORS.get("w7", ""), (N._wdtt_load().get("w7"), N.NODE_ERRORS))
    sync("wdtt", {}, ["w7"])

    fresh(); three = {i: wd("9.9", 56200 + 2 * k, 80 + k, fork="wdttplus") for k, i in enumerate(("n1", "n2", "n3"))}; os.remove(PSLOT)
    sync("wdtt", {i: three[i] for i in ("n1", "n2")}); ended(PSLOT); sync("wdtt", {i: three[i] for i in ("n1", "n2")}); a = N._fetch_state()
    sync("wdtt", three); b = N._fetch_state()
    check("two new servers wait for one download and it fails: each says why, and so does one added after it", a.get("n1") and a.get("n1") == a.get("n2")
          and [b.get(i) for i in three] == [a["n1"]] * 3 and len(asked(T9 + "9.9")) > 0, (a, b, N.NODE_ERRORS))
    own = N.NODE_ERRORS["w1"] = "listen tcp :56200: bind: address already in use"; gone = {"w1": wd("9.9")}
    up0 = N._csqtt_up_s
    fresh(); N.NODE_ERRORS["w1"] = own; sync("wdtt", gone); ended(WSLOT); sync("wdtt", gone); sync("wdtt", gone)
    check("one that runs and has a reason of its own too: both are said, neither in the other's place", N.NODE_ERRORS == {"w1": own} and "404" in N._fetch_state().get("w1", ""), (N.NODE_ERRORS, N._fetch_state()))
    N._csqtt_up_s = lambda p: 60.0 if p else 0.0; sync("wdtt", gone)
    check("…once it has been up 5 s its old reason is over; the download's stays", N.NODE_ERRORS == {} and "404" in N._fetch_state().get("w1", ""), (N.NODE_ERRORS, N._fetch_state()))
    N.NODE_ERRORS["w1"] = own; rec_ff, N._WDTT_SWITCH_MEMO["w1"] = N._WDTT_SWITCH_MEMO.get("w1"), {"fork": "wdttplus", "ver": "9.9", "why": "x", "restart": None}
    sync("wdtt", {"w1": wd("9.9", fork="wdttplus", cur_ver=N._wdtt_installed_ver("amurcanov"))}); put = dict(N.NODE_ERRORS); N._WDTT_SWITCH_MEMO.pop("w1", None)
    check("…but not while a switch that was put back is what it says", put == {"w1": own}, (put, N._wdtt_load().get("w1")))
    N._CSQTT_FETCH_LATER[("wdtt:amurcanov", "9.8")] = time.monotonic() + 300; sync("wdtt", {"w1": wd("9.8")}); put = dict(N.NODE_ERRORS); N._CSQTT_FETCH_LATER.clear()
    check("…nor while a build that failed for another reason than its download waits for its next try", put == {"w1": own}, put)
    N._csqtt_up_s = up0
    fresh(); N._wdtt_foreign_pid = lambda i: 4242; two_new = {"r1": wd("7.7", 56210, 84, fork="wdttplus")}; sync("wdtt", two_new); said = dict(N.NODE_ERRORS)
    N._wdtt_foreign_pid = lambda i: None; HOLD.clear(); FILES[T9 + "7.7"] = program("plus seven"); sync("wdtt", two_new)
    check("a new server refused because another one runs there, and that one stopped: it downloads, and the old reason is over", "another WDTT server" in said.get("r1", "")
          and "r1" not in N.NODE_ERRORS and N._fetch_state() == {"r1": ""}, (said, N.NODE_ERRORS, N._fetch_state()))
    for order in ("r1", "r2"), ("r2", "r1"):
        both = {i: dict(wd("7.7", 56210 + 2 * k, 84 + k, fork="wdttplus"), **({"wg_addr": "10.66.85.1/24; x"} if i == "r2" else {})) for k, i in enumerate(("r1", "r2"))}
        sync("wdtt", {i: both[i] for i in order})
        check("…one the node refuses is not named beside it, asked %s it" % ("after" if order[0] == "r1" else "before"), N._fetch_state() == {"r1": ""} and "refused" in N.NODE_ERRORS.get("r2", ""), (N._fetch_state(), N.NODE_ERRORS))
    sync("wdtt", {})
    check("…and none that is no longer asked for", N._fetch_state() == {}, N._fetch_state())
    ended(PSLOT); N._DL_JOBS.clear(); sync("wdtt", {}, ["r1", "r2"])
    fresh(); os.rename(SLOT, SLOT + ".away"); HOLD.clear(); FILES["csqtt-2.5.0-12"] = program("twelve")
    for order in ("k1", "no/name"), ("no/name", "k1"):
        sync("csqtt", {i: cq("2.5.0-12", 46070, 65) for i in order})
        check("…a csqtt one the same, asked %s it" % ("after" if order[0] == "k1" else "before"), N._fetch_state() == {"k1": ""} and "no/name" in N.NODE_ERRORS, (N._fetch_state(), N.NODE_ERRORS))
    ended(SLOT); N._DL_JOBS.clear(); sync("csqtt", {}, ["k1"]); os.rename(SLOT + ".away", SLOT)
    fresh(); v = N._csqtt_installed_ver("2.5"); sync("csqtt", {"t1": cq(v, 46080, 63), "t2": cq(v, 46082, 64)}); HOLD.clear(); FILES["csqtt-2.1.9-1"] = program("line 2.1")
    turn = []; real_sl, N._csqtt_switch_line = N._csqtt_switch_line, lambda inst, *a, **k: (turn.append(inst["iface"]), ("", False))[1] if inst["iface"] == "t1" else real_sl(inst, *a, **k)
    to21 = {"t1": cq("2.1.9-1", 46080, 63, line="2.1", cur_ver=v), "t2": cq("2.1.9-1", 46082, 64, line="2.1", cur_ver=v)}
    sync("csqtt", {"t2": to21["t2"]}); half_way("csqtt-2.1.9-1"); sync("csqtt", to21); N._csqtt_switch_line = real_sl
    check("two csqtt switches in one pass: the second, whose turn is the next pass, is still named as downloading", turn == ["t1"] and N._fetch_state().get("t2") == "", (turn, N._fetch_state(), N.NODE_ERRORS))
    ended(N._csqtt_bin_shared("2.1")); N._DL_JOBS.clear(); sync("csqtt", {}, ["t1", "t2"])
    fresh(); N.NODE_ERRORS["c6"] = own; six = {"c6": cq("2.5.0-none", 46060, 66)}; os.rename(SLOT, SLOT + ".away")
    GONE.clear(); sync("csqtt", six); a = N._fetch_state(); GONE.set(); ended(SLOT); sync("csqtt", six); sync("csqtt", six)
    check("a new csqtt one: what stopped it before is over when its program comes, and the failed download is said by itself", a.get("c6") == "" and "404" in N._fetch_state().get("c6", "")
          and N.NODE_ERRORS == {}, (a, N._fetch_state(), N.NODE_ERRORS))
    real_ok, N._turn_arch_ok = N._turn_arch_ok, lambda: False; fresh(); sync("csqtt", six); a = N.NODE_ERRORS.get("c6", ""); sync("csqtt", six); N._turn_arch_ok = real_ok
    check("…a refusal of the node's own before the download is said as long as it lasts", "architecture" in a and N.NODE_ERRORS.get("c6") == a, (a, N.NODE_ERRORS))
    os.rename(SLOT + ".away", SLOT); sync("csqtt", {}, ["c6"])
    fresh(); FILES[T + "1.4.4"] = program("w4"); HOLD.clear(); N.NODE_ERRORS["w1"] = "couldn't write the diagnostics key: an old word"
    sync("wdtt", {"w1": wd("1.4.4")})
    check("a server that runs: an old error does not hide that its new version downloads", bool(wpid("w1")) and N._fetch_state().get("w1") == "", (N.NODE_ERRORS, N._fetch_state()))
    ended(WSLOT); sync("wdtt", {"w1": wd("1.4.4")}); FILES[T9 + "1.1"] = program("plus one"); HOLD.clear(); N.NODE_ERRORS["w1"] = "an old word"; p1 = wpid("w1")
    dt, res = sync("wdtt", {"w1": wd("1.1", fork="wdttplus")})
    check("…a switch to another fork the same: it downloads, the old one runs on, nothing is said as a failure", N._fetch_state().get("w1") == "" and wpid("w1") == p1
          and not res["errors"], (N._fetch_state(), res))
    sync("wdtt", {"w1": wd("1.4.4")})
    check("…the switch taken back meanwhile: it is named no longer", N._fetch_state() == {}, N._fetch_state())
    ended(PSLOT); N._DL_JOBS.clear(); os.path.exists(PSLOT) and os.remove(PSLOT); fresh()
    turn = []; real_sw, N._wdtt_switch_fork = N._wdtt_switch_fork, lambda inst, *a, **k: (turn.append(inst["iface"]), ("", False))[1] if inst["iface"] == "w1" else real_sw(inst, *a, **k)
    FILES[T + "1.4.5"] = FILES[T + "1.4.4"]; sync("wdtt", {"w1": wd("1.4.4"), "w2": wd("1.4.4", 56020, 72)}); HOLD.clear()
    sync("wdtt", {"w1": wd("1.1", fork="wdttplus"), "w2": wd("1.1", 56020, 72, fork="wdttplus")})
    check("two switches in one pass: the second waits its turn, and is still named as downloading", turn == ["w1"] and N._fetch_state().get("w2", "-") in ("", "-"), (turn, N._fetch_state()))
    sync("wdtt", {"w2": wd("1.1", 56020, 72, fork="wdttplus")}); half_way(T9 + "1.1"); sync("wdtt", {"w1": wd("1.1", fork="wdttplus"), "w2": wd("1.1", 56020, 72, fork="wdttplus")})
    check("…also in the pass the first one takes", turn == ["w1", "w1"] and N._fetch_state().get("w2") == "", (turn, N._fetch_state()))
    N._wdtt_switch_fork = real_sw; ended(PSLOT); N._DL_JOBS.clear(); fresh(); sync("wdtt", {"w1": wd("1.4.4")}, ["w2"])
    N._wdtt_docker_stop("w1"); shutil.rmtree(N._wdtt_dir("w1")); os.remove(WSLOT); HOLD.clear(); N._CSQTT_FETCH_LATER[("wdtt:wdttplus", "1.1")] = time.monotonic() + 600
    back = {"w1": wd("1.1", fork="wdttplus", cur_ver="1.4.4")}; sync("wdtt", back); half_way(T + "1.4.4")
    check("its files wiped while a switch waits: what it ran before comes again, and is named", N._fetch_state() == {"w1": ""} and len(asked(T + "1.4.4")) == 1, (N._fetch_state(), HITS, N.NODE_ERRORS))
    ended(WSLOT); N._DL_JOBS.clear(); fresh(); sync("wdtt", {"w1": wd("1.4.4")}); ended(WSLOT); sync("wdtt", {"w1": wd("1.4.4")}); os.path.exists(PSLOT) and os.remove(PSLOT); FILES[T9 + "1.0"] = program("plus"); N._DL_JOBS.clear()

    fresh(); LOOKS = []; probe0, stage0 = N.wdtt_foreign_probe, N._wdtt_stage_foreign
    N.wdtt_foreign_probe = lambda i: (LOOKS.append("probe"), {"config_dir": TMP + "/theirs", "has_identity": False})[1]
    N._wdtt_stage_foreign = lambda *a, **k: (LOOKS.append("copy"), None)[1]
    HOLD.clear(); over = {"w6": wd("1.0", 56060, 76, fork="wdttplus", adopt_foreign=True, adopt_at=1)}
    N.NODE_ERRORS["w6"] = "couldn't stop the existing WDTT server (an earlier try)"
    for _ in range(3): sync("wdtt", over)
    check("a WDTT take-over: the reason of an earlier try is not said while its program comes", "w6" not in N.NODE_ERRORS and N._fetch_state().get("w6") == "", (N.NODE_ERRORS, N._fetch_state()))
    n = list(LOOKS); ended(PSLOT); sync("wdtt", over)
    check("a WDTT take-over: while its program downloads the other server is not looked at and nothing is copied, then it is, once",
          n == [] and LOOKS == ["probe", "copy"], (n, LOOKS, N.NODE_ERRORS))
    sync("wdtt", {}, ["w6"]); os.remove(PSLOT); fresh(); LOOKS.clear(); lost = {"w6": wd("0.0-none", 56060, 76, fork="wdttplus", adopt_foreign=True, adopt_at=2)}
    sync("wdtt", lost); ended(PSLOT); sync("wdtt", lost); n = len(HITS); sync("wdtt", lost)
    check("…one whose program cannot be had is not refused: it says why, waits its 5 minutes, and nothing is recorded or looked at", "404" in N._fetch_state().get("w6", "")
          and "w6" not in N.NODE_ERRORS and "w6" not in N._wdtt_load() and LOOKS == [] and n and len(HITS) == n, (N.NODE_ERRORS, N._wdtt_load().get("w6"), N._fetch_state(), LOOKS, n, HITS))
    sync("wdtt", {}, ["w6"]); N.wdtt_foreign_probe, N._wdtt_stage_foreign = probe0, stage0

    section("[8] a new call proxy")
    fresh(); N._turn_bin_local = lambda svc: TMP + "/turn/.bin/" + N._turn_fork(svc) + "/server"; N._turn_bin_local_legacy = lambda svc: TMP + "/turn/old/" + svc
    N.load_turn_proxies = lambda *a, **k: []; INST = []
    N._dturn_install = lambda svc, req: (INST.append((svc, os.access(N._turn_bin_local(svc), os.X_OK))), ("", None))[1]
    FILES["v9"] = program("proxy"); S = "vk-turn-proxy-WINGS-N-56100"; TS = N._turn_bin_local(S)
    r0 = {S: {"action": "install", "owner": "WINGS-N/vk-turn-proxy", "listen": "0.0.0.0:56100", "connect": "127.0.0.1:51820", "pin": {"tag": "v0", "sums": {}}}}
    N.apply_turn(r0, None); ended(TS); res = N.apply_turn(r0, None)
    check("a proxy whose download failed: the request stays open and says why, in the download's own field", res == {"done": [], "errors": []} and not INST
          and N._fetch_state().get(S) and S not in N.NODE_ERRORS, (res, N._fetch_state(), N.NODE_ERRORS))
    fresh(); HOLD.clear()
    rq = {S: {"action": "install", "owner": "WINGS-N/vk-turn-proxy", "listen": "0.0.0.0:56100", "connect": "127.0.0.1:51820", "pin": {"tag": "v9", "sums": {}}}}
    t0 = time.monotonic(); res = N.apply_turn(rq, None); dt = time.monotonic() - t0
    check("the pass does not wait; the request is neither done nor failed", dt < SLOW and res == {"done": [], "errors": []} and not INST and S not in N.NODE_ERRORS, (dt, res, INST))
    check("…and the snapshot says it downloads", N._fetch_state().get(S) == "", N._fetch_state())
    ended(TS); res = N.apply_turn(rq, None)
    check("then it installs, its program there", INST == [(S, True)] and res["done"] == ["ins:" + S] and N._turn_version(S) == "v9", (INST, res, N._turn_version(S)))
    n = len(HITS); S2 = "vk-turn-proxy-WINGS-N-56101"; res = N.apply_turn({S2: dict(rq[S], listen="0.0.0.0:56101")}, None)
    check("a second one of that fork asks nobody", INST[-1] == (S2, True) and len(HITS) == n, (INST, HITS))
    N.apply_turn({}, None)
    check("…and a proxy no longer asked for is not named", S not in N._fetch_state(), N._fetch_state())

    N.TURN_DOCKER = False; S3 = "vk-turn-proxy-WINGS-N-56102"; walks = []; real_get, N._dl_get, real_acc = N._dl_get, lambda slot, key, walk, **k: walks.append((slot, key, walk)) or (None, N.DL_BUSY), os.access
    os.access = lambda p, m: True if p.startswith("/opt/vk-turn-proxy/") else real_acc(p, m)      # bare metal, this fork is here in another version
    try: N._FETCH_WATCH["turn"] = {}; N._turn_fetch(S3, dict(rq[S], pin={"tag": "v10", "sums": {}}))
    finally: os.access, N._dl_get, N.TURN_DOCKER = real_acc, real_get, True
    slot, key, walk = walks[0]; no, why = walk(TMP + "/none"); th = threading.Thread(target=lambda: None); th.start(); th.join()
    N._DL_JOBS[slot] = {"key": key, "thread": th, "err": why, "got": "", "failed": None}
    check("one whose fork is here, the mirror without the newer build: it runs what is here, no failed download is shown", not no and why and not asked("v10") and S3 not in N._fetch_state(), (no, why, HITS[-2:], N._fetch_state()))
    N._DL_JOBS.pop(slot); N._FETCH_WATCH["turn"] = {}

    section("[9] the panel's mirror")
    dest = TMP + "/m/server"; body = MIRROR["m1"] = os.urandom(3 << 20); SHORT.add("m2"); MIRROR["m2"] = body
    sizes = []; real_open = open
    HOLD.clear(); th = threading.Thread(target=lambda: sizes.append(N._turn_panel_fetch("o/r", "m1", "amd64", dest, hashlib.sha256(body).hexdigest())), daemon=True); th.start()
    half_way("m1", "mirror"); time.sleep(0.3)
    part = os.path.getsize(dest + ".pdl") if os.path.exists(dest + ".pdl") else -1
    check("the file is on the disk as it comes, not whole in memory, and not in the program's place", part >= (1 << 20) and not os.path.exists(dest), part)
    HOLD.set(); th.join(20)
    check("…then it is there, whole and executable", sizes == [True] and open(dest, "rb").read() == body and os.access(dest, os.X_OK), sizes)
    d2 = TMP + "/m/other"
    check("one cut short is not used, nothing is left of it", N._turn_panel_fetch("o/r", "m2", "amd64", d2, "") is False and os.listdir(TMP + "/m") == ["server"], os.listdir(TMP + "/m"))
except Exception as e:                            # a defect that raises is a check that could not pass: said as one
    import traceback; traceback.print_exc()
    check("the run reached its end", False, "%s: %s" % (type(e).__name__, e))
finally:
    HOLD.set()
    for i in ("c1", "c2", "c9"):
        with contextlib.suppress(Exception): N._csqtt_docker_stop(i)
    for i in list(N._WDTT_PROCS):
        with contextlib.suppress(Exception): N._wdtt_docker_stop(i)
    lsn.close(); shutil.rmtree(TMP, ignore_errors=True)

print()
if FAILS:
    print("FAIL (%d): %s" % (len(FAILS), "; ".join(FAILS)))
    sys.exit(1)
print("ALL PASS" + (" — but plant %r was planted and should have gone RED" % PLANT if PLANT else ""))
sys.exit(2 if PLANT else 0)
