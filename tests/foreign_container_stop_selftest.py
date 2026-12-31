#!/usr/bin/env python3
"""Self-test: taking over a foreign WDTT / csqtt server that a CONTAINER supervises stops the container — or refuses.

Measured on a fresh NixOS native node (1.8.7 qualification PART 4, item A3): a csqtt server in a `restart: unless-stopped`
docker container, adopted from the panel. The take-over ran `host_sh("docker stop <id> >/dev/null 2>&1; :")`, and a
native NixOS unit's PATH carries no container CLI — rc 127, swallowed. It then SIGKILLed the process, read "gone" in the
instant before docker's restart policy relaunched it (0.7 s), reported success and installed ours beside it: two csqtt
servers on one port and one TUN name, the foreign one back on every boot. The WDTT take-over had the identical branch.
Podman made it worse: `libpod-<id>` cgroups did not read as a container at all, so nothing was even tried.

  [1] native node: the stop runs through the RESOLVED CLI (run([<abs>/docker, "stop", id])), never a bare `docker` in a
      shell; a podman container is stopped with podman; no CLI anywhere → a refusal that names the missing command
  [2] csqtt: a container whose stop FAILS is never signalled — a restart policy would hand the process straight back —
      and the take-over answers (False, why) with the CLI's own error; the caller's reconcile error carries it
  [3] csqtt: a stop that works → (True, ""), the TUN dropped, no signal sent
  [4] WDTT (_wdtt_adopt_seed): the same two outcomes — a failed container stop returns a refusal before any signal, a
      working one returns "" without a signal
  [5] a DOCKER node still stops it on the host (host_sh "docker stop …"), and a failure there is reported, not swallowed
  [6] _ctr_cli() does not cache a miss: a runtime installed after the node started is found on the next call
  [7] WDTT, no container: a server something restarts (a shell loop) is back right after TERM/KILL — the take-over is
      refused naming what restarts it and its interface is NOT deleted (that is the restarted server's); one that stays
      down is a stop; the install never starts ours on a name a foreign WDTT server holds (and records the refusal, so the
      next sync does not run the take-over — and the stop — again); remove leaves a foreign server's interface alone.
      Seen live on swgt: the restarted server ran with its interface pulled every sync, ours crash-looped on its port
  [8] WDTT, a take-over refused before anything was copied (1.8.14): nothing of it is recorded, so the panel does not take it for
      done; the reason is said on every sync and tried again once a minute (at once for a new request); the old server stopped
      meanwhile, ours comes with ITS key, never a new one. A key file left here by an earlier server does not count as its key.
      Once its key is copied it is recorded, also when the old server would not go or our install fails: what is installed then has
      that key
  [9] a take-over a 1.8.13 node refused, and recorded all the same: after the node's update that server is left to run, its key is
      copied, and ours starts with it once the operator stopped that one; without its key file no server comes up at all

Hermetic: swg-noded is imported, every process call, signal and /proc read is stubbed. No root, no docker.
Run: python3 tests/foreign_container_stop_selftest.py      (0 = pass)
     --perturb=<name>  restores one part of the old code and expects RED: path | failsafe | wdtt | podman | cache |
                       wback | winstall | wrecord | wremove | wkeys | wwording | wfloor | wheld | wevery | wanew | wstale | wcopied |
                       wlost | wlate | wleft | wleftmark | wleftstop | wleftvault
     --perturb         all of them at once ("PERTURB OK" exit 0 when something went red, exit 1 when nothing did)
"""
import importlib.machinery, importlib.util, os, shutil, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NODED = os.environ.get("SWG_NODED") or os.path.join(ROOT, "swg-noded")

PERTURBATIONS = {
    # the stop goes back to a bare `docker` through the host shell, output swallowed
    "path": ('''        r = run([cli, "stop", cid], timeout=60)''',
             '''        r = host_sh("docker stop " + shlex.quote(cid) + " >/dev/null 2>&1; :", timeout=60)'''),
    # csqtt falls through to TERM/KILL when the container would not stop
    "failsafe": ('''        return False, why or ("container %s was stopped but the server is still running" % cid[:12])''', ""),
    # WDTT falls through to TERM/KILL when the container would not stop
    "wdtt": ('''        return ("couldn't stop the container that runs the existing WDTT server (" + (_why or "it kept running") +
                ") — nothing was taken over; adopt again once it is down")''', ""),
    # podman cgroups are not containers again
    "podman": ('''m = re.search(r"(docker|libpod)[-/]([0-9a-f]{12,64})", txt)''', '''m = re.search(r"(docker)[-/]([0-9a-f]{12,64})", txt)'''),
    # WDTT: a stop is a stop without asking whether it stayed down
    "wback": ('''    _back = _wdtt_foreign_pid(iface)
    if _back is not None or not _csqtt_scan_ok():''', '''    _back = None
    if False:'''),
    # WDTT: ours is installed over a foreign server on its name
    "winstall": ('''                if _fw is not None or not _csqtt_scan_ok():''', '''                if False:'''),
    # WDTT: the install refusal is not recorded, so the next sync runs the take-over again
    "wrecord": ('''                    res["errors"].append(iface + ": " + _e); have[iface] = inst; continue''',
                '''                    res["errors"].append(iface + ": " + _e); continue'''),
    # WDTT: remove deletes the interface a foreign server holds
    "wremove": ('''    _theirs = _wdtt_foreign_pid(iface) is not None or not _csqtt_scan_ok()''', '''    _theirs = False'''),
    # WDTT: the unsealed identity of a vault restore is recorded with an install refusal
    "wkeys": ('''                    # of a vault restore in it: that key material is not persisted (as at the end of this loop)
                    inst.pop("_restore_wg_keys", None)''',
              '''                    # of a vault restore in it: that key material is not persisted (as at the end of this loop)'''),
    # WDTT: the take-over pass's wording reads the record, which the pass popped adopt_foreign off
    "wwording": ('''                    elif provisioned:  ''', '''                    elif False:  '''),
    # WDTT: the check after the stop may be answered by the walk from before it (the 5 s floor)
    "wfloor": ('''    _wdtt_hostproc_flush(force=True)''', '''    _wdtt_hostproc_flush()'''),
    # WDTT: a refused take-over is recorded, as before 1.8.14
    "wheld": ('''                if aerr and not inst.get("_seeded"):''', '''                if aerr: have[iface] = inst
                if aerr and not inst.get("_seeded"):'''),
    # WDTT: …is tried on every sync
    "wevery": ('''time.monotonic() + CSQTT_ADOPT_RETRY_S, aerr)''', '''0, aerr)'''),
    # WDTT: …a new request waits for the old one's minute
    "wanew": ('''                if _at != inst.get("adopt_at") or time.monotonic() >= _until:   # between''', '''                if time.monotonic() >= _until:   # between'''),
    # WDTT: a key file that is here counts as this server's
    "wstale": ('''                if aerr and not inst.get("_seeded"):''', '''                if aerr and not os.path.exists(_wdtt_keyfile(iface)):'''),
    # WDTT: a server that would not go after the copy is not recorded
    "wcopied": ('''    inst["_seeded"] = True ''', '''    inst["_seeded"] = False '''),
    # WDTT: a take-over is recorded only when the old server would not go: our failed install forgets it
    "wlost": ('''                        res["errors"].append(iface + ": " + aerr); continue
''', '''                        res["errors"].append(iface + ": " + aerr); continue
                    have.pop(iface, None); _wdtt_save(have)
'''),
    # WDTT: …or only at the end of the pass
    "wlate": ('''                    have[iface] = inst; _wdtt_save(have)
''', '''                    have[iface] = inst
'''),
    # WDTT: what a 1.8.13 node recorded of a refused take-over is a server to install
    "wleft": ('''            _left = bool(not _ask and''', '''            _left = bool(False and'''),
    # WDTT: …is known by that node's own mark alone, which is gone after its second sync
    "wleftmark": (''' and (inst.get("adopt_config_dir") or inst.get("identity_path")))''', ''' and prev.get("adopt_failed"))'''),
    # WDTT: …is taken over at once, its server stopped
    "wleftstop": ('''stop=not _left,''', '''stop=True,'''),
    # WDTT: …goes before a key waiting in the vault
    "wleftvault": ('''                         and not (isinstance(key_blob, dict) and key_blob.get("ct"))''', '''                         and True'''),
    # a miss is cached for the life of the process again
    "cache": ('''    if not _CTR_CLI["v"]:''', '''    if _CTR_CLI["v"] is None:'''),
}
ASKED = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--perturb=")]
WANT = list(PERTURBATIONS) if "--perturb" in sys.argv else ASKED
src, path = open(NODED).read(), NODED
if WANT:
    for name in WANT:
        frm, to = PERTURBATIONS[name]
        if src.count(frm) != 1:
            print("PERTURB FAILED — perturbation %r matched %d times, not 1: the anchor moved" % (name, src.count(frm)))
            sys.exit(1)
        src = src.replace(frm, to, 1)
    if "cache" in WANT:      # the old code also cached the fallback value itself
        src = src.replace('''            if found:
                _CTR_CLI["v"] = found
                break
    return _CTR_CLI["v"] or "docker"''', '''            if found:
                _CTR_CLI["v"] = found
                break
        _CTR_CLI["v"] = _CTR_CLI["v"] or "docker"
    return _CTR_CLI["v"] or "docker"''', 1)
    path = os.path.join(tempfile.mkdtemp(), "swg-noded")
    open(path, "w").write(src)

FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)

loader = importlib.machinery.SourceFileLoader("swgnoded_ctrstop", path)
N = importlib.util.module_from_spec(importlib.util.spec_from_loader("swgnoded_ctrstop", loader))
try:
    loader.exec_module(N)
except SystemExit:
    pass

CID = "f8be5385e878" + "0" * 52
R = lambda rc=0, out="", err="": types.SimpleNamespace(returncode=rc, stdout=out, stderr=err)

class Box:
    """One simulated node: which CLIs exist where, what the container runtime does on `stop`, whether the foreign
    server process is alive, and every call the code makes."""
    def __init__(self, kind="baremetal", clis=("/run/current-system/sw/bin/docker",), runtime="docker", stop_rc=0,
                 stop_err="", restart_policy=True):
        self.kind, self.clis, self.runtime, self.stop_rc, self.stop_err = kind, set(clis), runtime, stop_rc, stop_err
        self.restart_policy = restart_policy
        self.alive, self.runs, self.shs, self.kills = True, [], [], []
    def install(self):
        N.NODE_KIND = self.kind
        N._CTR_CLI["v"] = None
        N.shutil.which = lambda c: None                                   # the unit's PATH has no container CLI
        N.os.access = lambda p, m: p in self.clis
        def run(args, input_text=None, timeout=20):
            self.runs.append(list(args))
            if len(args) >= 3 and args[1] == "stop" and args[0] in self.clis:
                if self.stop_rc == 0:
                    self.alive = False
                return R(self.stop_rc, "", self.stop_err)
            if args[:3] == ["ip", "link", "delete"]:
                return R(0)
            return R(127, "", "%s: not found" % args[0])
        N.run = run
        def host_sh(cmd, timeout=90):
            self.shs.append(cmd)
            if cmd.startswith("docker stop"):
                if self.kind == "docker" and self.stop_rc == 0:
                    self.alive = False
                    return R(0)
                if self.kind == "docker":
                    return R(self.stop_rc, "", self.stop_err)
                return R(127, "", "sh: docker: command not found")         # a native unit's shell has no docker
            return R(0)
        N.host_sh = host_sh
        def kill(pid, sig):
            self.kills.append((pid, sig))
            self.alive = False
            if self.restart_policy:                                        # the container's restart policy relaunches it
                self.alive = True
        N.os.kill = kill
        N._pid_alive = lambda pid: self.alive
        N.time.sleep = lambda s: None
        cg = ("0::/system.slice/docker-%s.scope\n" % CID) if self.runtime == "docker" else \
             ("0::/machine.slice/libpod-%s.scope/container\n" % CID)
        real_open = open
        N.open = lambda p, *a, **k: (types.SimpleNamespace(read=lambda: cg, __enter__=None) if False else _Txt(cg)) \
            if str(p).startswith("/proc/") and str(p).endswith("/cgroup") else real_open(p, *a, **k)
        return self

class _Txt:
    def __init__(self, t): self.t = t
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return self.t

# ── csqtt: _csqtt_stop_foreign ────────────────────────────────────────────────────────────────────────────────────
def csqtt_box(**kw):
    b = Box(**kw).install()
    N._wdtt_hostproc_flush = lambda *a, **k: None
    N._csqtt_scan_ok = lambda: True
    N._wdtt_unit_of_pid = lambda pid, host=False: ""
    N._csqtt_procs = lambda: [(4557, {"iface": "csqtf0", "config-dir": "/cfg", "tun-addr": "10.66.80.1/24"})] if b.alive else []
    return b

b = csqtt_box()
ok, why = N._csqtt_stop_foreign("csqtf0", "/cfg")
stops = [a for a in b.runs if a[1:2] == ["stop"]]
check("[1] native: the container is stopped through the resolved CLI, not a shell's `docker`",
      stops == [["/run/current-system/sw/bin/docker", "stop", CID]] and not any(s.startswith("docker") for s in b.shs), (b.runs, b.shs))
check("[3] csqtt: a working stop → (True, ''), no signal, the TUN dropped",
      (ok, why) == (True, "") and not b.kills and ["ip", "link", "delete", "dev", "csqtf0"] in b.runs, (ok, why, b.kills, b.runs))

b = csqtt_box(runtime="podman", clis=("/run/current-system/sw/bin/podman",))
ok, why = N._csqtt_stop_foreign("csqtf0", "/cfg")
check("[1] native: a podman container (libpod cgroup) is stopped with podman",
      ok and [a for a in b.runs if a[1:2] == ["stop"]] == [["/run/current-system/sw/bin/podman", "stop", CID]], (ok, why, b.runs))

b = csqtt_box(clis=())
ok, why = N._csqtt_stop_foreign("csqtf0", "/cfg")
check("[1] native: no container CLI anywhere → a refusal naming the missing command, no signal",
      ok is False and "no docker command" in why and not b.kills, (ok, why, b.kills))

b = csqtt_box(stop_rc=1, stop_err="Error response from daemon: permission denied")
ok, why = N._csqtt_stop_foreign("csqtf0", "/cfg")
check("[2] csqtt: a failed container stop is never followed by a signal (its restart policy would relaunch it)", not b.kills, b.kills)
check("[2] csqtt: …and the take-over answers False with the CLI's own error", ok is False and "permission denied" in why, (ok, why))
check("[2] csqtt: the foreign server is still the one running (nothing was taken over behind its back)", b.alive)

# the reconcile's error line carries the reason (the caller's text, read from source — the call site is not reachable hermetically)
check("[2] csqtt: reconcile reports WHY it could not stop the server",
      'couldn\'t stop the existing csqtt server (" + _why + ")' in src, "the reconcile error line no longer names the reason")

# ── WDTT: _wdtt_adopt_seed's stop step ─────────────────────────────────────────────────────────────────────────────
def wdtt_run(**kw):
    b = Box(**kw).install()
    root = tempfile.mkdtemp(prefix="ctrstop-wdtt-")
    srcdir = os.path.join(root, "foreign"); os.makedirs(srcdir)
    with open(os.path.join(srcdir, "wg-keys.dat"), "w") as f:
        f.write("\n".join(["QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVphYmNkZWY="] * 4) + "\n")
    N.WDTT_ROOT = os.path.join(root, "ours")
    flags = {"iface": "wdtt7", "password": "ownerpw", "listen": "0.0.0.0:56070", "wg-port": "56071", "_server": True}
    N.wdtt_foreign_probe = lambda iface: {"pid": 5150, "config_dir": srcdir, "has_identity": True}
    N._wdtt_stage_foreign = lambda d, pid=None: ""
    N._wdtt_identity_ok = lambda p: os.path.isfile(p)
    N._wdtt_valid = lambda inst: True
    N._wdtt_fork = lambda inst: "amurcanov"
    binp = os.path.join(root, "server"); open(binp, "w").close()
    N._wdtt_bin_shared = lambda fk: binp
    N._wdtt_adopted_users = lambda d: {}
    N._wdtt_cmdline_flags = lambda pid: dict(flags) if b.alive else {}
    N._wdtt_flags_host = lambda pid: dict(flags) if b.alive else {}
    N._wdtt_is_server = lambda fl: bool(fl.get("_server"))
    N._wdtt_iface_of = lambda fl: fl.get("iface") or "wdtt0"
    N._wdtt_unit_of_pid = lambda pid, host=False: ""
    N._wdtt_hostproc_flush = lambda *a, **k: None
    inst = {"iface": "wdtt7", "fork": "amurcanov"}
    return b, N._wdtt_adopt_seed(inst)

b, err = wdtt_run(stop_rc=125, stop_err="Error: No such container")
check("[4] WDTT: a failed container stop returns a refusal before any signal", err and "nothing was taken over" in err and not b.kills,
      (err, b.kills))
check("[4] WDTT: …naming the CLI's error", "No such container" in (err or ""), err)
b, err = wdtt_run()
check("[4] WDTT: a working stop → '' with no signal, via the resolved CLI",
      err == "" and not b.kills and ["/run/current-system/sw/bin/docker", "stop", CID] in b.runs, (err, b.kills, b.runs))

# ── [7] WDTT with no container: a restarter, the install guard, remove ─────────────────────────────────────────────
b = Box(restart_policy=False).install()
N._csqtt_container_of = lambda pid: ("", "")
procs7 = {"rows": [(5150, {"iface": "wdtt7", "config-dir": "/root/fx", "_server": True})]}
N._wdtt_procs = lambda: list(procs7["rows"])
N._csqtt_scan_ok = lambda: True
N._csqtt_parent_of = lambda pid: "pid 77 `/bin/bash /root/loop.sh`"
def respawn(pid, sig):                                   # a shell loop: the server is back at once, as a new process
    b.kills.append((pid, sig)); procs7["rows"] = [(5151, {"iface": "wdtt7", "config-dir": "/root/fx", "_server": True})]
N.os.kill = respawn
N._pid_alive = lambda pid: pid == 5150 and not b.kills
root7 = tempfile.mkdtemp(prefix="ctrstop-wdtt7-")
src7 = os.path.join(root7, "foreign"); os.makedirs(src7)
with open(os.path.join(src7, "wg-keys.dat"), "w") as f:
    f.write("\n".join(["QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVphYmNkZWY="] * 4) + "\n")
N.WDTT_ROOT = os.path.join(root7, "ours")
fl7 = {"iface": "wdtt7", "password": "ownerpw", "listen": "0.0.0.0:56070", "wg-port": "56071", "_server": True}
N.wdtt_foreign_probe = lambda iface: {"pid": 5150, "config_dir": src7, "has_identity": True}
N._wdtt_cmdline_flags = lambda pid: dict(fl7)
N._wdtt_is_server = lambda fl: bool(fl.get("_server"))
N._wdtt_iface_of = lambda fl: fl.get("iface") or "wdtt0"
b.runs.clear()
err = N._wdtt_adopt_seed({"iface": "wdtt7", "fork": "amurcanov"})
check("[7] WDTT: a server back right after the stop (a shell loop) → refused, naming the new pid and what restarts it",
      "came back right after it was stopped (pid 5151)" in (err or "") and "/root/loop.sh" in (err or "")
      and "nothing was taken over" in (err or ""), err)
check("[7] WDTT: …and the interface is NOT deleted — it is the restarted server's now",
      ["ip", "link", "delete", "dev", "wdtt7"] not in b.runs, b.runs)
procs7["rows"] = [(5150, {"iface": "wdtt7", "config-dir": "/root/fx", "_server": True})]
b.kills.clear(); b.runs.clear()
def stays_down(pid, sig):
    b.kills.append((pid, sig)); procs7["rows"] = []
N.os.kill = stays_down
err = N._wdtt_adopt_seed({"iface": "wdtt7", "fork": "amurcanov"})
check("[7] WDTT: a server that stays down is a stop: '' and its interface dropped",
      err == "" and ["ip", "link", "delete", "dev", "wdtt7"] in b.runs, (err, b.runs))
# the install guard, through the real reconcile
procs7["rows"] = [(5151, {"iface": "wdtt8", "config-dir": "/root/fx", "_server": True}),
                  (6000, {"iface": "wdtt9", "config-dir": N.WDTT_ROOT + "/wdtt9", "_server": True})]   # 6000: ours (a unit)
saved7, installs7 = [], []
N._wdtt_load = lambda: {}
N._wdtt_save = lambda h: (saved7.append(dict(h)), True)[1]
N._wdtt_present = lambda iface: False
N._wdtt_install = lambda inst: (installs7.append(inst["iface"]), "")[1]
N._wdtt_adopted_users = lambda d: {}
r7 = N.reconcile_wdtt({"wdtt8": {"listen": "0.0.0.0:56080", "wg_port": 56081, "wg_addr": "10.98.0.1/24", "password": "p"}})
check("[7] WDTT: ours is never installed on a name a foreign WDTT server holds, and the error says why",
      not installs7 and any("not installed over it" in e for e in r7["errors"]), (installs7, r7))
check("[7] WDTT: …the refusal is recorded (unrecorded, the next sync would run the take-over and its stop again)",
      bool(saved7) and "wdtt8" in saved7[-1], saved7[-1:])
r7 = N.reconcile_wdtt({"wdtt9": {"listen": "0.0.0.0:56090", "wg_port": 56091, "wg_addr": "10.97.0.1/24", "password": "p"}})
check("[7] WDTT: a server of ours on its name (config-dir under WDTT_ROOT) is no foreign one: installed",
      installs7 == ["wdtt9"], (installs7, r7))
shs7 = []
N.host_sh = lambda cmd, *a, **k: (shs7.append(cmd), R())[1]
N._wdtt_remove("wdtt8")
check("[7] WDTT: removing ours while a foreign server holds the name leaves its interface",
      bool(shs7) and "ip link del" not in shs7[-1], shs7)
shs7.clear(); N._wdtt_remove("wdtt9")
check("[7] WDTT: …and with none, the interface goes as before", bool(shs7) and "ip link del wdtt9" in shs7[-1], shs7)
# a vault restore refused for the same reason never writes the unsealed identity to the record
N._wdtt_unseal_identity = lambda sealed: {"password": "pw", "wg_keys": "UNSEALED-PRIVATE-KEY"}
saved7.clear(); installs7.clear()
N.reconcile_wdtt({"wdtt8": {"listen": "0.0.0.0:56080", "wg_port": 56081, "wg_addr": "10.98.0.1/24", "password": "p",
                            "sealed_identity": {"ct": "x"}}})
check("[7] WDTT: a vault restore refused by the guard keeps the unsealed identity out of the record on disk",
      bool(saved7) and "UNSEALED-PRIVATE-KEY" not in repr(saved7[-1]) and not installs7, saved7[-1:])
# the take-over pass: the seed ran (and popped adopt_foreign off the record) and the server is back before the install
_real_seed = N._wdtt_adopt_seed
N._wdtt_adopt_seed = lambda inst, **k: ""
os.makedirs(N._wdtt_dir("wdtt8"), exist_ok=True); open(N._wdtt_keyfile("wdtt8"), "w").close()      # as the seed leaves it
r7 = N.reconcile_wdtt({"wdtt8": {"listen": "0.0.0.0:56080", "wg_port": 56081, "wg_addr": "10.98.0.1/24", "password": "p",
                                 "adopt_foreign": True}})
check("[7] WDTT: on the take-over pass the refusal says how it ends, never \"remove this one\"",
      any("starts by itself with the key it has" in e for e in r7["errors"]) and not any("remove this one" in e for e in r7["errors"]), r7)
# ── [8] a take-over refused before the copy: nothing recorded, never a server with a new key ───────────────────────
N._wdtt_adopt_seed = _real_seed
N._wdtt_hostproc_flush = lambda *a, **k: None
root8 = tempfile.mkdtemp(prefix="ctrstop-wdtt8-"); N.WDTT_ROOT = os.path.join(root8, "ours")
src8 = os.path.join(root8, "theirs"); os.makedirs(src8); key8 = os.path.join(src8, "wg-keys.dat")
rec8, inst8, looks8, clock8 = {}, [], [], [1000.0]
N._wdtt_load = lambda: {k: dict(v) for k, v in rec8.items()}
N._wdtt_save = lambda h: (rec8.clear(), rec8.update({k: dict(v) for k, v in h.items()}), True)[2]
def _install8(inst):                                      # as the real server does: the key that is here, else a new one
    kf = N._wdtt_keyfile(inst["iface"]); os.makedirs(os.path.dirname(kf), exist_ok=True)
    if not os.path.exists(kf):
        with open(kf, "w") as f: f.write("NEW")
    inst8.append(open(kf).read()); return ""
N._wdtt_install = _install8
N._wdtt_present = lambda iface: bool(inst8)
N.time = types.SimpleNamespace(**{k: getattr(N.time, k) for k in dir(N.time) if not k.startswith("__")}); N.time.monotonic = lambda: clock8[0]
gone8 = lambda: not procs7["rows"]
fl8 = {"iface": "wdtt7", "password": "ownerpw", "listen": "0.0.0.0:56070", "wg-port": "56071", "_server": True}
N._wdtt_procs = lambda: list(procs7["rows"])
N._wdtt_cmdline_flags = lambda pid: {} if gone8() else dict(fl8)
N.wdtt_foreign_probe = lambda iface: (looks8.append(iface), None if gone8() else {"pid": 5150, "config_dir": src8, "has_identity": os.path.exists(key8)})[1]
N._wdtt_identity_ok = lambda p: os.path.isfile(p)
N._unit_active = lambda s: "active"; N._wdtt_unit_drifted = N._wdtt_params_changed = N._wdtt_env_drifted = N._wdtt_desired_changed = lambda *a, **k: False
def sync8(at, **kw):
    return N.reconcile_wdtt({"wdtt7": {"listen": "0.0.0.0:56070", "wg_port": 56071, "wg_addr": "10.96.0.1/24", "fork": "amurcanov", "adopt_foreign": True,
                                       "adopt_at": at, "adopt_config_dir": src8, **kw}})
RUNS8 = [(5150, {"iface": "wdtt7", "config-dir": src8, "_server": True})]
procs7["rows"] = list(RUNS8); os.makedirs(N._wdtt_dir("wdtt7"))
with open(N._wdtt_keyfile("wdtt7"), "w") as f: f.write("LEFT BY AN EARLIER SERVER")
r8 = [sync8(1) for _ in range(3)]
check("[8] WDTT: a refused take-over (no key file found) is not recorded, and every sync says why", not rec8 and all("can't be found" in e for r in r8 for e in r["errors"])
      and all(len(r["errors"]) == 1 for r in r8), (rec8, r8))
check("[8] WDTT: …and it is looked at once, not on every sync", len(looks8) == 1, looks8)
clock8[0] += 61; sync8(1)
check("[8] WDTT: …again after a minute", len(looks8) == 2, looks8)
sync8(2)
check("[8] WDTT: …and at once for a new request", len(looks8) == 3, looks8)
with open(key8, "w") as f: f.write("THEIRS")
procs7["rows"] = []; clock8[0] += 61; sync8(2)
check("[8] WDTT: that server stopped by hand meanwhile: ours comes with ITS key", inst8 == ["THEIRS"], (inst8, rec8, r8))
rec8.clear(); inst8.clear(); procs7["rows"] = list(RUNS8)
N.os.kill = lambda pid, sig: None                         # it does not go
r8 = sync8(3)
check("[8] WDTT: its key copied and it would not go: recorded, so it is not copied and stopped on every sync", "wdtt7" in rec8 and "_seeded" not in rec8.get("wdtt7", {})
      and any("still running" in e for e in r8["errors"]), (rec8, r8))
n8 = len(looks8); r8 = sync8(3)
r9 = sync8(3, adopt_foreign=None)                           # the panel's request ended with the first report
check("[8] WDTT: …the next syncs say to stop that one, never to remove ours, and it never reads as wiped", "await_restore" not in rec8.get("wdtt7", {})
      and all(any("starts by itself with the key it has" in e for e in r["errors"]) and not any("remove this one" in e for e in r["errors"]) for r in (r8, r9)), (rec8, r8, r9))
procs7["rows"] = []; sync8(3)
check("[8] WDTT: …and when it is gone, ours starts with its key", inst8 == ["THEIRS"] and len(looks8) == n8, (inst8, looks8))
# copied and stopped, then our install fails: the next sync starts ours on the copied key, it does not ask the server that is gone for it
rec8.clear(); inst8.clear(); looks8.clear(); procs7["rows"] = list(RUNS8); saw8 = []
N.os.kill = lambda pid, sig: procs7["rows"].clear()       # it goes
N._wdtt_install = lambda inst: (saw8.append(sorted(rec8)), "the service did not stay up")[1]
r8 = sync8(4); kept8 = dict(rec8)
os.remove(key8)                                           # as a container's own directory is gone with it
N._wdtt_install = _install8; r9 = sync8(4)
check("[8] WDTT: copied and stopped, then our install fails: recorded (before the install too), and the next sync starts ours with its key",
      saw8 == [["wdtt7"]] and "wdtt7" in kept8 and any("stay up" in e for e in r8["errors"]) and inst8 == ["THEIRS"] and len(looks8) == 1 and not r9["errors"], (saw8, kept8, r8, inst8, looks8, r9))
# ── [9] a take-over a 1.8.13 node refused and still recorded: never a server with a new key ────────────────────────────
N._wdtt_install = _install8; stops9 = []; N.os.kill = lambda pid, sig: (stops9.append(pid), procs7["rows"].clear())
def left9(rec, key=True, rows=True):
    rec8.clear(); inst8.clear(); looks8.clear(); stops9.clear(); N._WDTT_ADOPT_LATER.clear(); shutil.rmtree(N._wdtt_dir("wdtt7"), ignore_errors=True)
    if key:
        with open(key8, "w") as f: f.write("THEIRS")
    elif os.path.exists(key8): os.remove(key8)
    procs7["rows"] = list(RUNS8) if rows else []; rec8["wdtt7"] = {"iface": "wdtt7", "panel_managed": True, **rec}
LATER9 = {"password": "minted by 1.8.13", "adopt_config_dir": src8}            # as its second sync leaves it: adopt_failed is gone
FIRST9 = {"await_restore": True, "adopt_failed": "refused: GitHub was unreachable"}   # as its first one does, or a 1.8.14 panel keeps it
for nm, rec in (("its later syncs' record", LATER9), ("its first sync's record", FIRST9)):
    left9(rec); r8 = [sync8(None, adopt_foreign=None) for _ in range(2)]
    check("[9] WDTT, %s: that server is left to run, its key copied once, and the page says to stop it" % nm, not stops9 and not inst8 and len(looks8) == 1
          and "await_restore" not in rec8.get("wdtt7", {}) and rec8["wdtt7"].get("password") == "ownerpw"
          and all(any("starts by itself with the key it has" in e for e in r["errors"]) for r in r8), (stops9, inst8, looks8, rec8, r8))
    procs7["rows"] = []; r9 = sync8(None, adopt_foreign=None)
    check("[9] WDTT, %s: …stopped by hand, ours comes with ITS key" % nm, inst8 == ["THEIRS"] and not r9["errors"], (inst8, r9))
left9(LATER9, rows=False); sync8(None, adopt_foreign=None)
check("[9] WDTT: stopped before the node was updated: ours comes with ITS key", inst8 == ["THEIRS"], (inst8, rec8))
left9(LATER9, key=False); r8 = sync8(None, adopt_foreign=None); procs7["rows"] = []; clock8[0] += 61; r9 = sync8(None, adopt_foreign=None)
check("[9] WDTT: its key file is not found: no server with a new key, before the stop or after it, and it says why",
      not inst8 and not stops9 and "wdtt7" in rec8 and "can't be found" in str(r8["errors"]) and "no usable server identity" in str(r9["errors"]), (inst8, rec8, r8, r9))
sync8(None, adopt_foreign=None, adopt_config_dir=None)     # Recreate: the panel leaves the folder out
check("[9] WDTT: …until the panel no longer sends that server's folder", inst8 == ["NEW"], (inst8, rec8))
# the disk is full in the middle of the copy, after the key
with open(os.path.join(src8, "passwords.json"), "w") as f: f.write('{"passwords": {"theirs": {}}}')
_copy9 = N.shutil.copy2
def full9(s, d, **k):
    if os.path.basename(s) == "passwords.json": raise OSError(28, "No space left on device")
    return _copy9(s, d, **k)
left9(LATER9); N.shutil.copy2 = full9
try: r8 = [sync8(None, adopt_foreign=None) for _ in range(2)]
finally: N.shutil.copy2 = _copy9
key9 = os.path.exists(N._wdtt_keyfile("wdtt7")); clock8[0] += 61; r9 = sync8(None, adopt_foreign=None)
have9 = sorted(set(os.listdir(N._wdtt_dir("wdtt7"))) - {"take.json"}) if os.path.isdir(N._wdtt_dir("wdtt7")) else []; procs7["rows"] = []; sync8(None, adopt_foreign=None)
check("[9] WDTT: the disk is full after its key was copied: the key does not stay without the users, and the copy is tried again", not key9
      and all("No space left" in str(r["errors"]) for r in r8) and len(looks8) == 2 and have9 == ["passwords.json", "wg-keys.dat"] and inst8 == ["THEIRS"], (key9, r8, looks8, have9, inst8))
os.remove(os.path.join(src8, "passwords.json"))
left9({"password": "p"}, rows=True); r8 = sync8(None, adopt_foreign=None, adopt_config_dir=None); procs7["rows"] = []; sync8(None, adopt_foreign=None, adopt_config_dir=None)
check("[9] WDTT: a new server on a name another one held is still a new server", not looks8 and any("remove this one" in e for e in r8["errors"]) and inst8 == ["NEW"], (looks8, r8, inst8))
left9(LATER9, rows=False); r8 = sync8(None, adopt_foreign=None, key_blob={"ct": "SEALED"})
check("[9] WDTT: one with its key in the vault waits for Restore, as before", r8.get("await") == ["wdtt7"] and not inst8 and not looks8, (r8, inst8, looks8))
procs7["rows"] = [(5150, {"iface": "wdtt7", "config-dir": "/root/fx", "_server": True})]
N.WDTT_ROOT = os.path.join(root7, "ours"); N.wdtt_foreign_probe = lambda iface: {"pid": 5150, "config_dir": src7, "has_identity": True}
# docker: the check after the stop reads past the 5 s floor. Modelled as the cache is: the walk the code reads is the
# CACHED one, refreshed only by a flush that skips the floor (force) — a plain flush inside the floor still answers with
# the walk from before the stop. The stop itself runs on the HOST (the local read of a host pid finds nothing).
N.NODE_KIND = "docker"
w = {"live": [(5150, {"iface": "wdtt7", "config-dir": "/root/fx", "_server": True})]}
w["cached"] = list(w["live"])
forced = []
def _flush(force=False):
    forced.append(force)
    if force:
        w["cached"] = list(w["live"])
N._wdtt_hostproc_flush = _flush
N._wdtt_procs = lambda: list(w["cached"])
N._wdtt_cmdline_flags = lambda pid: {}                   # a host pid: nothing in this container's /proc
N._wdtt_flags_host = lambda pid: dict(fl7)
def _hsh(cmd, *a, **k):
    if "kill -TERM" in cmd:
        w["live"] = []                                    # it obeys the TERM at once — inside the floor
    return R(0)
N.host_sh = _hsh
N._wdtt_adopt_seed = _real_seed
err = N._wdtt_adopt_seed({"iface": "wdtt7", "fork": "amurcanov"})
check("[7] WDTT docker: a server stopped inside the floor reads as stopped — the read after the stop skips the floor",
      err == "" and True in forced, (err, forced))
N.NODE_KIND = "baremetal"

# ── a docker node stops it on the host─────────────────────────────────────────────────────────────────────────────
b = Box(kind="docker").install()
okd, whyd = N._ctr_stop_foreign(CID, "docker")
check("[5] docker node: `docker stop` runs on the HOST through host_sh", okd and b.shs == ["docker stop " + CID], (okd, whyd, b.shs))
b = Box(kind="docker", stop_rc=1, stop_err="Cannot connect to the Docker daemon").install()
okd, whyd = N._ctr_stop_foreign(CID, "docker")
check("[5] docker node: a failed host-side stop is reported, not swallowed", okd is False and "Cannot connect" in whyd, (okd, whyd))

# ── _ctr_cli does not cache a miss ─────────────────────────────────────────────────────────────────────────────────
b = Box(clis=()).install()
first = N._ctr_cli()
b.clis.add("/run/current-system/sw/bin/docker")
second = N._ctr_cli()
check("[6] a container CLI installed after the first lookup is found on the next one (a miss is not cached)",
      first == "docker" and second == "/run/current-system/sw/bin/docker", (first, second))

print()
if WANT:
    ok = bool(FAILS)
    print(("PERTURB OK (%s) — %d check(s) went red" % (",".join(WANT), len(FAILS))) if ok
          else "PERTURB FAILED — the fix was removed and every check still passed")
    sys.exit(0 if ok else 1)
print("ALL PASS" if not FAILS else "%d FAIL" % len(FAILS))
sys.exit(1 if FAILS else 0)
