#!/usr/bin/env python3
"""Self-test: the panel's start-up step that meets its turn choices with the catalog it ships (migrate_turn_choices,
1.8.13 card `apps`: MRTT on once, item 7).

  [1] a fork new to the catalog joins a stored fork list once: a list saved before 1.8.12 (no MRTT, no record) gains MRTT
      and the record (turn_forks_seen) becomes today's default; a second start writes nothing; MRTT switched off after it
      joined stays off; a fork a later release adds joins the same way (the rule is not MRTT's); a panel with no stored
      list keeps tracking the default and gets the record only — so a list first saved after the update keeps the fork
      the operator switched off; the deployed-fork seed of an unset list still works; a stored value that is no list is
      left alone
  [2] a stored app choice its csqtt line cannot use moves once: FOCSQ (2.5 only) under 2.1's "csqtt" key moves to
      "csqtt@2.5" where that OS has no choice, Rawline (2.5 + MRTT) under "csqtt" goes where "csqtt@2.5" already has
      one; La Lune (2.1 + 2.5), "none", a CLI build and an id the catalog does not know stay; MRTT's own key is not a
      csqtt line and is not touched; a second start writes nothing

Hermetic (temp files only). Run: python3 tests/turn_choices_start_selftest.py   (0 = pass)
     --perturb-before  the panel without a record is read as having shown MRTT already → RED in [1]
     --perturb-seen    the record is written only beside a stored list (a later first save loses the switch-off) → RED in [1]
     --perturb-move    stale choices are left where they are → RED in [2]
"""
import atexit, importlib.machinery, importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SERVER = os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")
FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + json.dumps(detail, default=str)[:500]) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)

TMP = tempfile.mkdtemp(prefix="turnchoices-")
atexit.register(shutil.rmtree, TMP, True)
src = open(SERVER, encoding="utf-8").read()
def plant(a, b, what):
    global src
    if src.count(a) != 1:
        print("PERTURB FAILED — %s: the anchor is not in the panel exactly once (%d)" % (what, src.count(a))); sys.exit(1)
    src = src.replace(a, b)
    print("(perturbed: %s — this run must FAIL)" % what)
if "--perturb-before" in sys.argv:
    plant('                           "xxcipherx", "csqtt", "qwdtt")\n', '                           "xxcipherx", "csqtt", "qwdtt", "mrtt")\n', "MRTT counted as shown before")
if "--perturb-seen" in sys.argv:
    plant('    if raw.get("turn_forks_seen") != default:\n', '    if "enabled_turn_forks" in raw and raw.get("turn_forks_seen") != default:\n', "the record beside a stored list only")
if "--perturb-move" in sys.argv:
    plant("        for cid, osk, frm, to in _turn_choices_moved(tcd):\n", "        for cid, osk, frm, to in []:\n", "no move")
SRV = os.path.join(TMP, "swg-panel-server")
open(SRV, "w", encoding="utf-8").write(src)
loader = importlib.machinery.SourceFileLoader("swgpanel_turnchoices", SRV)
P = importlib.util.module_from_spec(importlib.util.spec_from_loader("swgpanel_turnchoices", loader))
try:
    loader.exec_module(P)
except SystemExit:
    pass
P.log = lambda *a, **k: None

DEFAULT = list(P.PANEL_SETTINGS_DEFAULTS["enabled_turn_forks"])
NODES = os.path.join(TMP, "nodes.json"); json.dump({}, open(NODES, "w"))
STATS = os.path.join(TMP, "stats"); os.makedirs(STATS, exist_ok=True)
def start(doc, name):
    """One panel start on a settings file holding `doc` (None = no file); → (the file after, whether it was written)."""
    d = os.path.join(TMP, name); os.makedirs(d, exist_ok=True)
    psp = os.path.join(d, "panel-settings.json")
    if doc is not None and not os.path.exists(psp):
        open(psp, "w").write(json.dumps(doc, indent=2) + "\n")
    before = open(psp).read() if os.path.exists(psp) else None
    P.migrate_turn_choices(NODES, psp, STATS)
    after = open(psp).read() if os.path.exists(psp) else None
    return (json.loads(after) if after else None), after != before
OLD = [f for f in DEFAULT if f != "mrtt"]

print("[1] a fork new to the catalog joins a stored list once")
check("the built-in default holds MRTT (what the record is measured against)", "mrtt" in DEFAULT and set(OLD) == set(P._TURN_FORKS_BEFORE_SEEN), DEFAULT)
doc, wrote = start({"enabled_turn_forks": OLD, "log_level": "info"}, "a")
check("a list saved before 1.8.12 (no MRTT, no record) gains MRTT, once, at the end; nothing else moves",
      wrote and doc["enabled_turn_forks"] == OLD + ["mrtt"] and doc["log_level"] == "info", doc)
check("…and the record is today's default", doc.get("turn_forks_seen") == DEFAULT, doc.get("turn_forks_seen"))
doc2, wrote2 = start(None, "a")
check("a second start writes nothing", not wrote2 and doc2 == doc, doc2)
off = dict(doc, enabled_turn_forks=OLD)                          # the operator switches MRTT off in Settings (a whole-list save)
open(os.path.join(TMP, "a", "panel-settings.json"), "w").write(json.dumps(off, indent=2) + "\n")
doc3, wrote3 = start(None, "a")
check("MRTT switched off after it joined stays off (and nothing is written)", not wrote3 and doc3["enabled_turn_forks"] == OLD, doc3)
doc, wrote = start({"enabled_turn_forks": [f for f in OLD if f != "qwdtt"] + ["mrtt"], "turn_forks_seen": [f for f in DEFAULT if f != "qwdtt"]}, "b")
check("a fork a later release adds joins the same way (qWDTT, from a record without it)",
      wrote and doc["enabled_turn_forks"][-1] == "qwdtt" and sorted(doc["enabled_turn_forks"]) == sorted(DEFAULT) and doc["turn_forks_seen"] == DEFAULT, doc)
doc, wrote = start({"log_level": "info"}, "c")
check("no stored list: it stays unset (tracks the default) and only the record is written",
      wrote and "enabled_turn_forks" not in doc and doc.get("turn_forks_seen") == DEFAULT, doc)
first = dict(doc, enabled_turn_forks=OLD)                        # the first Settings save after the update, MRTT switched off
open(os.path.join(TMP, "c", "panel-settings.json"), "w").write(json.dumps(first, indent=2) + "\n")
doc, wrote = start(None, "c")
check("…so a list first saved after the update keeps MRTT switched off at the next start", not wrote and doc["enabled_turn_forks"] == OLD, doc)
json.dump({"node-1": {"stats_file": "stats-node-1.json"}}, open(NODES, "w"))
json.dump({"turn_proxies": [{"service": "vk-turn-proxy-cacggghp@wg0"}]}, open(os.path.join(STATS, "stats-node-1.json"), "w"))
doc, wrote = start({}, "d")
seeded = doc.get("enabled_turn_forks") or []
check("an unset list on a fleet that runs a fork beyond the default is still seeded with it (and the record written)",
      wrote and P.turn_fork("vk-turn-proxy-cacggghp@wg0") in seeded and set(DEFAULT) <= set(seeded) and doc.get("turn_forks_seen") == DEFAULT,
      [P.turn_fork("vk-turn-proxy-cacggghp@wg0"), doc])
json.dump({}, open(NODES, "w"))
doc, wrote = start({"enabled_turn_forks": "garbage"}, "e")
check("a stored value that is no list is left as it is", doc["enabled_turn_forks"] == "garbage" and doc.get("turn_forks_seen") == DEFAULT, doc)

print("\n[2] a stored app choice its csqtt line cannot use moves once")
tcd = {"csqtt": {"android": "focsq", "windows": "rawline", "linux": "lalune", "ios": "none", "macos": "sidecar@samosvalishe", "x": "nosuchapp"},
       "csqtt@2.5": {"windows": "lalune"}, "mrtt": {"android": "mrttapp", "windows": "rawline"}, "amurcanov": {"android": "wdttplus"}}
doc, wrote = start({"enabled_turn_forks": DEFAULT, "turn_forks_seen": DEFAULT, "turn_client_default": tcd}, "f")
got = doc.get("turn_client_default") or {}
check("FOCSQ (2.5 only) under 2.1's key moves to csqtt@2.5, whose Android had no choice", (got.get("csqtt@2.5") or {}).get("android") == "focsq"
      and "android" not in (got.get("csqtt") or {}), got)
check("Rawline (2.5 + MRTT) under 2.1's key goes: csqtt@2.5 already chose La Lune for Windows (kept)", "windows" not in (got.get("csqtt") or {})
      and (got.get("csqtt@2.5") or {}).get("windows") == "lalune", got)
check("La Lune (2.1 + 2.5), \"none\", a CLI build and an unknown id stay under 2.1's key",
      got.get("csqtt") == {"linux": "lalune", "ios": "none", "macos": "sidecar@samosvalishe", "x": "nosuchapp"}, got.get("csqtt"))
check("MRTT's own key and the other forks' are not touched", got.get("mrtt") == {"android": "mrttapp", "windows": "rawline"}
      and got.get("amurcanov") == {"android": "wdttplus"}, got)
doc2, wrote2 = start(None, "f")
check("a second start writes nothing", wrote and not wrote2 and doc2 == doc, [wrote, wrote2])

print("\nALL PASS" if not FAILS else "\n%d FAIL" % len(FAILS))
sys.exit(1 if FAILS else 0)
