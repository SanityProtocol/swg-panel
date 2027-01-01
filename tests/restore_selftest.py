"""Self-test — PUTTING A BACKUP BACK: what comes back, what must not, that a cut at any step ends in the old state or the
new and never a mix, that a panel which cannot start with the copy returns to what it was, and the way back.
Part 1 drives the panel's functions on a state dir made here; part 2 restores through a running panel on 127.0.0.1.

Run: python3 tests/restore_selftest.py      (0 = pass)
     --perturb        the swap does not look at what an earlier, cut-off start has done: a file is lost, red
     --perturb-exit   an exit made since the copy is not kept: red
     --perturb-token  the copy's token hash replaces the node's present one: red
     --perturb-take   nothing is taken in from a node's first report: red
     --perturb-again  a blocked device that would work again is listed as a mere change: red
     --perturb-mrtt   an MRTT calls setup made since the copy is not carried over: red
     --perturb-ask    the node is told to remove its setup while the panel has not got it: red
     --perturb-live   a brought name is live only after its next green check: red
     --perturb-back   a node that is back may still have exits listed by whoami: red
     --perturb-gone   a device the owner agreed to lose is taken in again: red
     --perturb-bare   an exit found without its config is not sent, and its node destroys it: red
     --perturb-pair   a failover node's own exits are not kept: red
     --perturb-stop   a stopped interface's first report counts as its list of devices: red
     --perturb-wait   a removal that waited when the copy was made is sent again: red
     --make-sample    writes tests/fixtures/backup-1814*.swgbackup anew: only while 1.8.14 is not released
     --perturb-ports  ports that would open or close are not named: red
     --perturb-shut   a blocked device's port counts as open: red
     --perturb-led    ports closed on a node the owner was shown are told a second time: red
     --perturb-said   what the webhooks said last is taken from the copy: red
     --perturb-key    a one-time field of a node's record is not among those a restore drops: red
     --perturb-address, --perturb-update, --perturb-transfer
                      a restore starts while one of these is under way: red
     --perturb-app, --perturb-handed, --perturb-lone  a change from the app, a node handed over, or a post with its own lock is taken then: red
     --perturb-going  an owner's change is taken between the yes and the new start: red
"""
import hashlib, http.cookiejar, importlib.machinery, importlib.util, json, os, re, shutil, signal, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.abspath(os.environ.get("SWG_PANEL_SERVER") or os.path.join(HERE, "..", "swg-panel-server"))
for k in list(os.environ):
    if k.lower() in ("http_proxy", "https_proxy", "all_proxy"):
        os.environ.pop(k)
FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


src = open(PANEL, encoding="utf-8").read()
for flag, old, new in (
        ("--perturb", "if os.path.lexists(live) and (os.path.lexists(s) or unit not in names):", "if os.path.lexists(live):"),
        ("--perturb-exit", "exits += [dict(x, enabled=False, kept=\"found\") for x in", "[dict(x, enabled=False) for x in"),
        ("--perturb-token", "if have.get(k):\n                    rec[k] = have[k]", "if have.get(k):\n                    pass"),
        ("--perturb-take", "    if not op or not isinstance(snap.get(\"interfaces\"), dict) or nid not in op.get(\"nodes\", (nid,)):", "    if True:"),
        ("--perturb-again", "if i in again or i not in pa and", "if i not in pa and"),
        ("--perturb-mrtt", "if isinstance(cur, dict):\n                rec[\"mrtt_srv\"] = cur", "if False:\n                pass"),
        ("--perturb-ask", "if hold and nid not in (op.get(\"led\") or ()) and nid not in (op.get(\"brought\") or ()):", "if False:"),
        ("--perturb-live", 'dom[0] if c.get("ready") is True else ""', '""'),
        ("--perturb-back", 'if op and nid not in op["back"] and nid in nodes', "if op and nid in nodes"),
        ("--perturb-gone", "if no_ctrl(c) and not restore_agreed(deps, nid, ifn, c) and not", "if no_ctrl(c) and not"),
        ("--perturb-bare", "and (not fo_exit_unfilled(x) or exit_kept_bare(x))", "and not fo_exit_unfilled(x)"),
        ("--perturb-pair", 'elif bx.get("kept") and (xid in a_ids or bx["kept"] != "listed"):', "elif False:"),
        ("--perturb-stop", '            and not r.get("stopped") and not r.get("down")\n', ""),
        ("--perturb-wait", "            rec.pop(k, None)\n            left = {n: v for", "            left = {n: v for"),
        ("--perturb-ports", 'row("ports", len(fa), len(fb), shut=[fn(a_ros, a_nodes, fa, k) for k in fa if k not in fb and k[0] in b_nodes],', 'row("ports", len(fa), len(fb), shut=[],'),
        ("--perturb-shut", "if isinstance(p, dict) and not dead(r, p)\n                for x in forward_rows(p)", "if isinstance(p, dict)\n                for x in forward_rows(p)"),
        ("--perturb-led", "list) and not led else []", "list) else []"),
        ("--perturb-said", 'for k in ("offline_said", *_RESTORE_OWN) if isinstance(have, dict) else ("offline_said",):', "for k in ():"),
        ("--perturb-key", '"proc_status", "proc_at",', '"proc_status",'),
        ("--perturb-address", 'if _access_cooldown()[0] > 0 or st in ("issuing", "applying"):', "if False:"),
        ("--perturb-update", "if host_work(deps) in PROC_INPROGRESS:", "if False:"),
        ("--perturb-transfer", 'if isinstance(c, dict) and (c.get("transfer") or {}).get("state") == "pending":', "if False:"),
        ("--perturb-app", 'try again in a minute") if _restore_going()', 'try again in a minute") if False'),
        ("--perturb-handed", "            if _restore_going():                            # the other panel", "            if False:                            # the other panel"),
        ("--perturb-lone", "(path in _SELF_LOCKING_POST and _restore_going()) or api(", "api("),
        ("--perturb-going", 'code, obj = _restore_going() or api("POST", path, {}, bodyobj, self.deps)', 'code, obj = api("POST", path, {}, bodyobj, self.deps)')):
    if flag in sys.argv:
        assert src.count(old) == 1, "anchor lost: " + flag
        src = src.replace(old, new)
T = tempfile.mkdtemp(prefix="swg-restore-")
mod = os.path.join(T, "swg-panel-server")
open(mod, "w", encoding="utf-8").write(src)
os.chmod(mod, 0o755)
spec = importlib.util.spec_from_loader("panel", importlib.machinery.SourceFileLoader("panel", mod))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
J = lambda p: json.load(open(p))
PW = "correct horse 7"


def peer(name, uid, key, ip, node="n1", **kw):
    return {"title": name, "user_id": uid, "pubkey": key, "psk": "", "targets": [{"node": node, "iface": "awg0", "ip": ip, "type": "awg"}], **kw}


def port(n, to_port=80, proto="tcp", node="n1"):
    return {"node": node, "port": n, "proto": proto, "iface": "", "to": "", "to_port": to_port, "src": "any"}


def state(d, after):
    """The panel at the time of the copy; `after`: as the owner went on working since."""
    ros = {"version": 1, "users": {"u1": {"name": "Anna"}, "u2": {"name": "Boris"}},
           "peers": {"p1": peer("phone", "u1", "K1" * 20, "10.8.0.2"), "p2": peer("laptop", "u2", "K2" * 20, "10.8.0.3"), "p3": peer("tv", "u2", "K3" * 20, "10.8.0.4")}}
    nodes = {"n1": {"id": "n1", "name": "msk", "token_sha": "old", "token_hash": "oldh", "ifaces": {"awg0": {"mtu": 1280, "_synced": {"mtu": 1280}}}, "restart": {"awg0": 5},
                    "exits": [{"id": "x1", "label": "warp", "device": "wx1", "producer": "imported"}]},
             "n2": {"id": "n2", "name": "hel", "token_sha": hashlib.sha256(b"tok-n2").hexdigest(), "token_hash": "h2h", "ifaces": {}}}
    ros["peers"]["p1"]["forwards"] = [port(8080), port(5000, proto="udp")]
    ros["peers"]["p2"]["forwards"] = [port(6000)]
    nodes["n1"].update(offline_said=5, turn_auto=["vk-old"])
    ps = {"access": {"panel": {"url": "https://old.example"}}, "api": {"token": "oldtoken"}, "expiry_warn_days": 3}
    if after:
        ros["users"]["u3"] = {"name": "Vera"}
        ros["peers"].pop("p3")
        ros["peers"]["p1"]["pubkey"] = "K9" * 20
        ros["peers"]["p2"]["disabled"] = True
        ros["peers"]["p4"] = peer("tablet", "u3", "K4" * 20, "10.8.0.5")
        nodes["n1"].update(token_sha="new", token_hash="newh")
        nodes["n1"]["exits"].append({"id": "x2", "label": "warp2", "device": "wx2", "producer": "imported"})
        nodes["n3"] = {"id": "n3", "name": "ams", "token_sha": "h3", "token_hash": "h3h", "ifaces": {}}
        ros["peers"]["p1"]["forwards"] = [port(8080, 81), port(7000)]                      # one changed since, one opened, one closed
        ros["peers"]["p4"]["targets"].append({"node": "n3", "iface": "awg0", "ip": "10.8.0.5", "type": "awg"})
        ros["peers"]["p4"]["forwards"] = [port(1111, node="n3")]
        nodes["n1"].pop("offline_said"); nodes["n1"]["turn_auto"] = ["vk-new"]
        nodes["n2"]["offline_said"] = 7
        ps.update(access={"panel": {"url": "https://new.example"}}, api={"token": "newtoken"}, expiry_warn_days=5)
    for n, v in {"users.json": ros, "nodes.json": nodes, "panel-settings.json": ps, "subs/vault.json": {"salt": "s"}, "subs/blobs/u1.json": {"c": 1},
                 **({"subs/blobs/u3.json": {"c": 3}, "turn-ips.json": {}} if after else {"turn-holds.json": {"n1|csqtt": {}}})}.items():
        os.makedirs(os.path.dirname(os.path.join(d, n)), exist_ok=True)
        with open(os.path.join(d, n), "w") as f:
            json.dump(v, f)


def deps_of(d):
    return {"nodes_path": d + "/nodes.json", "roster_path": d + "/users.json", "panel_settings_path": d + "/panel-settings.json", "sub_dir": d + "/subs", "fleet": {}, "auth": None}


def tree(d):
    out = {}
    for u, live in P._restore_units(deps_of(d)):
        for root, _x, names in (os.walk(live) if os.path.isdir(live) else [(os.path.dirname(live), 0, [os.path.basename(live)] if os.path.exists(live) else [])]):
            for n in names:
                out[os.path.relpath(os.path.join(root, n), d)] = open(os.path.join(root, n), "rb").read()
    return out


# a copy of every part, made by 1.8.14 and kept in tests/fixtures, open and with a password. A later version opens it as it is: when
# this goes red, the reader is wrong, never the file
SAMPLE = [(os.path.join(HERE, "fixtures", n), pw) for n, pw in (("backup-1814.swgbackup", ""), ("backup-1814-password.swgbackup", PW))]
PARTS = {"events.jsonl": '{"t": 1, "kind": "panel", "id": "x", "what": "Opened a port"}\n', "turn-roster.json": "{}", "mrtt-version.json": "{}", "turn-ips.json": "{}",
         "nodes-seen.json": '{"n1": {"node_ips": ["192.0.2.1"], "interfaces": {}, "wdtt": [], "csqtt": [], "turn_proxies": []}}', "subs/escrow.json": "{}", "subs/users.json": "{}",
         "configs/" + "ab" * 32 + ".conf": "[Interface]\n", "history/index.json": '{"slots": [{"pid": "p1", "owner": "u1", "name": "phone", "on": 1}]}', "history/base.bin": "B" * 64,
         "history/day-2026-12.bin": "D" * 64}
if "--make-sample" in sys.argv:
    state(os.path.join(T, "m"), False)
    for n, t in PARTS.items():
        os.makedirs(os.path.dirname(os.path.join(T, "m", n)), exist_ok=True)
        open(os.path.join(T, "m", n), "w").write(t)
    P.backup_make(deps_of(os.path.join(T, "m")), SAMPLE[0][0] + ".new")
    P.backup_lock_file(SAMPLE[0][0] + ".new", SAMPLE[1][0], SAMPLE[1][1])
    os.rename(SAMPLE[0][0] + ".new", SAMPLE[0][0])
    shutil.rmtree(T, ignore_errors=True)
    sys.exit(0)
for path, pw in SAMPLE:
    d = os.path.join(T, "sample" + str(len(pw)))
    os.makedirs(d)
    for n, t in (("users.json", '{"version": 1, "users": {}, "peers": {}}'), ("nodes.json", "{}"), ("panel-settings.json", "{}")):
        open(os.path.join(d, n), "w").write(t)
    try:
        P._restore_check(deps_of(d), path, pw)
        v = {r["k"]: r for r in P._restore_shown(deps_of(d))[0]["rows"]}
        P._restore_ready(deps_of(d), {"made": 1}, False, False)
        P.restore_at_start(deps_of(d))
        got, n = {k: b.decode() for k, b in tree(d).items()}, json.loads(tree(d)["nodes.json"])["n1"]
        rows = [(r["port"], r["proto"], r["to_port"]) for p in json.loads(got["users.json"])["peers"].values() for r in p.get("forwards") or []]
        ok = (all(got.get(k) == t for k, t in PARTS.items()) and {"subs/vault.json", "subs/blobs/u1.json", "turn-holds.json"} <= set(got)
              and v["devices"]["back"]["names"] == ["Anna / phone", "Boris / laptop", "Boris / tv"] and v["ports"]["open"]["n"] == 3
              and sorted(rows) == [(5000, "udp", 80), (6000, "tcp", 80), (8080, "tcp", 80)] and n["token_sha"] == "old" and "offline_said" not in n and n["turn_auto"] == ["vk-old"])
    except Exception as e:
        ok, got = False, repr(e)
    check("the kept copy of 1.8.14 comes back whole on an empty panel" + (", with its password" if pw else ""), ok, got if isinstance(got, str) else sorted(got))

S = os.path.join(T, "s")
state(S, False)
copy = os.path.join(T, "copy")
P.backup_make(deps_of(S), copy)
locked = os.path.join(T, "locked")
P.backup_lock_file(copy, locked, PW)
shutil.rmtree(S)
state(S, True)
D = deps_of(S)
before = tree(S)
try:
    P._restore_check(D, locked, PW)
    ok = ""
except Exception as e:
    ok = repr(e)
check("a copy with a password is opened, unpacked and loads", ok == "", ok)
check("looking changes nothing", tree(S) == before)
view, h, vault = P._restore_shown(D)
row = {r["k"]: r for r in view["rows"]}
names = lambda k, l: (row[k].get(l) or {}).get("names")
check("who loses access is named: the new device, and the one whose key changed", names("devices", "lost") == ["Anna / phone", "Vera / tablet"], row["devices"])
check("who gets access again is named: the device deleted since, and the one blocked since", names("devices", "back") == ["Boris / laptop", "Boris / tv"], row["devices"])
check("neither is only a change", not set(names("devices", "changed") or ()) & {"Boris / laptop", "Boris / tv"}, row["devices"])
check("a node connected since goes on without this panel", names("nodes", "left") == ["ams"], row["nodes"])
check("an exit made since stays, switched off", names("exits", "off") == ["msk / warp2"], row["exits"])
check("a port opened since is said to close; not one on a node that goes on without this panel", names("ports", "shut") == ["msk 7000 (Anna / phone)"], row["ports"])
check("a port that would open again is named: closed since, or its device blocked since", names("ports", "open") == ["msk 5000 (Anna / phone)", "msk 6000 (Boris / laptop)"], row["ports"])
check("a port that would lead elsewhere is a change", names("ports", "changed") == ["msk 8080 (Anna / phone)"] and (row["ports"]["now"], row["ports"]["copy"]) == (3, 3), row["ports"])
check("the settings that change are named by section", view["settings"] == ["subs"], view["settings"])
check("the same vault asks for nothing", vault is False)
N = J(P._restore_dir(D, "new", "nodes.json"))
check("the node's present token stays", N["n1"]["token_sha"] == "new")
check("what the webhooks said last of a node stays this box's word", "offline_said" not in N["n1"] and N["n2"].get("offline_said") == 7, N)
check("the call proxies on Auto stay the ones that are", N["n1"].get("turn_auto") == ["vk-new"], N["n1"])
check("old presses do not come back", "restart" not in N["n1"] and "_synced" not in N["n1"]["ifaces"]["awg0"], N["n1"])
check("the exit made since is listed and off", [(x["id"], x.get("enabled")) for x in N["n1"]["exits"]] == [("x1", None), ("x2", False)], N["n1"]["exits"])
PS = J(P._restore_dir(D, "new", "panel-settings.json"))
check("the panel's address and its tokens stay this box's", PS["access"]["panel"]["url"] == "https://new.example" and PS["api"]["token"] == "newtoken")

# a cut at every step
P._restore_ready(D, {"made": 1}, False, False)
snap = os.path.join(T, "snap")
shutil.copytree(S, snap)
real, count = P._restore_mv, [0]
def counted(a, b):
    count[0] += 1
    real(a, b)
P._restore_mv = counted
P.restore_at_start(D)
want, steps = tree(S), count[0]
check("the swap brings the copy", J(S + "/users.json")["peers"].keys() == {"p1", "p2", "p3"} and "turn-ips.json" not in want and "turn-holds.json" in want and "subs/blobs/u3.json" not in want, sorted(want))
bad = []
for cut in range(steps):
    shutil.rmtree(S); shutil.copytree(snap, S)
    left = [cut]
    def cutting(a, b):
        if not left[0]:
            raise KeyboardInterrupt
        left[0] -= 1
        real(a, b)
    P._restore_mv = cutting
    try:
        P.restore_at_start(D)
    except KeyboardInterrupt:
        pass
    P._restore_mv = real
    P.restore_at_start(D)
    if tree(S) != want:
        bad.append(cut)
check("cut at each of its %d steps, the next start ends with the whole copy" % steps, steps > 6 and not bad, bad)

# the same with restore/ on another mount than the live files (fleet.json paths of the owner's own): a cut before every rename, copies in between
import errno
rename = os.rename
def two_mounts(cut):
    left = [cut]
    def r(a, b, *x, **k):
        R = S + "/restore/"
        if a.startswith(S) and b.startswith(S) and a.startswith(R) != b.startswith(R):
            raise OSError(errno.EXDEV, "two mounts")
        if a.startswith(S) and left[0] is not None:
            if not left[0]:
                raise KeyboardInterrupt
            left[0] -= 1
        return rename(a, b, *x, **k)
    return r
bad, cut = [], 0
while cut < 400:
    shutil.rmtree(S); shutil.copytree(snap, S)
    os.rename = two_mounts(cut)
    try:
        P.restore_at_start(D)
        done = True
    except KeyboardInterrupt:
        done = False
    os.rename = two_mounts(None)
    P.restore_at_start(D)
    os.rename = rename
    if tree(S) != want or [n for r, ds, fs in os.walk(S) for n in ds + fs if ".restore-" in n]:
        bad.append(cut)
    if done:
        break
    cut += 1
check("on two mounts, cut before each of its %d renames, the next start ends with the whole copy" % cut, 20 < cut < 400 and not bad, bad)
shutil.rmtree(S); shutil.copytree(snap, S)
P.restore_at_start(D)

# a panel that never gets to serve
for _ in range(2):
    P.restore_at_start(D)
check("two starts that never served put everything back", tree(S) == before, sorted(set(tree(S)) ^ set(before)))
check("and the page says so", J(P._restore_dir(D, "last.json")).get("failed") is True)

# the way back
P._restore_check(D, copy, "")
P._restore_shown(D)
P._restore_ready(D, {"made": 1}, False, False)
P.restore_at_start(D)
P.restore_served(D)
check("a restore that served is kept", not os.path.exists(P._restore_dir(D, "trying")))
P._restore_check(D, "", "", undo=True)
view, h, vault = P._restore_shown(D)
P._restore_ready(D, {"made": 2}, vault, True)
P.restore_at_start(D)
P.restore_served(D)
now = tree(S)
check("undoing brings the people and devices back", all(json.loads(now[n]) == json.loads(before[n]) for n in ("users.json", "subs/blobs/u3.json", "turn-ips.json")))

# the first report of a node after a restore
import copy as _copy
S3 = os.path.join(T, "s3")
state(S3, False)
os.makedirs(S3 + "/restore")
N3 = J(S3 + "/nodes.json"); N3["n1"].update(csqtt={"csqtt1": {"iface": "csqtt1"}}, retire={"awg0": ["KR" * 20]}); json.dump(N3, open(S3 + "/nodes.json", "w"))
json.dump({"at": 1, "gone": [P._restore_cred("KG" * 20), P._restore_cred("pwgone")], "done": {}, "found": [], "back": {}, "led": ["n2"]}, open(S3 + "/restore/open.json", "w"))
D3 = dict(deps_of(S3), node_snaps={}, panel_settings={}, nodes={})
wg = lambda k, ip: {"public_key": k * 20, "allowed_ips": ip + "/32", "preshared_key": "none"}
snap3 = {"interfaces": {"awg0": {"peers": [wg("K1", "10.8.0.2"), wg("KN", "10.8.0.9"), wg("KA", "10.8.0.4"), wg("KG", "10.8.0.10"), wg("KR", "10.8.0.11")]},
                        "awg7": {"onboarded": True, "peers": [wg("KO", "10.9.0.2")]}, "swg_x": {"peers": [wg("KM", "10.255.0.1")]}},
         "csqtt": [{"iface": "csqtt1", "passwords": {"pwnew": {"comment": "Vera phone"}, "pwgone": {}}}],
         "fwd": {"at": "192.0.2.1", "rows": [{"port": 7000, "proto": "tcp", "v": "a", "st": "open"}, {"port": 8080, "proto": "tcp", "v": "b", "st": "open"},
                                             {"port": 7002, "proto": "udp", "v": "c", "st": "taken"}, {"port": "x", "proto": "udp", "st": "open"}, None]},
         "exits": [], "exits_kept": [{"id": "0a1b2c3d", "device": "wgx-new", "provider": "warp"}, {"id": "../x", "device": "wgx-bad"}]}
def first(nid="n1", rid="n1", snap=snap3):
    nodes = P.nodes_load(S3 + "/nodes.json")
    roster, dirty = P.restore_take_in(D3, nodes, nid, rid, _copy.deepcopy(snap), P.roster_view(S3 + "/users.json")[0])
    return roster, nodes, dirty
ros3, nodes3, dirty = first()
got = {p.get("pubkey") or p.get("csqtt_password"): p for p in ros3["peers"].values()}
sent = {p["public_key"] for p in P.desired_for_node(ros3, "n1").get("awg0", [])}
check("a device the copy does not know stays on its node, without a user", "KN" * 20 in sent and got["KN" * 20]["user_id"] is None, sorted(sent))
check("a device the owner agreed to lose is not brought back", not {"KG" * 20, "pwgone"} & set(got), sorted(got))
check("a key the node was told to drop is not brought back", "KR" * 20 not in got)
check("a mesh link and an add-only interface are left alone", not {"KM" * 20, "KO" * 20} & set(got))
check("a csqtt user the copy does not know stays", got.get("pwnew", {}).get("title") == "Vera phone" and got["pwnew"]["targets"][0]["type"] == "csqtt", got.get("pwnew"))
ips = [p["allowed_ips"] for p in P.desired_for_node(ros3, "n1")["awg0"]]
check("an address given to another device since the copy is sent once, for the one that works", "KA" * 20 in sent and "K3" * 20 not in sent and len(ips) == len(set(ips)), ips)
x3 = {x["id"]: x for x in nodes3["n1"]["exits"]}
check("an exit the copy does not know is listed and off; a strange id is not", dirty and x3["0a1b2c3d"]["enabled"] is False and set(x3) == {"x1", "0a1b2c3d"}, x3)
check("all of it is on disk", {p.get("pubkey") for p in J(S3 + "/users.json")["peers"].values()} >= {"KN" * 20, "KA" * 20})
n0 = len(ros3["peers"])
late = _copy.deepcopy(snap3); late["interfaces"]["awg0"]["peers"].append(wg("KL", "10.8.0.77"))
check("only the first report of a server is taken so: a stray later is not", len(first(snap=late)[0]["peers"]) == n0)
D3.pop("restore_open"); D3.pop("restore_gone")
check("a restarted panel remembers which servers have reported", len(first(snap=late)[0]["peers"]) == n0)
v3 = P.restore_open_view(D3)
check("the page: which node is back, which is not, what was found", [(n["name"], n["back"]) for n in v3["nodes"]] == [("hel", False), ("msk", True)] and v3["found"]["n"] == 3, v3)
kn = {"exits": [{"id": "aaaaaaaa", "device": "wgx-old", "provider": "warp", "enabled": True}]}
check("an exit named by panel-address is listed and off; a listed one, a bad id, a bad name are left alone",
      P.restore_keep_exits(kn, [{"id": "bbbbbbbb", "device": "wgx-new", "provider": "profile"}, {"id": "aaaaaaaa", "device": "wgx-old"}, {"id": "../../xy", "device": "wgx"}, {"id": "cccccccc", "device": "a b;c"}, "junk"])
      and [(x["id"], x["enabled"]) for x in kn["exits"]] == [("aaaaaaaa", True), ("bbbbbbbb", False)] and not P.restore_keep_exits(kn, [{"id": "bbbbbbbb", "device": "wgx-new"}]), kn)
# what a node has and the panel has only the name of: a config pasted since the copy, a proxy's address, an account
kx = {"exits": []}
P.restore_keep_exits(kx, [{"id": "bbbb0001", "device": "wgx-bbbb0001", "provider": "profile"}, {"id": "bbbb0002", "device": "s5x-bbbb0002", "provider": "socks5"},
                          {"id": "bbbb0003", "device": "wgx-bbbb0003", "provider": "warp"}])
save = lambda *on, **more: P._validate_exits([{**{k: v for k, v in x.items() if k != "kept"}, "enabled": x["id"] in on, **more} for x in kx["exits"]], {"name": "msk"}, prev=kx["exits"])
clean, err = save()
check("exits found without their configs do not stop the list from being saved, and stay what they are", err is None and [(x["id"], x.get("kept"), x["enabled"]) for x in clean]
      == [("bbbb000%d" % i, "found", False) for i in (1, 2, 3)], (clean, err))
check("…switched on without its config, one is refused by name", all(i in str(save(i)[1]) for i in ("bbbb0001", "bbbb0002")) and save("bbbb0003")[1] is None, [save("bbbb000%d" % i)[1] for i in (1, 2, 3)])
check("a new exit without a config is refused as before", P._validate_exits([{"producer": "imported", "provider": "profile", "enabled": False}], {"name": "msk"})[1] == "paste a WireGuard profile for this exit")
rule = lambda i: {"awg0": {"egress_mode": "smart", "routing": [{"enabled": True, "category": "google", "action": "dev", "exit_id": i}]}}
def pair(bx, ax, ifaces=None):
    """The failover node's exits after one pass of its mirror."""
    b_ = {"failover_of": "a", "exits": _copy.deepcopy(bx)}
    P._fo_mirror_exits({"exits": ax, "ifaces": ifaces or {}}, b_)
    return b_.get("exits") or []
brief = lambda xs: [(x["id"], x.get("kept"), x.get("enabled")) for x in xs]
own_b, own_a = [kx["exits"][0], kx["exits"][2]], [dict(x, enabled=False) for x in (kx["exits"][0], kx["exits"][2])]
once = pair(own_b, [])
check("a failover node's own exits stay while its primary has not reported", brief(once) == [("bbbb0001", "found", False), ("bbbb0003", "found", False)], once)
twice = pair(once, own_a)
check("…and once the primary lists them, until it removes them", [k for _i, k, _e in brief(twice)] == ["listed"] * 2 and pair(twice, []) == [], twice)
on = pair(twice, [dict(own_a[0], enabled=True, profile={"private_key": "A"}), own_a[1]], rule("bbbb0001"))
check("…used by the primary, the one without a config is still kept: the primary's key is never sent to it", P.exit_kept_bare(on[0]) and "profile" not in on[0] and on[0]["enabled"] is True, on)
rel = {"a": {}, "b": {"failover_of": "a", "exits": on}}; P._fo_release_exits(rel, "b")
check("…and when the pair is parted it stays, off", [(x["id"], x["enabled"]) for x in rel["b"].get("exits") or []] == [("bbbb0001", False), ("bbbb0003", False)], rel)
xb = {x["id"]: x for x in first(nid="n2", rid="n1", snap={"interfaces": {}, "fwd": {"rows": [{"port": 7001, "proto": "tcp", "st": "open"}]}, "exits": [{"id": "cccc0001", "device": "wgx-cccc0001", "provider": "warp"}]})[1]["n2"].get("exits") or []}
check("a failover node's first report has its exits listed under it", xb.get("cccc0001", {}).get("kept") == "found", xb)
check("the page names the ports that closed because the copy has them not, and none on a node whose ports the owner was shown", v3["ports"] == ["msk 7000"]
      and P.restore_open_view(D3)["ports"] == ["msk 7000"], P.restore_open_view(D3)["ports"])
r7 = P.roster_own(S3 + "/users.json", P.roster_view(S3 + "/users.json")[0]); r7["peers"]["p1"]["forwards"].append(port(7000)); P.roster_save(S3 + "/users.json", r7)
check("…until it is open again", P.restore_open_view(D3)["ports"] == [], P.restore_open_view(D3)["ports"])

# the page and the terminal say every list of the table: one that is missing there would be a change nobody is told of
import inspect
lists = set(re.findall(r"[ (,](\w+)=(?:\[|sorted\()", inspect.getsource(P._restore_view)))
page_ = set(re.findall(r'\["(\w+)", "\w*", n => T\(', open(os.path.join(HERE, "..", "js", "backup.js"), encoding="utf-8").read()))
term_ = set(re.findall(r'"(\w+)": "', re.search(r"say = \{(.*?)\}", inspect.getsource(P.restore_cmd), re.S).group(1)))
check("every list of changes has its words on the page and in the terminal", {"shut", "open", "lost"} <= lists and lists == page_ == term_, (lists ^ page_, lists ^ term_))

# every one-time field of a node's record, and every file of the panel's, has its answer here. A new one is red until somebody decided
KEPT = {"token_hash": "this box's own is kept", "token_sha": "the same", "offline_said": "this box's own", "create": "still wanted", "delete": "only what waits now",
        "wdtt_delete": "the same", "csqtt_delete": "the same", "retire": "the same", "endpoint_host_prev": "where Auto came from", "fp": "baselines, taken anew",
        "ignore_ifaces": "the owner's word", "exits": "key_restore*: dropped one by one", "ifaces": "_synced, _drift, adopt_foreign: the same", "wdtt": "the same", "csqtt": "the same"}
odd = sorted({k[0].split(".")[0] for k in P._FP_EXCLUDE} - set(P._RESTORE_DROP) - set(KEPT))
check("every one-time field of a node's record is dropped by a restore or kept on purpose", not odd, odd)
STAY = {**dict.fromkeys(("usage.json", "serve.json", "release-cache.json", "turn-sums.json", "provider-status.json", "presence-index.json", "catalog-index.json"), "made again by the panel"),
        **dict.fromkeys(("panel-access-pending.json", "panel-flip-pending.json", "panel-flip-revert.json", "panel-confirmed.json", "panel-access-undo.json"), "an address change of this box"),
        **dict.fromkeys(("node.json", "peers.json"), "the archive of a node that was removed"), **dict.fromkeys(("last.json", "open.json", "open.prev.json", "old.json", "ready.json"), "of a restore itself"),
        "api-used.json": "when each access of the control API was last used: until its next call", "openapi.json": "a path of the control API, no file",
        "2fa.json": "the sign-in is this box's", "offenders.json": "what this box counted", "diag.json": "a check of this box", "_log.json": "of the root helper", "manifest.json": "a part of the copy's own format"}
used = set(re.findall(r'"([A-Za-z0-9_.-]+\.jsonl?)"', src))
new = sorted(n for n in used - set(STAY) if not any(P._RESTORE_NAME_RE.match(d + n) for d in ("", "subs/", "history/")))
check("every file the panel names is in the copy or stays on the box on purpose", not new, new)
halt = {"interfaces": {"awg5": {"peers": [], "stopped": True}, "awg6": {"peers": [], "down": "interface is not up"}}}
run5 = {"interfaces": {"awg5": {"peers": [wg("K5", "10.5.0.2")]}, "awg6": {"peers": [wg("K6", "10.6.0.2")]}}}
first(snap=halt); back5 = {p.get("pubkey") for p in first(snap=run5)[0]["peers"].values()}
check("an interface that was stopped or not up at its first report keeps its devices once it runs", back5 >= {"K5" * 20, "K6" * 20}, len(back5))
def waited(copy_, now_):
    """Node a's record after a restore, from what waited for it in the copy and now ({} = this box never led it)."""
    d = os.path.join(T, "s7"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d + "/raw")
    for p, r in ((d + "/raw", copy_), (d, now_)):
        json.dump({"users": {}, "peers": {"p1": peer("phone", None, "K1" * 20, "10.8.0.2", "a")}}, open(p + "/users.json", "w")); json.dump({}, open(p + "/panel-settings.json", "w"))
        json.dump({"a": {"name": "a", **r}} if r else {}, open(p + "/nodes.json", "w"))
    return P._restore_adapt(deps_of(d), d + "/raw", d + "/new")[1][1]["a"]
was_ = {"ifaces": {"awg0": {}}, "delete": {"awg2": 1}, "wdtt_delete": {"wdtt1": {"at": 1}}, "csqtt_delete": {"csqtt1": {"at": 1}}, "create": {"awg3": {"restore": True}, "awg4": {}}, "retire": {"awg0": ["KR" * 20]}}
new_ = waited(was_, {})
check("a removal that waited when the copy was made is not sent again: the name may be another server's by now",
      not {"delete", "wdtt_delete", "csqtt_delete"} & set(new_) and list(new_["create"]) == ["awg4"] and new_["retire"] == was_["retire"], new_)
new_ = waited(was_, {"ifaces": {}, "delete": {"awg0": 2, "awg8": 2, "swg_x": 2}, "csqtt_delete": {"csqtt9": {"at": 2}}, "retire": {"awg0": ["K1" * 20, "KZ" * 20]}})
check("one that waits now stays, unless the copy has that thing back", (new_.get("delete"), new_.get("wdtt_delete"), new_.get("csqtt_delete"), new_.get("retire"))
      == ({"awg8": 2}, None, {"csqtt9": {"at": 2}}, {"awg0": ["KZ" * 20]}), new_)
nspec = importlib.util.spec_from_loader("noded", importlib.machinery.SourceFileLoader("noded", os.path.join(os.path.dirname(PANEL), "swg-noded")))
ND = importlib.util.module_from_spec(nspec); sys.dont_write_bytecode = True; nspec.loader.exec_module(ND)
ND.EXIT_DIR = os.path.join(T, "exits"); os.makedirs(ND.EXIT_DIR)
json.dump({"device": "wgx-new", "provider": "warp", "priv": "SECRET"}, open(ND.EXIT_DIR + "/0a1b2c3d.json", "w")); open(ND.EXIT_DIR + "/other.json", "w").write("{}")
check("a node that has just started names the exits it keeps, never their keys", ND._exits_kept() == [{"id": "0a1b2c3d", "device": "wgx-new", "provider": "warp"}], ND._exits_kept())

# MRTT calls from the server: the VK account is on the node alone, and a node told to remove its setup destroys it
def cert(d, name):
    os.makedirs(d, exist_ok=True)
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", d + "/key.pem", "-out", d + "/fullchain.pem", "-days", "9", "-subj", "/CN=" + name,
                    "-addext", "subjectAltName=DNS:" + name], check=True, capture_output=True)
cert(T + "/mr", "mrtt.example")
mr = lambda dom, dk="a" * 32: {"domains": [dom], "live": dom, "dk": dk, "cert": open(T + "/mr/fullchain.pem").read(), "key": open(T + "/mr/key.pem").read()}
def adapted(copy_, now_):
    """{node: the domain and key it has after a restore}, from {node: setup} in the copy and now."""
    d = os.path.join(T, "s5"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d + "/raw")
    for p, s in ((d + "/raw", copy_), (d, now_)):
        json.dump({"users": {}, "peers": {}}, open(p + "/users.json", "w")); json.dump({}, open(p + "/panel-settings.json", "w"))
        json.dump({i: {"name": i, **({"mrtt_srv": s[i]} if s.get(i) else {})} for i in ("a", "b")}, open(p + "/nodes.json", "w"))
    r = P._restore_adapt(deps_of(d), d + "/raw", d + "/new")[1][1]
    return {i: (v["mrtt_srv"]["domains"][0], v["mrtt_srv"]["dk"][0]) for i, v in r.items() if v.get("mrtt_srv")}
one, two = "c.one.example", "c.two.example"
check("a setup made since the copy stays", adapted({}, {"a": mr(one)}) == {"a": (one, "a")}, adapted({}, {"a": mr(one)}))
check("a setup in both: the copy's, its links live again", adapted({"a": mr(one, "b" * 32)}, {"a": mr(two)}) == {"a": (one, "b")})
check("a setup removed since comes back", adapted({"a": mr(one)}, {}) == {"a": (one, "a")})
got = adapted({"a": mr(one)}, {"b": mr(one), "a": mr(two)})
check("a name that moved to another node since stays there, and no two nodes have it", got == {"b": (one, "a"), "a": (two, "a")}, got)
S6 = os.path.join(T, "s6")
own = {k: v for k, v in mr(two).items() if k != "live"}; off = {**own, "live": ""}
sn6 = {"interfaces": {}, "mrtt_calls": {"on": True, "domain": two, "acct": True}, "csqtt": [{"iface": "csqtt1", "line": "mrtt", "passwords": {}}]}
had = P.Handler.deps
def box6(setup=None, mrtt=(), is_open=True):
    """A panel just restored; `setup`: what the copy knows of n1's calls, `mrtt`: the nodes this box led with calls before."""
    global D6
    shutil.rmtree(S6, ignore_errors=True); state(S6, False); os.makedirs(S6 + "/restore")
    if is_open:
        json.dump({"at": 1, "gone": [], "done": {}, "found": [], "back": {}, "led": list(mrtt)}, open(S6 + "/restore/open.json", "w"))
    n = J(S6 + "/nodes.json"); n["n1"].update({"mrtt_srv": setup} if setup else {}); json.dump(n, open(S6 + "/nodes.json", "w"))
    again6()
def again6():
    global D6
    D6 = dict(deps_of(S6), node_snaps={}, panel_settings={}, nodes={}); P.Handler.deps = D6      # as after a start: only the disk is known
def sync6(conf=None, snap=sn6):
    """One sync: (what the node is told of its calls, the record on DISK)."""
    nodes = J(S6 + "/nodes.json")
    ros, _ = P.restore_take_in(D6, nodes, "n1", "n1", _copy.deepcopy(snap), P.roster_view(S6 + "/users.json")[0], conf)
    return P._mcalls_reply(ros, nodes, "n1", "n1", snap), J(S6 + "/nodes.json")["n1"].get("mrtt_srv")
ASK = ({"ask": 1}, None)
box6(); got = [sync6(), sync6()]; again6(); got += [sync6(), sync6({"domains": ["x y"], "dk": "z"}), sync6()]
check("a new box, a copy older than the setup: asked at every sync until it has come (a lost answer, a panel started again, a bad one), never told to remove", got == [ASK] * 5, got)
rep6, rec6 = sync6({**own, "host": "h"})
check("…its own domain and keys are on the panel again, and go back to it unchanged", rec6 == off and all(rep6[k] == own[k] for k in own), rep6)
again6(); check("…and it is asked no more", "ask" not in sync6()[0] and sync6()[1] == off)
box6(); sync6(); check("a name that links carry stays live, whatever VK or its record say at that moment", sync6({**own, "ready": True})[1] == mr(two))
n6 = J(S6 + "/nodes.json"); n6["n1"].pop("mrtt_srv", None); json.dump(n6, open(S6 + "/nodes.json", "w"))
check("…turned off by the owner afterwards, it is removed", sync6() == ({"remove": 1}, None))
box6(); save_, P.atomic_write = P.atomic_write, lambda p, *a, **k: (_ for _ in ()).throw(OSError("cut")) if p.endswith("open.json") else save_(p, *a, **k)
try:
    sync6(own)
except OSError:
    pass
P.atomic_write = save_; again6()
check("the panel cut off between the two writes: the setup is on disk before the word that it is", J(S6 + "/nodes.json")["n1"].get("mrtt_srv") == off and sync6() == ({"ask": 1}, off))
box6(mr(one)); got = [sync6(), sync6({**own, "host": "h"})]
check("a new box, the copy knows another setup of it (two nodes that swapped names): the node's own counts", got[0][0] == {"ask": 1} and got[1][1] == off and got[1][0]["domains"] == [two], got)
box6(mr(two, "b" * 32)); sync6(); check("…of the same name: links go on being given it", sync6(own)[1] == {**own, "live": two})
box6(mr(one), mrtt=["n1"]); check("the same box: the list named it, the copy's is sent", (sync6()[0] or {}).get("domains") == [one])
bare = {**sn6, "csqtt": []}
box6(mr(one), mrtt=["n1"]); got = [sync6(snap=bare)[0], sync6(snap=bare)[0]]
check("a first report without its MRTT server: nothing is said, nothing removed", got == [None, None], got)
sync6(); check("…once the server was seen, its going away counts again", sync6(snap=bare)[0] == {"remove": 1})
box6(); sync6(snap=bare); wr0 = P._NODES_SAVES[0]; got = [sync6(own, bare), sync6(own, bare), sync6(own, bare)]
check("its setup is here, its server not yet: written once, then nothing is said", [g[0] for g in got] == [None] * 3 and P._NODES_SAVES[0] == wr0 + 1, (got, P._NODES_SAVES[0] - wr0))
def moved(first=False):
    """The name went from n2 to n1 since the copy; `first`: n2 has reported before n1 brings it."""
    box6(); n = J(S6 + "/nodes.json"); n["n2"]["mrtt_srv"] = mr(two); json.dump(n, open(S6 + "/nodes.json", "w"))
    if first:
        P.restore_take_in(D6, J(S6 + "/nodes.json"), "n2", "n2", {"interfaces": {}, "mrtt_calls": {}}, P.roster_view(S6 + "/users.json")[0])
    sync6(); sync6(own); n = J(S6 + "/nodes.json")
    return (n["n1"].get("mrtt_srv") or {}).get("domains"), n["n2"].get("mrtt_srv")
check("a name that moved to this node since the copy is on no other node any more", [moved(), moved(True)] == [([two], None)] * 2, [moved(), moved(True)])
box6(); n6 = J(S6 + "/nodes.json"); n6["n1"]["csqtt"] = {"csqtt1": {"iface": "csqtt1", "line": "mrtt"}}; json.dump(n6, open(S6 + "/nodes.json", "w")); sync6(); sync6(own)
got = P.restore_open_view(D6)["calls"]; n6 = J(S6 + "/nodes.json"); n6["n1"]["csqtt"]["csqtt1"]["mrtt_calls"] = {"def": "server"}; P.nodes_save(S6 + "/nodes.json", n6)
check("the page names the node whose calls have to be given out again, until they are", got == ["msk"] and P.restore_open_view(D6)["calls"] == [], got)
box6(); sync6(); P.restore_mrtt_settled(D6, "n1"); again6(); check("the owner's own word meanwhile ends the asking", sync6() == ({"remove": 1}, None))
box6(); check("a node older than this feature is told nothing, whatever the copy says", sync6(snap={"interfaces": {}}) == (None, None))
# without a restore: the same bytes as the text without the restore's lines gives
src6 = src[src.index("def _mcalls_reply("):src.index("def _mcalls_vk_why(")]
a6, b6 = src6.index('    op = (Handler.deps or {}).get("restore_open")'), src6.index("    if not isinstance(rec, dict) or not (_mcalls_here(src)")
exec(compile((src6[:a6] + src6[b6:]).replace("def _mcalls_reply(", "def _before("), "before", "exec"), P.__dict__)
same = []
for setup in (None, mr(one), {**mr(one), "live": ""}):
    box6(setup, is_open=False)
    ros, nod = P.roster_view(S6 + "/users.json")[0], J(S6 + "/nodes.json")
    for s in (sn6, bare, {"interfaces": {}}, {**sn6, "mrtt_calls": {}}, {**bare, "mrtt_calls": {}}):
        P.restore_take_in(D6, nod, "n1", "n1", _copy.deepcopy(s), ros)
        x, y = (json.dumps(f(ros, nod, "n1", "n1", s)).encode() for f in (P._mcalls_reply, P._before))
        same.append(x == y)
check("without an open restore the answer is byte for byte as before (%d cases)" % len(same), len(same) == 15 and all(same), same)
P.Handler.deps = had
ND.MCALLS_DIR = os.path.join(T, "calls"); keptrun = []; ND._mcalls_keep = lambda st, *a: keptrun.append(st["conf"]["dk"]); ND._mcalls_remove = lambda: keptrun.append("REMOVED")
ND._MCALLS["st"] = {"conf": {**own, "host": "h"}, "ready": True}
plain = ND._sync_body({"x": 1}); ND.reconcile_mcalls({"ask": 1})
check("the node asked: what runs goes on, and only the next sync brings the setup, beside the snapshot",
      keptrun == ["a" * 32] and plain == {"snapshot": {"x": 1}} and ND._sync_body({"x": 1}) == {"snapshot": {"x": 1}, "mrtt_conf": {**own, "host": "h", "ready": True}}, keptrun)
check("a build that does not know the question takes it for no setup and leaves everything as it is", ND._mcalls_clean({"ask": 1}) is None)
ND.reconcile_mcalls(None)
check("…and no sync after it", "mrtt_conf" not in ND._sync_body({}))

# the certificate
C = os.path.join(T, "s4"); os.makedirs(C); D4 = deps_of(C)
cert(T + "/tls", "p.example"); json.dump({}, open(C + "/nodes.json", "w"))
P.TLS_CERT, P.TLS_KEY = T + "/tls/fullchain.pem", T + "/tls/key.pem"
def wanted(name="p.example", nodes=None):
    shutil.rmtree(C + "/restore", ignore_errors=True); cert(C + "/restore/raw/tls", name)
    json.dump({"n1": {}}, open(C + "/restore/raw/nodes.json", "w")); json.dump(nodes or {}, open(C + "/nodes.json", "w"))
    return P._restore_cert_wanted(D4)
P._panel_public_url = lambda d: "https://p.example:8443"
check("a new box at the same address takes the old self-signed certificate", wanted() is True)
check("one made for another address is left out", wanted(name="q.example") is False)
check("a box that leads these nodes already keeps its own", wanted(nodes={"n1": {}}) is False)
P.TLS_CERT = P.TLS_KEY = ""

# refusals
def code(fn):
    try:
        fn()
    except P.BackupError as e:
        return e.code
    return ""
broken = os.path.join(T, "broken")
S2 = os.path.join(T, "s2")
state(S2, False)
open(S2 + "/users.json", "w").write('{"users": {}, "peers": []}')
P.backup_make(deps_of(S2), broken)
was = tree(S)
check("a copy whose devices are no list of ours is refused", code(lambda: P._restore_check(D, broken, "")) == "damaged")
check("a wrong password is refused", code(lambda: P._restore_check(D, locked, "x" * 9)) == "password")
check("a refusal changes nothing", tree(S) == was)
check("only names of ours are unpacked", not any(P._RESTORE_NAME_RE.match(n) for n in ("../users.json", "/etc/passwd", "subs/blobs/../x.json", "session.key", "history/../a", "users.json\n")))

# a restore waits for an address change, an update of this server and a node on its way to another panel
AS = os.path.join(T, "asked"); state(AS, True); DA = {**deps_of(AS), "auth": None, "host_proc_path": AS + "/host_proc"}
shown, real = [], (P._restore_shown, P._restore_ready)
P._restore_shown, P._restore_ready = lambda deps: ({}, "h", None), lambda *a: shown.append(1)


def asked():
    """(code of the reply, its words' variable) of the owner's yes now, and whether it was carried out."""
    P._RESTORE.clear(); P._RESTORE.update(id="r", phase="shown", undo=False, head={}); shown.clear(); P._RESTART.clear()
    st, r = P.restore_api_post("/api/backup/restore", {"id": "r", "hash": "h", "password": ""}, DA)
    return st, r.get("code"), r.get("say"), bool(shown), P._RESTORE["phase"], P._RESTART.is_set()


YES = (200, None, None, True, "going", True)
NO = lambda why, say=None: (409, why, say, False, "shown", False)
check("control: with nothing under way the yes is carried out", asked() == YES, asked())
P._APPLY["pending"] = {"deadline": time.time() + 60}
check("an address change under way: refused, nothing written, the list stays", asked() == NO("address"), asked())
P._APPLY["pending"] = None
P._CONSOLE["pending"] = {"deadline": time.time() + 60}
check("…so is a change of the address of the owner's own page", asked() == NO("address"), asked())
P._CONSOLE["pending"] = None
was_sub, P._SUBAPPLY["status"] = P._SUBAPPLY["status"], {"state": "issuing"}
check("…and one of the subscription page", asked() == NO("address"), asked())
P._SUBAPPLY["status"] = was_sub
for word, want in (("updating", NO("update")), ("reinstalling", NO("update")), ("converting-docker", NO("update")), ("updated", YES), ("update-failed", YES)):
    open(AS + "/host_proc", "w").write(word + "\n")
    check("this server says %s: %s" % (word, "refused" if want != YES else "carried out"), asked() == want, asked())
open(AS + "/host_proc", "w").write("updating\n"); os.utime(AS + "/host_proc", (time.time() - 3600,) * 2)
check("an update that went silent an hour ago holds nothing", asked() == YES, asked())
os.unlink(AS + "/host_proc")
XF = J(AS + "/nodes.json"); XF["n2"]["transfer"] = {"state": "pending", "at": int(time.time())}
P.nodes_save(AS + "/nodes.json", XF)
check("a node on its way to another panel: refused, and named", asked() == NO("transfer", XF["n2"]["name"]), asked())
XF["n2"]["transfer"]["state"] = "done"; P.nodes_save(AS + "/nodes.json", XF)
check("a transfer that is over holds nothing", asked() == YES, asked())
check("while a restore is going an owner's change is refused in words", P._restore_going()[0] == 409 and P._restore_going()[1].get("error_key") and P._restore_going()[1]["code"] == "restoring", P._restore_going())
P._RESTORE.clear(); P._RESTART.clear()
check("…and only then", P._restore_going() is None)
P._restore_shown, P._restore_ready = real

# part 2: a running panel
W = os.path.join(T, "web"); os.makedirs(W); open(W + "/index.html", "w").write("x")
L = os.path.join(T, "live"); state(L, True); os.makedirs(T + "/stats")
app = P.APP_TOKEN_PREFIX + "a" * 43
ps = J(L + "/panel-settings.json"); ps.setdefault("api", {})["apps"] = [{"id": "app1", "label": "phone", "hash": P._app_token_hash(app), "created": 1}]; json.dump(ps, open(L + "/panel-settings.json", "w"))
NL = J(L + "/nodes.json")
NL["n1"]["token_sha"] = hashlib.sha256(b"tok-n1").hexdigest()
NL.pop("n2")                                               # known to the copy alone: this panel has not led it, and learns from it what runs there
json.dump(NL, open(L + "/nodes.json", "w"))
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
s = socket.socket(); s.bind(("127.0.0.1", 0)); lport = s.getsockname()[1]; s.close()
json.dump({"roster_path": L + "/users.json", "nodes_path": L + "/nodes.json", "stats_dir": T + "/stats"}, open(T + "/fleet.json", "w"))
open(T + "/auth", "w").write("admin:" + P.make_pw_hash("panel pass 1") + "\n")
env = {**os.environ, "SWG_PANEL_FLEET": T + "/fleet.json", "SWG_PANEL_WEB": W, "SWG_PANEL_HOST": "127.0.0.1", "SWG_PANEL_PORT": str(port), "SWG_PANEL_LOCAL_PORT": str(lport),
       "SWG_PANEL_AUTH": T + "/auth", "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": ""}
env.pop("SWG_NO_REEXEC", None)
out = open(T + "/log", "wb")
slow = open(mod, encoding="utf-8").read()                    # the moment between the yes and the new start, long enough to ask in
assert slow.count("    time.sleep(0.6)   ") == 1
open(mod, "w", encoding="utf-8").write(slow.replace("    time.sleep(0.6)   ", "    time.sleep(3)   "))
pr = subprocess.Popen([sys.executable, mod], env=env, stdout=out, stderr=out, stdin=subprocess.DEVNULL)
op = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def call(path, body=None, raw=None):
    rq = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=raw if raw is not None else json.dumps(body).encode() if body is not None else None)
    try:
        with op.open(rq, timeout=20) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def node(path, tok, body=None, **hd):
    """One request with a node's own token; the answer's code."""
    rq = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=json.dumps(body).encode() if body is not None else None,
                                headers={**({"Authorization": "Bearer " + tok} if tok else {}), **hd})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(rq, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def said(path, tok, body):
    """The word the panel refuses a request with that carries a token of its own."""
    rq = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=json.dumps(body).encode(), headers={"Authorization": "Bearer " + tok})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(rq, timeout=20) as r:
            return json.loads(r.read()).get("code") or ""
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"{}").get("code") or ""


def answer(tok, snap):
    """What the panel answers a node's report with."""
    rq = urllib.request.Request("http://127.0.0.1:%d/api/node/sync" % port, data=json.dumps({"snapshot": snap}).encode(), headers={"Authorization": "Bearer " + tok})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(rq, timeout=20) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"exits": [], "desired": {}, "refused": e.code}


def kept():
    return [open(p).read() if os.path.exists(p) else None for p in (L + "/nodes.json", L + "/restore/open.json")]


WHO = "/api/node/whoami?exits=0a1b2c3d:wgx-late:profile"


def until(fn, secs=30):
    end = time.time() + secs
    while time.time() < end:
        try:
            if fn():
                return True
        except (OSError, ValueError):
            pass
        time.sleep(0.2)
    return False


try:
    check("the panel starts", until(lambda: call("/api/login", {"username": "admin", "password": "panel pass 1"})[1].get("ok")), open(T + "/log").read()[-800:])
    was = kept()
    check("whoami with exits writes nothing while no restore is open", node(WHO, "tok-n1") == 200 and kept() == was and was[1] is None, kept())
    st, r = call("/api/backup/upload", raw=open(locked, "rb").read())
    check("an uploaded copy is recognised", st == 200 and r["data"]["enc"], r)
    rid = r["data"]["id"]
    call("/api/backup/check", {"id": rid, "password": PW})
    look = {}
    until(lambda: look.update(call("/api/backup/look?id=" + rid)[1]["data"]) or look["phase"] != "checking", 60)
    check("it is looked at", look.get("phase") == "shown", look)
    check("without the panel's password nothing happens", call("/api/backup/restore", {"id": rid, "hash": look["hash"], "password": "no"})[0] == 403)
    st, r = call("/api/backup/restore", {"id": rid, "hash": "0" * 64, "password": "panel pass 1"})
    check("another list than the one shown is not carried out", st == 409 and r["code"] == "changed", r)
    pid = pr.pid
    open(L + "/host_proc", "w").write("updating\n")
    st, r = call("/api/backup/restore", {"id": rid, "hash": look["hash"], "password": "panel pass 1"})
    check("the running panel refuses while its server is being updated", st == 409 and r["code"] == "update" and not os.path.exists(L + "/restore/ready.json"), r)
    os.unlink(L + "/host_proc")
    check("control: before the yes the app is heard", said("/api/app/v1/nothing", app, {}) not in ("restoring", "unauthorized", ""), said("/api/app/v1/nothing", app, {}))
    st, r = call("/api/backup/restore", {"id": rid, "hash": look["hash"], "password": "panel pass 1"})
    check("the yes is taken", st == 200, r)
    held = [call(p, {})[1].get("code") for p in ("/api/access/apply", "/api/host/update", "/api/nodes/transfer")]
    check("an address change, an update and a transfer that come before the new start are refused", held == ["restoring"] * 3, held)
    def own(path):
        try: return call(path, {})[1].get("code")
        except OSError as e: return "taken, then the new start cut it: %s" % type(e).__name__
    held = [said("/api/app/v1/nothing", app, {}), said("/api/node/transfer", "tok-n1", {"v": 1, "from": {"node": "x"}, "node": {}}), own("/api/mrtt/update")]
    check("…so are a change from the app, a node handed over by another panel and a change that takes the lock by itself", held == ["restoring"] * 3, held)
    check("the same process serves the copy", until(lambda: J(L + "/users.json")["peers"].keys() == {"p1", "p2", "p3"} and call("/api/backup")[1]["data"]["last"]) and pr.poll() is None and pr.pid == pid,
          open(T + "/log").read()[-800:])
    last = call("/api/backup")[1]["data"]
    check("the page can offer the way back", last["last"]["made"] == P._backup_manifest(copy)["made"] and last["undo"], last)
    was = kept()
    check("…nor with a wrong token, without one, or with a wrong signature",
          [node(WHO, "tok-n9"), node(WHO, ""), node(WHO, "tok-n2", **{"X-SWG-MAC": "0" * 64, "X-SWG-TS": str(int(time.time()))})] == [401] * 3 and kept() == was)
    check("…nor when it names no exits", node("/api/node/whoami", "tok-n2") == 200 and kept() == was and was[1])
    st = node(WHO, "tok-n2"); one = kept(); xs = J(L + "/nodes.json")
    check("after a restore a node still away has its exit listed, off, and no other node changes",
          st == 200 and [(x["id"], x["enabled"]) for x in xs["n2"]["exits"]] == [("0a1b2c3d", False)] and xs["n1"] == json.loads(was[0])["n1"], xs)
    check("asked twice, nothing more is written", node(WHO, "tok-n2") == 200 and kept() == one)
    st = node("/api/node/sync", "tok-n1", {"snapshot": {"interfaces": {}}})
    check("a node syncs and counts as back", st == 200 and "n1" in J(L + "/restore/open.json")["back"], st)
    was = kept()
    check("whoami with exits writes nothing for a node that is back", node(WHO, "tok-n1") == 200 and kept() == was, kept())
    # n2 comes back with one exit of every kind made since the copy, and an interface its owner had stopped; what it is told goes
    # through the node's own code — and, where SWG_NODED_BEFORE names an older swg-noded, through that one's too
    kinds = {"0a1b2c3d": "profile", "dddd0001": "warp", "dddd0002": "warp-masque", "dddd0003": "socks5", "dddd0004": "profile"}
    rep = {"interfaces": {"awg5": {"peers": [], "stopped": True, "onboarded": False}}, "exit_kinds": list(ND.EXIT_KINDS),
           "exits": [{"id": i, "device": "wgx-" + i[:4] + i[-1], "provider": k} for i, k in kinds.items() if i != "0a1b2c3d"]}
    said = [answer("tok-n2", rep) for _ in range(3)]
    ran = [answer("tok-n2", {**rep, "interfaces": {"awg5": {"peers": [wg("K5", "10.5.0.2")], "onboarded": False}}}) for _ in range(2)]
    seen = call("/api/backup")[1]["data"]["open"]["exits"]
    check("the page names the exits found, and which of them need their settings again",
          sorted((x["node"], x["provider"], x["bare"]) for x in seen) == [("hel", "profile", True)] * 2 + [("hel", "socks5", True), ("hel", "warp", False), ("hel", "warp-masque", False), ("msk", "warp", False)], seen)
    programs = [("", ND)]
    if os.environ.get("SWG_NODED_BEFORE"):
        ospec = importlib.util.spec_from_loader("noded_before", importlib.machinery.SourceFileLoader("noded_before", os.environ["SWG_NODED_BEFORE"]))
        programs.append(("an older node: ", importlib.util.module_from_spec(ospec))); ospec.loader.exec_module(programs[1][1])
    for n_, (who, N) in enumerate(programs):
        N.EXIT_DIR, N.STATE_DIR = os.path.join(T, "exits-%d" % n_), T; os.makedirs(N.EXIT_DIR)
        for i, k in kinds.items():
            json.dump({"device": "wgx-" + i[:4] + i[-1], "provider": k, "priv": "KEY-" + i}, open("%s/%s.json" % (N.EXIT_DIR, i), "w"))
        N.run = lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "")
        N._exit_down = lambda *a, **k: None
        disk = lambda: {n: open(os.path.join(N.EXIT_DIR, n)).read() for n in os.listdir(N.EXIT_DIR)}
        held = disk()
        for a in said:
            N.reconcile_exits(a["exits"], {"changed": 0, "errors": []})
        check(who + "an exit of every kind made since the copy: all are named, off, and the node keeps each file",
              all({(x["id"], x["down"]) for x in a["exits"]} == {(i, True) for i in kinds} for a in said) and held == disk(), said[-1]["exits"])
        N.reconcile_exits([x for x in said[-1]["exits"] if x["id"] != "dddd0004"], {"changed": 0, "errors": []})
        check(who + "control: one that is not named is destroyed", set(held) - set(disk()) == {"dddd0004.json"}, sorted(disk()))
        acts, live = [], None
        N.run_agent = lambda agent, sudo, op_: acts.append((op_["op"], op_.get("public_key"))) or {"ok": True}
        N._iface_dump = lambda cfg, ifn: live
        N._load_stopped_ifaces = lambda: {"awg5"}
        go = lambda a, drop=(): N.reconcile({"interfaces": {"awg5": {"cmd": ["wg"]}}}, {i: [p for p in ps if p["public_key"] not in drop] for i, ps in a["desired"].items()}, "", False, a.get("remove"))
        for a in said:
            go(a)
        live = N.parse_dump("PRIV\tPUB\t51820\toff\n" + "K5" * 20 + "\t(none)\t(none)\t10.5.0.2/32\t0\t0\t0\toff\n")
        for a in ran:
            go(a)
        check(who + "a stopped interface's device made since the copy: no word to remove it, neither while it is stopped nor once it runs",
              not [x for x in acts if x[0] == "remove-peer"] and not any("K5" * 20 in str(a.get("remove")) for a in said + ran), acts)
        go(ran[-1], drop=("K5" * 20,))
        check(who + "control: one the panel does not name is removed", ("remove-peer", "K5" * 20) in acts, acts)
    pr.send_signal(signal.SIGHUP); time.sleep(1)
    check("a certificate reload still does not end it", pr.poll() is None and call("/api/backup")[0] == 200)
    check("no password in the log", PW not in open(T + "/log").read() and "panel pass 1" not in open(T + "/log").read())
finally:
    pr.terminate()
    try:
        pr.wait(15)
    except subprocess.TimeoutExpired:
        pr.kill()

shutil.rmtree(T, ignore_errors=True)
print("\n%s" % ("FAILED: " + ", ".join(FAILS) if FAILS else "ok"))
sys.exit(1 if FAILS else 0)
