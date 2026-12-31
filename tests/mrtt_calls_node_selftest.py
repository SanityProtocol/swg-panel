"""Self-test — MRTT calls from the server, the node's half (1.8.14, docs/NODED.md): swg-noded's functions in-process with fakes in
place of systemd, the resolvers and MRTT itself. No root, no container, no network.

  [1] grants   MRTT's registry: a hash of each password's token, its one address; no end = a year, renewed late, not at every sync;
               an expired one is left out; the node's own check always has one
  [2] files    a setup with anything odd in it is refused; the helper listens on 127.0.0.1 only; the tunnel on one address, at WARN,
               as a user of its own with one capability; its key is readable by it alone
  [3] pass     nothing said = what runs goes on; an unchanged setup restarts nothing; a new domain restarts the tunnel alone; an MRTT
               older than 2.6 and a taken port 53 are named, and the port is asked for again; {"remove": 1} leaves nothing
  [4] account  taken once by its id, over stdin alone; a refusal is reported without MRTT's words; never in the snapshot
  [5] checks   the record at the parent's own server: none, an alias, elsewhere, this node, a node behind NAT; a working setup is
               called broken at the third miss, a new one at the first; where the parent cannot be asked, a reply of the parent's own
               kind (a wildcard, a signed zone) is told from the tunnel's by a made-up name beside the domain
  [6] mirror   the panel hands out mdtt-X.Y from upstream's archive of that version, and nothing under an odd name; a tunnel that is
               gone upstream moves no MRTT server to another version
  [7] docker   both logs are capped with the others'; a node that changes between bare metal and Docker keeps its account; an uninstall
               stops each program by itself

Run: python3 tests/mrtt_calls_node_selftest.py    (0 = pass)      --perturb <name> | all: each plant must turn its section red.
"""
import hashlib, importlib.machinery, importlib.util, io, json, os, shutil, socket, subprocess, sys, tarfile, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NODED, PANEL = "swg-noded", "swg-panel-server"

PLANTS = {
    "grant-expired": ("[1]", NODED, "if pw and peer and (not exp or exp > now) and _utf8_ok(pw + peer):", "if pw and peer and _utf8_ok(pw + peer):"),
    "grant-rewrite": ("[1]", NODED, "g[\"expires_at\"] = had if now + 300 * day < had <= now + 366 * day else now + 365 * day", "g[\"expires_at\"] = now + 365 * day + len(old)"),
    "grant-no-probe": ("[1]", NODED, "    out[hashlib.sha256(_mcalls_secret(probe)).hexdigest()] = {", "    _unused = {"),
    "open-helper": ("[2]", NODED, "\"--admin-listen\", \"127.0.0.1:%d\" % st[\"ports\"][1]", "\"--admin-listen\", \"0.0.0.0:%d\" % st[\"ports\"][1]"),
    "tunnel-info": ("[2]", NODED, "LOG_LEVEL = \"WARN\"", "LOG_LEVEL = \"INFO\""),
    "tunnel-root": ("[2]", NODED, "        return [\"setpriv\", \"--reuid\", str(MCALLS_UID), ", "        return [\"setpriv\", \"--reuid\", \"0\", "),
    "bad-domain": ("[2]", NODED, "if not dom or not all(_MCALLS_DOMAIN_RE.match(d) for d in dom) or not re.fullmatch", "if not dom or not re.fullmatch"),
    "silent-removes": ("[3]", NODED, "    if isinstance(want, dict) and want.get(\"remove\"):\n        if st or", "    if not isinstance(want, dict) or want.get(\"remove\"):\n        if st or"),
    "tld": ("[2]", NODED, "[a-z0-9])?\\.){2,}[a-z]{2,63}\\Z\")      # the app's own rule", "[a-z0-9])?\\.){2,}[a-z0-9-]{2,63}\\Z\")      # the app's own rule"),
    "author-name": ("[2]", NODED, "InaccessiblePaths=-/etc/mdtt\\n", ""),
    "stop-always": ("[3]", NODED, "            _MCALLS[\"stopped\"] = True\n", ""),
    "vk-each-sync": ("[3]", NODED, "    if new or (helper and (_MCALLS[\"checks\"].get(\"vk\") or {}).get(\"k\") == \"helper\"):", "    if True:"),
    "bind-moves": ("[3]", NODED, "        if had in (mine or ()):\n            return had\n", ""),
    "old-registry": ("[3]", NODED, "            _mcalls_registry_write(want.get(\"grants\"), st[\"probe\"])\n        return", "            pass\n        return"),
    "busy-red": ("[3]", NODED, "{\"k\": \"fetching\" if err == MRTT_DL_BUSY else \"fetch\", \"v\": err}", "{\"k\": \"fetch\", \"v\": err}"),
    "error-stays": ("[3]", NODED, "        if st or _MCALLS[\"err\"] or os.path.isdir(MCALLS_DIR):", "        if st:"),
    "restart-always": ("[3]", NODED, "    helper = a or b or st.get(\"ran\") != inst or not _mcalls_laid(0)", "    helper = True"),
    "old-mrtt": ("[3]", NODED, "MCALLS_MIN = (2, 6)", "MCALLS_MIN = (2, 5)"),
    "port-forget": ("[3]", NODED, "            st[\"dns_ran\"] = \"\"                     # asked again", "            pass                                       # asked again"),
    "remove-keeps": ("[3]", NODED, "        shutil.rmtree(d, ignore_errors=True)\n    for p in (_mcalls_dns_bin()", "        pass\n    for p in (_mcalls_dns_bin()"),
    "account-again": ("[4]", NODED, "    if not gid or gid == st.get(\"given\"):", "    if not gid:"),
    "account-argv": ("[4]", NODED, "_mcalls_path(\"account.key\"), \"--provider-import\", MCALLS_ACCOUNT], input_text=json.dumps(rec), timeout=30)",
                     "_mcalls_path(\"account.key\"), \"--provider-import\", MCALLS_ACCOUNT, json.dumps(rec)], input_text=json.dumps(rec), timeout=30)"),
    "nat": ("[5]", NODED, "| {v for _s, _o, t, v in (own[1] if own else ()) if t == 1})", ")"),
    "vk-net": ("[5]", NODED, "        return {\"s\": \"bad\", \"k\": \"net\"}\n", "        pass\n"),
    "stays-down": ("[5]", NODED, "if not _MCALLS[\"up\"][u]})", "if False})"),
    "alias": ("[5]", NODED, "        if a and any(t == 5 for _s, _o, t, _v in a[1]):", "        if False:"),
    "one-miss": ("[5]", NODED, "or not _MCALLS[\"ready\"] or _MCALLS[\"dns_bad\"] >= 3:", "or not _MCALLS[\"ready\"] or _MCALLS[\"dns_bad\"] >= 1:"),
    "slow-miss": ("[5]", NODED, "    calm = not _MCALLS[\"dns_bad\"] and not _MCALLS[\"vk_due\"] and all(", "    calm = all("),
    "vk-one-miss": ("[5]", NODED, "or _MCALLS[\"vk_bad\"] >= 3\n", "or _MCALLS[\"vk_bad\"] >= 1\n"),
    "in-between": ("[5]", NODED, "got[0] in (0, 3) and (got[2] or any(t == 2 and own == domain for _s, own, t, _v in got[1])):", "got[0] in (0, 3):"),
    "aa-bit": ("[5]", NODED, "return d[3] & 15, rr, bool(d[2] & 4)", "return d[3] & 15, rr, True"),
    "wildcard": ("[5]", NODED, "    for r in MCALLS_RESOLVERS if rec.get(\"k\") != \"none\" else ():", "    for r in MCALLS_RESOLVERS:"),
    "sibling": ("[5]", NODED, "        if rec.get(\"k\") == \"parent\":\n            b = ask", "        if False:\n            b = ask"),
    "sibling-any": ("[5]", NODED, "if b is None or b[0] not in (0, 3) or kind(a) == kind(b):", "if b is None or b[0] == 0:"),
    "sibling-lost": ("[5]", NODED, "if b is None or b[0] not in (0, 3) or kind(a) == kind(b):", "if b is not None and kind(a) == kind(b):"),
    "soa-unread": ("[5]", NODED, "elif t in (2, 5, 6, 16):", "elif t in (2, 5):"),
    "old-results": ("[5]", NODED, "    if renamed:  ", "    if False:  "),
    "check-early": ("[5]", NODED, "({\"check\": _MCALLS[\"done\"]} if _MCALLS[\"done\"] else {})", "({\"check\": _MCALLS[\"asked\"]} if _MCALLS[\"asked\"] else {})"),
    "check-waits": ("[5]", NODED, "    if arr[\"s\"] == \"ok\" or now_ or ", "    if arr[\"s\"] == \"ok\" or "),
    "cyrillic": ("[5]", NODED, "(p.encode(\"idna\") for p in", "(p.encode(\"ascii\") for p in"),
    "tunnel-inside": ("[2]", NODED, "                MCALLS_RUN + \"/mdtt-server\", \"-config\"", "                _mcalls_dns_bin(), \"-config\""),
    "vk-each-restart": ("[5]", NODED, "    if new or (helper and (_MCALLS[\"checks\"].get(\"vk\") or {}).get(\"k\") == \"helper\"):", "    if helper:"),
    "wake-down": ("[5]", NODED, "    if new or c or d: ", "    if helper or c or d or True: "),
    "convert-forgets": ("[7]", NODED, "[*insts, *([\".calls\"] if root == CSQTT_ROOT else [])]", "insts"),
    "uninstall-one": ("[7]", "uninstall.sh", "    run systemctl disable --now swg-mrtt-dns 2>/dev/null || true\n    run systemctl disable --now swg-mrtt-calls 2>/dev/null || true\n", "    run systemctl disable --now swg-mrtt-dns swg-mrtt-calls 2>/dev/null || true\n"),
    "docker-logs": ("[7]", NODED, "    out += [p for p in (_mcalls_path(u + \".log\") for u in MCALLS_UNITS) if os.path.exists(p)]", "    _unused = [p for p in (_mcalls_path(u + \".log\") for u in MCALLS_UNITS) if os.path.exists(p)]"),
    "own-tunnel": ("[7]", NODED, " or os.path.basename(fl.get(\"_exe\") or \"\") == \"mdtt-server\":", ":"),
    "tunnel-moves-all": ("[6]", PANEL, "    elif gone and tag == _mrtt_version() and not _mrtt_mirrored(tag):", "    elif gone and tag == _mrtt_version():"),
    "mirror-name": ("[6]", PANEL, "    if not _MRTT_VER_RE.match(x):\n        return \"\", \"\"\n    p = _mdtt", "    p = _mdtt"),
    "mirror-server": ("[6]", PANEL, "**{\"mdtt-server-linux-\" + a: p for a, p in dtmps.items()}", "**{\"mdtt-client-linux-\" + a: p for a, p in dtmps.items()}"),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv[:-1] else ""
if MODE == "all":
    bad = []
    for name, (sec, *_r) in PLANTS.items():
        pr = subprocess.run([sys.executable, os.path.abspath(__file__), "--perturb", name], capture_output=True, text=True, timeout=300)
        ok = pr.returncode == 0 and "PERTURB OK" in pr.stdout
        print(("  RED   " if ok else "  MISS  ") + name + " → " + sec + ("" if ok else "  (got: %s)" % (pr.stdout + pr.stderr)[-400:]), flush=True)
        if not ok:
            bad.append(name)
    print("ALL PLANTS RED" if not bad else "PLANTS NOT CAUGHT: " + ", ".join(bad))
    sys.exit(1 if bad else 0)

FAILS, SECTION = [], [""]


def section(s):
    SECTION[0] = s; print(s, flush=True)


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))


TMP = tempfile.mkdtemp(prefix="mcallsn-")


def load(name, f):
    src = open(os.path.join(ROOT, f), encoding="utf-8").read()
    if MODE and PLANTS[MODE][1] == f:
        _s, _f, old, new = PLANTS[MODE]
        assert src.count(old) == 1, "plant anchor for %s matched %d times — this run would measure nothing" % (MODE, src.count(old))
        src = src.replace(old, new)
    path = os.path.join(TMP, f); open(path, "w", encoding="utf-8").write(src)
    ld = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ld))
    try:
        ld.exec_module(m)
    except SystemExit:
        pass
    return m


os.environ["SWG_NO_REEXEC"] = "1"
N = load("swgnoded_mcalls", NODED)

# ── the fakes ──
B = os.path.join(TMP, "csqtt", "bin"); os.makedirs(B); UNITS = os.path.join(TMP, "units"); os.makedirs(UNITS)
MRTT = os.path.join(B, "mrtt-server")
open(MRTT, "w").write("#!/bin/sh\necho \"$@\" > %s/argv\ncat > %s/stdin\n[ -e %s/refuse ] && { echo secret-words >&2; exit 3; }\n: > %s/csqtt/.calls/accounts/a1.enc\n" % ((TMP,) * 4))
os.chmod(MRTT, 0o755)
VER, CMDS, PORT, OWNED, FETCH = ["mrtt-2.6"], [], [None], [], [""]
N.MCALLS_DIR, N.MCALLS_RUN = os.path.join(TMP, "csqtt", ".calls"), os.path.join(TMP, "run")
run_ = lambda p: os.path.join(N.MCALLS_RUN, p)
N.NODE_KIND = "bare"
N._csqtt_bin_shared = lambda line="": MRTT
N._csqtt_installed_ver = lambda line="": VER[0]
N.turn_unit_dir = lambda: UNITS
N.host_sh = lambda c, *a, **k: (CMDS.append(c), subprocess.CompletedProcess(c, 0, "", ""))[1]
N._local_v4 = lambda: {"10.0.0.5"}
DNS_UP = [True]
N._host_on_box = lambda h, mine, *a: None if not DNS_UP[0] else "10.0.0.5" if h in ("10.0.0.5", "vpn.example.org") else ""
N._mcalls_busy = lambda ip, port=53: PORT[0]
N._mcalls_check_loop = lambda: None
N.os.chown = lambda p, u, g: OWNED.append((os.path.basename(p), u))
_run = N.run
N.run = lambda c, **k: _run(c, **k) if c[0] == MRTT else subprocess.CompletedProcess(c, 0, "", "")


def fetch(ver):
    if FETCH[0]:
        return FETCH[0]
    open(N._mcalls_dns_bin(), "a").close(); os.chmod(N._mcalls_dns_bin(), 0o755)
    return ""


N._mcalls_fetch_dns = fetch
CERT, KEY = "-----BEGIN CERTIFICATE-----\nx\n-----END CERTIFICATE-----\n", "-----BEGIN PRIVATE KEY-----\nkeykeykey\n-----END PRIVATE KEY-----\n"
G = {"pw-one": {"peer": "vpn.example.org:46001", "exp": 0}, "pw-old": {"peer": "vpn.example.org:46001", "exp": 1000}}
want = lambda **k: dict({"domains": ["t.example.org"], "dk": "ab" * 16, "cert": CERT, "key": KEY, "host": "vpn.example.org", "ips": [], "ready": False, "grants": G}, **k)
path = lambda *p: os.path.join(N.MCALLS_DIR, *p)
restarted = lambda: [u for u in N.MCALLS_UNITS if any("systemctl restart " + u + " " in c for c in CMDS)]


def sync(w):
    CMDS.clear()
    N.reconcile_mcalls(w)
    return restarted()


try:
    section("[1] the grants")
    now = int(time.time())
    tok = lambda pw: hashlib.sha256(hashlib.sha256(b"mrtt-turn-binding\0vk\0" + pw.encode()).digest()).hexdigest()
    os.makedirs(N.MCALLS_DIR)
    N._mcalls_registry_write(G, "probe1")
    reg = json.load(open(path("registry.json")))
    g1 = reg["grants"].get(tok("pw-one")) or {}
    check("a password's grant is keyed by the hash of its token, for its link's address", g1.get("peer") == "vpn.example.org:46001" and g1.get("provider") == "vk", reg)
    check("…no end becomes a year", now + 364 * 86400 < g1.get("expires_at", 0) <= now + 366 * 86400, g1)
    check("an expired one is left out", tok("pw-old") not in reg["grants"])
    check("the node's own check has one", (reg["grants"].get(tok("probe1")) or {}).get("peer") == "check", reg)
    check("no password is in the file", "pw-one" not in json.dumps(reg))
    check("the same set again is not written again", N._mcalls_registry_write(G, "probe1") is False)
    r2 = json.load(open(path("registry.json"))); r2["grants"][tok("pw-one")]["expires_at"] = now + 200 * 86400
    json.dump(r2, open(path("registry.json"), "w")); N._mcalls_registry_write(G, "probe1")
    check("a year that runs out is renewed", json.load(open(path("registry.json")))["grants"][tok("pw-one")]["expires_at"] > now + 364 * 86400)
    shutil.rmtree(N.MCALLS_DIR)

    section("[2] the files")
    for nm, w in (("a domain with a quote in it", want(domains=['t.example.org"]\nX = ["y'])), ("a key that is not one", want(dk="zz")),
                  ("no certificate", want(cert="x")), ("no grants", want(grants=None)), ("no domain", want(domains=[])),
                  ("a name the MRTT app does not take", want(domains=["t.xn--e1afmkfd.xn--p1ai"]))):
        check("refused: " + nm, N._mcalls_clean(w) is None)
    check("two programs are started", sync(want()) == list(N.MCALLS_UNITS), CMDS)
    hu, du = (open(os.path.join(UNITS, u + ".service")).read() for u in N.MCALLS_UNITS)
    ex = next(x for x in hu.splitlines() if x.startswith("ExecStart=/")).split()
    lis = [ex[i + 1] for i, a in enumerate(ex) if a in ("--listen", "--admin-listen")]
    check("the helper listens on 127.0.0.1 only", len(lis) == 2 and all(x.startswith("127.0.0.1:") for x in lis), lis)
    check("…and never sees a tunnel name the author's own install left (MRTT would hand it to every app)", "\nInaccessiblePaths=-/etc/mdtt\n" in hu, hu)
    toml = open(run_("server.toml")).read()
    check("the tunnel listens on the node's one address, port 53", 'UDP_HOST = "10.0.0.5"' in toml and "UDP_PORT = 53" in toml, toml)
    check("…it does not log at the level that prints its key, nor is the key in its config", 'LOG_LEVEL = "WARN"' in toml and "ab" * 16 not in toml, toml)
    st1 = "exec setpriv --reuid %d --regid %d --clear-groups --no-new-privs --inh-caps=+net_bind_service --ambient-caps=+net_bind_service --bounding-set=-setuid,-setgid,-setpcap " % (N.MCALLS_UID, N.MCALLS_UID)
    check("…it steps down to its own number with one capability before it starts, never by User= (systemd: 217/USER)", "\nExecStart=/bin/sh -c '" + st1 + run_("mdtt-server") + " " in du and "\nUser=" not in du, du)
    check("…and its key is that number's, 0400", ("key.tmp", N.MCALLS_UID) in OWNED and os.stat(run_("key")).st_mode & 0o777 == 0o400, OWNED)
    check("…its program and both files lie outside every directory that holds a password", run_("key") in toml and run_("server.toml") in du and TMP + "/csqtt" not in du and os.access(run_("mdtt-server"), os.X_OK), du)
    modes = {f: oct(os.stat(path(f)).st_mode & 0o777) for f in ("state.json", "key.pem", "token", "account.key", "registry.json")}
    check("every other secret is 0600", set(modes.values()) == {"0o600"}, modes)

    section("[3] a pass")
    check("the same setup again restarts nothing", sync(want()) == [], CMDS)
    check("nothing said: what runs goes on", sync(None) == [] and os.path.exists(path("state.json")), CMDS)
    check("a new grant restarts nothing", sync(want(grants=dict(G, pwx={"peer": "vpn.example.org:46001", "exp": 0}))) == [], CMDS)
    check("a new domain restarts the tunnel alone", sync(want(domains=["u.example.org"])) == [N.MCALLS_UNITS[1]], CMDS)
    N._local_v4 = lambda: {"10.0.0.5", "10.0.0.6"}; DNS_UP[0] = False
    N.run = lambda c, **k: _run(c, **k) if c[0] == MRTT else subprocess.CompletedProcess(c, 0, "1.1.1.1 dev x src 10.0.0.6 uid 0\n" if "route" in c else "", "")
    check("a name that cannot be told right now moves the tunnel nowhere", sync(want(domains=["u.example.org"])) == [] and N.mcalls_snapshot()["bind"] == "10.0.0.5", N.mcalls_snapshot())
    N._local_v4 = lambda: {"10.0.0.5"}; DNS_UP[0] = True; N._BIND_RETRY.clear()
    VER[0] = "mrtt-2.5.2"; sync(want(grants={"pw-new": {"peer": "vpn.example.org:46001", "exp": 0}}))
    check("an MRTT older than 2.6 is named", (N.mcalls_snapshot().get("err") or {}).get("k") == "old", N.mcalls_snapshot())
    check("…and who may ask the helper that still runs stays true", set(json.load(open(path("registry.json")))["grants"]) >= {tok("pw-new")} and tok("pw-one") not in json.load(open(path("registry.json")))["grants"])
    VER[0] = "mrtt-2.6"
    FETCH[0] = N.MRTT_DL_BUSY; os.rename(N._mcalls_dns_bin(), N._mcalls_dns_bin() + ".x"); sync(want())
    check("a download under way is not a failed one", N.mcalls_snapshot()["err"]["k"] == "fetching", N.mcalls_snapshot())
    FETCH[0] = ""; os.rename(N._mcalls_dns_bin() + ".x", N._mcalls_dns_bin()); sync(want())
    PORT[0] = {"k": "port", "v": "named"}; new = want(domains=["u.example.org"]); N._MCALLS["vk_due"] = False      # what it runs with changes meanwhile
    r = sync(new); stops = [c for c in CMDS if "swg-mrtt-dns" in c]
    check("a taken port 53 is named with its holder, and the tunnel is not started", N.mcalls_snapshot().get("err") == {"k": "port", "v": "named"} and N.MCALLS_UNITS[1] not in r, (r, N.mcalls_snapshot()))
    check("…asked again at the next pass", sync(new) == [] and N.mcalls_snapshot().get("err") == {"k": "port", "v": "named"}, N.mcalls_snapshot())
    check("…its unit stopped once, not at every pass", len(stops) == 1 and not CMDS, (stops, CMDS))
    check("…and VK is asked for no call because of it", N._MCALLS["vk_due"] is False)
    PORT[0] = None
    check("…and started once it is free", sync(new) == [N.MCALLS_UNITS[1]] and "err" not in N.mcalls_snapshot(), (CMDS, N.mcalls_snapshot()))

    section("[4] the VK account")
    sync(want(give={"id": "g1", "cookies": "remixsid=SECRETCOOKIE", "token": ""}))
    check("it reaches MRTT over stdin", "SECRETCOOKIE" in open(TMP + "/stdin").read())
    check("…never on a command line", "SECRETCOOKIE" not in open(TMP + "/argv").read())
    s = N.mcalls_snapshot()
    check("the snapshot says it is there, and which hand-over", s.get("acct") is True and s.get("given") == "g1", s)
    os.remove(TMP + "/stdin"); sync(want(give={"id": "g1", "cookies": "remixsid=SECRETCOOKIE", "token": ""}))
    check("the same hand-over is taken once", not os.path.exists(TMP + "/stdin"))
    open(TMP + "/refuse", "w").close(); sync(want(give={"id": "g2", "cookies": "remixsid=SECRETCOOKIE", "token": ""}))
    s = N.mcalls_snapshot(); os.remove(TMP + "/refuse")
    check("a refusal is reported, without MRTT's words", s.get("given_err") == "import" and "secret-words" not in json.dumps(s), s)
    check("no secret is in the snapshot", not [x for x in ("SECRETCOOKIE", "keykeykey", "ab" * 16, "BEGIN") if x in json.dumps(s)], s)
    sync(want(give={"id": "g3", "remove": True}))
    check("a removal takes it away", N.mcalls_snapshot().get("acct") is False)

    section("[5] the checks")
    # the parent zone's server is 9.9.9.1; what it says of t.example.org is ZONE, what a resolver says of a host's address is HOSTS
    OWN = [True]                                      # False: somebody on the way answers for the zone's server
    ZONE, HOSTS, ARR = [[]], {"ns.example.org": [(1, "ns.example.org", 1, "9.9.9.1")]}, [True]
    # ARR: what a made-up name under t.example.org gets (True = the tunnel's empty reply, False = none); SIB: one beside it, the parent's
    soa = lambda ns="ns1.example.org": [(1, "example.org", 6, ns)]
    SIB = [(3, soa(), False)]

    def ask(server, name, qtype, rd=True, timeout=3.0):
        if server == "9.9.9.1":                       # a referral is never the server's own word, «no such record» is
            return 0, [(2, "t.example.org", 2, h) for h in ZONE[0]], not ZONE[0] and OWN[0]
        if qtype == 16:
            if name.split(".", 1)[1] == "example.org":
                return SIB[0]
            return (0, [], True) if ARR[0] is True else ARR[0] or None
        if qtype == 2:
            return 0, [(1, name, 2, "ns.example.org")] if name == "example.org" else [], False
        return 0, HOSTS.get(name, []), False
    class Wire:                                       # the question comes back with these flags, and no record unless `rr` has some
        flags = rr = cnt = b""
        __init__ = settimeout = connect = lambda self, *a: None
        __enter__ = lambda self: self
        __exit__ = lambda self, *a: False
        def send(self, q): self.q = q
        def recv(self, n): return self.q[:2] + self.flags + (self.cnt or self.q[4:12]) + self.q[12:] + self.rr
    said, _sock = [], N.socket.socket
    N.socket.socket = Wire
    for Wire.flags in (b"\x84\0", b"\x80\0"):         # with and without «I speak for this zone»
        said.append(N._dns_ask("9.9.9.1", "t.example.org", 2, rd=False))
    odd = N._dns_ask("9.9.9.1", "vpn.пример.рф", 1)
    # a TXT record of the name itself, and the SOA record of example.org (names as pointers into the question)
    Wire.cnt, Wire.rr = b"\0\1\0\1\0\1\0\0", (b"\xc0\x0c\0\x10\0\1\0\0\0\x3c\0\3\2hi" + b"\xc0\x0e\0\6\0\1\0\0\0\x3c\0\x18\xc0\x0e\xc0\x0e" + b"\0\0\0\1" * 5)
    full = N._dns_ask("8.8.8.8", "t.example.org", 16)
    N.socket.socket = _sock
    check("a reply's text and SOA records are read, whose zone it is", full == (0, [(0, "t.example.org", 16, "hi"), (1, "example.org", 6, "example.org")], False), full)
    check("a node known by a Cyrillic name is asked about like any other", odd == (0, [], False), odd)
    check("who speaks for the zone is read from the answer", said == [(0, [], True), (0, [], False)], said)
    N._dns_ask = ask
    N._mcalls_alive = lambda w: True
    class Conn:                                       # the helper's answer: MRTT's word for any failure to get a token
        def __init__(self, *a, **k): pass
        request = close = lambda self, *a, **k: None
        getresponse = lambda self: type("R", (), {"status": 502, "headers": {"MRTT-VK-Stage": "session"}, "read": lambda s, n=0: b""})()
    _conn, _dial, REACH = N.http.client.HTTPSConnection, N.socket.create_connection, [True]

    def dial(addr, *a, **k):
        if not REACH[0]:
            raise OSError("no way")
        return type("S", (), {"close": lambda s: None})()
    N.http.client.HTTPSConnection, N.socket.create_connection = Conn, dial
    os.makedirs(path("accounts"), exist_ok=True); open(path("accounts", N.MCALLS_ACCOUNT + ".enc"), "w").close()
    a1 = N._mcalls_check_vk(N._mcalls_state()); REACH[0] = False; a2 = N._mcalls_check_vk(N._mcalls_state())
    N.http.client.HTTPSConnection, N.socket.create_connection = _conn, _dial; os.unlink(path("accounts", N.MCALLS_ACCOUNT + ".enc"))
    check("a sign-in VK refuses is told from a VK that does not answer", (a1, a2) == ({"s": "bad", "k": "vk", "v": "session"}, {"s": "bad", "k": "net"}), (a1, a2))
    N._mcalls_check_vk = lambda st: {"s": "ok"}
    sync(want())
    HOSTS["vpn.example.org"] = [(1, "vpn.example.org", 1, "10.0.0.5")]
    HOSTS["other.example.org"] = [(1, "other.example.org", 1, "192.0.2.9")]
    HOSTS["alias.example.org"] = [(1, "alias.example.org", 5, "vpn.example.org"), (1, "vpn.example.org", 1, "10.0.0.5")]

    def rec(*hosts):
        ZONE[0] = list(hosts); N._mcalls_check_once()
        return N.mcalls_snapshot().get("rec") or {}
    check("no record", rec().get("k") == "none", rec())
    check("…and a zone that answers any name (a wildcard, a signed one) does not pass for the tunnel", N.mcalls_snapshot()["arr"] == {"s": "bad", "k": "silent"}, N.mcalls_snapshot())
    OWN[0] = False; got = rec().get("k"), N.mcalls_snapshot()["arr"]["s"]; OWN[0] = True
    check("…while «no record» from somebody in between is not the zone's word: the questions that arrive decide", got == ("parent", "ok"), got)
    def parent(arr, sib):                             # the parent zone could not be asked: what the arrival check makes of these two replies
        OWN[0], ARR[0], SIB[0] = False, arr, sib; k = rec().get("k"), N.mcalls_snapshot()["arr"]["s"]
        OWN[0], ARR[0], SIB[0] = True, True, (3, soa(), False); return k
    got = parent((0, soa(), False), (0, soa("ns2.example.org"), False))
    check("…nor does a zone that answers any name, where its record could not be asked about", got == ("parent", "bad"), got)
    got = parent((0, [(0, "c1.t.example.org", 16, "")], False), (0, [(0, "c2.example.org", 16, "")], False))
    check("…a wildcard text record included", got == ("parent", "bad"), got)
    got = parent(True, (0, soa(), False)), parent(True, (0, [(0, "c2.example.org", 16, "")], False))
    check("…while the tunnel's own reply under such a zone does", got == (("parent", "ok"),) * 2, got)
    got = parent(True, None), parent(True, (2, [], False))
    check("…and with no word about the name beside it nothing is taken for the tunnel", got == (("parent", "bad"),) * 2, got)
    check("a record that leads elsewhere, with where", (rec("other.example.org").get("k"), rec("other.example.org").get("ip")) == ("elsewhere", "192.0.2.9"))
    check("an alias", rec("alias.example.org").get("k") == "cname", rec("alias.example.org"))
    check("this node", rec("vpn.example.org").get("s") == "ok", rec("vpn.example.org"))
    HOSTS["vpn.example.org"] = [(1, "vpn.example.org", 1, "198.51.100.7")]
    check("this node behind NAT, by the name the panel knows it by", rec("vpn.example.org").get("s") == "ok", rec("vpn.example.org"))
    check("a node's own name that is an alias is said, whatever the record", not rec("vpn.example.org").get("alias") and (HOSTS.update({"vpn.example.org": [(1, "vpn.example.org", 5, "h.example.org"), (1, "h.example.org", 1, "10.0.0.5")]}) or rec("other.example.org").get("alias") is True))
    HOSTS["vpn.example.org"] = [(1, "vpn.example.org", 1, "10.0.0.5")]; rec("vpn.example.org")
    N._MCALLS["ready"] = True; calm = N._mcalls_wait_s(); ARR[0] = False
    got = [(N._mcalls_check_once(), N.mcalls_snapshot()["arr"]["s"], N._mcalls_wait_s())[1:] for _ in range(3)]
    check("a working setup is called broken at the third miss, a minute apart", (calm, got) == (1800, [("ok", 60), ("ok", 60), ("bad", 60)]), (calm, got))
    ARR[0] = True; N._mcalls_check_once(); ARR[0] = False
    sync(want(check="c1", ready=True)); before = N.mcalls_snapshot().get("check"); N._mcalls_check_once()
    check("«Check now»: not answered before its check, which says at once what it finds", before is None and N.mcalls_snapshot()["arr"]["s"] == "bad", (before, N.mcalls_snapshot()))
    N._MCALLS["done"] = N._MCALLS["asked"]; ARR[0] = True; N._mcalls_check_once()
    VK = [{"s": "ok"}]; N._mcalls_check_vk = lambda st: VK[0]
    N._MCALLS["vk_due"] = True; N._mcalls_check_once(); VK[0] = {"s": "bad", "k": "vk", "v": "session"}; N._MCALLS["vk_due"] = True
    got = [(N._mcalls_check_once(), N.mcalls_snapshot()["vk"]["s"], N._mcalls_wait_s())[1:] for _ in range(3)]
    check("one refusal of VK is not a lost account: said at the third, then asked every half hour again", got == [("ok", 60), ("ok", 60), ("bad", 1800)], got)
    VK[0] = {"s": "ok"}; N._MCALLS["vk_due"] = True; N._mcalls_check_once()
    late, old = N._mcalls_check_arrive, []
    def rename(*a):                                   # the domain is changed while its check is under way
        old.append(sync(want(domains=["v.example.org"]))); return {"s": "ok"}
    N._mcalls_check_arrive = rename; N._mcalls_check_once(); N._mcalls_check_arrive = late
    check("what was found for one name is never told of another", "arr" not in N.mcalls_snapshot() and N.mcalls_snapshot()["domain"] == "v.example.org" and N.mcalls_snapshot()["vk"]["s"] == "ok", N.mcalls_snapshot())
    sync(want()); ARR[0] = True; N._mcalls_check_once(); N._MCALLS["ready"] = False; ARR[0] = False; N._mcalls_check_once()
    check("a new one at the first", N.mcalls_snapshot()["arr"]["s"] == "bad")
    quiet = sync(want()); N._mcalls_alive = lambda w: w == 0; N._mcalls_check_once(); N._mcalls_alive = lambda w: True
    N._MCALLS["wake"].clear(); got = [quiet, sync(want()), sync(want())]; woken = N._MCALLS["wake"].is_set()
    check("a program found down is started again at the next sync, once, and only that one", got == [[], ["swg-mrtt-dns"], []], got)
    check("…and looked at a minute later, not at every restart", not woken and N._mcalls_wait_s() == 60, (woken, N._mcalls_wait_s()))
    def again(vk):                                    # the helper found down and started again, with this as VK's last answer
        N._mcalls_alive = lambda w: w == 1; N._mcalls_check_once(); N._mcalls_alive = lambda w: True
        N._MCALLS["checks"]["vk"] = vk; N._MCALLS["vk_due"] = False; ran = sync(want()); return ran, N._MCALLS["vk_due"]
    got = [again({"s": "ok"}), again({"s": "bad", "k": "vk"}), again({"s": "bad", "k": "helper"})]
    check("a helper started again asks VK nothing, unless it was the one that did not answer", got == [(["swg-mrtt-calls"], False)] * 2 + [(["swg-mrtt-calls"], True)], got)

    section("[3] taken away")
    CMDS.clear(); N.reconcile_mcalls({"remove": 1})
    check("both programs are stopped and their units gone", all(any(u in c for c in CMDS) for u in N.MCALLS_UNITS) and not os.listdir(UNITS), (CMDS, os.listdir(UNITS)))
    check("nothing is left of it, the account included", not os.path.exists(N.MCALLS_DIR) and not os.path.exists(N._mcalls_dns_bin()) and N.mcalls_snapshot() == {}, N.mcalls_snapshot())
    check("the MRTT server's program stays", os.path.exists(MRTT))
    VER[0] = "mrtt-2.5.2"; sync(want()); had = N.mcalls_snapshot(); VER[0] = "mrtt-2.6"; sync({"remove": 1})
    check("an error of a setup that never stood goes with it", had.get("err") and N.mcalls_snapshot() == {}, (had, N.mcalls_snapshot()))

    section("[7] docker")
    N.NODE_KIND = "docker"; root = os.path.dirname(B); os.chmod(root, 0o700)
    _start, N._mcalls_start = N._mcalls_start, lambda w, st: ""
    sync(want())
    check("the state directory stays closed", os.stat(root).st_mode & 0o777 == 0o700, oct(os.stat(root).st_mode))
    N.CSQTT_ROOT = root; logs = [path(u + ".log") for u in N.MCALLS_UNITS]
    for p in logs:
        open(p, "w").close()
    check("both logs are among those the node caps", set(logs) <= set(N._supervised_logs()), N._supervised_logs())
    check("the tunnel is no foreign csqtt server", N._csqtt_is_server({"_exe": "/opt/swg-csqtt/.bin/mdtt-server"}) is False)
    sync({"remove": 1}); check("nothing is left there either", not os.path.exists(N.MCALLS_RUN) and not os.path.exists(N.MCALLS_DIR))
    CP, _isdir, _copy = [], os.path.isdir, shutil.copytree
    N._csqtt_load = N._wdtt_load = lambda: {}
    os.path.isdir, shutil.copytree = lambda p: p == "/opt/swg-csqtt/.calls" or _isdir(p), lambda s, d, **k: CP.append((s, d))
    try:
        N._handover_fork_dirs()
    finally:
        os.path.isdir, shutil.copytree = _isdir, _copy
    check("a node put into Docker keeps its VK account", CP == [("/opt/swg-csqtt/.calls", os.path.join(root, ".calls"))], CP)
    us = open(os.path.join(ROOT, "uninstall.sh"), encoding="utf-8").read()
    if MODE and PLANTS[MODE][1] == "uninstall.sh":
        assert us.count(PLANTS[MODE][2]) == 1, "plant anchor missing"; us = us.replace(*PLANTS[MODE][2:])
    dis = [ln.split("--now ")[1].split(" 2>")[0] for ln in us.splitlines() if "disable --now swg-mrtt" in ln]
    check("an uninstall stops each program by itself: systemctl refuses the pair when one was never laid", sorted(dis) == ["swg-mrtt-calls", "swg-mrtt-dns"], dis)
    N.NODE_KIND, N._mcalls_start = "bare", _start

    section("[6] the panel's mirror")
    P = load("swgpanel_mcallsn", PANEL)
    P.TURN_SUMS_PATH = os.path.join(TMP, "sums.json")
    P._turn_store_path = lambda owner, tag, arch: os.path.join(TMP, "store", owner.replace("/", "_"), tag, "server-" + arch)
    P._turn_bins_prune_soon = lambda *a: None
    P.MRTT_DOOR_WAIT_S = 20
    arc = io.BytesIO()
    with tarfile.open(fileobj=arc, mode="w:gz") as tf:
        for a in P.TURN_ARCHES:
            for k in ("mrtt", "mdtt"):
                b = ("%s-%s" % (k, a)).encode(); ti = tarfile.TarInfo("mrtt-server-v2.6/%s-server-linux-%s" % (k, a)); ti.size = len(b); tf.addfile(ti, io.BytesIO(b))
    ASKED = []

    def curl(c, **k):
        if c[0] != "curl":
            return _prun(c, **k)
        u = next(x for x in c if str(x).startswith("https://")); ASKED.append(u)
        if u.endswith(".sha256"):
            return subprocess.CompletedProcess(c, 0, hashlib.sha256(arc.getvalue()).hexdigest() + "\n200", "")
        open(c[c.index("-o") + 1], "wb").write(arc.getvalue())
        return subprocess.CompletedProcess(c, 0, "", "")
    _prun = subprocess.run
    P.subprocess.run = curl
    try:
        a = P.TURN_ARCHES[0]
        p, sha = P._mdtt_sum("mdtt-2.6", a)
        check("mdtt-2.6 is the tunnel program of MRTT 2.6's archive", p and open(p, "rb").read() == ("mdtt-" + a).encode() and sha == hashlib.sha256(("mdtt-" + a).encode()).hexdigest(), (p, sha))
        n = len(ASKED); P._mdtt_sum("mdtt-2.6", a)
        check("…downloaded once", len(ASKED) == n and n == 2, ASKED)
        check("nothing under an odd name", all(P._mdtt_sum(t, a) == ("", "") for t in ("mdtt-", "mdtt-x", "mdtt-2.6;id", "mdtt-2.6/x")) and len(ASKED) == n, ASKED)
        for x in P.TURN_ARCHES:                       # mirrored before 1.8.14: the servers without the tunnel, and its author took the release away
            os.path.exists(P._mdtt_store_path("mrtt-2.6", x)) and os.remove(P._mdtt_store_path("mrtt-2.6", x))
        P.subprocess.run = lambda c, **k: subprocess.CompletedProcess(c, 22, "\n404", "") if c[0] == "curl" else _prun(c, **k)
        TOOK = []; P._mrtt_version, P._mrtt_take_newest = lambda: "mrtt-2.6", TOOK.append
        got = P._mdtt_sum("mdtt-2.6", a); time.sleep(0.3)
        check("a tunnel gone upstream moves no MRTT server to another version", got == ("", "") and P._mrtt_mirrored("mrtt-2.6") and not TOOK, (got, TOOK))
    finally:
        P.subprocess.run = _prun
finally:
    shutil.rmtree(TMP, ignore_errors=True)

print()
if MODE:
    sec = PLANTS[MODE][0]
    red = [n for s, n in FAILS if s.startswith(sec)]
    print("PERTURB OK (%s): %s" % (MODE, "; ".join(red)) if red else "PERTURB FAILED (%s): %s stayed green; red elsewhere: %s" % (MODE, sec, FAILS))
    sys.exit(0 if red else 1)
print("FAIL: " + "; ".join(s + " " + n for s, n in FAILS) if FAILS else "ALL PASS")
sys.exit(1 if FAILS else 0)
