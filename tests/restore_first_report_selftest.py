#!/usr/bin/env python3
"""Self-test — A RESTORE ON A NEW SERVER AND THE NODES THAT COME BACK TO IT: which nodes the restored panel had led, what each may
bring with its first report, for how long the owner's yes holds, a second restore on top of the first, and the way back when the
new start fails. restore_details_selftest.py holds the rest, and the helpers.

Run: python3 tests/restore_first_report_selftest.py      (0 = pass)
     --perturb-<name>  one line of the panel undone; the names and what each must turn red are in PLANTS
"""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "restore_details_selftest.py"), encoding="utf-8").read()
exec(_src[_src.index("import contextlib"):_src.index("# flag:")])

# flag: (the line, what it becomes) — each fix undone on its own
PLANTS = {
    "text": ("    except ValueError:                                     # bytes that are no text", "    except ZeroDivisionError:"),
    "armed": ("    if isinstance(ready, dict) and n >= 2:", "    if False:"),
    "baks": ("            for b in _state_backups(p):\n                os.unlink(b)\n            if os.path", "            if os.path"),
    "wayback": ('    with contextlib.suppress(OSError):                      # old/ stays', '    _restore_rm(_restore_dir(deps, "old"))\n    with contextlib.suppress(OSError):                      # old/ stays'),
    "prev": ('os.replace(os.path.join(rd, "open.prev.json"), os.path.join(rd, "open.json"))', "pass"),
    "awaited": ('return (set(op.get("nodes") or ()) - set(op.get("led") or ()) - set(op.get("back") or ())) & set(', "return set() & set("),
    "removed": (" & set(nodes or op.get(\"nodes\") or ())", ""),
    "taken": (' and not restore_agreed(deps, nid, ifn, cred, "psk"):', ":"),
    "atstart": ('d if _restore_sound(x, d) else {} for x in', "d for x in"),
    "hour": ('if d[0] != "*"] and time.time()', 'if d[0] != "*"] and 0 * time.time()'),
    "unseen": ('    if todo and not (led and op.get("whole")):', "    if todo:"),
    "late": ("if nid != rid and set(holds) &", "if False and set(holds) &"),
    "question": ("                    if isinstance(have, dict):              # what goes back", "                    if True:              # what goes back"),
    "runs": ("    if not led and rid == nid:\n        # a call server", "    if False:\n        # a call server"),
    "names": ('and not (t[0] and t[2].get("adopt_users"))]', "]"),
    "nobody": ('todo = [t for t in todo if not (t[0] and not t[2].get("passwords"))]', "todo = list(todo)"),
    "password": ("next((i for i in known.get(c) or () if here(i)), (known.get(c) or [None])[0])", "(known.get(c) or [None])[-1]"),
    "place": ("[dict(t, ip=ip) if t is at else t for t in peers[pid][\"targets\"]]", '[t for t in peers[pid]["targets"] if t is not at] + f["targets"]'),
    "psk": ('if f["psk"] and f["psk"] != peers[pid].get("psk") and', "if False and"),
    "address": (r'ip = ip if re.fullmatch(r"[0-9]{1,3}(\.[0-9]{1,3}){3}", ip) else ""', "ip = ip"),
    "swapped": ("and i != pid and i not in own and", "and i != pid and"),
    "counters": ('    if op.get("rebase"):', "    if False:"),
    "samebox": ('token(now[1][i]) == token(copy[1][i])', "True"),
    "press": ('                    ov.pop("restart", None)\n', "                    pass\n"),
    "marks": ('"superseded_box", "uninstalled", "transfer", "xfer")\n_RESTORE_SECTION', ")\n_RESTORE_SECTION"),
    "moved": ("            _restore_address_kept(deps, nid, rec, have)", "            pass"),
    "takeover": ('if isinstance(ov, dict) and ov.get("adopt_foreign"):   # a take-over', "if False:   # a take-over"),
    "port": (" or k in moved for k, ip", " for k, ip"),
    "holder": ('p.get("user_id") != q.get("user_id") and any(', "False and any("),
    "limits": ("or i in cuts[id(r)])", ")"),
    "astray": ('ov.get("egress_mode") == "forward" and ov.get("egress_node") in b_nodes', "False"),
    "rekey": ('and not sb[k].get("key_blob")}', "and False}"),
    "events": ('own = ["events.jsonl"] if _restore_same_box(', "own = [] if _restore_same_box("),
    "moving": ('if isinstance(c, dict) and (c.get("removing") or moved and node_migrating(', "if False and (node_migrating("),
    "dead": ('.get("at") or 0) < 86400', '.get("at") or 0) < 1e12'),
    "names2": ("for c, i in put.items() if nid == rid and runs & set(put) else ():", "for c, i in ():"),
    "justmade": ("if nid == rid and runs & set(put) else ():", "if nid == rid else ():"),
    "backshut": ("i in again or i not in pa and not dead(b_ros, pb[i])]", "i in again or i not in pa]"),
    "nolist": ('_restore_same_box(deps, _restore_now({**deps, "restore_lost": set()}), [', "_restore_same_box(deps, [_restore_json(deps[k]) for k in ('roster_path', 'nodes_path')], ["),
    "handed": ('"iface_order", "turn_order", "stats_file")', '"iface_order", "turn_order")'),
    "handed2": ('if k != "p2p_port"}', "}"),
    "handed3": ('"groups", "p2p_next") and', '"groups") and'),
    "zero": ('if v not in (None, "", {}, [])}', "if v}"),
    "direct": (' and ov.get(k) != "direct"}', "}"),
    "node": ("plain(a_nodes[i]) != plain(b_nodes[i])])", 'any(a_nodes[i].get(k) != b_nodes[i].get(k) for k in _FO_NODE_LOCAL)])'),
    "asked": ("_fp_prune(rec, _FP_EXCLUDE_PATS)[0].items()", "rec.items()"),
    "more": (' for k in keys} | more)}', ' for k in keys})}'),
    "lists": ("        if _list_lacks and restore_lists_wait(Handler.deps, nid):", "        if False:"),
    "dialin": ('and not (x.get("kept") and not x.get("enabled"))]', "]"),
    "filled": ('or c.get("failover_of") and fo_exit_unfilled(known.get(eid)))', ")"),
    "again": ('if uid and uid == _RESTORE_PART.get("whole")', "if False"),
    "going": ('            r["phase"], yes = "going", False', '            yes = False'),
    "hide": ('(op.get("hidden") and not any(i in nodes and i not in op["back"] for i in op.get("nodes") or ()))', '(op.get("hidden"))'),
    "noplace": (' and not peers[i].get("user_id") and peers[i].get("targets")]', ' and not peers[i].get("user_id")]'),
    "subs": ('            _netctl_enqueue(deps, "restart", ["sub"]) ', "            pass "),
    "clock": (" and x <= os.path.basename(dst)), reverse", "), reverse"),
    "hidden": ('        if IN_DOCKER and not os.environ.get("SWG_BACKUPS_HIDDEN"):', "        if False:"),
    "room": ("free < times * need + BACKUP_SPARE", "free < 2 * need + BACKUP_SPARE"),
    "listed": ("        backup_head(f, newer=True)", "        backup_head(f)"),
    "shape": ('"users": len(q["passwords"]) if isinstance(q.get("passwords"), dict) else 0', '"users": len(q.get("passwords") or {})'),
    "link": ("os.link(os.path.realpath(path), t)", "os.link(path, t)"),
    "transfer": ('if no and no.get("say"):', "if False:"),
    "odd": ("                raise ValueError                            # it reads", "                pass                            # it reads"),
    "answer": ("    except EOFError:", "    except ZeroDivisionError:"),
}
src = open(PANEL, encoding="utf-8").read()
for a in sys.argv[1:]:
    old, new = PLANTS[a.replace("--perturb-", "", 1)]
    assert src.count(old) == 1, "anchor lost: " + a
    src = src.replace(old, new)
exec(_src[_src.index('T = tempfile.mkdtemp'):_src.index('print("[1]')])
P._restore_try = lambda deps, new: None                      # the trial start is restore_selftest.py's
a_ = _src.index("wg = lambda k"); exec(_src[a_:_src.index("EMPTY = {", a_)])
EMPTY = {"users.json": {}, "nodes.json": {}, "panel-settings.json": {}}
rd = lambda D, n: P._restore_dir(D, *n.split("/"))
peers = lambda D: {p["pubkey"][:2] or p.get("csqtt_password"): p for p in J(D["roster_path"])["peers"].values()}
op = lambda D: P._restore_json(rd(D, "open.json"))


def own(D, fn):
    """The owner changes the roster on the restored panel."""
    r = P.roster_own(D["roster_path"], P.roster_view(D["roster_path"])[0])
    fn(r)
    P.roster_save(D["roster_path"], r)


def armed(copy, live):
    """A box where the owner has said yes and the panel has not started yet."""
    _r, _v, _n, D = look(copy, live)
    P._restore_ready(D, {"made": 7}, False, False)
    return D


print("[1] the start that swaps, and the way back")
D = armed(base(), base(users_json=ROS({})))
open(D["roster_path"], "wb").write(b"\xff\xfe not text")
try:
    P.restore_at_start(D); got = ""
except Exception as e:
    got = repr(e)
check("a present users.json that is no text does not stop the start", got == "" and "K1" in peers(D) and not os.path.exists(rd(D, "ready.json")), got)
D = armed(base(), base(users_json=ROS({"p7": dev("K7", "10.8.0.7")})))
creds_, P._restore_creds = P._restore_creds, lambda *a: (_ for _ in ()).throw(RuntimeError("cannot"))
fell = []
for _ in range(4):
    try:
        P.restore_at_start(D); fell.append("")
    except RuntimeError as e:
        fell.append(str(e))
P._restore_creds = creds_
check("a start that fails before the panel is up goes back after two of them", fell == ["cannot", "cannot", "", ""] and set(peers(D)) == {"K7"} and J(rd(D, "last.json")).get("failed") is True
      and not os.path.exists(rd(D, "ready.json")), (fell, peers(D)))
D = armed(base(), base(users_json=ROS({"p7": dev("K7", "10.8.0.7")})))
open(D["roster_path"] + ".bak.%d" % (time.time() + 60), "w").write(json.dumps(ROS({"p7": dev("K7", "10.8.0.7")})))
P.restore_at_start(D); P.restore_served(D)
open(D["roster_path"], "w").write('{"users": {')
check("a restored file that is damaged later is put right from the copy, not from what was before it", set(p["pubkey"][:2] for p in P.load_critical(D["roster_path"], {})["peers"].values()) == {"K1"})
D = armed(base(), base(users_json=ROS({"p7": dev("K7", "10.8.0.7")}))); P.restore_at_start(D); P.restore_served(D)
P._restore_check(D, None, "", undo=True); P._restore_shown(D)
save_, P.atomic_write = P.atomic_write, lambda p, *a, **k: (_ for _ in ()).throw(OSError(28, "full")) if p.endswith("ready.json") else save_(p, *a, **k)
with contextlib.suppress(OSError):
    P._restore_ready(D, {"made": 1}, False, True)
P.atomic_write = save_
check("a yes that cannot be written (a full disk) does not cost the way back", os.path.exists(rd(D, "old/users.json")) and os.path.exists(rd(D, "old.json")))

print("[2] a second restore on top of the first")
TWO = {i: {"id": i, "name": n, "token_sha": "t" + i, "ifaces": {"awg0": {}}} for i, n in (("n1", "msk"), ("n2", "hel"))}
wrong = base(nodes_json=TWO, users_json=ROS({"p1": dev("K1", "10.8.0.2", user="u1")}), panel_settings_json={"api": {"tokens": ["old"]}})
right = base(nodes_json={**TWO, "n2": {**TWO["n2"], "token_sha": "newer"}}, users_json=ROS({"p1": dev("K1", "10.8.0.3", user="u1")}), panel_settings_json={"api": {"tokens": ["right"]}})
D = restored(wrong, EMPTY)
check("a new box takes the copy's tokens for other programs", J(D["panel_settings_path"]).get("api") == {"tokens": ["old"]}, J(D["panel_settings_path"]))
report(D, rep(wg("K1", "10.8.0.2")))
d2 = os.path.join(T, "right"); put(d2, right); P.backup_make(deps_of(d2), T + "/right.file")
P._restore_check(D, T + "/right.file", ""); P._restore_shown(D); P._restore_ready(D, {"made": 2}, False, False)
nw = J(rd(D, "new/nodes.json"))
check("a node still away since the first restore is taken from the second copy whole, its token too", nw["n2"]["token_sha"] == "newer", nw["n2"])
check("…and so are the tokens for other programs", J(rd(D, "new/panel-settings.json")).get("api") == {"tokens": ["right"]}, J(rd(D, "new/panel-settings.json")))
was = op(D)
shutil.copytree(os.path.dirname(D["roster_path"]), T + "/fork")
P.restore_at_start(D); D = deps_of(os.path.dirname(D["roster_path"])); P.restore_served(D)
check("the node that is back counts as led, the one still away does not", (op(D)["led"], op(D)["nodes"]) == (["n1"], ["n1", "n2"]), op(D))
got = report(D, rep(wg("K1", "10.8.0.8"), wg("K5", "10.8.0.5")), "n2")
check("what the one still away brings is taken in: its new device, and a place nobody was shown", got.get("K5") == {"n2/awg0": "10.8.0.5"} and got["K1"].get("n2/awg0") == "10.8.0.8", got)
F = deps_of(T + "/fork")
P.restore_at_start(F); P.restore_at_start(F); P.restore_at_start(F)
check("a second restore that does not start leaves the first as it was: its nodes are still awaited", op(F) == was, (op(F), was))

print("[3] whose word counts on a node")
D = restored(base(), base()); got = report(D, rep(wg("K1", "10.8.0.2"), wg("K6", "10.8.0.6")))
check("on a node this panel led, a device it never knew (deleted before the restore, its node away) does not come back", set(got) == {"K1"}, got)
D, f = box(base(), base(users_json=b"\xff")); D["restore_lost"] = set(); P._restore_check(D, f, ""); P._restore_shown(D); D.pop("restore_lost"); swap(D); got = report(D, rep(wg("K1", "10.8.0.2"), wg("K6", "10.8.0.6")))
check("…unless the old list could not be read: then nobody was shown it", set(got) == {"K1", "K6"}, got)
D = restored(base(), base(users_json=ROS({"p1": dev("K1", "10.8.0.2", user="u1"), "p8": dev("K8", "10.8.0.8")})))
report(D, rep(wg("K1", "10.8.0.2"), wg("K8", "10.8.0.8"))); cred = "K8" * 20
now_, one = time.time, P.restore_agreed(D, "n1", "awg0", cred)
P.time.time = lambda: now_() + 40 * 86400; two = P.restore_agreed(D, "n1", "awg0", cred); P.time.time = now_
check("the yes to losing a device holds until its node has been told, not for months", (one, two) == (True, False), (one, two))
FO = {"n1": {"id": "n1", "name": "msk", "ifaces": {"awg0": {}}}, "n2": {"id": "n2", "name": "msk2", "ifaces": {"awg0": {}}, "failover_of": "n1"}}
D = restored(base(nodes_json=FO, users_json=ROS({})), EMPTY)
report(D, rep(wg("K3", "10.8.0.3"))); got = report(D, rep(wg("K4", "10.8.0.3")), "n2", "n1")
check("a failover node that is behind does not take an address from the device its primary named", got == {"K3": {"n1/awg0": "10.8.0.3"}}, got)

D = restored(base(nodes_json=TWO), EMPTY)
own(D, lambda r: P.unassign_peer(next(iter(r["peers"].values())), False, "", 5)); mine = peers(D)["K1"]["psk"]
got = report(D, rep({**wg("K1", "10.8.0.2"), "preshared_key": "OLD"}))
check("a device taken from its user after the restore stays taken: a node that comes later does not bring its old key back", mine and peers(D)["K1"]["psk"] == mine, peers(D)["K1"])
D = restored(base(nodes_json=TWO), EMPTY); report(D, rep(wg("K1", "10.8.0.2")))
nd = P.nodes_load(D["nodes_path"]); del nd["n2"]; P.nodes_save(D["nodes_path"], nd)
P.backup_make(D, T + "/ownnight"); P._restore_check(D, T + "/ownnight", ""); v_ = P._restore_shown(D)[0]
check("a node removed for good is not waited for: this panel's own copy is its own again", v_["own"] is True, v_.get("own"))
P._restore_ready(D, {"made": 3}, False, False); P._RESTORE_WATCH.clear(); swap(D)
check("…also at the start that puts it in place", op(D).get("fresh") is False, op(D))

print("[4] a node that comes to a new box goes on as it runs")
IF = {"n1": {"id": "n1", "name": "msk", "ifaces": {"awg0": {"listen_port": 51820, "_synced": {"listen_port": 51820}, "_drift": {"mtu": 1}}}}}
_r, _v, new, D = look(base(nodes_json=IF), EMPTY); n = new("nodes.json")["n1"]["ifaces"]["awg0"]
check("a port changed since the copy is a question to the owner there, not an order", n == {"listen_port": 51820, "_synced": {"listen_port": 51820}}, n)
_r, _v, new, D = look(base(nodes_json=IF), base(nodes_json=IF)); n = new("nodes.json")["n1"]["ifaces"]["awg0"]
check("…and an order on the box it was made on", n == {"listen_port": 51820}, n)
CS = {"n1": {"id": "n1", "name": "msk", "ifaces": {}, "csqtt": {"csqtt1": {"iface": "csqtt1", "listen": "0.0.0.0:7000", "stopped": True}}}}
row = lambda pws, **kw: {"interfaces": {}, "csqtt": [{"iface": "csqtt1", "listen": "0.0.0.0:443", "line": "2.6", "max_passwords": 50, "params": {}, "passwords": pws, **kw}]}
D = restored(base(nodes_json=CS), EMPTY); report(D, row({"pw1": {"ip": "10.9.0.7"}})); n = J(D["nodes_path"])["n1"]["csqtt"]["csqtt1"]
check("a call server goes on at its port, on its line, running", (n.get("listen"), n.get("line"), n.get("stopped")) == ("0.0.0.0:443", "2.6", None), n)
check("a user found on it can be told from another by its address there", peers(D)["pw1"]["title"] == "csqtt1 10.9.0.7", peers(D)["pw1"])
nd = P.nodes_load(D["nodes_path"]); nd["n1"]["csqtt"]["csqtt1"]["stopped"] = True; P.nodes_save(D["nodes_path"], nd)
report(D, row({"pw1": {}})); check("…asked once: what the owner sets afterwards stays", J(D["nodes_path"])["n1"]["csqtt"]["csqtt1"].get("stopped") is True)
D = restored(base(nodes_json=CS), EMPTY); report(D, row({})); got = report(D, row({"pw1": {}, "pw2": {}}))
check("a call server that could not read its users at first is asked again", {"pw1", "pw2"} <= set(peers(D)), got)
D = restored(base(nodes_json=CS), EMPTY); report(D, row({"pw1": {}}, adopt_users={"pw1": {"comment": "Vera phone"}}))
check("one that hands up its users with their names is left to the import that reads them", "pw1" not in peers(D), peers(D))
PW2 = {"p1": {**dev("", node="n1"), "csqtt_password": "same", "pubkey": "", "disabled": True, "targets": [{"node": "n1", "iface": "csqtt1", "ip": "", "type": "csqtt"}]},
       "p2": {**dev("", node="n2"), "csqtt_password": "same", "pubkey": "", "targets": [{"node": "n2", "iface": "csqtt1", "ip": "", "type": "csqtt"}]}}
D = restored(base(nodes_json={**CS, "n2": {**CS["n1"], "id": "n2", "name": "hel"}}, users_json=ROS(PW2)), EMPTY); report(D, row({"same": {}}))
got = [[t["node"] for t in p["targets"]] for _i, p in sorted(J(D["roster_path"])["peers"].items())]
check("one password on two servers is two devices: neither gets the other's place", got == [["n1"], ["n2"]], got)
LIM = dev("K1", "10.8.0.2", user="u1", dns="9.9.9.9"); LIM["targets"] = [{**LIM["targets"][0], "primary": "backup", "overrides": {"mtu": 1280}}, {"node": "n2", "iface": "awg0", "ip": "10.7.0.2", "type": "awg"}]
D = restored(base(nodes_json=TWO, users_json=ROS({"p1": LIM, "p2": dev("K2", "10.8.0.3")})), EMPTY)
report(D, rep(wg("K2", "10.8.0.2"), wg("K1", "10.8.0.3"))); p, q = peers(D)["K1"], peers(D)["K2"]
check("a device at another address keeps its place in the list and all that was set there", [(t["node"], t["ip"]) for t in p["targets"]] == [("n1", "10.8.0.3"), ("n2", "10.7.0.2")]
      and (p["targets"][0].get("overrides"), p["targets"][0].get("primary")) == ({"mtu": 1280}, "backup"), p["targets"])
check("…and two that swapped addresses both work", [t["ip"] for t in q["targets"]] == ["10.8.0.2"], q["targets"])
D = restored(base(), EMPTY); report(D, rep({**wg("K1", "10.8.0.2"), "preshared_key": "PSKNEW"}))
check("a pre-shared key renewed since the copy is the one that works", peers(D)["K1"]["psk"] == "PSKNEW", peers(D)["K1"])
D = restored(base(), EMPTY); report(D, {"interfaces": {"awg0": {"peers": [{"public_key": "K1" * 20, "allowed_ips": "(none)", "preshared_key": "(none)"}]}}})
check("a peer that has no address on the node keeps the one in the copy", peers(D)["K1"]["targets"][0]["ip"] == "10.8.0.2" and peers(D)["K1"]["psk"] == "", peers(D)["K1"])
P.LEDGER.recs = {("n1", "awg0", "p1"): (5, 5, 100, None), ("n1", "awg0", "p2"): (5, 5, time.time() + 9, None)}
D = restored(base(), EMPTY); P.restore_rebase(D)
check("the traffic counters of the copy are not carried on from: days of it would count as today's", [k[2] for k in P.LEDGER.recs] == ["p2"], P.LEDGER.recs)
P.LEDGER.recs = {}
P.Handler.deps = D
check("a node is not told to drop its site lists while this panel has not got them all", (P.restore_lists_wait(D, "n1"), P.restore_lists_wait(restored(base(), base()), "n1")) == (True, False)
      and re.search(r"if _list_lacks and restore_lists_wait\(Handler\.deps, nid\):\n\s+_list_manifest = \{\}", src) is not None)

print("[5] what stays this box's own")
SET = lambda who: {"panel_settings_json": {"api": {"tokens": [who]}}}
api = lambda c, l: look(c, l)[2]("panel-settings.json").get("api")
own_ = lambda tok: {"n0": {"id": "n0", "name": "self", "token_sha": tok, "ifaces": {}}}
check("a new server with a user of its own takes the copy's tokens for other programs", api(base(**SET("copy")), {**EMPTY, "users.json": {"users": {"zz": {"name": "test"}}, "peers": {}}}) == {"tokens": ["copy"]})
check("so does one set up again on the same machine, whose own node has its old id", api(base(nodes_json=own_("a"), **SET("copy")), {**EMPTY, "nodes.json": own_("b")}) == {"tokens": ["copy"]})
check("the same panel keeps its own", api(base(nodes_json=own_("a"), **SET("copy")), {**EMPTY, "nodes.json": own_("a"), "panel-settings.json": {"api": {"tokens": ["mine"]}}}) == {"tokens": ["mine"]})
_r, _v, new, D = look(base(), base(nodes_json=NODE(superseded_box={"token_sha": "z"}, uninstalled=5, transfer={"state": "done"}))); n = new("nodes.json")["n1"]
check("what became of a node's server since stays known: the way back to the old one, removed, given away", (n.get("superseded_box"), n.get("uninstalled"), n.get("transfer")) == ({"token_sha": "z"}, 5, {"state": "done"}), n)
D, f = box(base(nodes_json=NODE(endpoint_host="203.0.113.10", default_egress_ip="203.0.113.10")), base(nodes_json=NODE(endpoint_host="198.51.100.7")))
D["node_snaps"] = {"n1": {"node_ips": ["198.51.100.7"]}}; P._restore_check(D, f, ""); n = J(rd(D, "new/nodes.json"))["n1"]
check("a node moved to another server since does not get the old one's addresses back", (n.get("endpoint_host"), n.get("default_egress_ip")) == ("198.51.100.7", None), n)
_r, _v, new, D = look(base(nodes_json=NODE(csqtt={"csqtt1": {"iface": "csqtt1", "restart": 3}})), EMPTY)
check("an old press of “Restart” is not carried out once more on a new server", new("nodes.json")["n1"]["csqtt"]["csqtt1"] == {"iface": "csqtt1"}, new("nodes.json"))
_r, _v, new, D = look(base(nodes_json=NODE(csqtt={"csqtt1": {"adopt_foreign": 1}})), EMPTY)
check("a take-over under way in the copy is no server of ours", new("nodes.json")["n1"]["csqtt"] == {}, new("nodes.json"))

X = lambda i, **kw: {"id": i, "label": i, "producer": "imported", "provider": "profile", "enabled": True, "device": "wgx-" + i, **kw}

print("[6] what the owner is told before the yes")
sv = lambda **kw: NODE(ifaces={"awg0": kw})
r, v, new, D = look(base(nodes_json=sv(listen_port=51820)), base(nodes_json=sv(listen_port=443)))
check("a server that goes back to another port: its devices lose access, by name", r["devices"].get("lost") == ["Anna / k1"], r)
two = {"users": {"u1": {"name": "Anna"}, "u2": {"name": "Boris"}}, "version": 1}
r, v, new, D = look(base(users_json={**two, "peers": {"p1": dev("K1", "10.8.0.2", user="u1")}}), base(users_json={**two, "peers": {"p1": dev("K9", "10.8.0.2", user="u2")}}))
check("a device given to somebody else since, with a new key: the one who had it gets in again", r["devices"].get("back") == ["Anna / k1"] and r["devices"].get("lost") == ["Boris / k9"], r["devices"])
use = {"_vol_snap": lambda: ([], [], {}, {}, 0), "_vol_base": lambda *a: None, "_vol_used": lambda *a: (80 * 10 ** 9, 0)}
keep_ = {k: getattr(P, k) for k in use}; [setattr(P, k, f_) for k, f_ in use.items()]; P.LEDGER.on = True
vol = lambda gb: ROS({"p1": dev("K1", "10.8.0.2", user="u1", id="p1")}, users={"u1": {"id": "u1", "name": "Anna", "volume": {"c": gb * 10 ** 9, "period": "m", "at": "cut"}}})
r, v, new, D = look(base(users_json=vol(50)), base(users_json=vol(200)))
[setattr(P, k, f_) for k, f_ in keep_.items()]; P.LEDGER.on = False
check("a user the copy's lower traffic limit cuts at once is named", r["devices"].get("lost") == ["Anna / k1"], r)
r, v, new, D = look(base(nodes_json=NODE(fast_lane=0)), base())
check("a setting that is off in the copy and at its default now is a difference", v["same"] is False and r["nodes"].get("changed") == ["msk"], (r, v["same"]))
r, v, new, D = look(base(nodes_json=NODE(iface_order=0)), base())
check("…and one no row names still keeps the page from saying that nothing is different", v["same"] is False and not any(r.values()), (r, v["same"]))
# the guard of the one rule: a record is compared whole, so a field nobody has thought of here has its row the day it is made
NEW = {"a_field_of_tomorrow": "x"}
U1 = {"u1": {"name": "Anna"}}
for what, then, k, want in (("a node", {"nodes_json": NODE(**NEW)}, "nodes", ["msk"]), ("an interface", {"nodes_json": NODE(ifaces={"awg0": NEW})}, "servers", ["msk/awg0"]),
                            ("a call server", {"nodes_json": NODE(csqtt={"csqtt1": NEW})}, "servers", ["msk/csqtt1"]), ("an exit", {"nodes_json": NODE(exits=[{**X("aaaa0001"), **NEW}])}, "exits", ["msk / aaaa0001"]),
                            ("a user", {"users_json": ROS({}, users={"u1": {"name": "Anna", **NEW}})}, "users", ["Anna"]), ("a device", {"users_json": ROS({"p1": dev("K1", **NEW)})}, "devices", ["k1"]),
                            ("a group", {"users_json": ROS({}, groups={"g1": {"name": "Friends", **NEW}})}, "groups", ["Friends"])):
    now_ = json.loads(json.dumps(then).replace(', "a_field_of_tomorrow": "x"', "").replace('"a_field_of_tomorrow": "x"', ""))
    r, v, new, D = look(base(**then), base(**now_))
    check("a new field of " + what + " has its row", r[k].get("changed") == want and not v["same"], (r, v["same"]))
r, v, new, D = look(base(panel_settings_json=NEW), base())
check("…and one of the settings is a change of the settings", v["settings"] == ["display"], v["settings"])
r, v, new, D = look(base(users_json=ROS({}, messages={"m1": {"text": "hello"}})), base(users_json=ROS({}, messages={"m1": {"text": "corrected"}})))
check("a message to users that goes back is named beside the settings", v["settings"] == ["messages"] and not v["same"], v)
r, v, new, D = look(base(nodes_json=NODE(offline_said=1, ignore_ifaces=["x"], fp={"a": 1})), base(nodes_json=NODE()))
check("what is no setting of a node is no change of it", not r["nodes"], r["nodes"])
r, v, new, D = look(base(), base(users_json=ROS({"p1": dev("K1", "10.8.0.2", user="u1", p2p_port=20000)}, p2p_next=20001), nodes_json={"n1": {**base()["nodes.json"]["n1"], "stats_file": "stats-n1.json"}}))
check("…nor what the panel hands out by itself, as an update does to every record", not any(r.values()) and not v["settings"], (r, v["settings"]))
r, v, new, D = look(base(nodes_json=sv(egress_mode="direct")), base(nodes_json=sv()))
check("traffic that leaves directly, said or not, is no change of routes", "changed" not in r["routes"], r["routes"])
r, v, new, D = look(base(nodes_json=NODE(default_egress_ip="203.0.113.9")), base())
check("another address for a node's traffic is a change of the node", r["nodes"].get("changed") == ["msk"], r["nodes"])

W1 = {"wdtt1": {"iface": "wdtt1", "listen": "0.0.0.0:7000"}}
for name, rec, want in (("comes back, but with a new key", W1, {"rekey": ["msk/wdtt1"]}), ("whose key is in the vault just comes back", {"wdtt1": {**W1["wdtt1"], "key_blob": {"ct": "x"}}}, {"back": ["msk/wdtt1"]})):
    r, v, new, D = look(base(nodes_json=NODE(wdtt=rec)), base())
    check("a WDTT server deleted since the copy " + name, r["servers"] == want, r["servers"])
r, v, new, D = look(base(), base(nodes_json={**base()["nodes.json"], "n3": {"id": "n3", "name": "ams", "ifaces": {"awg0": {"egress_mode": "forward", "egress_node": "n1"}}}}))
check("a node made since that leaves by another one is named as losing that way", r["nodes"] == {"left": ["ams"], "astray": ["ams"]}, r["nodes"])
r, v, new, D = look(base(users_json=ROS({"p1": dev("K1", "10.8.0.2", user="u1", disabled=True), "p2": dev("K2", "10.8.0.3")})), EMPTY)
check("on a new server a device that is blocked in the copy is not said to come back", r["devices"] == {"back": ["k2"]} and v["own"] is False, (r["devices"], v["own"]))
D = restored(base(users_json=ROS({"p1": dev("K1", "10.8.0.2", user="u1"), "p2": dev("K2", "10.8.0.3", disabled=True), "p3": dev("K3", "10.8.0.4")})), EMPTY)
report(D, {"interfaces": {"awg0": {"peers": []}}}); v = P.restore_open_view(D)
check("a server that was only just made again has nobody yet: nobody is named", (v["again"], v["cut"]) == ([], []), v)
D = restored(base(users_json=ROS({"p1": dev("K1", "10.8.0.2", user="u1"), "p2": dev("K2", "10.8.0.3", disabled=True), "p3": dev("K3", "10.8.0.4")})), EMPTY)
report(D, rep(wg("K2", "10.8.0.3"), wg("K3", "10.8.0.4"))); v = P.restore_open_view(D)
check("who was blocked since the copy and works again is named, and who worked and is cut", (v["again"], v["cut"]) == (["Anna / k1"], ["k2"]), v)
ros = J(D["roster_path"]); [p_.update(disabled=True) for p_ in ros["peers"].values() if p_["pubkey"][:2] == "K1"]; P.roster_save(D["roster_path"], ros)
check("…until the owner has blocked them again", P.restore_open_view(D)["again"] == [], P.restore_open_view(D)["again"])
LOG = lambda who: ('{"eid":1,"who":"%s"}\n' % who).encode()
D = restored(base(events_jsonl=LOG("copy")), base(events_jsonl=LOG("now"))); evs = open(os.path.join(os.path.dirname(D["roster_path"]), "events.jsonl")).read()
check("this panel's own list of what was done goes on", '"now"' in evs and "Restored from a backup" in evs, evs)
D = restored(base(events_jsonl=LOG("copy")), {**EMPTY, "events.jsonl": LOG("now")}); evs = open(os.path.join(os.path.dirname(D["roster_path"]), "events.jsonl")).read()
check("…and a new server takes the copy's", '"copy"' in evs and '"now"' not in evs, evs)
NOW = int(time.time())
for name, rec, seen_, want in (("is on its way to another server", {"rebuild": {"at": NOW - 60}}, NOW - 90, "moving"), ("has come there and builds its interfaces", {"rebuild": {"at": NOW - 60}, "create": {"awg0": {}}}, NOW, "moving"),
                               ("is being removed", {"removing": True}, NOW, "moving"), ("has come back from that", {"rebuild": {"at": NOW - 60}}, NOW, None), ("was moved long ago and is dead now", {"rebuild": {"at": NOW - 90000}}, 0, None)):
    D = deps_of(os.path.join(T, "w" + name.replace(" ", "-"))); put(os.path.dirname(D["roster_path"]), base(nodes_json=NODE(**rec))); D["node_seen"] = {"n1": seen_}
    got = P._restore_waits(D); check("a restore while a node " + name + (" waits" if want else " starts"), (got or {}).get("code") == want and (got is None or got["say"] == "msk"), got)

print("[7] the page's requests")
D, f = box(base(), base()); data = open(f, "rb").read(); P._RESTORE.clear(); P._RESTORE_PART.update(id="", whole="")
half = len(data) // 2
u = P.restore_upload(D, data[:half], str(len(data)), "0", "")[1]["data"]["id"]
one = P.restore_upload(D, data[half:], str(len(data)), str(half), u); again = P.restore_upload(D, data[half:], str(len(data)), str(half), u)
check("the last piece sent again, its answer lost, is the same upload", one[0] == again[0] == 200 and one[1] == again[1], again)
seen = []
P._restore_check(D, f, ""); vw, hs, va = P._restore_shown(D); P._RESTORE.clear(); P._RESTORE.update(id="r", phase="shown", hash=hs, head={"made": 1}, undo=False, src=f)
shown_, P._restore_shown = P._restore_shown, lambda deps: (seen.append(P._RESTORE["phase"]), shown_(deps))[1]
got = P.restore_api_post("/api/backup/restore", {"id": "r", "hash": "other"}, D); P._restore_shown = shown_
check("while a yes is being carried out nobody reads “shown”, and a refusal gives the list back", seen == ["going"] and got[0] == 409 and P._RESTORE["phase"] == "shown", (seen, got, P._RESTORE.get("phase")))
P._RESTORE.clear()
fo = {"id": "n2", "name": "hel", "failover_of": "n1", "exits": [X("aaaa0001", kept="listed"), X("aaaa0002", kept="listed")]}
got, err = P._validate_exits([X("aaaa0001"), X("aaaa0002")], fo, prev=fo["exits"])
check("a failover node's exits still without their settings stay marked when its list is saved: the node keeps their keys", [x.get("kept") for x in got or []] == ["listed"] * 2, (got, err))
DIN = lambda i, **kw: X(i, profile={"listen_port": 51000 + int(i[-1]), "address": "10.254.0.0/31", "private_key": "k", "peer_public": "p"}, **kw)
din_, P.exit_is_dialin = P.exit_is_dialin, lambda x: True
two = [DIN("aaaa0003"), DIN("aaaa0004", enabled=False, kept="found")]
got, err = P._validate_exits(two, {"id": "n1", "name": "msk", "exits": two}, prev=two); on_, e2 = P._validate_exits([two[0], {**two[1], "enabled": True}], {"id": "n1", "name": "msk", "exits": two}, prev=two)
P.exit_is_dialin = din_
check("an exit kept switched off from before the restore does not refuse the saving of the others", err is None and "one address" in str(e2), (err, e2))

D = restored(base(nodes_json=TWO), EMPTY); report(D, rep(wg("K1", "10.8.0.2"), wg("K6", "10.8.0.6"))); P.restore_api_post("/api/backup/hide", {}, D)
v = P.restore_open_view(D); check("“Hide” leaves the list with the command for the nodes while one is away", v and [n_["back"] for n_ in v["nodes"]] == [False, True], v)
ros = J(D["roster_path"]); [p_.update(targets=[]) for p_ in ros["peers"].values() if p_["pubkey"][:2] == "K6"]; json.dump(ros, open(D["roster_path"], "w"))
v = (P.restore_open_view(D) or {}).get("found"); check("a device found and taken off its node since is not listed as found on “None”", v == {"n": 0, "names": []}, v)
D = armed(base(configs__k1_json={"c": 1}), base(configs__k2_json={"c": 2})); sent, enq_, dk_ = [], P._netctl_enqueue, P.IN_DOCKER
P._netctl_enqueue = lambda deps, op_, args: sent.append((op_, args)); P.IN_DOCKER = True; os.makedirs(P._restore_dir(D, "old", "configs"), exist_ok=True)
P.restore_at_start(D); os.makedirs(P._restore_dir(D, "old", "configs"), exist_ok=True); P.restore_served(D); P._netctl_enqueue, P.IN_DOCKER = enq_, dk_
check("in Docker the subscription container is started again: its empty folder went with the old one", ("restart", ["sub"]) in sent, sent)

print("[8] the copies on the disk")
D, f = box(base(), base()); bd = P._backup_dir(D); lt = time.mktime((2026, 12, 25, 12, 0, 0, 0, 0, -1))
for n in range(8):
    open(bd + "/nightly-2036-01-0%d.swgbackup" % (n + 1), "w").write("x")
P._BACKUP_NIGHT.update(at=lt + 10 ** 8, err="x"); made = P._backup_night(D, lt)
check("copies from when the clock was ahead do not cost today's", made and os.path.exists(bd + "/nightly-2026-12-25.swgbackup"), sorted(os.listdir(bd)))
os.unlink(bd + "/nightly-2026-12-25.swgbackup"); need = sum(os.path.getsize(p_) for _a, p_ in P.backup_sources(D)); use, P.shutil.disk_usage = P.shutil.disk_usage, lambda p_: type("U", (), {"free": need + need // 2 + P.BACKUP_SPARE})()
P._BACKUP_NIGHT.update(at=0, err=""); one = P._backup_night(D, lt); P.shutil.disk_usage = use
check("the nightly copy asks for the room of one copy, not of two", one, P._BACKUP_NIGHT["err"])
os.unlink(bd + "/nightly-2026-12-25.swgbackup") if one else None; dk_, P.IN_DOCKER = P.IN_DOCKER, True; os.environ.pop("SWG_BACKUPS_HIDDEN", None)
P._BACKUP_NIGHT.update(at=0, err=""); no = P._backup_night(D, lt), P._BACKUP_NIGHT["err"]
os.environ["SWG_BACKUPS_HIDDEN"] = "1"; P._BACKUP_NIGHT.update(at=0, err=""); yes = P._backup_night(D, lt); P.IN_DOCKER = dk_; os.environ.pop("SWG_BACKUPS_HIDDEN")
check("in Docker no copy is made where the subscription container could read it, and the page says that there is none", no == (False, "failed") and yes, (no, yes))
line, rest = open(f, "rb").read().split(b"\n", 1); h = json.loads(line)
open(bd + "/nightly-2026-12-20.swgbackup", "wb").write(json.dumps({**h, "version": "99.0.0-beta"}).encode() + b"\n" + rest); P._BACKUP_MAN.clear()
got = [r_ for r_ in P.backup_nightlies(D) if r_["id"].startswith("nightly-2026-12-20")]
check("a copy from a newer version is listed as whole", got and not got[0].get("bad") and got[0]["counts"]["devices"] == 1, got)
D["node_snaps"] = {"n1": {"interfaces": {}, "mrtt_calls": True, "csqtt": [{"iface": "csqtt1", "passwords": 4}]}}
try:
    P.backup_make(D, T + "/shape"); got = ""
except Exception as e:
    got = repr(e)
check("a report of another shape does not stop a copy", got == "", got)
os.makedirs(T + "/le/archive"); open(T + "/le/archive/c.pem", "w").write("CERT"); os.symlink("archive/c.pem", T + "/le/c.pem"); open(T + "/le/k.pem", "w").write("KEY")
P.TLS_CERT, P.TLS_KEY = T + "/le/c.pem", T + "/le/k.pem"
D["node_snaps"] = {}
try:
    P.backup_make(D, T + "/cert"); got = ""
except Exception as e:
    got = repr(e)
P.TLS_CERT = P.TLS_KEY = ""
check("a certificate that is a link, as certbot's are, is copied", got == "", got)

print("[9] the command for a panel that does not start")
a_ = _src.index("def cmd(D, f"); exec(_src[a_:_src.index("\n\n\n", a_)])
D, f = box(base(), base(nodes_json=NODE(name="ams", transfer={"state": "pending"})))
got = cmd(D, f); check("a transfer that never ended does not stop it: it is mentioned, and stays", os.path.exists(rd(D, "ready.json")) and "ams" in str(got) and J(rd(D, "new/nodes.json"))["n1"]["transfer"] == {"state": "pending"}, got)
D, f = box(base(), base(users_json={"users": {}, "peers": {"p1": 1}})); got = cmd(D, f)
check("a present list that reads and still cannot be worked with counts as lost", os.path.exists(rd(D, "ready.json")), got)
D, f = box(base(), base(users_json={"users": 7, "peers": {}})); got = cmd(D, f)
check("…also where the lists themselves are none", os.path.exists(rd(D, "ready.json")), got)
for bad in ({"users": 7, "peers": {}}, {"users": {}, "peers": ["x"]}, {"users": {}, "peers": {"p1": 1}}):
    D, f = box(base(), base(users_json=bad)); cmd(D, f); P._RESTORE_WATCH.clear()
    try:
        P.restore_at_start(D); P.restore_served(D); got = report(D, rep(wg("K1", "10.8.0.2"), wg("K6", "10.8.0.6")))
    except Exception as e:
        got = repr(e)
    check("…and the start after it goes through, with what the nodes have that nobody was shown: %s" % json.dumps(bad), isinstance(got, dict) and set(got) == {"K1", "K6"}, got)
D, f = box(base(), base()); got = cmd(D, f, "")
check("no terminal to answer at is a no, in one line", not os.path.exists(rd(D, "ready.json")) and "Traceback" not in str(got) and "Nothing has changed" in str(got), got)

shutil.rmtree(T, ignore_errors=True)
print("\n%s" % ("FAILED: " + ", ".join(FAILS) if FAILS else "ok"))
sys.exit(1 if FAILS else 0)
