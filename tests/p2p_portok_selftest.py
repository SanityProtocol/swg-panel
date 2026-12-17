#!/usr/bin/env python3
"""Self-test — ports the torrent filter never cuts (docs/RELEASE-1.8.11-PLAN.md § S11c).

The flag cuts a flagged source's flows to ports >= 1024 except @portok, which was hard-coded: a laptop that torrented lost
its own corporate OpenVPN / WireGuard with it. The list is now the operator's — a fleet default (Settings, beside Never
block, pre-filled with the built-ins + 1194 + 51820) and a per-node override. @portok is read by the ONE shape every flag
cut, fan-out count and flagged re-route uses; signatures never read it, so a torrent to an exempt port is still caught.

  THE NODE (the REAL swg-noded)
    [1] _p2p_portok — the port rules' own `_ports_spans`: canonical (merged, sorted); "none" (No exceptions, 1.8.12) → "";
        absent, empty, junk, out of range or past 32 entries → the built-in list — never "nothing exempt" by accident
    [2] _ensure_p2p renders `set portok` from the wire; absent → the built-in list; "none" → the set with no elements, and
        the fan-out keeps the built-in list uncounted (`@nocount`) — No exceptions changes what a flagged source keeps, not
        who gets flagged; any other list renders byte for byte as before (no @nocount)
    [3] reconcile_cascade hands `smart.p2p_portok` to _ensure_p2p
    [4] the built-in list is one list in three places: swg-noded, the panel, the SPA (and has 1194 + 51820)
    [5] on the real nft a merged list loads; on the real kernel (throwaway namespaces, `sudo -n`; SKIPPED without) a FLAGGED
        source's UDP flow to an exempt port leaves by the WAN, to a port next to it is cut, and a DHT query to the exempt
        port is still dropped (dht counted); under "none" the empty set loads and the flow to that port is cut too, and
        40 new destinations a minute on Steam's 27015 do not flag a source while 40 on 40000 do
  THE PANEL (a REAL panel process: temp state, scratch port, no auth; the node is played by POSTing /api/node/sync)
    [6] settings save — the port rules' grammar (`ports_clean`): stored merged and sorted; an en dash reads as a hyphen; the
        defaults, or null, store no key; a bad entry is refused by name, a 0 in a JSON list too (never dropped), digits
        that are not ASCII too; past 32 entries is refused saying so; empty TEXT is refused, naming No exceptions; an
        empty LIST is No exceptions, stored as []
    [7] node save: its own list stored; [] stored as `p2p_portok_none` (never an empty list); null clears it; a bad entry
        refused
    [8] the wire: on the defaults no key (the reply a fleet always got); a fleet list reaches every node; a node's own list
        reaches only that node; a node whose own list IS the built-in list gets no key even while the fleet's differs; a
        stored value that is not a list counts as absent; No exceptions is "none": a fleet [] reaches every node without its
        own list, a node's own [] beats the fleet's list, a node's own list beats a fleet []; a list stored beside the flag
        (an older panel's later save) wins
    [9] /api/state carries both, [] included (the SPA reads them there; a node field not published is posted back empty)
    [12] the node card: a node sent "none" whose smart report lacks `portok_none` says it needs an update; with it, or on
         a list, nothing; swg-noded's smart_status reports it
  THE RELEASED NODE AND PANEL (RELEASED: 1.8.11-beta, the last release before No exceptions — pinned, not `main`:
  1.8.12 put No exceptions on main, and a node or panel from it reads "none" and [] as this one does)
    [10] RELEASED's swg-noded reads "none" as its built-in list — a node not yet updated cuts less, never more
    [11] RELEASED's swg-panel-server (a rollback) on the node this panel stored as No exceptions: reads it as the fleet's
         list, and the save its own SPA then makes goes through (a stored [] would come back as "" and be refused)

Run: python3 tests/p2p_portok_selftest.py     (0 = pass)
     --perturb   plant each defect in turn → every one must go RED (exit 0 when all are caught)
"""
import json, os, re, socket, subprocess, sys, tempfile, time, types
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p2p_policy_selftest as base   # load, Box, WIRE: the node's P2P gate harness

ROOT = os.path.abspath(os.path.join(HERE, ".."))
RELEASED = os.environ.get("SWG_PORTOK_RELEASED") or "7fbf2cfc"   # 1.8.11-beta on main: the never-cut list, no "none" yet
PANEL = os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")
PSRC = open(PANEL, encoding="utf-8").read()
NSRC = base.SRC
MODEL = open(os.path.join(ROOT, "js", "model.js"), encoding="utf-8").read()

PLANTS = {   # name: (file, old text, planted text)
    "node-first-only": ("node", '    ps = _ports_spans({"proto": "both", "list": v.replace(" ", "")}) if isinstance(v, str) else None',
                        '    ps = (lambda r: (r[0], r[1][:1]) if r else r)(_ports_spans({"proto": "both", "list": v.replace(" ", "")})) if isinstance(v, str) else None'),
    "node-hard":    ("node", '(" elements = { %s }" % portok if portok else "")', '(" elements = { %s }" % _P2P_PORTOK if portok else "")'),
    "node-none-builtin": ("node", '    if v == "none":\n        return ""\n', ''),
    "fan-portok":   ("node", '    fan_shape = _P2P_SHAPE if portok else _P2P_SHAPE.replace("@portok", "@nocount")', '    fan_shape = _P2P_SHAPE'),
    "node-nocap":   ("node", '            "portok_none": 1,', '            '),
    "node-none-elements": ("node", '"  set portok { typeof th dport; flags interval;%s }" % (" elements = { %s }" % portok if portok else ""),',
                           '"  set portok { typeof th dport; flags interval; elements = { %s } }" % portok,'),
    "node-unread":  ("node", '                portok=(smart or {}).get("p2p_portok"),', '                portok=None,'),
    "node-nodefault": ("node", '_P2P_PORTOK = "1194, 3478-3481, 4500, 5222-5223, 5349, 8801-8810, 19302-19309, 27000-27200, 51820"',
                       '_P2P_PORTOK = "3478-3481, 4500, 5222-5223, 5349, 8801-8810, 19302-19309, 27000-27200"'),
    "panel-twin":   ("panel", 'P2P_PORTOK_DEFAULT = ["1194", "3478-3481",', 'P2P_PORTOK_DEFAULT = ["3478-3481",'),
    "panel-number-empty": ("panel", '    if not isinstance(raw, str):                              # a number, an object: named, never read as "empty" (s11c F15)\n        return None, perr("Not a port or a port range (1-65535): {v1}", v1=str(raw)[:40])\n',
                           '    raw = raw if isinstance(raw, str) else None\n'),
    "panel-dropzero": ("panel", '        raw = " ".join(str(x) for x in raw)', '        raw = " ".join(str(x) for x in raw if x)'),
    "panel-noname": ("panel", '    return None, perr("Not a port or a port range (1-65535): {v1}", v1=", ".join(bad[:5]) or str(raw)[:40])',
                     '    return None, perr("Not a port or a port range (1-65535): {v1}", v1="")'),
    "panel-empty":  ("panel", '    if canon == "empty":\n        return None, perr("Keep at least one port', '    if canon == "empty":\n        return [], None\n        return None, perr("Keep at least one port'),
    "panel-none-refused": ("panel", '    if raw == []:\n        return [], None\n', ''),
    "panel-keepdefault": ("panel", '                if _pok == P2P_PORTOK_DEFAULT:\n                    cur.pop("p2p_portok", None)', '                if False:\n                    cur.pop("p2p_portok", None)'),
    "node-save-unwired": ("panel", '        if "p2p_portok" in body:                # this node\'s own never-cut ports', '        if False:                # this node\'s own never-cut ports'),
    "wire-always":  ("panel", '    return "none" if not eff else None if eff == P2P_PORTOK_DEFAULT else ", ".join(eff)', '    return "none" if not eff else ", ".join(eff)'),
    "wire-fleetonly": ("panel", '    eff = own if own is not None else fleet', '    eff = fleet'),
    "wire-string":  ("panel", '    return own if isinstance(own, list) and own else [] if', '    return own if own else [] if'),
    "wire-none-absent": ("panel", '    eff = own if own is not None else fleet if isinstance(fleet, list) else P2P_PORTOK_DEFAULT',
                         '    eff = own if own else fleet if isinstance(fleet, list) and fleet else P2P_PORTOK_DEFAULT'),
    "node-none-aslist": ("panel", '                nodes[nid]["p2p_portok_none"] = True', '                nodes[nid]["p2p_portok"] = []'),
    "flag-beats-list": ("panel", '    return own if isinstance(own, list) and own else [] if (c or {}).get("p2p_portok_none") is True else None',
                        '    return [] if (c or {}).get("p2p_portok_none") is True else own if isinstance(own, list) and own else None'),
    "issue-off":    ("panel", '    if portok_none and _srp is not None and not _srp.get("portok_none"):', '    if False:'),
    "issue-unwired": ("panel", '                                portok_none=p2p_portok_wire(Handler.deps.get("panel_settings") or {}, c) == "none",\n', ''),
    "wire-none-token": ("panel", '    return "none" if not eff else None', '    return "" if not eff else None'),
    "wire-unwired": ("panel", '**({"p2p_portok": _pokw} if (_pokw := p2p_portok_wire(_ps, node)) else {}),', ''),
    "unpublished":  ("panel", '                        "p2p_portok": node_portok(c),\n', ''),
}


def key(c):
    return (c * 43)[:43] + "="


# [5] under No exceptions, the fan-out on the real kernel: 40 new destinations on Steam's 27015 (the built-in list, still
# uncounted) do not flag the client; 40 on 40000 do. Prints FLAG27 / FLAG40 = whether 10.9.0.2 is in @flag after each.
WIRE_FAN = base.WIRE.split("nft add element")[0] + r'''
fl() { nft list set inet swg_p2p flag | grep -c "10.9.0.2"; }
nsenter -t "$CPID" -n python3 -c '
import socket
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("10.9.0.2", 0))
for i in range(40):
    s.sendto(b"\x38" * 41, ("198.51.100.%d" % (10 + i), 27015))
'
sleep 0.3
echo "FLAG27 $(fl)"
nsenter -t "$CPID" -n python3 -c '
import socket
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("10.9.0.2", 0))
for i in range(40):
    s.sendto(b"\x38" * 41, ("198.51.100.%d" % (60 + i), 40000))
'
sleep 0.3
echo "FLAG40 $(fl)"
kill $CPID 2>/dev/null
'''

# [5] the namespace router of p2p_policy_selftest [25]: client 10.9.0.2, FLAGGED; a DHT get_peers to :1194, then three UDP
# packets to :1194 and three to :1195; the WAN's postrouting counts what left. None = could not set up.
WIRE_PORTOK = base.WIRE.split("nft add element")[0] + r'''
nft add element inet swg_p2p flag '{ 10.9.0.2 timeout 10m }'
nft -f - <<'EOT' || { echo SETUP-FAILED leave; kill $CPID; exit 0; }
table inet leave {
  counter ok {}
  counter cut {}
  chain post {
    type filter hook postrouting priority 300;
    oifname "eth0" udp dport 1194 counter name ok
    oifname "eth0" udp dport 1195 counter name cut
  }
}
EOT
nsenter -t "$CPID" -n python3 -c '
import os, socket
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("10.9.0.2", 0))
s.sendto(b"d1:ad2:id20:" + os.urandom(20) + b"9:info_hash20:" + os.urandom(20) + b"e1:q9:get_peers1:t2:aa1:y1:qe", ("198.51.100.9", 1194))
for port in (1194, 1195):
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind(("10.9.0.2", 40000 + port))
    for i in range(3):
        u.sendto(b"\x38" + os.urandom(40), ("198.51.100.200", port))
'
sleep 0.3
pk() { nft list counter inet "$1" "$2" | grep -o "packets [0-9]*" | grep -o "[0-9]*"; }
echo "DHT $(pk swg_p2p dht)"
echo "LEFT $(pk leave ok) $(pk leave cut)"
kill $CPID 2>/dev/null
'''


def _wire(table, script):
    with tempfile.NamedTemporaryFile("w", suffix=".nft", delete=False) as f:
        f.write(table)
    try:
        r = subprocess.run(["sudo", "-n", "unshare", "-n", "bash", "-s", f.name], input=script, capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    finally:
        os.unlink(f.name)
    return {ln.split(" ", 1)[0]: ln.split(" ", 1)[1].strip() for ln in (r.stdout or "").splitlines() if " " in ln}


def node_checks(src, psrc, ok):
    m = base.load(src)
    D = m._P2P_PORTOK
    # [1]
    ok(m._p2p_portok("51820, 1194 , 3478-3481, 3480-3500, 7000") == "1194, 3478-3500, 7000, 51820",
       "[1] canonical: merged and sorted (%s)" % m._p2p_portok("51820, 1194 , 3478-3481, 3480-3500, 7000"))
    ok(m._p2p_portok("1194, 1195-1200") == "1194-1200", "[1] adjacent ranges join (%s)" % m._p2p_portok("1194, 1195-1200"))
    ok(m._p2p_portok("none") == "", "[1] \"none\" (No exceptions) → \"\" — an empty set (%r)" % m._p2p_portok("none"))
    bad = [None, "", "  ", 7, "x", "0", "70000", "9-8", "None", " none", ", ".join(str(2000 + 2 * i) for i in range(33))]
    got = [m._p2p_portok(b) for b in bad]
    ok(all(g == D for g in got), "[1] absent, empty, junk, out of range, reversed or past the port rules' 32 entries → the built-in list (%s)"
       % [b for b, g in zip(bad, got) if g != D][:3])
    ok(m._p2p_portok("none") != D and all(g == D for g in got[8:10]), "[1] only the exact token \"none\" is No exceptions")
    # [2]
    def table(portok):
        mm = base.load(src); b = base.Box()
        mm.run = b.run; mm.GEO_DIR = tempfile.mkdtemp(); mm._relay_links = lambda cfg: ()
        mm._ensure_p2p(None, {"10.8.0.0/24": ["torrents"]}, {}, {"changed": 0, "errors": []}, portok=portok)
        return "".join(i or "" for a, i in b.cmds if a[:2] == ["nft", "-f"])
    t1, t0 = table("51820, 1194"), table(None)
    ok("set portok { typeof th dport; flags interval; elements = { 1194, 51820 } }" in t1, "[2] the wire's list renders @portok")
    ok("set portok { typeof th dport; flags interval; elements = { %s } }" % D in t0, "[2] no wire → the built-in list")
    tn = table("none")
    ok("set portok { typeof th dport; flags interval; }" in tn and "elements = {  }" not in tn,
       "[2] \"none\" → the set with no elements (%s)" % [ln.strip() for ln in tn.splitlines() if "set portok" in ln][:1])
    fan = [ln for ln in tn.splitlines() if "meter p2pfan" in ln]
    ok("set nocount { typeof th dport; flags interval; elements = { %s } }" % D in tn and fan and "th dport != @nocount" in fan[0],
       "[2] under \"none\" the fan-out keeps the built-in list uncounted (@nocount): who gets flagged does not change")
    ok("nocount" not in t1 and "nocount" not in t0, "[2] any other list renders as before — no @nocount")
    # [3]
    seen = []
    m2 = base.load(src)
    m2.run = lambda a, input_text=None, timeout=20: types.SimpleNamespace(returncode=0, stdout="", stderr="")
    m2.GEO_DIR = tempfile.mkdtemp()
    for fn in ("_ensure_fwd_iptables", "_ensure_sni_router", "_ensure_smart_xtstring", "reconcile_catk_chain", "_ensure_smart_dnsmasq",
               "_dnsmasq_refill", "_ensure_doh_block", "_ensure_mech_block", "_smart_geo_refresh", "_smart_load_cidrs",
               "_panel_list_refresh", "_apply_routing_reset", "_smart_domain_refresh"):
        setattr(m2, fn, (lambda *a, **k: ({}, {})) if fn == "_smart_domain_refresh" else (lambda *a, **k: None))
    m2._ensure_smart_nft = lambda *a, **k: {}
    m2._cascade_local_routes = lambda cfg, _proc=None: []
    m2._ensure_p2p = lambda *a, **k: seen.append(k.get("portok"))
    m2.reconcile_cascade({"interfaces": {}}, {}, {"entries": [], "p2p": None, "p2p_portok": "1194, 51820"})
    ok(seen == ["1194, 51820"], "[3] reconcile_cascade hands smart.p2p_portok to _ensure_p2p (%s)" % seen)
    # [4]
    pm = re.search(r'^P2P_PORTOK_DEFAULT = (\[.*\])', psrc, re.M)
    jm = re.search(r'^export const P2P_PORTOK_DEFAULT = (\[.*\]);', MODEL, re.M)
    pl = json.loads(pm.group(1)) if pm else None
    jl = json.loads(jm.group(1)) if jm else None
    ok(pl is not None and jl is not None and ", ".join(pl) == D and jl == pl and "1194" in pl and "51820" in pl,
       "[4] one built-in list in swg-noded, the panel and the SPA, with 1194 and 51820 (%s | %s | %s)" % (D, pl, jl))
    # [12] the node says it reads "none"
    ok("def smart_status" in src and re.search(r'"portok_none": 1[,}]', src[src.index("def smart_status"):]) is not None,
       "[12] swg-noded's smart_status reports portok_none (the panel's node card reads it)")
    # [5]
    if subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode != 0:
        print("  SKIPPED [5] real nft / kernel — no `sudo -n` here")
        return
    merged = m._p2p_portok("1194, 3478-3500, 3490-3510, 51820, 1195-1199")
    tl = m._p2p_nft("block", [], [], [], True, portok=merged)
    out = _wire(tl, "nft -f \"$1\" && echo LOADED yes")
    ok(out is not None and out.get("LOADED") == "yes", "[5] a merged list loads on the real nft (%s)" % merged)
    tb = m._p2p_nft("block", [], [], [], True, portok=m._p2p_portok("1194, 51820"))
    out = _wire(tb, WIRE_PORTOK)
    if not out or "LEFT" not in out:
        print("  SKIPPED [5] real kernel — the throwaway namespaces could not be set up here")
        return
    ok(out["LEFT"].split() == ["3", "0"], "[5] a flagged source's flow to the exempt port leaves, to the next port is cut (left %s)" % out["LEFT"])
    ok(out.get("DHT") == "1", "[5] a DHT query to the exempt port is still caught by signature (dht %s)" % out.get("DHT"))
    tn = m._p2p_nft("block", [], [], [], True, portok=m._p2p_portok("none"))
    out = _wire(tn, "nft -f \"$1\" && echo LOADED yes")
    ok(out is not None and out.get("LOADED") == "yes", "[5] the empty set (No exceptions) loads on the real nft")
    out = _wire(tn, WIRE_PORTOK)
    if out and "LEFT" in out:
        ok(out["LEFT"].split() == ["0", "0"] and out.get("DHT") == "1",
           "[5] under No exceptions a flagged source's flow to 1194 is cut too, DHT still caught (left %s, dht %s)" % (out["LEFT"], out.get("DHT")))
    out = _wire(tn, WIRE_FAN)
    if out and "FLAG40" in out:
        ok(out.get("FLAG27") == "0" and out.get("FLAG40") == "1",
           "[5] under No exceptions 40 new destinations on 27015 do not flag a source, 40 on 40000 do (%s / %s)" % (out.get("FLAG27"), out.get("FLAG40")))


def released_checks(ok):
    """[10] RELEASED's swg-noded — what a node not yet updated runs — reads "none" as its built-in list."""
    r = subprocess.run(["git", "-C", ROOT, "show", "%s:swg-noded" % RELEASED], capture_output=True, text=True)
    if r.returncode != 0 or "def _p2p_portok" not in r.stdout:
        print("  SKIPPED [10] no %s:swg-noded with the never-cut list here" % RELEASED)
        return
    mo = base.load(r.stdout)
    ok(mo._p2p_portok("none") == mo._P2P_PORTOK, "[10] the released node reads \"none\" as its built-in list (%s)" % mo._p2p_portok("none"))


STORED = {}   # what panel_checks left on disk for [11]


def released_panel_checks(ok):
    """[11] RELEASED's swg-panel-server — a panel rolled back to it — on the node record this panel stored for
    No exceptions: the save its own SPA then makes (its nFields: a list joined to text, else null) must go through."""
    r = subprocess.run(["git", "-C", ROOT, "show", "%s:swg-panel-server" % RELEASED], capture_output=True, text=True)
    if r.returncode != 0 or "def p2p_portok_clean" not in r.stdout:
        print("  SKIPPED [11] no %s:swg-panel-server with the never-cut list here" % RELEASED)
        return
    if not STORED.get("n2_none"):
        ok(False, "[11] panel_checks stored the node's No exceptions first")
        return
    tmp = tempfile.mkdtemp(prefix="p2p-portok-rel-")
    server = os.path.join(tmp, "swg-panel-server")
    open(server, "w", encoding="utf-8").write(r.stdout)
    state = os.path.join(tmp, "state"); os.makedirs(state); stats = os.path.join(tmp, "stats"); os.makedirs(stats)
    nodes, users = os.path.join(state, "nodes.json"), os.path.join(state, "users.json")
    json.dump({"n2": dict(STORED["n2_none"], id="n2", name="node-b", ifaces={"wg0": {}})}, open(nodes, "w"))
    json.dump({"version": 1, "users": {}, "peers": {}}, open(users, "w"))
    fleet = os.path.join(tmp, "fleet.json")
    json.dump({"nodes_path": nodes, "roster_path": users, "stats_dir": stats,
               "panel_settings_path": os.path.join(state, "panel-settings.json")}, open(fleet, "w"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    log = open(os.path.join(tmp, "panel.log"), "w+")
    proc = subprocess.Popen([sys.executable, server], stdout=log, stderr=subprocess.STDOUT,
                            env={**os.environ, "SWG_PANEL_FLEET": fleet, "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1",
                                 "SWG_PANEL_PORT": str(port), "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "",
                                 "SWG_PANEL_TLS_KEY": "", "SWG_PANEL_STATE_TTL": "0"})

    def req(path, data=None):
        rq = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=json.dumps(data).encode() if data is not None else None,
                                    headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(rq, timeout=30) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")
    try:
        for _ in range(150):
            try:
                urllib.request.urlopen("http://127.0.0.1:%d/healthz" % port, timeout=2); break
            except Exception:
                if proc.poll() is not None:
                    ok(False, "[11] the released panel started (%s)" % open(log.name).read()[-400:]); return
                time.sleep(0.1)
        c, st = req("/api/state")
        ns = (st.get("data") or st).get("nodes") or []
        n2 = next((n for n in (ns.values() if isinstance(ns, dict) else ns) if n.get("id") == "n2"), {})
        pok = n2.get("p2p_portok")
        sent = ", ".join(pok) if isinstance(pok, list) else None          # what its SPA's nFields makes of it, posted with every save
        c, r = req("/api/nodes/update", {"id": "n2", "p2p_portok": sent})
        ok(c == 200, "[11] a rolled-back panel saves the node this panel set to No exceptions (it reads %r, posts %r: %s %s)"
           % (pok, sent, c, str(r)[:100]))
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except Exception:
            proc.kill()


def panel_checks(src, ok):
    tmp = tempfile.mkdtemp(prefix="p2p-portok-")
    server = os.path.join(tmp, "swg-panel-server")
    open(server, "w", encoding="utf-8").write(src)
    state = os.path.join(tmp, "state"); os.makedirs(state); stats = os.path.join(tmp, "stats"); os.makedirs(stats)
    nodes, users = os.path.join(state, "nodes.json"), os.path.join(state, "users.json")
    json.dump({"n1": {"id": "n1", "name": "node-a", "ifaces": {"wg0": {}}},
               "n2": {"id": "n2", "name": "node-b", "ifaces": {"wg0": {}}}}, open(nodes, "w"))
    json.dump({"version": 1, "users": {}, "peers": {}}, open(users, "w"))
    fleet = os.path.join(tmp, "fleet.json")
    json.dump({"nodes_path": nodes, "roster_path": users, "stats_dir": stats,
               "panel_settings_path": os.path.join(state, "panel-settings.json")}, open(fleet, "w"))
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    log = open(os.path.join(tmp, "panel.log"), "w+")
    proc = subprocess.Popen([sys.executable, server], stdout=log, stderr=subprocess.STDOUT,
                            env={**os.environ, "SWG_PANEL_FLEET": fleet, "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1",
                                 "SWG_PANEL_PORT": str(port), "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "",
                                 "SWG_PANEL_TLS_KEY": "", "SWG_PANEL_STATE_TTL": "0"})

    def req(path, data=None, token=None):
        r = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=json.dumps(data).encode() if data is not None else None,
                                   headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
        try:
            with urllib.request.urlopen(r, timeout=30) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def snapshot(sr=None):
        return {"hostname": "n", "generated_at": int(time.time()), "noded_version": "t", **({"smartroute": sr} if sr else {}),
                "interfaces": {"wg0": {"peers": [], "meta": {"subnet": "10.8.0.0/24", "listen_port": 51820, "public_key": key("Z"),
                                                             "address": "10.8.0.1/24"}}}}

    def wire(tok, sr=None):
        c, r = req("/api/node/sync", {"snapshot": snapshot(sr)}, tok)
        return (r.get("smart") or {}).get("p2p_portok", "ABSENT") if c == 200 else "SYNC %s" % c

    def ps():
        c, st = req("/api/state")
        return ((st.get("data") or st).get("panel_settings") or {})

    def stnode(nid):
        c, st = req("/api/state")
        ns = (st.get("data") or st).get("nodes") or []
        ns = ns.values() if isinstance(ns, dict) else ns
        return next((n for n in ns if n.get("id") == nid), {})

    try:
        for _ in range(150):
            try:
                urllib.request.urlopen("http://127.0.0.1:%d/healthz" % port, timeout=2); break
            except Exception:
                if proc.poll() is not None:
                    ok(False, "the panel started (%s)" % open(log.name).read()[-600:]); return
                time.sleep(0.1)
        t1 = req("/api/nodes/rotate", {"id": "n1"})[1]["data"]["token"]
        t2 = req("/api/nodes/rotate", {"id": "n2"})[1]["data"]["token"]
        # [8] the defaults: no key
        ok(wire(t1) == "ABSENT" and wire(t2) == "ABSENT", "[8] on the defaults no p2p_portok on the wire")
        # [6]
        c, r = req("/api/panel/settings", {"p2p_portok": "51820 1194, 3478-3481 3480-3500"})
        ok(c == 200 and ps().get("p2p_portok") == ["1194", "3478-3500", "51820"],
           "[6] the fleet list is stored merged and sorted (%s %s)" % (c, ps().get("p2p_portok")))
        ok(wire(t1) == "1194, 3478-3500, 51820" and wire(t2) == "1194, 3478-3500, 51820", "[8] a fleet list reaches every node (%s)" % wire(t1))
        c, r = req("/api/panel/settings", {"p2p_portok": "1194, 70000, x"})
        ok(c == 400 and "70000" in json.dumps(r) and ps().get("p2p_portok") == ["1194", "3478-3500", "51820"],
           "[6] a bad entry is refused by name, nothing changed (%s %s)" % (c, str(r)[:120]))
        c, r = req("/api/panel/settings", {"p2p_portok": ""})
        ok(c == 400 and "No exceptions" in json.dumps(r), "[6] empty text is refused, naming No exceptions (%s %s)" % (c, str(r)[:120]))
        c, r = req("/api/panel/settings", {"p2p_portok": "  ,  "})
        ok(c == 400 and ps().get("p2p_portok") == ["1194", "3478-3500", "51820"], "[6] blank text is refused too, nothing changed (%s)" % c)
        c, r = req("/api/panel/settings", {"p2p_portok": 1194})
        ok(c == 400 and "empty" not in json.dumps(r).lower() and "Keep at least one" not in json.dumps(r) and "1194" in json.dumps(r),
           "[6] a number (not a list or text) is named, never read as empty (s11c F15) (%s %s)" % (c, str(r)[:120]))
        c, r = req("/api/panel/settings", {"p2p_portok": [0, 1194]})
        ok(c == 400 and ps().get("p2p_portok") == ["1194", "3478-3500", "51820"], "[6] a 0 in a JSON list is refused, never dropped (%s)" % c)
        c, r = req("/api/panel/settings", {"p2p_portok": "\u0661\u0661\u0669\u0664"})
        ok(c == 400, "[6] digits that are not ASCII are refused, as the browser does (%s)" % c)
        c, r = req("/api/panel/settings", {"p2p_portok": " ".join(str(2000 + i) for i in range(33))})
        ok(c == 400 and "32" in json.dumps(r), "[6] past the port rules' 32 entries is refused, saying so (%s %s)" % (c, str(r)[:100]))
        c, r = req("/api/panel/settings", {"p2p_portok": "1194, 19302\u201319309, 51820"})
        ok(c == 200 and ps().get("p2p_portok") == ["1194", "19302-19309", "51820"], "[6] an en dash reads as a hyphen (%s %s)" % (c, ps().get("p2p_portok")))
        req("/api/panel/settings", {"p2p_portok": "51820 1194, 3478-3481 3480-3500"})
        # [7] + [8] the node's own
        c, r = req("/api/nodes/update", {"id": "n2", "p2p_portok": "1194, 8443"})
        ok(c == 200 and json.load(open(nodes))["n2"].get("p2p_portok") == ["1194", "8443"], "[7] a node's own list is stored (%s)" % c)
        ok(wire(t2) == "1194, 8443" and wire(t1) == "1194, 3478-3500, 51820", "[8] a node's own list reaches only that node (%s | %s)" % (wire(t2), wire(t1)))
        ok(stnode("n2").get("p2p_portok") == ["1194", "8443"] and stnode("n1").get("p2p_portok") is None,
           "[9] /api/state publishes the node's own list (%s)" % stnode("n2").get("p2p_portok"))
        req("/api/nodes/update", {"id": "n2", "p2p_portok": ", ".join(["1194", "3478-3481", "4500", "5222-5223", "5349", "8801-8810", "19302-19309", "27000-27200", "51820"])})
        ok(wire(t2) == "ABSENT", "[8] a node whose own list is the built-in one gets no key while the fleet's differs (%s)" % wire(t2))
        _nd = json.load(open(nodes)); _nd["n1"]["p2p_portok"] = "1194"; json.dump(_nd, open(nodes, "w"))
        ok(wire(t1) == "1194, 3478-3500, 51820", "[8] a stored value that is not a list (a hand edit) counts as absent — never its characters (%s)" % wire(t1))
        _nd = json.load(open(nodes)); _nd["n1"].pop("p2p_portok", None); json.dump(_nd, open(nodes, "w"))
        c, r = req("/api/nodes/update", {"id": "n2", "p2p_portok": "1194, 0"})
        ok(c == 400, "[7] a bad entry on the node is refused (%s)" % c)
        c, r = req("/api/nodes/update", {"id": "n2", "p2p_portok": None})
        ok(c == 200 and "p2p_portok" not in json.load(open(nodes))["n2"], "[7] null clears the node's own list (%s)" % c)
        # No exceptions (1.8.12): [] stored, published, "none" on the wire, by the three precedences
        c, r = req("/api/panel/settings", {"p2p_portok": []})
        ok(c == 200 and ps().get("p2p_portok") == [], "[6] an empty list is No exceptions, stored and published as [] (%s %s)" % (c, ps().get("p2p_portok")))
        ok(wire(t1) == "none" and wire(t2) == "none", "[8] a fleet [] is \"none\" on every node without its own list (%s | %s)" % (wire(t1), wire(t2)))
        req("/api/nodes/update", {"id": "n2", "p2p_portok": "1194, 8443"})
        ok(wire(t2) == "1194, 8443" and wire(t1) == "none", "[8] a node's own list beats a fleet [] (%s | %s)" % (wire(t2), wire(t1)))
        c, r = req("/api/nodes/update", {"id": "n2", "p2p_portok": []})
        _nd2 = json.load(open(nodes))["n2"]
        ok(c == 200 and _nd2.get("p2p_portok_none") is True and "p2p_portok" not in _nd2 and stnode("n2").get("p2p_portok") == [],
           "[7] a node's own No exceptions is stored apart — p2p_portok_none, no list — [9] and published as [] (%s %s)" % (c, _nd2))
        STORED["n2_none"] = dict(_nd2)
        req("/api/panel/settings", {"p2p_portok": "8443"})
        ok(wire(t2) == "none" and wire(t1) == "8443", "[8] a node's own [] beats the fleet's list (%s | %s)" % (wire(t2), wire(t1)))
        # [12] the card: the node is sent "none" — said while its smart report lacks portok_none, never with it or on a list
        _msg = "No exceptions for the torrent filter needs a node update"
        wire(t2, {"mode": "kernel", "src": 1}); wire(t1, {"mode": "kernel", "src": 1})
        _i2, _i1 = " ".join(stnode("n2").get("issues") or []), " ".join(stnode("n1").get("issues") or [])
        ok(_msg in _i2 and _msg not in _i1, "[12] a node sent \"none\" without portok_none in its report needs an update; one on a list does not (%s | %s)"
           % (_msg in _i2, _msg in _i1))
        wire(t2, {"mode": "kernel", "src": 1, "portok_none": 1})
        ok(_msg not in " ".join(stnode("n2").get("issues") or []), "[12] …and with portok_none reported it is not said")
        _nd = json.load(open(nodes)); _nd["n2"]["p2p_portok"] = ["8443"]; json.dump(_nd, open(nodes, "w"))
        ok(wire(t2) == "8443", "[8] a list stored beside the flag (an older panel's later save) wins (%s)" % wire(t2))
        _nd = json.load(open(nodes)); _nd["n2"].pop("p2p_portok", None); json.dump(_nd, open(nodes, "w"))
        c, r = req("/api/nodes/update", {"id": "n2", "p2p_portok": None})
        _nd2 = json.load(open(nodes))["n2"]
        ok(c == 200 and "p2p_portok" not in _nd2 and "p2p_portok_none" not in _nd2, "[7] null clears No exceptions too (%s)" % _nd2)
        # [6] back to the defaults → no key
        c, r = req("/api/panel/settings", {"p2p_portok": None})
        ok(c == 200 and "p2p_portok" not in ps(), "[6] null stores no key (%s)" % ps().get("p2p_portok"))
        req("/api/panel/settings", {"p2p_portok": "8443"})
        c, r = req("/api/panel/settings", {"p2p_portok": "51820, 1194, 3478-3481, 4500, 5222-5223, 5349, 8801-8810, 19302-19309, 27000-27200"})
        ok(c == 200 and "p2p_portok" not in ps() and wire(t1) == "ABSENT", "[6] the defaults typed out store no key, and the wire has none (%s)" % ps().get("p2p_portok"))
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except Exception:
            proc.kill()


def run_checks(psrc, nsrc):
    fails = []
    def ok(cond, what):
        print(("  PASS " if cond else "  FAIL ") + what)
        if not cond:
            fails.append(what)
    STORED.clear()
    node_checks(nsrc, psrc, ok)
    released_checks(ok)
    panel_checks(psrc, ok)
    released_panel_checks(ok)
    return fails


def main():
    if "--perturb" in sys.argv:
        missed = []
        for name, (which, old, new) in PLANTS.items():
            src = PSRC if which == "panel" else NSRC
            if src.count(old) != 1:
                print("PLANT %-17s anchor missing — fix the plant" % name); missed.append(name); continue
            p = src.replace(old, new)
            f = run_checks(p, NSRC) if which == "panel" else run_checks(PSRC, p)
            print("PLANT %-17s %s" % (name, ("RED  (" + f[0] + ")") if f else "GREEN — NOT CAUGHT"))
            if not f:
                missed.append(name)
        print("perturb:", "all caught" if not missed else "MISSED " + ", ".join(missed))
        return 1 if missed else 0
    f = run_checks(PSRC, NSRC)
    print("p2p_portok_selftest:", "PASS" if not f else "FAIL (%d)" % len(f))
    return 1 if f else 0


if __name__ == "__main__":
    sys.exit(main())
