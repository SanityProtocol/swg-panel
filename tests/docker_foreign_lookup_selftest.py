#!/usr/bin/env python3
"""Self-test — on a docker node, a server that is not ours costs no helper container at every sync (1.8.14 card 19).

The node says of every foreign WDTT and csqtt server which container it runs in (the panel's ALIEN or ORPHAN). On a docker node that
was a host_sh call, a privileged one-shot container, per server and sync; two slow ones held a pass for 34 s and the node read offline.
The host walk that finds the servers, one helper per 120 s, now brings each one's cgroup along.

The walk's command is run for real (sh -c) against a made-up /proc; host_sh calls are counted by kind.

  [1] ten syncs beside three foreign servers: one walk and nothing else, and each has the right container, or none
  [2] a cgroup the walk could not read is not taken for «runs on the node»: it is asked for, every time, until it answers
  [3] the answer goes with its walk: a pid another program has by now, a server that is gone, a walk that failed
  [4] a pid this container has too is still the host's
  [5] bare metal is unchanged: its own /proc, no host_sh

Run: python3 tests/docker_foreign_lookup_selftest.py        (0 = pass)
     --plant eachsync|emptyknown|kept|ownfirst|bare    the defect it names, planted → RED
"""
import importlib.machinery, importlib.util, io, os, shutil, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else ""
TAKE = '    txt = _WDTT_HOSTPROC["ctr"].get(int(pid), "") if NODE_KIND == "docker" else ""\n    if txt:\n'
PLANTS = {
    "eachsync":   (TAKE, '    txt = ""\n    if txt:\n'),
    "emptyknown": (TAKE, TAKE.replace("if txt:", 'if NODE_KIND == "docker" and int(pid) in _WDTT_HOSTPROC["ctr"]:')),
    "kept":       ('_WDTT_HOSTPROC["ctr"] = rows, ctr ', '_WDTT_HOSTPROC["ctr"] = rows, {**ctr, **_WDTT_HOSTPROC["ctr"]} '),
    "ownfirst":   (TAKE, TAKE.replace("if txt:", 'if txt and not os.path.exists("/proc/%d" % int(pid)):')),
    "bare":       (TAKE, TAKE.replace(' if NODE_KIND == "docker" else ""', "")),
}
FAILS = []
def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)

src = open(os.path.join(ROOT, "swg-noded"), encoding="utf-8").read()
if PLANT:
    a, b = PLANTS[PLANT]
    assert src.count(a) == 1, "plant anchor not unique/absent — this run would measure nothing: " + PLANT
    src = src.replace(a, b)
TMP = tempfile.mkdtemp(prefix="foreign-lookup-")
prog = os.path.join(TMP, "swg-noded"); open(prog, "w", encoding="utf-8").write(src)
os.environ["SWG_NODED_STATE"] = os.path.join(TMP, "state")
ld = importlib.machinery.SourceFileLoader("foreign_lookup_noded", prog)
N = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld))
ld.exec_module(N)
sys.excepthook, threading.excepthook = sys.__excepthook__, threading.__excepthook__
N._LOG_STREAM = io.StringIO(); N._LOG_JOURNAL = False

PROC = os.path.join(TMP, "proc"); os.makedirs(PROC)
A, B, C = "a1" * 32, "b2" * 32, "c3" * 32
HOSTPID = 4100000                                          # no such pid on this machine (pid_max is at most 4194304, and is never near it)
def server(pid, argv, cgroup):
    d = os.path.join(PROC, str(pid)); shutil.rmtree(d, ignore_errors=True)
    if argv:
        os.makedirs(d); open(d + "/cmdline", "wb").write(b"\0".join(x.encode() for x in argv) + b"\0")
        if cgroup is not None:
            open(d + "/cgroup", "w").write(cgroup)
CTR = lambda cid: "0::/system.slice/docker-%s.scope\n" % cid
UNIT = "0::/system.slice/csqtt.service\n"
W = lambda i: ["/usr/local/bin/wdtt-server", "-iface", i, "-config-dir", "/etc/" + i]
Q = lambda i: ["/usr/local/bin/csqtt", "-iface", i, "-config-dir", "/etc/" + i]

CALLS = []; FAIL = {"walk": False}
def host_sh(cmd, timeout=30, **k):
    CALLS.append("walk" if cmd.startswith("for p in /proc") else "cgroup" if cmd.startswith("cat /proc/") and "/cgroup" in cmd else "other")
    if CALLS[-1] == "walk" and FAIL["walk"]:
        return subprocess.CompletedProcess(cmd, 124, "", "timeout")
    return subprocess.run(["sh", "-c", cmd.replace("/proc/", PROC + "/")], capture_output=True, text=True, timeout=60)
N.NODE_KIND = "docker"; N.host_sh = host_sh; N.WDTT_CFG_DIRS = ()
N._csqtt_load = lambda: {}
N._csqtt_store_probe = lambda cfg, pid=None: ({}, True, {})            # these two keep their answers themselves
N._csqtt_exe_version = lambda pid: "2.6.0"
N._wdtt_cfg_probe = lambda cfg, pid=None: {"id": True, "users": [], "store": True}
N._ctr_name_map = lambda *a: {A: "their-wdtt", B: "their-csqtt"}
def fresh(force=True): N._wdtt_hostproc_flush(force=force)
def sync():
    """What a snapshot asks of the foreign servers: {iface: container}."""
    out = {c["iface"]: c["container"] for c in N.csqtt_candidates()}
    for i in ("wdtt5", "wdtt6"):
        p = N.wdtt_foreign_probe(i)
        if p:
            out[i] = p["container"]
    return out

print("[1] at rest")
server(HOSTPID, W("wdtt5"), CTR(A)); server(HOSTPID + 1, Q("csqtt5"), CTR(B)); server(HOSTPID + 2, Q("csqtt6"), UNIT); fresh()
got = [sync() for _ in range(10)]
check("[1] ten syncs beside three foreign servers: one walk, no other helper container (it was one per server and sync)", CALLS == ["walk"], CALLS)
check("[1] …each in its own container, by name, and one that runs on the node in none", got[0] == {"wdtt5": "their-wdtt", "csqtt5": "their-csqtt", "csqtt6": ""}
      and all(g == got[0] for g in got), got[0])

print("[2] a cgroup the walk could not read")
server(HOSTPID, W("wdtt5"), None); fresh(); CALLS.clear()
got = [sync()["wdtt5"] for _ in range(2)]
check("[2] it is asked for, on every sync", CALLS == ["walk", "cgroup", "cgroup"] and got == ["", ""], (CALLS, got))
open(os.path.join(PROC, str(HOSTPID), "cgroup"), "w").write(CTR(A)); CALLS.clear()
check("[2] …and once it answers, that is the answer", sync()["wdtt5"] == "their-wdtt" and CALLS == ["cgroup"], CALLS)

print("[3] the answer goes with its walk")
server(HOSTPID, W("wdtt5"), CTR(A)); fresh(); sync()
server(HOSTPID, W("wdtt6"), CTR(C)); fresh(); CALLS.clear(); got = sync()
check("[3] the pid is another server's by now: that one's container, never the first one's", got.get("wdtt6") == C[:12] and "wdtt5" not in got and CALLS == ["walk"], (got, CALLS))
server(HOSTPID, None, None); fresh(); got = sync()
check("[3] a server that is gone is not reported, and nothing of it is kept", "wdtt6" not in got and HOSTPID not in N._WDTT_HOSTPROC["ctr"], (got, N._WDTT_HOSTPROC["ctr"]))
FAIL["walk"] = True; fresh(); sync(); FAIL["walk"] = False
check("[3] a walk that failed leaves no answer behind", N._WDTT_HOSTPROC["ctr"] == {} and N._WDTT_HOSTPROC["ok"] is False, N._WDTT_HOSTPROC)

print("[4] a pid this container has too")
server(os.getpid(), W("wdtt5"), CTR(A)); fresh(); CALLS.clear()
real = N._wdtt_procs; N._wdtt_procs = lambda: N._wdtt_host_procs()       # this process is no server: the local half finds nothing
check("[4] the host's answer, not this container's own process of that number", sync().get("wdtt5") == "their-wdtt" and CALLS == ["walk"], CALLS)
N._wdtt_procs = real

print("[5] bare metal")
N.NODE_KIND = "baremetal"; CALLS.clear()
N._WDTT_HOSTPROC["ctr"] = {os.getpid(): CTR(A)}
check("[5] its own /proc is read, no host_sh, nothing of the walk", N._proc_container(os.getpid()) != "their-wdtt" and CALLS == [], CALLS)

shutil.rmtree(TMP, ignore_errors=True)
print()
if FAILS:
    print("FAIL (%d): %s" % (len(FAILS), "; ".join(FAILS)))
    sys.exit(1)
print("ALL PASS" + (" — but plant %r was planted and should have gone RED" % PLANT if PLANT else ""))
sys.exit(2 if PLANT else 0)
