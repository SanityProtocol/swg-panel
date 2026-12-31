#!/usr/bin/env python3
"""Self-test — a change of the panel's address is staged (1.8.14): the settings are what the panel IS on.

Save writes one record beside the settings (panel-access-pending.json); only a proved change (_acc_commit) writes the
settings, the confirmed record, install.conf's values and swg-sub's file; every other end (_acc_drop) takes back what the
change itself added and leaves the settings byte for byte as they were.

The panel's own functions run here, with real listeners on 127.0.0.1 and real certificates. The root helper is a stand-in
that keeps what the real one keeps: the unit (bind, path, own TLS), the certificate files with their backup, the names
that renew. "Restart" makes a new panel from the files and that unit, in main()'s order (held to main() by [9]).

  [1] every form confirmed: settings, confirmed record, unit and swg-sub's file name the new address; the record is gone
  [2] every form cancelled, timed out, the port taken, the certificate refused: the settings file is byte-identical, the
      listeners, the path, the certificate and the renewals are as before
  [3] what a confirmation must bring: the new listener, the new name, the new path; with private access the console
  [4] killed after EACH write of a change that is confirmed, cancelled or waiting: the next start ends on one address,
      the same everywhere, with no record left
  [5] a proxy change goes on over a restart: both ports and paths answer again, and it is confirmed after it
  [6] docker: confirmed only after the helper's "ok"; its refusal, silence and Cancel end on the old address; the nodes
      hear old + new until then
  [7] the subscription page moves after the panel; when it cannot, it stays whole and the panel stays where it is
  [8] the way back in the 3 minutes; a change 1.8.13 had in flight; a re-install's address; a disk that is full
  [11] a Save for the page alone asks the panel nothing; own files, a proxy in front, private access, a second click, a restart
  [10] swg's own ufw rule follows the panel's port; without one the card names the port to allow
  [9] in the source: who may write access; main() asks for the record before the repairs; the old doors are gone

Run: python3 tests/access_exits_selftest.py      (0 = pass)
     --perturb   each rule taken out must turn ITS OWN check red ("N plants, N caught")
"""
import ast, atexit, contextlib, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.environ.get("SWG_AXS_PANEL") or os.path.join(HERE, "..", "swg-panel-server")
SRC = open(PANEL, encoding="utf-8").read()

# (what is broken, old, new, the check that must go red: its first characters)
PLANTS = [
    ("Save writes the settings", '_acc_step(deps, pend, ("try",), step="try")', '_acc_step(deps, pend, ("try",), step="try"); _acc_save(deps, _acc_view(deps, want)["panel_settings"])', "[1] each form"),
    ("the old name is never dropped", 'if svc == "old" and not d["bind"] and not _is_ip(name):', 'if svc == "old":\n                continue\n            if svc == "old" and not d["bind"] and not _is_ip(name):', "[1] a new certificate"),
    ("the new listener stays after a drop", 'if pend.get("new") not in (None, pend.get("old")) and not pend.get("kept"):', "if False:", "[2] cancelled: the"),
    ("the local node's port goes with a drop", ' and not pend.get("kept"):\n        LISTENERS', ':\n        LISTENERS', "[2] a cancelled move"),
    ("the new path stays after a drop", 'if d and d["base"] != PANEL_BASE and _ALT_BASE == d["base"]:', "if False:", "[2] cancelled: the"),
    ("the previous certificate is not put back", '_netctl_enqueue(deps, "restore-cert", ["panel"])\n    acc =', 'pass\n    acc =', "[2] cancelled: the"),
    ("the ordered name goes on renewing", 'if svc != "old" and name.lower() not in served:', "if False:", "[2] cancelled: the"),
    ("an opening behind the Cancel", '        if _APPLY["pending"] is not pend or pend["step"] != "try":\n            return None\n        pend["old"]', '        pend["old"]', "[2] …or while"),
    ("a cancelled trial's file is used again", '(not was_https and mode not in ("", "skip", "letsencrypt-ip"))', "False", "[2] a second try"),
    ("an early timer drops", ' and time.time() >= pend["deadline"] - 1:', ":", "[2] a timer"),
    ("a start leaves an unproved change", 'if step == "try" and pend["form"] != "proxy":', "if False:", "[2] restarted"),
    ("the listener is not asked for", 'if d["bind"] and pend["form"] != "docker" and here != pend["new"]:', "if False:", "[3] a new port"),
    ("the name is not asked for", "if got and ((named and", "if False and ((named and", "[3] a new name"),
    ("the path is not asked for", 'if d["base"] != d["old_base"] and base != d["base"]:', "if False:", "[3] a new path"),
    ("private access: any door confirms", '        if here == _CONSOLE["lid"]:', "        if True:", "[3] private access"),
    ("a confirmed change cut short is dropped", 'elif step == "commit":\n        code', 'elif step == "never":\n        code', "[4] a confirmed change"),
    ("…is not restarted onto its address", 'return bool(_netctl_enqueue(deps, "restart", ["panel"]))', "return True", "[4] a confirmed change"),
    ("the record goes before the settings", '        _acc_save(deps, ps)\n    except OSError as e:', '        os.unlink(_acc_path(deps)); _acc_save(deps, ps)\n    except OSError as e:', "[4] killed"),
    ("a proxy change ends with a restart", 'if step == "try" and pend["form"] != "proxy":', 'if step == "try":', "[5] a proxy change"),
    ("a restore crosses a proxy change", 'return (max(1, int(pend.get("deadline", 0)) - int(time.time())) or 1), "verifying"', 'return max(0, int(pend.get("deadline", 0)) - int(time.time())), "verifying"', "[5] a restore from"),
    ("docker: confirmed before the answer", '(pend["step"] == "restart" and pend.get("ready"))', '(pend["step"] == "restart")', "[6] …the settings"),
    ("docker: the answer is taken", "            ans = load_json(p, None)\n", "            ans = load_json(p, None); os.unlink(p)\n", "[6] the helper's ok"),
    ("docker: an old way back is left", '"panel-flip-revert.json"))\n        try:', '"panel-flip-revert.jso"))\n        try:', "[6] the dry run, then"),
    ("docker: a change that ended is restarted into", "    if ok and not moved:", "    if False:", "[6] a change that ends"),
    ("docker: waits for ever", 'now_ - pend["at"] > DOCKER_ANSWER_S', "False", "[6] the helper is silent"),
    ("docker: nobody confirms, nothing happens", 'if now_ > pend["deadline"]:', "if False:", "[6] the helper is silent"),
    ("the nodes lose the new address at the restart", 'p["step"] in ("try", "restart", "back") else', 'p["step"] in ("try",) else', "[6] after the restart"),
    ("the page is saved before it moves", 'if k != "sub" or not page}', "}", "[7] a page that"),
    ("the page's certificate is not put back", '            if placed:\n                _netctl_enqueue(deps, "restore-cert", ["sub"])', "            if False:\n                pass", "[7] a page that"),
    ("the page moves first", '["panel", d["host"], d["port"]])', '["panel", d["host"], d["port"]]) if not page else None', "[7] the page moves after"),
    ("the way back past the certificate", '(not d["cert"] or (d["mode"] ==', '(True or (d["mode"] ==', "[8] …not offered"),
    ("1.8.13's change is left", "    _acc_from_1813(deps, ndir)\n    if", "    if", "[8] a change 1.8.13"),
    ("a full disk ends the change", '        pend["step"] = frm\n', "", "[8] …also when the record"),
    ("tokens in the record", "if k not in _ACC_CREDS}}", "}}", "[8] the record holds"),
    ("the repairs run first", "    if not _held:\n        _seed_confirmed", "    if True:\n        _seed_confirmed", "[9] main()"),
    ("a Cancel is told as a failure", 'and not st.get("cancelled") and time.time()', 'and time.time()', "[4] why a change"),
    ("ufw: the new port waits for the confirmation", "        _netctl_wait(deps, _ufw_follow(deps), 15)", "        pass", "[10] the rule holds"),
    ("ufw: the old port stays open", "            _ufw_follow(Handler.deps)\n", "            pass\n", "[10] the rule holds"),
    ("ufw: a cancelled port stays open", '        LISTENERS.remove(pend["new"])\n        _ufw_follow(deps)', '        LISTENERS.remove(pend["new"])', "[10] cancelled, or"),
    ("ufw: a private console closes the servers' port", "if lid != _NODE_LID and not", 'if m["role"] == "none" and not', "[10] with private"),
    ("ufw: asked for at every start", "    if have != ports and (moved or (have and ports and ports < have)):", "    if moved or have is not None:", "[10] …and takes out"),
    ("ufw: the page's port stays shut", "_ufw_follow_sub(deps, turned_on=_subs_on)", "_ufw_follow_sub(deps)", "[10] the page's port"),
    ("ufw: the page's port opens at every save", "_ufw_follow_sub(deps, turned_on=_subs_on)", "_ufw_follow_sub(deps, turned_on=True)", "[10] the page's port"),
    ("ufw: a page behind a proxy is opened", "if on and bind and _SUB_LIVE_TLS and not _is_loopback(", "if on and bind and not _is_loopback(", "[10] the page's port"),
    ("ufw: the page's rule stays on the old port", "        _ufw_follow_sub(deps)\n        if alt:", "        if alt:", "[10] …it follows"),
    ("ufw: a move makes the page's rule", "    elif have is not None and have != want:", "    elif have != want:", "[10] …it follows"),
    ("ufw: the card is silent", "and port not in (_ufw_rule() or ())", "and False", "[10] no rule of"),
    ("a missing right is the proxy's fault", ' and err.errno == errno.EADDRINUSE else', " else", "[2] …the proxy is named"),
    ("ufw: an update moves the rule", "(moved or (have and ports and ports < have))", "(moved or have is not None)", "[10] an update"),
    ("ufw: plain HTTP is let in", "if tls or p in (have or ())}", "}", "[10] a panel in plain HTTP"),
    ("a new token does not reach the page", "if creds and _cert_needs_issue(", "if False and _cert_needs_issue(", "[11] a corrected token"),
    ("an IP's certificate is ordered", '("", "skip", "letsencrypt-ip"))', '("", "skip"))', "[11] a panel by IP"),
    ("docker: the page is not told of the new scheme", "if held is None and said and os.path.exists(_acc_path(deps)):", "if False:", "[11] docker: from a proxy"),
    ("ufw: a proxy here loses its port", "& (have or set())", "& set()", "[10] behind a proxy on this server"),
    ("the internal port stays in the address", '        _acc_save(deps, _acc_view(deps, {"panel": {"url": new}})["panel_settings"])\n', "", "[11] installed before 1.8.14"),
    ("a port that answers is taken out", "    if _probe_public_url(old, u.port):\n        return\n", "", "[11] …not where that port answers"),
    ("another panel's answer will do", 'or _APPLY["door"] != LISTENERS.primary()[0]:', "or False:", "[11] …not where that port answers"),
    ("a page's Save asks the panel", '"panel" in want\n', 'True\n', "[11] a Save for the page"),
    ("the installer's loopback is not in the settings", "and _is_loopback(BIND_HOST) and str(p.get(", "and False and str(p.get(", "[11] installed behind a proxy"),
    ("own TLS on loopback is written down", "and not TLS_CERT and _APPLY", "and _APPLY", "[11] …with its own TLS on loopback"),
    ("own TLS on loopback is moved", 'if host == str(was.get("host") or "0.0.0.0") == "0.0.0.0" and port == here[1]', "if False and port == here[1]", "[11] …with its own TLS on loopback"),
    ("a new certificate of the page is called a move of the panel", '"page_only": bool(pend.get("page_only")),', '"page_only": "panel" not in pend["want"],', "[11] the page's own files"),
    ("a restart forgets that the panel moved", '"step", "want", "page_only", "names"', '"step", "want", "names"', "[11] a page's change over a restart"),
    ("…or works it out again", '"page_only": bool(pend.get("page_only")),', '"page_only": not (d["bind"] or d["cert"] or d["flip"] or d["url_moved"]),', "[11] …the panel's own"),
    ("own files are asked for two names", "if same and old and not own else", "if same and old else", "[11] the owner's own"),
    ("a trial ends the proxy's certificate", 'own or (d["flip"] and', "own or (False and", "[11] a trial of own TLS"),
    ("a trial's order renews over a self-signed file", 'd["name"]) and not _cert_selfsigned(MANAGED_CERT)', 'd["name"])', "[11] …and stops its own"),
    ("the local port stays the node's", "                if got == _INTERNAL_LID:   ", "                if False:   ", "[11] onto the local node's port"),
    ("…and is not given back", '    if pend.get("inner"):', "    if False:", "[11] …and is the node's again"),
    ("the console's word for the proxy", '                if _APPLY["door"] == pend["old"]:', "                if False:", "[11] private access: a proxy"),
    ("no answer is not said", "if not answers and not pend.get(", "if False and not pend.get(", "[11] private access: a proxy"),
    ("no answer is in the way for good", 'pend["unseen"] = True', "pass", "[11] private access: a proxy"),
    ("a second click is a failure", 'if nonce and hmac.compare_digest(_APPLY.get("done") or "", nonce):', "if False:", "[11] the link opened twice"),
    ("the way back to a certificate that is gone", '(d["mode"] == ((live.get("tls") or {}).get("mode") or "") and _cert_covers(', "(_cert_covers(", "[11] no way back"),
    ("a page that failed is forgotten", 'for k in keys)\n    tls, creds =', 'for k in keys)\n    globals()["_SUB_HELD"] = None\n    tls, creds =', "[11] the page did not follow"),
    ("…by a restart", '{"held": held["tls"]}', "{}", "[11] …over a restart"),
    ("a page behind a proxy ends its certificate", "and not _is_ip(gone) and own_tls and not", "and not _is_ip(gone) and not", "[11] a page behind"),
    ("a page 1.8.13 had moved goes back", 'if was is not None and blk != "sub" and', "if was is not None and", "[11] a page that 1.8.13"),
    ("docker: a Cancel is told as a failure", '"names", "rid", "cancelled")', '"names", "rid")', "[11] docker: cancelled"),
    ("a used link signs in", '{"ok": True}      # the link', '{"ok": True, "saved": True}      # the link', "[11] the link opened twice"),
    ("the proxy to come is asked", ' and not (d["flip"] and port == d["old_port"])', "", "[11] private access: own TLS"),
    ("the old path is asked", 'port, base=d["base"])', "port)", "[11] private access: a new path"),
    ("the same token does nothing", ", typed or moved(", ", moved(", "[11] the same token"),
    ("own files change before the servers hear", 'if own and same and d["url_moved"]:', "if False:", "[11] …and the servers hear"),
    ("a start without a certificate shuts the page", "= is_ if held is None else held ", '= said != "reverse-proxy" if said else is_ ', "[10] a fresh install"),
    ("the page stays on the proxy's scheme", "if on and turned_on and _SUB_LIVE_TLS != ", "if False and _SUB_LIVE_TLS != ", "[10] subscriptions turned on after"),
    ("a page that is off is moved at every save", "if on and turned_on and _SUB_LIVE_TLS != ", "if turned_on and _SUB_LIVE_TLS != ", "[10] …never while they are off"),
    ("a confirmation forgets what the page runs", "if _SUB_LIVE_TLS is not None and _SUB_LIVE_TLS != _sub_wants_tls(deps):", "if False:", "[11] the panel restarted before"),
    ("…also of a page that is off", "if _SUB_LIVE_TLS is not None and _SUB_LIVE_TLS != _sub_wants_tls(deps):", "if page and _SUB_LIVE_TLS != _sub_wants_tls(deps):", "[10] …also after a restart"),
    ("the page's backup stays", "        if placed or want:  ", "        if placed:  ", "[11] …and the page's backup"),
    ("an old tab saves an address", 'if "access" in incoming:', 'if "acces" in incoming:', "[9] a tab"),
]

FAILS = []
if os.environ.get("SWG_AXS_TRACE"):
    import faulthandler; faulthandler.dump_traceback_later(int(os.environ["SWG_AXS_TRACE"]), exit=True)


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:1200]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


def perturb():
    one = os.environ.get("SWG_AXS_PLANT"); bad = 0; todo = [p for p in PLANTS if not one or one in p[0]]
    for name, old, new, must in todo:
        n = SRC.count(old)
        with tempfile.TemporaryDirectory(prefix="axs-p-") as d:
            f = os.path.join(d, "swg-panel-server"); open(f, "w", encoding="utf-8").write(SRC.replace(old, new))
            r = subprocess.run([sys.executable, os.path.abspath(__file__)], capture_output=True, text=True, timeout=900,
                               env={**os.environ, "SWG_AXS_PANEL": f, "SWG_AXS_ONLY": must[1:].split("]")[0], "SWG_AXS_QUICK": "1"})
        caught = n == 1 and "  FAIL " + must in r.stdout; bad += not caught
        print("  %s %s%s" % ("caught" if caught else "MISSED", name, "" if caught else "  (anchor ×%d, rc %d) %s" % (n, r.returncode, (r.stdout + r.stderr)[-600:])), flush=True)
    print("%d plants, %d caught" % (len(todo), len(todo) - bad))
    sys.exit(1 if bad else 0)


if "--perturb" in sys.argv:
    perturb()

SB = tempfile.mkdtemp(prefix="axs-")
atexit.register(shutil.rmtree, SB, True)
CODE = compile(re.sub(r"(?m)^(\w+ = )_detect_versions\(\)", r"\1{}", SRC.split("\nif __name__ ==")[0]), "swg-panel-server", "exec")      # loaded some hundred times


class Killed(BaseException):
    pass


class Clock:
    """time, with a sleep that costs nothing."""
    skew = 0.0
    def __getattr__(self, k): return getattr(time, k)
    def time(self): return time.time() + Clock.skew
    def sleep(self, s): Clock.skew += s


PORTS = iter(range(20000 + os.getpid() % 5000, 32000))      # below the kernel's own range, never the same one twice


def free_port():
    for p in PORTS:
        with socket.socket() as s, contextlib.suppress(OSError):
            s.bind(("127.0.0.1", p))
            return p


def cert(path, names):
    san = ",".join(("IP:" if re.match(r"^[\d.]+$", n) else "DNS:") + n for n in names)
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", "30",
                    "-subj", "/CN=" + names[0], "-addext", "subjectAltName=" + san, "-keyout", path[1], "-out", path[0]],
                   check=True, capture_output=True)


class Box:
    """One server: its files, its unit, its root helper. boot() starts a panel on it."""
    def __init__(self, url, port, mode="", sub=None, docker=False, base="", subs=True, console=None):
        self.dir = tempfile.mkdtemp(dir=SB)
        for d in ("netctl/queue", "netctl/status", "subs", "tls", "sub-tls"):
            os.makedirs(os.path.join(self.dir, d))
        self.p = lambda n: os.path.join(self.dir, n)
        self.docker, self.verbs, self.renews, self.fail, self.kill_at, self.n, self.M = docker, [], set(), {}, None, 0, None
        self.unit = {"host": self.bind(mode), "port": port, "base": base, "tls": mode not in ("", "skip")}
        self.files = {"panel": (self.p("tls/fullchain.pem"), self.p("tls/key.pem")), "sub": (self.p("sub-tls/fullchain.pem"), self.p("sub-tls/key.pem"))}
        host = re.sub(r"^https?://", "", url).split("/")[0].split(":")[0]
        if self.unit["tls"]:
            cert(self.files["panel"], [host]); self.renews.add(host)
        self.sub = sub or {"url": "", "host": "127.0.0.1", "port": free_port()}
        self.subunit = (self.sub["host"], self.sub["port"])
        self.write("settings.json", {"subscriptions": {"enabled": subs}, "access": {
            "panel": {"url": url, "host": self.bind(mode), "port": port, "base": base or "/", "local_port": 0}, "sub": self.sub,
            "tls": {"mode": mode, "email": "", "cf_token": "", "cf_origin_token": "", "cert_path": "", "key_path": "",
                    "sub_cert_path": "", "sub_key_path": ""}, "console": console or {"mode": "", "host": "127.0.0.1", "port": 0}}})
        self.write("nodes.json", {}); self.write("users.json", {"users": {}, "peers": {}})
        self.restarts = 0

    @staticmethod
    def bind(mode): return "127.0.0.1" if mode in ("", "skip") else "0.0.0.0"

    def write(self, n, obj):
        with open(self.p(n), "w") as f:
            f.write(json.dumps(obj, indent=2) + "\n")
    def raw(self, n):
        with contextlib.suppress(OSError):
            return open(self.p(n)).read()
    def js(self, n): return json.loads(self.raw(n) or "null")
    @property
    def acc(self): return self.js("settings.json")["access"]
    @property
    def rec(self): return self.js("panel-access-pending.json")

    def ufw(self, ports=None, svc="panel"):
        """swg's own ufw rule on this server: its ports, None without one. ports: set it ("none": gone)."""
        f = self.p("ufw/applications.d/swg-panel" + ("-sub" if svc == "sub" else ""))
        if ports is not None:
            os.makedirs(os.path.dirname(f), exist_ok=True); open(self.p("ufw/ufw.conf"), "w").write("# x\nENABLED=yes\nLOGLEVEL=low\n")
            if ports == "none":
                if os.path.exists(f): os.unlink(f)
            else: open(f, "w").write("[swg-panel]\ntitle=x\nports=%s/tcp\n" % ports)
        return open(f).read().split("ports=")[1].split("/")[0] if os.path.exists(f) else None

    def tick(self):
        """A write. The kill of [4] lands after the one numbered kill_at."""
        self.n += 1
        if self.kill_at is not None and self.n > self.kill_at:
            raise Killed()

    # the root helper: what each verb leaves on the server
    def helper(self, verb, a):
        self.verbs.append((verb, *a))
        if verb in self.fail:
            return False, self.fail[verb]
        f = self.files.get(a[0]) if a else None
        if verb == "set-listen":
            if a[0] == "panel": self.unit.update(host=a[1], port=int(a[2]))
            else: self.subunit = (a[1], int(a[2]))
        elif verb == "set-base": self.unit["base"] = a[1]
        elif verb == "set-cert-env": self.unit["tls"] = a[1] == "on"
        elif verb == "restart" and a[0] == "panel": self.restarts += 1
        elif verb == "backup-cert":
            for x in f:
                if os.path.exists(x): shutil.copy2(x, x + ".applyback")
        elif verb == "restore-cert":
            for x in f:
                if os.path.exists(x + ".applyback"): os.replace(x + ".applyback", x)
        elif verb == "clear-backup":
            for x in f:
                with contextlib.suppress(OSError): os.unlink(x + ".applyback")
        elif verb == "issue-cert":
            cert(f, a[1].split(",")); self.renews.add(a[1].split(",")[0])
        elif verb == "adopt-cert":                         # swg-netctl compares the name it is given as one name
            if a[4:] and a[4] not in self.cert_names(a[1]): return False, "that certificate does not cover %s" % a[4]
            shutil.copy2(a[1], f[0]); shutil.copy2(a[2], f[1])
        elif verb == "drop-cert": self.renews.discard(a[1])
        elif verb == "ufw-ports" and (self.ufw(svc=a[0]) is not None or a[2:]):   # only a rule that is there moves (swg-netctl's half: ufw_named_rules_selftest.py)
            self.ufw(a[1], a[0])
        return True, "done"

    def boot(self):
        self.stop()
        M = self.M = types.ModuleType("p"); M.__dict__.update({"__name__": "p", "__file__": os.path.abspath(PANEL)})
        with contextlib.redirect_stdout(open(os.devnull, "w")):
            exec(CODE, M.__dict__)
        M.log = lambda *a, **k: None; sys.excepthook = sys.__excepthook__
        M.IN_DOCKER = self.docker; M.PANEL_DECLARATIVE = False
        M.BIND_HOST, M.BIND_PORT, M.PANEL_BASE = self.unit["host"], self.unit["port"], self.unit["base"]
        M.MANAGED_CERT, M.MANAGED_KEY = self.files["panel"]
        M.TLS_CERT, M.TLS_KEY = self.files["panel"] if self.unit["tls"] else ("", "")
        M.SUB_CERT_PATH = self.files["sub"][0]
        M.time = Clock(); M.GATE_TIMEOUT = 3; M._UFW_DIR = self.p("ufw")
        self.jobs, self.timers, self.sent, answers = [], [], [], {}
        M._acc_timer = lambda secs, fn, *a: self.timers.append((fn, a))
        T = threading.Thread
        class Job(T):
            def start(j):
                if j.name.startswith("access-"): self.jobs.append(j)
                elif not j.name.startswith("listener-"): T.start(j)      # a listener only has to hold its port here
        M.threading = types.SimpleNamespace(**{k: getattr(threading, k) for k in dir(threading) if k[0] != "_"}); M.threading.Thread = Job
        class Timer(T):                                # noted, never run by itself
            def __init__(j, secs, fn, args=(), kwargs=None): T.__init__(j); j.function, j.args = fn, args
            def start(j): pass
            def cancel(j): pass
        M.threading.Timer = Timer
        M._probe_public_url = lambda *a, **k: True
        M._dns_resolves = lambda h: True
        aw, add = M.atomic_write, M.LISTENERS.add
        def private(host, port, *a, **k):             # a public bind is opened on loopback here, and noted as what was asked for
            lid = add("127.0.0.1", port, *a, **k); s = M.LISTENERS.get(lid); s._swg["host"] = host; s.shutdown = lambda: None; return lid
        M.LISTENERS.add = private
        def atomic_write(path, *a, **k): aw(path, *a, **k); self.tick()
        M.atomic_write = atomic_write
        def enqueue(deps, verb, args, rid=None):
            args = [str(x) for x in args]
            if not self.docker or verb not in ("flip", "revert-flip", "dryrun"):
                rid = rid or "r%d" % len(self.verbs)
                answers[rid] = self.helper(verb, args)
            else:
                rid = rid or M._netctl_rid(); self.verbs.append((verb, *args)); self.sent.append((rid, verb, args))
                answers[rid] = self.fail.get(verb) and (False, self.fail[verb]) or (True, "")
            self.tick()
            return rid
        M._netctl_enqueue = enqueue
        M._netctl_wait = lambda deps, rid, timeout=0: answers.get(rid, (False, "the root helper is not available"))
        ps = M.load_panel_settings(self.p("settings.json"))
        D = self.D = M.Handler.deps = {"nodes_path": self.p("nodes.json"), "roster_path": self.p("users.json"), "panel_settings_path": self.p("settings.json"),
                                       "panel_settings": ps, "sub_dir": self.p("subs"), "nodes": {}, "node_snaps": {}, "node_seen": {}, "now": lambda: int(time.time())}
        M._sub_seed(D)
        M.write_sub_serve(D)
        M._CONFIRMED_URL = M._compute_public_url(D)
        before = self.restarts
        held = M._acc_boot(D)
        M._host_as_bound(D)
        if M.TLS_CERT and os.path.exists(M.TLS_CERT + ".applyback"):
            M._netctl_enqueue(D, "restore-cert", ["panel"])
        if not held:
            M._seed_confirmed_url_at_boot(D)
        c = M.TLS_CERT or None
        M.LISTENERS.add(M.BIND_HOST, 0 if self.docker else M.BIND_PORT, c, M.TLS_KEY or None, primary=True)
        M._ensure_console_listener(D)
        M._acc_resume(D)
        M._ufw_follow(D, moved=False); M._ufw_follow_sub(D)
        if self.restarts > before:
            return self.boot()
        return M

    def run(self):
        """The change's own threads, in the order they were started."""
        while self.jobs:
            j = self.jobs.pop(0)
            j._target(*j._args, **j._kwargs)

    def stop(self):
        if self.M is not None:
            for lid in list(self.M.LISTENERS._by_id):
                self.M.LISTENERS.remove(lid)
        self.M = None

    def at(self, lid=None, host="", base=None):
        """The next request arrives on this listener, under this name and path."""
        R = self.M._REQ
        R.listener_id = lid; R.http_host = host; R.matched_base = self.M.PANEL_BASE if base is None else base

    def change(self, url=None, port=None, mode=None, sub=None, **tls):
        a = self.acc
        body = {"panel": {"url": a["panel"]["url"] if url is None else url, "host": self.bind(a["tls"]["mode"] if mode is None else mode), "port": port or a["panel"]["port"]},
                "sub": {**a["sub"], **(sub or {})}, "tls": {"mode": a["tls"]["mode"] if mode is None else mode, **tls}}
        return self.M._acc_apply(self.D, body)

    def confirm(self, right=True):
        p = self.M._APPLY["pending"]
        if p is None:
            return 0, {}
        d = p["d"]
        if right:
            self.at(p.get("new"), self.M._url_authority(d["url"]), d["base"])
        r = self.M._acc_confirm(self.D, {"nonce": p["nonce"]})
        if r[0] == 200: self.run()
        return r

    def listening(self): return sorted((s._swg["host"], s._swg["port"]) for s in self.M.LISTENERS._by_id.values())
    def cert_names(self, f=""):
        try: return sorted(v for _t, v in self.M.ssl._ssl._test_decode_cert(f or self.files["panel"][0]).get("subjectAltName", ()))
        except Exception: return []

    def whole(self):
        """Every place that names the panel's address says the same thing, and no change is left. '' or what is wrong."""
        a, M, bad = self.acc, self.M, []
        mode, p = a["tls"]["mode"], a["panel"]
        url = M._compute_public_url(self.D)
        if self.rec is not None or M._APPLY["pending"] is not None: bad.append("a record is left: %r" % (self.rec,))
        if self.D["panel_settings"]["access"] != M.load_panel_settings(self.p("settings.json"))["access"]: bad.append("memory and the file differ")
        if (self.js("panel-confirmed.json") or {}).get("url") != url: bad.append("confirmed %r, settings %r" % (self.js("panel-confirmed.json"), url))
        if (self.js("panel-confirmed.json") or {}).get("mode") != mode: bad.append("the confirmed type differs")
        if M._CONFIRMED_URL != url: bad.append("the nodes are told %r" % M._CONFIRMED_URL)
        if not self.docker:
            if (self.unit["host"], self.unit["port"]) != (p["host"], p["port"]): bad.append("unit %r, settings %r" % (self.unit, p))
            if self.unit["base"] != M.PANEL_BASE: bad.append("unit path %r, served %r" % (self.unit["base"], M.PANEL_BASE))
            if self.unit["tls"] != (mode not in ("", "skip")): bad.append("unit tls %r, type %r" % (self.unit["tls"], mode))
            if M.LISTENERS.primary()[1]._swg["port"] != p["port"]: bad.append("the main listener is another one")
        if M._url_host(url) and mode not in ("", "skip") and not self.docker and not M._cert_covers(self.files["panel"][0], M._url_host(url)):
            bad.append("the certificate names %s" % self.cert_names())
        s = self.js("subs/serve.json")["serve"]
        if (s["host"], s["port"]) != (a["sub"]["host"], a["sub"]["port"]): bad.append("serve.json %r, settings %r" % (s, a["sub"]))
        if self.subunit != (a["sub"]["host"], a["sub"]["port"]): bad.append("swg-sub's unit %r, settings %r" % (self.subunit, a["sub"]))
        return "; ".join(bad)


O, N = "https://old.example.org", "https://new.example.org"


def forms():
    """name -> (a box, the change)"""
    def direct(**k):
        p = free_port(); return Box(O + ":%d" % p, p, "selfsigned", **k)
    def proxied(**k):
        return Box(O + k.pop("path", ""), free_port(), "", base=k.pop("base", ""), **k)
    def port(b): q = free_port(); return b.change(url=O + ":%d" % q, port=q)
    def name_port(b): q = free_port(); return b.change(url=N + ":%d" % q, port=q)
    def name(b): return b.change(url=N + ":%d" % b.unit["port"])
    def path(b): return b.change(url=O + ":%d/swg" % b.unit["port"])
    def to_tls(b): q = free_port(); return b.change(url=O + ":%d" % q, port=q, mode="selfsigned")
    return {"listener": (direct, port), "listener + certificate": (direct, name_port), "certificate": (direct, name), "path": (direct, path),
            "proxy port": (proxied, lambda b: b.change(port=free_port())), "proxy name": (proxied, lambda b: b.change(url=N)),
            "proxy path + port": (proxied, lambda b: b.change(url=O + "/swg", port=free_port())),
            "proxy to direct": (proxied, to_tls), "direct to proxy": (direct, lambda b: b.change(url=O, port=free_port(), mode=""))}


def arm(b, change):
    r = change(b); b.run(); return r


def snap(b): return {"settings": b.raw("settings.json"), "confirmed": b.raw("panel-confirmed.json"), "unit": dict(b.unit), "listening": b.listening(),
                     "alt": b.M._ALT_BASE, "base": b.M.PANEL_BASE, "cert": b.cert_names() if b.unit["tls"] else "", "renews": set(b.renews), "serve": b.raw("subs/serve.json")}


# ── [1] confirmed ────────────────────────────────────────────────────────────────────────────────────
def s1():
    bad = {}
    for name, (mk, ch) in forms().items():
        b = mk(); b.boot(); was = b.acc["panel"]; first = b.raw("settings.json")
        code, obj = arm(b, ch)
        if code != 200 or b.rec is None: bad[name] = ("not armed", code, obj, b.M._APPLY["status"]); continue
        if b.raw("settings.json") != first: bad[name] = "the settings were written before the confirmation"; continue
        w = b.rec["want"]["panel"]
        code, obj = b.confirm()
        if code != 200 or b.whole() or b.acc["panel"]["url"] != w["url"] or b.acc["panel"]["port"] != w["port"] or b.acc["panel"] == was:
            bad[name] = (code, obj, b.whole()); continue
        b.boot()
        if b.whole() or b.acc["panel"]["url"] != w["url"]: bad[name] = ("after a restart", b.whole(), b.acc["panel"])
        b.stop()
    check("[1] each form, confirmed: the new address in the settings, the confirmed record, the unit and swg-sub's file — also after a restart", not bad, bad)

    b = forms()["listener + certificate"][0](); b.boot(); arm(b, forms()["listener + certificate"][1]); b.confirm()
    check("[1] a new certificate confirmed: the old name stops renewing, the backup is gone", b.renews == {"new.example.org"} and not os.path.exists(b.files["panel"][0] + ".applyback"), (b.renews, b.verbs))
    b = forms()["certificate"][0](); b.boot(); arm(b, forms()["certificate"][1]); both = b.cert_names(); b.confirm()
    check("[1] on the same bind the certificate names both addresses until the 3 minutes are over", both == ["new.example.org", "old.example.org"] and b.M._CERT_REISSUE["timer"] is not None, both)
    b.M._CERT_REISSUE["timer"].function(); b.M._cancel_cert_reissue()
    check("[1] …then the new name alone, and the old one stops renewing", b.cert_names() == ["new.example.org"] and b.renews == {"new.example.org"}, (b.cert_names(), b.renews))


# ── [2] every end that is not a confirmation ─────────────────────────────────────────────────────────
def s2():
    def late(b):
        [fn(*a) for fn, a in b.timers]; early = b.rec is not None; Clock.skew += 9999; [fn(*a) for fn, a in b.timers]
        if not early: check("[2] a timer that came too early drops nothing", False)
    ends = {"cancelled": lambda b: b.M._acc_cancel(b.D), "timed out": late, "restarted": lambda b: b.boot()}
    for end, do in ends.items():
        bad = {}
        for name, (mk, ch) in forms().items():
            if name.startswith("proxy ") and name != "proxy to direct" or name == "direct to proxy":
                if end != "cancelled": continue
            b = mk(); b.boot(); was = snap(b); arm(b, ch)
            if b.rec is None: bad[name] = "not armed"; continue
            do(b)
            if snap(b) != was or b.whole(): bad[name] = ({k: (was[k], v) for k, v in snap(b).items() if v != was[k]}, b.whole())
            b.stop()
        check("[2] %s: the settings file is byte-identical, the listeners, path, certificate and renewals are as before" % end, not bad, bad)
    bad = {}
    for name in ("listener", "proxy port", "proxy to direct"):
        mk, ch = forms()[name]; b = mk(); b.boot(); was = snap(b)
        real = b.M.LISTENERS.add
        def busy(*a, **k): raise OSError(98, "Address already in use")
        b.M.LISTENERS.add = busy; r = arm(b, ch); b.M.LISTENERS.add = real
        if snap(b) != was or b.whole() or (r[0] == 200 and b.M._APPLY["status"]["state"] != "failed"): bad[name] = (r, b.whole(), b.M._APPLY["status"])
        b.stop()
    check("[2] the port is taken: refused, and nothing is left behind", not bad, bad)
    b = forms()["proxy to direct"][0](); b.boot(); said = []
    for no in (OSError(98, "Address already in use"), PermissionError(13, "Permission denied")):
        def refuse(*a, **k): raise no
        b.M.LISTENERS.add = refuse; arm(b, forms()["proxy to direct"][1]); said.append("reverse proxy" in b.M._APPLY["status"]["message"]); Clock.skew += 999
    check("[2] …the proxy is named only when the port is taken, not when the right to it is missing", said == [True, False] and "Permission denied" in b.M._APPLY["status"]["message"], (said, b.M._APPLY["status"]))
    bad = {}
    for name in ("listener + certificate", "certificate"):
        mk, ch = forms()[name]; b = mk(); b.boot(); was = snap(b); b.fail["issue-cert"] = "the CA said no"; arm(b, ch)
        if snap(b) != was or b.whole() or b.M._APPLY["status"]["state"] != "failed": bad[name] = (snap(b), b.whole(), b.M._APPLY["status"])
        b.stop()
    check("[2] the certificate is refused: nothing is left behind, and the reason is said", not bad, bad)
    b = forms()["certificate"][0](); b.boot(); was = snap(b); forms()["certificate"][1](b); b.M._acc_cancel(b.D); b.run()
    check("[2] cancelled while the certificate is being ordered: the order opens nothing afterwards", snap(b) == was and not b.whole(), (b.whole(), b.listening()))
    bad = {}
    for name in ("certificate", "listener + certificate"):
        b = forms()[name][0](); b.boot(); was = snap(b); wait = b.M._netctl_wait
        def cancelled(deps, rid, timeout=0): b.M._netctl_wait = wait; b.M._acc_cancel(b.D); return wait(deps, rid)
        b.M._netctl_wait = cancelled; forms()[name][1](b); b.run()
        if snap(b) != was or b.whole() or os.path.exists(b.files["panel"][0] + ".applyback"): bad[name] = (b.verbs, b.listening(), b.whole())
        b.stop()
    check("[2] …or while it is waited for: the previous certificate wins, and nothing opens", not bad, bad)
    b = forms()["proxy to direct"][0](); b.boot(); ch = forms()["proxy to direct"][1]; arm(b, ch); b.M._acc_cancel(b.D); arm(b, ch); b.confirm()
    check("[2] a second try after a cancelled one orders again: its certificate renews", "old.example.org" in b.renews and not b.whole(), (b.renews, b.whole()))
    b = forms()["direct to proxy"][0](); b.boot(); q = free_port(); b.M.LOCAL_PORT = q; b.M._ensure_internal_listener(); was = b.listening()
    b.change(url=O, port=q, mode=""); b.M._acc_cancel(b.D)
    check("[2] a cancelled move behind a proxy keeps the local node's own port open", b.listening() == was, (b.listening(), was))


# ── [3] the proof ────────────────────────────────────────────────────────────────────────────────────
def s3():
    def refused(form, **at):
        b = forms()[form][0](); b.boot(); arm(b, forms()[form][1]); p = b.M._APPLY["pending"]; first = b.raw("settings.json")
        good = {"lid": p["new"], "host": b.M._url_authority(p["d"]["url"]), "base": p["d"]["base"]}
        b.at(**{**good, **{k: (p["old"] if v == "old" else v) for k, v in at.items()}})
        code, obj = b.confirm(right=False)
        ok = code == 409 and b.raw("settings.json") == first and b.rec is not None and b.unit["port"] == p["d"]["old_port"] and b.unit["base"] == p["d"]["old_base"]
        b.stop(); return ok
    check("[3] a new port is confirmed on the new listener only", refused("listener", lid="old") and refused("proxy port", lid="old"))
    check("[3] a new name is confirmed under that name only", refused("certificate", host="old.example.org") and refused("proxy name", host="old.example.org"))
    check("[3] a new path is confirmed under that path only", refused("path", base="") and refused("proxy path + port", base=""))
    b = forms()["proxy name"][0](); b.boot(); arm(b, forms()["proxy name"][1]); b.at(b.M._APPLY["pending"]["new"], "new.example.org")
    check("[3] a proxy that strips the port from Host is still believed about the name", b.confirm(right=False)[0] == 200)
    b = forms()["listener"][0](console={"mode": "own", "host": "127.0.0.1", "port": free_port()}); b.boot(); arm(b, forms()["listener"][1]); p = b.M._APPLY["pending"]
    b.at(p["new"], b.M._url_authority(p["d"]["url"])); no = b.confirm(right=False)[0]
    pub = b.M._acc_public(b.D); b.at(b.M._CONSOLE["lid"], "127.0.0.1"); yes = b.confirm(right=False)
    check("[3] private access: confirmed from the console, never from the public address", (no, yes[0]) == (409, 200) and pub["tunnel"] and not pub["open"] and not b.whole(), (no, yes, pub, b.whole()))
    b = forms()["listener"][0](); b.boot(); arm(b, forms()["listener"][1])
    check("[3] another number confirms nothing", b.M._acc_confirm(b.D, {"nonce": "0" * 24})[0] == 400 and b.rec is not None)


# ── [4] killed after each write ──────────────────────────────────────────────────────────────────────
def s4():
    def kill_all(name, end):
        """Kill the panel after its 1st, 2nd, … write of this change; each time a new one must end whole. -> (steps, what broke)"""
        out, k = {}, 0
        while k < 60:
            mk, ch = forms()[name]; b = mk(); b.boot(); url0 = b.acc["panel"]["url"]; b.n, b.kill_at = 0, k
            want = {}
            try:
                arm(b, ch); want = (b.rec or {}).get("want", {}).get("panel", {})
                end(b); done = True
            except Killed:
                done = False; want = want or (b.rec or {}).get("want", {}).get("panel", {})
            b.kill_at = None
            if not done:
                b.jobs = []; b.boot(); b.run()
                if (b.rec or {}).get("form") == "proxy": b.M._acc_cancel(b.D)
                w = b.whole()
                if w or b.acc["panel"]["url"] not in (url0, want.get("url", url0)): out[k] = (w, b.acc["panel"], b.verbs[-6:])
            b.stop()
            if done: return k, out
            k += 1
        return k, {"never finished": k}
    bad, steps = {}, {}
    for name in ("listener + certificate", "proxy to direct") if os.environ.get("SWG_AXS_QUICK") else forms():
        for end, do in (("confirm", lambda b: b.confirm()), ("cancel", lambda b: b.M._acc_cancel(b.D))):
            n, out = kill_all(name, do); steps[name + "/" + end] = n
            if out: bad[name + "/" + end] = out
    check("[4] killed after each write (%d places): the next start is whole, on the old address or the new one" % sum(steps.values()), not bad and min(steps.values()) >= 1, bad or steps)
    b = forms()["listener"][0](); b.boot(); arm(b, forms()["listener"][1]); w = b.rec["want"]["panel"]["url"]
    b.n, b.kill_at = 0, 0                                                  # after the record says "commit", before the settings
    with contextlib.suppress(Killed): b.confirm()
    b.kill_at = None; half = b.rec["step"], b.acc["panel"]["url"] != w; b.boot()
    check("[4] a confirmed change cut short is finished by the next start, with one restart", half == ("commit", True) and b.acc["panel"]["url"] == w and b.restarts == 1 and not b.whole(), (half, b.restarts, b.whole()))
    b = forms()["listener"][0](); b.boot(); arm(b, forms()["listener"][1]); b.M._acc_cancel(b.D); a = b.M._acc_last()
    arm(b, forms()["listener"][1]); b.M._acc_expire(b.D, b.M._APPLY["pending"]); early = b.M._acc_last()
    b.M._APPLY["pending"]["deadline"] = 1; b.M._acc_expire(b.D, b.M._APPLY["pending"]); c = b.M._acc_last()
    b.M._APPLY["status"]["at"] -= 901
    check("[4] why a change did not happen is told for a quarter of an hour, a Cancel is not", a is None and early is None and c and c["what"] == "panel"
          and c["error_key"] == "the new address was not confirmed in time" and b.M._acc_last() is None, (a, early, c, b.M._acc_last()))


# ── [5] behind a proxy it waits ──────────────────────────────────────────────────────────────────────
def s5():
    b = forms()["proxy path + port"][0](); b.boot(); arm(b, forms()["proxy path + port"][1]); two = b.listening(); u = dict(b.unit)
    b.boot(); again = (b.listening() == two, b.M._ALT_BASE == "/swg", b.unit == u, b.M._panel_url_next() == O + "/swg"); code, _ = b.confirm()
    check("[5] a proxy change goes on over a restart: both ports and paths answer, the unit still names the old port, then it is confirmed", all(again) and len(two) == 2 and code == 200 and not b.whole(), (again, code, b.whole()))
    b = forms()["proxy port"][0](); b.boot(); arm(b, forms()["proxy port"][1]); taken = b.rec["want"]["panel"]["port"]; b.stop()
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", taken)); s.listen(); b.boot()
        check("[5] …and is dropped, with the reason, when its port was taken meanwhile", b.rec is None and b.M._APPLY["status"]["state"] == "failed" and not b.whole(), (b.rec, b.M._APPLY["status"], b.whole()))


    b = forms()["proxy port"][0](); b.boot(); free = b.M._restore_waits(b.D); arm(b, forms()["proxy port"][1]); b.boot(); no = b.M._restore_waits(b.D) or {}; b.M._acc_cancel(b.D)
    check("[5] a restore from a backup waits for a proxy change, however long it waits", free is None and no.get("code") == "address", (free, no))


# ── [6] docker ───────────────────────────────────────────────────────────────────────────────────────
def s6():
    def dock():
        b = Box(O, 443, "", docker=True); b.boot(); b.change(url=N + ":8443", port=8443, mode="selfsigned"); Clock.skew += 30
        return b
    def answer(b, status, msg=""):
        n = "netctl/status/%s.json" % b.rec["rid"]; b.write(n, {"status": status, "message": msg}); os.utime(b.p(n), (b.M.time.time(),) * 2)
    def flipped(b):
        """The container the helper made: its own TLS, and the confirmed record the helper wrote ahead."""
        b.unit["tls"] = True; cert(b.files["panel"], ["new.example.org"]); b.write("panel-confirmed.json", {"url": N + ":8443", "mode": "selfsigned"}); b.boot()
    def unflipped(b, bless): b.unit["tls"] = False; open(b.p("panel-confirmed.json"), "w").write(bless); b.boot()
    def once(b, n=1):
        """n looks at the helper's answer."""
        j = b.jobs.pop(0); left = [n]; real = b.M.time.sleep
        class Stop(BaseException): pass
        def sleep(s):
            real(s); left[0] -= 1
            if left[0] <= 0: raise Stop()
        b.M.time.sleep = sleep
        try: j._target(*j._args)
        except Stop: b.jobs.insert(0, j)
        finally: del b.M.time.sleep
    b = dock(); bless = b.raw("panel-confirmed.json"); first = b.raw("settings.json"); b.write("panel-flip-revert.json", {"env": {}, "bless": None})
    r = b.M._acc_restart(b.D, {"nonce": b.rec["nonce"]}); sent = [v for _r, v, _a in b.sent]
    check("[6] the dry run, then the restart; the request's number is on disk; an earlier change's way back is gone", r[0] == 200 and r[1]["ok"] and sent == ["dryrun", "flip"] and b.rec["rid"] == b.sent[-1][0]
          and b.rec["step"] == "restart" and b.raw("panel-flip-revert.json") is None and b.raw("settings.json") == first, (r, sent, b.rec))
    flipped(b); told = b.M._panel_public_url(b.D), b.M._panel_url_next(); early = b.M._acc_confirm(b.D, {"nonce": b.rec["nonce"]})[0]
    check("[6] after the restart the nodes hear the old address and the new one", told == (O, N + ":8443"), told)
    check("[6] …the settings still name the old one, and no confirmation is taken before the helper's answer", early == 409 and b.raw("settings.json") == first, early)
    answer(b, "ok"); once(b); b.boot(); once(b); b.at(1, "old.example.org"); other = b.confirm(right=False)[0]; b.at(1, "new.example.org:8443"); code, obj = b.confirm(right=False)
    check("[6] the helper's ok, a second start inside the wait, then the confirmation on the new name", (other, code) == (409, 200) and b.acc["panel"]["url"] == N + ":8443" and not b.whole(), (other, code, obj, b.whole()))
    b = dock(); bless = b.raw("panel-confirmed.json"); first = b.raw("settings.json"); b.M._acc_restart(b.D, {"nonce": b.rec["nonce"]}); flipped(b); unflipped(b, bless)
    answer(b, "error", "the certificate could not be issued"); once(b)
    check("[6] the helper rolled it back: dropped, with its reason", b.rec is None and b.raw("settings.json") == first and b.M._APPLY["status"]["error_vars"]["v1"] == "the certificate could not be issued" and not b.whole(), (b.rec, b.M._APPLY["status"], b.whole()))
    bad = {}
    for how in ("silence", "no confirmation", "cancel"):
        b = dock(); bless = b.raw("panel-confirmed.json"); first = b.raw("settings.json"); b.M._acc_restart(b.D, {"nonce": b.rec["nonce"]}); flipped(b)
        if how != "silence": answer(b, "ok")
        if how == "cancel": once(b); b.M._acc_cancel(b.D)
        else:
            for _ in range(20):
                if b.rec["step"] == "back": break
                Clock.skew += 60; once(b)
        if b.rec["step"] != "back" or b.sent[-1][:2] != (b.rec["rid"], "revert-flip"): bad[how] = (b.rec, b.sent); continue
        unflipped(b, bless); held = b.rec["step"]; answer(b, "ok"); b.jobs = b.jobs[-1:]; once(b)
        if held != "back" or b.rec is not None or b.raw("settings.json") != first or b.whole(): bad[how] = (held, b.rec, b.whole())
    check("[6] the helper is silent, nobody confirms, or Cancel: back behind the restart, and dropped once the helper says so", not bad, bad)
    bad = {}
    for how in ("the dry run passes", "the dry run fails", "and saved again"):      # its 10 minutes end while the dry run is under way
        b = dock(); first = b.raw("settings.json"); wait = b.M._netctl_wait; nonce = b.rec["nonce"]
        if how == "the dry run fails": b.fail["dryrun"] = "port 8443 is already in use"
        def ends(deps, rid, timeout=0):
            b.M._netctl_wait = wait; Clock.skew += 9999; [fn(*a) for fn, a in b.timers]
            if how == "and saved again": b.change(url=N + ":8443", port=8443, mode="selfsigned")
            return wait(deps, rid)
        b.M._netctl_wait = ends; r = b.M._acc_restart(b.D, {"nonce": nonce}); st = b.M._APPLY["status"]
        if r[1]["ok"] or [v for _r, v, _a in b.sent] != ["dryrun"] or b.raw("settings.json") != first or st.get("failed") or \
                ((b.rec or {}).get("step"), st["state"]) != (("try", "review") if how == "and saved again" else (None, "reverted")): bad[how] = (r, b.sent, b.rec, st)
    check("[6] a change that ends during its dry run is not restarted into, nor is the one saved after it", not bad, bad)
    b = dock(); first = b.raw("settings.json"); b.fail["dryrun"] = "port 8443 is already in use"; r = b.M._acc_restart(b.D, {"nonce": b.rec["nonce"]})
    check("[6] a dry run that fails changes nothing and may be tried again", not r[1]["ok"] and b.rec["step"] == "try" and b.raw("settings.json") == first and b.M._acc_public(b.D)["failed"], (r, b.rec))
    b.M._acc_cancel(b.D); check("[6] …or cancelled", b.rec is None and not b.whole(), b.whole())


# ── [7] the subscription page, after the panel ───────────────────────────────────────────────────────
def s7():
    def with_page(fail=None):
        q = free_port(); b = forms()["listener + certificate"][0](sub={"url": "https://old.example.org:%d" % q, "host": "127.0.0.1", "port": q}); cert(b.files["sub"], ["old.example.org"])
        b.boot(); np, ns = free_port(), free_port()
        if fail: b.fail[fail] = "swg-sub did not stay up"
        b.change(url=N + ":%d" % np, port=np, sub={"url": N + ":%d" % ns, "port": ns}); b.run(); b.verbs.clear(); b.confirm(); return b, np, ns, q
    b, np, ns, q = with_page()
    order = [v for v in b.verbs if v[0] in ("set-listen", "restart")]
    check("[7] the page moves after the panel, and only then the settings name its address", [v[1] for v in order] == ["panel", "sub", "sub"] and b.acc["sub"]["port"] == ns and b.acc["panel"]["port"] == np and not b.whole(), (order, b.whole()))
    check("[7] …the page's old name stops renewing", ("drop-cert", "sub", "old.example.org") in b.verbs, b.verbs)
    b, np, ns, q = with_page("restart"); st = b.M._SUBAPPLY["status"]; sn = sorted(v for _t, v in b.M.ssl._ssl._test_decode_cert(b.files["sub"][0])["subjectAltName"])
    check("[7] a page that cannot move stays whole: address, unit, certificate; the panel stays confirmed; what was wanted is kept for another try",
          b.acc["panel"]["port"] == np and b.acc["sub"]["port"] == q and not b.whole() and sn == ["old.example.org"] and st["state"] == "failed" and st["want"]["port"] == ns, (b.whole(), sn, st))
    b = forms()["listener"][0](); b.boot(); s = free_port(); r = b.change(sub={"port": s, "url": O + ":%d" % s}); b.run()
    check("[7] the page alone moves at once: there is nothing to confirm", r[0] == 200 and r[1]["applied"] and b.acc["sub"]["port"] == s and not b.whole(), (r, b.whole()))


# ── [8] the way back, the update, a re-install, a full disk ──────────────────────────────────────────
def s8():
    bad = {}
    for name in ("listener", "certificate", "path", "direct to proxy"):
        mk, ch = forms()[name]; b = mk(); b.boot(); url0, port0 = b.acc["panel"]["url"], b.acc["panel"]["port"]; mode0 = b.acc["tls"]["mode"]; arm(b, ch); b.confirm()
        if not b.M._APPLY["undo"]: bad[name] = "not offered"; continue
        r = b.M._acc_cancel(b.D); b.run()
        if r[0] != 200 or (b.acc["panel"]["url"], b.acc["panel"]["port"], b.acc["tls"]["mode"]) != (url0, port0, mode0) or b.whole() or b.M._APPLY["undo"]: bad[name] = (r, b.acc["panel"], b.whole())
        b.stop()
    check("[8] within the 3 minutes a confirmed move is taken back, everywhere", not bad, bad)
    b = forms()["listener + certificate"][0](); b.boot(); arm(b, forms()["listener + certificate"][1]); b.confirm()
    check("[8] …not offered once the certificate no longer names the old address", b.M._APPLY["undo"] is None and b.M._acc_cancel(b.D)[0] == 400)
    b = forms()["listener"][0](); b.boot(); b.stop(); a = b.js("settings.json"); old = json.loads(json.dumps(a["access"])); a["access"]["panel"]["url"] = N; a["access"]["tls"]["mode"] = "letsencrypt"; b.write("settings.json", a)
    f = lambda x: {k + "." + j: x[k][j] for k, j in (("panel", "url"), ("panel", "host"), ("panel", "port"), ("sub", "url"), ("sub", "host"), ("sub", "port"), ("tls", "mode"))}
    b.write("panel-access-undo.json", {"before": f(old), "after": f(a["access"]), "ordered": ["new.example.org"]}); b.renews.add("new.example.org"); b.boot()
    check("[8] a change 1.8.13 had in flight is put back at the first start", b.acc["panel"]["url"] == old["panel"]["url"] and b.acc["tls"]["mode"] == "selfsigned" and "new.example.org" not in b.renews
          and b.raw("panel-access-undo.json") is None and not b.whole(), (b.acc, b.whole()))
    b = forms()["listener"][0](); b.boot(); arm(b, forms()["listener"][1]); b.stop(); q = free_port()
    r = subprocess.run(["bash", "-c", '. "$1"; seed_access_settings "$2"', "-", os.path.join(HERE, "..", "lib", "common.sh"), b.p("settings.json")], capture_output=True, text=True,
                       env={**os.environ, "PANEL_DOMAIN": "new.example.org", "PORT": str(q), "TLS_MODE": "selfsigned", "PROXIED": "no", "PANEL_BASE": ""})
    b.unit["port"] = q; cert(b.files["panel"], ["new.example.org"]); b.boot()
    check("[8] a re-install's new address stands at the first start, and a change that was being tried is over", b.acc["panel"]["url"] == N + ":%d" % q and not b.whole(), (b.acc["panel"], b.whole(), r.stderr[-300:]))
    b = forms()["listener"][0](); b.boot(); arm(b, forms()["listener"][1]); first = b.raw("settings.json"); real = b.M.save_critical
    def full(*a, **k): raise OSError(28, "No space left on device")
    b.M.save_critical = full; r = b.confirm(); b.M.save_critical = real
    check("[8] a full disk: told, nothing moved, and the confirmation can be repeated", r[0] == 500 and b.raw("settings.json") == first and b.rec["step"] == "try" and b.confirm()[0] == 200 and not b.whole(), (r, b.rec, b.whole()))
    b = forms()["listener"][0](); b.boot(); arm(b, forms()["listener"][1]); first = b.raw("settings.json"); real = b.M.save_critical, b.M.atomic_write
    def fuller(*a, **k): b.M.atomic_write = full; full()
    b.M.save_critical = fuller; r = b.confirm(); b.M.save_critical, b.M.atomic_write = real; again = b.confirm()
    check("[8] …also when the record itself can no longer be written", (r[0], again[0]) == (500, 200) and not b.whole(), (r, again, b.whole()))
    b = forms()["listener"][0](); b.boot(); r = b.change(email="a@example.org", url=O + ":%d" % b.unit["port"])
    check("[8] an e-mail or a token alone is stored at once and is no change of the address", r[0] == 200 and r[1]["applied"] and b.acc["tls"]["email"] == "a@example.org" and b.rec is None and not b.whole(), (r, b.whole()))
    b = forms()["listener"][0](); b.boot(); arm(b, forms()["listener"][1])
    check("[8] the record holds no token and no e-mail, and only the panel's user may read it", not set(b.rec["want"]["tls"]) & {"email", "cf_token", "cf_origin_token"} and os.stat(b.p("panel-access-pending.json")).st_mode & 0o777 == 0o600)
    open(b.p("panel-access-pending.json"), "w").write("{"); b.boot()
    check("[8] a record that cannot be read is dropped, and the panel starts", b.rec is None and not b.whole(), b.whole())


# ── [9] the source ───────────────────────────────────────────────────────────────────────────────────
def s9():
    tree = ast.parse(SRC); fns = {n.name: ast.get_source_segment(SRC, n) for n in tree.body if isinstance(n, ast.FunctionDef)}
    main = fns["main"]
    order = [main.find(x) for x in ("_held = _acc_boot(", 'TLS_CERT + ".applyback"', "if not _held and TLS_CERT", "if not _held:\n        _seed_confirmed_url_at_boot(", "LISTENERS.add(BIND_HOST", "_ensure_console_listener(", "_acc_resume(")]
    check("[9] main() asks for a change before any repair, and goes on with it once the listeners are up", -1 not in order and order == sorted(order), order)
    writers = sorted(n for n, t in fns.items() if any(re.match(r'\s+[\w\[\]". ]*\["access"\](\[[^\]=]+\])* = ', l) for l in t.split("\n")))
    check("[9] the settings' address is written by the commit, the console's confirm, the page and the start's repairs alone",
          set(writers) <= {"_acc_from_1813", "_console_save", "_reconcile_saved_ahead", "_record_sub_bind", "_tls_type_follow_address", "main", "load_panel_settings",
                               "_ps_full", "_restore_adapt"}, writers)
    check("[9] the old doors are gone", not re.search(r'"/api/access/(abandon|confirm-url|confirm-proxy|docker-commit|docker-revert)"', SRC))
    check("[9] a tab from before the update cannot save an address", '"access" in incoming' in fns["api"])


# ── [10] swg's own ufw rule follows ─────────────────────────────────────────────────────────────────
def s10():
    def grace(b):                                             # the 3 minutes are over
        for t in list(b.M._DROP_TIMERS.values()): t.function()
    def start(form, rule=True, **k):
        b = forms()[form][0](**k); old = b.unit["port"]
        if rule: b.ufw(str(old))
        b.boot(); b.verbs.clear(); arm(b, forms()[form][1]); return b, old, b.M._APPLY["pending"]["d"]["port"]
    two = lambda *p: ",".join(map(str, sorted(p)))
    b, old, new = start("listener"); a = b.ufw(), b.M._acc_public(b.D)["ufw"]; b.confirm(); c = b.ufw(); grace(b)
    check("[10] the rule holds both ports while a change is tried and through the 3 minutes, then the new one", a == (two(old, new), 0) and c == two(old, new) and b.ufw() == str(new), (old, new, a, c, b.ufw()))
    b, old, new = start("listener"); b.M._acc_cancel(b.D); a = b.ufw(); arm(b, forms()["listener"][1]); b.boot()
    check("[10] cancelled, or restarted into nothing: the old port alone", a == str(old) and b.ufw() == str(old) and not b.whole(), (old, a, b.ufw(), b.whole()))
    b, old, new = start("direct to proxy"); b.confirm(); a = b.ufw(); grace(b)
    check("[10] behind a proxy the rule goes, after the 3 minutes", a == str(old) and b.ufw() is None, (old, a, b.ufw()))
    b, old, new = start("listener", console={"mode": "own", "host": "127.0.0.1", "port": free_port()}); a = b.ufw(); b.M._acc_cancel(b.D)
    check("[10] with private access the public port keeps its rule: the servers use it", a == two(old, new) and b.ufw() == str(old), (old, new, a, b.ufw()))
    b, old, new = start("listener", rule=False); none = b.verbs[-1:], b.M._acc_public(b.D)["ufw"]
    b.ufw(str(old)); b.ufw("none"); on = b.M._acc_public(b.D)["ufw"]
    check("[10] no rule of swg's: the card names the port to allow where ufw is on, and nothing is asked for where there is no ufw", none[1] == 0 and not any(v[0] == "ufw-ports" for v in b.verbs) and on == new, (none, on, b.verbs))
    def page(form="listener", rule=None, subs=False, **s):
        q = free_port(); b = forms()[form][0](sub={"url": O + ":%d" % q, "host": "0.0.0.0", "port": q, **s}, subs=subs); b.ufw("none")
        if rule: b.ufw(rule if rule != "own" else str(q), "sub")
        b.boot(); b.D["fleet"] = {}; return b, q
    def turn(b, on): return b.M.api("POST", "/api/panel/settings", "", {"subscriptions": {"enabled": on}}, b.D)[0]
    def rule_(b): return b.ufw(svc="sub")
    seen = {}
    for name, kw in (("own TLS", {}), ("loopback", {"host": "127.0.0.1"}), ("proxy", {"form": "proxy port"})):
        b, q = page(**kw); a = rule_(b); r = turn(b, True); c = rule_(b); turn(b, True); n = len([v for v in b.verbs if v[:2] == ("ufw-ports", "sub")]); r2 = turn(b, False)
        seen[name] = a is None and r == r2 == 200 and (c, n) == ((str(q), 1) if name == "own TLS" else (None, 0)) and rule_(b) is None or (a, r, c, n, r2, rule_(b))
    check("[10] the page's port opens when subscriptions are turned on, once, and closes when they are turned off; not behind a proxy", all(v is True for v in seen.values()), seen)
    b, q = page(rule="own", subs=True); s = free_port(); b.change(sub={"port": s, "url": O + ":%d" % s}); b.run(); a = rule_(b); b.boot(); moved = a == rule_(b) == str(s)
    b, q = page(subs=True); c = rule_(b); s = free_port(); b.change(sub={"port": s, "url": O + ":%d" % s}); b.run()
    check("[10] …it follows the page, and an update or a move alone never makes it", moved and c is None and rule_(b) is None and not any(v[:2] == ("ufw-ports", "sub") for v in b.verbs), (a, s, c, b.verbs))
    b, q = page(rule="1", subs=True)
    check("[10] …a start moves a rule that is on another port", rule_(b) == str(q), (q, rule_(b)))
    b, q = page(); f = b.js("subs/serve.json"); f["serve"]["tls_mode"] = "reverse-proxy"; b.write("subs/serve.json", f); b.boot(); b.D["fleet"] = {}; r = turn(b, True)
    check("[10] a fresh install, whose first start had no certificate yet and told the page so: its port opens all the same", r == 200 and rule_(b) == str(q), (r, q, rule_(b)))
    b, q = page(form="proxy to direct"); arm(b, forms()["proxy to direct"][1]); got = b.confirm()[0]; turn(b, True); b.run(); c = b.js("subs/serve.json")["serve"]["tls_mode"]
    check("[10] subscriptions turned on after the panel left its proxy: the page follows it to TLS, and its port opens", (got, c, rule_(b)) == (200, "selfsigned", str(q)) and any(v[:2] == ("restart", "sub") for v in b.verbs), (got, c, q, rule_(b), b.verbs[-6:]))
    b, q = page(form="proxy to direct"); arm(b, forms()["proxy to direct"][1]); b.confirm(); b.verbs.clear(); turn(b, False); b.run()
    check("[10] …never while they are off, whatever is saved", not any(v[1:2] == ("sub",) for v in b.verbs), b.verbs)
    b.boot(); b.D["fleet"] = {}; b.verbs.clear(); turn(b, True); b.run(); c = b.js("subs/serve.json")
    check("[10] …also after a restart of the panel in between", (c["serve"]["tls_mode"], "held" in c, rule_(b)) == ("selfsigned", False, str(q)) and any(v[:2] == ("restart", "sub") for v in b.verbs), (c["serve"], q, rule_(b), b.verbs))
    b = forms()["listener"][0](); b.ufw("1"); b.boot(); a = b.ufw(); q = forms()["proxy port"][0](); q.ufw("443"); q.boot()
    check("[10] an update leaves the rule as it is: a port moved before it, a panel behind the owner's proxy", (a, q.ufw()) == ("1", "443") and not any(v[0] == "ufw-ports" for v in b.verbs + q.verbs), (a, q.ufw()))
    b = forms()["listener"][0](); b.ufw(two(b.unit["port"], 1)); b.boot(); n = len([v for v in b.verbs if v[0] == "ufw-ports"]); a = b.ufw(); b.boot()
    check("[10] …and takes out a port that a change left beside the panel's, once", a == str(b.unit["port"]) and n == 1 and len([v for v in b.verbs if v[0] == "ufw-ports"]) == 1, (a, b.verbs))
    b, old, new = start("direct to proxy"); pub = b.M._url_authority(b.M._APPLY["pending"]["d"]["url"]); b.confirm(); grace(b)
    b2 = forms()["direct to proxy"][0](); old2 = b2.unit["port"]; b2.boot(); b2.ufw(two(443, old2)); arm(b2, forms()["direct to proxy"][1]); b2.confirm(); grace(b2)
    b3 = forms()["listener"][0](); b3.ufw(b3.unit["port"]); b3.boot(); q = free_port()
    b3.M._acc_apply(b3.D, {"panel": {"url": O, "host": "0.0.0.0", "port": q}, "tls": {"mode": ""}}); b3.run(); a = b3.ufw(); b3.confirm(); grace(b3)
    check("[10] a panel in plain HTTP for a proxy on another machine: swg does not let the internet in on it", str(q) not in str(a) and b3.ufw() is None and b3.acc["panel"]["port"] == q, (a, b3.ufw(), q))
    check("[10] behind a proxy on this server the public address's port stays open", b.ufw() is None and b2.ufw() == "443", (pub, b.ufw(), b2.ufw()))


# ── [11] what a Save, a second click, a proxy and a restart meet ─────────────────────────────────────
def s11():
    def page(b, **k): s = free_port(); r = b.change(sub={"port": s, "url": O + ":%d" % s, **k}); b.run(); return r, s
    def edit(b, f): a = b.js("settings.json"); f(a["access"]); b.write("settings.json", a)
    # a container, or an old install, whose certificate order failed: the type is saved, the file is the placeholder
    b = forms()["listener"][0](); edit(b, lambda a: a["tls"].update(mode="letsencrypt")); b.boot(); r, s = page(b)
    check("[11] a Save for the page alone asks the panel nothing, whatever its certificate is", r[1].get("applied") and b.acc["sub"]["port"] == s and not any(v[:2] == ("issue-cert", "panel") for v in b.verbs), (r, b.verbs))
    b = forms()["proxy port"][0](); edit(b, lambda a: a["panel"].pop("host")); b.boot(); u = dict(b.unit); body = b.acc["panel"]
    s = free_port(); r1 = b.M._acc_apply(b.D, {"panel": body, "sub": {"port": s, "url": O + ":%d" % s}}); b.run()
    r2 = b.M._acc_apply(b.D, {"panel": {**body, "url": N}}); b.run(); got = b.confirm()[0]
    check("[11] installed behind a proxy no host is in the settings and the panel listens on loopback: they say so, and that is no move", body.get("host") == "127.0.0.1" and r1[1].get("applied") and b.acc["sub"]["port"] == s and r2[0] == got == 200 and b.unit == u and b.acc["panel"]["url"] == N, (r1, r2, got, b.unit))
    q = free_port(); b.change(port=q); b.run(); w = b.listening(); got = b.confirm()[0]
    check("[11] …and another internal port alone stays on loopback, waiting and confirmed", len(w) == 2 and {h for h, _p in w} == {"127.0.0.1"} and got == 200 and (b.unit["host"], b.unit["port"]) == ("127.0.0.1", q), (w, got, b.unit))
    def own_port(dead=True, here=True, busy=False, **k):
        q = free_port(); b = Box(O + ":%d/swg" % q, q, k.get("mode", ""), base="/swg"); b.boot(); asked = []
        def probe(url, port, **kw): asked.append(port); b.M._APPLY["door"] = b.M.LISTENERS.primary()[0] if port == 443 and here else None; return port == 443 or not dead
        b.M._probe_public_url = probe; b.M._APPLY["pending"] = {"step": "try"} if busy else None; b.M._own_port_out(b.D, wait=0); b.M._APPLY["pending"] = None
        out = (b.acc["panel"]["url"], b.M._panel_public_url(b.D)); ev = [e for e in b.M.ev_read(b.D["roster_path"], 20) if "internal port" in str(e)]
        b.boot(); return [x == O + "/swg" for x in out + (b.M._panel_public_url(b.D),)], asked, ev
    got = own_port()
    check("[11] installed before 1.8.14 behind a proxy: the internal port is taken out of the public address, for nodes and over a restart", got[0] == [True] * 3 and got[1][-1] == 443 and len(got[2]) == 1, got)
    got = [own_port(dead=False), own_port(here=False), own_port(busy=True), own_port(mode="selfsigned")]
    check("[11] …not where that port answers, where another panel does, while a change waits, or with TLS of its own", [g[0] for g in got] == [[False] * 3] * 4 and got[3][1] == [], got)
    b = forms()["listener"][0](); edit(b, lambda a: a["panel"].pop("host")); b.boot()
    check("[11] …a panel that listens on every address is left as it is", "host" not in b.acc["panel"], b.acc["panel"])
    b = forms()["certificate"][0](); edit(b, lambda a: a["panel"].pop("host")); b.unit["host"] = "127.0.0.1"; b.boot(); h, body = b.acc["panel"].get("host"), b.acc["panel"]
    d = b.M._acc_plan(b.D, {"panel": {**body, "host": "0.0.0.0"}, "tls": dict(b.acc["tls"])})
    check("[11] …with its own TLS on loopback nothing is written, and a Save of another field is no move of the listener", h is None and b.unit["tls"] and d["bind"] is False, (h, b.unit, d))
    own = lambda b, *names: (cert((b.p("own.pem"), b.p("own.key")), list(names)), {"cert_path": b.p("own.pem"), "key_path": b.p("own.key")})[1]
    b = forms()["certificate"][0](); b.boot(); q = b.unit["port"]; slept, real = [], Clock.sleep; Clock.sleep = lambda c, s: (slept.append(s), real(c, s))[1]
    b.M._acc_apply(b.D, {"panel": {"url": N + ":%d" % q, "host": "0.0.0.0", "port": q}, "tls": {"mode": "skip", **own(b, "new.example.org")}}); b.run(); Clock.sleep = real; got = b.confirm()[0]
    check("[11] the owner's own files on the same port: asked whether they name the new address, not the old one too", got == 200 and b.cert_names() == ["new.example.org"], (got, b.M._APPLY["status"], b.verbs))
    check("[11] …and the servers hear of the new address before the certificate changes", b.M.DOCKER_ARM_S in slept, slept)
    b = forms()["certificate"][0](); b.boot(); b.run = lambda: None; said = []
    for kw in ({"sub_cert_path": b.p("own.pem"), "sub_key_path": b.p("own.key")}, {"sub": {"port": free_port()}}):
        b.change(**kw); c = b.M._acc_public(b.D) or {}; said.append((c.get("page_only"), c.get("page_cert"))); b.M._APPLY["pending"] = None
    check("[11] the page's own files changed: the card speaks of the page's certificate, and of its move when it moves", said == [(True, True), (True, False)], said)
    said = {}
    b = forms()["certificate"][0](); b.boot(); b.change(sub_cert_path=b.p("own.pem"), sub_key_path=b.p("own.key")); a = b.rec["step"]; b.boot(); said["page"] = a, (b.M._acc_public(b.D) or {}).get("page_only")
    q = free_port(); b = forms()["listener"][0](); b.boot(); b.change(url=O + ":%d" % q, port=q, sub={"port": free_port()}); b.run(); d = b.M._APPLY["pending"]["d"]
    b.at(b.M._APPLY["pending"]["new"], b.M._url_authority(d["url"]), d["base"]); b.M._acc_confirm(b.D, {"nonce": b.rec["nonce"]}); a = b.rec["step"]; b.boot(); said["both"] = a, (b.M._acc_public(b.D) or {}).get("page_only")
    b = Box(O, 443, "selfsigned", docker=True); b.boot(); b.change(mode="letsencrypt", email="a@example.org"); Clock.skew += 30; b.M._acc_restart(b.D, {"nonce": b.rec["nonce"]})
    a = b.rec["step"], b.M._acc_public(b.D)["page_only"]; b.M._cert_selfsigned = lambda f: False; new = b.M._acc_plan
    b.M._acc_plan = lambda deps, want: {**new(deps, want), "cert": False}; b.M._acc_resume(b.D); said["container"] = a, b.M._acc_public(b.D)["page_only"]
    check("[11] a page's change over a restart is still the page's alone", said["page"] == ("page", True), said)
    check("[11] …the panel's own is still the panel's: moved with the page, or a container back with its new certificate", said["both"] == ("page", False) and said["container"] == (("restart", False), False), said)
    b = forms()["proxy to direct"][0](); b.renews.add("old.example.org"); cert(b.files["panel"], ["old.example.org"]); b.boot(); b.M._cert_selfsigned = lambda f: False; arm(b, forms()["proxy to direct"][1]); b.M._acc_cancel(b.D)
    check("[11] a trial of own TLS leaves the certificate the proxy serves renewing", "old.example.org" in b.renews and not b.whole(), (b.renews, b.verbs))
    b = forms()["proxy to direct"][0](); cert(b.files["panel"], ["old.example.org"]); b.boot(); q = free_port(); b.change(url=O + ":%d" % q, port=q, mode="letsencrypt", email="a@example.org"); b.run(); on = "old.example.org" in b.renews; b.M._acc_cancel(b.D); b.run()
    check("[11] …and stops its own order's renewal where the proxy serves a self-signed one", on and not b.renews and not b.whole(), (on, b.renews, b.verbs))
    b = forms()["direct to proxy"][0](); q = free_port(); b.boot(); b.M.LOCAL_PORT = q; b.M._ensure_internal_listener(); lid = b.M._INTERNAL_LID
    b.change(url=O + "/swg", port=q, mode=""); b.at(lid); seen = b.M.strip_base("/swg/x"); b.M._acc_cancel(b.D); back = b.M._INTERNAL_LID
    check("[11] onto the local node's port, under a path: the new address answers there while the change waits", seen == "/x", seen)
    check("[11] …and is the node's again after a Cancel", back == lid, (back, lid))
    b = Box(O, free_port(), "", console={"mode": "own", "host": "127.0.0.1", "port": free_port()}); b.boot(); arm(b, forms()["proxy port"][1]); p = b.M._APPLY["pending"]; got = []
    for door in (p["old"], None, None):
        b.M._probe_public_url = lambda *a, d=door, **k: b.M._APPLY.update(door=d) or d is not None; b.at(b.M._CONSOLE["lid"]); r = b.confirm(right=False); got.append(r[1].get("code") or r[0])
    check("[11] private access: a proxy that still leads to the old port is found out, one that gives no answer is said once and then not in the way", got == ["proxy_not_switched", "no_answer", 200], got)
    def tunnel(url, port, mode, new, **k):
        b = Box(url, port, mode, console={"mode": "own", "host": "127.0.0.1", "port": free_port()}, **k); b.boot(); b.change(url=new, port=free_port(), mode=""); b.run(); asked = []
        b.M._probe_public_url = lambda *a, base=None, **k: (asked.append(base), b.M._APPLY.update(door=b.M._APPLY["pending"]["old"])); b.at(b.M._CONSOLE["lid"]); return b.confirm(right=False)[0], asked
    q = free_port(); got = tunnel(O + ":%d" % q, q, "selfsigned", O + ":%d" % q)
    check("[11] private access: own TLS gives its port to a proxy: nobody else can answer there yet, so it is not asked", got == (200, []), got)
    got = tunnel(O + "/swg", free_port(), "", O + "/panel", base="/swg")
    check("[11] private access: a new path is asked for under that path", got == (409, ["/panel"]), got)
    b = forms()["listener"][0](); b.boot(); arm(b, forms()["listener"][1]); n = b.rec["nonce"]; first = b.confirm()[0]; again = b.M._acc_confirm(b.D, {"nonce": n}); other = b.M._acc_confirm(b.D, {"nonce": "x"})[0]
    check("[11] the link opened twice: the second one is told it is done, and signs nobody in", (first, again[0], other) == (200, 200, 400) and again[1].get("ok") and "saved" not in again[1], (first, again, other))
    b = forms()["listener"][0](); b.boot(); q = free_port(); b.change(url=O + ":%d" % q, port=q, mode="letsencrypt", email="a@example.org"); b.run(); got = b.confirm()[0]
    check("[11] no way back to a type whose certificate was replaced", got == 200 and b.M._APPLY["undo"] is None, (got, b.M._APPLY["undo"]))
    q = free_port(); b = forms()["direct to proxy"][0](sub={"url": "https://page.example.org:%d" % q, "host": "0.0.0.0", "port": q}); cert(b.files["sub"], ["page.example.org"]); b.boot(); b.fail["restart"] = "swg-sub did not stay up"
    b.change(url=O, port=free_port(), mode="", sub={"port": free_port()}); b.run(); b.confirm(); a = b.js("subs/serve.json")["serve"]["tls_mode"]; b.boot(); c = b.js("subs/serve.json")["serve"]
    check("[11] …over a restart too: a page left where it was keeps its scheme, and the links work", a != "reverse-proxy" and c["tls_mode"] != "reverse-proxy" and c["port"] == q, (a, c))
    q = free_port(); e = forms()["proxy to direct"][0](sub={"url": "https://page.example.org:%d" % q, "host": "0.0.0.0", "port": q}); cert(e.files["sub"], ["page.example.org"]); e.boot(); arm(e, forms()["proxy to direct"][1]); e.run = lambda: None; e.confirm(); del e.run      # stopped before the page's own move
    shutil.copy2(e.files["sub"][0], e.files["sub"][0] + ".applyback"); step = e.rec["step"]; e.verbs.clear(); e.boot(); e.run(); c = e.js("subs/serve.json")
    check("[11] the panel restarted before the page has followed it to TLS: the page is restarted, not told to read again", step == "page" and e.rec is None and (c["serve"]["tls_mode"], "held" in c) == ("selfsigned", False) and any(v[:2] == ("restart", "sub") for v in e.verbs), (step, e.rec, c["serve"], e.verbs))
    check("[11] …and the page's backup, which would stop its renewals, is gone", not os.path.exists(e.files["sub"][0] + ".applyback"), e.verbs)
    b.fail.clear(); n = len(b.verbs); r = b.change(); b.run(); c = b.js("subs/serve.json")
    check("[11] the page did not follow a change of the type: the next try moves it, with nothing else to change", r[0] == 200 and c["serve"]["tls_mode"] == "reverse-proxy" and "held" not in c and b.M._SUB_HELD is None
          and any(v[:2] == ("restart", "sub") for v in b.verbs[n:]), (r, c, b.verbs[n:]))
    b = Box(O, free_port(), "", sub={"url": "https://page.example.org", "host": "127.0.0.1", "port": free_port()}); b.renews.add("page.example.org"); b.boot(); r = b.change(sub={"url": "https://links.example.org"}); b.run()
    check("[11] a page behind the owner's proxy gets another name: the certificate of the old one is the owner's", b.acc["sub"]["url"] == "https://links.example.org" and "page.example.org" in b.renews, (r, b.verbs))
    b = forms()["listener"][0](); b.boot(); b.stop(); now = b.acc["sub"]
    b.write("panel-access-undo.json", {"before": {"sub.url": "", "sub.host": "127.0.0.1", "sub.port": 1}, "after": {"sub.url": now["url"], "sub.host": now["host"], "sub.port": now["port"]}, "ordered": []}); b.boot()
    check("[11] a page that 1.8.13 had moved stays where it is", all(b.acc["sub"][k] == now[k] for k in now) and not b.whole(), (b.acc["sub"], now))
    b = Box(O, 443, "", docker=True); b.boot(); b.change(url=N + ":8443", port=8443, mode="selfsigned"); Clock.skew += 30; b.M._acc_restart(b.D, {"nonce": b.rec["nonce"]}); b.M._acc_cancel(b.D); b.boot()
    check("[11] docker: cancelled, and the container that comes back still knows it was", b.rec["step"] == "back" and b.M._APPLY["pending"].get("cancelled") is True, b.rec)
    b = Box(O, 443, "", docker=True, sub={"url": "https://page.example.org:8444", "host": "0.0.0.0", "port": 8444}); b.boot(); b.change(url=N + ":8443", port=8443, mode="selfsigned"); Clock.skew += 30; b.M._acc_restart(b.D, {"nonce": b.rec["nonce"]})
    b.unit["tls"] = True; cert(b.files["panel"], ["new.example.org"]); b.boot(); b.boot(); a = b.M._SUB_LIVE_TLS; w = b.js("subs/serve.json")["serve"]["tls_mode"]
    check("[11] docker: from a proxy to own TLS, the panel's new container knows that the page's one is still on HTTP", a is False and w == "reverse-proxy" and b.rec["want"].get("sub"), (a, w, b.rec))
    b = forms()["listener"][0](); edit(b, lambda a: (a["tls"].update(mode="cloudflare", cf_token="old"), a["sub"].update(url="https://page.example.org:8444"))); b.boot(); a = b.M._acc_want(b.D, {**b.acc, "tls": {**b.acc["tls"], "cf_token": "new"}}); c = b.M._acc_want(b.D, b.acc)
    check("[11] a corrected token goes to the page's certificate as well", "sub" in a and "panel" in a and "sub" not in c, (a, c))
    b = forms()["listener"][0](); edit(b, lambda a: a["tls"].update(mode="cloudflare", cf_token="T")); b.boot(); asks = []
    for t in ("", "T"): b.verbs.clear(); b.M._acc_apply(b.D, {"tls": {"mode": "cloudflare", "cf_token": t}}); b.run(); asks.append(any(v[:2] == ("issue-cert", "panel") for v in b.verbs))
    check("[11] the same token typed once more is another try: its rights may be right now", asks == [False, True], (asks, b.verbs))
    b = Box("https://192.0.2.7", free_port(), ""); cert(b.files["panel"], ["192.0.2.7"]); b.boot()
    b.M._cert_needs_issue = lambda f, name, mode: False; q = free_port(); a = b.M._acc_plan(b.D, {"panel": {"url": "https://192.0.2.7:%d" % q, "host": "0.0.0.0", "port": q}, "tls": {"mode": "letsencrypt-ip"}})
    check("[11] a panel by IP takes the certificate that is there: the helper cannot order one", a["https"] and a["flip"] and not a["cert"], a)
    # a re-install behind a proxy: PORT is the internal one
    def seed(b, dom, port):
        subprocess.run(["bash", "-c", '. "$1"; seed_access_settings "$2"', "-", os.path.join(HERE, "..", "lib", "common.sh"), b.p("settings.json")], capture_output=True,
                       env={**os.environ, "PANEL_DOMAIN": dom, "PORT": str(port), "TLS_MODE": "letsencrypt", "PROXIED": "yes", "PANEL_BASE": ""}); return b.acc["panel"]["url"]
    b = forms()["proxy port"][0](); b.write("subs/serve.json", {"enabled": True, "serve": {}, "held": True}); got = seed(b, "old.example.org", 8088), seed(b, "new.example.org", 8088)
    check("[11] …and holds the page on no earlier scheme", b.js("subs/serve.json") == {"enabled": True, "serve": {}}, b.js("subs/serve.json"))
    check("[11] a re-install behind a proxy keeps the address the owner set, and takes a new name", got == (O, N), got)


for n, run in enumerate((s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11), 1):
    if os.environ.get("SWG_AXS_ONLY", str(n)) == str(n):
        run()

if FAILS:
    print("%d FAILED" % len(FAILS)); sys.exit(1)
print("all passed")
