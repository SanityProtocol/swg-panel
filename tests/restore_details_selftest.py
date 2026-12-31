"""Self-test — A RESTORE IN DETAIL: what stays this box's own, what is told before the yes, what a node's first report may change
after it, the new start, the upload in pieces and the command for a panel that does not start. restore_selftest.py holds the swap.

Run: python3 tests/restore_details_selftest.py      (0 = pass)
     --perturb-<name>  one line of the panel undone; the names and what each must turn red are in PLANTS
"""
import contextlib, hashlib, importlib.machinery, importlib.util, json, os, shutil, signal, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.abspath(os.environ.get("SWG_PANEL_SERVER") or os.path.join(HERE, "..", "swg-panel-server"))
os.environ["SWG_NO_REEXEC"] = "1"
FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:1200]) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


# flag: (the line, what it becomes) — each fix undone on its own
PLANTS = {
    "service": ('if os.getppid() == 1 and os.environ.get("INVOCATION_ID") and not IN_DOCKER:', "if False:"),
    "zone": ('    env.pop("TZ", None)', "    pass"),
    "empty": ("if not os.path.getsize(os.path.join(root, n)):", "if False:"),
    "nobody": ('more += [("users.json", r_ros)] if not r_ros else []', "more += []"),
    "newer": ('if head["format"] > BACKUP_FORMAT or not newer and _ver_ahead(head["version"], VERSIONS.get("panel") or ""):', 'if head["format"] > BACKUP_FORMAT:'),
    "killed": ("        if r.returncode < 0: ", "        if False: "),
    "history": ('return own + (["history"] if _ledger_index_ok(here)', "return own + ([] if _ledger_index_ok(here)"),
    "own": ('_RESTORE_OWN = ("turn_auto", "routing_reset", "routing_reset_learned", ', '_RESTORE_OWN = ("turn_auto", '),
    "press": ('                        ov["restart"] = cur', "                        pass"),
    "seenkey": ('                was = ov.pop("adopted", None) or {} ', '                was = ov.get("adopted") or {} '),
    "seennow": ('                    ov["adopted"] = cur', '                    pass'),
    "seenover": ('or (was if was.get("over") else None)', 'or None'),
    "holds": ('if held[0] or held[1] else []', "if False else []"),
    "suburl": ("        if sub and not same_box", "        if False and not same_box"),
    "addonly": ("(off.get(nid) or {}).get(n, []))", "[])"),
    "filled": ('                    x["profile"] = own[x["id"]]["profile"]', "                    pass"),
    "unfilled": ('            have[xid]["kept"] = "listed" ', '            pass '),
    "exgroup": ('"egress_node", "egress_group") if ov.get(k)', '"egress_node") if ov.get(k)'),
    "exgroups": ('                    "exit_groups": "exit_groups"}', "                    }"),
    "same": ("    view[\"same\"] = not (view", "    view[\"same\"] = True or not (view"),
    "never": ('_restore_equal(live, _restore_dir(deps, "new", *u.split("/")))', "False"),
    "novault": ('    view["novault"] = bool(', '    view["novault"] = False and bool('),
    "groups": ("gone=[nm(ga, i) for i in ga if i not in gb]", "gone=[]"),
    "links": ("stop=[nm(ua, i) for i in la if i not in lb]", "stop=[]"),
    "swap": ("swap=[nm(ub, i) for i in lb if i in la and lb[i] != la[i]]", "swap=[]"),
    "remake": ("remake=[sn(b_nodes, k) for k in anew],", ""),
    "exitset": ("(not on(ea[k]) or same(ea[k]) != same(eb[k]))", "not on(ea[k])"),
    "nodeset": ("plain(a_nodes[i]) != plain(b_nodes[i])])", 'any(a_nodes[i].get(k) != b_nodes[i].get(k) for k in ("name", "endpoint_host"))])'),
    "defaults": ("    a_ps, b_ps = _ps_full(a_ps), _ps_full(b_ps) ", "    pass "),
    "leftdev": ("left = {i for i in pa if i not in pb and at(pa[i])", "left = {i for i in pa if False and at(pa[i])"),
    "place": ('chg["targets"] = (peers[pid].get("targets") or []) + f["targets"]', 'chg["targets"] = f["targets"]'),
    "dropped": ("    if op and gone:", "    if False:"),
    "moved": (" and not restore_agreed(deps, nid, ifn, c, rid, ifn)]", "]"),
    "added": (' or nid not in op.get("nodes", (nid,)):   # one added since', ":   # one added since"),
    "askadded": ('st.get("on") and nid in op.get("nodes", (nid,)) and', 'st.get("on") and'),
    "hidden": ('            op.pop("hidden", None) ', "            pass "),
    "nets": ("(chg if pid else f)[\"routes\"] = nets.pop(pid or cred)", "chg[\"routes\"] = nets.pop(pid or cred)"),
    "maskbare": ("    with contextlib.suppress(OSError):                     # hidden from swg-sub", "    with contextlib.suppress(OSError) if IN_DOCKER else open(os.devnull):\n        return\n    with contextlib.suppress(OSError):  #"),
    "primary": ("for t in (node,) if rid == nid or", "for t in (node,) if True or"),
    "cascade": ('            if not S and not ((snaps or {}).get(nid) or {}).get("interfaces"):', "            if False:"),
    "mask": ("    if IN_DOCKER:\n        # what docker-compose.yml puts", "    if False:\n        # what docker-compose.yml puts"),
    "piece": ("            f.truncate(at) ", "            at = f.seek(0, 2) "),
    "size": ("    if size > RESTORE_UP_MAX:", "    if False:"),
    "sweep": ("                _RESTORE.clear()\n                _restore_clear(deps)", "                _RESTORE.clear()"),
    "nightly": ('                    if getattr(e, "errno", None): ', "                    if False: "),
    "lost": ("    if lost is None:\n        return _restore_read(paths)", "    if True:\n        return _restore_read(paths)"),
    "oldyes": ('    with contextlib.suppress(FileNotFoundError):            # an earlier yes', '    if False:            # an earlier yes'),
    "behind": ('        os.unlink(_restore_dir(deps, "ready.json"))\n    for d in', '        pass\n    for d in'),
    "late": ("(late and os.path.isdir(", "(False and os.path.isdir("),
    "inplace": ('        elif IN_DOCKER and unit in ("subs/vault.json", "subs/escrow.json"):', "        elif False:"),
    "real": ("if shutil.disk_usage(raw).free < need + BACKUP_SPARE:", "if False:"),
}
src = open(PANEL, encoding="utf-8").read()
for a in sys.argv[1:]:
    old, new = PLANTS[a.replace("--perturb-", "", 1)]
    assert src.count(old) == 1, "anchor lost: " + a
    src = src.replace(old, new)
T = tempfile.mkdtemp(prefix="swg-restored-")
mod = os.path.join(T, "swg-panel-server")
open(mod, "w", encoding="utf-8").write(src)
os.chmod(mod, 0o755)
spec = importlib.util.spec_from_loader("panel", importlib.machinery.SourceFileLoader("panel", mod))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
P.VERSIONS["panel"] = "1.8.20-beta"
J = lambda p: json.load(open(p))
N = [0]


def put(d, files):
    for n, v in files.items():
        os.makedirs(os.path.dirname(os.path.join(d, n)), exist_ok=True)
        with open(os.path.join(d, n), "wb") as f:
            f.write(v if isinstance(v, bytes) else json.dumps(v).encode())


def deps_of(d, **kw):
    return {"nodes_path": d + "/nodes.json", "roster_path": d + "/users.json", "panel_settings_path": d + "/panel-settings.json", "sub_dir": d + "/subs", "fleet": {}, "auth": None,
            "node_snaps": {}, "panel_settings": {}, "nodes": {}, **kw}


def box(copy, live):
    """(deps, the copy's file) of a box that has the files `live` now and a copy made of `copy`."""
    N[0] += 1
    d = os.path.join(T, "b%d" % N[0])
    put(d + "/then", copy)
    put(d + "/now", live)
    P.backup_make(deps_of(d + "/then"), d + "/file")
    return deps_of(d + "/now"), d + "/file"


def look(copy, live):
    """(what the owner is shown: {row: {list: names}}, the whole view, the files that would go live, deps)"""
    D, f = box(copy, live)
    P._restore_check(D, f, "")
    v, _h, vault = P._restore_shown(D)
    new = lambda n: J(P._restore_dir(D, "new", *n.split("/")))
    return {r["k"]: {k: x["names"] for k, x in r.items() if isinstance(x, dict)} for r in v["rows"]}, v, new, D


def swap(D, vault=False):
    P._restore_ready(D, {"made": 1}, vault, False)
    P.restore_at_start(D)
    P.restore_noted(D)
    P.restore_served(D)


def code(fn, *a):
    try:
        fn(*a)
    except P.BackupError as e:
        return e.code
    return ""


def dev(key, ip="", node="n1", user=None, iface="awg0", **kw):
    return {"title": key.lower(), "user_id": user, "pubkey": key * 20, "psk": "", "targets": [{"node": node, "iface": iface, "ip": ip, "type": "awg"}] if node else [], **kw}


def base(**kw):
    """The files of a small panel; a keyword names one to put or replace (users_json=…)."""
    f = {"users.json": {"version": 1, "users": {"u1": {"name": "Anna"}}, "peers": {"p1": dev("K1", "10.8.0.2", user="u1")}},
         "nodes.json": {"n1": {"id": "n1", "name": "msk", "ifaces": {"awg0": {"_lastcfg": {"subnet": "10.8.0.0/24"}}}}}, "panel-settings.json": {}}
    f.update({k.replace("__", "/").replace("_json", ".json").replace("_", "-") if k != "users_json" else "users.json": v for k, v in kw.items()})
    return f


ROS = lambda peers, **kw: {"version": 1, "users": {"u1": {"name": "Anna"}}, "peers": peers, **kw}
NODE = lambda **kw: {"n1": {"id": "n1", "name": "msk", "ifaces": {"awg0": {}}, **kw}}

print("[1] a copy that is whole though some of its files are empty")
D, f = box(base(subs__vault_json=b"", subs__escrow_json=b""), base())
check("Docker's empty placeholders for the vault do not make a copy damaged", code(P._restore_check, D, f, "") == "", code(P._restore_check, D, f, ""))
for who, ros in (("a panel nobody was added to yet", {}), ("one whose file is still empty", b""), ("one whose file has no list of users", {"version": 1})):
    D, f = box({"users.json": ros, "nodes.json": {}, "panel-settings.json": {}}, base())
    got = code(P._restore_check, D, f, "")
    if not got:
        swap(D)
    check(who + " comes back empty", got == "" and not J(D["roster_path"]).get("peers"), got)
D, f = box(base(users_json={"users": {}, "peers": []}), base())
check("a list of another kind is still refused", code(P._restore_check, D, f, "") == "damaged")
D, f = box(base(), base())
line, rest = open(f, "rb").read().split(b"\n", 1)
for name, ch, want in (("a copy from a newer version is refused", {"version": "99.1.0-beta"}, "newer"), ("one from this version is not", {}, ""), ("one from an older version is not", {"version": "1.8.14-beta"}, ""),
                       ("a date that is none is damage", {"made": -5}, "damaged")):
    open(f + ".x", "wb").write(json.dumps({**json.loads(line), **ch}).encode() + b"\n" + rest)
    try:
        P.backup_head(open(f + ".x", "rb")); got = ""
    except P.BackupError as e:
        got = e.code
    check(name, got == want, got)
run_, P.subprocess.run = P.subprocess.run, lambda *a, **k: subprocess.CompletedProcess(a, -9, b"", b"")
got = code(P._restore_check, D, f, ""); P.subprocess.run = run_
check("a check of the copy that was killed (no memory) does not call the copy damaged", got == "failed", got)
use, P.shutil.disk_usage = P.shutil.disk_usage, lambda p: type("U", (), {"free": P.BACKUP_SPARE + 10})()
got = code(P._restore_check, D, f, ""); P.shutil.disk_usage = use
check("too little room for the unpacked files is found before the first of them", got == "disk" and not [x for x in os.listdir(P._restore_dir(D, "raw")) if x != "manifest.json"], got)

P._restore_try = lambda deps, new: None                      # from here on without the trial start, a second each: restore_selftest.py has it
print("[2] what stays this box's own")
slot = lambda *pids: {"slots": [{"pid": p, "since": 1} for p in pids]}
hist = lambda idx, b: {"history/index.json": idx, "history/base.bin": b}
for name, here, there, want in (("the traffic history goes on where the present one begins with the copy's", slot("p1", "p2"), slot("p1"), b"HERE"), ("another box's history is the copy's", slot("q1"), slot("p1"), b"COPY"),
                                ("so is one on a box that has none yet", None, slot("p1"), b"COPY"), ("a copy without one leaves it", slot("p1"), None, b"HERE")):
    _r, v, new, D = look({**base(), **(hist(there, b"COPY") if there else {})}, {**base(), **(hist(here, b"HERE") if here else {})})
    swap(D)
    p = os.path.join(os.path.dirname(D["roster_path"]), "history", "base.bin")
    check(name, os.path.exists(p) and open(p, "rb").read() == want, os.path.exists(p) and open(p, "rb").read())
then = base(nodes_json=NODE(routing_reset=1, routing_reset_learned=1, wdtt={"wdtt1": {"iface": "wdtt1", "restart": 1}}), turn_holds_json={"n1|csqtt": {"v": "old"}, "n9|csqtt": {"v": "nine"}},
            panel_settings_json={"access": {"panel": {"url": "https://old"}, "sub": {"url": "https://sub.old"}}, "sub_bind_by": "old", "log_debug_until": 5, "open_port_ok": True})
live = base(nodes_json=NODE(routing_reset=4, wdtt={"wdtt1": {"iface": "wdtt1", "restart": 7}}), turn_holds_json={"n1|csqtt": {"v": "new"}}, panel_settings_json={"access": {"panel": {"url": "https://new"}}, "sub_bind_by": "new"})
_r, v, new, D = look(then, live)
n = new("nodes.json")["n1"]
check("the counters of “Reset routing” are the present ones: an old number would press the button again", (n.get("routing_reset"), n.get("routing_reset_learned")) == (4, None), n)
check("so is a server's “Restart”", n["wdtt"]["wdtt1"].get("restart") == 7, n["wdtt"])
AD = lambda pub: {"wdtt1": {"iface": "wdtt1", "adopt_config_dir": "/etc/wdtt", **({"adopted": {"pub": pub, "users": True}} if pub else {})}}
got = [(look(base(nodes_json=NODE(wdtt=AD("OLD="))), base(nodes_json=NODE(**({"wdtt": AD(p)} if p is not None else {}))))[2]("nodes.json")["n1"]["wdtt"]["wdtt1"].get("adopted") or {}).get("pub") for p in ("NOW=", "", None)]
ov = {"wdtt1": {**AD("")["wdtt1"], "adopted": {"over": True}}}
over = [look(base(nodes_json=NODE(wdtt=ov)), base(nodes_json=NODE(**kw)))[2]("nodes.json")["n1"]["wdtt"]["wdtt1"].get("adopted") for kw in ({}, {"wdtt": AD("NOW=")})]
check("…but that it gave up that folder's key stays known, on a new box too; what the present one knows comes first", over == [{"over": True}, {"pub": "NOW=", "users": True}], over)
check("the key a taken-over server was seen with is the present one, never the copy's: an old one would refuse the right key", got == ["NOW=", None, None], got)
_r, v, new, D = look(then, live)
check("a call proxy's build held back is the present one, and the copy's for a node this box does not lead", new("turn-holds.json") == {"n1|csqtt": {"v": "new"}, "n9|csqtt": {"v": "nine"}}, new("turn-holds.json"))
s = new("panel-settings.json")
check("the address, what serves the subscriptions, Debug logging and the open port's notice are this box's", s["access"] == {"panel": {"url": "https://new"}} and s["sub_bind_by"] == "new" and "log_debug_until" not in s and "open_port_ok" not in s, s)
_r, v, new, D = look(then, {"users.json": {}, "nodes.json": {}, "panel-settings.json": {"access": {"panel": {"url": "https://new"}}}})
check("a new box has no address for subscriptions yet: the one in people's links comes along", new("panel-settings.json")["access"] == {"panel": {"url": "https://new"}, "sub": {"url": "https://sub.old"}}, new("panel-settings.json"))
check("…and there the counters are the copy's, which the nodes have", new("nodes.json")["n1"].get("routing_reset") == 1)
_r, v, new, D = look(base(), base(users_json=ROS({"p1": dev("K1", "10.8.0.2", user="u1"), "p9": dev("K9", "10.8.0.9")})))
check("a device made since the copy is taken off its interface by name: one taken over with peers of its own drops nothing it is merely not sent", new("nodes.json")["n1"].get("retire") == {"awg0": ["K9" * 20]}, new("nodes.json"))
X = {"id": "aaaa0001", "device": "wgx-a", "provider": "profile"}
_r, v, new, D = look(base(nodes_json=NODE(exits=[X], failover_of="n0")), base(nodes_json=NODE(exits=[{**X, "profile": {"private_key": "mine"}}], failover_of="n0")))
check("a failover node's exit whose config was entered since the copy keeps it", new("nodes.json")["n1"]["exits"][0].get("profile") == {"private_key": "mine"}, new("nodes.json")["n1"]["exits"])
k = {"exits": [dict(X)]}
check("…and on a new box it is kept switched off on its node, never left out", P.restore_keep_exits(k, [X]) and P.exit_kept_bare(k["exits"][0]) and not P.restore_keep_exits(k, [X]), k)

print("[3] what the owner is told before the yes")
r, v, new, D = look(base(turn_holds_json={"n1|csqtt": 1}, subs__vault_json={"salt": "s"}), base(turn_holds_json={"n1|csqtt": 1}, subs__vault_json={"salt": "s"}, turn_ips_json={"seen": 1}))
check("a copy that is as the panel is now says so, whatever was only observed since", v["same"] is True and not any(r.values()), (v, r))
E = {"id": "aaaa0002", "device": "wgx-b", "producer": "imported", "provider": "warp", "enabled": True}
G = {"g1": {"name": "Friends", "members": []}}
sub = lambda **kw: {i: {"token_sha": t, "enabled": True} for i, t in kw.items()}
for name, a, b, want in (
        ("a group made since", {}, {"users_json": ROS({"p1": dev("K1", "10.8.0.2", user="u1")}, groups=G)}, ("groups", "gone", ["Friends"])),
        ("a group deleted since", {"users_json": ROS({"p1": dev("K1", "10.8.0.2", user="u1")}, groups=G)}, {}, ("groups", "back", ["Friends"])),
        ("a subscription link given since", {}, {"subs__users_json": sub(u1="new")}, ("links", "stop", ["Anna"])),
        ("…and an older one that opens again", {"subs__users_json": sub(u1="old")}, {"subs__users_json": sub(u1="new")}, ("links", "swap", ["Anna"])),
        ("…and one that was switched off since", {"subs__users_json": sub(u1="old")}, {}, ("links", "work", ["Anna"])),
        ("another setting of a node", {"nodes_json": NODE(p2p="block")}, {"nodes_json": NODE(p2p="allow")}, ("nodes", "changed", ["msk"])),
        ("an exit set up in another way", {"nodes_json": NODE(exits=[E])}, {"nodes_json": NODE(exits=[{**E, "keepalive": 9}])}, ("exits", "changed", ["msk / WARP"])),
        ("an exit switched off since", {"nodes_json": NODE(exits=[{**E, "label": "home"}])}, {"nodes_json": NODE(exits=[{**E, "label": "home", "enabled": False}])}, ("exits", "changed", ["msk / home"])),
        ("an interface deleted since: its node has not got it any more", {}, {"nodes_json": {"n1": {"id": "n1", "name": "msk", "ifaces": {}}}}, ("servers", "remake", ["msk/awg0"])),
        ("…one whose removal has not come to the node yet", {}, {"nodes_json": {"n1": {"id": "n1", "name": "msk", "ifaces": {}, "delete": {"awg0": 1}}}}, ("servers", "back", ["msk/awg0"])),
        ("a device of a node the copy does not know", {}, {"users_json": ROS({"p1": dev("K1", "10.8.0.2", user="u1"), "p2": dev("K2", "10.8.0.3", node="n7")}),
                                                           "nodes_json": {**base()["nodes.json"], "n7": {"id": "n7", "name": "new"}}}, ("devices", "left", ["k2"]))):
    r, v, new, D = look(base(**a), base(**b))
    check("named: " + name, r[want[0]].get(want[1]) == want[2] and v["same"] is False, r)
check("…whose device is not said to lose access", "lost" not in r["devices"], r["devices"])
r, v, new, D = look(base(turn_holds_json={"n9|csqtt": 1}), base())
check("a difference without a name is never “already as in the backup”", v["same"] is False and not any(r.values()) and not v["settings"], (r, v))
r, v, new, D = look(base(), base(panel_settings_json=P._ps_full({})))
check("a setting never touched and the same one saved with its default are no change", v["settings"] == [], v["settings"])
r, v, new, D = look(base(), base(subs__vault_json={"salt": "s"}))
check("encryption set up since the copy is said", v["novault"] is True and look(base(subs__vault_json={"salt": "s"}), base(subs__vault_json={"salt": "s"}))[1]["novault"] is False)

EG = {"g1": {"name": "Europe", "mode": "order", "nodes": ["n1"], "none": "block"}}
r, v, new, D = look(base(), base(panel_settings_json={"exit_groups": EG}))
check("exit groups made since: named as what they are", v["settings"] == ["exit_groups"], v["settings"])
FWD = lambda g: NODE(ifaces={"awg0": {"egress_mode": "forward", "egress_node": "n2", **g, "_lastcfg": {"subnet": "10.8.0.0/24"}}})
r, v, new, D = look(base(nodes_json=FWD({})), base(nodes_json=FWD({"egress_group": "g1"})))
check("…and an interface that went by a node then and by a group now is a change of its routing", r["routes"].get("changed") == ["msk"] and not r["servers"].get("changed"), r)

print("[4] what a node's first report may change")
wg = lambda k, ip, more="": {"public_key": k * 20, "allowed_ips": ip + "/32" + more, "preshared_key": "none"}
rep = lambda *peers, **kw: {"interfaces": {"awg0": {"peers": list(peers)}}, **kw}


def restored(copy, live):
    """A panel that has just started with `copy` on a box that had `live`."""
    _r, _v, _n, D = look(copy, live)
    P._RESTORE_WATCH.clear()
    swap(D)
    return D


def report(D, snap, nid="n1", rid=None, mconf=None):
    """The node's sync → {device's key[:2]: {node/interface: address}} on disk."""
    nodes = P.nodes_load(D["nodes_path"])
    P.restore_take_in(D, nodes, nid, rid or nid, json.loads(json.dumps(snap)), P.roster_view(D["roster_path"])[0], mconf)
    return on(D)


def on(D):
    return {p["pubkey"][:2]: {t["node"] + "/" + t["iface"]: t["ip"] for t in p["targets"]} for p in J(D["roster_path"])["peers"].values()}


EMPTY = {"users.json": {}, "nodes.json": {}, "panel-settings.json": {}}
TWO = {"n1": {"id": "n1", "name": "msk", "ifaces": {"awg0": {}}}, "n2": {"id": "n2", "name": "hel", "ifaces": {"awg0": {}}}}
D = restored(base(nodes_json=TWO), EMPTY)
report(D, rep(wg("K1", "10.8.0.2")))
check("a device given a second node since the copy goes on working there", report(D, rep(wg("K1", "10.8.0.7")), "n2") == {"K1": {"n1/awg0": "10.8.0.2", "n2/awg0": "10.8.0.7"}}, on(D))
D = restored(base(), EMPTY)
check("a device whose address was changed since keeps the one that works", report(D, rep(wg("K1", "10.8.0.44"))) == {"K1": {"n1/awg0": "10.8.0.44"}}, on(D))
D = restored(base(users_json=ROS({"p1": dev("K1", "10.8.0.2"), "p2": dev("K2", "10.8.0.3")})), EMPTY)
check("two devices that swapped addresses since both keep theirs", report(D, rep(wg("K1", "10.8.0.3"), wg("K2", "10.8.0.2"))) == {"K1": {"n1/awg0": "10.8.0.3"}, "K2": {"n1/awg0": "10.8.0.2"}}, on(D))
D = restored(base(), base(users_json=ROS({"p1": dev("K1", "10.8.0.44", user="u1")})))
check("on the box where the owner was shown that change, the copy's address counts", report(D, rep(wg("K1", "10.8.0.44"))) == {"K1": {"n1/awg0": "10.8.0.2"}}, on(D))


def own(D, fn):
    """The owner changes the roster on the restored panel."""
    r = P.roster_own(D["roster_path"], P.roster_view(D["roster_path"])[0])
    fn(r)
    P.roster_save(D["roster_path"], r)


D = restored(base(users_json=ROS({"p1": dev("K1", "10.8.0.2"), "p2": dev("K2", "10.8.0.3")})), EMPTY)
own(D, lambda r: r["peers"].pop("p2"))
check("a device deleted after the restore, before its node is back, stays deleted", report(D, rep(wg("K1", "10.8.0.2"), wg("K2", "10.8.0.3"))) == {"K1": {"n1/awg0": "10.8.0.2"}}, on(D))
D = restored(base(users_json=ROS({"p1": dev("K1", "10.8.0.2"), "p2": dev("K2", "10.8.0.3")})), EMPTY)
own(D, lambda r: r["peers"]["p1"].update(targets=[{**r["peers"]["p1"]["targets"][0], "ip": "10.8.0.50"}]))
own(D, lambda r: r["peers"]["p2"].update(targets=[]))
check("a place or an address the owner changed after the restore stays as the owner left it", report(D, rep(wg("K1", "10.8.0.2"), wg("K2", "10.8.0.3"))) == {"K1": {"n1/awg0": "10.8.0.50"}, "K2": {}}, on(D))
D = restored(base(), EMPTY)
nd = P.nodes_load(D["nodes_path"]); nd["n5"] = {"id": "n5", "name": "later", "ifaces": {"awg0": {}}}; P.nodes_save(D["nodes_path"], nd)
check("nothing is taken in from a node added after the restore", "K5" not in report(D, rep(wg("K5", "10.8.0.9")), "n5"), on(D))
P.Handler.deps = D
sn = {"interfaces": {}, "mrtt_calls": {"on": True}, "csqtt": []}
check("…and it is not asked for a setup of its own", P._mcalls_reply(P.roster_view(D["roster_path"])[0], nd, "n5", "n5", sn) != {"ask": 1})
P.restore_api_post("/api/backup/hide", {}, D)
check("“Hide” leaves the list of nodes, and the command for them, while one is still away", bool(P.restore_open_view(D)))
report(D, rep(wg("K1", "10.8.0.2")))
P.restore_api_post("/api/backup/hide", {}, D)
check("…and puts the notice away once all are back", P.restore_open_view(D) is None)
D = restored(base(), EMPTY); P.restore_api_post("/api/backup/hide", {}, D)
nd = P.nodes_load(D["nodes_path"]); nd["n5"] = {"id": "n5", "name": "later", "ifaces": {"awg0": {}}}; P.nodes_save(D["nodes_path"], nd)
report(D, rep(wg("K1", "10.8.0.2"), wg("K7", "10.8.0.77", ",192.168.5.0/24")))
got = P.restore_open_view(D)
check("…until a node brings something new", bool(got) and got["found"]["n"] == 1, got)
check("the page lists the nodes of the copy, not one added after it", [x["name"] for x in got["nodes"]] == ["msk"], got)
check("the networks behind a device found on a node come with it", [p.get("routes") for p in J(D["roster_path"])["peers"].values() if p["pubkey"][:2] == "K7"] == [["192.168.5.0/24"]], J(D["roster_path"])["peers"])
PAIR = {"n1": {"id": "n1", "name": "msk", "ifaces": {}, "csqtt": {"csqtt1": {"iface": "csqtt1", "line": "mrtt"}}}, "n2": {"id": "n2", "name": "msk2", "ifaces": {}, "failover_of": "n1"}}
D = restored(base(nodes_json=PAIR), EMPTY)
os.makedirs(T + "/mr", exist_ok=True)
subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", T + "/mr/k", "-out", T + "/mr/c", "-days", "9", "-subj", "/CN=c.example"], check=True, capture_output=True)
calls = {"domains": ["c.two.example"], "dk": "a" * 32, "cert": open(T + "/mr/c").read(), "key": open(T + "/mr/k").read()}
report(D, {**sn, "csqtt": [{"iface": "csqtt1", "line": "mrtt", "passwords": {}}]}, "n2", "n1", calls)
got = J(D["nodes_path"])
check("the calls' setup a failover node brings is its primary's too: that one is copied over it at every sync", [(got[i].get("mrtt_srv") or {}).get("domains") for i in ("n1", "n2")] == [["c.two.example"]] * 2, got)
P.Handler.deps = None

print("[5] an exit node back before the nodes that leave by it")
fl = {"A": {"name": "a", "ifaces": {"awg0": {"egress_mode": "forward", "egress_node": "P", "_lastcfg": {"subnet": "10.20.0.0/24"}}}, "links": {"P": {"iface": "swg_a", "peer_address": "10.255.0.1"}}},
      "P": {"name": "p", "ifaces": {}, "links": {"A": {"iface": "swg_p", "peer_address": "10.255.0.0"}}}}
up = {"interfaces": {}, "node_ips": ["192.0.2.9"], "wan_iface": "eth0"}
sub_ = lambda snaps: [e["subnet"] for e in (P.cascade_plan(fl, snaps).get("P") or {}).get("exit") or []]
check("its users keep their way out before their own node has reported", sub_({"P": up}) == ["10.20.0.0/24"], P.cascade_plan(fl, {"P": up}))
check("once it has, its own word counts", sub_({"P": up, "A": {"interfaces": {"awg0": {"meta": {"subnet": "10.30.0.0/24"}}}}}) == ["10.30.0.0/24"])
check("…an interface it does not run any more included", sub_({"P": up, "A": {"interfaces": {"awg9": {"meta": {}}}}}) == [])

print("[6] the new start")


class Went(BaseException):
    pass


def restart(ppid, unit, docker=False, zone="Europe/Paris"):
    """How the panel starts again there: ("exit", code) or ("exec", its TZ)."""
    env, was = dict(os.environ), (os.getppid, os._exit, os.execve, P.time.sleep, P.IN_DOCKER, P._TZ_BOOT, P._restore_cert_place)

    def went(*a):
        raise Went(a)
    os.getppid, P.time.sleep, P.IN_DOCKER, P._TZ_BOOT, P._restore_cert_place = lambda: ppid, lambda s: None, docker, zone, lambda d: None
    os._exit, os.execve = lambda c: went("exit", c), lambda p, a, e: went("exec", e.get("TZ"))
    os.environ.pop("INVOCATION_ID", None)
    os.environ.update({"TZ": "Asia/Tokyo", **({"INVOCATION_ID": "x"} if unit else {})})
    hup = signal.getsignal(signal.SIGHUP)
    try:
        P._restore_restart()
    except Went as e:
        return e.args[0]
    finally:
        os.getppid, os._exit, os.execve, P.time.sleep, P.IN_DOCKER, P._TZ_BOOT, P._restore_cert_place = was
        os.environ.clear(); os.environ.update(env)
        signal.signal(signal.SIGHUP, hup)
        with contextlib.suppress(RuntimeError):
            P._api_lock.release()


check("under systemd its service starts it, with the address saved for the service", restart(1, True) == ("exit", 1), restart(1, True))
got = [restart(1, False, True), restart(77, True), restart(77, True, zone=None)]
check("in Docker, and run by hand, it starts itself, in the time zone it was given", got == [("exec", "Europe/Paris")] * 2 + [("exec", None)], got)
D, f = box(base(), {**base(), "subs/vault.json": {"salt": "s"}, "subs/escrow.json": {}})
os.makedirs(os.path.dirname(D["nodes_path"]) + "/configs")
P._restore_check(D, f, "")
P.IN_DOCKER = True
swap(D)
P.IN_DOCKER = False
sd = os.path.dirname(D["nodes_path"])
Dm, fm = box(base(), base(configs__k_json={}))
P._restore_check(Dm, fm, ""); swap(Dm)
check("…and on bare metal the folder of the configs, where the copy has none", os.path.isdir(os.path.dirname(Dm["nodes_path"]) + "/configs"), os.listdir(os.path.dirname(Dm["nodes_path"])))
Dn, _f = box(base(), base()); P.IN_DOCKER = True; P.restore_at_start(Dn); P.IN_DOCKER = False
check("…and after a start with no restore too", all(os.path.exists(P._sub_dir(Dn) + "/" + n) for n in ("vault.json", "escrow.json")), os.listdir(os.path.dirname(Dn["nodes_path"])))
CF = lambda c: "configs/" + c * 64 + ".conf"
Dv, fv = box({**base(), CF("a"): b"[Interface]\n"}, {**base(), CF("b"): b"[Interface]\n", "subs/vault.json": b"", "subs/escrow.json": b""}); P._restore_check(Dv, fv, "")
at_, mv_, P.IN_DOCKER = [], P._restore_mv, True
P._restore_mv = lambda a, b: (mv_(a, b), at_.append([os.path.exists(P._sub_dir(Dv) + "/" + n) for n in ("vault.json", "escrow.json")]) if b.endswith("/configs") and "/restore/" not in b else None)
swap(Dv); P._restore_mv, P.IN_DOCKER = mv_, False
check("…at the moment the configs are replaced: it starts anew then", at_ == [[True, True]], at_)
check("in Docker every file and folder hidden from the subscription container is there after a restore, or it does not start", all(os.path.exists(sd + "/" + n) for n in ("configs", "subs/vault.json", "subs/escrow.json")), os.listdir(sd))
D, f = box(base(), base())
P._restore_check(D, f, "")
P._restore_ready(D, {"made": 1}, False, False); P.restore_at_start(D)
aw, P.atomic_write = P.atomic_write, lambda *a, **k: (_ for _ in ()).throw(OSError(28, "no space"))
try:
    P.restore_served(D); ok = True
except Exception as e:
    ok = repr(e)
P.atomic_write = aw
check("a full disk at the last note does not stop the panel from serving", ok is True, ok)

print("[7] the upload, and what stays on the disk")
D, f = box(base(), base())
whole = open(f, "rb").read()
P._RESTORE.clear()
half = len(whole) // 2
st, a = P.restore_upload(D, whole[:half], str(len(whole)), "0", "")
uid = a["data"].get("id")
again = P.restore_upload(D, whole[half:half + 5], str(len(whole)), str(half), uid)
st, b = P.restore_upload(D, whole[half:], str(len(whole)), str(half), uid)
check("a file sent in pieces is whole, one of them sent twice too", st == 200 and b["data"].get("phase") == "open" and open(P._restore_dir(D, "up"), "rb").read() == whole, (again, b))
P._RESTORE.clear()
got = [P.restore_upload(D, b"x", *q)[0] for q in ((str(P.RESTORE_UP_MAX + 1), "0", ""), ("5", "9", ""), ("x", "0", ""), ("9", "1", "nobody"))]
check("one too large, pieces that do not fit and another's upload are refused", got == [413, 400, 400, 409], got)
P.restore_upload(D, b"not a backup", "12", "0", "")
check("a file that is no backup is not kept", not os.path.exists(P._restore_dir(D, "up")))
P._restore_check(D, f, ""); P._RESTORE.clear(); P._RESTORE.update(id="r", phase="shown", at=time.time())
P._restore_sweep(D, time.time()); held = os.path.exists(P._restore_dir(D, "raw"))
P._restore_sweep(D, time.time() + 7200)
check("a copy looked at and left goes from the disk after an hour, not before", held and not any(os.path.exists(P._restore_dir(D, n)) for n in ("raw", "new", "up")), os.listdir(P._restore_dir(D)))
nd = P._backup_dir(D)
shutil.copy(f, nd + "/nightly-2026-12-24.swgbackup"); open(nd + "/nightly-2026-12-23.swgbackup", "w").write("junk")
man, P._backup_manifest = P._backup_manifest, lambda p: (_ for _ in ()).throw(OSError(24, "too many open files"))
first = P.backup_nightlies(D); P._backup_manifest = man
got = [(x["id"][8:18], bool(x.get("bad"))) for x in P.backup_nightlies(D)]
check("a nightly copy that could not be read for a moment is not called damaged for good; a damaged one is", first == [] and got == [("2026-12-24", False), ("2026-12-23", True)], (first, got))

print("[8] the command for a panel that does not start")


def cmd(D, f, say="yes\n", *args):
    d = os.path.dirname(D["nodes_path"])
    json.dump({"roster_path": D["roster_path"], "nodes_path": D["nodes_path"], "stats_dir": d + "/stats"}, open(d + "/fleet.json", "w"))
    r = subprocess.run([sys.executable, mod, "restore", f], input=say, capture_output=True, text=True, timeout=120, env={**os.environ, "SWG_PANEL_FLEET": d + "/fleet.json"})
    return r.returncode, r.stdout + r.stderr, os.path.exists(P._restore_dir(D, "ready.json"))


D, f = box(base(), base(nodes_json=b'{"n1": {"na', users_json=ROS({})))
rc, out, ready = cmd(D, f)
check("a panel whose own file is broken is restored: that may be why it does not start, and it is said", rc == 0 and ready and "nodes.json of this panel cannot be read" in out, (rc, out))
P.restore_at_start(D)
check("…and its next start has the copy", J(D["nodes_path"])["n1"]["name"] == "msk" and "p1" in J(D["roster_path"])["peers"])
D, f = box(base(), base())
yes = cmd(D, f)
no = cmd(D, f, "no\n")
cmd(D, f)
P._restore_check(D, f, "")
check("a second look alone takes the yes back too: the files it was about are not the ones that lie there now", not os.path.exists(P._restore_dir(D, "ready.json")))
check("a yes taken back by a later no is taken back", (yes[0], yes[2]) == (0, True) and no[0] != 0 and no[2] is False, (yes, no))
rc, out, ready = cmd(D, mod)
check("another file is refused in words", rc != 0 and "Nothing has changed. This is not a swgPanel backup." in out and not ready, out)
cmd(D, f)
rc, out, ready = cmd(D, mod)
check("…and the yes given before it to a good one does not stay behind without its files", rc != 0 and not ready, out)
open(os.path.dirname(D["nodes_path"]) + "/host_proc", "w").write("updating\n")
rc, out, ready = cmd(D, f)
check("not while the server is being updated", rc != 0 and "updated or reinstalled" in out and not ready, out)
placed, cp, cw = [], P._restore_cert_place, P._restore_cert_wanted
D, f = box(base(), base())
P._restore_check(D, f, ""); put(P._restore_dir(D, "raw"), {"tls/fullchain.pem": b"C", "tls/key.pem": b"K"})
P._restore_ready(D, {"made": 1}, False, False, late=True)
P._restore_cert_place, P._restore_cert_wanted = lambda d: placed.append(os.path.exists(P._restore_dir(d, "cert", "key.pem"))), lambda d: placed.append("asked") or True
P.restore_at_start(D)
P._restore_cert_place, P._restore_cert_wanted = cp, cw
check("the old certificate is decided on at the panel's start, which knows its address, and is there for it", placed == ["asked", True], placed)

shutil.rmtree(T, ignore_errors=True)
print("\n%s" % ("FAILED: " + ", ".join(FAILS) if FAILS else "ok"))
sys.exit(1 if FAILS else 0)
