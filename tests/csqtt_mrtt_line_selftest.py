#!/usr/bin/env python3
"""Self-test: MRTT 1.3+ (1.8.12 item 29, docs/MRTT-13-PLAN.md; pinned to 1.9 since) as a csqtt FORK (ttrroyy's; operator 2026-11-25: "MRTT is a
fork, not a version of csqtt") that the node runs as its fixed line `mrtt`: upstream's Go server, unpatched, its own app.

  [1] the panel: the fork mrtt (kind csqtt, label ttrroyy) runs the line mrtt — no build list of ours since 1.8.12 item 33:
      its version is the panel's (MRTT_BASE, mrtt-2.6, until an Update stores another), 2.5's address pool; the Version
      control offers 2.1 and 2.5 only; the share table vouches for the first rigged version (2.1) and every newer one, the base among them, not our old
      1.9 (upstream's 1.9 bytes were never rigged) nor 1.0-1; its catalog DNS is MRTT's own 8.8.8.8
  [2] the node: it knows the fork and the line, gives it its own binary slot and its own store dir (<cfgdir>/mrtt); the
      report reads 1.3's passwords.json there — a device's raw_ip as the password's address — and says 1.3 stores no DNS,
      not what a 1.0 csqtt.db left in the config dir holds
  [3] the unit and the argv: mrtt's carry its store dir, --instance, --allow-private-raw (1.9 drops a client's packets to
      private addresses without it: the node's firewall owns reach), --dns when one is set, and /run/lock writable, and no
      extra flags (MRTT takes none — the operator, 2026-12-06); 2.1 and 2.5 render byte for byte as 1.8.11 did (an edit
      there restarts every csqtt server at the update), the extra flags included
  [4] a start writes its line's files first: a switch onto mrtt rewrites the 2.5 unit and desired.json (template off) and
      reloads systemd before it starts — also for a server with no user yet, while a desired.json holding passwords the
      panel has not seen stays; a build update lays the line's unit for every server on it it has a record of, and leaves
      desired.json to the pass; a stopped server's unit is rewritten without starting it
  [5] App routing: an mrtt server's desired.json sends the template domains off (server rule and a password's own) —
      1.3 has no list and refuses the whole file — while a 2.5 one keeps them; a rule over 1.3's 31 KiB wire limit is not
      sent to an mrtt server (it would stop every password change)
  [6] the catalog: the MRTT app speaks mrtt only (its stable v* releases); Rawline speaks 2.5 and mrtt (MRTT 2.x from its
      1.2.3 / RawlineMobile 1.2.0, 1.8.13); no other app speaks mrtt
  [7] the link (node): mrtt:// sealed under MRTT's seed, host + peer + password and no VK hashes (1.3's app drops them),
      no VK warning; a 2.5 link stays csqtt://, and the two links' cache keys differ
  [8] the SPA: the template toggle and its summary word are off for an MRTT server, and so are its extra flags (the fold
      and the Client DNS hint that reads them); the MRTT texts ask for no VK or MAX sign-in (the 1.6+ app takes its TURN
      through VK Teams with none) and name Rawline beside it (1.8.13), in English and Russian; the csqtt device card's VK note follows the artifact (none on MRTT)
  [9] shared speed limits: a pool member on an MRTT server stays counted 70 s after it last moved (1.3 saves its store,
      the bytes' source, once a minute); on csqtt 2.5 the 35 s it always had
  [10] the uninstall screen counts an MRTT server's passwords in its own store, a 2.5 server's in csqtt.db, and an MRTT
      server whose store is not written yet by the csqtt.db the directory still holds; a server with none reads "no
      store" and gets no empty csqtt.db

Hermetic (node for [7]). Run: python3 tests/csqtt_mrtt_line_selftest.py   (0 = pass)
     --perturb-noded    the node does not know the line → RED in [2]
     --perturb-nodefork the node does not know the fork mrtt → RED in [2]
     --perturb-storedir mrtt's store is the config dir again → RED in [2] [3]
     --perturb-rawip    the device map reads `ip` only (1.3 writes raw_ip) → RED in [2]
     --perturb-instance no --instance on mrtt → RED in [3]
     --perturb-private  no --allow-private-raw on mrtt → RED in [3]
     --perturb-dns      no --dns on mrtt → RED in [3] [4]
     --perturb-runlock  no /run/lock line → RED in [3]
     --perturb-21unit   --instance added for every line (and $SWG_PARAMS on mrtt) → RED in [3]
     --perturb-mrttparams the docker argv passes extra flags to MRTT → RED in [3]
     --perturb-spaflags the extra-flags fold shows on an MRTT server → RED in [8]
     --perturb-signin   an MRTT text asks for a VK or MAX sign-in again → RED in [8]
     --perturb-lay      a start writes nothing first → RED in [4]
     --perturb-tpl      the template domains go to mrtt too → RED in [4] [5]
     --perturb-forkline the catalog's MRTT fork names no line → RED in [1]
     --perturb-tag      the MRTT app's tags are two-part only again → RED in [6]
     --perturb-seed     an mrtt link sealed under csqtt's seed → RED in [7]
     --perturb-hashm    the MRTT link carries the VK hashes again → RED in [7]
     --perturb-src      the MRTT link's cache key is the bare payload again → RED in [7]
     --perturb-spatpl   the template toggle shows on an MRTT server → RED in [8]
     --perturb-stopped  a reconfigure restarts a stopped server → RED in [4]
     --perturb-laypw    a start writes desired.json only after pw_seen → RED in [4]
     --perturb-upddesired a build update writes desired.json from the last pass's record → RED in [4]
     --perturb-arsize   an oversized rule goes to MRTT → RED in [5]
     --perturb-arsave   the panel saves an MRTT rule over the cap again (1.8.13 card 10) → RED in [5]
     --perturb-hold     an MRTT pool member is held the 35 s of a 30 s store → RED in [9]
     --perturb-uninstmrtt the uninstall screen reads the config dir's store only → RED in [10]
     --perturb-uninstdb the uninstall screen skips csqtt.db whenever the server runs MRTT → RED in [10]
"""
import atexit, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PLANTS = {
    "--perturb-noded": ("swg-noded", 'CSQTT_KNOWN_LINES = ("2.1", "2.5", "mrtt")', 'CSQTT_KNOWN_LINES = ("2.1", "2.5")'),
    "--perturb-nodefork": ("swg-noded", ', "mrtt": "ttrroyy/MRTT"}', '}'),
    "--perturb-storedir": ("swg-noded", 'return cfgdir + "/mrtt" if line == "mrtt" else cfgdir', 'return cfgdir'),
    "--perturb-rawip": ("swg-noded", 'devs[did] = {"ip": d.get("ip") or d.get("raw_ip", ""),', 'devs[did] = {"ip": d.get("ip", ""),'),
    "--perturb-instance": ("swg-noded", 'return ["--instance", iface, "--allow-private-raw"] + (["--dns", dns] if dns else [])', 'return ["--allow-private-raw"] + (["--dns", dns] if dns else [])'),
    "--perturb-private": ("swg-noded", 'return ["--instance", iface, "--allow-private-raw"] + (["--dns", dns] if dns else [])', 'return ["--instance", iface] + (["--dns", dns] if dns else [])'),
    "--perturb-dns": ("swg-noded", 'return ["--instance", iface, "--allow-private-raw"] + (["--dns", dns] if dns else [])', 'return ["--instance", iface, "--allow-private-raw"]'),
    "--perturb-runlock": ("swg-noded", '+ ("ReadWritePaths=-/run/lock\\n" if mrtt else "") +', '+'),
    "--perturb-21unit": ("swg-noded", '+ (" ".join(_csqtt_mrtt_args("${SWG_IFACE}", dns)) + "\\n" if mrtt else "$SWG_PARAMS\\n") +',
                         '+ (" ".join(_csqtt_mrtt_args("${SWG_IFACE}", dns if mrtt else "")) + " $SWG_PARAMS\\n") +'),
    "--perturb-mrttparams": ("swg-noded", 'params = (inst.get("params") or "").strip() if line != "mrtt" else ""', 'params = (inst.get("params") or "").strip()'),
    "--perturb-spaflags": ("js/turn.js", '${onMrtt ? null : html`<div class="field"><label>${T("Extra flags")}',
                           '${false ? null : html`<div class="field"><label>${T("Extra flags")}'),
    "--perturb-signin": ("js/turn.js", 'T("MRTT: needs an MRTT app on every device — the MRTT app',
                         'T("MRTT: needs an MRTT app on every device, signed in to VK or MAX — the MRTT app'),
    "--perturb-lay": ("swg-noded", '    pre = _csqtt_lay(inst)                         # the line it starts on', '    pre = ""                         # the line it starts on'),
    "--perturb-tpl": ("swg-noded", '    tpl = _csqtt_line_of(inst) != "mrtt"\n', '    tpl = True\n'),
    "--perturb-forkline": ("swg-panel-server", '"owner": "ttrroyy/MRTT", "line": "mrtt",', '"owner": "ttrroyy/MRTT",'),
    "--perturb-tag":   ("swg-panel-server", '"autostart": True, "tag_re": r"^v\\d+\\.\\d+(\\.\\d+)?$"}}},', '"autostart": True, "tag_re": r"^v\\d+\\.\\d+$"}}},'),
    "--perturb-seed":  ("turn-artifacts.js", 'var MRTT_LINK_SEED = "mrtt-chiper-key";', 'var MRTT_LINK_SEED = "csqtt-chiper-key";'),
    "--perturb-hashm": ("turn-artifacts.js", 'src: "mrtt:" + pm,\n          buildAsync: function () { return csqttSeal(pm, true); } };',
                        'src: "mrtt:" + pm + "&hashes=" + hs.join("+"),\n          buildAsync: function () { return csqttSeal(pm + "&hashes=" + hs.join("+"), true); } };'),
    "--perturb-src":   ("turn-artifacts.js", 'src: "mrtt:" + pm,', 'src: pm,'),
    "--perturb-spatpl": ("js/turn.js", '      ${tpl && a.domains_mode === "direct" ? html`', '      ${a.domains_mode === "direct" ? html`'),
    "--perturb-stopped": ("swg-noded", '    if inst.get("stopped"):\n        host_sh("systemctl daemon-reload >/dev/null 2>&1")\n        return ""\n', ''),
    "--perturb-laypw": ("swg-noded", '    return have == json.loads(body)["passwords"]', '    return False'),   # _csqtt_desired_ok (card calls): pw_seen alone
    "--perturb-upddesired": ("swg-noded", 'pre = _csqtt_lay(dict(insts[i], iface=i, line=line), desired=False) if i in insts else ""',
                             'pre = _csqtt_lay(dict(insts[i], iface=i, line=line), desired=True) if i in insts else ""'),
    "--perturb-arsize": ("swg-noded", '    if n <= _MRTT_AR_WIRE_MAX:\n        return r\n', '    if True:\n        return r\n'),
    "--perturb-arsave": ("swg-panel-server", 'if inst.get("line") == "mrtt" and ("app_routing" in body or', 'if False and ("app_routing" in body or'),
    "--perturb-hold":  ("swg-noded", '(LIMITS_HOLD_SLOW_S if dev in slow else LIMITS_HOLD_S)', 'LIMITS_HOLD_S'),
    "--perturb-uninstmrtt": ("uninstall.sh", 'j = os.path.join(d, "mrtt", "passwords.json") if m else os.path.join(d, "passwords.json")',
                             'j = os.path.join(d, "passwords.json")'),
    "--perturb-uninstdb": ("uninstall.sh", '    elif os.path.isfile(db):   # MRTT not written yet', '    elif not m and os.path.isfile(db):   # MRTT not written yet'),
}
PERTURB = [a for a in sys.argv[1:] if a in PLANTS]
FAILS = []
def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:300]) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)

def source(rel):
    s = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    for a in PERTURB:
        f, old, new = PLANTS[a]
        if f == rel:
            assert s.count(old) == 1, "plant anchor missing for %s — this run would FALSE-PASS" % a
            s = s.replace(old, new)
    return s

def load(rel, name):
    m = types.ModuleType(name)
    m.__dict__.update({"__name__": name, "__file__": os.path.join(ROOT, rel)})
    exec(compile(source(rel).split("\nif __name__ ==")[0], rel, "exec"), m.__dict__)
    return m

P = load("swg-panel-server", "p")
N = load("swg-noded", "n")
TMP = tempfile.mkdtemp(prefix="mrtt13-")
atexit.register(shutil.rmtree, TMP, True)   # every run and each plant run: no /tmp/mrtt13-* left behind
P.MRTT_VERSION_PATH = os.path.join(TMP, "mrtt-version.json"); P._MRTT_VER.clear()   # never a panel installed on this host

print("[1] the panel")
mf = P.TURN_SERVERS.get("mrtt") or {}
check("MRTT is a csqtt fork of ttrroyy's that runs the line mrtt", mf.get("kind") == "csqtt" and mf.get("label") == "ttrroyy"
      and P._csqtt_fork_line("mrtt") == "mrtt" and P._csqtt_fork_line("csqtt") == "", {k: mf.get(k) for k in ("kind", "label", "line")})
check("…the Version control offers 2.1 and 2.5 only", list(P.CSQTT_LINES)[-1] == "mrtt" and P._csqtt_version_lines() == ["2.1", "2.5"],
      (list(P.CSQTT_LINES), P._csqtt_version_lines()))
check("…no build list of ours (item 33): its version is the panel's, MRTT_BASE mrtt-2.6 until an Update stores another",
      P.CSQTT_LINES["mrtt"] == [] and P._csqtt_tag_for("mrtt-1.9") == ""
      and P._csqtt_current_version("mrtt") == P.MRTT_BASE == "mrtt-2.6", (P.CSQTT_LINES.get("mrtt"), P._csqtt_current_version("mrtt")))
check("its pool is 2.5's", P.turn_cap("csqtt", {"line": "mrtt"}) == P.turn_cap("csqtt", {"line": "2.5"}) == 248)
check("the share table vouches for the first rigged version (2.1) and every newer one, the base among them — not 1.9 (upstream's bytes never rigged), 1.8 or 1.0-1",
      P.KEYLESS_SHARE_BUILDS["mrtt"]["raw"] == (P.MRTT_REACH_FROM,) and P.keyless_share_capable("mrtt", "raw", P.MRTT_BASE) and P.keyless_share_capable("mrtt", "raw", "mrtt-2.1")
      and P.keyless_share_capable("mrtt", "raw", "mrtt-2.2") and P.keyless_share_capable("mrtt", "raw", "mrtt-3.0")
      and not P.keyless_share_capable("mrtt", "raw", "mrtt-1.9") and not P.keyless_share_capable("mrtt", "raw", "mrtt-1.8")
      and not P.keyless_share_capable("mrtt", "raw", "mrtt-1.0-1"), P.KEYLESS_SHARE_BUILDS.get("mrtt"))
check("its catalog DNS is what MRTT hands out with none set (8.8.8.8)", mf.get("client_dns") == "8.8.8.8", mf.get("client_dns"))

print("\n[2] the node")
check("it knows the fork mrtt and advertises its line", "mrtt" in N.CSQTT_FORK_OWNER and not N._csqtt_fork_unknown({"fork": "mrtt"})
      and "mrtt" in N.CSQTT_KNOWN_LINES, (sorted(N.CSQTT_FORK_OWNER), N.CSQTT_KNOWN_LINES))
N.CSQTT_ROOT = os.path.join(TMP, "csqtt"); N.CSQTT_BIN_DIR = N.CSQTT_ROOT + "/.bin"; N._turn_arch = lambda: "amd64"
slots = {l: N._csqtt_bin_shared(l) for l in ("2.1", "2.5", "mrtt")}
check("…its own binary slot", len(set(slots.values())) == 3 and slots["mrtt"].endswith("/mrtt/csqtt-server"), slots)
cfg = N._csqtt_dir("m13")
check("…and its own store dir, <cfgdir>/mrtt (2.1 and 2.5 keep the config dir)",
      N._csqtt_store_dir(cfg, "mrtt") == cfg + "/mrtt" and N._csqtt_store_dir(cfg, "2.5") == cfg == N._csqtt_store_dir(cfg, "2.1"))
os.makedirs(cfg + "/mrtt", exist_ok=True)
json.dump({"passwords": {"pwA": {"device_id": "devA", "device_ids": ["devA"], "max_devices": 0, "expires_at": 0, "up_bytes": 11,
                                 "down_bytes": 22, "label": "alice"}},
           "devices": {"devA": {"device_id": "devA", "down_bytes": 22, "up_bytes": 11, "raw_ip": "10.66.78.2", "raw_owner_id": "x"}}},
          open(cfg + "/mrtt/passwords.json", "w"))   # 1.3's shape (server/database_bot.go Database), as the rig's store held it
c = sqlite3.connect(cfg + "/csqtt.db"); c.execute("CREATE TABLE meta (key TEXT, value TEXT)")
c.execute("INSERT INTO meta VALUES ('dns', '77.88.8.8')"); c.commit(); c.close()   # what an MRTT 1.0 store left behind
os.makedirs(os.path.dirname(slots["mrtt"]), exist_ok=True); open(slots["mrtt"], "w").close()
os.symlink(slots["mrtt"], cfg + "/server")
N._csqtt_load = lambda: {"m13": {"iface": "m13", "line": "mrtt", "fork": "mrtt", "listen": "0.0.0.0:56005", "tun_addr": "10.66.78.1/24"}}
N._unit_active = lambda svc: "active"; N.NODE_KIND = "baremetal"; N._wdtt_iface_traffic = lambda i: (0, 0, 0, 0)
try:
    rep = N.csqtt_snapshot()[0]
except Exception as e:
    rep = {"error": repr(e)}
pw = (rep.get("passwords") or {}).get("pwA") or {}
check("the report reads 1.3's store from <cfgdir>/mrtt: the password, its device, its traffic, and the device's raw_ip as its address",
      rep.get("line") == "mrtt" and pw.get("device_id") == "devA" and pw.get("ip") == "10.66.78.2" and pw.get("up_bytes") == 11
      and pw.get("down_bytes") == 22, rep)
check("…and says 1.3 stores no DNS — not the 77.88.8.8 a 1.0 csqtt.db left in the config dir (the panel captures dns_orig from it)",
      "dns_server" in rep and rep.get("dns_server") is None, rep.get("dns_server", "<absent>"))

print("\n[3] the unit and the argv")
N._fork_unit_path_env = lambda: ""
GOLD = ("[Unit]\nDescription=swg-csqtt (amurcanov/csqtt) — csqtt3\nAfter=network-online.target\nWants=network-online.target\n\n"
        "[Service]\nType=simple\nEnvironmentFile=-/opt/swg-csqtt/csqtt3/csqtt.env\n"
        "ExecStartPre=-/bin/sh -c 'ip link delete dev \"$SWG_IFACE\" 2>/dev/null || true'\n"
        "ExecStart=/opt/swg-csqtt/csqtt3/server --listen ${SWG_LISTEN} --config-dir ${SWG_CFGDIR} --password ${SWG_PASSWORD} --no-web"
        " --iface ${SWG_IFACE} --tun-addr ${SWG_TUNADDR} --desired ${SWG_DESIRED} --no-nat --max-passwords ${SWG_MAXPW} $SWG_PARAMS\n"
        "Restart=on-failure\nRestartSec=3\nRestartSteps=8\nRestartMaxDelaySec=300\nNoNewPrivileges=yes\nAmbientCapabilities=CAP_NET_ADMIN\n"
        "CapabilityBoundingSet=CAP_NET_ADMIN\nDeviceAllow=/dev/net/tun rw\nProtectHome=yes\nProtectSystem=strict\n"
        "ReadWritePaths=/opt/swg-csqtt/csqtt3\nProtectControlGroups=yes\nProtectKernelModules=yes\nRestrictSUIDSGID=yes\nLockPersonality=yes\n"
        "SystemCallFilter=@system-service @aio\nSystemCallErrorNumber=EPERM\n\n[Install]\nWantedBy=multi-user.target\n")   # 1.8.11 (7fbf2cfc)
def u(line, dns=""):   # a render that raises (a node that does not know the fork) is a failed check, never a crash
    try:
        return N._csqtt_unit_text("csqtt3", "/opt/swg-csqtt/csqtt3/server", "/opt/swg-csqtt/csqtt3", line, dns)
    except Exception as e:
        return "render failed: %r" % e
check("2.1 and 2.5 render byte for byte as 1.8.11 did, a Client DNS or not (it rides csqtt.env for them)",
      u("2.1") == GOLD and u("2.5") == GOLD and u("2.5", "1.1.1.1") == GOLD and u("2.1", "1.1.1.1") == GOLD)
um, umd = u("mrtt"), u("mrtt", "77.88.8.8,77.88.8.1")
ex = (re.search(r"^ExecStart=(.*)$", umd, re.M) or re.search("", "")).group(0)
check("mrtt's: its store dir, --instance, --allow-private-raw, the Client DNS as --dns (MRTT reads no CSQTT_DNS), no extra flags, /run/lock writable",
      "--config-dir /opt/swg-csqtt/csqtt3/mrtt " in ex and ex.endswith("--instance ${SWG_IFACE} --allow-private-raw --dns 77.88.8.8,77.88.8.1")
      and "$SWG_PARAMS" not in umd
      and "\nReadWritePaths=/opt/swg-csqtt/csqtt3\nReadWritePaths=-/run/lock\n" in umd and "Description=swg-csqtt (ttrroyy/MRTT)" in umd, ex)
check("…no --dns when none is set (MRTT's own 8.8.8.8, the catalog's default)", "--dns" not in um and "--instance ${SWG_IFACE} --allow-private-raw\n" in um)
check("…and otherwise the 2.x unit, line for line", [l for l in um.splitlines() if not l.startswith(("ExecStart=", "Description=", "ReadWritePaths=-/run/lock"))]
      == [l for l in u("2.5").splitlines() if not l.startswith(("ExecStart=", "Description="))])
ia = {"iface": "m13", "listen": "0.0.0.0:56005", "tun_addr": "10.66.78.1/24", "password": "OWN", "dns": "1.1.1.1", "params": "--samples 50"}
am, a25 = N._csqtt_argv(dict(ia, line="mrtt"), "/b"), N._csqtt_argv(dict(ia, line="2.5"), "/b")
check("the docker argv: the same store dir, --instance, --allow-private-raw and --dns for mrtt and no extra flags; 2.5's unchanged, its flags last",
      am[am.index("--config-dir") + 1] == cfg + "/mrtt" and am[-5:] == ["--instance", "m13", "--allow-private-raw", "--dns", "1.1.1.1"] and "--samples" not in am
      and a25[a25.index("--config-dir") + 1] == cfg and "--instance" not in a25 and "--allow-private-raw" not in a25 and "--dns" not in a25 and a25[-2:] == ["--samples", "50"], (am, a25))

print("\n[4] a start writes its line's files first")
try:
    UNITS = os.path.join(TMP, "units"); os.makedirs(UNITS); N.turn_unit_dir = lambda: UNITS
    SH = []
    class R: returncode, stdout, stderr = 0, "", ""
    N.host_sh = lambda cmd, **k: (SH.append(cmd) if "swg-csqtt-" in cmd else None) or R()   # the server's own commands
    AR = {"apps_mode": "all", "packages": [], "domains_mode": "direct", "domains": ["a.ru"], "ips_mode": "direct", "ips": [], "template_domains": True}
    rec = {"iface": "m13", "line": "2.5", "fork": "csqtt", "listen": "0.0.0.0:56005", "tun_addr": "10.66.78.1/24", "dns": "1.1.1.1",
           "pw_seen": True, "passwords": {"pwA": {"name": "alice"}}, "app_routing": AR}
    open(N._csqtt_unit_path("m13"), "w").write(N._csqtt_unit_of(rec))                       # the 2.5 server it was
    open(cfg + "/desired.json", "w").write(N._csqtt_desired_body(rec) + "\n")
    N._csqtt_start_one(dict(rec, line="mrtt", fork="mrtt"))                                  # a switch onto MRTT starts it
    have = open(N._csqtt_unit_path("m13")).read(); body = json.loads(open(cfg + "/desired.json").read())
    check("a switch onto mrtt rewrites the 2.5 unit to mrtt's (its --dns too) and reloads systemd before it starts the server",
          have == N._csqtt_unit_of(dict(rec, line="mrtt")) and "--dns 1.1.1.1" in have and len(SH) == 1
          and SH[0].startswith("systemctl daemon-reload; systemctl enable --now swg-csqtt-m13"), SH)
    check("…and its desired.json first, the template domains off (1.3 would refuse the 2.5 one whole and the switch revert)",
          body.get("app_routing", {}).get("template_domains") is False and body["passwords"][0]["password"] == "pwA", body)
    SH.clear(); N._csqtt_start_one(dict(rec, line="mrtt", fork="mrtt"))
    check("a start whose files already match writes nothing and reloads nothing", len(SH) == 1 and "daemon-reload" not in SH[0], SH)
    r0 = dict(rec, pw_seen=False, passwords={})
    open(cfg + "/desired.json", "w").write(N._csqtt_desired_body(r0) + "\n")         # what install / reconfigure wrote: no user, template on
    N._csqtt_start_one(dict(r0, line="mrtt", fork="mrtt"))
    b0 = json.loads(open(cfg + "/desired.json").read())
    check("a server with no user yet: a switch onto mrtt still rewrites its desired.json, the template domains off, no password added",
          b0.get("app_routing", {}).get("template_domains") is False and b0["passwords"] == [], b0)
    theirs = json.dumps({"passwords": [{"password": "theirs", "expires_at": 0, "vk_hash": "", "name": "", "is_deactivated": False}],
                         "app_routing": AR})
    open(cfg + "/desired.json", "w").write(theirs + "\n")
    N._csqtt_start_one(dict(r0, line="mrtt", fork="mrtt"))
    check("…while one holding passwords the panel has not seen (pw_seen unset) is left as it is", open(cfg + "/desired.json").read() == theirs + "\n")
    N._csqtt_fetch_bin = lambda inst, dest, line="2.1": (os.makedirs(os.path.dirname(dest), exist_ok=True), open(dest, "w").close(), "")[2]
    N._csqtt_verify = lambda iface: ""
    open(N._csqtt_unit_path("m13"), "w").write(N._csqtt_unit_of(rec))                       # MRTT 1.0's unit was 2.x's
    N._csqtt_load = lambda: {"m13": dict(rec, line="mrtt", fork="mrtt")}
    open(cfg + "/desired.json", "w").write("THIS PASS\n")
    SH.clear(); e = N._csqtt_update_binary(dict(rec, line="mrtt"), "mrtt-1.3", ["m13", "m99"], "mrtt")
    check("…a build update leaves desired.json to the pass (its records are the last pass's: they could undo this pass's change)",
          open(cfg + "/desired.json").read() == "THIS PASS\n")
    check("a build update (1.0-1 → 1.3) restarts each server on its line under the line's unit, written first; one with no record as before",
          e == "" and open(N._csqtt_unit_path("m13")).read() == N._csqtt_unit_of(dict(rec, line="mrtt"))
          and [next((k for k, c in enumerate(SH) if c.startswith("systemctl stop swg-csqtt-" + i)), 99)
               < next(k for k, c in enumerate(SH) if "systemctl start swg-csqtt-" + i in c) for i in ("m13", "m99")] == [True, True]   # stopped first
          and any(c.startswith("systemctl daemon-reload; systemctl start swg-csqtt-m13") for c in SH)
          and any(c.startswith("systemctl start swg-csqtt-m99") for c in SH), (e, SH))
    rs = dict(rec, line="mrtt", fork="mrtt", stopped=True)
    open(N._csqtt_unit_path("m13"), "w").write(N._csqtt_unit_of(dict(rs, line="2.5")))   # a stopped server switched: its unit still 2.5's
    SH.clear(); e1 = N._csqtt_reconfigure(rs)
    check("a stopped server's unit is rewritten for its line, but nothing starts it (a fork switch of a stopped server re-renders its unit)",
          e1 == "" and open(N._csqtt_unit_path("m13")).read() == N._csqtt_unit_of(rs) and not SH, (e1, SH))
except Exception as e:
    check("[4] ran", False, repr(e))

print("\n[5] App routing")
OWN = dict(AR, apps_mode="only", packages=["org.example"])
r2 = dict(rec, ar_bodies=[OWN], passwords={"pwA": {"name": "alice", "ar": 0}, "pwB": {"name": "bob"}})
bm, b25 = json.loads(N._csqtt_desired_body(dict(r2, line="mrtt"))), json.loads(N._csqtt_desired_body(dict(r2, line="2.5")))
check("an mrtt server's desired.json sends the template domains off, in the server rule and in a password's own",
      bm["app_routing"]["template_domains"] is False and bm["passwords"][0]["app_routing"]["template_domains"] is False
      and bm["app_routing"]["domains"] == ["a.ru"] and bm["passwords"][0]["app_routing"]["packages"] == ["org.example"], bm)
check("…while a 2.5 server's keeps them", b25["app_routing"]["template_domains"] is True and b25["passwords"][0]["app_routing"]["template_domains"] is True, b25)
BIG = dict(AR, template_domains=False, domains=["d%03d.long-example-domain-name.org" % i for i in range(500)],
           ips=["10.%d.%d.0-10.%d.%d.255" % (i // 250, i % 250, i // 250, i % 250) for i in range(500)])   # within the panel's 500 a list
bb, b25b = (json.loads(N._csqtt_desired_body(dict(rec, line=l, app_routing=BIG))) for l in ("mrtt", "2.5"))
check("a rule over MRTT 1.3's 31 KiB wire limit is not sent to an mrtt server — its passwords still are; a 2.5 server gets it",
      "app_routing" not in bb and bb["passwords"][0]["password"] == "pwA" and b25b.get("app_routing", {}).get("domains") == BIG["domains"],
      (sorted(bb), sorted(b25b)))
# The panel half (1.8.13 card 10): the save refuses such a rule with its size instead, counted as the node counts it.
try:
    check("the panel's cap is the node's", P._MRTT_AR_WIRE_MAX == N._MRTT_AR_WIRE_MAX, (P._MRTT_AR_WIRE_MAX, N._MRTT_AR_WIRE_MAX))
    def edge(over, tapps=False):
        """A rule (stored shape) whose wire length is the largest the cap takes (over=False) or the next one up (True)."""
        base = dict(AR, template_domains=False, domains=[], apps_mode="except" if tapps else "all", packages=[])
        if tapps:
            base["template_apps"] = True
        ds = []
        while P._mrtt_ar_wire_len(dict(base, domains=ds + ["x" * 63 + ".example.org"])) <= P._MRTT_AR_WIRE_MAX:
            ds.append("d%04d.a-rather-long-example-domain-name-for-tests.org" % len(ds))   # < 500 a list, the panel's own limit
        for n in range(1, 64):                               # the last name's first label: one byte of JSON at a time
            w = P._mrtt_ar_wire_len(dict(base, domains=ds + ["x" * n + ".example.org"]))
            if w > P._MRTT_AR_WIRE_MAX:
                return dict(base, domains=ds + ["x" * (n if over else n - 1) + ".example.org"])
        raise AssertionError("no edge")
    AT, OVER = edge(False), edge(True)
    wa, wo = P._mrtt_ar_wire_len(AT), P._mrtt_ar_wire_len(OVER)
    check("…and its count is the node's, at the edge: the largest rule the cap takes is sent, the next one up is dropped",
          wa <= P._MRTT_AR_WIRE_MAX < wo and N._mrtt_ar_fits("m", N._csqtt_app_routing(P._ar_for_node(AT), False))
          and N._mrtt_ar_fits("m", N._csqtt_app_routing(P._ar_for_node(OVER), False)) is None, (wa, wo))
    RUFIT = dict(AT, apps_mode="except", template_apps=True, domains=AT["domains"][:-40])   # 40 names give room for the 61 apps
    RUOVER = dict(AT, apps_mode="except", template_apps=True)                               # the cap's rule + the 61 apps
    check("…the Russian apps switch counted as the node gets it (the 61 apps in its packages)",
          P._mrtt_ar_wire_len(RUOVER) > P._mrtt_ar_wire_len(AT) + 1500
          and P._mrtt_ar_wire_len(RUFIT) <= P._MRTT_AR_WIRE_MAX < P._mrtt_ar_wire_len(RUOVER)
          and N._mrtt_ar_fits("m", N._csqtt_app_routing(P._ar_for_node(RUFIT), False))
          and N._mrtt_ar_fits("m", N._csqtt_app_routing(P._ar_for_node(RUOVER), False)) is None,
          (P._mrtt_ar_wire_len(RUFIT), P._mrtt_ar_wire_len(RUOVER)))
    ST = tempfile.mkdtemp(dir=TMP)
    np_, rp_ = os.path.join(ST, "nodes.json"), os.path.join(ST, "users.json")
    REC = {"listen": "0.0.0.0:46000", "tun_addr": "10.66.80.1/24", "max_passwords": 500}
    json.dump({"n1": {"name": "n1", "csqtt": {
        "m1": dict(REC, line="mrtt", fork="mrtt"),
        "m2": dict(REC, listen="0.0.0.0:46002", tun_addr="10.66.82.1/24", line="mrtt", fork="mrtt", app_routing=OVER),   # stored before the check
        "c25": dict(REC, listen="0.0.0.0:46001", tun_addr="10.66.81.1/24", line="2.5")}}}, open(np_, "w"))
    json.dump({"users": {"u1": {"name": "alice"}}, "groups": {}, "peers": {}}, open(rp_, "w"))
    D = {"fleet": {}, "nodes_path": np_, "roster_path": rp_, "node_snaps": {"n1": {"csqtt_lines": ["2.1", "2.5", "mrtt"]}},
         "node_seen": {}, "panel_settings": {}, "stats_dir": ST}
    P.Handler.deps = D
    SET = lambda iface, **b: P.api("POST", "/api/csqtt/set", {}, dict({"node": "n1", "iface": iface}, **b), D)
    def stored(iface):
        return json.load(open(np_))["n1"]["csqtt"][iface]
    c1, _ = SET("m1", app_routing=AT)
    c2, r2_ = SET("m1", app_routing=OVER)
    check("an MRTT server's rule at the cap is saved; one byte of JSON more is refused, saying its size and MRTT's limit",
          c1 == 200 and c2 == 400 and r2_.get("error_vars") == {"v1": str(wo), "v2": str(P._MRTT_AR_WIRE_MAX)}
          and stored("m1").get("app_routing", {}).get("domains") == AT["domains"], (c1, c2, r2_))
    c3, r3 = SET("m1", app_routing=RUOVER)
    c3b, _ = SET("m1", app_routing=RUFIT)
    check("…the Russian apps switch that takes it over the cap is refused; with room for them it is saved",
          c3 == 400 and "bytes as MRTT receives it" in r3.get("error", "") and c3b == 200 and stored("m1").get("template_apps") is None
          and stored("m1")["app_routing"].get("template_apps") is True, (c3, r3, c3b))
    c4, r4 = SET("m1", app_routing_except=[{"who": {"users": ["u1"]}, "app_routing": OVER}])
    check("…and an exception's rule over it, named by its number", c4 == 400 and r4.get("error_key") == "Exception {v1}: {v2}"
          and r4["error_vars"]["v1"] == "1" and r4["error_vars"]["v2"].get("error_vars", {}).get("v1") == str(wo), (c4, r4))
    c5, _ = SET("c25", app_routing=OVER)
    c6, r6 = SET("c25", fork="mrtt")
    check("a 2.5 server keeps the same rule (no cap there); moving it to MRTT with it is refused",
          c5 == 200 and c6 == 400 and "bytes as MRTT receives it" in r6.get("error", "") and stored("c25").get("line") == "2.5", (c5, c6, r6))
    c7, _ = SET("m2", stopped=True)
    c8, _ = SET("m2", restart=1)
    check("Stop and Restart of an MRTT server whose rule was stored over the cap before this check still pass",
          c7 == 200 and c8 == 200 and stored("m2").get("stopped") is True, (c7, c8))
except Exception as e:
    check("[5] the panel half ran", False, repr(e))

print("\n[6] the catalog")
TC = P.TURN_CLIENTS
m = TC.get("mrttapp") or {}
check("the MRTT app speaks mrtt only, one-tap on Android", m.get("csqtt_lines") == ["mrtt"] and m["platforms"]["android"].get("autostart") is True, m)
tre = m["platforms"]["android"].get("tag_re", "")
check("…its stable releases, a fix release too, not -legacy or a beta",
      [t for t in ("v1.3", "v1.1", "v1.3.1", "v1.3-beta1", "v2.5.0-legacy", "v2.1.9-legacy") if re.search(tre, t)] == ["v1.3", "v1.1", "v1.3.1"], tre)
check("Rawline speaks 2.5 and mrtt (MRTT 2.x from Rawline 1.2.3 / RawlineMobile 1.2.0)", TC["rawline"].get("csqtt_lines") == ["2.5", "mrtt"])
speakers = sorted(cid for cid, c in TC.items() if "mrtt" in (c.get("csqtt_lines") or []))
check("no other app speaks mrtt", speakers == ["mrttapp", "rawline"], speakers)
cm, cc = P._turn_compat("mrtt"), P._turn_compat("csqtt")
check("the fork mrtt offers the MRTT app (native) and Rawline (friendly), with no client settings; csqtt's offers no MRTT app",
      cm == {"mrttapp": "native", "rawline": "friendly"} and P._client_schema_for("mrtt", "mrttapp") == [] and P._client_schema_for("mrtt", "rawline") == []
      and "mrttapp" not in cc and mf.get("clients") == ["mrttapp"], (cm, sorted(cc)))

print("\n[7] the link")
JS = r"""
global.window = global; require(process.argv[1]); const T = global.SWGTurn;
const c = { host: "203.0.113.7", port: 56005, password: "pw6", vk_links: ["https://vk.ru/call/join/h1"] };
const open = async (link, seed, pre) => { try {
  const b = Buffer.from(link.slice(pre.length).replace(/-/g, "+").replace(/_/g, "/"), "base64");
  const k = await crypto.subtle.importKey("raw", await crypto.subtle.digest("SHA-256", new TextEncoder().encode(seed)), {name: "AES-GCM"}, false, ["decrypt"]);
  return new TextDecoder().decode(await crypto.subtle.decrypt({name: "AES-GCM", iv: b.subarray(0, 12)}, k, b.subarray(12)));
} catch (e) { return ""; } };
(async () => {
  const a = T.csqttArtifact(c, "mrttapp", "mrtt"), m = await a.buildAsync(), v25 = await T.csqttArtifact(c, "csqtt", "2.5").buildAsync();
  console.log(JSON.stringify({ m, v25, mOpen: await open(m, "mrtt-chiper-key", "mrtt://"), mByCsqtt: await open(m, "csqtt-chiper-key", "mrtt://"),
    v25Open: await open(v25, "csqtt-chiper-key", "csqtt://"), app: a.app, hint: a.hint, vkM: a.vkMissing,
    srcM: a.src, src25: T.csqttArtifact(c, "csqtt", "2.5").src }));
})();
"""
ta = os.path.join(TMP, "turn-artifacts.js")
open(ta, "w", encoding="utf-8").write(source("turn-artifacts.js"))
pr = subprocess.run(["node", "-e", JS, ta], capture_output=True, text=True, timeout=60)
try:
    o = json.loads(pr.stdout.strip().splitlines()[-1])
except Exception:
    o = {}
check("node sealed the links", bool(o), pr.stderr[-300:])
if o:
    check("an mrtt server's link is mrtt://, and MRTT's own decoder opens it to host, peer and password — no VK hashes (1.3 drops them)",
          o["m"].startswith("mrtt://") and o["mOpen"] == "connect?v=2&host=203.0.113.7&peer=56005&password=pw6", (o["m"][:20], o["mOpen"]))
    check("…csqtt's decoder does not (another seed)", o["mByCsqtt"] == "", o["mByCsqtt"])
    check("…named for MRTT, no VK warning, its hint the link or the QR and no sign-in (the 1.6+ app: VK Teams, none)", o["app"] == "MRTT" and o["vkM"] is False
          and o["hint"] == "Open the mrtt:// link in the MRTT app, or scan the QR.", (o["app"], o["vkM"], o["hint"]))
    check("a 2.5 server's link stays csqtt:// under csqtt's seed", o["v25"].startswith("csqtt://") and o["v25Open"] == o["mOpen"], o["v25Open"])
    check("…and the two links' cache keys differ, so a sheet open across a 2.5 ⇄ MRTT switch seals again",
          o["srcM"] != o["src25"] and o["srcM"] == "mrtt:" + o["src25"], (o["srcM"][:20], o["src25"][:20]))

print("\n[8] the SPA")
tj, ru, pu = source("js/turn.js"), source("js/lang/ru.js"), source("js/peer-ui.js")
fields = tj[tj.index("function AppRoutingFields("):tj.index("// App routing EXCEPTIONS")]
check("the template toggle renders only with `tpl`, and the summary counts the built-in list only with it",
      '${tpl && a.domains_mode === "direct" ? html`' in fields and 'if (tpl && a.domains_mode === "direct" && a.template_domains) on.push(T("built-in list"));' in tj)
check("…the server's window gives `tpl` from the line it will run (MRTT: off), to its fields, menu line and exceptions",
      "const want = lineDirty ? line : cfg.line;" in tj and 'const onMrtt = want === "mrtt", is25 = csqttArLine(want), arTpl = !onMrtt;' in tj and '<${AppRoutingFields} value=${ar} onChange=${setAr} tpl=${arTpl} why=${arWhy(node, iface, arTpl)}/>' in tj
      and '<${ArExceptions} node=${node} iface=${iface} value=${ax} onChange=${setAx} tpl=${arTpl}/>' in tj
      and '<${AppRoutingFields} value=${ar} onChange=${setAr} tpl=${tpl} why=${arWhy(node, iface, tpl)}/>' in tj and "arOn(ar, arTpl)" in tj)
mr = re.findall(r'T\("((?:[^"\\]|\\.)*MRTT app[^"]*)"', tj)
need = [s for s in mr if "needs an MRTT app" in s]
check("the MRTT texts ask for no VK or MAX sign-in (the 1.6+ app takes its TURN through VK Teams with none); those that say what a device needs name Rawline beside it",
      len(need) >= 3 and all("Rawline" in s for s in need) and all("VK or MAX" not in s and "sign" not in s for s in mr), mr)
check("…each in Russian too, none with a sign-in", all(('"%s":' % s) in ru for s in mr) and "со входом в VK или MAX" not in ru
      and "войдите в приложении в VK или MAX" not in ru
      and '"Open the mrtt:// link in the MRTT app, or scan the QR.":\n    "Откройте ссылку mrtt:// в приложении MRTT или отсканируйте QR.",' in ru)
check("an MRTT server shows no extra flags, and its Client DNS hint reads no flags (MRTT takes none)",
      '${onMrtt ? null : html`<div class="field"><label>${T("Extra flags")}' in tj
      and 'params=${onMrtt ? "" : params} ' in tj)
card = pu[pu.index("export function TargetCardCsqtt("):pu.index("// The clients a WDTT fork can drive")]
# card calls (1.8.13): the note is back, and only where the link's app reports one missing — an MRTT link never does (its app
# takes its TURN itself), MCRF's csqtt link does when the user has no VK link (turn-artifacts.js csqttArtifact's vkMissing)
check("the csqtt device card's VK note follows the artifact alone (an MRTT link never reports one)",
      "const vkNote = dc.art && dc.art.vkMissing ?" in card and "${uri ? vkNote : null}" in card)

print("\n[9] shared speed limits")
N._limits_speeds = lambda snap, devs: {}                                  # nobody moving this pass
now = 10_000
mem = [("m13", "10.66.78.%d/32" % h, "10.66.78.%d" % h, 30, 0, 0, "pA") for h in (2, 3)] + \
      [("c25", "10.66.79.%d/32" % h, "10.66.79.%d" % h, 30, 0, 0, "pB") for h in (2, 3)]
seen = {(dev, net, "d"): now - 50 for dev, net, *_ in mem}                 # each last moved 50 s ago
caps = N._limits_caps(mem, {"pA": {"n": 2, "d": 30}, "pB": {"n": 2, "d": 30}},
                      {"csqtt": [{"iface": "m13", "line": "mrtt"}, {"iface": "c25", "line": "2.5"}]}, {"m13", "c25"}, seen, now)
check("a pool member on an MRTT server is still counted 50 s after it moved (its store is saved once a minute); a 2.5 one is not",
      caps.get(("pA", "d")) == (30, 15.0) and caps.get(("pB", "d")) == (30, 30), caps)

print("\n[10] the uninstall screen")
code = re.search(r"pw=\"\$\(python3 -c '(.*?)' \"\$CSQTT_DIR/\$iface\"", source("uninstall.sh"), re.S).group(1)
U = os.path.join(TMP, "uninst")
def shape(name, link_line, mrtt_pw=None, db_pw=None):
    d = os.path.join(U, name); os.makedirs(d)
    os.symlink("/opt/swg-csqtt/.bin/amd64/%s/csqtt-server" % link_line, os.path.join(d, "server"))
    if mrtt_pw is not None:
        os.makedirs(os.path.join(d, "mrtt"))
        json.dump({"passwords": {"p%d" % i: {} for i in range(mrtt_pw)}}, open(os.path.join(d, "mrtt", "passwords.json"), "w"))
    if db_pw is not None:
        c = sqlite3.connect(os.path.join(d, "csqtt.db")); c.execute("CREATE TABLE passwords (password TEXT)")
        c.executemany("INSERT INTO passwords VALUES (?)", [("p%d" % i,) for i in range(db_pw)]); c.commit(); c.close()
    r = subprocess.run([sys.executable, "-c", code, d], capture_output=True, text=True, timeout=30)
    return r.stdout.strip(), sorted(os.listdir(d))
got = {n: shape(n, *a) for n, a in (("m", ("mrtt", 2, 7)), ("c", ("2.5", None, 1)), ("w", ("mrtt", None, 40)), ("e", ("2.5",)))}
check("an MRTT server's passwords from its own store (not the 1.0 / 2.5 csqtt.db beside it); a 2.5 server's from csqtt.db",
      got["m"][0] == "2" and got["c"][0] == "1", got)
check("…an MRTT server whose store is not written yet: the csqtt.db the directory still holds (it is about to be deleted)",
      got["w"][0] == "40", got["w"])
check("…a server with no store reads none, and gets no empty csqtt.db (the screen runs on a --dry-run too)",
      got["e"] == ("", ["server"]), got["e"])

print()
if PERTURB:
    ok = bool(FAILS)
    print(("PERTURB OK — %d check(s) went red under %s" % (len(FAILS), " ".join(PERTURB))) if ok
          else "PERTURB FAILED — %s planted and every check still passed" % " ".join(PERTURB))
    sys.exit(0 if ok else 1)
print(("FAILED: " + ", ".join(FAILS)) if FAILS else "ALL PASS")
sys.exit(1 if FAILS else 0)
