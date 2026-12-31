"""Self-test — swg-sub in a container gives up root: it starts as root there, and root reads every secret the panel keeps beside what
swg-sub needs. And the panel keeps what swg-sub needs readable for its group, and what it does not need for itself.

Run: python3 tests/sub_root_selftest.py      (0 = pass)
     --perturb <name>   plants one regression (PLANTS) and expects RED
"""
import contextlib, importlib.machinery, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
R = lambda n: open(os.path.join(HERE, "..", n), encoding="utf-8").read()
FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:600]) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


PLANTS = {
    "stay": ("sub", "    if os.geteuid() != 0:\n        return True\n", "    return True\n"),
    "look": ("sub", "        if r.returncode or r.stdout:\n", "        if False:\n"),
    "again": ("sub", "    if isinstance(got, str):\n        threading", "    if False:\n        threading"),
    "all": ("sub", '*(state.snap_path(nid, cfg) for nid, cfg in state.nodes().items() if isinstance(cfg, dict))]', '*glob.glob(os.path.join(state.stats_dir, "*.json"))]'),
    "groups": ("sub", "gids = sorted({0, *(os.stat(p).st_gid for p in need)})", "gids = [os.stat(state.roster_path).st_gid]"),
    "order": ("sub", "        os.setgroups(gids)\n", "        os.setresuid(_NOBODY, _NOBODY, _NOBODY); os.setgroups(gids)\n"),
    "key": ("sub", "    need = [*more, FLEET_PATH", "    need = [FLEET_PATH"),
    "mode": ("sub", "st.st_mtime_ns, st.st_mode))", "st.st_mtime_ns))"),
    "keymode": ("entry", '[ -f "$SK" ] && chmod 640 "$SK"', '[ -f "$SK" ] && chmod 600 "$SK"'),
    "saved": ("panel", 'load_critical(path, {}, mode=0o640))', "load_critical(path, {}))"),
    "events": ("panel", "    return os.open(path, flags, 0o600) ", "    return os.open(path, flags, 0o644) "),
    "start": ("panel", '_sub_escrow_path(deps), events_path(deps.get("roster_path") or "")):', "_sub_escrow_path(deps)):"),
    "log": ("panel", 'os.chmod(os.path.dirname(PANEL_LOG_FILE["path"]), 0o700)', "pass"),
    "oldhelper": ("panel", '    if got[0] and IN_DOCKER and service == "sub":', '    if False:'),
    "restored": ("panel", '            _netctl_enqueue(deps, "reload", ["sub"])        # again', '            pass        # again'),
    "startsit": ("panel", '            _netctl_enqueue(deps, "reload", ["sub"])        # again', '            _netctl_enqueue(deps, "restart", ["sub"])        # again'),
    "outside": ("helper", '_compose("exec", "-T", svc, "sh", "-c", "kill -HUP 1")', '_compose("kill", "-s", "HUP", svc)'),
    "place": ("nix", '        "d ${etcDir}/tls 0700 root root -"\n', ""),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
TXT = {"sub": R("swg-sub"), "panel": R("swg-panel-server"), "nix": R("nix/modules/panel.nix"), "entry": R("docker/entrypoint.sh"), "helper": R("docker/swg-netctl-docker")}
if MODE:
    where, old, new = PLANTS[MODE]
    assert TXT[where].count(old) == 1, "anchor lost"
    TXT[where] = TXT[where].replace(old, new)
sub, panel, nix, entry, helper_ = (TXT[k] for k in ("sub", "panel", "nix", "entry", "helper"))

T = tempfile.mkdtemp(prefix="swg-root-")


def load(name, text):
    p = os.path.join(T, name)
    open(p, "w", encoding="utf-8").write(text)
    ld = importlib.machinery.SourceFileLoader(name.replace("-", "_"), p)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld))
    ld.exec_module(m)
    return m


os.environ["SWG_NO_REEXEC"] = "1"
S = load("swg-sub", sub)
st, ws = T + "/state", T + "/stats"
os.makedirs(st + "/subs/blobs"); os.makedirs(ws)
S.FLEET_PATH = T + "/fleet.json"


def put(p, d, mode=0o640):
    with contextlib.suppress(FileNotFoundError):
        os.unlink(p)
    json.dump(d, open(p, "w")); os.chmod(p, mode)


FL = {"roster_path": st + "/users.json", "nodes_path": st + "/nodes.json", "stats_dir": ws}
put(S.FLEET_PATH, FL, 0o644); put(FL["roster_path"], {"users": {}}); put(FL["nodes_path"], {"n1": {}, "n2": {"stats_file": "stats-two.json"}, "note": "no node"})
for n in ("serve", "users"):
    put(st + "/subs/%s.json" % n, {})
put(st + "/subs/blobs/u1.json", {}); put(ws + "/stats-n1.json", {}); put(ws + "/stats-two.json", {})
put(ws + "/presence-index.json", {}, 0); put(ws + "/stats-gone.json", {}, 0); put(st + "/session.key", {}, 0)      # never read by it
did, asked, said, own = [], [], [], os.getgid()
real_run, real_stat = subprocess.run, os.stat
gid_of = {}                                         # {path: a group of its own}


class Os:
    """swg-sub's os, as root's: what it asks for is noted; nothing of it happens."""
    def __getattr__(self, n):
        return getattr(os, n)
    uid = 0

    def geteuid(self):
        return self.uid

    def stat(self, p, *a, **k):
        r = real_stat(p, *a, **k)
        return types.SimpleNamespace(st_gid=gid_of.get(p, r.st_gid), st_mtime=r.st_mtime, st_size=r.st_size, st_ino=r.st_ino, st_mtime_ns=r.st_mtime_ns, st_mode=r.st_mode, st_dev=r.st_dev)

    def setgroups(self, g):
        did.append(("groups", list(g)))

    def setresgid(self, *g):
        did.append(("gid", *g))

    def setresuid(self, *u):
        did.append(("uid", *u)); self.uid = u[1]


refuse = [None]


def run(cmd, **k):
    asked.append({x: k.pop(x) for x in ("user", "group", "extra_groups")})
    if refuse[0]:
        raise refuse[0]
    return real_run(cmd, **k)                       # the look itself runs for real, as this user


S.os = Os()
S.subprocess = types.SimpleNamespace(run=run, SubprocessError=subprocess.SubprocessError)
S.log = lambda prio, msg, *a: said.append(msg % a if a else msg)
S._ROOT_RETRY_S = 0.05
state = S.State(FL)


def start(wait=0.0):
    did.clear(); asked.clear(); said.clear(); S.os.uid = 0
    S._give_up_root(state)
    now = list(did)
    end = time.time() + wait
    while time.time() < end and not did:
        time.sleep(0.02)
    return now


print("swg-sub, started as root")
got = start()
N = 65534
check("it becomes nobody, and says nothing", got and got[-1] == ("uid", N, N, N) and ("gid", N, N, N) in got and not said, (got, said))
check("…the groups first: they cannot be changed after", [x[0] for x in got] == ["groups", "gid", "uid"], got)
check("…having tried as that user whether its files stay readable", asked and asked[0]["user"] == N and asked[0]["group"] == N and [("groups", asked[0]["extra_groups"])] == got[:1], (asked, got))
check("root's group stays, the panel saves with it", got and 0 in got[0][1], got)
gid_of.update({FL["roster_path"]: 0, st: 990, st + "/subs": 991, st + "/subs/blobs/u1.json": 992})
got = start()
check("so do the groups of a folder moved over from another server, the list in it saved anew or not", got and {0, 990, 991, 992} <= set(got[0][1]), got)
gid_of.clear()
os.chmod(FL["nodes_path"], 0)
got = start()
check("a file it needs is still closed: it goes on as root, says once which", not got and len(said) == 1 and "nodes.json" in said[0] and "root" in said[0], (got, said))
time.sleep(0.3)
check("…says it no second time, and stays so while the file is closed", not did and len(said) == 1, (did, said))
os.chmod(FL["nodes_path"], 0o640)
end = time.time() + 5
while time.time() < end and not (did and did[-1][0] == "uid" and len(said) == 2):
    time.sleep(0.02)
check("…and gives root up once the panel has put the mode right, nobody having started it anew", did and did[-1] == ("uid", N, N, N) and len(said) == 2, (did, said))
refuse[0] = PermissionError(1, "Operation not permitted")
got = start(0.3)
check("a container that may not change its user: it goes on, says so once, asks no more", not did and len(said) == 1 and len(asked) == 1, (did, said, len(asked)))
refuse[0] = None
did.clear(); asked.clear(); S.os.uid = 990
S._give_up_root(state)
check("without a container it has its own user and nothing changes", not did and not asked and not said[1:], (did, asked))
m = sub[sub.index("\ndef main():"):]
check("it is done before anybody is answered, and after port and certificate are taken", m.index("load_cert_chain") < m.index("_give_up_root(state") < m.index("serve_forever()"))

print("its certificate")
import textwrap
key = T + "/key.pem"; open(key, "w").write("k"); os.chmod(key, 0)
did.clear(); asked.clear(); said.clear(); S.os.uid = 0
S._give_up_root(state, [key])
check("a key only root may read keeps it root: it could not load the next one", not did and len(said) == 1 and "key.pem" in said[0], (did, said))
os.chmod(key, 0o640)
end = time.time() + 5
while time.time() < end and not did:
    time.sleep(0.02)
check("…until the panel has opened it for its group", did and did[-1] == ("uid", N, N, N), did)
check("it asks so for its certificate and its page", 'for p in (cert, key) if p] + [os.path.join(WEB_DIR, "sub.html")])' in m)
fn = lambda a, b: textwrap.dedent(re.search(r"^    def %s\(.*?(?=^    %s)" % (a, b), sub, re.S | re.M).group(0))
ns = {"os": os, "cert": key, "key": key}
exec(fn("_cert_sig", "_seen = "), ns)
a_ = ns["_cert_sig"](); os.chmod(key, 0o600)
check("a key that was closed is tried again once it is open", a_ != ns["_cert_sig"]())
check("a renewal never ends it: Docker does not start a container again that it once sent a signal", "_exit" not in fn("_swap_cert", "def _watch_cert") and "keeping old cert" in fn("_swap_cert", "def _watch_cert"))
check("in Docker the panel leaves the page's own key readable for its group", len(re.findall(r'chmod 640 "\$SK(?:\.new)?"', entry)) == 3 and not re.search(r'chmod 600 "\$SK', entry))

print("the panel")
P = load("swg-panel-server", panel)
P.log = lambda *a: None
mode = lambda p: oct(os.stat(p).st_mode & 0o777)
P.SUB_CERT_PATH = T + "/page/fullchain.pem"; pk = T + "/page/key.pem"; os.makedirs(T + "/page"); did_ = []; open(pk, "w").write("k")
P._netctl_enqueue = lambda deps, verb, args: did_.append((verb, list(args))) or "rid"
P._netctl_wait = lambda deps, rid, t: (os.chmod(pk, 0o600), (helper, "said"))[1]     # what the helper on the host did before 1.8.14
def placed(docker, svc, ok=True):
    global helper
    helper, P.IN_DOCKER = ok, docker
    return P._place_cert({}, svc, "sub.example"), mode(pk)
got = [placed(True, "sub"), placed(False, "sub"), placed(True, "panel"), placed(True, "sub", False)]
check("a certificate placed by an older helper on the Docker host: its key is opened for swg-sub's group, only there", got == [((True, "said"), "0o640"), ((True, "said"), "0o600"), ((True, "said"), "0o600"), ((False, "said"), "0o600")], got)
H = load("swg-netctl-docker", helper_); ran = []; H._compose = lambda *a: ran.append(a) or (True, "")
got = [H._handle("reload", [x])[0] for x in ("sub", "panel", "other")]
check("a reload is sent from inside the container: after a signal from outside Docker takes it for one stopped by hand, and does not start it after a crash or a reboot", got == [True, True, False]
      and ran == [("exec", "-T", s, "sh", "-c", "kill -HUP 1") for s in ("swg-sub", "swg-panel")], (got, ran))
rs = T + "/rs"; os.makedirs(rs + "/restore"); D_ = {"nodes_path": rs + "/nodes.json", "roster_path": rs + "/users.json"}
def after(docker, last):
    did_.clear(); P.IN_DOCKER = docker
    if last is not None: json.dump(last, open(P._restore_dir(D_, "last.json"), "w"))
    P._restore_served(D_)
    return list(did_)
one = [("reload", ["sub"])]
got = [after(True, {"made": 1}), after(True, None), after(True, {"made": 1, "undo": True}), after(False, {"made": 1})]
check("a restore in Docker: swg-sub is told once to read the page's address again, never restarted: that starts one the operator stopped; an undone one too", got == [one, [], one, []], got)
P.IN_DOCKER = False
old = os.umask(0o022)
for n, read in (("users.json", P.roster_load), ("nodes.json", P.nodes_load)):
    p = T + "/crit/" + n
    os.makedirs(T + "/crit", exist_ok=True)
    open(p, "w").write("{ broken"); json.dump({"users": {}, "peers": {}} if n == "users.json" else {"n1": {"name": "n1"}}, open(p + ".bak.1", "w"))
    read(p)
    check("%s put back from its backup stays readable for swg-sub's group" % n, mode(p) == "0o640", mode(p))
ros = T + "/ev/users.json"
P.ev_append(ros, "user", "u1", "Created user", "anna")
e = P.events_path(ros)
check("the activity history is the panel's alone", mode(e) == "0o600", mode(e))
P.ev_append(ros, "user", "u2", "Created user", "vera")
P.ev_delete(ros, P.ev_read(ros)[0][0]["eid"])
check("…also after a line was removed", mode(e) == "0o600" and P.ev_read(ros)[1] == 1, (mode(e), P.ev_read(ros)[1]))
P.EVENTS_TRIM_BYTES = 10
P.ev_append(ros, "user", "u3", "Created user", "olga")
check("…and after it was cut to its length", mode(e) == "0o600" and P.ev_read(ros)[1] == 2, (mode(e), P.ev_read(ros)[1]))
os.chmod(e, 0o644)
P.normalize_sub_perms({"roster_path": ros, "nodes_path": T + "/ev/nodes.json"})
check("one an older panel wrote is closed at the start", mode(e) == "0o600", mode(e))
os.umask(old)
i = panel.index('        PANEL_LOG_FILE["path"] = os.path.join(os.path.dirname(nodes_path)')
j = panel.index("    # The fleet's log level before anything below logs", i)
os.makedirs(T + "/ev/log", exist_ok=True); os.chmod(T + "/ev/log", 0o755)
exec(textwrap.dedent(panel[i:j]), {"PANEL_LOG_FILE": {}, "os": os, "contextlib": contextlib, "nodes_path": T + "/ev/nodes.json"})
check("the panel's log in a container is the panel's alone, the folder the container's start made included", mode(T + "/ev/log") == "0o700", mode(T + "/ev/log"))
c = nix[nix.index("virtualisation.oci-containers.containers.swg-sub = "):]; c = c[:c.index("    })\n")]
over = [x.replace("/etc/swg-panel", "${etcDir}").replace("/var/lib/swg-panel", "${stateDir}") for x in re.findall(r'"(?:/dev/null:|--tmpfs=)([^":]+)', c)]
made = nix[nix.index("systemd.tmpfiles.rules = ["):]; made = re.findall(r'"[df] (\S+) ', made[:made.index("      ]")])
seeded = ["${etcDir}/auth", "${stateDir}/panel-settings.json"]           # by the two units that run before the containers
check("on NixOS every place swg-sub's container has a mount over is made before it starts", len(over) == 8 and set(over) <= {*made, *seeded}, sorted(set(over) - {*made, *seeded}))
shutil.rmtree(T, ignore_errors=True)
print("\n%s" % ("FAILED: " + ", ".join(FAILS) if FAILS else "ok"))
sys.stdout.flush()
os._exit(1 if FAILS else 0)
