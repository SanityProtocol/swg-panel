#!/usr/bin/env python3
"""Self-test — a panel no CSQTT app was paired with answers as it did before there was an app API (1.8.12 item 27).

The claim: with no app record, every existing route, /api/state (no `apps` key), a sync reply, the Settings save,
/api/v1/*, /metrics and every 401 carry the same bytes; and a panel whose last app was revoked is back to them.

  [1] (always) the same panel before the first pairing and after its last app was revoked: /api/state, a sync reply, the
      read-only API and the 401s alike — and WITH an app paired, /api/state differs by the `apps` list and nothing else
  [2] (with SWG_APP_BASE=<commit>) the same requests against that commit's swg-panel-server, on an identical state:
      alike, byte for byte, except what two runs of ONE build already differ by (measured here, not listed by hand:
      clocks, the instance id) — and the app's own routes, which that commit answers 401 with no `panel` in it (how
      the app tells an older panel from a revoked access)

Run: python3 tests/app_api_unchanged_selftest.py                     (0 = pass)
     SWG_APP_BASE=<commit> python3 tests/app_api_unchanged_selftest.py   also [2] (needs git and the commit)
     --perturb   an app is left paired where none should be: the comparison must see it
"""
import base64, gzip, hashlib, http.client, json, os, re, shutil, socket, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PANEL = os.path.join(ROOT, "swg-panel-server")
BASE = os.environ.get("SWG_APP_BASE") or ""
PERTURB = "--perturb" in sys.argv
FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:1200]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


TMP = tempfile.mkdtemp(prefix="appsame-")
USER, PW = "adm", "correct horse battery"
# ⚠️ NO NETWORK FROM THESE PANELS. A panel fills several fields of /api/state from the internet in the background (the
# newest published version, each client app's release) — whenever the answer happens to arrive, so two panels, or one
# panel asked twice, differed by them at random (seen 2026-11-28: turn_catalog/clients/…/platforms). Every outbound
# fetch is pointed at a closed local port and fails at once; the panels' own loopback calls stay direct.
ENV = {**{k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy", "no_proxy")},
       "http_proxy": "http://127.0.0.1:9", "https_proxy": "http://127.0.0.1:9", "HTTP_PROXY": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9",
       "no_proxy": "127.0.0.1,localhost", "NO_PROXY": "127.0.0.1,localhost"}
NTOK = "node-token-of-the-fixture-0001"
RO = "swgp_" + "ab" * 24
SALT = b"0123456789abcdef"
SNAP = {"hostname": "box", "generated_at": 1790000000, "noded_version": "t", "kind": "bare", "turn_manage": True, "csqtt_lines": ["2.1", "2.5"],
        "interfaces": {"wg1": {"meta": {"listen_port": 51820, "subnet": "10.8.0.0/24", "type": "wg"}, "peers": []}}}


class Panel:
    """One panel over a FIXED state: the same ids, tokens, salts and stamps whichever build serves it."""

    def __init__(self, tag, src):
        self.d = os.path.join(TMP, tag)
        self.state = os.path.join(self.d, "state"); os.makedirs(self.state)
        self.stats = os.path.join(self.d, "stats"); os.makedirs(self.stats)
        pb = lambda s: "pbkdf2_sha256$1000$%s$%s" % (base64.b64encode(SALT).decode(), base64.b64encode(hashlib.pbkdf2_hmac("sha256", s.encode(), SALT, 1000)).decode())
        json.dump({"n1": {"id": "n1", "name": "box1", "links": {}, "ifaces": {}, "endpoint_host": "203.0.113.9", "created": 1790000000, "stats_file": "stats-n1.json",
                          "color": {"dark": "#34d399", "light": "#12A46B"}, "token_hash": pb(NTOK), "token_sha": hashlib.sha256(NTOK.encode()).hexdigest()}},
                  open(os.path.join(self.state, "nodes.json"), "w"))
        json.dump({"users": {"u1": {"id": "u1", "name": "Ann", "tag": "", "note": "", "created_at": 1790000000, "modified_at": 1790000000}}, "peers": {}, "groups": {}},
                  open(os.path.join(self.state, "users.json"), "w"))
        json.dump({"api": {"enabled": True, "webhooks": [], "tokens": [{"id": "t1", "label": "grafana", "created": 1790000000,
                                                                        "hash": hashlib.sha256(("swg-api\x00" + RO).encode()).hexdigest()}]}},
                  open(os.path.join(self.state, "panel-settings.json"), "w"))
        open(os.path.join(self.state, "session.key"), "wb").write(base64.b64encode(b"k" * 48))
        os.chmod(os.path.join(self.state, "session.key"), 0o600)
        with open(os.path.join(self.d, "auth"), "w") as f:
            f.write("%s:%s\n" % (USER, pb(PW)))
        fleet = os.path.join(self.d, "fleet.json")
        json.dump({"nodes_path": os.path.join(self.state, "nodes.json"), "roster_path": os.path.join(self.state, "users.json"), "stats_dir": self.stats}, open(fleet, "w"))
        s = socket.socket(); s.bind(("127.0.0.1", 0)); self.port = s.getsockname()[1]; s.close()
        self.lg = open(os.path.join(self.d, "panel.log"), "w+")
        self.p = subprocess.Popen([sys.executable, src], stdout=self.lg, stderr=subprocess.STDOUT,
                                  env={**ENV, "SWG_PANEL_FLEET": fleet, "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1", "SWG_PANEL_PORT": str(self.port),
                                       "SWG_PANEL_AUTH": os.path.join(self.d, "auth"), "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "", "SWG_PANEL_STATE_TTL": "0",
                                       "SWG_NO_REEXEC": "1"})
        for _ in range(400):
            try:
                if self.req("GET", "/healthz")[0] == 200:
                    break
            except OSError:
                pass
            if self.p.poll() is not None:
                raise RuntimeError("the panel exited: " + open(self.lg.name).read()[-3000:])
            time.sleep(0.05)
        st, _b, hdr = self.req("POST", "/api/login", {"username": USER, "password": PW})
        self.cookie = re.match(r"\s*(swgsess=[^;]+)", hdr.get("set-cookie") or "").group(1)

    def stop(self):
        if self.p.poll() is None:
            self.p.terminate()
            try:
                self.p.wait(8)
            except subprocess.TimeoutExpired:
                self.p.kill()

    def req(self, method, path, data=None, token=None, cookie=False):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        h = {"Content-Type": "application/json"}
        if token:
            h["Authorization"] = "Bearer " + token
        if cookie:
            h["Cookie"] = self.cookie
        c.request(method, path, body=json.dumps(data).encode() if data is not None else None, headers=h)
        r = c.getresponse()
        out = r.read()
        if r.getheader("Content-Encoding") == "gzip":
            out = gzip.decompress(out)
        hdr = {k.lower(): v for k, v in r.getheaders()}
        c.close()
        return r.status, out, hdr

    def take(self):
        """The answers the claim is about, in one fixed order: (name, status, content type, body)."""
        rows = []
        for name, method, path, data, tok, ck in (
                ("healthz", "GET", "/healthz", None, None, False),
                ("sync", "POST", "/api/node/sync", {"snapshot": SNAP}, NTOK, False),
                ("whoami", "GET", "/api/node/whoami", None, NTOK, False),
                ("state", "GET", "/api/state", None, None, True),
                ("fleet", "GET", "/api/fleet", None, None, True),
                ("settings save", "POST", "/api/panel/settings", {"turn_enabled": True}, None, True),
                ("state after the save", "GET", "/api/state", None, None, True),
                ("v1 servers", "GET", "/api/v1/servers", None, RO, False),
                ("v1 summary", "GET", "/api/v1/summary", None, RO, False),
                ("v1 health", "GET", "/api/v1/health", None, None, False),
                ("metrics", "GET", "/metrics", None, RO, False),
                ("401 state", "GET", "/api/state", None, None, False),
                ("401 a mutation", "POST", "/api/peers/create", {"targets": []}, None, False),
                ("401 v1", "GET", "/api/v1/servers", None, None, False),
                ("401 a node route", "GET", "/api/node/whoami", None, None, False),
                ("404", "GET", "/api/nope", None, None, True)):
            st, body, hdr = self.req(method, path, data, tok, ck)
            rows.append((name, st, hdr.get("content-type", ""), body))
        return rows

    def code(self):
        return json.loads(self.req("POST", "/api/integrations/app-code", {}, cookie=True)[1])["data"]["code"]

    def pair(self, install):
        st, body, _h = self.req("POST", "/api/app/v1/pair", {"code": self.code(), "install": install, "label": "Pixel 8"})
        assert st == 200, (st, body)
        return json.loads(body)["data"]["token"]

    def apps(self):
        return ((json.loads(self.req("GET", "/api/state", cookie=True)[1])["data"]["panel_settings"]).get("api") or {}).get("apps")

    def revoke_all(self):
        for a in self.apps() or []:
            self.req("POST", "/api/integrations/app/revoke", {"id": a["id"]}, cookie=True)


def paths(a, b, at=""):
    """Every JSON path at which two values differ (a list of another length differs as a whole)."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            out += paths(a.get(k, "<absent>"), b.get(k, "<absent>"), at + "/" + str(k))
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [p for i, (x, y) in enumerate(zip(a, b)) for p in paths(x, y, at + "/" + str(i))]
    return [] if a == b else [at]


# …and what is a reading of the CLOCK whichever build serves it: an age in whole seconds, and the samples each sync adds
# to a node's history. The measure below usually sees them too, but only when its own takes happen to straddle a second
# or a history slot (2 runs in 19 did not, 2026-11-28) — so they are named.
TIMED = ("/last_seen_age_s", "/health_history", "/health_live")


def known(path, noise):
    """Is this difference one that two runs of ONE build already show? The path itself, something under it, or its parent."""
    return any(t in path for t in TIMED) or any(path == n or path.startswith(n + "/") or n.startswith(path + "/") for n in noise)


def beyond(d, noise):
    out = {k: [p for p in v if not known(p, noise)] for k, v in d.items()}
    return {k: v for k, v in out.items() if v}


def differ(rows_a, rows_b):
    """{answer: the paths (or "body") at which two takes differ} — statuses and content types included."""
    out = {}
    for (n, s1, t1, b1), (_n, s2, t2, b2) in zip(rows_a, rows_b):
        if (s1, t1) != (s2, t2):
            out[n] = ["status/type %s %s ≠ %s %s" % (s1, t1, s2, t2)]
        elif b1 != b2:
            try:
                out[n] = paths(json.loads(b1), json.loads(b2)) or ["body (same JSON, other bytes)"]
            except ValueError:
                la, lb = b1.decode("utf-8", "replace").splitlines(), b2.decode("utf-8", "replace").splitlines()
                out[n] = ["line: " + x[:60] for x, y in zip(la, lb) if x != y][:6] or ["body"]
    return out


A = B = OLD = None
try:
    print("[1] one build: before the first app, with one, after the last was revoked")
    # ⚠️ MEASURED, NOT LISTED: what two runs of ONE build differ by — two panels started a second apart (their ports and
    # folders, the instance, every stamp a start writes), and one panel asked twice a second apart (its clock, the live
    # samples a sync adds, a token's last use). Seconds apart ON PURPOSE: the stamps are whole seconds.
    A = Panel("a", PANEL); time.sleep(1.2); B = Panel("b", PANEL)
    a1 = A.take(); time.sleep(1.2); b1 = B.take(); time.sleep(1.2); a2 = A.take()
    noise = {p for d in (differ(a1, b1), differ(a1, a2)) for v in d.values() for p in v}
    check("[1] (control) the measure sees a clock and an instance, and not the lists this is about",
          any("panel_now" in p for p in noise) and any("instance" in p for p in noise) and not any("apps" in p or "/api/tokens" == p[-11:] for p in noise), sorted(noise)[:30])
    before = a2
    tok = A.pair("install-0000000000000001")
    d_app = beyond(differ(before, A.take()), noise)
    check("[1] with an app paired, /api/state gains the `apps` list — and nothing else in any answer moves",
          set(d_app) == {"state", "state after the save", "settings save"} and d_app["state"] == d_app["state after the save"] == ["/data/panel_settings/api/apps"]
          and d_app["settings save"] == ["/data/api/apps"], d_app)
    echo = json.loads(A.req("POST", "/api/panel/settings", {"turn_enabled": True}, cookie=True)[1])["data"].get("api") or {}
    check("[1] …and the settings save's echo names the apps as /api/state does: no hash, no install id, nothing an app made, no spent codes",
          [sorted(a) for a in echo.get("apps") or []] == [["created", "id", "label"]] and "app_spent" not in echo and "install-" not in json.dumps(echo), echo)
    if not PERTURB:
        A.revoke_all()
    d_after = beyond(differ(before, A.take()), noise)
    check("[1] after its last app was revoked the panel answers as before the first", not d_after and A.apps() is None, (d_after, A.apps()))
    if BASE:
        print("\n[2] this build against %s" % BASE)
        old = os.path.join(TMP, "base-swg-panel-server")
        open(old, "w").write(subprocess.run(["git", "-C", ROOT, "show", BASE + ":swg-panel-server"], capture_output=True, text=True, check=True).stdout)
        OLD = Panel("old", old)
        if PERTURB:
            B.pair("install-0000000000000002")
        d_old = beyond(differ(OLD.take(), B.take()), noise)
        # the settings save's reply carries `api` as /api/state does since the follow-up card (it carried the stored block,
        # hashes and secrets included): against a commit from before it, the redaction itself differs and nothing else — a
        # token's hash goes and its last use comes, a webhook's secret goes and has_secret comes (review F3: any other path
        # under `api`, a list dropped or `enabled` misreported, is a difference like any other)
        _redacted = re.compile(r"^/data/api/(?:tokens/\d+/(?:hash|last_used)|webhooks/\d+/(?:secret|has_secret))$")
        if "settings save" in d_old:
            d_old["settings save"] = [p for p in d_old["settings save"] if not _redacted.match(p)]
            if not d_old["settings save"]:
                del d_old["settings save"]
        check("[2] every answer alike, byte for byte, but for what two runs of one build differ by (%d answers)" % len(before), not d_old, d_old)
        r_old, r_new = OLD.req("GET", "/api/app/v1/nodes/x"), B.req("GET", "/api/app/v1/nodes/x")
        p_old, p_new = OLD.req("POST", "/api/app/v1/pair", {"code": "x", "install": "y"}), B.req("POST", "/api/app/v1/pair", {"code": "x", "install": "install-0000000000000003"})
        if b'"panel"' in r_old[1]:                       # a commit that already has the app API: its refusals are the same ones
            check("[2] that commit has the app API too: the same refusals", r_old[0] == r_new[0] == 401 and p_old[0] == 400 and p_new[0] == 401
                  and b'"panel"' in p_old[1] and b'"code_invalid"' in p_new[1], (r_old[:2], p_old[:2], r_new[:2], p_new[:2]))
        else:
            check("[2] the app's own routes on that commit: 401 with no `panel` in it — here a refusal that names the panel",
                  r_old[0] == 401 and b'"panel"' not in r_old[1] and p_old[0] == 401 and b'"panel"' not in p_old[1]
                  and r_new[0] == 401 and b'"panel"' in r_new[1] and p_new[0] == 401 and b'"code_invalid"' in p_new[1], (r_old[:2], p_old[:2], r_new[:2], p_new[:2]))
        sa, sb = (json.load(open(os.path.join(x.state, "panel-settings.json"))) for x in (OLD, B))
        file_noise = {"/access", "/tld_migrated/at"} | noise          # the panel's own port, and the stamp of a one-time migration at its first start
        check("[2] the settings file after the same save: alike", PERTURB or not [p for p in paths(sa, sb) if not known(p, file_noise)], paths(sa, sb))
    else:
        print("\n[2] skipped: SWG_APP_BASE=<commit> compares with that commit's panel")
finally:
    for x in (A, B, OLD):
        if x is not None:
            x.stop()
    shutil.rmtree(TMP, ignore_errors=True)

print("")
if PERTURB:
    ok = len(FAILS) > 0
    print("PERTURB OK — %d checks went red (an app left paired is seen)" % len(FAILS) if ok else "PERTURB FAILED — an app was left paired and every check still passed")
    sys.exit(0 if ok else 1)
print("ALL PASS" if not FAILS else "FAILED: %d\n  " % len(FAILS) + "\n  ".join(FAILS))
sys.exit(1 if FAILS else 0)
