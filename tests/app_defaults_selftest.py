#!/usr/bin/env python3
"""Self-test — what the CSQTT app's API proposes and creates is what the panel's own create sheet proposes and sends
(1.8.12 item 27, D5.4 and D5.5).

swg-panel-server holds a SECOND COPY of browser logic: `_app_csqtt_defaults` is js/model.js's three suggesters
(nextCsqttName, suggestPort(node, "turn"), suggestSubnet) and `_app_csqtt_body` is the body js/iface.js's create sheet
posts for a csqtt server when nothing but the name, host, port and subnet is touched. The door applies no panel-wide
default — the sheet does — so a body with the four fields alone made a server with no filters (plan review, round 2).

Both copies are run here on the SAME state: the panel's /api/state and /api/block-catalog, as the browser reads them,
are handed to tests/app_defaults_half.mjs, which asks the SPA's own functions.

  [1] the three proposals equal the sheet's, on fleets that exercise every source they read (interfaces, turn proxies,
      WDTT and csqtt servers reported and not yet reported, dial-in exits, mesh links and the mesh band, another node's
      subnets, a moved mesh band); the host is the sheet's own pick, or the next one where the create refuses it, the
      node's public addresses before its LAN ones (a LAN one only when nothing public is known)
  [2] the body equals the sheet's untouched state: its fork, its filters for that node, its access level, its routing,
      500 passwords — at the app's line; and it has the sheet's keys, read from js/iface.js (a key the sheet starts
      sending turns this red)
  [3] on top of the sheet, what only a pick made FOR someone skips: a port the host listens on, and the port and subnet
      of a csqtt server the panel does not manage; and a proposal is moved past whatever the door itself would refuse.
      That check is how the sheet's own gap was found: it read WDTT subnets from the nodes' reports alone, so for the
      seconds after a WDTT create it offered that server's subnet and Create refused it. Both copies count a WDTT
      server the panel wants and the node has not reported yet (js/model.js fleetSubnets — planted in a copy of the page)
  [4] every proposal is accepted by the app's own create, and a second proposal on the same node differs from the first;
      with nothing left the create takes, the route answers `no_proposal` by the field
  [5] the app's fork is never a fork with a line of its own (MRTT), and "no csqtt fork enabled" is said as that
  [6] the proposal reads the /api/state memo every tab reads, and never moves the roster's pin under it; a memo older
      than a server made since still gives a proposal the create takes (the name is checked live)

Run: python3 tests/app_defaults_selftest.py      (0 = pass)
     --perturb   each line of the panel's copy changed must turn its check red
"""
import atexit, importlib.machinery as mach, importlib.util as u, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PANEL = os.environ.get("SWG_APPDEF_PANEL") or os.path.join(ROOT, "swg-panel-server")
SRC = open(PANEL, encoding="utf-8").read()
IFACE = open(os.path.join(ROOT, "js", "iface.js"), encoding="utf-8").read()
TREE = os.environ.get("SWG_APPDEF_TREE") or ROOT       # a plant in the PAGE runs the SPA half from a copy of the tree

PLANTS = [
    ("name-wdtt", '| set(nrec.get("wdtt_cfg") or {})\n            | {w.get("iface") for w in rows(snap, "wdtt")}', '\n            | {w.get("iface") for w in rows(snap, "wdtt")}',
     "[1] the name, on a state that holds one name in every place the sheet looks"),
    ("name-missing", '            | set(nrec.get("missing_ifaces") or {}) |', "            |", "[1] the name, on a state that holds one name in every place the sheet looks"),
    ("name-ghost", ' | set(nrec.get("ghost_ifaces") or {}) |', " |", "[1] the name, on a state that holds one name in every place the sheet looks"),
    ("name-cand", ' | {c.get("name") for c in rows(nrec, "iface_candidates")})', " | set())", "[1] the name, on a state that holds one name in every place the sheet looks"),
    ("port-seed", "    port = max(mine) + 1 if mine else 56002\n", "    port = 56002\n", "[1] the port"),
    ("port-wdtt", "        taken |= {last(w.get(\"listen\")), _app_num(w.get(\"wg_port\"))}       # a WDTT server claims two: its listen and its wg-port\n",
     "        taken |= {last(w.get(\"listen\"))}\n", "[1] the port"),
    ("port-pending", '    for c in rows(snap, "csqtt") + [c for c in (nrec.get("csqtt_cfg") or {}).values() if isinstance(c, dict)]:\n', '    for c in rows(snap, "csqtt"):\n', "[1] the port"),
    ("port-dialin", "            taken.add(_app_num(pr.get(\"listen_port\")))\n", "            pass\n", "[1] the port"),
    ("port-reserved", "port in (51820, 56000, 56001, 56003) or ", "", "[1] the port"),
    ("port-mesh", "    mine = [q for q in turn_ports if q and not in_mesh(q)]\n", "    mine = [q for q in turn_ports if q]\n", "[1] the port"),
    ("port-band", 'm_base, m_span = _app_num(rsv.get("mesh_port_base")) or 9999, _app_num(rsv.get("port_span")) or 100', "m_base, m_span = 9999, 100",
     "[1] …and with the mesh band moved in the settings"),
    ("port-pool", " or 20000 <= port <= 29999 or no_port(port)) and port < 65535:", " or no_port(port)) and port < 65535:", "[1] the port"),
    ("net-fleet", '            nets += [c.get("tun_addr") for c in rows(s, "csqtt") if c.get("iface") and c.get("tun_addr")]\n', "", "[1] the subnet"),
    ("net-system", "if isinstance(m, dict) and not m.get(\"system\") and m.get(\"subnet\")]", "if isinstance(m, dict) and m.get(\"subnet\")]", "[1] the subnet"),
    ("net-pending", "if isinstance(c, dict) and i not in rep and c.get(\"tun_addr\")]", "if False]", "[1] the subnet"),
    ("net-first", 'for i in range(8, 255) if i not in held and not no_net(', 'for i in range(9, 255) if i not in held and not no_net(', "[1] the subnet"),
    ("body-filters", '            "block": [c.get("id") for c in cats.values()', '            "block": [] and [c.get("id") for c in cats.values()', "[2] the body: the sheet's filters for that node"),
    ("body-filters-node", ' and (c.get("kind") == "mechanism" or nid in (c.get("enabled_nodes") or []))],', "],", "[2] the body: the sheet's filters for that node"),
    ("body-reach", '"reach": (ps.get("interface_defaults") or {}).get("reach") or "user", "line": APP_LINE,', '"reach": "user", "line": APP_LINE,',
     "[2] the body: the panel's default access level, direct routing, 500 passwords, the server's own address"),
    ("body-pw", '"max_passwords": "500",', '"max_passwords": "100",', "[2] the body: the panel's default access level, direct routing, 500 passwords, the server's own address"),
    ("body-key", '            "egress_mode": "direct", "egress_node": "", "egress_ip": "", "wan_iface": "", "p2p": None}',
     '            "egress_mode": "direct", "egress_node": "", "egress_ip": "", "wan_iface": ""}', "[2] the body has the sheet's keys, and the line"),
    ("extra-udp", "    taken |= {p for p in (snap.get(\"udp_listen\") or []) if isinstance(p, int) and not isinstance(p, bool)}   # ← on top\n", "",
     "[3] on top of the sheet: a port the host listens on, and a foreign csqtt server's port and subnet"),
    ("extra-cand-port", "    taken |= {last(c.get(\"listen\")) for c in cands}                                                        # ← on top\n", "",
     "[3] on top of the sheet: a port the host listens on, and a foreign csqtt server's port and subnet"),
    ("extra-cand-net", "    nets += [c.get(\"tun_addr\") for c in cands if c.get(\"tun_addr\")]                                         # ← on top\n", "",
     "[3] on top of the sheet: a port the host listens on, and a foreign csqtt server's port and subnet"),
    ("door-step", "if i not in held and not no_net(\"10.%d.0.0/24\" % i)), \"10.8.0.0/24\")", "if i not in held), \"10.8.0.0/24\")",
     "[3] …a proposal is moved past what the door itself refuses: a name, a port, a subnet"),
    ("door-name", "if \"csqtt%d\" % i not in used and not no_name(\"csqtt%d\" % i)), \"csqtt1\")", "if \"csqtt%d\" % i not in used), \"csqtt1\")",
     "[3] …a proposal is moved past what the door itself refuses: a name, a port, a subnet"),
    ("net-wdtt-wanted", "            nets += [w.get(k) for i, w in (n.get(\"wdtt_cfg\") or {}).items() if isinstance(w, dict) and i not in rep_w\n"
                        "                     for k in (\"wg_addr\", \"raw_addr\") if w.get(k)]\n", "",
     "[3] …and so does the panel's copy, and the door agrees: that subnet is refused, the proposal is accepted"),
    ("page-wdtt-wanted", ("js/model.js", "      for (const a of [w.wg_addr, w.raw_addr]) if (a) out.push({ node: nid, iface: ifn, subnet: a });\n    }\n  }\n  return out;"),
     "    }\n  }\n  return out;",
     "[3] the sheet counts a WDTT server the panel wants and the node has not reported yet (its subnet is not offered)"),
    ("net-raw", 'for k in ("wg_addr", "raw_addr") if w.get(k)]   # RAW\'s too', 'for k in ("wg_addr",) if w.get(k)]   # RAW\'s too',
     "[3] both copies count a WDTT server's RAW subnet too, reported or wanted"),
    ("net-raw-wanted", '                     for k in ("wg_addr", "raw_addr") if w.get(k)]\n', '                     for k in ("wg_addr",) if w.get(k)]\n',
     "[3] both copies count a WDTT server's RAW subnet too, reported or wanted"),
    ("page-raw", ("js/model.js", "continue; for (const a of [w.wg_addr, w.raw_addr]) if (a) out.push({ node: nid, iface: w.iface, subnet: a }); }"),
     "continue; for (const a of [w.wg_addr]) if (a) out.push({ node: nid, iface: w.iface, subnet: a }); }",
     "[3] both copies count a WDTT server's RAW subnet too, reported or wanted"),
    ("page-raw-wanted", ("js/model.js", "      for (const a of [w.wg_addr, w.raw_addr]) if (a) out.push({ node: nid, iface: ifn, subnet: a });"),
     "      for (const a of [w.wg_addr]) if (a) out.push({ node: nid, iface: ifn, subnet: a });",
     "[3] both copies count a WDTT server's RAW subnet too, reported or wanted"),
    ("door-net", "        lambda v: bool(subnet_fleet_conflict(deps, nodes, v, skip_node=nid))))", "        lambda v: False))",
     "[3] …and past a subnet only the door refuses: a mesh link's, which the sheet's lists skip"),
    ("host-first", '    host = next((h.strip() for h in hosts if isinstance(h, str) and _app_host_ok(h.strip())), "0.0.0.0")\n',
     '    host = str(nrec.get("endpoint_host") or "")\n', "[1] the host: the sheet's own pick — the next one where the create refuses it, a public address before a LAN one, and a LAN one before none"),
    ("host-unchecked", "for h in hosts if isinstance(h, str) and _app_host_ok(h.strip())), \"0.0.0.0\")", "for h in hosts if isinstance(h, str) and h.strip()), \"0.0.0.0\")",
     "[4] every proposal is accepted by the app's own create"),
    ("proposal-unasked", '        if bad:                                     # nothing left the create would take', '        if False:                                   # nothing left the create would take',
     "[4] …and with every 10.X.0.0/24 of the fleet held: 409 no_proposal, field subnet"),
    ("name-live", ' or v in ((nodes.get(nid) or {}).get("csqtt") or {}),', ',',
     "[6] …and a memo older than a server made since: the next proposal is another name, the create takes it, and the refusal names the live one"),
    ("name-live-refusal", '        "a csqtt server of that name is already on this node" if iface in ((nodes.get(nid) or {}).get("csqtt") or {}) else "") or (',
     '        "") or (', "[6] …and a memo older than a server made since: the next proposal is another name, the create takes it, and the refusal names the live one"),
    ("host-lan", "        + sorted(ips, key=lambda ip: bool(_APP_PUBLIC_IP_NOT.match(ip)))", "        + ips",
     "[1] the host: the sheet's own pick — the next one where the create refuses it, a public address before a LAN one, and a LAN one before none"),
    ("host-lan-dropped", "        + sorted(ips, key=lambda ip: bool(_APP_PUBLIC_IP_NOT.match(ip)))", "        + [ip for ip in ips if not _APP_PUBLIC_IP_NOT.match(ip)]",
     "[1] the host: the sheet's own pick — the next one where the create refuses it, a public address before a LAN one, and a LAN one before none"),
    ("own-build", '    _c, m = state_memo(deps)                         # the very bytes the sheet\'s tab reads — a copy: no live dict is walked here\n    st = (json.loads(m["bytes"]).get("data") or {}) if _c == 200 else {}\n',
     '    _c, m = api("GET", "/api/state", {}, {}, deps)\n    st = (m.get("data") or {}) if _c == 200 else {}\n',
     "[6] the proposal reads the memo every tab reads, and leaves the roster's pin where that memo put it"),
    ("fork-mrtt", "\n                 and s not in TURN_HIDDEN_FORKS and not _csqtt_fork_line(s)), \"\")", "\n                 and s not in TURN_HIDDEN_FORKS), \"\")",
     "[5] the app's fork is never a fork with a line of its own"),
    ("fork-default", "    on = set(on if isinstance(on, list) else PANEL_SETTINGS_DEFAULTS.get(\"enabled_turn_forks\") or ())\n",
     "    on = set(on or PANEL_SETTINGS_DEFAULTS.get(\"enabled_turn_forks\") or ())\n", "[5] …and with every fork switched off there is none"),
]

if "--perturb" in sys.argv:
    bad = 0
    for name, old, new, must in PLANTS:
        d = tempfile.mkdtemp(prefix="appdef-plant-")
        if isinstance(old, tuple):                      # in the page: the SPA half runs from a copy of the tree it needs
            rel, old = old
            src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
            if src.count(old) != 1:
                print("  %-18s STALE ANCHOR (%d) — this plant would plant nothing" % (name, src.count(old))); bad += 1; shutil.rmtree(d, True); continue
            for x in ("js", "vendor"):
                shutil.copytree(os.path.join(ROOT, x), os.path.join(d, x))
            for x in os.listdir(ROOT):                  # the page's root modules (reconcile.js …): js/ imports them
                if x.endswith(".js"):
                    shutil.copy(os.path.join(ROOT, x), os.path.join(d, x))
            os.makedirs(os.path.join(d, "tests"))
            for x in ("spa_env.mjs", "spa_hooks.mjs", "app_defaults_half.mjs"):
                shutil.copy(os.path.join(HERE, x), os.path.join(d, "tests", x))
            with open(os.path.join(d, rel), "w", encoding="utf-8") as fh:
                fh.write(src.replace(old, new))
            env = dict(os.environ, SWG_APPDEF_TREE=d)
        else:
            if SRC.count(old) != 1:
                print("  %-18s STALE ANCHOR (%d) — this plant would plant nothing" % (name, SRC.count(old))); bad += 1; shutil.rmtree(d, True); continue
            f = os.path.join(d, "swg-panel-server")
            with open(f, "w", encoding="utf-8") as fh:
                fh.write(SRC.replace(old, new))
            env = dict(os.environ, SWG_APPDEF_PANEL=f)
        r = subprocess.run([sys.executable, __file__], env=env, capture_output=True, text=True, timeout=300)
        shutil.rmtree(d, ignore_errors=True)
        red = ("FAIL " + must) in r.stdout and r.returncode != 0
        print("  %-18s %s" % (name, "caught" if red else ("CRASHED" if "Traceback" in (r.stderr + r.stdout) or "Error" in r.stderr else "NOT CAUGHT")), flush=True)
        bad += not red
    print("%d plants, %d caught" % (len(PLANTS), len(PLANTS) - bad))
    sys.exit(1 if bad else 0)

spec = u.spec_from_loader("swgp", mach.SourceFileLoader("swgp", PANEL))
P = u.module_from_spec(spec); spec.loader.exec_module(P)
P.list_ensure = lambda *a, **k: None            # /api/block-catalog asks for list sizes: nothing is fetched from here
P.STATE_CACHE_TTL = 0                           # many fleets in one process, and a create called with no handler to drop the memo

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:1100]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


TMP = tempfile.mkdtemp(prefix="appdef-")
atexit.register(shutil.rmtree, TMP, True)        # on any exit: a run that stops on an exception leaves nothing in /tmp
P.LIST_DIR = os.path.join(TMP, "lists"); os.makedirs(P.LIST_DIR)
HOST = "203.0.113.9"


def fleet(tag, nodes, snaps, settings=None):
    """A panel's deps over a node store and the nodes' reports — what api() is given in a running panel."""
    d = os.path.join(TMP, tag); os.makedirs(d)
    for nid, n in nodes.items():
        n.setdefault("id", nid); n.setdefault("name", nid); n.setdefault("links", {}); n.setdefault("ifaces", {}); n.setdefault("endpoint_host", HOST)
    json.dump(nodes, open(os.path.join(d, "nodes.json"), "w"))
    json.dump({"users": {}, "peers": {}, "groups": {}}, open(os.path.join(d, "users.json"), "w"))
    psp = os.path.join(d, "panel-settings.json")
    if settings:
        json.dump(settings, open(psp, "w"))
    for s in snaps.values():
        s.setdefault("hostname", "box"); s.setdefault("kind", "bare"); s.setdefault("turn_manage", True); s.setdefault("csqtt_lines", ["2.1", "2.5"])
        s.setdefault("interfaces", {})
    deps = {"fleet": {"stats_dir": d}, "roster_path": os.path.join(d, "users.json"), "nodes_path": os.path.join(d, "nodes.json"), "stats_dir": d,
            "panel_settings": P.load_panel_settings(psp), "panel_settings_path": psp, "nodes": nodes, "node_snaps": snaps,
            "node_seen": {n: 1 for n in snaps}}
    P.Handler.deps = deps
    return deps


def both(deps, ids):
    """(the panel's copy, the sheet's own) for each node, on the state and the catalog the browser would read."""
    P.Handler.deps = deps
    c1, st = P.api("GET", "/api/state", {}, {}, deps)
    c2, bc = P.api("GET", "/api/block-catalog", {}, {}, deps)
    assert c1 == 200 and c2 == 200, (c1, c2)
    f = os.path.join(TMP, "in-%d.json" % len(os.listdir(TMP)))
    json.dump({"state": st["data"], "catalog": bc["data"], "nodes": ids}, open(f, "w"))
    r = subprocess.run(["node", os.path.join(TREE, "tests", "app_defaults_half.mjs"), f], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-1500:]
    spa = json.loads(r.stdout)
    mine = {}
    for nid in ids:
        i, p, s = P._app_csqtt_defaults(st["data"], nid)
        h = P._app_csqtt_propose(deps, P.nodes_load(deps["nodes_path"]), nid)[1]      # the host: the sheet's pick, past what the create refuses
        mine[nid] = {"iface": i, "host": h, "port": p, "subnet": s, "body": P._app_csqtt_body(deps, nid, i, HOST, p, s)}
    return mine, spa


iface = lambda port, subnet, kind="wg": {"meta": {"listen_port": port, "subnet": subnet, "type": kind}, "peers": []}

# ── the fleets ───────────────────────────────────────────────────────────────────────────────────────────────
A = fleet("busy", {
    "n1": {"csqtt": {"csqtt2": {"iface": "csqtt2", "listen": "0.0.0.0:56010", "tun_addr": "10.12.0.1/24"}},          # wanted, not reported yet
           "wdtt": {"wdtt1": {"iface": "wdtt1", "listen": "0.0.0.0:56020", "wg_port": "56021", "wg_addr": "10.200.0.1/24", "fork": "amurcanov"}},
           "exits": [{"id": "x1", "label": "home", "provider": "profile", "device": "swgx_home", "profile": {"listen_port": 56007, "private_key": "k", "address": "10.99.0.1/32"}}]},
    "n2": {"csqtt": {"csqtt7": {"iface": "csqtt7", "listen": "0.0.0.0:56002", "tun_addr": "10.16.0.1/24"}}},
    "n3": {},
}, {
    "n1": {"interfaces": {"wg1": iface(51820, "10.8.0.0/24"), "awg1": iface(51821, "10.9.0.0/24", "awg"), "swg_ab12": iface(10001, "10.250.0.0/30")},
           "turn_proxies": [{"listen": "0.0.0.0:56002", "service": "vk-turn-proxy-anton48-56002"}, {"listen": "0.0.0.0:56004", "service": "vk-turn-proxy-anton48-56004"},
                            {"listen": "0.0.0.0:10050", "service": "vk-turn-proxy-anton48-10050"}],
           "wdtt": [{"iface": "wdtt0", "listen": "0.0.0.0:56005", "wg_port": 56006, "wg_addr": "10.10.0.1/24", "fork": "amurcanov", "active": "active"}],
           "csqtt": [{"iface": "csqtt1", "listen": "0.0.0.0:56008", "tun_addr": "10.11.0.1/24", "active": "active", "line": "2.5", "fork": "csqtt", "kind": "csqtt"}]},
    "n2": {"interfaces": {"wg1": iface(51820, "10.15.0.0/24")}},
    "n3": {},
})
mine, spa = both(A, ["n1", "n2", "n3"])
print("[1] the three proposals are the create sheet's")
check("[1] the name", all(mine[n]["iface"] == spa[n]["iface"] for n in mine) and mine["n1"]["iface"] == "csqtt3" and mine["n2"]["iface"] == "csqtt1",
      {n: (mine[n]["iface"], spa[n]["iface"]) for n in mine})
check("[1] the port", all(mine[n]["port"] == spa[n]["port"] for n in mine) and mine["n1"]["port"] == 56009 and mine["n3"]["port"] == 56002,
      {n: (mine[n]["port"], spa[n]["port"]) for n in mine})
check("[1] the subnet", all(mine[n]["subnet"] == spa[n]["subnet"] for n in mine) and mine["n1"]["subnet"] == "10.13.0.0/24",
      {n: (mine[n]["subnet"], spa[n]["subnet"]) for n in mine})
tp = lambda *ports: [{"listen": "0.0.0.0:%d" % q, "service": "vk-turn-proxy-anton48-%d" % q} for q in ports]
S = fleet("seeds", {"hi": {}, "mesh": {}, "pool": {}, "sys": {"ifaces": {"swg_ab12": {"system": True}}}},
          {"hi": {"turn_proxies": tp(56100)},                      # the next port starts one above the node's highest turn port…
           "mesh": {"turn_proxies": tp(10050)},                    # …but a port inside the mesh band gets no vote
           "pool": {"turn_proxies": tp(19999)},                    # …and the devices' torrent ports (20000–29999) are stepped over
           "sys": {"interfaces": {"swg_ab12": iface(10001, "10.8.0.0/30")}}})   # a mesh link's subnet is not a user subnet
mine_s, spa_s = both(S, ["hi", "mesh", "pool", "sys"])
check("[1] the port", all(mine_s[n]["port"] == spa_s[n]["port"] for n in mine_s) and (mine_s["hi"]["port"], mine_s["mesh"]["port"], mine_s["pool"]["port"]) == (56101, 56002, 30000),
      {n: (mine_s[n]["port"], spa_s[n]["port"]) for n in mine_s})
check("[1] the subnet", mine_s["sys"]["subnet"] == spa_s["sys"]["subnet"] == "10.8.0.0/24", (mine_s["sys"]["subnet"], spa_s["sys"]["subnet"]))
B = fleet("band", {"n1": {}}, {"n1": {"turn_proxies": [{"listen": "0.0.0.0:56002", "service": "vk-turn-proxy-anton48-56002"}]}},
          {"reserved": {"mesh_port_base": 56000, "port_span": 60}})
mine_b, spa_b = both(B, ["n1"])
check("[1] …and with the mesh band moved in the settings", mine_b["n1"]["port"] == spa_b["n1"]["port"] == 56060, (mine_b["n1"]["port"], spa_b["n1"]["port"]))
# every place the sheet looks for a taken NAME, one name in each: a state written by hand (the panel derives several of
# them — missing, ghost and candidate interfaces — from histories a fixture cannot fake), given to both copies
hand = {"nodes": [{"id": "n1", "csqtt_cfg": {"csqtt1": {}}, "wdtt_cfg": {"csqtt3": {}}, "csqtt_candidates": [{"iface": "csqtt5"}],
                   "missing_ifaces": {"csqtt7": {}}, "ghost_ifaces": {"csqtt8": {}}, "iface_candidates": [{"name": "csqtt9"}]}],
        "snapshots": {"n1": {"csqtt": [{"iface": "csqtt2"}], "wdtt": [{"iface": "csqtt4"}]}}, "describe": {"n1": {"csqtt6": {}}}, "panel_settings": {}}
hf = os.path.join(TMP, "hand.json")
json.dump({"state": hand, "catalog": None, "nodes": ["n1"]}, open(hf, "w"))
hr = subprocess.run(["node", os.path.join(TREE, "tests", "app_defaults_half.mjs"), hf], capture_output=True, text=True, timeout=120)
spa_h = json.loads(hr.stdout)["n1"] if hr.returncode == 0 else {}
# the host: the sheet's own pick where the create takes it (its endpoint, its other names, its reported addresses, else every
# address), and past it where the create refuses it (an IPv6 address, a name with a trailing dot)
H = fleet("hosts", {"h1": {"endpoint_host": ""}, "h2": {"endpoint_host": "", "endpoint_hosts": ["vpn.example.com"]}, "h3": {"endpoint_host": ""},
                    "h4": {"endpoint_host": "2001:db8::1", "endpoint_hosts": ["vpn.example.org"]}, "h5": {"endpoint_host": "vpn.example.net."},
                    "h6": {"endpoint_host": ""}, "h7": {"endpoint_host": ""}},
          {"h1": {"node_ips": ["198.51.100.7"]}, "h2": {"node_ips": ["198.51.100.8"]}, "h3": {}, "h4": {}, "h5": {"node_ips": ["198.51.100.9"]},
           "h6": {"node_ips": ["10.0.0.5", "203.0.113.7"]}, "h7": {"node_ips": ["192.168.1.5"]}})
HS = ("h1", "h2", "h3", "h4", "h5", "h6", "h7")
mine_h, spa_h5 = both(H, list(HS))
check("[1] the host: the sheet's own pick — the next one where the create refuses it, a public address before a LAN one, and a LAN one before none",
      [mine["n1"]["host"]] + [mine_h[n]["host"] for n in HS] == [HOST, "198.51.100.7", "vpn.example.com", "0.0.0.0", "vpn.example.org", "198.51.100.9", "203.0.113.7", "192.168.1.5"]
      and [spa["n1"]["host"]] + [spa_h5[n]["host"] for n in HS] == [HOST, "198.51.100.7", "vpn.example.com", "0.0.0.0", "2001:db8::1", "vpn.example.net.", "10.0.0.5", "192.168.1.5"],
      ({n: (mine_h[n]["host"], spa_h5[n]["host"]) for n in mine_h}, mine["n1"]["host"], spa["n1"]["host"]))
check("[1] the name, on a state that holds one name in every place the sheet looks", P._app_csqtt_defaults(hand, "n1")[0] == spa_h.get("iface") == "csqtt10",
      (P._app_csqtt_defaults(hand, "n1")[0], spa_h.get("iface"), hr.stderr[-300:]))

# ── [2] the body ─────────────────────────────────────────────────────────────────────────────────────────────
print("\n[2] the body is the create sheet's, untouched")
C = fleet("filters", {"n1": {}, "n2": {}}, {"n1": {}, "n2": {}},
          {"interface_defaults": {"reach": "everyone"},
           "block_catalog": {"categories": {"ads": {"default_on": True, "enabled_nodes": ["n1"]}, "smtp": {"enabled": False},
                                            "gambling": {"default_on": True, "enabled_nodes": ["n2"]}}}})
mine_c, spa_c = both(C, ["n1", "n2"])
blk = {n: (mine_c[n]["body"]["block"], spa_c[n]["block"]) for n in mine_c}
check("[2] the body: the sheet's filters for that node", all(a == b for a, b in blk.values()) and "ads" in blk["n1"][0] and "ads" not in blk["n2"][0]
      and "gambling" in blk["n2"][0] and "smtp" not in blk["n1"][0] and len(mine["n1"]["body"]["block"]) >= 2 and mine["n1"]["body"]["block"] == spa["n1"]["block"], blk)
b1, s1 = mine_c["n1"]["body"], spa_c["n1"]
check("[2] the body: the panel's default access level, direct routing, 500 passwords, the server's own address",
      b1["reach"] == s1["reach"] == "everyone" and mine["n1"]["body"]["reach"] == spa["n1"]["reach"] == "user" and b1["max_passwords"] == "500"
      and {k: b1.get(k, "<absent>") for k in s1["egress"]} == s1["egress"] and b1["tun_addr"] == s1["tun_addr"] and b1["listen"] == HOST + ":" + str(mine_c["n1"]["port"])
      and b1["fork"] == s1["fork"] == "csqtt" and s1["fork_line"] == "", (b1, s1))
# the sheet's own call and its untouched state, pinned: a key or a default it changes turns this red, and the panel's copy is then looked at
m = re.search(r"r = await api\.csqttSet\(\{(.*?)\}\);\n", IFACE, re.S)
call = " ".join(m.group(1).split()) if m else ""
PIN = ('node, iface: nm, tun_addr: subnetServerAddr(subnet.trim()), listen: _lHost + ":" + (port.trim() || "46000"), host_auto: srvAuto, fork: cfork, max_passwords: maxPw.trim() || "500", '
       'block: blk, reach, ...(pin ? { bind_ip: pin } : {}), ...(csqttForkLine(cfork) ? { line: csqttForkLine(cfork) } : cline !== CSQTT_CREATE_LINE ? { line: cline } : {}), '
       # csqtt-26: the protections ride only when one is turned off — untouched, the panel's create turns both on, as the door's
       '...(!csqttForkLine(cfork) && !(cguard.lock && cguard.dtls) ? { ice_lock: cguard.lock, dtls_only: cguard.dtls } : {}), ...egressBody(eg) ')
state = ['const [maxPw, setMaxPw] = useState("500");', 'const [cfork, setCfork] = useState((_csqttForks[0] || {}).id || "csqtt");',
         'const [reach, setReach] = useState((pre && pre.reach) || _idf.reach || "user");', "const [eg, setEg] = useState(() => egressInit({}));",
         "const [blk, setBlk] = useState(() => defaultBlockFor(node));", "const [pin, setPin] = useState(\"\");",
         "const [cline, setCline] = useState(CSQTT_CREATE_LINE);", "const [cguard, setCguard] = useState({ lock: true, dtls: true });"]
CREATE_LINE = 'export const CSQTT_CREATE_LINE = "2.5";'   # the sheet's untouched Version (js/turn-catalog.js): the app's line
keys = {"node", "iface", "tun_addr", "listen", "host_auto", "fork", "max_passwords", "block", "reach", "line"} | set(s1["egress"])
CAT = open(os.path.join(ROOT, "js", "turn-catalog.js"), encoding="utf-8").read()
check("[2] the body has the sheet's keys, and the line", call + " " == PIN and all(x in IFACE for x in state) and set(b1) == keys and b1["line"] == "2.5"
      and CREATE_LINE in CAT, (call, [x for x in state if x not in IFACE], sorted(set(b1) ^ keys), CREATE_LINE in CAT))

# ── [3] on top of the sheet ──────────────────────────────────────────────────────────────────────────────────
print("\n[3] what only a pick made for someone skips")
D = fleet("extras", {"n1": {}}, {"n1": {"udp_listen": [53, 56002], "csqtt_candidates": [
    {"iface": "csqtt1", "pid": 1, "config_dir": "/etc/csqtt", "version": "2.5.3", "line": "2.5", "container": "", "store_found": True,
     "listen": "0.0.0.0:56004", "tun_addr": "10.8.0.1/24", "max_passwords": "", "users": [], "adoptable": True}]}})
mine_d, spa_d = both(D, ["n1"])
check("[3] on top of the sheet: a port the host listens on, and a foreign csqtt server's port and subnet",
      (spa_d["n1"]["iface"], spa_d["n1"]["port"], spa_d["n1"]["subnet"]) == ("csqtt2", 56002, "10.8.0.0/24")
      and (mine_d["n1"]["iface"], mine_d["n1"]["port"], mine_d["n1"]["subnet"]) == ("csqtt2", 56005, "10.9.0.0/24"), (mine_d["n1"], spa_d["n1"]))

G = fleet("pending-wdtt", {"n1": {"wdtt": {"wdtt1": {"iface": "wdtt1", "listen": "0.0.0.0:56020", "wg_port": "56002", "wg_addr": "10.8.0.1/24", "fork": "amurcanov"}}},
                           "n2": {"csqtt": {"csqtt1": {"iface": "csqtt1", "listen": "0.0.0.0:56003", "tun_addr": "10.9.0.1/24"}}}}, {"n1": {}, "n2": {}})
mine_g, spa_g = both(G, ["n2"])
P.Handler.deps = G
prop = P._app_csqtt_propose(G, P.nodes_load(G["nodes_path"]), "n2")
check("[3] the sheet counts a WDTT server the panel wants and the node has not reported yet (its subnet is not offered)", spa_g["n2"]["subnet"] == "10.10.0.0/24", spa_g["n2"])
check("[3] …and so does the panel's copy, and the door agrees: that subnet is refused, the proposal is accepted",
      mine_g["n2"]["subnet"] == "10.10.0.0/24" and prop == (mine_g["n2"]["iface"], HOST, mine_g["n2"]["port"], "10.10.0.0/24")
      and P._app_csqtt_create(G, "n2", {"iface": prop[0], "host": HOST, "port": prop[2], "subnet": "10.8.0.0/24"})[1].get("field") == "subnet", (prop, mine_g["n2"], spa_g["n2"]))
# A WDTT server's RAW subnet (`raw_addr`, a qWDTT RAW listener's TUN): the create refuses it (_tunnel_networks), so both
# copies count it — reported (R1) and wanted, not reported yet (R2) — and agree.
_wd = {"iface": "wdtt1", "listen": "0.0.0.0:56020", "wg_port": "56002", "wg_addr": "10.8.0.1/24", "raw_addr": "10.9.0.1/24",
       "raw_port": "56003", "fork": "amurcanov"}
R1 = fleet("raw-wdtt-reported", {"n1": {"wdtt": {"wdtt1": dict(_wd)}}, "n2": {}}, {"n1": {"wdtt": [dict(_wd)]}, "n2": {}})
R2 = fleet("raw-wdtt-wanted", {"n1": {"wdtt": {"wdtt1": dict(_wd)}}, "n2": {}}, {"n1": {}, "n2": {}})
got_r = {}
for tag, R in (("reported", R1), ("wanted", R2)):
    mine_r, spa_r = both(R, ["n2"])
    P.Handler.deps = R
    got_r[tag] = (mine_r["n2"]["subnet"], spa_r["n2"]["subnet"],
                  P._app_csqtt_create(R, "n2", {"iface": mine_r["n2"]["iface"], "host": HOST, "port": mine_r["n2"]["port"],
                                                "subnet": "10.9.0.0/24"})[1].get("field"))
check("[3] both copies count a WDTT server's RAW subnet too, reported or wanted",
      all(v == ("10.10.0.0/24", "10.10.0.0/24", "subnet") for v in got_r.values()), got_r)
# …and the door's own subnet check in _app_csqtt_propose, on a subnet only it refuses: a mesh link's — the lists skip a
# system interface (it is not a user subnet), the create refuses an overlap with it
M = fleet("mesh-door", {"n1": {"ifaces": {"swg_ab12": {"system": True}}}}, {"n1": {"interfaces": {"swg_ab12": iface(10001, "10.8.0.0/30")}}})
mine_m, spa_m = both(M, ["n1"])
P.Handler.deps = M
prop_m = P._app_csqtt_propose(M, P.nodes_load(M["nodes_path"]), "n1")
check("[3] …and past a subnet only the door refuses: a mesh link's, which the sheet's lists skip",
      mine_m["n1"]["subnet"] == spa_m["n1"]["subnet"] == "10.8.0.0/24" and prop_m[3] == "10.9.0.0/24"
      and P._app_csqtt_create(M, "n1", {"iface": prop_m[0], "host": HOST, "port": prop_m[2], "subnet": "10.8.0.0/24"})[1].get("field") == "subnet",
      (mine_m["n1"]["subnet"], spa_m["n1"]["subnet"], prop_m))
# the door's own word, by itself: a name, a port and a subnet it would refuse are stepped over whatever the lists say
bare = {"nodes": [{"id": "n1"}], "snapshots": {"n1": {}}, "describe": {}, "panel_settings": {}}
stepped = P._app_csqtt_defaults(bare, "n1", (lambda v: v == "csqtt1", lambda v: v == 56002, lambda v: v == "10.8.0.0/24"))
check("[3] …a proposal is moved past what the door itself refuses: a name, a port, a subnet", P._app_csqtt_defaults(bare, "n1") == ("csqtt1", 56002, "10.8.0.0/24")
      and stepped == ("csqtt2", 56004, "10.9.0.0/24"), stepped)

# ── [4] accepted, and the next one differs ───────────────────────────────────────────────────────────────────
print("\n[4] every proposal is accepted")
acc, twice = [], []
for deps, ids in ((A, ["n1", "n2", "n3", "n3"]), (B, ["n1"]), (C, ["n1", "n2"]), (D, ["n1"]), (G, ["n1", "n2"]), (S, ["hi", "mesh", "pool", "sys"]),
                  (H, list(HS))):
    P.Handler.deps = deps
    seen = {}
    for nid in ids:                                     # asked, created, then asked again: as the app does, one server at a time
        i, h, p, s = P._app_csqtt_propose(deps, P.nodes_load(deps["nodes_path"]), nid)
        st, o = P._app_csqtt_create(deps, nid, {"iface": i, "host": h, "port": p, "subnet": s})
        acc.append((nid, i, h, p, s, st, (o.get("code"), o.get("field"), o.get("error")) if st != 200 else None))
        if nid in seen:
            twice.append((seen[nid], (i, p, s)))
        seen[nid] = (i, p, s)
check("[4] every proposal is accepted by the app's own create (%d servers)" % len(acc), len(acc) == 21 and all(a[5] == 200 for a in acc), [a for a in acc if a[5] != 200])
check("[4] …and the next proposal on a node differs from the one just created: name, port and subnet",
      len(twice) == 1 and all(a != b for a, b in zip(*twice[0])), twice)
# …and where nothing is left that the create takes, the route says so by the field, never a proposal it refuses
APP_TOK = "swgat_" + "1" * 48
Z = fleet("no-subnet", {"z1": {}, "z2": {"csqtt": {"csqtt%d" % i: {"iface": "csqtt%d" % i, "listen": "0.0.0.0:%d" % (40000 + i), "tun_addr": "10.%d.0.1/24" % i}
                                                for i in range(8, 255)}}}, {"z1": {}, "z2": {}},
          {"api": {"apps": [{"id": "a1", "label": "gate", "install": "i" * 16, "hash": P._app_token_hash(APP_TOK), "created": 1, "made": {}}]}})
P.Handler.deps = Z
z_st, z_o = P.app_api("GET", "nodes/z1/csqtt/defaults", {}, {}, Z, APP_TOK)
check("[4] …and with every 10.X.0.0/24 of the fleet held: 409 no_proposal, field subnet — never a proposal the create refuses",
      (z_st, z_o.get("code"), z_o.get("field")) == (409, "no_proposal", "subnet"), (z_st, z_o))

# ── [5] the fork ─────────────────────────────────────────────────────────────────────────────────────────────
print("\n[5] the fork")
E = fleet("mrtt-only", {"n1": {}}, {"n1": {}}, {"enabled_turn_forks": ["mrtt", "anton48"]})
mine_e, spa_e = both(E, ["n1"])
gate = P._app_csqtt_gate(E, E["node_snaps"], "n1")
check("[5] the app's fork is never a fork with a line of its own", spa_e["n1"]["fork"] == "mrtt" and spa_e["n1"]["fork_line"] == "mrtt"
      and P._app_csqtt_fork(E["panel_settings"]) == "" and gate == ([], "off"), (spa_e["n1"]["fork"], P._app_csqtt_fork(E["panel_settings"]), gate))
F = fleet("none", {"n1": {}}, {"n1": {}}, {"enabled_turn_forks": []})
check("[5] …and with every fork switched off there is none", P._app_csqtt_fork(F["panel_settings"]) == "" and P._app_csqtt_gate(F, F["node_snaps"], "n1") == ([], "off")
      and P._app_csqtt_fork(A["panel_settings"]) == "csqtt", (F["panel_settings"].get("enabled_turn_forks"), P._app_csqtt_fork(F["panel_settings"])))

# ── [6] the bundle the proposal reads ────────────────────────────────────────────────────────────────────────
print("\n[6] the proposal reads the state every tab reads")
P.STATE_CACHE_TTL = 3600
P._invalidate_state_cache()
Mm = fleet("memo", {"n1": {}}, {"n1": {}})
P.Handler.deps = Mm
c0, m0 = P.state_memo(Mm)
rev0 = json.loads(m0["bytes"])["data"]["roster_rev"] if c0 == 200 else None
r = json.load(open(Mm["roster_path"])); r["users"]["u1"] = {"id": "u1", "name": "added by a sync since"}; json.dump(r, open(Mm["roster_path"], "w"))
P._app_csqtt_propose(Mm, P.nodes_load(Mm["nodes_path"]), "n1")
check("[6] the proposal reads the memo every tab reads, and leaves the roster's pin where that memo put it",
      c0 == 200 and rev0 and (P._ROSTER_BYTES[0] or {}).get("rev") == rev0, (rev0, (P._ROSTER_BYTES[0] or {}).get("rev")))
# …and a memo older than a server made since (a tab's build in flight while the create commits keeps the old bytes for up
# to STATE_CACHE_TTL): the name is checked against the live node store, so the next proposal is still one the create takes
i1, h1, p1, s1 = P._app_csqtt_propose(Mm, P.nodes_load(Mm["nodes_path"]), "n1")
made1 = P._app_csqtt_create(Mm, "n1", {"iface": i1, "host": h1, "port": p1, "subnet": s1})
i2, h2, p2, s2 = P._app_csqtt_propose(Mm, P.nodes_load(Mm["nodes_path"]), "n1")
made2 = P._app_csqtt_create(Mm, "n1", {"iface": i2, "host": h2, "port": p2, "subnet": s2})
again = P._app_csqtt_refusal(Mm, P.nodes_load(Mm["nodes_path"]), Mm["node_snaps"], "n1", i1, h2, p2, s2)
check("[6] …and a memo older than a server made since: the next proposal is another name, the create takes it, and the refusal names the live one",
      made1[0] == 200 and i2 != i1 and made2[0] == 200 and again and again[0] == "iface", (i1, i2, made1[0], made2, again))
P.STATE_CACHE_TTL = 0

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d\n  " % len(FAILS) + "\n  ".join(FAILS)))
sys.exit(1 if FAILS else 0)
