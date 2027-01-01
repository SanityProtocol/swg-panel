#!/usr/bin/env python3
"""Self-test — torrents via the device's own port (docs/P2P-OWN-ADDRESS-PLAN.md Part C; docs/RELEASE-1.8.11-PLAN.md § S12).

Where P2P leaves by the server's own address — node policy Direct, or an interface whose own choice is Direct — each
device gets an incoming port: `p2p_port` on the peer (pool 20000-29999, unique, stored), forwarded by the node's own
`ip swg_p2pfwd` table. A node without one keeps every table and sync reply it had.

  THE NODE (the REAL swg-noded)
    [1] _p2p_fwd_take — direct: every device outside the strict subnets; iface: only the Direct group's; block / route /
        legacy and a bridge-mode Docker node: none; v4 only, ports from 1024, one entry per device and per port
    [2] _p2p_nft's guard exemption (`ct status dnat iifname {wan} return`) under direct only while devices are forwarded —
        without them the text is today's (golden); iface and block never carry it
    [3] _ensure_p2p takes smart.p2p_fwd into _P2P["fwd"] and renders the exemption from it; reconcile_cascade hands the wire
        to it and then calls _ensure_p2pfwd with what it kept
    [4] _ensure_p2pfwd — each device's address is its interface's egress (SNAT source / MASQUERADE device / the WAN's); a
        port a listener holds on that address or a wildcard is left out and reported `taken`; the report by interface; the
        sig gates a second pass; nothing to forward deletes table and sig; a refused load deletes the old table
    [5] build_snapshot carries `p2p_fwd` only while something is reported
    [6] the real nft loads the table; on the real kernel (throwaway namespaces, `sudo -n`; SKIPPED without) beside the
        direct-mode guard: an inbound DHT query and a BitTorrent handshake reach the device, its replies leave from
        address:port by the WAN even where a whole-interface forward's `from S lookup T` would carry them into a mesh leg,
        and the device's own flow from its port leaves from that port
  THE PANEL
    [7] p2p_ports_fill — lowest free, sorted peer-id order, a duplicate or out-of-pool port reassigned, `first` claims first;
        unique per node, one port a device (1.8.12 Scale P8): a full pool on n1 leaves room on n2, the same port on two
        nodes is kept by both, a two-node device takes one free on both, a save onto a node where its port is held re-takes
    [8] (a REAL panel process) the start-up backfill; a create takes the lowest free; an update keeps it; a delete frees it
    [9] the wire: Block → no key (byte-identical); Direct → every wg/awg device here outside a Torrents-blocked interface,
        one per device (its primary target); per-interface → only a Direct interface's devices; keyless targets never
    [10] the pool is refused for a NEW listen port (interface create / port change), never for the one a record holds
  SWG-SUB
    [11] _p2p_fwd_of — the port only where the node reports the interface forwarded and not taken, on the device's chosen
        target (the panel's rule, twinned)

Run: python3 tests/p2p_fwd_selftest.py     (0 = pass)
     --perturb   plant each defect in turn → every one must go RED (exit 0 when all are caught)
"""
import ast, importlib.machinery, json, os, re, socket, subprocess, sys, tempfile, time, types
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p2p_policy_selftest as base   # load, Box: the node's P2P gate harness
for _v in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
    os.environ.pop(_v, None)                     # its real panels answer on 127.0.0.1: a desktop proxy would answer instead

ROOT = os.path.abspath(os.path.join(HERE, ".."))
PANEL = os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")
SUB = os.environ.get("SWG_SUB") or os.path.join(ROOT, "swg-sub")
PSRC = open(PANEL, encoding="utf-8").read()
SSRC = open(SUB, encoding="utf-8").read()
NSRC = base.SRC

PLANTS = {   # name: (file, old text, planted text)
    "take-strict":   ("node", "and (scope[0] is None or any(a in n for n in inn)) and not any(a in n for n in out)):",
                      "and (scope[0] is None or any(a in n for n in inn))):"),
    "take-anygroup": ("node", '[g["subnets"] for g in groups if g["name"] == "d"][:1]', '[[n for g in groups for n in g["subnets"]]]'),
    "take-block":    ("node", 'if mode == "iface" else [None] if mode == "direct" else [])', 'if mode == "iface" else [None])'),
    "take-dupport":  ("node", "a not in ips and p not in ports", "a not in ips"),
    "take-bridge":   ("node", '    if not scope or NODE_NET == "bridge" or not isinstance(fwd, list):', '    if not scope or not isinstance(fwd, list):'),
    "guard-always":  ("node", '        if fwdin and mode == "direct" and oif:', '        if mode == "direct" and oif:'),
    "guard-never":   ("node", '        if fwdin and mode == "direct" and oif:', '        if False:'),
    "fwd-unread":    ("node", '                fwd=(smart or {}).get("p2p_fwd"),', '                fwd=None,'),
    "fwd-uncalled":  ("node", '    _ensure_p2pfwd(_P2P["fwd"], node_cfg, res)\n', ''),
    "addr-wan":      ("node", '                    addr_of[ifn] = to.group(1) if to else v4.get(o.group(1) if o else "") or wa', '                    addr_of[ifn] = wa'),
    "addr-oldparse": ("node", '            for d, a in _node_addrs():\n                if not a.startswith("169.254."):',
                      '            for d, a in re.findall(r"\\d+:\\s+([^\\s@]+)\\S*\\s+inet\\s+([\\d.]+)/", run(["ip", "-4", "-o", "addr", "show"]).stdout or ""):\n                if True:'),
    "addr-sorted":   ("node", '            wa = v4.get(_detect_wan()) or next(', '            wa = next('),
    "ifdown":        ("node", '                    if _dev_link_state(ifn) == "up":\n', '                    if True:\n'),
    "no-taken":      ("node", '                if any((h, p) in bound for h in (addr_of[ifn], "0.0.0.0", "*", "::")):', '                if False:'),
    "no-delete":     ("node", '            if _P2PFWD["loaded"] or os.path.exists(sigf):     # forwarded asks nothing', '            if False:     # forwarded asks nothing'),
    "no-retry":      ("node", '                if r.returncode == 0 or "No such file" in (r.stderr or ""):', '                if True:'),
    "no-siggate":    ("node", '        if cur_sig != sig or have.returncode != 0 or not re.search(', '        if True or not re.search('),
    "exists-only":   ("node", '        if cur_sig != sig or have.returncode != 0 or not re.search(', '        if cur_sig != sig or have.returncode != 0 or False and not re.search('),
    "fail-keeps":    ("node", '            if r.returncode != 0:                             # the old table would keep forwarding what it held: removed\n                run(["nft", "delete", "table", "ip", P2PFWD_TABLE])',
                      '            if r.returncode != 0:                             # the old table would keep forwarding what it held: removed\n                pass'),
    "snap-unsent":   ("node", '        snap["p2p_fwd"] = {i: dict(v) for i, v in _P2PFWD["report"].items()}', '        pass'),
    "no-rep":        ("node", '        L.append("    ct direction reply ct status dnat ip saddr @fwds meta mark set %#x" % P2P_BIT)',
                      '        L.append("    ct direction reply ct status dnat ip saddr @fwds")'),
    "no-post":       ("node", '              "    oifname { %s } meta l4proto { tcp, udp } snat to ip saddr . th sport map @out" % devs, "  }"]',
                      '              "    oifname { %s } meta l4proto { tcp, udp } counter" % devs, "  }"]'),
    "rep-prio":      ("node", '"    type filter hook prerouting priority mangle + 7; policy accept;"]', '"    type filter hook prerouting priority mangle + 6; policy accept;"]'),
    "prio-first":    ("node", '"  chain pre {", "    type nat hook prerouting priority dstnat + 5; policy accept;",',
                      '"  chain pre {", "    type nat hook prerouting priority dstnat - 5; policy accept;",'),
    "map-type":      ("node", '"  map in { typeof ip daddr . th dport : ip daddr; elements', '"  map in { type ipv4_addr . inet_service : ipv4_addr; elements'),
    "state-unread":  ("node", '        if not _P2PFWD["read"]:                               # once a process', '        if False:                               # once a process'),
    "state-failforget": ("node", '                _p2pfwd_keep(statef, (), {**gone, **{k: now + P2PFWD_DRAIN_S for k in _P2PFWD["rows"] | cur}})',
                      '                _p2pfwd_keep(statef, (), {})'),
    "fail-twice":    ("node", '{k: now + P2PFWD_DRAIN_S for k in _P2PFWD["rows"] | cur}', '{k: now + P2PFWD_DRAIN_S for k in _P2PFWD["rows"]}'),
    "inforce-anydnat": ("node", 'r"\\bdnat (?:ip )?to |\\bdrop\\b" if not rows else r"\\bdnat (?:ip )?to "', 'r" drop" if not rows else r" dnat "'),
    "drain-none":    ("node", '        gone.update({k: now + P2PFWD_DRAIN_S for k in _P2PFWD["rows"] - cur})\n', ''),
    "drain-pass":    ("node", 'ct status dnat ct mark and %#x == 0x0 meta l4proto { tcp, udp } ip saddr . th sport @gone drop" % PORTFWD_BIT)',
                      'ct status dnat ct mark and %#x == 0x0 meta l4proto { tcp, udp } ip saddr . th sport @gone counter" % PORTFWD_BIT)'),
    "drain-stays":   ("node", '        gone = {k: t for k, t in _P2PFWD["gone"].items() if t > now and k not in cur}', '        gone = {k: t for k, t in _P2PFWD["gone"].items() if t > now}'),
    "fill-dup":      ("panel", "        clash = {n for n in ns - ys if v in on.get(n, ())} if ok else set()", "        clash = set()"),
    "fill-fleetwide": ("panel", "        clash = {n for n in ns - ys if v in on.get(n, ())} if ok else set()",
                       "        clash = {n for n in ns - ys if any(v in s_ for s_ in on.values())} if ok else set()"),
    "fill-todofleet": ("panel", "next(_p2p_free(roster, lambda x: any(x in on.get(n, ()) for n in ns)), None)",
                       "next(_p2p_free(roster, lambda x: any(x in s_ for s_ in on.values())), None)"),
    "take-fleetwide": ("panel", '            if k != pid and isinstance(q, dict) and "p2p_port" in q and any(n in nodes for n in _p2p_on(q))}',
                       '            if k != pid and isinstance(q, dict) and "p2p_port" in q}'),
    "take-fastfleet": ("panel", "        return x in here[0]\n", "        return True\n"),
    "nodes-wgonly":  ("panel", '    return (t["node"] for t in (p.get("targets") or []) if isinstance(t, dict) and isinstance(t.get("node"), str) and t["node"])',
                      '    return (t["node"] for t in (p.get("targets") or []) if isinstance(t, dict) and isinstance(t.get("node"), str) and t["node"] and not _is_self_contained_target(t))'),
    "set-noclash":   ("panel", "            clash = _p2p_clash(roster, pid, held, ns - was, book)", "            clash = set()"),
    "set-newonly":   ("panel", "        if ns & was and p2p_port_wanted(rec) and not p2p_port_wanted(p):\n            clash |= _p2p_clash(",
                      "        if False:\n            clash |= _p2p_clash("),
    "set-dropnone":  ("panel", "        if _free:\n            log(LOG_NOTICE, \"p2p: device %s's incoming torrent port %s is another",
                      "        if True:\n            log(LOG_NOTICE, \"p2p: device %s's incoming torrent port %s is another"),
    "fill-nofull":   ("panel", "        x = None if any(f <= ns for f in full) else next(", "        x = None if False else next("),
    "fill-first":    ("panel", "        return (k not in first, not (isinstance(q, dict) and p2p_port_wanted(q)), k)",
                      "        return (not (isinstance(q, dict) and p2p_port_wanted(q)), k)"),
    "fill-fullrewrite": ("panel", '        if x != q.get("p2p_port"):\n', '        if True:\n'),
    "fill-keyless":  ("panel", '        elif p2p_port_wanted(q):\n            todo.append((q, ns, v if ok else None))',
                      '        else:\n            todo.append((q, ns, v if ok else None))'),
    "fill-noseed":   ("panel", '    if top is not None and roster.get("p2p_next") is None:', '    if False:'),
    "set-keyless":   ("panel", '    elif "p2p_port" not in rec and p2p_port_wanted(rec):     # a WDTT', '    elif "p2p_port" not in rec:     # a WDTT'),
    "set-takeback":  ("panel", '    held, ns, was = rec.get("p2p_port"), _p2p_nodes(rec), _p2p_nodes(p)\n',
                      '    held, ns, was = rec.get("p2p_port"), _p2p_nodes(rec), _p2p_nodes(p)\n    if not p2p_port_wanted(rec):\n        rec.pop("p2p_port", None)\n'),
    "lowest-first":  ("panel", '        nx = min(max([q.get("p2p_port") for q in', '        nx = lo or min(max([q.get("p2p_port") for q in'),
    "mark-ignored":  ("panel", '    if not (type(nx) is int and lo <= nx <= hi):', '    if True:'),
    "mark-still":    ("panel", '        _p2p_mark(roster, x)\n    return x', '        pass\n    return x'),
    "fill-floatown": ("panel", '            if not isinstance(v, (bool, int)) and float(v) == int(float(v)):', '            if False:'),
    "create-nokeep": ("panel", '                               keep=(_prev.get("desired_port"), _prev.get("listen_port"), (_prev.get("_lastcfg") or {}).get("listen_port")))',
                      '                               keep=())'),
    "fill-nostart":  ("panel", "        p2p_ports_at_start(_rp)", "        pass"),
    "set-dropped":   ("panel", '"routes", "share", "private", "router", "p2p_port"', '"routes", "share", "private", "router"'),   # the tuple's head: a field appended keeps the anchor
    # K2 (1.8.12 Scale): the holder-wins rule for a kept duplicate, the import-loop port book, transfers
    "set-yielddropped": ("panel", "    yl, clash = _p2p_yields(p) & ns & was, set()", "    yl, clash = set(), set()"),
    "set-yieldall":  ("panel", "            clash = _p2p_clash(roster, pid, held, ns - was, book)", "            clash = _p2p_clash(roster, pid, held, ns, book)"),
    "set-noyield":   ("panel", "            yl |= clash\n", "            pass\n"),
    "set-yieldleft": ("panel", "    yl, clash = _p2p_yields(p) & ns & was, set()", "    yl, clash = _p2p_yields(p) & was, set()"),
    "set-yieldrejoin": ("panel", "    yl, clash = _p2p_yields(p) & ns & was, set()", "    yl, clash = _p2p_yields(p) & ns, set()"),
    "set-noheal":    ("panel", "            _p2p_heal(roster, pid, held, clash)\n", ""),
    "on-anynode":    ("panel", '    return (t["node"] for t in (p.get("targets") or []) if isinstance(t, dict) and isinstance(t.get("node"), str) and t["node"])',
                      '    return (t.get("node") for t in (p.get("targets") or []) if isinstance(t, dict) and t.get("node"))'),
    "walk-whole":    ("panel", '    return [(pid, p) for pid, p in (roster.get("peers") or {}).items() if isinstance(p, dict) and any(\n'
                      '        isinstance(t, dict) and isinstance(t.get("node"), str) and t["node"] == nid for t in (p.get("targets") or ()))]',
                      '    return [(pid, p) for pid, p in (roster.get("peers") or {}).items() if isinstance(p, dict)]'),
    "set-flipany":   ("panel", "            clash |= _p2p_clash(roster, pid, held, ns & was, holders=True)", "            clash |= _p2p_clash(roster, pid, held, ns & was)"),
    "fwd-pidonly":   ("panel", "        k = (node_id in _p2p_yields(p), pid)", "        k = (False, pid)"),
    "fwd-all":       ("panel", "    out = [[str(a), q] for a, q, k in sorted(rows) if owner[q] == k]", "    out = [[str(a), q] for a, q, k in sorted(rows)]"),
    "fwd-inscope":   ("panel", "    out = [[str(a), q] for a, q, k in sorted(rows) if owner[q] == k]",
                      "    out = [[str(a), q] for a, q, k in sorted(rows) if min(k_ for _a, q_, k_ in rows if q_ == q) == k]"),
    "fill-onepass":  ("panel", "            for n in ns - ys - clash:                         # where it holds its port",
                      "            for n in ns - clash:                         # where it holds its port"),
    "fill-ysignored": ("panel", "        ys = _p2p_yields(q) & ns if ok else set()", "        ys = set()"),
    "fill-staleclash": ("panel", "                keep(q, v, ns, {n for n in ns if v in on.get(n, ())})   # — by now",
                        "                keep(q, v, ns, {n for n in ns if v in on.get(n, ()) and n == min(ns)})   # — by now"),
    "fill-moveyield": ("panel", "        if ok and not (clash and p2p_port_wanted(q)):\n            top = v if top is None else max(top, v)",
                       "        if ok and not ((clash or ys) and p2p_port_wanted(q)):\n            top = v if top is None else max(top, v)"),
    "fill-wantedsort": ("panel", "        return (k not in first, not (isinstance(q, dict) and p2p_port_wanted(q)), k)",
                        "        return (k not in first, k)"),
    "fill-dropnone": ("panel", "            if v is not None:                                 # none free", "            if False:                                 # none free"),
    "fill-noyieldmark": ("panel", "        y = sorted(clash)\n", "        y = []\n"),
    "fill-keepyield": ("panel", '        if "p2p_yield" in q:\n            q.pop("p2p_yield")\n            changed = True\n', ""),
    "book-stale":    ("panel", "    if book is not None:\n        _p2p_book_move(book, None, rec)\n", ""),
    "book-nodel":    ("panel", "    if book is not None:\n        _p2p_book_move(book, p, None)", "    if False:\n        _p2p_book_move(book, p, None)"),
    "book-unwired":  ("panel", "                    }, int(time.time()), book=_bk)", "                    }, int(time.time()))"),
    "xfer-sent":     ("panel", '        moved.pop("p2p_yield", None)', '        pass'),
    "xfer-yieldport": ("panel", '            moved.pop("p2p_port", None) # its port here is another device', '            pass # its port here is another device'),
    "xfer-staleyield": ("panel", '        if type(p.get("p2p_port")) is int and owner.get(p["p2p_port"]) != (nid in _p2p_yields(p), pid):',
                        '        if nid in _p2p_yields(p):'),
    "xfer-clash":    ("panel", 'if k not in ("targets", "p2p_port", "p2p_yield", "forwards", "ext")}', 'if k not in ("targets", "p2p_port", "forwards", "ext")}'),
    "xfer-merge":    ("panel", '**{k: cur_p[k] for k in ("p2p_port", "p2p_yield") if k in cur_p}}', '**{k: cur_p[k] for k in ("p2p_port",) if k in cur_p}}'),
    "sub-noyield":   ("sub", '    if _p2p_lost(peers, pid, port, tg.get("node"), tg.get("node") in _p2p_yields(p)):', '    if False:'),
    "sub-pidonly":   ("sub", "    return any((nid in _p2p_yields(q), qid) < (mine, pid) for qid, q in (peers or {}).items()",
                      "    return any(qid < pid for qid, q in (peers or {}).items()"),
    "sub-yieldonly": ("sub", '    if _p2p_lost(peers, pid, port, tg.get("node"), tg.get("node") in _p2p_yields(p)):',
                      '    if tg.get("node") in _p2p_yields(p) and _p2p_lost(peers, pid, port, tg.get("node"), True):'),
    "set-noalloc":   ("panel", "        if _free:                                             # pool full", "        if False:                                             # pool full"),
    "wire-block":    ("panel", '    d = ((plan or {}).get("_p2pi") or {}).get("direct") if pol == "iface" else None',
                      '    d = ((plan or {}).get("_p2pi") or {}).get("direct") if pol == "iface" else ["0.0.0.0/0"]'),
    "wire-strict":   ("panel", '        return ("direct", tuple(sorted(x for x, ids in (mech or {}).items() if "torrents" in (ids or ()))))',
                      '        return ("direct", ())'),
    "wire-both":     ("panel", "            rows.append((min(ts)[2], port, k))", "            rows += [(t_[2], port, k) for t_ in ts]"),
    "wire-firstif":  ("panel", '                    ts.append((_fp_role(t) != "primary", str(t.get("iface") or ""), a))',
                      '                    ts.append((False, str(t.get("iface") or ""), a))'),
    "wire-keyless":  ("panel", '            if not isinstance(t, dict) or t.get("node") != node_id or _is_self_contained_target(t):\n                continue                                      # (the node first',
                      '            if not isinstance(t, dict) or t.get("node") != node_id:\n                continue                                      # (the node first'),
    "wire-unwired":  ("panel", '**({"p2p_fwd": _fwd} if (_fwd := p2p_fwd_for_node(_rmark, roster, _rid, p2p_fwd_scope(node, _blk_mech, my_plan), slot=nid)) else {}),', ''),
    "pool-wdtt":     ("panel", '            if _p and (_pr := p2p_pool_refusal(_p, keep=_own + _ran)):\n                return 400, {"ok": False, "error": _pr, "code": "bad_request"}\n', ''),
    "pool-csqtt":    ("panel", '        if _dtls and (_pr := p2p_pool_refusal(_dtls, keep=_own + _running_ports(deps, nid, "csqtt", iface))):   # (as WDTT: the conflict check by identity)\n            return 400, {"ok": False, "error": _pr, "code": "bad_request"}\n', ''),
    "pool-manage":   ("panel", '                        _pr = p2p_pool_refusal(_np, keep=_ownt)', '                        _pr = None'),
    "wdtt-noran":    ("panel", '(_pr := p2p_pool_refusal(_p, keep=_own + _ran))', '(_pr := p2p_pool_refusal(_p, keep=_own))'),
    "csqtt-noran":   ("panel", 'keep=_own + _running_ports(deps, nid, "csqtt", iface))):   # (as WDTT: the conflict check by identity)', 'keep=_own)):   # (as WDTT: the conflict check by identity)'),
    "wdtt-ranclash": ("panel", '                _lc = _port_conflict(deps, nodes, nid, _p, own=_own, me=("wdtt", iface))', '                _lc = _port_conflict(deps, nodes, nid, _p, own=_own + _ran)'),
    "ran-listonly":  ("panel", '    for k, x in (v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else ()):', '    for k, x in enumerate(v or []):'),
    "dialin-drawpool": ("panel", ' - {51820} - set(range(P2P_PORT_POOL[0], P2P_PORT_POOL[1] + 1)))', ' - {51820})'),
    "pool-dialin":   ("panel", '        if (_pr := p2p_pool_refusal(port)):                   # (a kept exit', '        if (_pr := None):                   # (a kept exit'),
    "pool-nokeep2":  ("panel", '        if P2P_PORT_POOL[0] <= p <= P2P_PORT_POOL[1] and str(p) not in {str(k).strip() for k in keep if k is not None}:',
                      '        if P2P_PORT_POOL[0] <= p <= P2P_PORT_POOL[1]:'),
    "turn-cpown":    ("panel", 'own=[_port_of(turn_listen_now(deps, nid, svc))], me=("turn", svc))', 'own=[_cp], me=("turn", svc))'),
    "turn-nownow":   ("panel", 'own=[_port_of(turn_listen_now(deps, nid, svc))], me=("turn", svc))', 'own=[], me=("turn", svc))'),
    "iface-nownow":  ("panel", 'own=_own + [ov.get("listen_port")],   # (its record', 'own=[ov.get("desired_port"), ov.get("listen_port")],   # (its record'),
    "pool-open":     ("panel", "        return p2p_pool_refusal(port, keep)\n    return None", "        return None\n    return None"),
    "sub-taken":     ("sub", ' or port in (e.get("taken") if isinstance(e.get("taken"), list) else ()):', ':'),
    "sub-takenjunk": ("sub", 'port in (e.get("taken") if isinstance(e.get("taken"), list) else ())', 'port in (e.get("taken") or ())'),
    "sub-privaddr":  ("sub", "        if ipaddress.ip_address(str(e.get(\"addr\") or \"\")).is_global:", "        if True:"),
    "sub-anytarget": ("sub", '    if not mine or mine[1] != tg.get("iface"):\n        return {}', '    if not mine:\n        return {}'),
}


def key(c):
    return (c * 43)[:43] + "="


# [6] three throwaway namespaces: remote X 192.0.2.9 ──veth── this router R (eth0 192.0.2.1, the WAN) ──veth── device C
# 10.9.0.2. R holds the direct-mode swg_p2p ($1), this table ($2), rule 6880 (P2P_BIT → main) and a whole-interface forward's
# `from 10.9.0.0/24 lookup 7001` whose default is a mesh leg (a dummy, counting what it sends). None = could not set up.
WIRE_FWD = r'''
set -u
ip link set lo up
unshare -n sleep 30 & CPID=$!
unshare -n sleep 30 & XPID=$!
sleep 0.3
ip link add vr type veth peer name vc && ip link set vc netns $CPID && ip addr add 10.9.0.1/24 dev vr && ip link set vr up \
 && ip link add eth0 type veth peer name vx && ip link set vx netns $XPID && ip addr add 192.0.2.1/24 dev eth0 && ip link set eth0 up \
 && ip route add default via 192.0.2.9 dev eth0 && sysctl -qw net.ipv4.ip_forward=1 \
 && nsenter -t $CPID -n sh -c 'ip link set lo up; ip addr add 10.9.0.2/24 dev vc; ip link set vc up; ip route add default via 10.9.0.1' \
 && nsenter -t $XPID -n sh -c 'ip link set lo up; ip addr add 192.0.2.9/24 dev vx; ip link set vx up' \
 && ip rule add fwmark 0x40000000 lookup main pref 6880 \
 && ip rule add from 10.9.0.0/24 lookup 7001 pref 7001 \
 && ip link add mesh0 type dummy && ip link set mesh0 up && ip route add default dev mesh0 table 7001 \
 && nft add table ip keepnat && nft add chain ip keepnat pre '{ type nat hook prerouting priority dstnat; }' \
 || { echo SETUP-FAILED net; kill $CPID $XPID; exit 0; }
# (keepnat: a node's iptables NAT keeps the kernel's NAT hook registered, so an open flow keeps its binding when ours goes)
sleep 1
nft -f "$1" || { echo SETUP-FAILED p2p; kill $CPID $XPID; exit 0; }
nft -f "$2" || { echo LOADED no; kill $CPID $XPID; exit 0; }
echo LOADED yes
OUT=$(mktemp)
nsenter -t $CPID -n timeout 9 python3 -u -c '
import socket, select, os, time
u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind(("10.9.0.2", 20016))
t = socket.socket(); t.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); t.bind(("10.9.0.2", 20016)); t.listen(4)
end = time.time() + 4.0
while time.time() < end:
    r, _, _ = select.select([u, t], [], [], 0.2)
    if u in r:
        d, a = u.recvfrom(2048); print("C_UDP", a[0]); u.sendto(b"d1:rd2:id20:" + os.urandom(20) + b"e1:t2:aa1:y1:re", a)
    if t in r:
        c, a = t.accept(); c.settimeout(1)
        try:
            d = c.recv(100); print("C_TCP", a[0]); c.sendall(b"\x13BitTorrent protocol" + b"\0" * 48)
        except Exception as e:
            print("C_TCPERR", type(e).__name__)
u.sendto(b"d1:ad2:id20:" + os.urandom(20) + b"9:info_hash20:" + os.urandom(20) + b"e1:q9:get_peers1:t2:aa1:y1:qe", ("192.0.2.9", 5000))
' > "$OUT" 2>&1 &
sleep 0.5
if [ -s "${3:-}" ]; then (sleep 1.0; nft -f "$3" || echo "SWAP failed") & fi
nsenter -t $XPID -n timeout 9 python3 -c '
import socket, os, time
o = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); o.bind(("192.0.2.9", 5000)); o.settimeout(3)
u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.settimeout(1)
u.sendto(b"d1:ad2:id20:" + os.urandom(20) + b"e1:q4:ping1:t2:aa1:y1:qe", ("192.0.2.1", 20016))
try:
    print("X_UDP %s:%d" % u.recvfrom(2048)[1])
except Exception:
    print("X_UDP none")
t = socket.socket(); t.settimeout(1.5)
try:
    t.connect(("192.0.2.1", 20016)); t.sendall(b"\x13BitTorrent protocol" + b"\0" * 48); print("X_TCP %d" % len(t.recv(100)))
except Exception as e:
    print("X_TCP none")
time.sleep(1.5)                                   # the router may swap the table here ($3): the same flow again
u.sendto(b"d1:ad2:id20:" + os.urandom(20) + b"e1:q4:ping1:t2:ab1:y1:qe", ("192.0.2.1", 20016))
try:
    print("X_UDP2 %s:%d" % u.recvfrom(2048)[1])
except Exception:
    print("X_UDP2 none")
o.settimeout(4)
try:
    print("X_OWN %s:%d" % o.recvfrom(2048)[1])
except Exception:
    print("X_OWN none")
'
sleep 0.5
cat "$OUT"; rm -f "$OUT"
echo "DROPPED $(nft list counter inet swg_p2p dropped | grep -o 'packets [0-9]*' | grep -o '[0-9]*')"
kill $CPID $XPID 2>/dev/null
'''


def _wire(p2p, fwd, swap=""):
    fs = []
    for t in (p2p, fwd, swap):
        with tempfile.NamedTemporaryFile("w", suffix=".nft", delete=False) as f:
            f.write(t)
        fs.append(f.name)
    try:
        r = subprocess.run(["sudo", "-n", "unshare", "-n", "bash", "-s"] + fs, input=WIRE_FWD, capture_output=True, text=True, timeout=90)
    except Exception:
        return None
    finally:
        for f in fs:
            os.unlink(f)
    out = {}
    for ln in (r.stdout or "").splitlines():
        if " " in ln:
            k, v = ln.split(" ", 1)
            out[k] = v.strip() if k not in out else out[k] + " " + v.strip()   # a repeated key keeps every value
    return out


class FwdBox:
    """The few reads _ensure_p2pfwd makes, and what it ran."""
    NAT = ['-A POSTROUTING -s 10.8.0.0/24 -o eth0 -m comment --comment swg-egress:wg0 -j SNAT --to-source 198.51.100.7',
           '-A POSTROUTING -s 10.9.0.0/24 -o eth1 -m comment --comment "swg-egress:wg1" -j MASQUERADE',
           '-A POSTROUTING -s 10.11.0.0/24 -o ppp0 -m comment --comment swg-egress:wg3 -j MASQUERADE']
    ADDR = ("1: lo    inet 127.0.0.1/8 scope host lo\n2: eth0    inet 169.254.7.7/16 scope link eth0\n"
            "2: eth0    inet 192.0.2.1/24 brd 192.0.2.255 scope global eth0\n"
            "2: eth0    inet 192.0.2.77/24 scope global secondary eth0\n3: eth1@if9    inet 203.0.113.5/24 scope global eth1\n"
            "4: ppp0    inet 100.64.7.9 peer 100.64.0.1/32 scope global ppp0\n")
    SS = ("udp   UNCONN 0 0 0.0.0.0:51820 0.0.0.0:*\nudp   UNCONN 0 0 0.0.0.0:20001 0.0.0.0:*\n"
          "tcp   LISTEN 0 4096 192.0.2.1:20003 0.0.0.0:*\ntcp   LISTEN 0 4096 192.0.2.77:20004 0.0.0.0:*\ntcp   LISTEN 0 4096 127.0.0.53%lo:53 0.0.0.0:*\n")

    def __init__(self, refuse=False):
        self.cmds, self.table, self.refuse, self.delfail = [], None, refuse, 0

    def run(self, args, input_text=None, timeout=20):
        a = list(args); self.cmds.append((a, input_text)); out, rc = "", 0
        if a[:4] == ["iptables", "-t", "nat", "-S"]:
            out = "\n".join(self.NAT) + "\n"
        elif a[:4] == ["ip", "-4", "-o", "addr"]:
            out = self.ADDR
        elif a[:2] == ["ss", "-Hlntu"]:
            out = self.SS
        elif a[:4] == ["ip", "route", "show", "default"]:
            out = "default via 192.0.2.254 dev eth0 proto static\n"
        elif a[:2] == ["nft", "-f"]:
            if self.refuse:
                rc = 1
            else:
                self.table = input_text
        elif a[:4] == ["nft", "-t", "list", "table"]:
            rc, out = (0, self.table) if self.table else (1, "")
        elif a[:3] == ["nft", "delete", "table"]:
            if self.delfail:
                self.delfail -= 1
                return types.SimpleNamespace(returncode=1, stdout="", stderr="Error: busy")
            rc = 0 if self.table else 1
            self.table = None
            return types.SimpleNamespace(returncode=rc, stdout="", stderr="" if rc == 0 else "Error: No such file or directory")
        return types.SimpleNamespace(returncode=rc, stdout=out, stderr="refused" if rc else "")

    def loads(self):
        return [i for a, i in self.cmds if a[:2] == ["nft", "-f"]]


def node_checks(src, ok):
    m = base.load(src)
    # [1]
    F = [["10.8.0.2", 20000], ["10.8.0.3", 20001], ["10.7.0.4", 20002], ["10.9.0.5", 20003], ["10.8.0.2", 20004],
         ["10.8.0.6", 20000], ["10.8.0.7", 80], ["fd00::7", 20005], "junk", ["10.8.0.9"], ["x", 1]]
    g = lambda d: [{"name": "d", "subnets": d, "mark": 0x40000000, "oif": ["eth0"], "table": None},
                   {"name": "r7001", "subnets": ["10.9.0.0/24"], "mark": 0x40001b59, "oif": ["wgx"], "table": 7001}]
    got = m._p2p_fwd_take(F, "direct", ["10.7.0.0/24"], [])
    ok(got == [("10.8.0.2", 20000), ("10.8.0.3", 20001), ("10.9.0.5", 20003)],
       "[1] direct: outside strict; one entry per device and per port; v4, ports from 1024; junk skipped (%s)" % got)
    got = m._p2p_fwd_take(F, "iface", [], g(["10.8.0.0/24"]))
    ok(got == [("10.8.0.2", 20000), ("10.8.0.3", 20001)], "[1] iface: only the Direct group's devices — not a route group's (%s)" % got)
    ok(m._p2p_fwd_take(F, "iface", [], g([])[1:]) == [], "[1] iface with no Direct group: none")
    ok(all(m._p2p_fwd_take(F, md, [], []) == [] for md in ("block", "route", "legacy")), "[1] block / route / legacy: none")
    ok(m._p2p_fwd_take(None, "direct", [], []) == [] and m._p2p_fwd_take("10.8.0.2", "direct", [], []) == [], "[1] absent / not a list: none")
    m.NODE_NET = "bridge"
    ok(m._p2p_fwd_take(F, "direct", [], []) == [], "[1] a bridge-mode Docker node: none (the host's address is not its own)")
    m.NODE_NET = "host"
    # [2]
    d0, d1 = m._p2p_nft("direct", [], ["eth0"], [], True), m._p2p_nft("direct", [], ["eth0"], [], True, fwdin=True)
    line = '    ct status dnat ct mark and 0x20000000 == 0x0 iifname { "eth0" } return'      # (not an open port's: its Block holds)
    ok(line in d1 and line not in d0 and d1.replace(line + "\n", "") == d0,
       "[2] direct: the exemption only while devices are forwarded — otherwise today's text exactly")
    ok(line in d1 and d1.index(line) > d1.index("chain guard") and d1.index(line) == d1.index("    ct direction reply return", d1.index("chain guard")) + len("    ct direction reply return\n"),
       "[2] …right after the guard's `ct direction reply return`")
    grp = g(["10.8.0.0/24"])
    ok(m._p2p_nft("iface", [], [], [], True, groups=grp, fwdin=True) == m._p2p_nft("iface", [], [], [], True, groups=grp)
       and m._p2p_nft("block", [], [], [], True, fwdin=True) == m._p2p_nft("block", [], [], [], True),
       "[2] iface and block never carry it (iface's guard judges only its groups' sources)")
    # [3]
    def ensure(p2p, fwd, mech=None):
        mm = base.load(src); b = base.Box()
        mm.run = b.run; mm.GEO_DIR = tempfile.mkdtemp(); mm._relay_links = lambda cfg: ()
        mm._ensure_p2p(p2p, mech or {}, {}, {"changed": 0, "errors": []}, fwd=fwd)
        return mm._P2P["fwd"], b.tables.get("swg_p2p") or ""
    kept, tbl = ensure({"action": "direct"}, [["10.8.0.2", 20000]])
    ok(kept == [("10.8.0.2", 20000)] and line in tbl, "[3] direct + a device: kept, and the guard exempts DNAT'd arrivals (%s)" % kept)
    kept, tbl0 = ensure({"action": "direct"}, None)
    ok(kept == [] and line not in tbl0, "[3] direct, no wire: nothing kept, the text as before")
    kept, _ = ensure({"action": "block"}, [["10.8.0.2", 20000]])
    ok(kept == [], "[3] block: the wire is not taken")
    kept, _ = ensure({"action": "direct"}, [["10.8.0.2", 20000]], {"10.8.0.0/24": ["torrents"]})
    ok(kept == [], "[3] direct, the device on a Torrents-blocked interface: not taken")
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
    def fake_p2p(*a, **k):
        seen.append(("p2p", k.get("fwd"))); m2._P2P["fwd"] = [("10.8.0.2", 20000)]
    m2._ensure_p2p = fake_p2p
    m2._ensure_p2pfwd = lambda fwd, cfg, res: seen.append(("fwd", fwd))
    m2.reconcile_cascade({"interfaces": {}}, {}, {"entries": [], "p2p": None, "p2p_fwd": [["10.8.0.2", 20000]]})
    ok(seen == [("p2p", [["10.8.0.2", 20000]]), ("fwd", [("10.8.0.2", 20000)])],
       "[3] reconcile_cascade hands smart.p2p_fwd to _ensure_p2p, then what it kept to _ensure_p2pfwd (%s)" % seen)
    # [4]
    def fwd_pass(fwd, box=None, mm=None, down=(), wan="eth0"):
        mm = mm or base.load(src); b = box or FwdBox()
        mm.run = b.run; mm.GEO_DIR = mm.GEO_DIR if mm.GEO_DIR.startswith(tempfile.gettempdir()) else tempfile.mkdtemp()
        subs = {"wg0": "10.8.0.0/24", "wg1": "10.9.0.0/24", "wg2": "10.10.0.0/24", "wg3": "10.11.0.0/24", "wg4": "10.12.0.0/24"}
        mm._iface_subnet = lambda cfg, i: subs.get(i, "")
        mm._dev_link_state = lambda d: "absent" if d in down else "up"
        mm._detect_wan = lambda: wan
        mm._LOOP["n"] += 1                                     # a new pass (the address read is cached per pass)
        res = {"changed": 0, "errors": []}
        mm._ensure_p2pfwd(fwd, {"interfaces": {i: {} for i in subs}}, res)
        return mm, b, res
    FW = [("10.8.0.2", 20000), ("10.8.0.3", 20001), ("10.9.0.2", 20002), ("10.10.0.2", 20003), ("10.10.0.4", 20004), ("10.6.0.2", 20005),
          ("10.11.0.2", 20006), ("10.12.0.2", 20007)]
    mm, b, res = fwd_pass(FW, down=("wg4",))
    t = b.table or ""
    ok("10.8.0.2 . 20000 : 198.51.100.7 . 20000" in t and "203.0.113.5 . 20002 : 10.9.0.2" in t and "192.0.2.1 . 20004 : 10.10.0.4" in t,
       "[4] each device's address is its interface's egress: SNAT source, MASQUERADE device, else the WAN's (not a link-local first)")
    ok("100.64.7.9 . 20006 : 10.11.0.2" in t, "[4] a point-to-point WAN's address (`inet A peer B/32`) is read (review F9)")
    ok("20007" not in t and "wg4" not in mm._P2PFWD["report"], "[4] a device on an interface that is not up is left out (review F4)")
    ok("20001" not in t and "20003" not in t and "20005" not in t,
       "[4] a port a listener holds (wildcard, or bound on that address) is left out; a device on no interface here too")
    ok("192.0.2.1 . 20004 : 10.10.0.4" in t, "[4] …a port bound on ANOTHER address of the box is not taken")
    ok(mm._P2PFWD["report"] == {"wg0": {"addr": "198.51.100.7", "taken": [20001]}, "wg1": {"addr": "203.0.113.5", "taken": []},
                                "wg2": {"addr": "192.0.2.1", "taken": [20003]}, "wg3": {"addr": "100.64.7.9", "taken": []}},
       "[4] the report by interface: the address and the ports taken (%s)" % mm._P2PFWD["report"])
    ok('iifname { "eth0" }' in t and 'oifname { "eth0" }' in t and "meta mark set 0x40000000" in t and not res["errors"],
       "[4] in by the WAN, out by the WAN, the replies marked for rule 6880 (%s)" % res["errors"])
    ok("priority mangle + 7;" in t, "[4] the replies' mark at its own priority, not swg_s5x's mangle + 6 (review F44)")
    ok("priority dstnat + 5;" in t and "typeof ip daddr . th dport : ip daddr" in t,
       "[4] the DNAT runs after iptables/Docker/remnanode's (the first binding wins — theirs); the map by expression (review F10, F1)")
    n = len(b.loads())
    fwd_pass(FW, b, mm, down=("wg4",))
    ok(n == 1 and len(b.loads()) == 1, "[4] the same set again: no reload (sig) (%d → %d)" % (n, len(b.loads())))
    b.table = "table ip swg_p2pfwd {\n}\n"                  # flushed in place: it lists, with no rule
    fwd_pass(FW, b, mm, down=("wg4",))
    ok(len(b.loads()) == 2 and " dnat " in (b.table or ""), "[4] a table flushed in place is rebuilt — in force, not only there (review F14)")
    mw = fwd_pass(FW[3:5], wan="eth1")[0]
    ok(mw._P2PFWD["report"].get("wg2", {}).get("addr") == "203.0.113.5", "[4] the WAN's address is the default route's device (_detect_wan), "
       "not the first by name (review F8) (%s)" % mw._P2PFWD["report"])
    # the drain (review F2): a forward that ends drops its device's replies on flows still DNAT'd to it
    fwd_pass(FW[:2], b, mm)
    t2 = b.table or ""
    ok("set gone" in t2 and "10.9.0.2 . 20002" in t2 and "ip saddr . th sport @gone drop" in t2 and "10.8.0.2 . 20000 :" in t2,
       "[4] a device whose forward ended is drained while the others forward")
    fwd_pass([], b, mm)
    t3 = b.table or ""
    ok("set gone" in t3 and "10.8.0.2 . 20000" in t3 and "chain pre" not in t3 and "chain post" not in t3 and mm._P2PFWD["report"] == {},
       "[4] nothing forwarded any more (a switch to Block): the table holds the drain alone, nothing reported")
    fwd_pass([("10.8.0.2", 20000)], b, mm)
    ok("10.8.0.2 . 20000 :" in (b.table or "") and "10.8.0.2 . 20000," not in (b.table or "") and "10.8.0.2 . 20000 }" not in (b.table or ""),
       "[4] a device forwarded again leaves the drain")
    mm._P2PFWD["gone"] = {k: 0 for k in mm._P2PFWD["gone"]}
    fwd_pass([], b, mm)
    fwd_pass([], b, mm)
    mm._P2PFWD["gone"] = {k: 0 for k in mm._P2PFWD["gone"]}
    fwd_pass([], b, mm)
    ok(b.table is None and not os.path.exists(os.path.join(mm.GEO_DIR, ".p2pfwd.sig")) and mm._P2PFWD["report"] == {},
       "[4] once the drain has run its time: the table and its sig deleted, nothing reported")
    # a restart (review F47): the new process reads what the last one had in force — a forward that ended is still drained
    mr, br, _ = fwd_pass(FW[:2])
    m3 = base.load(src); m3.GEO_DIR = mr.GEO_DIR
    fwd_pass([], br, m3)
    ok("set gone" in (br.table or "") and "10.8.0.2 . 20000" in (br.table or ""), "[4] after a noded restart a forward that ended is still drained (review F47)")
    # a refused load (review F52): what was in force is drained once a load goes in
    mf, bf, _ = fwd_pass([FW[0], FW[2]])
    bf.refuse = True
    fwd_pass(FW[:1], bf, mf)
    bf.refuse = False
    fwd_pass(FW[:1], bf, mf)
    t5 = bf.table or ""
    ok("set gone" in t5 and "10.9.0.2 . 20002" in t5 and "10.8.0.2 . 20000 :" in t5,
       "[4] a refused load forgets nothing: the next load drains what was in force (review F52)")
    mf2, bf2, _ = fwd_pass([FW[0]])
    bf2.refuse = True
    mf2.GEO_DIR = tempfile.mkdtemp(); fwd_pass([FW[0], FW[2]], bf2, mf2)   # refused (a new sig)
    fwd_pass([FW[0], FW[2]], bf2, mf2)                                     # refused again
    bf2.refuse = False
    fwd_pass([FW[2]], bf2, mf2)                                            # 10.8.0.2's forward ended: it must be drained
    ok("10.8.0.2 . 20000" in (bf2.table or "") and "set gone" in (bf2.table or ""),
       "[4] two refused loads in a row still drain what was in force (s12-backlog F3)")
    # in force (review F50): the DNAT chain gone, the reply chain's `ct status dnat` left — rebuilt
    mi, bi, _ = fwd_pass(FW[:2])
    bi.table = re.sub(r"\n  chain pre \{.*?\n  \}", "", bi.table, flags=re.S)
    n0 = len(bi.loads())
    fwd_pass(FW[:2], bi, mi)
    ok("chain pre" in (bi.table or "") and len(bi.loads()) == n0 + 1, "[4] a table whose DNAT chain is gone is rebuilt — the reply chain's `ct status dnat` is not it (review F50)")
    mb, bb, _ = fwd_pass(FW[:1])
    mb._P2PFWD["gone"] = {}; mb._P2PFWD["rows"] = set()
    bb.delfail = 1
    r1 = fwd_pass([], bb, mb)[2]
    r2 = fwd_pass([], bb, mb)[2]
    ok(r1["errors"] and bb.table is None and not r2["errors"] and not os.path.exists(os.path.join(mb.GEO_DIR, ".p2pfwd.sig")),
       "[4] a delete that failed is tried again on the next pass (review F15)")
    mm2, b2, _ = fwd_pass(FW)
    b2.refuse = True
    mm2.GEO_DIR = tempfile.mkdtemp()                           # a new sig: the reload is asked, and refused
    res2 = fwd_pass(FW[:1], b2, mm2)[2]
    ok(b2.table is None and mm2._P2PFWD["report"] == {} and res2["errors"], "[4] a refused load deletes the old table — nothing stale forwarded")
    # [5]
    bs = src[src.index("\ndef build_snapshot("):src.index("\ndef ", src.index("\ndef build_snapshot(") + 10)]
    ok(re.search(r'if _P2PFWD\["report"\]:[^\n]*\n\s+snap\["p2p_fwd"\] = \{i: dict\(v\) for i, v in _P2PFWD\["report"\]\.items\(\)\}', bs),
       "[5] build_snapshot sends p2p_fwd, only while something is reported")
    # [6]
    if subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode != 0:
        print("  SKIPPED [6] real nft / kernel — no `sudo -n` here")
        return
    p2pt, fwdt = m._p2p_nft("direct", [], ["eth0"], [], True, fwdin=True), m._p2pfwd_nft([("10.9.0.2", 20016, "192.0.2.1")], ["eth0"])
    out = _wire(p2pt, fwdt)
    if not out or out.get("LOADED") is None:
        print("  SKIPPED [6] real kernel — the throwaway namespaces could not be set up here (%s)" % out)
        return
    ok(out.get("LOADED") == "yes", "[6] the table loads on the real nft")
    ok((out.get("C_UDP") or "").split()[:1] == ["192.0.2.9"] and out.get("X_UDP") == "192.0.2.1:20016" and out.get("X_UDP2") == "192.0.2.1:20016",
       "[6] an inbound DHT query reaches the device; its answers leave from address:port by the WAN, not the mesh leg (%s %s %s)"
       % (out.get("C_UDP"), out.get("X_UDP"), out.get("X_UDP2")))
    ok(out.get("C_TCP") == "192.0.2.9" and out.get("X_TCP") == "68", "[6] an inbound BitTorrent handshake reaches it and is answered (%s %s)"
       % (out.get("C_TCP"), out.get("X_TCP")))
    ok(out.get("X_OWN") == "192.0.2.1:20016", "[6] the device's own flow from its port leaves from that port (%s)" % out.get("X_OWN"))
    ok(out.get("DROPPED") == "0", "[6] the guard dropped nothing (%s)" % out.get("DROPPED"))
    out = _wire(p2pt, fwdt, m._p2pfwd_nft([], [], [("10.9.0.2", 20016)]))
    ok(out and out.get("C_UDP") == "192.0.2.9 192.0.2.9" and out.get("X_UDP") == "192.0.2.1:20016" and out.get("X_UDP2") == "none"
       and "SWAP" not in out,
       "[6] the forward ended (the table swapped for its drain): the next packet of the open flow still reaches the device, its "
       "answer is dropped — an open connection ends too (review F2) (%s)" % ({k: out.get(k) for k in ("C_UDP", "X_UDP", "X_UDP2", "SWAP")} if out else out))


ROSTER = {"version": 1, "users": {"u1": {"id": "u1", "name": "anna"}}, "peers": {
    "pa": {"id": "pa", "user_id": "u1", "pubkey": key("a"), "psk": key("q"), "targets": [{"node": "n1", "iface": "wg0", "ip": "10.8.0.2/32", "type": "wg"}]},
    "pb": {"id": "pb", "user_id": "u1", "pubkey": key("b"), "psk": key("q"), "p2p_port": 20000,
           "targets": [{"node": "n1", "iface": "wg0", "ip": "10.8.0.3/32", "type": "wg"}]},
    "pc": {"id": "pc", "user_id": "u1", "pubkey": key("c"), "psk": key("q"), "p2p_port": 20000,
           "targets": [{"node": "n1", "iface": "wg1", "ip": "10.9.0.3/32", "type": "wg"}]},
    "pd": {"id": "pd", "user_id": "u1", "pubkey": key("d"), "psk": key("q"), "p2p_port": 5,
           "targets": [{"node": "n2", "iface": "wg0", "ip": "10.7.0.4/32", "type": "wg"}]},
    "pe": {"id": "pe", "user_id": "u1", "pubkey": key("e"), "psk": key("q"),
           "targets": [{"node": "n1", "iface": "wg0", "ip": "10.8.0.5/32", "type": "wg"},
                       {"node": "n1", "iface": "wg1", "ip": "10.9.0.5/32", "type": "wg", "primary": "primary"}]},
    "pf": {"id": "pf", "user_id": "u1", "csqtt_password": "pw", "targets": [{"node": "n1", "iface": "csqtt1", "type": "csqtt", "ip": "10.8.0.50"}]},
    "pz": {"id": "pz", "user_id": "u1", "pubkey": key("z"), "psk": key("q"), "csqtt_password": "pwz",
           "targets": [{"node": "n1", "iface": "csqtt1", "type": "csqtt", "ip": "10.8.0.51"}, {"node": "n2", "iface": "wg0", "ip": "10.7.0.9/32", "type": "wg"}]}}}
WANT = {"pa": 20001, "pb": 20000, "pc": 20002, "pd": 20003, "pe": 20004, "pf": None, "pz": 20005}   # pf: csqtt only — no port (review F38)


def unit_checks(src, ok):
    m = types.ModuleType("swgpanel_fwd"); m.__file__ = PANEL
    exec(compile(src, PANEL, "exec"), m.__dict__)
    W = lambda **kw: dict(kw, targets=[{"node": "n1", "iface": "wg0", "ip": "10.8.0.9", "type": "wg"}])   # a wg device
    r = json.loads(json.dumps(ROSTER))
    ch = m.p2p_ports_fill(r)
    got = {k: v.get("p2p_port") for k, v in r["peers"].items()}
    ok(ch and got == WANT, "[7] next free, sorted peer-id order; the later duplicate and the out-of-pool port reassigned; a csqtt-only "
       "device takes none (review F38) (%s)" % got)
    ok(r.get("p2p_next") == 20006, "[7] the high-water mark moves past what was handed out (%s)" % r.get("p2p_next"))
    ok(not m.p2p_ports_fill(r), "[7] a second fill changes nothing")
    r2 = {"peers": {"a1": W(p2p_port=20000), "zz": W(p2p_port=20000)}}
    m.p2p_ports_fill(r2, first={"zz"})
    ok(r2["peers"]["zz"].get("p2p_port") == 20000 and r2["peers"]["a1"].get("p2p_port") == 20001,
       "[7] `first` (this panel's own peers) keep their port; an arriving one is reassigned (%s)" % r2)
    rf = {"peers": {"a": W(p2p_port=20000.0), "b": W(p2p_port="20001")}, "p2p_next": 20050}
    m.p2p_ports_fill(rf)
    ok([v.get("p2p_port") for v in rf["peers"].values()] == [20000, 20001] and [type(v.get("p2p_port")) for v in rf["peers"].values()] == [int, int],
       "[7] a port stored as a float or text keeps its own value, as an int (review F18, s12-backlog F2) (%s)" % rf)
    up = {"peers": {"h%02d" % i: W(p2p_port=20000 + i) for i in range(11) if i != 3}}
    ok(m.p2p_port_take(up, "new", {"n1"}) == 20011, "[7] a roster from before the mark: the next device gets the port past the highest held, "
       "not a deleted device's gap (s12-backlog F1) (%s)" % up.get("p2p_next"))
    ps = {"peers": {"d": W(p2p_port=20003)}}
    m.peer_set(ps, "d", {"targets": [{"node": "n1", "iface": "csqtt1", "type": "csqtt"}]}, 0)
    m.peer_set(ps, "d", {"targets": [{"node": "n2", "iface": "wg0", "ip": "10.7.0.3", "type": "wg"}]}, 0)
    kh = {"peers": {"k": {"targets": [{"node": "n1", "iface": "csqtt1", "type": "csqtt"}], "p2p_port": 20009}}}
    m.p2p_ports_fill(kh)
    ok(ps["peers"]["d"].get("p2p_port") == 20003 and kh["peers"]["k"].get("p2p_port") == 20009,
       "[7] a port is never taken back: a device left csqtt-only by one save and given a wg target by the next keeps the port its "
       "client listens on, and so does one across the start-up fill (s12-backlog F11) (%s %s)" % (ps["peers"]["d"].get("p2p_port"), kh["peers"]["k"].get("p2p_port")))
    pre = {"peers": {"h%02d" % i: W(p2p_port=20000 + i) for i in range(11)}}
    m.p2p_ports_fill(pre)
    pre["peers"].pop("h10")
    ok(pre.get("p2p_next") == 20011 and m.p2p_port_take(pre, "new", {"n1"}) == 20011,
       "[7] a roster from before the mark gets one at the start-up fill: the deleted highest port is not reused (s12-backlog F10) (%s)" % pre.get("p2p_next"))
    full = {"peers": {"p%05d" % i: W(p2p_port=20000 + i) for i in range(10000)}}
    full["peers"]["zzz"] = W()
    m.p2p_ports_fill(full)
    ok("p2p_port" not in full["peers"]["zzz"] and not m.p2p_ports_fill(full),
       "[7] the pool full: the device gets no port, and the next fill reports no change (no rewrite every start, review F53)")
    # the hand-out: from the high-water mark, wrapping once (review F41)
    hw = {"peers": {"a": W(p2p_port=20000), "b": W(p2p_port=20001)}, "p2p_next": 20002}
    hw["peers"].pop("a")                                      # a deleted device's port …
    x1 = m.p2p_port_take(hw, "c", {"n1"})
    ok(x1 == 20002 and hw["p2p_next"] == 20003, "[7] … is not handed to the next device: it gets the next above the mark (%s %s)" % (x1, hw["p2p_next"]))
    hw["p2p_next"] = 29999
    x2, x3 = m.p2p_port_take(hw, "d", {"n1"}), m.p2p_port_take(hw, "e", {"n1"})
    ok((x2, x3) == (29999, 20000), "[7] at the top of the pool it comes round from the bottom (%s %s)" % (x2, x3))
    # P8 (1.8.12 Scale): a port is unique per node, one port a device, the same on each of its nodes
    W2 = lambda n, **kw: dict(kw, targets=[{"node": n, "iface": "wg0", "ip": "10.8.0.9", "type": "wg"}])
    pn = {"peers": {"p%05d" % i: W(p2p_port=20000 + i) for i in range(10000)}, "p2p_next": 20000}
    pn["peers"]["zz2"] = W2("n2")
    m.p2p_ports_fill(pn)
    ok(pn["peers"]["zz2"].get("p2p_port") == 20000, "[7] P8: the pool full on n1, the fill still gives a device on n2 a port — the "
       "cap is per node (%s)" % pn["peers"]["zz2"].get("p2p_port"))
    pn["p2p_next"] = 20000
    x1, x2 = m.p2p_port_take(pn, "new", {"n2"}), m.p2p_port_take(pn, "new2", {"n1"})
    ok((x1, x2) == (20001, None), "[7] P8: take — n2 has room (past zz2's port), n1 is full (%s %s)" % (x1, x2))
    dj = {"peers": {"a": W2("n1", p2p_port=20000), "b": W2("n2", p2p_port=20000)}, "p2p_next": 20001}
    ok(not m.p2p_ports_fill(dj) and [q["p2p_port"] for q in dj["peers"].values()] == [20000, 20000],
       "[7] P8: the same port on two devices on different nodes is kept by both (%s)" % dj)
    tn = {"peers": {"a": W2("n1", p2p_port=20000), "b": W2("n2", p2p_port=20001)}, "p2p_next": 20000}   # the pool has come round
    x1 = m.p2p_port_take(tn, "c", {"n2"}); tn["p2p_next"] = 20000
    x2 = m.p2p_port_take(tn, "d", {"n1", "n2"})
    ok((x1, x2) == (20000, 20002), "[7] P8: a device on n2 takes n1's port; one on both takes a port free on both (%s %s)" % (x1, x2))
    mv = {"peers": {"h": W2("n2", p2p_port=20000), "d": W2("n1", p2p_port=20000)}, "p2p_next": 20001}
    m.peer_set(mv, "d", {"targets": W2("n1")["targets"] + W2("n2")["targets"]}, 0)
    got = (mv["peers"]["d"].get("p2p_port"), mv["peers"]["h"].get("p2p_port"))
    m.peer_set(mv, "d", {"title": "again"}, 0)
    ok(got == (20001, 20000) and mv["peers"]["d"].get("p2p_port") == 20001,
       "[7] P8: a save that puts a device on a node where another device holds its port gives it a new one, free on both of its "
       "nodes; the holder keeps its own; the next save keeps the new one (%s %s)" % (got, mv["peers"]["d"].get("p2p_port")))
    fz = {"peers": {"q%05d" % i: W2("n2", p2p_port=20000 + i) for i in range(10000)}, "p2p_next": 21001}
    fz["peers"]["d"] = W2("n1", p2p_port=21000)
    m.peer_set(fz, "d", {"targets": W2("n1")["targets"] + W2("n2")["targets"]}, 0)
    ok(fz["peers"]["d"].get("p2p_port") == 21000, "[7] P8: moved onto a full node where its port is held, with no port free on "
       "both, the device keeps its own — still forwarded where it was (scale-k1 F2) (%s)" % fz["peers"]["d"].get("p2p_port"))
    cq = {"peers": {"c": {"targets": [{"node": "A", "iface": "csqtt1", "type": "csqtt"}], "p2p_port": 20000},
                    "m": W2("A", p2p_port=20000)}, "p2p_next": 20001}
    m.peer_set(cq, "c", {"targets": cq["peers"]["c"]["targets"] + W2("A")["targets"]}, 0)
    ok(cq["peers"]["c"].get("p2p_port") == 20001 and cq["peers"]["m"]["p2p_port"] == 20000,
       "[7] P8: a csqtt-only device holding a duplicate on its node, given a wg target there, gets a port of its own "
       "(scale-k1 F4) (%s)" % cq["peers"])
    sl = {"peers": {"p%05d" % i: W(p2p_port=20000 + i) for i in range(10000)}, "p2p_next": 20000}
    for i in range(1000):
        sl["peers"]["x%04d" % i] = W()
    t0 = time.monotonic(); m.p2p_ports_fill(sl); dt = time.monotonic() - t0
    ok(dt < 1.0 and not any("p2p_port" in sl["peers"]["x%04d" % i] for i in range(1000)),
       "[7] P8: 1,000 devices past a full node's pool: the fill walks the pool once, not once each (scale-k1 F1) (%.2f s)" % dt)
    kr = {"peers": {"k": {"targets": [{"node": "n1", "iface": "csqtt1", "type": "csqtt"}], "p2p_port": 20005}}, "p2p_next": 20005}
    x1 = m.p2p_port_take(kr, "new", {"n1"})
    ok(x1 == 20006, "[7] P8: a csqtt-only device keeps reserving its port on its node (%s)" % x1)
    ok(m.p2p_port_wanted({"targets": [{"type": "csqtt", "iface": "csqtt1"}, {"type": "wdtt", "iface": "wdtt0"}]}) is False
       and m.p2p_port_wanted({"targets": [{"type": "csqtt", "iface": "csqtt1"}, {"type": "awg", "iface": "awg0"}]}) is True
       and m.p2p_port_wanted({"targets": []}) is False, "[7] a port is wanted by a device with a wg/awg target only (review F38)")
    # K2 (1.8.12 Scale): ONE holder-wins rule for a kept duplicate (`p2p_yield`) — peer_set, the fill, the wire and swg-sub
    ok(fz["peers"]["d"].get("p2p_yield") == ["n2"], "[7] K2: a device that keeps a port held on a node it is put on yields it "
       "there (scale-k1 F10) (%s)" % fz["peers"]["d"].get("p2p_yield"))
    m.peer_set(fz, "d", {"title": "again"}, 0)
    ok(fz["peers"]["d"].get("p2p_yield") == ["n2"] and fz["peers"]["d"]["p2p_port"] == 21000,
       "[7] K2: an unrelated save keeps the port and the yield (%s)" % fz["peers"]["d"].get("p2p_yield"))
    T = lambda n, ip: {"node": n, "iface": "wg0", "ip": ip, "type": "wg"}
    hr = {"peers": {"ad": {"targets": [T("n1", "10.8.0.6"), T("n2", "10.7.0.2")], "p2p_port": 20005, "p2p_yield": ["n2"]},
                    "zh": {"targets": [T("n2", "10.7.0.9")], "p2p_port": 20005}}}
    f2, f1 = m.p2p_fwd_for_node(None, hr, "n2", ("direct", ())), m.p2p_fwd_for_node(None, hr, "n1", ("direct", ()))
    ok(f2 == [["10.7.0.9", 20005]] and f1 == [["10.8.0.6", 20005]],
       "[7] K2: on n2 the holder is forwarded, not the device that yields it there — though that one's address and id are "
       "lower; on n1, where it holds the port, that device is (%s %s)" % (f2, f1))
    hx = json.loads(json.dumps(hr)); hx["peers"]["zh"]["targets"] = [{"node": "n2", "iface": "csqtt1", "type": "csqtt"}]
    ok(m.p2p_fwd_for_node(None, hx, "n2", ("direct", ())) == [],
       "[7] K2: a csqtt-only holder keeps its port there too — the device that yields it is not forwarded over it (%s)"
       % m.p2p_fwd_for_node(None, hx, "n2", ("direct", ())))
    hg = json.loads(json.dumps(hr)); hg["peers"].pop("zh")
    ok(m.p2p_fwd_for_node(None, hg, "n2", ("direct", ())) == [["10.7.0.2", 20005]],
       "[7] K2: the holder gone, the device that yielded is forwarded there at once — a yield nobody holds against is none")
    fy = json.loads(json.dumps(hr)); fy["p2p_next"] = 20006
    ch = m.p2p_ports_fill(fy)
    ok(not ch and fy == dict(json.loads(json.dumps(hr)), p2p_next=20006),
       "[7] K2: the fill keeps each device's standing — the holder its port, the device that yields it there its port and its "
       "yield, though a port is free on all its nodes now: a port changes only on the save that meets the clash (scale-k1 F11, "
       "scale-k2 F4 F26) (%s)" % fy["peers"])
    cm = {"peers": {"aa": {"targets": [{"node": "A", "iface": "csqtt1", "type": "csqtt"}], "p2p_port": 20000},
                    "mm": W2("A", p2p_port=20000)}, "p2p_next": 20001}
    m.p2p_ports_fill(cm)
    ok(cm["peers"]["mm"]["p2p_port"] == 20000 and cm["peers"]["aa"]["p2p_port"] == 20000 and cm["peers"]["aa"].get("p2p_yield") == ["A"]
       and m.p2p_fwd_for_node(None, cm, "A", ("direct", ())) == [["10.8.0.9", 20000]],
       "[7] K2: a csqtt-only device sharing a port with a forwarded one on its node (a transfer's) — whatever their ids the "
       "forwarded one keeps it, and the csqtt-only one keeps its port and yields it there (%s)" % cm["peers"])
    tf = {"peers": {"q%05d" % i: W2("n2", p2p_port=20000 + i) for i in range(10000)}, "p2p_next": 20000}
    tf["peers"]["arr"] = W2("n2", p2p_port=20003)
    m.p2p_ports_fill(tf, first={k for k in tf["peers"] if k != "arr"})
    ok(tf["peers"]["arr"].get("p2p_port") == 20003 and tf["peers"]["arr"].get("p2p_yield") == ["n2"],
       "[7] K2: a device transferred in onto a held port, none free, keeps its port and yields it there — it no longer loses "
       "it everywhere (scale-k1 F23) (%s)" % {k: v for k, v in tf["peers"]["arr"].items() if k != "targets"})
    st = {"peers": {"h": W2("N", p2p_port=20007), "x": {"targets": [T("N", "10.8.0.6"), T("Z", "10.6.0.6")], "p2p_port": 20007,
                                                         "p2p_yield": ["N"]}}, "p2p_next": 20008}
    m.peer_set(st, "h", {"targets": st["peers"]["h"]["targets"] + [T("M", "10.5.0.5")]}, 0)
    ok(st["peers"]["h"]["p2p_port"] == 20007 and "p2p_yield" not in st["peers"]["h"],
       "[7] K2: the holder put on another node keeps its port — a device yielding to it on a node it was already on is no "
       "clash (%s)" % st["peers"]["h"])
    m.peer_set(st, "x", {"targets": [T("Z", "10.6.0.6")]}, 0)
    ok("p2p_yield" not in st["peers"]["x"] and st["peers"]["x"]["p2p_port"] == 20007,
       "[7] K2: moved off the node where it yielded, a device keeps its port and the yield goes (%s)" % st["peers"]["x"])
    cy = {"peers": {"c": {"targets": [{"node": "A", "iface": "csqtt1", "type": "csqtt"}], "p2p_port": 20000},
                    "y": {"targets": [T("A", "10.8.0.7")], "p2p_port": 20000, "p2p_yield": ["A"]}}, "p2p_next": 20001}
    m.peer_set(cy, "c", {"targets": cy["peers"]["c"]["targets"] + [T("A", "10.8.0.8")]}, 0)
    ok(cy["peers"]["c"]["p2p_port"] == 20000 and "p2p_yield" not in cy["peers"]["c"],
       "[7] K2: a csqtt-only device given its first wg target, on a node where another device yields its port to it, keeps the "
       "port (%s)" % cy["peers"]["c"])
    # scale-k2's fix round. A small pool (the module reads it at each call) stands in for 10,000 ports in use.
    held = lambda r, n, x: sorted(k for k, q in r["peers"].items() if q.get("p2p_port") == x
                                  and n in {t["node"] for t in q["targets"]} and n not in (q.get("p2p_yield") or []))
    pool = m.P2P_PORT_POOL
    try:
        m.P2P_PORT_POOL = (20000, 20003)                       # F4: holding is per node
        pf = {"peers": {"f%d" % i: {"targets": [T("n", "10.8.1.%d" % i), T("m", "10.6.1.%d" % i)], "p2p_port": 20000 + i}
                        for i in range(3)}, "p2p_next": 20000}
        pf["peers"].update(gg={"targets": [T("m", "10.6.0.1")], "p2p_port": 20003},
                           hh={"targets": [T("n", "10.8.0.2"), T("m", "10.6.0.2")], "p2p_port": 20003, "p2p_yield": ["m"]},
                           dd={"targets": [T("n", "10.8.0.3"), T("m", "10.6.0.3")], "p2p_port": 20003, "p2p_yield": ["m", "n"]})
        p0 = json.loads(json.dumps(pf))
        ch, w4 = m.p2p_ports_fill(pf), m.p2p_fwd_for_node(None, pf, "n", ("direct", ()))
        ok(not ch and pf == p0 and ["10.8.0.2", 20003] in w4 and ["10.8.0.3", 20003] not in w4,
           "[7] K2: holding is per node — a device that yields its port on one node and holds it on another keeps it there "
           "through the fill, though a lower id on both yields it to it there; none free (scale-k2 F4) (%s %s)"
           % ({k: pf["peers"][k].get("p2p_yield") for k in ("gg", "hh", "dd")}, w4))
        f3 = {"peers": {"f%d" % i: {"targets": [T("N1", "10.8.1.%d" % i), T("N2", "10.7.1.%d" % i)], "p2p_port": 20000 + i}
                        for i in range(3)}, "p2p_next": 20000}
        f3["peers"].update(A={"targets": [T("N1", "10.8.0.1")], "p2p_port": 20003},
                           B={"targets": [T("N1", "10.8.0.2"), T("N2", "10.7.0.2")], "p2p_port": 20003},
                           C={"targets": [T("N2", "10.7.0.3")], "p2p_port": 20003})
        m.p2p_ports_fill(f3)
        again = json.loads(json.dumps(f3))
        ok(held(f3, "N1", 20003) == ["A"] and held(f3, "N2", 20003) == ["C"] and f3["peers"]["B"].get("p2p_yield") == ["N1", "N2"]
           and not m.p2p_ports_fill(again),
           "[7] K2: none free, a device keeps its port and yields it on every node where another holds it by then — not only "
           "where it clashed first: one holder a node, and a second fill changes nothing (scale-k2 F3) (%s)"
           % {k: (f3["peers"][k]["p2p_port"], f3["peers"][k].get("p2p_yield")) for k in "ABC"})
        m.P2P_PORT_POOL = (20000, 20002)                       # F5: a yield its holder left behind
        f5 = {"peers": {"f%d" % i: {"targets": [T("n1", "10.8.1.%d" % i), T("n3", "10.8.3.%d" % i)], "p2p_port": 20000 + i}
                        for i in range(2)}, "p2p_next": 20000}
        f5["peers"].update(yy={"targets": [T("n1", "10.8.0.9")], "p2p_port": 20002, "p2p_yield": ["n1"]},   # its holder deleted
                           aa={"targets": [T("n3", "10.8.3.9")], "p2p_port": 20002})
        m.peer_set(f5, "aa", {"targets": f5["peers"]["aa"]["targets"] + [T("n1", "10.8.0.8")]}, 0)
        w5 = m.p2p_fwd_for_node(None, f5, "n1", ("direct", ()))
        ok(f5["peers"]["aa"].get("p2p_yield") == ["n1"] and "p2p_yield" not in f5["peers"]["yy"] and ["10.8.0.9", 20002] in w5
           and ["10.8.0.8", 20002] not in w5,
           "[7] K2: put on a node where the only device with its port yields it to one since deleted — none free — a device "
           "yields to that one, which holds it from then on: the forward stays where it was, though the newcomer's id is "
           "lower (scale-k2 F5) (%s %s)" % ({k: f5["peers"][k].get("p2p_yield") for k in ("aa", "yy")}, w5))
        m.P2P_PORT_POOL = (20000, 20009)                       # a duplicate neither yields (a transfer's), a port free
        fd = {"peers": {"A": {"targets": [T("n1", "10.8.0.1")], "p2p_port": 20003},
                        "Q": {"targets": [T("n1", "10.8.0.2"), T("n2", "10.7.0.2")], "p2p_port": 20003, "p2p_yield": ["n2"]},
                        "H": {"targets": [T("n2", "10.7.0.3")], "p2p_port": 20003}}, "p2p_next": 20004}
        m.p2p_ports_fill(fd)
        ok(fd["peers"]["Q"].get("p2p_port") == 20004 and "p2p_yield" not in fd["peers"]["Q"] and fd["peers"]["A"]["p2p_port"]
           == fd["peers"]["H"]["p2p_port"] == 20003,
           "[7] K2: a device that holds a port another holds there too, neither yielding it — a transfer's — gets one free on "
           "all its nodes and leaves its yields (%s)" % fd["peers"]["Q"])
    finally:
        m.P2P_PORT_POOL = pool
    x1 = {"peers": {"a1": {"targets": [T("Y", "10.6.0.2")], "p2p_port": 20005}, "b2": {"targets": [T("X", "10.8.0.2")], "p2p_port": 20005}}}
    ok(m.p2p_fwd_for_node(None, x1, "X", ("direct", ())) == [["10.8.0.2", 20005]],
       "[7] K2: a lower id with the same port on ANOTHER node never takes this node's forward — on a writer's own copy of the "
       "roster too, which a sync that imports reads (scale-k2 F1) (%s)" % m.p2p_fwd_for_node(None, x1, "X", ("direct", ())))
    f8 = {"peers": {"D": {"targets": [T("n1", "10.8.0.4")], "p2p_port": 20007, "p2p_yield": ["n2"]}}, "p2p_next": 20008}
    m.peer_set(f8, "D", {"targets": f8["peers"]["D"]["targets"] + [T("n2", "10.7.0.4")]}, 0)   # (n2's removed by a delete)
    ok("p2p_yield" not in f8["peers"]["D"] and f8["peers"]["D"]["p2p_port"] == 20007,
       "[7] K2: a node a device re-joins is judged afresh, never by a yield an interface's delete left on its record "
       "(scale-k2 F8) (%s)" % f8["peers"]["D"])
    hb = {"peers": {"h": {"targets": [{"node": ["hand", "edit"], "iface": "wg0", "ip": "10.8.0.5"}, T("n1", "10.8.0.6")],
                          "p2p_port": 20000}}, "p2p_next": 20001}
    try:
        bk = m.p2p_book(hb)
        m.peer_set(hb, "new", {"targets": [T("n1", "10.8.0.7")]}, 0, book=bk)
        res = (bk, hb["peers"]["new"].get("p2p_port"))
    except Exception as e:
        res = "raised %s" % type(e).__name__
    ok(res == ({"n1": {20000: 1, 20001: 1}}, 20001),
       "[7] K2: a hand-edited list for a node names no node — an import's port book never fails on it (scale-k2 F2) (%s)" % (res,))
    NN = {"NN": {"id": "NN", "name": "nn"}, "M": {"id": "M", "name": "m"}}
    tr = {"users": {}, "peers": {"dev-h": {"targets": [T("NN", "10.8.0.2")], "p2p_port": 20000},
                                 "dev-a": {"targets": [T("NN", "10.8.0.3"), T("M", "10.6.0.3")], "p2p_port": 20000,
                                           "p2p_yield": ["NN"]},
                                 "dev-m": {"targets": [T("NN", "10.8.0.4"), T("M", "10.6.0.4")], "p2p_port": 20001,
                                           "p2p_yield": ["M"]},
                                 "dev-s": {"targets": [T("NN", "10.8.0.5")], "p2p_port": 20002, "p2p_yield": ["NN"]}}}   # its
    fw = m.p2p_fwd_for_node(None, tr, "NN", ("direct", ()))      # holder deleted: the one forwarded 20002 on NN
    bp = m.transfer_plan({"now": lambda: 0, "sub_dir": os.path.join(tempfile.gettempdir(), "p2p-fwd-no-subs")}, NN, "NN", {}, {},
                         tr)["peers"]                         # (no subscriptions: the file is absent, read as none)
    recv = {"peers": json.loads(json.dumps(bp)), "p2p_next": 20000}
    m.p2p_ports_fill(recv)
    ok("p2p_port" not in bp["dev-a"] and bp["dev-h"]["p2p_port"] == 20000 and bp["dev-m"]["p2p_port"] == 20001
       and not any("p2p_yield" in q for q in bp.values()) and recv["peers"]["dev-h"]["p2p_port"] == 20000
       and recv["peers"]["dev-a"].get("p2p_port") not in (None, 20000),
       "[7] K2: a device that yields its port on the node moved leaves without it, so the far panel's fill leaves the holder "
       "its port and gives this one its own; a yield on a node that stays is no reason (scale-k2 F7) (%s | %s)"
       % ({k: q.get("p2p_port") for k, q in bp.items()}, {k: q.get("p2p_port") for k, q in recv["peers"].items()}))
    ok(["10.8.0.5", 20002] in fw and bp["dev-s"].get("p2p_port") == 20002 and recv["peers"]["dev-s"]["p2p_port"] == 20002,
       "[7] K2: a yield whose holder has gone is a hold — the device forwarded the port on the node moved takes it along, "
       "and the far panel keeps it (scale-k2 F30) (%s %s)" % (fw, bp["dev-s"].get("p2p_port")))

    def imp(book):
        """an import past the pool's wrap: one device moved off n1, then 300 new devices on n1 — with a book or without"""
        r = {"peers": {"q%05d" % i: W2("n%d" % (i % 3), p2p_port=20000 + i) for i in range(10000)}, "p2p_next": 25002}
        r["peers"]["e1"], r["peers"]["e2"] = W2("ne1", p2p_port=20050), W2("ne2", p2p_port=20050)
        bk = m.p2p_book(r) if book else None
        m.peer_set(r, "q05002", {"targets": W2("n0")["targets"]}, 0, book=bk)       # 25002, the next candidate, leaves n1
        t0 = time.monotonic()
        for i in range(300):
            m.peer_set(r, "imp%03d" % i, {"targets": [T("n1", "10.4.%d.%d" % (i // 250, i % 250 + 2))]}, 0, book=bk)
        for e in ("e1", "e2"):                    # one port on two nodes (past the wrap), each put on n1 in turn: the second
            m.peer_set(r, e, {"targets": [T("n" + e, "10.3.0.2"), T("n1", "10.3.1.%d" % int(e[1]))]}, 0, book=bk)   # clashes
        return r, time.monotonic() - t0
    (rb, tb), (rn, _tn) = imp(True), imp(False)
    ok(rb == rn and rb["peers"]["imp000"].get("p2p_port") == 25002 and rb["peers"]["e1"]["p2p_port"] == 20050
       and rb["peers"]["e2"]["p2p_port"] != 20050,
       "[7] K2: an import with a port book leaves the roster an import without one leaves (the first device takes the port "
       "freed on n1; of two devices sharing a port put on n1, the second clashes with the first) (%s %s)"
       % (rb["peers"]["imp000"].get("p2p_port"), [rb["peers"][e]["p2p_port"] for e in ("e1", "e2")]))
    ok(tb < 1.0, "[7] K2: 300 devices imported past the wrap with a book: no pass over 10,000 devices each (%.2f s)" % tb)
    ok('moved.pop("p2p_yield", None)' in src and 'if k not in ("targets", "p2p_port", "p2p_yield", "forwards", "ext")}' in src
       and '**{k: cur_p[k] for k in ("p2p_port", "p2p_yield") if k in cur_p}}' in src
       and src.count("book=_bk)") == 2,
       "[7] K2: p2p_yield is this panel's own — out of the transfer bundle and of its collision test, ours kept on a merge; "
       "both import loops pass their book")


def panel_checks(src, ok):
    tmp = tempfile.mkdtemp(prefix="p2p-fwd-")
    server = os.path.join(tmp, "swg-panel-server")
    open(server, "w", encoding="utf-8").write(src)
    state = os.path.join(tmp, "state"); os.makedirs(state); stats = os.path.join(tmp, "stats"); os.makedirs(stats)
    nodes, users = os.path.join(state, "nodes.json"), os.path.join(state, "users.json")
    json.dump({"n1": {"id": "n1", "name": "node-a", "ifaces": {"wg0": {}, "wg1": {}}},
               "n2": {"id": "n2", "name": "node-b", "ifaces": {"wg0": {}}}}, open(nodes, "w"))
    json.dump(ROSTER, open(users, "w"))
    fleet = os.path.join(tmp, "fleet.json")
    json.dump({"nodes_path": nodes, "roster_path": users, "stats_dir": stats}, open(fleet, "w"))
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

    meta = lambda sub, lp: {"subnet": sub, "listen_port": lp, "public_key": key("Z"), "address": sub.replace("0/24", "1/24")}
    snap1 = {"hostname": "node-a", "generated_at": 0, "noded_version": "t",
             "interfaces": {"wg0": {"peers": [], "meta": meta("10.8.0.0/24", 51820)}, "wg1": {"peers": [], "meta": meta("10.9.0.0/24", 51821)}}}
    snap2 = {"hostname": "node-b", "generated_at": 0, "noded_version": "t", "interfaces": {"wg0": {"peers": [], "meta": meta("10.7.0.0/24", 51820)}}}

    def wire(tok, snap):
        c, r = req("/api/node/sync", {"snapshot": dict(snap, generated_at=int(time.time()))}, tok)
        return (r.get("smart") or {}).get("p2p_fwd", "ABSENT") if c == 200 else "SYNC %s" % c

    ports = lambda: {k: v.get("p2p_port") for k, v in json.load(open(users))["peers"].items()}
    try:
        for _ in range(150):
            try:
                urllib.request.urlopen("http://127.0.0.1:%d/healthz" % port, timeout=2); break
            except Exception:
                if proc.poll() is not None:
                    ok(False, "the panel started (%s)" % open(log.name).read()[-600:]); return
                time.sleep(0.1)
        # [8]
        ok(ports() == WANT, "[8] the start-up backfill gave every device a port, the duplicate and the stray reassigned (%s)" % ports())
        t1 = req("/api/nodes/rotate", {"id": "n1"})[1]["data"]["token"]
        t2 = req("/api/nodes/rotate", {"id": "n2"})[1]["data"]["token"]
        # [9] Block (the default): no key
        ok(wire(t1, snap1) == "ABSENT" and wire(t2, snap2) == "ABSENT", "[9] Block: no p2p_fwd on the wire (byte-identical)")
        c, r = req("/api/peers/create", {"pubkey": key("g"), "user_id": "u1", "title": "g", "targets": [{"node": "n1", "iface": "wg0", "ip": "10.8.0.7"}]})
        pg = ((r.get("data") or {}).get("peer") or r.get("data") or {}).get("id")
        ok(c == 200 and ports().get(pg) == 20006, "[8] a create takes the next free port above the mark (%s %s)" % (c, ports().get(pg)))
        req("/api/peers/update", {"peer_id": "pa", "title": "renamed"})
        req("/api/peers/update-target", {"peer_id": "pa", "node": "n1", "iface": "wg0", "overrides": {"mtu": 1380}})
        ok(ports().get("pa") == 20001, "[8] an update and a target's settings keep it (%s)" % ports().get("pa"))
        c0, _r = req("/api/peers/unassign", {"peer_id": "pb"})
        ok(c0 == 200 and ports().get("pb") == 20000, "[8] an unassign (a PSK rotation) keeps it (%s %s)" % (c0, ports().get("pb")))
        c, r = req("/api/peers/delete", {"peer_id": "pb"})
        req("/api/peers/update", {"peer_id": "pa", "title": "renamed again"})
        ok(ports().get("pa") == 20001, "[8] a save after a lower port came free keeps the device's own (%s)" % ports().get("pa"))
        c2, r2 = req("/api/peers/create", {"pubkey": key("h"), "user_id": "u1", "title": "h", "targets": [{"node": "n2", "iface": "wg0", "ip": "10.7.0.8"}]})
        ph = ((r2.get("data") or {}).get("peer") or r2.get("data") or {}).get("id")
        ok(c == 200 and ports().get(ph) == 20007, "[8] a deleted device's port is not handed to the next device (review F41) (%s %s)" % (c, ports().get(ph)))
        c, r = req("/api/peers/create", {"title": "k", "user_id": "u1", "csqtt_password": "pwk", "targets": [{"node": "n1", "iface": "csqtt1", "type": "csqtt"}]})
        pk = ((r.get("data") or {}).get("peer") or r.get("data") or {}).get("id")
        ok(pk and ports().get(pk) is None, "[8] a csqtt-only device takes no port (review F38) (%s %s %s)" % (c, pk, str(r)[:100]))
        # [9] Direct on n1
        c, r = req("/api/nodes/update", {"id": "n1", "p2p": {"action": "direct"}})
        got = wire(t1, snap1)
        ok(c == 200 and got == [["10.8.0.2", 20001], ["10.8.0.7", 20006], ["10.9.0.3", 20002], ["10.9.0.5", 20004]],
           "[9] Direct: every wg/awg device here, one per device (pe's primary wg1), the keyless one never (%s)" % (got,))
        ok(wire(t2, snap2) == "ABSENT", "[9] …only on the Direct node")
        c, r = req("/api/iface/update", {"node": "n1", "iface": "wg1", "block": ["torrents"]})
        got = wire(t1, snap1)
        ok(c == 200 and got == [["10.8.0.2", 20001], ["10.8.0.5", 20004], ["10.8.0.7", 20006]],
           "[9] wg1 blocks torrents: its devices left out — pe falls back to its wg0 target (%s %s)" % (c, got))
        # [9] per-interface: only wg0's own Direct choice
        req("/api/iface/update", {"node": "n1", "iface": "wg1", "block": []})
        c, r = req("/api/nodes/update", {"id": "n1", "p2p": {"action": "iface"}})
        ok(wire(t1, snap1) == "ABSENT", "[9] per-interface with no Direct record: no key")
        c, r = req("/api/iface/update", {"node": "n1", "iface": "wg0", "p2p": {"action": "direct"}})
        got = wire(t1, snap1)
        ok(c == 200 and got == [["10.8.0.2", 20001], ["10.8.0.5", 20004], ["10.8.0.7", 20006]],
           "[9] per-interface: only the Direct interface's devices (%s %s)" % (c, got))
        # [10] a turn-proxy moved into the pool before the doors refused it stays editable; a new move into it is refused
        TP = {"service": "vk-turn-proxy-WINGS-N-5000", "listen": "0.0.0.0:25000", "connect": "127.0.0.1:51820", "wrap_key": "k" * 64,
              "params": "-wrap-mode on -wrap-key " + "k" * 64}
        req("/api/node/sync", {"snapshot": dict(snap1, generated_at=int(time.time()), turn_proxies=[TP])}, t1)
        c, r = req("/api/turn/manage", {"node": "n1", "service": TP["service"], "listen": TP["listen"], "connect": TP["connect"], "params": TP["params"]})
        ok(c == 200, "[10] a proxy already listening in the pool: an edit that re-sends its listen saves — neither the pool nor a clash "
           "with itself refuses it (pool-doors F1 F6) (%s %s)" % (c, str(r)[:120]))
        c, r = req("/api/turn/manage", {"node": "n1", "service": TP["service"], "listen": "0.0.0.0:25500", "connect": TP["connect"]})
        ok(c == 400 and "20000–29999" in json.dumps(r, ensure_ascii=False), "[10] a proxy moved to a new pool port is refused (%s %s)" % (c, str(r)[:120]))
        # port identity, by request (port-identity review F1 F3 F4 F5): a proxy moved :5100 → :25300 and an interface since on
        # :5100 — moving the proxy back is a clash; a proxy and an interface on RAW-IP 56003 since before stay savable unchanged
        TP2 = dict(TP, service="vk-turn-proxy-WINGS-N-5100", listen="0.0.0.0:25300")
        TP3 = dict(TP, service="vk-turn-proxy-WINGS-N-56003", listen="0.0.0.0:56003")
        sn = dict(snap1, generated_at=int(time.time()), turn_proxies=[TP, TP2, TP3],
                  interfaces=dict(snap1["interfaces"], awg3={"peers": [], "meta": meta("10.33.0.0/24", 5100)}, wg9={"peers": [], "meta": meta("10.39.0.0/24", 56003)}))
        req("/api/node/sync", {"snapshot": sn}, t1)
        c, r = req("/api/turn/manage", {"node": "n1", "service": TP2["service"], "listen": "0.0.0.0:5100", "connect": TP2["connect"]})
        ok(c == 400 and "awg3" in json.dumps(r), "[10] a proxy moved back onto its old port an interface took since is refused (%s %s)" % (c, str(r)[:120]))
        c, r = req("/api/turn/manage", {"node": "n1", "service": TP3["service"], "listen": TP3["listen"], "connect": "127.0.0.1:51821"})
        ok(c == 200, "[10] a proxy already on 56003 saves with its listen re-sent unchanged (%s %s)" % (c, str(r)[:120]))
        c, r = req("/api/iface/update", {"node": "n1", "iface": "wg9", "listen_port": 56003, "dns": "1.1.1.1"})
        ok(c == 200, "[10] an interface reported on 56003 with no port of its own saves with it re-sent (%s %s)" % (c, str(r)[:120]))
        # [10]
        c, r = req("/api/iface/create", {"node": "n1", "iface": "wg5", "subnet": "10.55.0.0/24", "listen_port": 20500})
        ok(c == 400 and "20000–29999" in json.dumps(r, ensure_ascii=False), "[10] a new interface on a pool port is refused (%s %s)" % (c, str(r)[:120]))
        c, r = req("/api/iface/update", {"node": "n1", "iface": "wg0", "listen_port": 21000})
        ok(c == 400, "[10] moving an interface onto a pool port is refused (%s)" % c)
        _n = json.load(open(nodes)); _n["n1"]["ifaces"]["wg7"] = {"listen_port": 25000}; json.dump(_n, open(nodes, "w"))
        c, r = req("/api/iface/create", {"node": "n1", "iface": "wg7", "subnet": "10.77.0.0/24", "listen_port": 25000})
        ok("20000–29999" not in json.dumps(r, ensure_ascii=False), "[10] an interface recreated on its own pool port is not refused (review F5) (%s %s)" % (c, str(r)[:120]))
        _n = json.load(open(nodes)); _n["n1"]["ifaces"]["wg1"]["listen_port"] = 21001; json.dump(_n, open(nodes, "w"))
        req("/api/nodes/update", {"id": "n1", "name": "node-a"})   # (the panel re-reads its store on a save path)
        c, r = req("/api/iface/update", {"node": "n1", "iface": "wg0", "listen_port": 51820})
        ok(c == 200, "[10] a port outside the pool saves (%s %s)" % (c, str(r)[:120]))
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except Exception:
            proc.kill()


def keep_checks(src, ok):
    """[10] the one a record already holds: reserved_conflict with `keep` (the interface-update path passes its own)."""
    m = types.ModuleType("swgpanel_fwd2"); m.__file__ = PANEL
    exec(compile(src, PANEL, "exec"), m.__dict__)
    rc = lambda p, keep=(): m.reserved_conflict({}, {}, {}, port=p, keep=keep)
    ok(rc(20500) and rc("29999") and not rc(19999) and not rc(30000), "[10] the pool is 20000-29999, nothing around it")
    ok(not rc(20500, keep=[20500, None]) and not rc("20500", keep=["20500"]), "[10] the port a record already holds is never refused")
    # every other door that takes a listen port (pool review F6): one helper, the record's own port kept
    pr = m.p2p_pool_refusal
    ok(pr(25000) and pr("25000 ") and not pr(25000, keep=["25000"]) and not pr(19999) and not pr(30000) and not pr("x") and not pr(None),
       "[10] p2p_pool_refusal: a new port in the pool refused; its own, one outside, junk not")
    di = lambda port, kept=None: m._dialin_refusal({"provider": "profile", "profile": {"listen_port": port, "address": "10.66.0.1/30"}},
                                                    {"listen_port": kept, "address": "10.66.0.1/30"} if kept else None, "", {"ports": {}})
    ok("20000–29999" in json.dumps(di(25500), ensure_ascii=False) and not di(25500, kept=25500) and not di(42850),
       "[10] a dial-in exit's typed or pasted port in the pool is refused; a kept exit's own port is not (%s)" % di(25500))
    deps = {"node_snaps": {"n1": {"wdtt": [{"iface": "wdtt1", "listen": "0.0.0.0:25100", "wg_port": 25101}], "csqtt": {"csqtt1": {"listen": "0.0.0.0:25200"}},
                                  "turn_proxies": [{"service": "s1", "listen": 25000}]}, "n2": {"wdtt": 5, "turn_proxies": {"s1": {}}}}}
    try:
        got = (m._running_ports(deps, "n1", "wdtt", "wdtt1"), m._running_ports(deps, "n1", "csqtt", "csqtt1"), m._running_ports(deps, "n1", "csqtt", "csqtt9"),
               m._running_ports(deps, "n2", "wdtt", "wdtt1"), m.turn_listen_now(deps, "n1", "s1"), m.turn_listen_now(deps, "n2", "s1"))
    except Exception as e:
        got = "raised %s" % type(e).__name__
    ok(got == (["25100", "25101"], ["25200"], [], [], "25000", ""), "[10] what the node runs a WDTT / csqtt instance on is read from a list "
       "or a map, and junk reads as nothing, never a 500 (pool-doors F3 F11 F12) (%s)" % (got,))
    src_gen = next((ast.unparse(n) for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and "random.choice(free)" in ast.unparse(n)), "")
    ok("set(range(P2P_PORT_POOL[0], P2P_PORT_POOL[1] + 1))" in src_gen, "[10] a dial-in exit's drawn port never falls in the pool (pool-doors F2)")
    tree = ast.parse(src)
    def calls_in(handler_path):
        for n in ast.walk(tree):
            if isinstance(n, ast.If) and handler_path in ast.unparse(n.test):
                u = ast.unparse(n)                          # asked, with what the node runs the instance on kept
                # the pool check keeps what the node runs the instance on; the conflict check only the record's own (verify F17:
                # a stale or wrong report must never hide a real clash, nor the RAW-IP reservation)
                return (bool(re.search(r"p2p_pool_refusal\([^)]*keep=_own \+ (_ran|_running_ports\()", u))
                        and ("_port_conflict(deps, nodes, nid, _p, own=_own, me=" in u or "_port_conflict(deps, nodes, nid, _dtls, own=_own, me=" in u))
        return None
    doors = {d: calls_in(d) for d in ("'/api/wdtt/set'", "'/api/csqtt/set'")}   # (ast.unparse quotes with ')
    tm = next((ast.unparse(n) for n in ast.walk(tree) if isinstance(n, ast.If) and "path.endswith('/manage')" in ast.unparse(n.test)), "")
    ok(all(doors.values()) and "p2p_pool_refusal(_np, keep=_ownt)" in tm and "me=('turn', svc)" in tm,
       "[10] the WDTT and csqtt saves and a turn-proxy's listen move ask it (%s, manage %s)" % (doors, "_ownt" in tm))


def sub_checks(src, psrc, ok):
    S = types.ModuleType("swgsub_fwd"); S.__file__ = SUB
    exec(compile(src, SUB, "exec"), S.__dict__)
    P = types.ModuleType("swgpanel_fwd3"); P.__file__ = PANEL
    exec(compile(psrc, PANEL, "exec"), P.__dict__)
    peer = {"p2p_port": 20004, "targets": [{"node": "n1", "iface": "wg0", "ip": "10.8.0.5/32"},
                                           {"node": "n1", "iface": "wg1", "ip": "10.9.0.5/32", "primary": "primary"},
                                           {"node": "n2", "iface": "wg0", "ip": "10.7.0.5/32"}]}
    tg = lambda n, i: {"node": n, "iface": i}
    d = {"n1": {"p2p_fwd": {"wg0": {"addr": "45.67.89.10", "taken": []}, "wg1": {"addr": "45.67.89.20", "taken": []}}},
         "n2": {"p2p_fwd": {"wg0": {"addr": "192.0.2.1", "taken": [20004]}}}}
    got = [S._p2p_fwd_of(peer, tg(n, i), d) for n, i in (("n1", "wg0"), ("n1", "wg1"), ("n2", "wg0"))]
    ok(got == [{}, {"p2p_port": 20004, "p2p_addr": "45.67.89.20"}, {}],
       "[11] the port on the device's chosen target (primary wg1), never its other one there, nor where it is taken (%s)" % got)
    d1 = {"n1": {"p2p_fwd": {"wg0": {"addr": "45.67.89.10", "taken": []}}}}
    got = [S._p2p_fwd_of(peer, tg("n1", i), d1) for i in ("wg0", "wg1")]
    ok(got == [{"p2p_port": 20004, "p2p_addr": "45.67.89.10"}, {}], "[11] wg1 not forwarded there: the wg0 target carries it (%s)" % got)
    try:
        junk = S._p2p_fwd_of(peer, tg("n1", "wg1"), {"n1": {"p2p_fwd": {"wg1": {"addr": "45.67.89.20", "taken": 20004}}}})
    except Exception as e:
        junk = "raised %s" % type(e).__name__
    ok(junk == {"p2p_port": 20004, "p2p_addr": "45.67.89.20"}, "[11] a `taken` that is not a list never fails the page (review F19) (%s)" % junk)
    pv = S._p2p_fwd_of(peer, tg("n1", "wg1"), {"n1": {"p2p_fwd": {"wg1": {"addr": "10.0.0.5", "taken": []}}}})
    ok(pv == {"p2p_port": 20004}, "[11] a private address (a node behind 1:1 NAT) is never named; the port still is (review F37) (%s)" % pv)
    ok(S._p2p_fwd_of(peer, tg("n1", "wg1"), {}) == {} and S._p2p_fwd_of({"targets": peer["targets"]}, tg("n1", "wg1"), d) == {},
       "[11] an older node (no report) or a device with no port: nothing")
    # the twin: the panel forwards the same target swg-sub names (node reports the interfaces of its scope)
    r = {"peers": {"p": dict(peer)}}
    for scope, rep in ((("direct", ()), d["n1"]["p2p_fwd"]), (("iface", ("10.8.0.0/24",)), d1["n1"]["p2p_fwd"])):
        w = P.p2p_fwd_for_node(None, r, "n1", scope)
        s_ = [i for i in ("wg0", "wg1") if S._p2p_fwd_of(peer, tg("n1", i), {"n1": {"p2p_fwd": rep}})]
        ip = {"wg0": "10.8.0.5", "wg1": "10.9.0.5"}
        ok(w == [[ip[s_[0]], 20004]] if len(s_) == 1 else False, "[11] the twin: the panel forwards the target the page names (%s | %s)" % (w, s_))
    # K2: the holder rule, twinned — on the node where a device yields its port it shows none while the holder is there
    T = lambda n, ip: {"node": n, "iface": "wg0", "ip": ip, "type": "wg"}
    hr = {"ad": {"targets": [T("n1", "10.8.0.6"), T("n2", "10.7.0.2")], "p2p_port": 20005, "p2p_yield": ["n2"]},
          "zh": {"targets": [T("n2", "10.7.0.9")], "p2p_port": 20005}}
    dd = {n: {"p2p_fwd": {"wg0": {"addr": "45.67.89.%d" % k, "taken": []}}} for k, n in ((1, "n1"), (2, "n2"))}
    got = [S._p2p_fwd_of(hr[pid], {"node": n, "iface": "wg0"}, dd, hr, pid) for pid, n in (("ad", "n2"), ("zh", "n2"), ("ad", "n1"))]
    ok(got == [{}, {"p2p_port": 20005, "p2p_addr": "45.67.89.2"}, {"p2p_port": 20005, "p2p_addr": "45.67.89.1"}],
       "[11] K2: where a device yields its port it shows none, the holder shows it, and on its own node it shows it (%s)" % got)
    hg = {"ad": hr["ad"]}
    ok(S._p2p_fwd_of(hr["ad"], {"node": "n2", "iface": "wg0"}, dd, hg, "ad") == {"p2p_port": 20005, "p2p_addr": "45.67.89.2"},
       "[11] K2: the holder gone, it shows the port there again")
    dup = {"ad": {"targets": [T("n2", "10.7.0.2")], "p2p_port": 20005}, "zh": {"targets": [T("n2", "10.7.0.9")], "p2p_port": 20005}}
    for peers in (hr, hg, dup):
        w = P.p2p_fwd_for_node(None, {"peers": peers}, "n2", ("direct", ()))
        s_ = sorted(pid for pid in peers if S._p2p_fwd_of(peers[pid], {"node": "n2", "iface": "wg0"}, dd, peers, pid))
        ok(len(w) == 1 and [a for a, _p in w] == [{"ad": "10.7.0.2", "zh": "10.7.0.9"}[x] for x in s_],
           "[11] K2 twin: the device the panel forwards the port to on n2 is the one whose page shows it — two that do not "
           "yield it there (a hand edit's) too (scale-k2 F6) (%s | %s)" % (w, s_))


def run_checks(psrc, nsrc, ssrc, which=None):
    """`which`: a plant's program — only the checks that read it run (the panel's twin parity reads swg-sub too), so the
    sweep of every plant fits the runner's time box."""
    fails = []
    class Caught(Exception):
        pass
    def ok(cond, what):
        print(("  PASS " if cond else "  FAIL ") + what)
        if not cond:
            fails.append(what)
            if which:                                         # a plant is caught at its first red check: the rest is not run
                raise Caught()
    try:
        if which in (None, "node"):
            node_checks(nsrc, ok)
        if which in (None, "panel", "sub"):
            unit_checks(psrc, ok)
            keep_checks(psrc, ok)
            sub_checks(ssrc, psrc, ok)
        if which in (None, "panel"):
            panel_checks(psrc, ok)
    except Caught:
        pass
    return fails


def main():
    if "--perturb" in sys.argv:
        missed = []
        only = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")]
        for name, (which, old, new) in PLANTS.items():
            if only and name not in only:
                continue
            src = {"panel": PSRC, "node": NSRC, "sub": SSRC}[which]
            if src.count(old) != 1:
                print("PLANT %-14s anchor missing — fix the plant" % name); missed.append(name); continue
            p = src.replace(old, new)
            f = run_checks(*{"panel": (p, NSRC, SSRC), "node": (PSRC, p, SSRC), "sub": (PSRC, NSRC, p)}[which], which=which)
            print("PLANT %-14s %s" % (name, ("RED  (" + f[0] + ")") if f else "GREEN — NOT CAUGHT"))
            if not f:
                missed.append(name)
        print("perturb:", "all caught" if not missed else "MISSED " + ", ".join(missed))
        return 1 if missed else 0
    f = run_checks(PSRC, NSRC, SSRC)
    print("p2p_fwd_selftest:", "PASS" if not f else "FAIL (%d)" % len(f))
    return 1 if f else 0


if __name__ == "__main__":
    sys.exit(main())
