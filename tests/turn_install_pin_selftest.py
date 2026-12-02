#!/usr/bin/env python3
"""Self-test — a new turn proxy installs the version its node runs, and the update badge never holds (card 16b, 2026-12-02).

A fork's server binary is SHARED on a node (.bin/<fork>/server). Installing another proxy of a fork the node already ran
pinned the newest release, which overwrote that binary: every other proxy of the fork there moved to the new release at
its next restart, with the panel's auto-update off and no update applied (a user's report). The operator's rule: a new
proxy gets the version the node runs (or the one it is held on); nothing else moves; the update badge offers the newest
for all of them together. And the badge's update sent the newest tag, which the server takes as a ROLLBACK and holds.

  [1] a node running the fork at v3.0.0, the mirror without it → the pin names v3.0.0 with no sum
  [2] the mirror holds v3.0.0 for the node's arch → the pin names v3.0.0 with that file's sha256
  [3] the node is HELD on v2.9.0 (it runs v3.0.0) → the pin names v2.9.0
  [4] a node without the fork, and a fork the node does not run (another fork's proxy there does not count) → the newest
  [5] an update of the fork is PENDING on the node (v3.1.0; its report still says v3.0.0) → the pin names v3.1.0
  [6] the running proxy is from ANOTHER repo under the same fork id (a fork id whose repo changed) → the newest
  [7] a node that does not report its arch, the mirror holding both → the pin carries both sums
  [8] an update (turn_update_pin): the badge's row version `want` from the cache with no lookup; a cache naming an older
      release → ONE more lookup, then `want`; still not confirmed → refused (None), never an older release; no `want` → the
      plain pin. The badge sends `want` and no tag (a tag is a rollback, held); the server answers 409 not_confirmed.
  [9] a proxy from the fork's MOVED repo (samosvalishe/free-turn-proxy → hackdiaz-dev) is the same server, in any case
  [10] the panel's moved-repo map is the node's (swg-noded _TURN_REPO_MOVED)

Hermetic: the module imported from a temp copy (removed at the end); the newest-release lookup and the mirror's GitHub
fetch replaced. Run: python3 tests/turn_install_pin_selftest.py
     --perturb <name>   plants one regression and expects RED (PERTURB OK, exit 0):
                        newest [1][2][3][5][9] · hold [3] · pending [5] · owner [6] · want [8] · retry [8] · refuse [8] ·
                        moved [9] · case [9]
"""
import hashlib, importlib.machinery, importlib.util, os, re, shutil, sys, tempfile, threading

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PLANT = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
PLANTS = {   # (file, old, new)
    "newest":  ("swg-panel-server", "    if runs and _TAG_RE.match(runs):\n        box = {}", "    if False:\n        box = {}"),
    "hold":    ("swg-panel-server", "or _turn_hold_get(nid, _turn_hold_key(\"turn\", fork)) or next(", "or next("),
    "pending": ("swg-panel-server", "    runs = ((pend[-1].get(\"pin\") or {}).get(\"tag\") if pend else \"\") or ", "    runs = "),
    "owner":   ("swg-panel-server", "\n         and own(tp.get(\"owner\") or turn_fork_owner(fork))), \"\")", "), \"\")"),
    "want":    ("js/turn.js", "...(latest ? { want: latest } : {})", "...(latest ? { tag: latest } : {})"),
    "retry":   ("swg-panel-server", "        pin = turn_pin(owner, arches, force=True)\n", "        pass\n"),
    "refuse":  ("swg-panel-server", "        if (pin or {}).get(\"tag\") != want:\n            return None\n", "        pass\n"),
    "moved":   ("swg-panel-server", "n = lambda x: _TURN_REPO_MOVED.get((x or \"\").strip().lower(), (x or \"\").strip().lower())", "n = lambda x: (x or \"\").strip().lower()"),
    "case":    ("swg-panel-server", "n = lambda x: _TURN_REPO_MOVED.get((x or \"\").strip().lower(), (x or \"\").strip().lower())", "n = lambda x: _TURN_REPO_MOVED.get((x or \"\").strip(), (x or \"\").strip()).lower()"),
}
FAILS = []
def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)

src = {f: open(os.path.join(ROOT, f), encoding="utf-8").read() for f in ("swg-panel-server", "js/turn.js")}
if PLANT:
    f, a, b = PLANTS[PLANT]
    assert src[f].count(a) == 1, "plant anchor not unique/absent — this run would measure nothing: " + PLANT
    src[f] = src[f].replace(a, b)
TMP = tempfile.mkdtemp(prefix="turnpin-")
try:
    prog = os.path.join(TMP, "swg-panel-server"); open(prog, "w", encoding="utf-8").write(src["swg-panel-server"])
    ld = importlib.machinery.SourceFileLoader("turnpin_panel", prog)
    P = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld))
    ld.exec_module(P)
    sys.excepthook, threading.excepthook = sys.__excepthook__, threading.__excepthook__
    P.log = lambda *a, **k: None
    P.TURN_BINS_DIR = os.path.join(TMP, "turn-bins"); os.makedirs(P.TURN_BINS_DIR)
    P.TURN_HOLDS_PATH = os.path.join(TMP, "turn-holds.json")
    P.TURN_SUMS_PATH = os.path.join(TMP, "turn-sums.json")
    P.turn_pin = lambda owner, arches=None, **k: {"tag": "NEWEST", "sums": {"amd64": "newest-sha"}}   # the newest, no network
    def mirror_only(owner, tag, arch, need_file=False):   # the mirror's file or nothing — never GitHub
        f = P._turn_store_path(owner, tag, arch)
        return hashlib.sha256(open(f, "rb").read()).hexdigest() if os.path.isfile(f) else ""
    P.turn_sum = mirror_only
    def mirror(owner, tag, arch, data):
        f = P._turn_store_path(owner, tag, arch); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "wb").write(data)
        return hashlib.sha256(data).hexdigest()

    FORK, OTHER = "wingsn", "hackdiaz"; OWNER = P.turn_fork_owner(FORK)   # what the install form sends
    svc = lambda fork, port: "vk-turn-proxy-%s-%d" % (fork, port)
    assert P.turn_fork(svc(FORK, 443)) == FORK and P.turn_fork(svc(OTHER, 444)) == OTHER, "service naming changed"
    deps = {"node_snaps": {
        "n1": {"arch": "amd64", "turn_proxies": [{"service": svc(FORK, 443), "version": "v3.0.0", "owner": OWNER},
                                                {"service": svc(OTHER, 444), "version": "v9.9.9"}]},
        "n2": {"arch": "amd64", "turn_proxies": []},
        "n3": {"turn_proxies": [{"service": svc(FORK, 443), "version": "v3.0.0"}]},   # an older node: no arch reported
        "n4": {"arch": "amd64", "turn_proxies": [{"service": svc(FORK, 443), "version": "v1.0.0", "owner": "old/vk-turn-proxy"}]}}}

    print("[1] the node runs the fork, the mirror does not hold its version")
    p = P.turn_install_pin(deps, "n1", FORK, OWNER)
    check("the pin names v3.0.0 with no sum", p == {"tag": "v3.0.0", "sums": {}}, p)

    print("\n[2] the mirror holds that version for the node's arch")
    sha = mirror(OWNER, "v3.0.0", "amd64", b"the v3.0.0 binary")
    p = P.turn_install_pin(deps, "n1", FORK, OWNER)
    check("the pin names v3.0.0 with the file's sha256", p.get("tag") == "v3.0.0" and (p.get("sums") or {}).get("amd64") == sha, p)

    print("\n[3] the node is held on an older version")
    P._turn_hold_set("n1", P._turn_hold_key("turn", FORK), "v2.9.0")
    p = P.turn_install_pin(deps, "n1", FORK, OWNER)
    check("the pin names the held v2.9.0, not the running v3.0.0", (p or {}).get("tag") == "v2.9.0", p)
    P._turn_hold_clear("n1", P._turn_hold_key("turn", FORK))

    print("\n[4] where the fork does not run, the newest")
    p2, p3 = P.turn_install_pin(deps, "n2", FORK, OWNER), P.turn_install_pin(deps, "n1", "freeturn", "x/free-turn")
    check("a node without the fork takes the newest", (p2 or {}).get("tag") == "NEWEST", p2)
    check("another fork's proxy on the node does not decide this one", (p3 or {}).get("tag") == "NEWEST", p3)

    print("\n[5] an update of the fork is pending on the node")
    nodes = {"n1": {"turn": {svc(FORK, 443): {"action": "reinstall", "pin": {"tag": "v3.1.0", "sums": {}}, "at": 1764669600}}}}
    p = P.turn_install_pin(deps, "n1", FORK, OWNER, nodes)
    check("the pin names the pending v3.1.0, not the reported v3.0.0", (p or {}).get("tag") == "v3.1.0", p)

    print("\n[6] the running proxy is another repo's under the same fork id")
    p = P.turn_install_pin(deps, "n4", FORK, OWNER)
    check("its version is not reused: the newest", (p or {}).get("tag") == "NEWEST", p)

    print("\n[7] a node that does not report its arch")
    sha_arm = mirror(OWNER, "v3.0.0", "arm64", b"the v3.0.0 arm binary")
    p = P.turn_install_pin(deps, "n3", FORK, OWNER)
    check("the pin carries both arches' sums", (p.get("sums") or {}) == {"amd64": sha, "arm64": sha_arm}, p)

    print("\n[8] an update installs the badge row's release, or refuses")
    calls = []
    def pin_stub(cache, fresh):
        def tp(owner, arches=None, wait=25, force=False):
            calls.append(force); return {"tag": fresh if force else cache, "sums": {"amd64": "x"}}
        return tp
    P.turn_pin = pin_stub("v4.2.0", "v4.2.0"); calls.clear(); p = P.turn_update_pin(OWNER, ["amd64"], "v4.2.0")
    check("the cache names the row's release: it, with no lookup", (p or {}).get("tag") == "v4.2.0" and calls == [False], (p, calls))
    P.turn_pin = pin_stub("v4.1.3", "v4.2.0"); calls.clear(); p = P.turn_update_pin(OWNER, ["amd64"], "v4.2.0")
    check("the cache names an older one: ONE more lookup, then the row's release", (p or {}).get("tag") == "v4.2.0" and calls == [False, True], (p, calls))
    P.turn_pin = pin_stub("v4.1.3", "v4.1.3"); calls.clear(); p = P.turn_update_pin(OWNER, ["amd64"], "v4.2.0")
    check("still not confirmed (GitHub not answering): refused, never the older release", p is None, p)
    P.turn_pin = pin_stub("v4.1.3", "v4.2.0"); calls.clear(); p = P.turn_update_pin(OWNER, ["amd64"], "")
    check("no row release: the plain pin, no lookup", (p or {}).get("tag") == "v4.1.3" and calls == [False], (p, calls))
    js = src["js/turn.js"]
    i = js.find("export async function applyTurnUpdate("); body = js[i:js.find("\n}\n", i)]
    rc = re.findall(r"turnReinstall\(\{[^}]*\}[^)]*\)", body)
    check("the badge sends want:<its row's release> and no tag", rc and all("want: latest" in c and "tag" not in c for c in rc), rc)
    srv = src["swg-panel-server"]
    check("the server refuses an unconfirmed update with 409 not_confirmed",
          re.search(r'req\["pin"\] = turn_update_pin\(_owner, _node_arch\(deps, nid\), [^\n]*\n\s+if req\["pin"\] is None:\n\s+return 409, \{[^\n]*"code": "not_confirmed"\}', srv) is not None, "")

    print("\n[9] a proxy from the fork's moved repo")
    SF = "samosvalishe"
    for cap in ("samosvalishe/free-turn-proxy", "Samosvalishe/Free-Turn-Proxy"):
        d9 = {"node_snaps": {"n5": {"arch": "amd64", "turn_proxies": [{"service": svc(SF, 443), "version": "v1.4.0", "owner": cap}]}}}
        p = P.turn_install_pin(d9, "n5", SF, "hackdiaz-dev/free-turn-proxy")
        check("its version counts (%s)" % cap, (p or {}).get("tag") == "v1.4.0", p)

    print("\n[10] the panel's moved-repo map is the node's")
    m = re.search(r"^_TURN_REPO_MOVED = (\{[^\n]*\})", open(os.path.join(ROOT, "swg-noded"), encoding="utf-8").read(), re.M)
    import ast
    node_map = ast.literal_eval(m.group(1)) if m else None
    check("the same entries", node_map is not None and {k.lower(): v.lower() for k, v in node_map.items()} == P._TURN_REPO_MOVED, (node_map, P._TURN_REPO_MOVED))
finally:
    shutil.rmtree(TMP, ignore_errors=True)

if PLANT:
    print("\nPERTURB %s (%s) — %d checks went red" % ("OK" if FAILS else "FAILED", PLANT, len(FAILS)))
    sys.exit(0 if FAILS else 1)
print("\nALL PASS" if not FAILS else "\nFAIL (%d)" % len(FAILS))
sys.exit(1 if FAILS else 0)
