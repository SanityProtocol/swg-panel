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
               called broken at the third miss, a new one at the first
  [6] mirror   the panel hands out mdtt-X.Y from upstream's archive of that version, and nothing under an odd name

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
    "silent-removes": ("[3]", NODED, "    if isinstance(want, dict) and want.get(\"remove\"):\n        if st:", "    if not isinstance(want, dict) or want.get(\"remove\"):\n        if st:"),
    "restart-always": ("[3]", NODED, "    helper = a or b or st.get(\"ran\") != inst or not _mcalls_laid(0)", "    helper = True"),
    "old-mrtt": ("[3]", NODED, "MCALLS_MIN = (2, 6)", "MCALLS_MIN = (2, 5)"),
    "port-forget": ("[3]", NODED, "            st[\"dns_ran\"] = \"\"                     # asked again", "            pass                     # asked again"),
    "remove-keeps": ("[3]", NODED, "    shutil.rmtree(MCALLS_DIR, ignore_errors=True)\n    for p in (_mcalls_dns_bin()", "    for p in (_mcalls_dns_bin()"),
    "account-again": ("[4]", NODED, "    if not gid or gid == st.get(\"given\"):", "    if not gid:"),
    "account-argv": ("[4]", NODED, "_mcalls_path(\"account.key\"), \"--provider-import\", MCALLS_ACCOUNT], input_text=json.dumps(rec), timeout=30)",
                     "_mcalls_path(\"account.key\"), \"--provider-import\", MCALLS_ACCOUNT, json.dumps(rec)], input_text=json.dumps(rec), timeout=30)"),
    "nat": ("[5]", NODED, "| {v for _s, _o, t, v in (own[1] if own else ()) if t == 1})", ")"),
    "vk-net": ("[5]", NODED, "        return {\"s\": \"bad\", \"k\": \"net\"}\n", "        pass\n"),
    "stays-down": ("[5]", NODED, "if not _MCALLS[\"up\"][u]})", "if False})"),
    "alias": ("[5]", NODED, "        if a and any(t == 5 for _s, _o, t, _v in a[1]):", "        if False:"),
    "one-miss": ("[5]", NODED, "or not _MCALLS[\"ready\"] or _MCALLS[\"dns_bad\"] >= 3:", "or not _MCALLS[\"ready\"] or _MCALLS[\"dns_bad\"] >= 1:"),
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
N.MCALLS_DIR = os.path.join(TMP, "csqtt", ".calls")
N.NODE_KIND = "bare"
N._csqtt_bin_shared = lambda line="": MRTT
N._csqtt_installed_ver = lambda line="": VER[0]
N.turn_unit_dir = lambda: UNITS
N.host_sh = lambda c, *a, **k: (CMDS.append(c), subprocess.CompletedProcess(c, 0, "", ""))[1]
N._local_v4 = lambda: {"10.0.0.5"}
N._host_on_box = lambda h, mine, *a: "10.0.0.5" if h in ("10.0.0.5", "vpn.example.org") else ""
N._mcalls_busy = lambda ip, port=53: PORT[0]
N._mcalls_current = lambda st, d: None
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
                  ("no certificate", want(cert="x")), ("no grants", want(grants=None)), ("no domain", want(domains=[]))):
        check("refused: " + nm, N._mcalls_clean(w) is None)
    check("two programs are started", sync(want()) == list(N.MCALLS_UNITS), CMDS)
    hu, du = (open(os.path.join(UNITS, u + ".service")).read() for u in N.MCALLS_UNITS)
    ex = next(x for x in hu.splitlines() if x.startswith("ExecStart=/")).split()
    lis = [ex[i + 1] for i, a in enumerate(ex) if a in ("--listen", "--admin-listen")]
    check("the helper listens on 127.0.0.1 only", len(lis) == 2 and all(x.startswith("127.0.0.1:") for x in lis), lis)
    toml = open(path("dns", "server.toml")).read()
    check("the tunnel listens on the node's one address, port 53", 'UDP_HOST = "10.0.0.5"' in toml and "UDP_PORT = 53" in toml, toml)
    check("…it does not log at the level that prints its key, nor is the key in its config", 'LOG_LEVEL = "WARN"' in toml and "ab" * 16 not in toml, toml)
    st1 = "exec setpriv --reuid %d --regid %d --clear-groups --no-new-privs --inh-caps=+net_bind_service --ambient-caps=+net_bind_service --bounding-set=-setuid,-setgid,-setpcap " % (N.MCALLS_UID, N.MCALLS_UID)
    check("…it steps down to its own number with one capability before it starts, never by User= (systemd: 217/USER)", "\nExecStart=/bin/sh -c '" + st1 + N._mcalls_dns_bin() + " " in du and "\nUser=" not in du, du)
    check("…and its key is that number's, 0400", ("key.tmp", N.MCALLS_UID) in OWNED and os.stat(path("dns", "key")).st_mode & 0o777 == 0o400, OWNED)
    modes = {f: oct(os.stat(path(f)).st_mode & 0o777) for f in ("state.json", "key.pem", "token", "account.key", "registry.json")}
    check("every other secret is 0600", set(modes.values()) == {"0o600"}, modes)

    section("[3] a pass")
    check("the same setup again restarts nothing", sync(want()) == [], CMDS)
    check("nothing said: what runs goes on", sync(None) == [] and os.path.exists(path("state.json")), CMDS)
    check("a new grant restarts nothing", sync(want(grants=dict(G, pwx={"peer": "vpn.example.org:46001", "exp": 0}))) == [], CMDS)
    check("a new domain restarts the tunnel alone", sync(want(domains=["u.example.org", "t.example.org"])) == [N.MCALLS_UNITS[1]], CMDS)
    check("…which serves the old one too", '"u.example.org", "t.example.org"' in open(path("dns", "server.toml")).read())
    VER[0] = "mrtt-2.5.2"; sync(want())
    check("an MRTT older than 2.6 is named", (N.mcalls_snapshot().get("err") or {}).get("k") == "old", N.mcalls_snapshot())
    VER[0] = "mrtt-2.6"; PORT[0] = "named"
    r = sync(want())
    check("a taken port 53 is named with its holder, and the tunnel is not started", N.mcalls_snapshot().get("err") == {"k": "port", "v": "named"} and N.MCALLS_UNITS[1] not in r, (r, N.mcalls_snapshot()))
    check("…asked again at the next pass", sync(want()) == [] and N.mcalls_snapshot().get("err") == {"k": "port", "v": "named"}, N.mcalls_snapshot())
    PORT[0] = None
    check("…and started once it is free", sync(want()) == [N.MCALLS_UNITS[1]] and "err" not in N.mcalls_snapshot(), (CMDS, N.mcalls_snapshot()))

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
    ZONE, HOSTS, ARR = [[]], {"ns.example.org": [(1, "ns.example.org", 1, "9.9.9.1")]}, [True]

    def ask(server, name, qtype, rd=True, timeout=3.0):
        if server == "9.9.9.1":
            return 0, [(2, "t.example.org", 2, h) for h in ZONE[0]]
        if qtype == 16:
            return (0, []) if ARR[0] else None
        if qtype == 2:
            return 0, [(1, name, 2, "ns.example.org")] if name == "example.org" else []
        return 0, HOSTS.get(name, [])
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
    check("a record that leads elsewhere, with where", (rec("other.example.org").get("k"), rec("other.example.org").get("ip")) == ("elsewhere", "192.0.2.9"))
    check("an alias", rec("alias.example.org").get("k") == "cname", rec("alias.example.org"))
    check("this node", rec("vpn.example.org").get("s") == "ok", rec("vpn.example.org"))
    HOSTS["vpn.example.org"] = [(1, "vpn.example.org", 1, "198.51.100.7")]
    check("this node behind NAT, by the name the panel knows it by", rec("vpn.example.org").get("s") == "ok", rec("vpn.example.org"))
    N._MCALLS["ready"] = True; ARR[0] = False
    got = [(N._mcalls_check_once(), N.mcalls_snapshot()["arr"]["s"])[1] for _ in range(3)]
    check("a working setup is called broken at the third miss", got == ["ok", "ok", "bad"], got)
    ARR[0] = True; N._mcalls_check_once(); N._MCALLS["ready"] = False; ARR[0] = False; N._mcalls_check_once()
    check("a new one at the first", N.mcalls_snapshot()["arr"]["s"] == "bad")
    quiet = sync(want()); N._mcalls_alive = lambda w: w == 0; N._mcalls_check_once(); N._mcalls_alive = lambda w: True
    got = [quiet, sync(want()), sync(want())]
    check("a program found down is started again at the next sync, once, and only that one", got == [[], ["swg-mrtt-dns"], []], got)

    section("[3] taken away")
    CMDS.clear(); N.reconcile_mcalls({"remove": 1})
    check("both programs are stopped and their units gone", all(any(u in c for c in CMDS) for u in N.MCALLS_UNITS) and not os.listdir(UNITS), (CMDS, os.listdir(UNITS)))
    check("nothing is left of it, the account included", not os.path.exists(N.MCALLS_DIR) and not os.path.exists(N._mcalls_dns_bin()) and N.mcalls_snapshot() == {}, N.mcalls_snapshot())
    check("the MRTT server's program stays", os.path.exists(MRTT))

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
