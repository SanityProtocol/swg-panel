#!/usr/bin/env python3
"""Self-test — a new turn proxy installs the version its node already runs (card 16b, 2026-12-02).

A fork's server binary is SHARED on a node (.bin/<fork>/server). Installing another proxy of a fork the node already ran
pinned the newest release, which overwrote that binary: every other proxy of the fork there moved to the new release at
its next restart, with the panel's auto-update off and no update applied (a user's report: "a couple of days later the
nodes were already running the new binary"). The operator's rule: a new proxy gets the version the node runs (or the one
it is held on); nothing else moves; the update badge offers the newest for all of them together. And the badge's update
itself sent the newest tag, which the server takes as a ROLLBACK and holds («Держим v…», gone from the badge for good).

  [1] a node running the fork at v3.0.0, the mirror without it → the pin names v3.0.0 with no sum (never fetched here)
  [2] the mirror holds v3.0.0 for the node's arch → the pin names v3.0.0 with that file's sha256
  [3] the node is HELD on v2.9.0 (it runs v3.0.0) → the pin names v2.9.0
  [4] a node without the fork, and a fork the node does not run (another fork's proxy there does not count) → the newest
  [5] the update badge's apply (js/turn.js applyTurnUpdate) sends no tag for a turn-kind fork, so it never holds

Hermetic (the module imported from a temp copy; the newest-release lookup replaced). Run: python3 tests/turn_install_pin_selftest.py
     --perturb <name>   plants one regression and expects RED (PERTURB OK, exit 0): newest [1][2][3] · hold [3] · tagged [5]
"""
import hashlib, importlib.machinery, importlib.util, os, sys, tempfile, threading

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PLANT = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
PLANTS = {   # (file, old, new)
    "newest": ("swg-panel-server", "    if runs and _TAG_RE.match(runs):\n        return (turn_pin_tag(", "    if False:\n        return (turn_pin_tag("),
    "hold":   ("swg-panel-server", "    runs = _turn_hold_get(nid, _turn_hold_key(\"turn\", fork)) or next(", "    runs = \"\" or next("),
    "tagged": ("js/turn.js", "const r = await api.turnReinstall({ node, service: svc, owner });",
               "const r = await api.turnReinstall({ node, service: svc, owner, tag: \"v9\" });"),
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
prog = os.path.join(TMP, "swg-panel-server"); open(prog, "w", encoding="utf-8").write(src["swg-panel-server"])
ld = importlib.machinery.SourceFileLoader("turnpin_panel", prog)
P = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld))
ld.exec_module(P)
sys.excepthook, threading.excepthook = sys.__excepthook__, threading.__excepthook__
P.log = lambda *a, **k: None
P.TURN_BINS_DIR = os.path.join(TMP, "turn-bins"); os.makedirs(P.TURN_BINS_DIR)
P.TURN_HOLDS_PATH = os.path.join(TMP, "turn-holds.json")
P.TURN_SUMS_PATH = os.path.join(TMP, "turn-sums.json")
P.turn_pin = lambda owner, arches=None, **k: {"tag": "NEWEST", "sums": {"amd64": "newest-sha"}}   # the newest release, no network

FORK, OTHER, OWNER = "wingsn", "hackdiaz", "WINGS-N/vk-turn-proxy"
svc = lambda fork, port: "vk-turn-proxy-%s-%d" % (fork, port)
assert P.turn_fork(svc(FORK, 443)) == FORK and P.turn_fork(svc(OTHER, 444)) == OTHER, "service naming changed"
deps = {"node_snaps": {
    "n1": {"arch": "amd64", "turn_proxies": [{"service": svc(FORK, 443), "version": "v3.0.0"}, {"service": svc(OTHER, 444), "version": "v9.9.9"}]},
    "n2": {"arch": "amd64", "turn_proxies": []}}}

print("[1] the node runs the fork, the mirror does not hold its version")
p = P.turn_install_pin(deps, "n1", FORK, OWNER)
check("the pin names v3.0.0 with no sum", p == {"tag": "v3.0.0", "sums": {}}, p)

print("\n[2] the mirror holds that version for the node's arch")
f = P._turn_store_path(OWNER, "v3.0.0", "amd64"); os.makedirs(os.path.dirname(f), exist_ok=True)
open(f, "wb").write(b"the v3.0.0 binary")
p = P.turn_install_pin(deps, "n1", FORK, OWNER)
check("the pin names v3.0.0 with the file's sha256", p.get("tag") == "v3.0.0" and (p.get("sums") or {}).get("amd64") == hashlib.sha256(b"the v3.0.0 binary").hexdigest(), p)

print("\n[3] the node is held on an older version")
P._turn_hold_set("n1", P._turn_hold_key("turn", FORK), "v2.9.0")
p = P.turn_install_pin(deps, "n1", FORK, OWNER)
check("the pin names the held v2.9.0, not the running v3.0.0", (p or {}).get("tag") == "v2.9.0", p)
P._turn_hold_clear("n1", P._turn_hold_key("turn", FORK))

print("\n[4] where the fork does not run, the newest")
p2, p3 = P.turn_install_pin(deps, "n2", FORK, OWNER), P.turn_install_pin(deps, "n1", "freeturn", "x/free-turn")
check("a node without the fork takes the newest", (p2 or {}).get("tag") == "NEWEST", p2)
check("another fork's proxy on the node does not decide this one", (p3 or {}).get("tag") == "NEWEST", p3)

print("\n[5] the update badge follows the newest without a hold")
js = src["js/turn.js"]
i = js.find("export async function applyTurnUpdate("); body = js[i:js.find("\n}\n", i)]
import re
calls = re.findall(r"turnReinstall\(\{[^}]*\}\)", body)
check("applyTurnUpdate's reinstall carries no tag (a tag is a rollback, held)", i >= 0 and calls and all("tag" not in c for c in calls), calls)

if PLANT:
    print("\nPERTURB %s (%s) — %d checks went red" % ("OK" if FAILS else "FAILED", PLANT, len(FAILS)))
    sys.exit(0 if FAILS else 1)
print("\nALL PASS" if not FAILS else "\nFAIL (%d)" % len(FAILS))
sys.exit(1 if FAILS else 0)
