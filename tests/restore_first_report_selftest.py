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
    "nobody": ("(not t[2].get(\"passwords\") or t[2]", "(t[2]"),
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
    "names2": ("for c, i in put.items() if nid == rid and runs & set(put) and seen(fam, ifn) not in done else ():", "for c, i in ():"),
    "justmade": ("if nid == rid and runs & set(put) and seen(fam, ifn) not in done else ():", "if nid == rid and seen(fam, ifn) not in done else ():"),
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
    "netsheld": ("if isinstance(h, dict) and isinstance(h.get(\"held\"), list)}", "if False}"),
    "netskept": ("*(x for x in old if x in own or not _nets_meet([x], now))]))", "]))"),
    "netsknown": ("if (pid or cred) in nets:", "if cred in nets:"),
    "netsagreed": ("x in has(c) or not restore_agreed(deps, nid, ifn, c, x) and network_subnet_refusal", "x in has(c) or network_subnet_refusal"),
    "netsgave": ("for qid in [i for i in nets if i in peers]:", "for qid in ():"),
    "netslate": ("(op.get(\"nets\") or {}) if nid == rid else {})", "(op.get(\"nets\") or {}))"),
    "enddate": ('0 < stored_int(x, "expiry") <= t', '0 < int(x.get("expiry") or 0) <= t'),
    "clock": (" and x <= os.path.basename(dst)), reverse", "), reverse"),
    "saysadd": ("If this message stays, add /var/lib/swg-panel/backups", "If this message stays, add the backups"),
    "foundlate": ("    if todo or shown or moved or len(", "    if todo or came or len("),
    "netsowner": ("if x not in (copied.get(c) or ())]", "if False]"),
    "netsorder": ("[*own, *(x for x in old if x in own or not _nets_meet([x], now))]", "[*(x for x in old if x in own or not _nets_meet([x], now)), *own]"),
    "netscap": ("out[c] = new[:NETWORK_CAP]", "out[c] = new"),
    "netsmeet": ("if x in own or not _nets_meet([x], now))", "if x in own or x not in now)"),
    "netssame": ("if set(new[:NETWORK_CAP] if set(new) - set(old) else new) != set(old):", "if new:"),
    "netsfirm": ("if x in has.get(c, ()) or not _nets_meet([x], every)]", "]"),
    "netsrefused": (" and network_subnet_refusal(x, snap, f[\"targets\"][0])[0] in (None, *_NETWORK_NOT_A_VERDICT)", ""),
    "netsless": ("in shut and more and", "in shut and"),
    "netssaved": ("if found or moved or lost:", "if found or moved:"),
    "netsyield": ("if x not in (copied.get(c) or ())]", "]"),
    "netsfirst": ("if more and nid != rid:", "if False:"),
    "cutonce": (" and seen(fam, ifn) not in done else ():", " else ():"),
    "seenonce": ("if t[2].get(\"passwords\") and seen(*t[:2]) not in done]", "if t[2].get(\"passwords\")]"),
    "wasterm": ("== _restore_shut(roster, peers[i]) == (was < 0 or c in runs and 0 < was <= time.time()):", "== _restore_shut(roster, peers[i]):"),
    "wasdate": ("(was < 0 or c in runs and 0 < was <= time.time()):", "(was == _restore_term(roster, peers[i])) == (c in runs):"),
    "waslate": ("(was < 0 or c in runs and 0 < was", "(was < 0 or 0 < was"),
    "wasplace": ("(op.get(\"was\") or {}).get(_restore_cred(c, rid, ifn))", "(op.get(\"was\") or {}).get(_restore_cred(c, \"n1\", ifn))"),
    "wasuser": ("-1 if _restore_shut(ros, d) else", "-1 if d.get(\"disabled\") else"),
    "wasfirst": (" and op and \"was\" not in op:", " and op:"),
    "wastick": ("    restore_noted(Handler.deps)\n", ""),
    "wasonce": ("if i not in op.setdefault(\"cut\" if c in runs else \"again\", []):", "if op.setdefault(\"cut\" if c in runs else \"again\", []) is not None:"),
    "netsopen": ("(chg if pid else f)[\"private\"] = True", "pass"),
    "netsname": ("(ifn + \":\" + cred if fam else cred) in shut", "cred in shut"),
    "turnoff": ("or t[2].get(\"active\", \"active\") != \"active\")]", ")]"),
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

print("[3b] the networks behind a router")
NET = lambda k, ip, *nets: {**wg(k, ip), "allowed_ips": ", ".join([ip + "/32", *nets])}
routes = lambda D, k: sorted(peers(D)[k].get("routes") or [])
RT = lambda k, ip, *nets, **kw: {**dev(k, ip, **kw), "routes": list(nets)}
D = restored(base(), EMPTY); report(D, rep(NET("K1", "10.8.0.2", "192.168.5.0/24")))
check("a network put behind a device since the copy stays: the node has it", routes(D, "K1") == ["192.168.5.0/24"], peers(D)["K1"])
D = restored(base(users_json=ROS({"p1": RT("K1", "10.8.0.2", "192.168.5.0/24", user="u1")})), EMPTY); report(D, rep(NET("K1", "10.8.0.2", "192.168.5.0/24", "192.168.6.0/24")))
check("…beside the one the copy has", routes(D, "K1") == ["192.168.5.0/24", "192.168.6.0/24"], peers(D)["K1"])
D = restored(base(users_json=ROS({"p1": RT("K1", "10.8.0.2", "192.168.5.0/24", user="u1")})), EMPTY); own(D, lambda r: r["peers"]["p1"].update(routes=[]))
report(D, rep(NET("K1", "10.8.0.2", "192.168.5.0/24")))
check("one the owner took away after the restore does not come back with a node that reports later", routes(D, "K1") == [], peers(D)["K1"])
D = restored(base(users_json=ROS({"p2": RT("K2", "10.8.0.3", "192.168.5.0/24")})), EMPTY); report(D, rep(wg("K2", "10.8.0.3"), NET("K9", "10.8.0.9", "192.168.5.0/24")))
check("a router replaced since the copy: the one that has the network now keeps it", (routes(D, "K9"), routes(D, "K2")) == (["192.168.5.0/24"], []), peers(D))
D = restored(base(users_json=ROS({"p2": RT("K2", "10.8.0.3", "192.168.5.0/24")})), EMPTY); report(D, rep(NET("K9", "10.8.0.9", "192.168.5.0/24")))
check("…and so when the old one is gone from the node", (routes(D, "K9"), routes(D, "K2")) == (["192.168.5.0/24"], []), peers(D))
CSN = {"n1": {"id": "n1", "name": "msk", "ifaces": {}, "csqtt": {"csqtt1": {"iface": "csqtt1", "listen": "0.0.0.0:443"}}}}
KL = lambda pws, nets: {"interfaces": {}, "net_deps": {"keyless": 1}, "csqtt": [{"iface": "csqtt1", "listen": "0.0.0.0:443", "line": "2.6", "active": "active", "max_passwords": 50, "params": {},
                        "passwords": pws, "nets": {k: {"held": v} for k, v in nets.items()}}]}
D = restored(base(nodes_json=CSN, users_json=ROS({})), EMPTY); report(D, KL({"pw1": {}}, {"pw1": ["192.168.7.0/24"]}))
check("a router on a call server that came since the copy keeps the network behind it", routes(D, "pw1") == ["192.168.7.0/24"], peers(D))
KP = {"p1": {**dev("", node=""), "csqtt_password": "pw1", "pubkey": "", "targets": [{"node": "n1", "iface": "csqtt1", "ip": "", "type": "csqtt"}]}}
D = restored(base(nodes_json=CSN, users_json=ROS(KP)), EMPTY); report(D, KL({"pw1": {}}, {"pw1": ["192.168.7.0/24"]}))
check("…and one the copy knows, whose network came since", routes(D, "pw1") == ["192.168.7.0/24"], peers(D))
for who_, c_, l_ in (("in the copy", "x", 0), ("in the present list", 0, "x")):
    with_ = lambda e: base(users_json=ROS({"p1": dev("K1", "10.8.0.2", user="u1", expiry=e)}))
    try:
        got = look(with_(c_), with_(l_))[0]["devices"].get("lost")
    except Exception as e:
        got = repr(e)
    check("an end date that is no number, %s, does not stop a restore and ends nobody" % who_, got is None, got)

D = restored(base(nodes_json=FO, users_json=ROS({"p2": dev("K2", "10.8.0.3")})), EMPTY)
report(D, rep(wg("K2", "10.8.0.3"), NET("K9", "10.8.0.9", "192.168.5.0/24"))); report(D, rep(NET("K2", "10.8.0.3", "192.168.5.0/24"), wg("K9", "10.8.0.9")), "n2", "n1")
check("a failover node that is behind does not give a network back to the router its primary knows as replaced", (routes(D, "K9"), routes(D, "K2")) == (["192.168.5.0/24"], []), peers(D))

A5, A6 = "192.168.5.0/24", "192.168.6.0/24"
shut = lambda r, *who: {**r, "net_share": {"ok": True, "peers": [w if ":" in w else w * 20 for w in who]}}
D = restored(base(users_json=ROS({"p1": dev("K1", "10.8.0.2", user="u1")})), EMPTY)
report(D, shut(rep(NET("K1", "10.8.0.2", A5), NET("K3", "10.8.0.4", A6), NET("K4", "10.8.0.5", "192.168.8.0/24")), "K1", "K3"))
check("a network only some may reach does not come back open to everyone: its device is private", [P.net_restricted(peers(D)[k]) for k in ("K1", "K3", "K4")] == [True, True, False], peers(D))
D = restored(base(nodes_json=CSN, users_json=ROS(KP)), EMPTY); report(D, shut(KL({"pw1": {}}, {"pw1": ["192.168.7.0/24"]}), "csqtt1:pw1"))
check("…on a call server too", peers(D)["pw1"].get("private") is True, peers(D))
D = restored(base(users_json=ROS({"p1": {**RT("K1", "10.8.0.2", user="u1"), "share": {"users": {"u1": 0}}}})), EMPTY); report(D, shut(rep(NET("K1", "10.8.0.2", A5)), "K1"))
check("…and who the copy lets in stays as it is", peers(D)["K1"].get("share") == {"users": {"u1": 0}} and not peers(D)["K1"].get("private"), peers(D)["K1"])
D = restored(base(nodes_json=FO, users_json=ROS({"p2": dev("K2", "10.8.0.3"), "p9": RT("K9", "10.8.0.9", A5)})), EMPTY)
report(D, rep(NET("K2", "10.8.0.3", A5), wg("K9", "10.8.0.9")), "n2", "n1"); one_ = (routes(D, "K9"), routes(D, "K2"))
report(D, rep(wg("K2", "10.8.0.3"), NET("K9", "10.8.0.9", A5)))
check("a failover node that is behind takes no network from a router, whoever reports first", (one_, (routes(D, "K9"), routes(D, "K2"))) == (([A5], []), ([A5], [])), peers(D))
D = restored(base(users_json=ROS({"p2": dev("K2", "10.8.0.3"), "p7": dev("K7", "10.8.0.7")})), EMPTY)
own(D, lambda r: P.peer_set(r, "p7", {"routes": [A5]}, int(time.time()) + 1)); report(D, rep(NET("K2", "10.8.0.3", A5), wg("K7", "10.8.0.7")))
check("a network the owner gave to a router after the restore stays with it", (routes(D, "K7"), routes(D, "K2")) == ([A5], []), peers(D))
D = restored(base(users_json=ROS({"p1": RT("K1", "10.8.0.2", A5), "p2": RT("K2", "10.8.0.3", "192.168.17.0/24", "192.168.40.0/24")})), EMPTY)
report(D, rep(NET("K1", "10.8.0.2", "192.168.4.0/22"), NET("K2", "10.8.0.3", "192.168.40.0/24"), NET("K9", "10.8.0.9", "192.168.16.0/20")))
check("a network made wider since the copy is as wide as on the node", routes(D, "K1") == ["192.168.4.0/22"], peers(D)["K1"])
check("…and one that now covers another router's is taken from that one, the rest of its networks stays", (routes(D, "K9"), routes(D, "K2")) == (["192.168.16.0/20"], ["192.168.40.0/24"]), peers(D))
OLD6, NEW6 = (["192.168.%d.0/24" % i for i in range(a, a + 6)] for a in (20, 30))
D = restored(base(users_json=ROS({"p1": RT("K1", "10.8.0.2", *OLD6)})), EMPTY); report(D, rep(NET("K1", "10.8.0.2", *NEW6)))
check("a device keeps to eight networks, and those that work now are among them", set(NEW6) <= set(routes(D, "K1")) and len(routes(D, "K1")) == P.NETWORK_CAP, routes(D, "K1"))
D = restored(base(users_json=ROS({"p1": dev("K1", "10.8.0.2"), "p7": dev("K7", "10.8.0.7")})), EMPTY); own(D, lambda r: P.peer_set(r, "p7", {"routes": [A5]}, int(time.time()) + 1)); n_ = len(op(D)["moved"])
report(D, rep(NET("K1", "10.8.0.2", A5), wg("K7", "10.8.0.7")))
check("a device that stays as the copy has it is not said to have changed", len(op(D)["moved"]) == n_, op(D))
D = restored(base(users_json=ROS({"p2": RT("K2", "10.8.0.3", A5)})), EMPTY); report(D, rep({**wg("K2", "10.8.0.30"), "preshared_key": "NEW"}, NET("K9", "10.8.0.9", A5)))
check("a router whose address and key changed too gives its network to the one that has it now", (routes(D, "K9"), routes(D, "K2")) == ([A5], []), peers(D))
D = restored(base(users_json=ROS({"p2": RT("K2", "10.8.0.3", A5)})), EMPTY); own(D, lambda r: P.peer_set(r, "p2", {"title": "old router"}, int(time.time()) + 1)); report(D, rep(NET("K9", "10.8.0.9", A5)))
check("a router that only got another name after the restore still gives way to the one that replaced it", (routes(D, "K9"), routes(D, "K2")) == ([A5], []), peers(D))
D = restored(base(users_json=ROS({"p2": RT("K2", "10.8.0.3", A5, A6)})), EMPTY); report(D, rep(wg("K2", "10.8.0.3"), NET("K8", "10.8.0.8", A5), NET("K9", "10.8.0.9", A6)))
check("one router replaced by two since the copy: each has its network", [routes(D, k) for k in ("K8", "K9", "K2")] == [[A5], [A6], []], peers(D))
D = restored(base(users_json=ROS({"p2": RT("K2", "10.8.0.3", A5, A6), "p7": RT("K7", "10.8.0.7", "192.168.7.0/24")}), nodes_json=TWO), EMPTY)
ON = lambda net, *ps, **kw: {"interfaces": {"awg0": {"peers": list(ps), "meta": {"subnet": net, "address": net}}}, **kw}
was_ = J(D["roster_path"]); report(D, ON("10.8.0.0/24", NET("K9", "10.8.0.9", "0.0.0.0/0"), NET("K2", "10.8.0.3", "192.168.0.0/16"), NET("K7", "10.8.0.7", "192.168.7.0/24"), node_ips=["192.168.1.10"]))
check("a network this panel does not take takes none from the others", [routes(D, k) for k in ("K2", "K7")] == [[A5, A6], ["192.168.7.0/24"]] and routes(D, "K9") == [] and op(D)["moved"] == [], peers(D))
D = restored(base(users_json=ROS({"p1": RT("K1", "10.8.0.2", "10.5.0.0/16")})), EMPTY); report(D, ON("10.8.0.0/24", NET("K1", "10.8.0.2", "10.0.0.0/8")))
check("…and not from its own device either", routes(D, "K1") == ["10.5.0.0/16"], peers(D))
D = restored(base(nodes_json=FO, users_json=ROS({"p1": RT("K1", "10.8.0.2", A5)})), EMPTY)
report(D, rep(NET("K1", "10.8.0.2", "192.168.4.0/22"))); report(D, rep(NET("K1", "10.8.0.2", A5, "192.168.9.0/24")), "n2", "n1")
check("a failover node that is behind leaves what the primary has just said of a device, and adds what is in nobody's way", routes(D, "K1") == ["192.168.4.0/22", "192.168.9.0/24"], peers(D))
D = restored(base(users_json=ROS({"p1": dev("K1", "10.8.0.2")})), EMPTY); report(D, rep(NET("K1", "10.8.0.2", "127.0.0.0/8")))
check("…and so with a network this panel does not take", (op(D)["moved"], routes(D, "K1")) == ([], []), (op(D), peers(D)))
off = KL({"pw1": {}}, {}); off["csqtt"][0].update(active="inactive"); del off["csqtt"][0]["nets"]
D = restored(base(nodes_json=CSN, users_json=ROS({"p5": {**KP["p1"], "csqtt_password": "pw5", "disabled": True}})), EMPTY)
off["csqtt"][0]["passwords"]["pw5"] = {}
report(D, off); report(D, off); got = "pw1" in peers(D); again_ = op(D).get("again") or op(D).get("cut"); report(D, KL({"pw1": {}, "pw5": {}}, {"pw1": ["192.168.7.0/24"]}))
check("a call server that did not run at the first report is asked for the networks once it runs", got and routes(D, "pw1") == ["192.168.7.0/24"], (got, peers(D)))
D = restored(base(nodes_json=CSN, users_json=ROS({})), EMPTY); report(D, off); off["csqtt"][0]["passwords"]["pw6"] = {}; report(D, off)
check("…and a device it names only later is on the page too", len(op(D)["found"]) == len(peers(D)) == 3, (op(D), peers(D)))
check("…and names a device once, however often it is asked", len(again_ or ()) == 1, again_)
D = restored(base(nodes_json={"n1": {**CSN["n1"], "ifaces": {"awg0": {}}}}, users_json=ROS({"p2": RT("K2", "10.8.0.3", A5, A6, "192.168.7.0/24"), "p3": RT("K3", "10.8.0.4", "192.168.8.0/24"),
             "p5": RT("K5", "10.8.0.5", "192.168.11.0/24", "192.168.12.0/24")})), EMPTY)
two_ = lambda cs, *ps: {**KL(*cs), **rep(*ps)}
r_ = two_(({"pw1": {}}, {}), wg("K2", "10.8.0.3"), wg("K3", "10.8.0.40"), NET("K9", "10.8.0.9", A5, "192.168.11.0/24")); r_["csqtt"][0].update(active="inactive"); report(D, shut(r_, "K2"))
report(D, two_(({"pw1": {}}, {"pw1": [A6, "192.168.8.0/24", "192.168.12.0/24"]}), wg("K2", "10.8.0.3"), wg("K3", "10.8.0.40"), NET("K9", "10.8.0.9", A5, "192.168.11.0/24")))
check("a server that comes later has its say too: what this panel itself changed is no word of the owner", [routes(D, k) for k in ("K9", "pw1", "K2", "K3", "K5")] == [["192.168.11.0/24", A5], ["192.168.12.0/24", A6, "192.168.8.0/24"], ["192.168.7.0/24"], [], []], peers(D))
D2 = restored(base(users_json=ROS({"p2": RT("K2", "10.8.0.3", A5), "p9": RT("K9", "10.8.0.9", A5)})), EMPTY); report(D2, rep(NET("K9", "10.8.0.9", A5)))
check("a network two devices have in the copy is the one's that has it on the node, and that is saved", (routes(D2, "K9"), routes(D2, "K2")) == ([A5], []), peers(D2))
check("…and a device that only gives networks away is no more closed than in the copy", not peers(D)["K2"].get("private"), peers(D)["K2"])
for what_, do_ in (("a device", lambda r: r["peers"]["p5"].update(disabled=True, modified_at=int(time.time()) + 1)), ("a user", lambda r: r["users"]["u5"].update(disabled=True, modified_at=int(time.time()) + 1)),
                   ("a term that ends", lambda r: (r["peers"]["p5"].update(expiry=int(time.time()) + 1), time.sleep(1.1)))):
    D = restored(base(nodes_json=CSN, users_json={**ROS({"p5": {**KP["p1"], "csqtt_password": "pw5", "user_id": "u5"}}), "users": {"u5": {"id": "u5", "name": "eva"}}}), EMPTY)
    off["csqtt"][0]["passwords"] = {"pw5": {}}; report(D, off); own(D, do_); report(D, off)
    check("blocked by its owner after the restore, on a server that is off, is no difference from the backup: " + what_, not op(D).get("cut") and not op(D).get("again"), op(D))

D = restored(base(nodes_json=CSN, users_json=ROS({"p5": {**KP["p1"], "id": "p5", "csqtt_password": "pw5"}})), EMPTY); report(D, off); P._VOL_STATE = {"p5": "cut"}; report(D, off); P._VOL_STATE = {}
check("…nor one that reaches its volume limit while the server is off", not op(D).get("cut"), op(D))
f_ = P._restore_dir(D, "open.json"); was_ = os.stat(f_).st_ino; report(D, off)
check("a server that stays off costs no writing at each report", os.stat(f_).st_ino == was_)
RAN = lambda **kw: base(users_json={**ROS({"p2": {**dev("K2", "10.8.0.3"), "user_id": "u5", **kw}, "p3": dev("K3", "10.8.0.4")}), "users": {"u5": {"id": "u5", "name": "eva"}}})
D = restored(RAN(), EMPTY); own(D, lambda r: (r["users"]["u5"].update(note="x", modified_at=int(time.time()) + 1), P.peer_set(r, "p2", {"title": "y"}, int(time.time()) + 1))); report(D, rep(wg("K3", "10.8.0.4")))
check("a device blocked since the backup is named though its owner wrote a note after the restore", op(D).get("again") == ["p2"], op(D))
D = restored(RAN(expiry=int(time.time()) + 1), EMPTY); time.sleep(1.1); report(D, rep(wg("K2", "10.8.0.3"), wg("K3", "10.8.0.4")))
check("…and one whose term, made longer since the backup, ends by the copy before its node reports", op(D).get("cut") == ["p2"], op(D))
D = restored(base(nodes_json=FO, users_json=ROS({"p1": dev("K1", "10.8.0.2"), "p2": dev("K2", "10.8.0.3")})), EMPTY)
report(D, rep(NET("K1", "10.8.0.2", "192.168.9.0/24"), wg("K2", "10.8.0.3"), NET("K5", "10.8.0.5", A5)), "n2", "n1"); one_ = (routes(D, "K1"), routes(D, "K5"))
report(D, rep(wg("K1", "10.8.0.2"), NET("K2", "10.8.0.3", "192.168.9.0/24", A5), wg("K5", "10.8.0.5")))
check("what a failover node says first gives way to its primary", (one_, routes(D, "K1"), routes(D, "K5"), routes(D, "K2")) == ((["192.168.9.0/24"], [A5]), [], [], [A5, "192.168.9.0/24"]), (one_, peers(D)))

print("[3c] what the page says of blocked devices is the copy against the node, not what the owner has done since")
SHOWN = lambda D: (op(D).get("again") or [], op(D).get("cut") or [])
TW = lambda **kw: base(users_json=ROS({"p2": dev("K2", "10.8.0.3", **kw), "p3": dev("K3", "10.8.0.4")}), nodes_json=TWO)
D = restored(TW(), EMPTY); own(D, lambda r: (P.peer_set(r, "p7", dev("K7", "10.8.0.7"), int(time.time())), r["peers"]["p2"].update(disabled=True))); report(D, rep(wg("K2", "10.8.0.3"), wg("K3", "10.8.0.4")))
check("a device added and one blocked after the restore, before the node came, are not named", SHOWN(D) == ([], []), op(D))
D = restored(TW(), EMPTY); own(D, lambda r: r["users"].update(u5={"id": "u5", "name": "eva", "disabled": True}) or r["peers"]["p2"].update(user_id="u5")); report(D, rep(wg("K2", "10.8.0.3"), wg("K3", "10.8.0.4")))
check("…nor one whose user the owner has blocked", SHOWN(D) == ([], []), op(D))
D = restored(TW(disabled=True), EMPTY); own(D, lambda r: r["peers"]["p2"].pop("disabled")); report(D, rep(wg("K3", "10.8.0.4")))
check("…nor one let in after the restore", SHOWN(D) == ([], []), op(D))
D = restored(TW(), EMPTY); own(D, lambda r: r["peers"]["p2"].update(expiry=int(time.time()) - 5)); report(D, rep(wg("K2", "10.8.0.3"), wg("K3", "10.8.0.4")))
check("…nor one whose term the owner has ended", SHOWN(D) == ([], []), op(D))
D = restored(TW(), EMPTY); own(D, lambda r: r["peers"]["p2"]["targets"].append({"node": "n2", "iface": "awg0", "ip": "10.8.0.3", "type": "awg"}) or r["peers"]["p3"]["targets"].append({"node": "n2", "iface": "awg0", "ip": "10.8.0.4", "type": "awg"}))
report(D, rep(wg("K3", "10.8.0.4")), "n2", "n2")
check("…nor one put on another node after the restore", SHOWN(D) == ([], []), op(D))
D = restored(TW(), EMPTY); own(D, lambda r: r["peers"]["p2"].update(pubkey="KZ" * 20)); report(D, rep(wg("K2", "10.8.0.3"), wg("K3", "10.8.0.4")))
check("…nor one with a new key since", SHOWN(D) == ([], []), op(D))
soon_ = lambda d: int(time.time()) + d * 86400
for what_, had_, do_ in (("prolonged", {"expiry": soon_(35)}, lambda p: p.update(expiry=soon_(90))), ("with no end any more", {"expiry": soon_(35)}, lambda p: p.pop("expiry")), ("with an end now", {}, lambda p: p.update(expiry=soon_(9)))):
    D = restored(TW(**had_), EMPTY); own(D, lambda r: do_(r["peers"]["p2"])); report(D, rep(wg("K3", "10.8.0.4")))
    check("one that works again by the backup is named, also when only its end date was changed since: " + what_, SHOWN(D) == (["p2"], []), op(D))
D = restored(TW(expiry=int(time.time()) - 5), EMPTY); own(D, lambda r: r["peers"]["p2"].update(expiry=soon_(9))); report(D, rep(wg("K3", "10.8.0.4")))
check("…not one whose ended term the owner has prolonged: that is what let it in", SHOWN(D) == ([], []), op(D))
by_ = lambda **kw: base(nodes_json=TWO, users_json={**ROS({"p2": {**dev("K2", "10.8.0.3"), "user_id": "u5"}, "p3": dev("K3", "10.8.0.4")}), "users": {"u5": {"id": "u5", "name": "eva", **kw}}})
D = restored(by_(disabled=True), EMPTY); report(D, rep(wg("K2", "10.8.0.3"), wg("K3", "10.8.0.4")))
check("one the backup cuts because its user is blocked there is named", SHOWN(D) == ([], ["p2"]), op(D))
P._VOL_STATE = {"p2": "cut"}; D = restored(TW(id="p2"), EMPTY); report(D, rep(wg("K2", "10.8.0.3"), wg("K3", "10.8.0.4"))); P._VOL_STATE = {}
check("…and one the backup cuts because its volume is used up there", SHOWN(D) == ([], ["p2"]), op(D))
at_ = lambda s: src.find(s)
check("the panel notes who may connect by the copy after the first volume check and before it serves", 0 < at_("        _vol_tick(Handler.deps)\n") < at_("    restore_noted(Handler.deps)\n") < at_("    restore_served(Handler.deps)\n"))
D = restored(TW(expiry=int(time.time()) + 2), EMPTY); own(D, lambda r: r["peers"]["p2"].update(expiry=soon_(90))); time.sleep(3); report(D, rep(wg("K3", "10.8.0.4")))
check("one that works again by the backup is named, also when its end date there passes before its node reports", SHOWN(D) == (["p2"], []), op(D))
D = armed(TW(), EMPTY); P.restore_at_start(D); P.restore_noted(D); own(D, lambda r: r["peers"]["p2"].update(disabled=True)); P.restore_noted(D); P.restore_served(D); report(D, rep(wg("K2", "10.8.0.3"), wg("K3", "10.8.0.4")))
check("a second start does not take the owner's block for the backup's", SHOWN(D) == ([], []), op(D))
two_ = dev("K1", "10.8.0.2"); two_["targets"] = [*two_["targets"], dict(two_["targets"][0], node="n2")]
D = restored(base(nodes_json=TWO, users_json=ROS({"p1": two_, "p3": dev("K3", "10.8.0.4"), "p4": dev("K4", "10.8.0.4", node="n2")})), EMPTY)
report(D, rep(wg("K3", "10.8.0.4"))); one_ = SHOWN(D); o_ = op(D); o_["hidden"] = True; D["restore_open"].update(hidden=True); report(D, rep(wg("K4", "10.8.0.4")), "n2", "n2")
check("a device on two nodes that works again is named once, and a notice put away stays away", (one_, SHOWN(D), op(D).get("hidden")) == ((["p1"], []), (["p1"], []), True), op(D))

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
use = {"_vol_snap": lambda: ([], [], {}, {}, 0, []), "_vol_base": lambda *a: None, "_vol_used": lambda *a: (80 * 10 ** 9, 0)}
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
said, log_, P.log = [], P.log, lambda prio, msg, *a: said.append(msg % a)
P._BACKUP_NIGHT.update(at=0, err=""); no = P._backup_night(D, lt), P._BACKUP_NIGHT["err"]; P.log = log_
yml = open(os.path.join(HERE, "..", "docker-compose.yml"), encoding="utf-8").read(); hid = yml[yml.index("    tmpfs:", yml.index("\n  swg-sub:")):]
check("…and the log says what to add where the update did not: lines that docker-compose.yml has", len(said) == 1 and all(x in said[0] and x in y for x, y in (
    ("/var/lib/swg-panel/backups", hid), ("/var/lib/swg-panel/restore", hid), ('SWG_BACKUPS_HIDDEN: "1"', yml))), said)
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
