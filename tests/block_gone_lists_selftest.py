#!/usr/bin/env python3
"""Self-test: a block list that is gone upstream, on a panel that chose it (GitHub issue 7).

  [1] ut1:drugs keeps its id and is read from the folder upstream has (drogue): the download and the link on the screen
  [2] the three lists that are gone (blp:social-media, ut1:adult, 1hosts:Pro) are not offered; on a panel that has one, the
      Blocking tab opens and says why, the category's other list goes on blocking, and a copy fetched before goes on too
  [3] a save of that category keeps it, the operator can take it out, and a list nobody chose is still refused

Hermetic: file:// fixtures, no network. Run: python3 tests/block_gone_lists_selftest.py [--perturb ["<plant>"]]
"""
import importlib.machinery as mach, importlib.util as u, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.environ.get("SWG_BG_PANEL") or os.path.abspath(os.path.join(HERE, "..", "swg-panel-server"))
PLANTS = {
    "the folder is the id": ('(cfg.get("paths") or {}).get(lid, lid or "")', 'lid or ""', "[1] ut1:drugs is downloaded"),
    "an old error stays": ('[{"provider": s.get("provider"), "list": s.get("list") or ""} for s in ov["sources"] or []]', 'ov["sources"]', "[1] …an error stored"),
    "a gone list is offered": ('"1hosts":  {"Lite": (', '"1hosts":  {"Pro": ("Pro", ""), "Lite": (', "[2] 1hosts:Pro is not offered"),
    "a save drops it": ('for x in ((stored.get(cid) or {}).get("sources") or [])', "for x in []", "[3] a save of the category keeps"),
    "a save takes any list": ("if p in BLOCK_PROVIDERS and known and", "if p in BLOCK_PROVIDERS and", "[3] a list nobody chose"),
    "one gone list stops the category": ("            if not ready:\n", "            if not ready or len(ready) < len(tier_srcs[tier]):\n", "[2] blp:social-media: the other list"),
}
if "--perturb" in sys.argv:
    src, bad = open(PANEL, encoding="utf-8").read(), 0
    one = sys.argv[sys.argv.index("--perturb") + 1] if sys.argv[-1] != "--perturb" else ""        # none named: all of them
    todo = {k: v for k, v in PLANTS.items() if one in ("", k)}
    for name, (old, new, want) in todo.items():
        d = tempfile.mkdtemp(prefix="bg-plant-"); f = d + "/swg-panel-server"
        if src.count(old) != 1:
            print("  FAIL anchor not found once: " + name); bad += 1; continue
        open(f, "w", encoding="utf-8").write(src.replace(old, new)); shutil.copy2(os.path.join(HERE, "..", "VERSION"), d)
        r = subprocess.run([sys.executable, os.path.abspath(__file__)], env=dict(os.environ, SWG_BG_PANEL=f), capture_output=True, text=True)
        red = [x for x in r.stdout.splitlines() if x.startswith("  FAIL " + want)]
        print(("  caught  " if red else "  MISSED  ") + name, flush=True); bad += not red
        shutil.rmtree(d, ignore_errors=True)
    print("%d plants, %d caught" % (len(todo), len(todo) - bad)); sys.exit(bool(bad) or not todo)

FAILS = []
def check(name, ok, d=""):
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else "  — " + str(d)[:400]), flush=True)
    if not ok: FAILS.append(name)

spec = u.spec_from_loader("swgp", mach.SourceFileLoader("swgp", PANEL))
P = u.module_from_spec(spec); spec.loader.exec_module(P)
D = tempfile.mkdtemp(prefix="block-gone-"); FEEDS = D + "/feeds"
P.LIST_DIR = D + "/lists"
P._http_retry = lambda fn, **k: fn()
for p in P.BLOCK_PROVIDERS:                                         # the same path under each provider, from a folder here
    P.BLOCK_PROVIDERS[p]["raw"] = "file://%s/%s/{id}.txt" % (FEEDS, p)
def feed(p, lid, *names):
    os.makedirs("%s/%s" % (FEEDS, p), exist_ok=True); open("%s/%s/%s.txt" % (FEEDS, p, lid), "w").write("\n".join(names) + "\n")
def settle():
    end = time.time() + 10
    while P._LIST_INFLIGHT and time.time() < end: time.sleep(0.02)

feed("ut1", "drogue", "d1.example.com", "d2.example.com"); feed("hagezi", "light", "ad.example.com")
DEPS = {"fleet": {}, "auth": None, "nodes_path": D + "/nodes.json", "roster_path": D + "/users.json", "panel_settings_path": D + "/ps.json", "panel_settings": {}}
open(D + "/nodes.json", "w").write('{"n1": {"name": "n1"}}'); open(D + "/users.json", "w").write("{}")
def api(m, path, body=None):
    c, r = P.api(m, path, {}, body or {}, DEPS); settle(); return c, r.get("data") or r
def srcs(*x): return [dict(zip(("provider", "list"), s.split(":"))) for s in x]
def store(*x, cid="t1"): DEPS["panel_settings"] = {"block_catalog": {"providers": {"1hosts": True}, "categories": {cid: {
    "label": "T", "kind": "content", "enabled_nodes": ["n1"], "sources": srcs(*x)}}}}
def held(cid="t1"): return ["%s:%s" % (s["provider"], s["list"]) for s in DEPS["panel_settings"]["block_catalog"]["categories"][cid]["sources"]]
def blocks(cid="t1"):
    """The names an interface with this category blocks, from the union its node is given."""
    ents, _, _ = P._resolve_iface_blocks({"ifaces": {"wg0": {"block": [cid]}}}, {"interfaces": {"wg0": {"meta": {"subnet": "10.0.0.0/24"}}}},
                                         DEPS["panel_settings"], "sni", "n1"); settle()
    if not ents: return []
    P._blku_store(ents[0]["category"], "host"); return open(P._list_path(ents[0]["category"], "host")).read().split()

print("[1] ut1:drugs")
store("ut1:drugs"); api("GET", "/api/block-catalog")
check("[1] ut1:drugs is downloaded from the folder upstream has", (P.list_meta("blk:ut1:drugs", "host") or {}).get("n") == 2, P._LIST_ERR)
c, cat = api("GET", "/api/block-catalog")
row = next(x for x in cat["provider_lists"]["ut1"] if x["id"] == "drugs")
check("[1] …it is offered under its old id, and the link opens the same file", row["src"].endswith("/drogue.txt"), row)
DEPS["panel_settings"]["block_catalog"]["categories"]["t1"]["sources"][0].update(n=None, err="HTTP 404", busy=False)   # as an earlier panel stored it
c, got = api("GET", "/api/block-catalog"); row = got["categories"]["t1"]["sources"][0]
check("[1] …an error stored from before is not shown once it downloads", row["n"] == 2 and "err" not in row, row)
check("[1] …and it blocks", blocks() == ["d1.example.com", "d2.example.com"], blocks())

print("[2] the lists that are gone")
for s in ("blp:social-media", "ut1:adult", "1hosts:Pro"):
    p, lid = s.split(":")
    check("[2] %s is not offered" % s, lid not in [x["id"] for x in cat["provider_lists"][p]], cat["provider_lists"][p])
    store(s, "hagezi:light"); api("GET", "/api/block-catalog"); c, got = api("GET", "/api/block-catalog")
    row = got["categories"]["t1"]["sources"][0]
    check("[2] %s: the Blocking tab opens, and its row says why it has no names" % s, c == 200 and row["n"] is None and row.get("err"), (c, row))
    check("[2] %s: the other list of the category goes on blocking" % s, blocks() == ["ad.example.com"], blocks())
feed("1hosts", "Pro", "pro.example.com"); P._LIST_FAILED.clear(); P.list_ensure("blk:1hosts:Pro", "host"); settle()
os.remove(FEEDS + "/1hosts/Pro.txt"); P.list_ensure("blk:1hosts:Pro", "host", force=True); settle()
check("[2] a copy fetched before the list was gone goes on blocking", blocks() == ["ad.example.com", "pro.example.com"], blocks())

print("[3] a save")
api("POST", "/api/block-catalog/save", {"categories": {"t1": {"sources": srcs("1hosts:Pro", "hagezi:light", "blp:ads")}}})
check("[3] a save of the category keeps the list it had", held() == ["1hosts:Pro", "hagezi:light", "blp:ads"], held())
api("POST", "/api/block-catalog/save", {"categories": {"t1": {"sources": srcs("hagezi:light")}}})
check("[3] the operator takes it out", held() == ["hagezi:light"], held())
api("POST", "/api/block-catalog/save", {"categories": {"t1": {"sources": srcs("hagezi:light", "1hosts:Pro", "ut1:adult")}}})
check("[3] a list nobody chose is still refused", held() == ["hagezi:light"], held())
shutil.rmtree(D, ignore_errors=True)
print("\n%s" % ("ALL PASS" if not FAILS else "%d FAILED" % len(FAILS))); sys.exit(1 if FAILS else 0)
