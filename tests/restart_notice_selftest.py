#!/usr/bin/env python3
"""Self-test: the panel says when a server should be restarted (1.8.14 card 20, everything but the browser).

  [1] text      REBOOT_FACTS_SH run by a real sh in a made-up root: the marker (a kernel, a library, amneziawg-dkms alone, no list), a
                system where no hook lists a kernel, a kernel put there before this start, Livepatch (hook, no marker), a container, NixOS
  [2] copies    the same text, byte for byte, in the four programs
  [3] node      bare metal: one sh per five minutes; Docker: the first answer in the helper that reads os-release, the next after six
                hours, none without the docker socket; the field only while there is something to say
  [4] page      reboot_of: which reason, calm or down; never beside "will not start after a reboot", never for a boot loader that keeps
                the old kernel, never while the server is worked on or silent; a malformed report is no report
  [5] host      the panel's own server: until a live node on it says so itself; a Docker panel asks its helper, again soon while there is
                no answer (not installed yet, an older one); the question does not count as work
  [6] helper    swg-netctl-docker answers with its own copy, whatever the request carries
  [7] terminal  the summary's last line: the reason and the command; nothing when nothing waits; after a failed update
                without a summary too; which interface would stay down after it

Run: python3 tests/restart_notice_selftest.py      (0 = pass)
     --perturb <name>   plants one regression and expects RED in its section (PLANTS below)
"""
import contextlib, importlib.machinery, importlib.util, json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
N_, P_, D_, L_, U_ = "swg-noded", "swg-panel-server", "docker/swg-netctl-docker", "lib/common.sh", "update.sh"
PLANTS = {   # name: (section, file, anchor, replacement)
    "dkms":     ("[1]", N_, '""|amneziawg-dkms) :;;', '"") :;;'),
    "pinned":   ("[1]", N_, '&& newest "$t"; then', '&& newest ""; then'),
    "livepatch": ("[1]", N_, 'postinst.d/$p" ] || h=1; done', 'postinst.d/$p" ] || :; done'),
    "nohook":   ("[1]", N_, 'if [ -n "$k" ]; then if newest', 'if [ -n "$k$s" ]; then if newest'),
    "ctkernel": ("[1]", N_, '\n[ -z "$ct" ] || k=\n', '\n'),
    "lexsort":  ("[1]", N_, 'new="$(printf \'%s\\n\' "$new" "$k" | sort -V | tail -n 1)"', 'new="$(printf \'%s\\n\' "$new" "$k" | sort | tail -n 1)"'),
    "nixsame":  ("[1]", N_, '"$(readlink -f "$b/$l")" != "$(readlink -f "$c/$l")"', '"$b/$l" != "$c/$l"'),
    "copy":     ("[2]", D_, "# No kernel in it. Where a hook", "# Where a hook"),
    "always":   ("[3]", N_, 'if _REBOOT["at"] is None or now - _REBOOT["at"] >= every:', 'if True:'),
    "twohelp":  ("[3]", N_, '                    _REBOOT.update(at=time.monotonic(), v=_reboot_line(_rb))', '                    pass'),
    "nosock":   ("[3]", N_, 'if _host_sh_available() else None\n        if r is None', 'if True else None\n        if r is None'),
    "bootpersist": ("[4]", P_, 'e.get("boot_persist") is False and not e.get("down")', 'False and not e.get("down")'),
    "awgalone": ("[4]", P_, '    if not (isinstance(k, str) and _KREL_RE.fullmatch(k)):\n        return {"why": "system"}\n', '    k = k if isinstance(k, str) and _KREL_RE.fullmatch(k) else ""\n'),
    "alldown":  ("[4]", P_, '**({} if dp.get("fallback") else {"down": True})}', '"down": True}'),
    "working":  ("[4]", P_, '**({"reboot": _rbt} if online and not _work and', '**({"reboot": _rbt} if online and'),
    "stale":    ("[4]", P_, '**({"reboot": _rbt} if online and not _work and', '**({"reboot": _rbt} if not _work and'),
    "twice":    ("[5]", P_, 'any(n.get("reboot") or _boot_unsafe(', 'any(_boot_unsafe('),
    "silent":   ("[5]", P_, 'any(n.get("reboot") or _boot_unsafe(', 'any(True or _boot_unsafe('),
    "hostsafe": ("[5]", P_, ' or _boot_unsafe(snaps.get(n["id"]) or {}) for n in live)', ' for n in live)'),
    "hostwork": ("[5]", P_, 'if any(n.get("work") for n in here) or ', 'if '),
    "worklive": ("[5]", P_, 'any(n.get("work") for n in here)', 'any(n.get("work") for n in live)'),
    "gone":     ("[5]", P_, '_boot_unsafe(snaps.get(n["id"]) or {})', '_boot_unsafe(snaps[n["id"]])'),
    "again":    ("[5]", P_, 'time.sleep(300 if 0 < tries <= 12', 'time.sleep(300 if False'),
    "forever":  ("[5]", P_, 'time.sleep(300 if 0 < tries <= 12', 'time.sleep(300 if 0 < tries'),
    "asked":    ("[5]", P_, 'if verb != "reboot-facts":', 'if True:'),
    "runsit":   ("[6]", D_, '["/bin/sh", "-c", REBOOT_FACTS_SH]', '["/bin/sh", "-c", (args or [REBOOT_FACTS_SH])[0]]'),
    "termalways": ("[7]", L_, 'system) :;; *) return 0;; esac', 'system) :;; esac'),
    "keeps":    ("[3]", N_, '_REBOOT["at"] = now - every + min(every, REBOOT_RETRY)', '_REBOOT["v"] = None'),
    "retry":    ("[3]", N_, '_REBOOT["at"] = now - every + min(every, REBOOT_RETRY)', 'pass'),
    "awgoff":   ("[3]", N_, ' and not _awg_ko_for(_REBOOT["v"])', ''),
    "awggo":    ("[3]", N_, ' and not _awg_go_here())', ')'),
    "awgdark":  ("[4]", P_, 'rb.get("awg_off") and _awg_datapath(snap).get("needed")', 'False'),
    "awgnone":  ("[4]", P_, 'rb.get("awg_off") and _awg_datapath(snap).get("needed")', 'rb.get("awg_off")'),
    "termdark": ("[7]", L_, '! have amneziawg-go && ! _awg_ko_for "$k"; then return 0', 'false; then return 0'),
    "termawg":  ("[7]", L_, 'else lead=needed;', 'else'),
    "advice":   ("[7]", L_, '  [ -z "${STAYS_DOWN:-}" ] || drop=', '  : || drop='),
    "noenable": ("[7]", U_, 'DID_FAIL=yes; STAYS_DOWN="${STAYS_DOWN:+$STAYS_DOWN, }$n"; warn', 'DID_FAIL=yes; warn'),
    "failed":   ("[7]", U_, '_det="$(_sum_detect)"; _sum_restart "${_det##* }"', ':'),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
SECTION, FAILS = [""], []
def section(s):
    SECTION[0] = s; print(s, flush=True)
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:500]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))

SRC = {f: open(os.path.join(ROOT, f), encoding="utf-8").read() for f in (N_, P_, D_, L_, U_)}
for _n, (_s, _f, _o, _r) in PLANTS.items():
    if SRC[_f].count(_o) != 1:
        sys.exit("plant %s: its anchor is there %d times" % (_n, SRC[_f].count(_o)))
if MODE:
    _s, _f, _o, _r = PLANTS[MODE]; SRC[_f] = SRC[_f].replace(_o, _r)
TMP = tempfile.mkdtemp(prefix="restart-notice-")
os.environ["SWG_PANEL_FLEET"] = os.path.join(TMP, "none.json")
os.environ["SWG_PANEL_UNITS"] = "panel:swg-none.service"
os.environ["SWG_DOCKER_DIR"] = os.path.join(TMP, "dk")
def load(name, src):
    p = os.path.join(TMP, name + ".py"); open(p, "w", encoding="utf-8").write(src)
    shutil.copy(os.path.join(ROOT, "VERSION"), TMP)
    ld = importlib.machinery.SourceFileLoader(name, p); m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ld))
    with contextlib.suppress(SystemExit):
        ld.exec_module(m)
    return m

CUR, OLD, NEW, NEWER = "6.8.0-100-generic", "6.8.0-99-generic", "6.8.0-149-generic", "6.8.0-155-generic"
_seq = [0]
def root(kernels=(), marker=None, hook=False, ct=False, started=1000):
    """A made-up system: kernels with their image in /boot; marker None = none, else its package list ("" = a marker without a list);
    started: seconds since its start (negative = the images were there before it)."""
    _seq[0] += 1; r = os.path.join(TMP, "r%d" % _seq[0])
    def put(p, t=""):
        os.makedirs(os.path.dirname(r + p), exist_ok=True); open(r + p, "w").write(t)
    os.makedirs(r + "/run"); os.makedirs(r + "/lib/modules/6.8.0-200-nothing-in-boot")
    put("/proc/sys/kernel/osrelease", CUR + "\n"); put("/proc/stat", "cpu 1 2 3\nbtime %d\nprocesses 5\n" % (time.time() - started))
    for k in (CUR,) + tuple(kernels):
        os.makedirs(r + "/lib/modules/" + k); put("/boot/vmlinuz-" + k)
    if marker is not None:
        put("/run/reboot-required", "*** System restart required ***\n")
        if marker: put("/run/reboot-required.pkgs", marker)
    if hook: put("/etc/kernel/postinst.d/" + hook)
    if ct: put("/run/systemd/container", "lxc")
    return r
def nix(booted, now, same_mods=False):
    r = root()
    for name, (k, mod) in (("a", booted), ("b", now)):
        d = r + "/nix/" + name; os.makedirs(d + "/kernel-modules/lib/modules/" + k + "/extra"); open(d + "/kernel", "w").write(k)
        if mod: open(d + "/kernel-modules/lib/modules/" + k + "/extra/amneziawg.ko.xz", "w").write("")
    os.symlink(r + "/nix/a", r + "/run/booted-system"); os.symlink(r + "/nix/" + ("a" if same_mods else "b"), r + "/run/current-system")
    return r

try:
    N = load("noded", SRC[N_])
    def says(r):
        p = subprocess.run(["sh", "-c", N.REBOOT_FACTS_SH], capture_output=True, text=True, env=dict(os.environ, SWG_RB_ROOT=r))
        return p.stdout.strip() + (" rc=%d" % p.returncode if p.returncode else "") + (" stderr=" + p.stderr if p.stderr else "")

    section("[1] text")
    for label, r, want in (
            ("nothing waits", root(), ""),
            ("a kernel, as Ubuntu lists it", root([NEW], "linux-image-6.8.0-149-generic\nlinux-base\n", "update-notifier"), "kernel=" + NEW),
            ("…listed only as linux-base", root([NEW], "linux-base\n"), "kernel=" + NEW),
            ("the newest of several, by number", root([NEWER, OLD, NEW], "linux-base\n"), "kernel=" + NEWER),
            ("a kernel package, but no newer kernel (rebuilt under its own name)", root([OLD], "linux-base\n"), "system"),
            ("a library", root([], "libc6\n"), "system"),
            ("a library and a kernel: the kernel is named", root([NEW], "libc6\nlinux-base\n"), "kernel=" + NEW),
            ("the last line without its end", root([], "dbus"), "system"),
            ("a marker without a list", root([], ""), "system"),
            ("amneziawg-dkms alone: loading its module does as well", root([], "amneziawg-dkms\n"), ""),
            ("…beside a kernel that Livepatch covers", root([NEW], "amneziawg-dkms\n", "update-notifier"), ""),
            ("…beside a new kernel where no hook lists one", root([NEW], "amneziawg-dkms\n"), "kernel=" + NEW),
            ("a package that writes the marker itself, and a new kernel no hook lists", root([NEW], "dbus\n"), "kernel=" + NEW),
            ("…where a hook would have listed it", root([NEW], "dbus\n", "update-notifier"), "system"),
            ("…with a library", root([], "amneziawg-dkms\nlibc6\n"), "system"),
            ("no hook, a kernel put there since the start", root([NEW]), "kernel=" + NEW),
            ("no hook, the kernel was there before the start: the boot loader keeps the old one", root([NEW], started=-1000), ""),
            ("no hook, only an older kernel", root([OLD]), ""),
            ("a hook and no marker: Livepatch covers it", root([NEW], hook="unattended-upgrades"), ""),
            ("…the other hook", root([NEW], hook="update-notifier"), ""),
            ("a container of its own kind: a kernel is its host's", root([NEW], "linux-base\n", ct=True), ""),
            ("…without a marker", root([NEW], ct=True), ""),
            ("…a library is its own", root([], "libc6\n", ct=True), "system"),
            ("NixOS, nothing switched", nix((CUR, 0), (CUR, 0), True), ""),
            ("NixOS, a new kernel", nix((CUR, 0), (NEW, 0)), "kernel=" + NEW),
            ("NixOS, the same kernel with another set of modules", nix((CUR, 0), (CUR, 1)), "system")):
        got = says(r); check(label, got == want, "%r, wanted %r" % (got, want))

    section("[2] copies")
    P = load("panel", SRC[P_]); D = load("drainer", SRC[D_])
    T = N.REBOOT_FACTS_SH
    lib = os.path.join(TMP, "common.sh"); open(lib, "w").write(SRC[L_])
    sh = subprocess.run(["bash", "-c", '. "$1" >/dev/null 2>&1; restart_facts_text', "_", lib], capture_output=True, text=True).stdout
    check("panel", P.REBOOT_FACTS_SH == T); check("Docker helper", D.REBOOT_FACTS_SH == T); check("installers", sh == T, len(sh))

    section("[3] node")
    calls = []
    class R:
        def __init__(self, out, rc=0): self.stdout, self.returncode, self.stderr = out, rc, ""
    out = ["kernel=" + NEW + "\n"]
    N.run = lambda a, **kw: (calls.append(kw), R(out[0]))[1]
    ko, go = [True], [False]; N._awg_ko_for = lambda k: ko[0] and k == NEW; N._awg_go_here = lambda: go[0]
    N.NODE_KIND = "baremetal"
    def fresh(): N._REBOOT.update(at=None, v=None); calls.clear()
    fresh(); got = [N.reboot_facts(t) for t in (1000, 1005, 1299)]
    check("one sh in five minutes, the answer stands meanwhile", got == [{"kernel": NEW}] * 3 and len(calls) == 1, (got, len(calls)))
    check("the sync's memo of reads survives it", calls[0].get("read") is True, calls)
    out[0] = ""; check("after five minutes it is asked again, and is gone", N.reboot_facts(1301) is None and len(calls) == 2, len(calls))
    out[0] = "system"; fresh(); check("updates of the system: no kernel's name", N.reboot_facts(1) == {"kernel": ""})
    for bad in ("kernel=a b", "kernel=", "kernel=x; reboot", "nonsense", "system\nsystem"):
        out[0] = bad; fresh(); check("not an answer: %r" % bad, N.reboot_facts(1) is None)
    out[0] = "kernel=" + NEW; ko[0] = False; fresh(); check("a kernel with nothing for AmneziaWG to run on: said", N.reboot_facts(1) == {"kernel": NEW, "awg_off": True}, N.reboot_facts(1))
    go[0] = True; fresh(); check("…with amneziawg-go it runs", N.reboot_facts(1) == {"kernel": NEW}); go[0] = False
    out[0] = "system"; fresh(); check("…updates of the system change no kernel", N.reboot_facts(1) == {"kernel": ""})
    out[0] = "kernel=" + NEW; N.NODE_KIND = "docker"; N._host_sh_available = lambda: True; rc = [0]; N.host_sh = lambda cmd, **kw: (calls.append(cmd), R(out[0] if not rc[0] else "", rc[0]))[1]
    fresh(); check("…a Docker node brings its own", N.reboot_facts(1) == {"kernel": NEW}); ko[0] = True
    rc[0] = 125; got = [N.reboot_facts(t) for t in (21700, 21760)]
    check("Docker: no answer from the helper: the last one stands", got == [{"kernel": NEW}] * 2 and len(calls) == 2, (got, len(calls)))
    rc[0] = 0; out[0] = ""; got = [N.reboot_facts(t) for t in (23400, 23600)]; check("…and it is asked again after half an hour, not after six", got == [{"kernel": NEW}, None] and len(calls) == 3, (got, len(calls)))
    helpers = []; have = [True]
    N.NODE_KIND = "docker"; N._host_sh_available = lambda: have[0]
    def host_sh(cmd, **kw):
        helpers.append(cmd); return R("ID=debian\nVERSION_ID=12\n#swg-reboot\nkernel=%s\n" % NEW if "os-release" in cmd else "")
    N.host_sh = host_sh; fresh(); N._PLATFORM.update(done=False, id="", info={})
    pid = N._platform_detect()[0]; t0 = time.monotonic(); got = [N.reboot_facts(t0 + s) for s in (0, 5, 6 * 3600 - 60)]
    check("Docker: one helper answers both questions", pid == "debian" and got == [{"kernel": NEW}] * 3 and len(helpers) == 1, (pid, got, len(helpers)))
    check("…and the next runs six hours later", N.reboot_facts(t0 + 6 * 3600 + 60) is None and len(helpers) == 2, len(helpers))
    have[0] = False; fresh(); helpers.clear(); check("Docker without the socket: nothing is asked, nothing is said", N.reboot_facts(1) is None and not helpers, helpers)

    section("[4] page")
    HOSTN = os.uname().nodename
    awg = lambda **kw: {"datapath": {"awg": {"needed": True, "ok": False, "why": "reboot", "kernel": NEW, **kw}}}
    K = {"reboot": {"kernel": NEW}}; UP = {"meta": {}, "peers": []}
    for label, s, want in (
            ("nothing waits", {}, None), ("a kernel", K, {"why": "kernel", "kernel": NEW}), ("the system", {"reboot": {"kernel": ""}}, {"why": "system"}),
            ("AmneziaWG is slower until then: calm", {**K, **awg(fallback=True)}, {"why": "awg", "kernel": NEW}),
            ("AmneziaWG cannot come up until then: a warning", {**K, **awg(fallback=False)}, {"why": "awg", "kernel": NEW, "down": True}),
            ("a boot loader that keeps the old kernel: the module waits, the server does not", awg(fallback=True), None),
            ("…and with updates of the system the kernel is not promised", {"reboot": {"kernel": ""}, **awg(fallback=True)}, {"why": "system"}),
            ("a Secure Boot key: a restart alone does not help", {**K, **awg(why="key", fallback=True)}, {"why": "kernel", "kernel": NEW}),
            ("an interface that would not start again", {**K, "interfaces": {"awg0": UP, "awg1": {**UP, "boot_persist": False}}}, None),
            ("…that would", {**K, "interfaces": {"awg0": {**UP, "boot_persist": True}, "awg1": {**UP, "boot_persist": None}}}, {"why": "kernel", "kernel": NEW}),
            ("…stopped by the operator", {**K, "interfaces": {"awg0": {"stopped": True, "boot_persist": False}}}, {"why": "kernel", "kernel": NEW}),
            ("a kernel with nothing for AmneziaWG to run on: no advice to start it", {"reboot": {"kernel": NEW, "awg_off": True}, "datapath": {"awg": {"needed": True, "ok": True}}}, None),
            ("…on a node without AmneziaWG", {"reboot": {"kernel": NEW, "awg_off": True}}, {"why": "kernel", "kernel": NEW}),
            ("a name that is no kernel's", {"reboot": {"kernel": "x; rm"}}, {"why": "system"}), ("…a list", {"reboot": {"kernel": []}}, {"why": "system"}),
            ("a malformed report", {"reboot": "yes", "interfaces": 3}, None), ("…interfaces of another shape", {**K, "interfaces": ["a"]}, {"why": "kernel", "kernel": NEW})):
        try: got = P.reboot_of(s)
        except Exception as e: got = repr(e)
        check(label, got == want, got)
    def deps_of(nodes, snaps, age=5):
        d = os.path.join(TMP, "p"); os.makedirs(os.path.join(d, "stats"), exist_ok=True)
        np = os.path.join(d, "nodes.json"); rp = os.path.join(d, "users.json")
        json.dump(nodes, open(np, "w")); open(rp, "w").write("{}\n")
        deps = {"fleet": {"nodes_path": np, "roster_path": rp, "stats_dir": os.path.join(d, "stats")}, "host_proc_path": os.path.join(d, "hp"), "roster_path": rp,
                "stats_dir": os.path.join(d, "stats"), "panel_settings_path": os.path.join(d, "ps.json"), "panel_settings": {}, "nodes_path": np,
                "nodes": nodes, "node_snaps": snaps, "node_seen": {n: int(time.time()) - age for n in nodes}, "live_samples": {}, "now": lambda: int(time.time())}
        P.Handler.deps = deps; return deps
    P.PANEL_STARTED = 0
    def state(host="n1", age=5, snap=K, **rec):
        nodes = {"n1": {"id": "n1", "name": "n1", "links": {}, "ifaces": {}, **rec}}
        d = deps_of(nodes, {"n1": {"hostname": host, "kind": "baremetal", "noded_version": "t", "generated_at": int(time.time()) - age, "interfaces": {}, **snap}}, age)
        P._STATE_CACHE.clear() if hasattr(getattr(P, "_STATE_CACHE", None), "clear") else None
        code, r = P.api("GET", "/api/state", {}, {}, d); assert code == 200, r
        return r["data"], r["data"]["nodes"][0]
    P.host_reboot = lambda *a: None
    n = state()[1]; check("the node's record carries it, and it is no issue", n.get("reboot") == {"why": "kernel", "kernel": NEW} and not any("restart" in i for i in n["issues"]), n["issues"])
    check("nothing waits: no field", "reboot" not in state(snap={})[1])
    check("while the server is worked on: only the work's word", (lambda n: n.get("work") == "updating" and "reboot" not in n)(state(proc_status={"state": "updating", "at": int(time.time())})[1]))
    check("a silent server: nothing", "reboot" not in state(age=600)[1])
    n = state(snap={**K, "interfaces": {"awg1": {"boot_persist": False, "meta": {}, "peers": []}}})[1]
    check("an interface that would not start again: its own line says what to do first", "reboot" not in n and any("update this node to repair it" in i for i in n["issues"]), n["issues"])

    section("[5] host")
    P.host_reboot = lambda *a: {"why": "system"}
    check("no node on the panel's server: the Overview's line", state(host="elsewhere")[0].get("host_reboot") == {"why": "system"})
    check("a live node on it says it on its own page", "host_reboot" not in state(host=HOSTN)[0])
    check("…one that does not say it: the Overview does, with what drops", state(host=HOSTN, snap={})[0].get("host_reboot") == {"why": "system", "node": True}, state(host=HOSTN, snap={})[0].get("host_reboot"))
    check("…unless its interface would not start again", "host_reboot" not in state(host=HOSTN, snap={"interfaces": {"awg1": {"boot_persist": False, "meta": {}, "peers": []}}})[0])
    check("…nor while only that node is worked on", "host_reboot" not in state(host=HOSTN, snap={}, proc_status={"state": "updating", "at": int(time.time())})[0])
    check("…heard from or not", "host_reboot" not in state(host=HOSTN, age=120, snap={}, proc_status={"state": "updating", "at": int(time.time())})[0])
    real = P.sub_cert_health; P.sub_cert_health = lambda *a: (P.Handler.deps["node_snaps"].clear(), {})[1]   # its node is removed while the answer is put together
    try: got = state(host=HOSTN, snap={})[0].get("host_reboot")
    except Exception as e: got = repr(e)
    P.sub_cert_health = real; check("…one removed meanwhile spoils nothing", got == {"why": "system", "node": True}, got)
    check("…nor the Overview, when AmneziaWG would stay off after it", "host_reboot" not in state(host=HOSTN, snap={"reboot": {"kernel": NEW, "awg_off": True}, "datapath": {"awg": {"needed": True, "ok": True}}})[0])
    check("…a silent one cannot", state(host=HOSTN, age=600)[0].get("host_reboot") == {"why": "system"})
    P = load("panel2", SRC[P_]); q = os.path.join(TMP, "lib", "netctl"); os.makedirs(q + "/queue"); os.makedirs(q + "/status")
    deps = {"nodes_path": os.path.join(TMP, "lib", "nodes.json")}
    class Stop(Exception): pass
    def ask(answer, n=1):   # → what the panel knows, what it asked, the n waits
        def wait(deps, rid, timeout=0):
            req = json.load(open(os.path.join(q, "queue", rid + ".json"))); asked.append((req["verb"], req["args"])); return answer
        def nap(s):
            gaps.append(s)
            if len(gaps) == n: raise Stop()
        gaps, asked = [], []; P._netctl_wait = wait; real = P.time; P.IN_DOCKER = True
        class TM: sleep = staticmethod(nap); time = staticmethod(real.time); monotonic = staticmethod(real.monotonic); time_ns = staticmethod(real.time_ns)
        P.time = TM
        try: P._host_reboot_loop(deps)
        except Stop: pass
        finally: P.time = real
        return P.host_reboot(), asked, gaps
    got = ask((True, "kernel=" + NEW)); check("a Docker panel asks its helper, then six hours later", got == ({"why": "kernel", "kernel": NEW}, [("reboot-facts", [])], [21600]), got)
    check("…nothing waits is an answer too", ask((True, ""))[2] == [21600])
    check("…the question alone is not work on the server", P._NETCTL_ASKED[0] == 0.0, P._NETCTL_ASKED)
    check("…an older helper's sentence is no answer", ask((True, "no-op (reboot-facts handled in-container)"))[0] is None)
    got = ask((True, "no-op (reboot-facts handled in-container)"), 14)[2]; check("…so it asks again, every five minutes for an hour", got == [300] * 12 + [21600] * 2, got)
    for f in os.listdir(q + "/queue"): os.unlink(q + "/queue/" + f)
    os.rename(q + "/queue", q + "/later"); got = ask((True, "system")); check("…and when the helper is not installed yet", got[1:] == ([], [300]), got); os.rename(q + "/later", q + "/queue")
    check("…nobody took it: not left in the queue", ask((False, "timed out"))[0] is None and not os.listdir(q + "/queue"), os.listdir(q + "/queue"))

    section("[6] helper")
    os.environ["SWG_RB_ROOT"] = root([NEW], "linux-base\n")
    check("the answer is the line", D._handle("reboot-facts", []) == (True, "kernel=" + NEW), D._handle("reboot-facts", []))
    check("what a request carries is never run", D._handle("reboot-facts", ["echo system"]) == (True, "kernel=" + NEW), D._handle("reboot-facts", ["echo system"]))
    os.environ["SWG_RB_ROOT"] = root(); check("nothing waits: an empty answer", D._handle("reboot-facts", []) == (True, ""))

    section("[7] terminal")
    def term(r, nm="baremetal", awg=False, go=False, ko=True):
        src = ('set -euo pipefail; . "$1" >/dev/null 2>&1; BOLD=; RESET=; have(){ case "$1" in awg) %s;; amneziawg-go) %s;; *) return 0;; esac; }; '
               'awg_reboot_kernel(){ %s; }; _awg_ko_for(){ [ "$1" = %s ] && %s; }; _sum_restart "$2"; echo END') % (("true" if awg else "false"), ("true" if go else "false"), "printf x" if ko else "return 1", NEW, "true" if ko else "false")
        p = subprocess.run(["bash", "-c", src, "_", lib, nm], capture_output=True, text=True, env=dict(os.environ, SWG_RB_ROOT=r))
        return " ".join(p.stdout.split()) + p.stderr
    kr = root([NEW], "linux-base\n")
    check("nothing waits: no line", term(root()) == "END", term(root()))
    check("a kernel", term(kr) == "Restart recommended: a newer system kernel (%s) is installed and takes effect after a restart. Connections drop for a minute or two: sudo reboot END" % NEW, term(kr))
    check("AmneziaWG slower", "recommended: until then AmneziaWG runs slower" in term(kr, awg=True, go=True), term(kr, awg=True, go=True))
    check("AmneziaWG down", "needed: AmneziaWG interfaces can't come up until then" in term(kr, awg=True), term(kr, awg=True))
    check("…a Docker node's is not the host's business", "a newer system kernel" in term(kr, "docker", awg=True), term(kr, "docker", awg=True))
    check("a kernel with nothing for AmneziaWG to run on: no advice to start it", term(kr, awg=True, ko=False) == "END", term(kr, awg=True, ko=False))
    check("…with amneziawg-go: the line", term(kr, awg=True, go=True, ko=False).startswith("Restart recommended: a newer system kernel"), term(kr, awg=True, go=True, ko=False))
    check("…without AmneziaWG: the line", term(kr, ko=False).startswith("Restart recommended: a newer system kernel"), term(kr, ko=False))
    got = term(root([], "libc6\n"), ""); check("a server with only the panel", "system updates take effect after a restart. The panel and subscriptions are away" in got, got)
    end = [l for l in SRC[U_].splitlines() if l.startswith('if [ "$DID_FAIL" = yes ]')]
    def after(fail, dry="false"):
        src = 'set -euo pipefail; _sum_detect(){ printf "%s %s" "" baremetal; }; _sum_restart(){ echo "SAID $1"; }; DID_FAIL=' + fail + "; DRYRUN=" + dry + "\n" + "\n".join(end)
        p = subprocess.run(["bash", "-c", src], capture_output=True, text=True); return p.stdout.strip(), p.returncode
    check("a failed update has no summary, and says it all the same", after("yes") == ("SAID baremetal", 1), after("yes"))
    check("…a good one says it in its summary only", after("no") == ("", 0), after("no"))
    fn = SRC[U_][SRC[U_].index("\n_enable_managed_ifaces(){"):]; fn = fn[:fn.index("\n}\n") + 3]
    def enabling(rc, cat=0):   # an update that could (not) set awg0 to start with the server, then the summary's line
        src = ('set -euo pipefail; . "$1" >/dev/null 2>&1; BOLD=; RESET=; DRYRUN=false; DID_FAIL=no; DID_UPDATE=no; have(){ [ "$1" = systemctl ]; }; warn(){ :; }; ok(){ :; }; note(){ :; }; '
               'run(){ "$@"; }; python3(){ echo "awg0 awg"; }; systemctl(){ case "$1" in cat) return %d;; is-enabled) return 1;; enable) return %d;; esac; }; ' % (cat, rc)
               + fn + '_enable_managed_ifaces; _sum_restart ""; echo "END $DID_FAIL"')
        p = subprocess.run(["bash", "-c", src, "_", lib], capture_output=True, text=True, env=dict(os.environ, SWG_RB_ROOT=kr)); return " ".join(p.stdout.split()) + p.stderr
    first = "First see the warning above: awg0 would stay down after it. "
    check("an interface that could not be set to start with the server: the line says it would stay down", enabling(1).startswith("Restart recommended: ") and first in enabling(1) and enabling(1).endswith("END yes"), enabling(1))
    check("…the same when its unit is missing", first in enabling(0, 1), enabling(0, 1))
    check("…one that could: the line as always", enabling(0).startswith("Restart recommended: ") and "First" not in enabling(0) and enabling(0).endswith("END no"), enabling(0))
finally:
    shutil.rmtree(TMP, ignore_errors=True)

if MODE:
    hit = [n for s, n in FAILS if s.startswith(PLANTS[MODE][0])]
    print("\nperturb %s: %s" % (MODE, ("caught by %s: %s" % (PLANTS[MODE][0], hit[0])) if hit else "NOT caught by " + PLANTS[MODE][0]))
    sys.exit(0 if hit else 1)
print("\n%s" % ("ALL PASS" if not FAILS else "%d FAIL(S)" % len(FAILS)))
sys.exit(1 if FAILS else 0)