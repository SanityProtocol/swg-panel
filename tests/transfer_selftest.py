#!/usr/bin/env python3
"""Self-test for T-10 (Transfer) — the parts a rig cannot reach.

`.campaign/node-sync-rig.py` case [11] drives two real panels and asserts what a transfer does to them.
What it cannot touch is the NODE's half — the promotion is a decision `swg-noded` makes about a panel it
has never spoken to — and the two pure functions on the sending side, where the interesting inputs are the
ones an operator pastes by mistake.

Hermetic: no network, no panel, no state dir. Run:  python3 tests/transfer_selftest.py   (exit 0 = pass)
     a plant flag below (PLANTS): that line of the panel taken back out, in a copy beside it, turns its own check red
     ("1 plants, 1 caught") — all in [5], the users' keys:
       --perturb-seals --perturb-travel --perturb-owntouch --perturb-orphanbeside --perturb-repushbox
       --perturb-homecoming --perturb-orphangc --perturb-blobpeers --perturb-settlecas --perturb-tokenrule
       --perturb-tokenkeep --perturb-quiet --perturb-summary --perturb-mintkeep --perturb-unverified
       --perturb-linkclock --perturb-linkover --perturb-linkoff --perturb-linkpush --perturb-linkstale --perturb-blobsfirst
       --perturb-linkwaits --perturb-mapfirst --perturb-linkcut
"""
import base64, contextlib, importlib.machinery, importlib.util, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SERVER = os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")
NODED = os.environ.get("SWG_NODED") or os.path.join(ROOT, "swg-noded")

# The users' keys [5]: each plant is (the panel's line, what it becomes, the check that must go red).
PLANTS = {
    "seals": ('        if b is not None and uid in (plan.get("escrow") or {}):\n',
              '        if b is not None:\n', "a sealed copy travels only for a bucket the transfer moves"),
    "travel": ('    return {k: v for k, v in ent.items() if k != "xfer"} if isinstance(ent, dict) else ent\n',
               '    return ent\n', "a slot leaves without its own arrivals"),
    "owntouch": ('        else:\n            continue\n        cur["xfer"] = xs\n',
                 '        else:\n            xs.append(arr)\n        cur["xfer"] = xs\n',
                 "⚠️ a user slot of this panel's own is NEVER touched"),
    "orphanbeside": ('        elif cur.get("unlock_by_sk") == by or uid == SUB_ORPHAN or link:\n',
                     '        elif cur.get("unlock_by_sk") == by or link:\n', "the orphan bucket with a key of its own keeps it"),
    "repushbox": ("if landing and isinstance(sealed, dict) else None", "if isinstance(sealed, dict) else None",
                  "⚠️ a re-push (whoever holds the node's token"),
    "homecoming": ('            landing = fresh or homecoming\n', '            landing = fresh\n',
                   "the push that lands the node keeps its sealed copies"),
    "orphangc": ("must not drop it.\n        blobs = sub_gc_orphan(deps, roster) if uid == SUB_ORPHAN else sub_gc_user(deps, uid, roster)\n",
                 "must not drop it.\n        blobs = sub_gc_user(deps, uid, roster)\n", "⚠️ storing an unassigned device's config keeps"),
    "blobpeers": ('out[uid]["blob_peers"] = sorted(blobs)', 'out[uid]["blob_peers"] = []',
                  "...and, for the orphan bucket with an arrival"),
    "settlecas": ('        if unl is not None and rec.get("unlock_by_sk") != arrived:\n', "        if False:\n",
                  "the take-over replaces ONLY the exact wrap examined"),
    "tokenrule": (" or not isinstance(tarr, str) or not tarr\n", "\n",
                  "...and only in place of the wrap the browser examined"),
    "tokenkeep": ('        if not body.get("link") and tbs is not None and rec.get("token_by_sk") == tarr:\n', "        if tbs is not None:\n",
                  "⚠️ a link rotated here while the pass ran keeps its token"),
    "quiet": ('if unl is not None and not body.get("quiet") else None', "if unl is not None else None",
              "...and a `quiet` one writes no row"),
    "summary": ("            if not isinstance(n, int) or isinstance(n, bool) or not 0 < n <= 1000000:\n",
                "            if False:\n", "...a summary that is not a count is refused"),
    "mintkeep": ('            if not v.get("ivk_pub"):\n                v["ivk_pub"] = pub',
                 '            if True:\n                v["ivk_pub"] = pub', "⚠️ ...and a pair that exists is never replaced"),
    "unverified": ('            if not meta["verified"]:\n', "            if False:\n",
                   "⚠️ ...nor to a self-signed certificate"),
    "linkclock": ("ent[k] = min(int(nowv), int(ent[k]) + off)", "ent[k] = int(ent[k])",
                  "⚠️ the sender's clock an hour ahead"),
    "linkover": ("        if sha and uid not in smap and at >= _sub", "        if sha and at >= _sub",
                 "⚠️ a newer link is only noted"),
    "linkoff": ('uid not in smap and at >= _sub_link_at({"disabled_at": cur.get("disabled_at")}):', "uid not in smap:",
                "a link turned off here since does not come back"),
    "linkpush": ("        if landing and cur.get(", "        if cur.get(", "⚠️ a re-push notes no link"),
    "linkstale": ('        if link and int(link.get("at") or 0) > _sub_link_at(rec):\n', "        if link:\n",
                  "⚠️ a link changed here meanwhile stays"),
    "linkwaits": ("(kept or x.get(\"by_sk\") != arrived)", "x.get(\"by_sk\") != arrived", "⚠️ a slot taken over without its newer link"),
    "linkcut": ('at >= _sub_link_at({"disabled_at": cur.get("disabled_at")}):', "at >= here:", "⚠️ a push cut before the public links were written"),
    "mapfirst": ("            save_sub_escrow(deps, esc)\n            save_sub_users(deps, smap)\n",
                 "            save_sub_users(deps, smap)\n            save_sub_escrow(deps, esc)\n", "the keys are written before the public links"),
    "blobsfirst": ("            save_sub_escrow(deps, esc)\n            save_sub_users(deps, smap)\n", "",
                   "the configs are written before the keys that open them"),
}
_plant = next((a[len("--perturb-"):] for a in sys.argv[1:] if a.startswith("--perturb-")), None)
if _plant is not None:
    if _plant not in PLANTS:
        print("unknown plant " + _plant); sys.exit(2)
    _old, _new, _must = PLANTS[_plant]
    _src = open(SERVER, encoding="utf-8").read()
    if _src.count(_old) != 1:
        print("  %s STALE ANCHOR (%d) — this plant would plant nothing" % (_plant, _src.count(_old))); sys.exit(1)
    # beside the panel, named for this process: the plant runner runs a gate's plants side by side
    _cp = os.path.join(os.path.dirname(SERVER), ".perturb-xfer-%d-swg-panel-server" % os.getpid())
    try:
        with open(_cp, "w", encoding="utf-8") as f:
            f.write(_src.replace(_old, _new))
        _r = subprocess.run([sys.executable, os.path.abspath(__file__)], env=dict(os.environ, SWG_PANEL_SERVER=_cp),
                            capture_output=True, text=True, timeout=300)
    finally:
        with contextlib.suppress(OSError):
            os.unlink(_cp)
    _red = ("FAIL " + _must) in _r.stdout and _r.returncode != 0
    print("  %-13s %s" % (_plant, "caught" if _red else ("CRASHED" if "Traceback" in _r.stderr else "NOT CAUGHT")))
    print("1 plants, %d caught" % _red)
    sys.exit(0 if _red else 1)

FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:200]) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


def load(path, name, env=None):
    for k, v in (env or {}).items():
        os.environ[k] = v
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    loader.exec_module(mod)
    return mod


_STATE = tempfile.mkdtemp(prefix="swg-xfer-selftest-")
S = load(SERVER, "swgpanel_xfer")
N = load(NODED, "swgnoded_xfer", env={"SWG_NODED_STATE": _STATE,
                                      "SWG_AGENT_CONFIG": os.path.join(_STATE, "config.json")})

BOOT = "https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh"

print("\n[1] the paste — only two of the five enrolment shapes can BE one (§3.2)")
g = S.transfer_parse("curl -fsSL %s | sudo bash -s node -key ABCDEFGHIJKLMNOP1234 -host https://p.example.org:8443" % BOOT)
check("the bare-metal one-liner yields url + token",
      g == {"url": "https://p.example.org:8443", "token": "ABCDEFGHIJKLMNOP1234", "kind": "baremetal"}, g)
g = S.transfer_parse("curl -fsSL %s | sudo bash -s docker node -key ABCDEFGHIJKLMNOP1234 -host https://p.example.org/swg" % BOOT)
check("the docker one-liner is recognised as docker, and a mount base survives",
      g["kind"] == "docker" and g["url"] == "https://p.example.org/swg", g)
g = S.transfer_parse("curl -fsSL %s | sudo bash -s node -key ABCDEFGHIJKLMNOP1234 -host p.example.org" % BOOT)
check("a bare host is read as https — never as an unencrypted push", g["url"] == "https://p.example.org", g)
# the sudo-rs-safe shape every screen hands out since 2026-10-07 (js/sheets-crud.js bootCmd): the script as an argument of
# `bash -c`, so sudo's stdin is the terminal. Both shapes are pasted for a long while yet, and both must read the same.
g = S.transfer_parse('sudo bash -c "$(curl -fsSL %s)" -- node -key ABCDEFGHIJKLMNOP1234 -host https://p.example.org:8443' % BOOT)
check("the bash -c one-liner yields url + token, bare-metal",
      g == {"url": "https://p.example.org:8443", "token": "ABCDEFGHIJKLMNOP1234", "kind": "baremetal"}, g)
g = S.transfer_parse('sudo bash -c "$(curl -fsSL %s)" -- docker node -key ABCDEFGHIJKLMNOP1234 -host https://p.example.org/swg' % BOOT)
check("the bash -c docker one-liner is recognised as docker", g["kind"] == "docker" and g["url"] == "https://p.example.org/swg", g)
ok_, why_ = (lambda t: (False, str(t)))("")
try:
    S.transfer_parse('sudo bash -c "$(curl -fsSL %s)" -- node -host https://p.example.org' % BOOT)
except Exception as e:
    why_ = str(e)
check("a bash -c one-liner missing its key is told so, not 'neither'", "-key" in why_, why_)


# ── the TRANSFER TOKEN: the shape the Transfer window actually asks for ───────────────────────
# One value carrying the target's address and a key valid there, minted in the browser. It exists because
# the enrolment COMMAND was the wrong thing to ask for: it is a carrier for these same two values, and the
# declarative (NixOS) shape has no `-key` in it at all.
def xtok(url, token, kind=""):
    raw = json.dumps({"u": url, "t": token, "k": kind}).encode()
    return "swgx1_" + base64.urlsafe_b64encode(raw).decode().rstrip("=")

def parsed(text):
    """…as a VALUE, never as an exception. A positive check that raises aborts the file, so one regression
    here would hide every check after it — including the refusals, which are the half that protects."""
    try:
        return S.transfer_parse(text)
    except Exception as e:
        return {"url": None, "token": None, "kind": None, "raised": str(e)}

g = parsed(xtok("https://p.example.org:8443", "ABCDEFGHIJKLMNOP1234"))
check("a transfer token yields the same url + token a command would",
      g["url"] == "https://p.example.org:8443" and g["token"] == "ABCDEFGHIJKLMNOP1234", g)
g = parsed(xtok("https://p.example.org/swg", "ABCDEFGHIJKLMNOP1234"))
check("...with a mount base preserved", g["url"] == "https://p.example.org/swg", g)
g = parsed("  " + xtok("p.example.org", "ABCDEFGHIJKLMNOP1234") + "\n")
check("...surviving the whitespace a paste brings, and defaulting to https",
      g["url"] == "https://p.example.org", g)
check("...and claiming no install kind, because a transfer installs nothing", g["kind"] == "", g)


def refuses(text, frag):
    try:
        S.transfer_parse(text)
        return False, "parsed"
    except S.TransferError as e:
        return (frag.lower() in str(e).lower()), str(e)

ok, why = refuses("sudo install -d -m 700 /etc/swg-secrets\n"
                  "printf %s 'TOKENTOKENTOKENTOKEN' | sudo tee /etc/swg-secrets/swg-node-token >/dev/null",
                  "declarative")
check("the NixOS native shape is refused BY NAME — it carries no -key at all", ok, why)
ok, why = refuses("printf 'NODE_TOKEN=%s\\n' 'TOKENTOKENTOKENTOKEN' | sudo tee /etc/swg-secrets/swg-node.env",
                  "declarative")
check("...and so is the podman one", ok, why)
ok, why = refuses('{ services.swg-node = { enable = true; panelUrl = "https://p"; '
                  'tokenFile = "/etc/swg-secrets/swg-node-token"; }; }', "declarative")
check("...and the flake block, which carries the URL but no token", ok, why)
ok, why = refuses("", "transfer token")
check("an empty paste says what to paste", ok, why)
ok, why = refuses("swgx1_" + "!!!!not-base64!!!!", "looks like a transfer token")
check("a mangled token is answered AS a token, not as 'that is not a command'", ok, why)
ok, why = refuses(xtok("https://p.example.org", "short"), "no usable node key")
check("a token carrying too short a key is refused, not passed to the far panel", ok, why)
ok, why = refuses(xtok("", "ABCDEFGHIJKLMNOP1234"), "no usable panel address")
check("...and one carrying no address says so", ok, why)
ok, why = refuses("swgx1_" + base64.urlsafe_b64encode(b"not json at all").decode().rstrip("="), "damaged")
check("...and one whose payload is not readable says THAT, rather than blaming the operator", ok, why)
ok, why = refuses("curl -fsSL %s | sudo bash -s node -host https://p.example.org" % BOOT, "-key")
check("a command with no -key names what is missing", ok, why)
ok, why = refuses("curl -fsSL %s | sudo bash -s node -key ABCDEFGHIJKLMNOP1234 -host ///" % BOOT, "usable address")
check("an unusable -host is refused rather than half-parsed", ok, why)

print("\n[2] the strip — a Transfer crosses a VAULT, and a rebuild does not")
REC = {"id": "n1", "name": "edge-01", "endpoint_host": "edge.example.org", "mesh_gen": 3,
       "token_hash": "pbkdf2_sha256$1$x", "token_sha": "aa" * 32,
       "superseded_box": {"token_hash": "old"}, "rebuild": {"at": 1}, "create": {"awg0": {}},
       "fp": {"baselines": [{"id": "b1"}]},
       "links": {"l1": {"psk": "MESHPSK", "iface": "wgm1"}},
       "ifaces": {"awg0": {"public_key": "SRVPUB", "listen_port": 51820,
                           "key_blob": {"pub": "SRVPUB", "vault": "V-A"},
                           "_synced": {"mtu": 1420}, "_drift": {}},
                  # a mesh-managed link, exactly as every node on the live fleet carries two of
                  "swg_3be755fd": {"system": True, "link_id": "l1", "public_key": "MESHPUB"}},
       "wdtt": {"wdtt1": {"fork": "amurcanov", "key_blob": {"pub": "W", "vault": "V-A"}}},
       "csqtt": {"csqtt1": {"listen": "0.0.0.0:46000"}}}
clean, stripped = S.transfer_strip(json.loads(json.dumps(REC)))
check("every sealed key is stripped, in all three places it can live",
      "key_blob" not in clean["ifaces"]["awg0"] and "key_blob" not in clean["wdtt"]["wdtt1"], clean)
check("...and each one is NAMED, so the pre-flight can say what does not travel",
      sorted((x["kind"], x["iface"]) for x in stripped) == [("iface", "awg0"), ("wdtt", "wdtt1")], stripped)
check("the mesh does not travel — its links belong to the fleet being left",
      "links" not in clean, clean.get("links"))
check("...BOTH halves of it: the mesh-managed INTERFACE records go with the links",
      "swg_3be755fd" not in clean["ifaces"] and "awg0" in clean["ifaces"], sorted(clean["ifaces"]))
check("...but the mesh GENERATION does, so the far panel can name new links past the running ones",
      clean.get("mesh_gen") == 3, clean.get("mesh_gen"))
check("the lockout bookkeeping does not travel", not any(k in clean for k in
      ("token_hash", "token_sha", "superseded_box")), sorted(clean))
check("...nor the in-flight acks, nor the stored baselines",
      not any(k in clean for k in ("create", "rebuild", "fp")), sorted(clean))
check("...nor the convergence state, which the far panel rebuilds by syncing",
      "_synced" not in clean["ifaces"]["awg0"] and "_drift" not in clean["ifaces"]["awg0"],
      clean["ifaces"]["awg0"])
check("everything else is MIRRORED — the default is carry, not drop",
      clean["ifaces"]["awg0"] == {"public_key": "SRVPUB", "listen_port": 51820}
      and clean["endpoint_host"] == "edge.example.org" and clean["csqtt"] == REC["csqtt"], clean)
check("⚠️ the input is NOT mutated — the caller's record is still the panel's own",
      "key_blob" in REC["ifaces"]["awg0"], REC["ifaces"]["awg0"])
# The one distinction §3.2 spells out: `key_blob` is KEPT by a rebuild and STRIPPED by a transfer.
kept, _acts = S.fp_transform(json.loads(json.dumps(REC)), "rebuild", {"before_ips": [], "after_ips": []})
check("⚠️ …and a REBUILD keeps the sealed key — the two must not share a helper",
      "key_blob" in (kept.get("ifaces") or {}).get("awg0", {}), kept.get("ifaces"))

print("\n[3] the sections a moving roster needs (§2)")
check("a rebuild is judged on the two sections it can move",
      S.fp_sections("rebuild") == ("residue", "render"), S.fp_sections("rebuild"))
check("a transfer adds intent and external", S.fp_sections("transfer")
      == ("residue", "render", "intent", "external"), S.fp_sections("transfer"))
check("an unknown op still gets sections — never an empty capture that diffs clean",
      S.fp_sections("nonsense") == ("residue", "render"), S.fp_sections("nonsense"))
ROSTER = {"users": {"u1": {"name": "alice"}},
          "peers": {"p1": {"user_id": "u1", "title": "laptop", "pubkey": "K1", "psk": "PSK1",
                           "targets": [{"node": "n1", "iface": "awg0", "ip": "10.0.0.5", "type": "awg"}]},
                    "p2": {"user_id": "u1", "title": "phone", "pubkey": "K2", "psk": "PSK2",
                           "targets": [{"node": "n1", "iface": "awg0", "ip": "10.0.0.6", "type": "awg"}]}}}
i1 = S._fp_intent_for_node({}, {"n1": REC}, "n1", ROSTER)
r2 = {"users": ROSTER["users"], "peers": {k: ROSTER["peers"][k] for k in ("p2", "p1")}}
i2 = S._fp_intent_for_node({}, {"n1": REC}, "n1", r2)
check("`intent` is keyed by public key, so two panels holding the same peers agree byte-for-byte",
      S._fp_hash(i1) == S._fp_hash(i2), (sorted(i1.get("awg0", {})), sorted(i2.get("awg0", {}))))
check("...and it carries the PSK as an identity, never as a secret",
      i1["awg0"]["K1"]["preshared_key"] == S._fp_secret("psk", "PSK1"), i1["awg0"]["K1"])
check("...while a DIFFERENT peer set moves the hash", S._fp_hash(i1) != S._fp_hash(
      S._fp_intent_for_node({}, {"n1": REC}, "n1", {"users": ROSTER["users"],
                                                    "peers": {"p1": ROSTER["peers"]["p1"]}})))
e1 = S._fp_external({"panel_settings": {"vk_link": "https://vk.example/me"}, "fleet": {}})
e2 = S._fp_external({"panel_settings": {"vk_link": "https://vk.example/someone-else"}, "fleet": {}})
check("`external` carries the panel-wide VK fallback as an identity, and it MOVES between panels",
      e1["vk_link"] and e1["vk_link"] != e2["vk_link"], (e1["vk_link"], e2["vk_link"]))
check("...and never the link itself, because the tree is stored on disk as a baseline",
      "vk.example" not in json.dumps(e1), e1)

print("\n[4] the node's half — the re-point is a CANDIDATE until the far panel answers")
CALLS = []
def fake_verify(ok_for):
    def _v(url, token, panel):
        CALLS.append({"url": url, "token": token, "verify": bool(panel.get("verify")),
                      "fp": panel.get("fingerprint") or ""})
        return ok_for(url, token, panel)
    return _v

def promote(cand, ok_for, panel=None):
    CALLS.clear()
    N._XFER["cand"] = dict(cand) if cand else None
    p = panel if panel is not None else {"url": "https://a.example", "token": "TOK-A",
                                         "verify": False, "fingerprint": "aa" * 32}
    cfg = {"panel": dict(p)}
    _orig = N._verify_panel
    N._verify_panel = fake_verify(ok_for)
    try:
        return N._promote_transfer(p, cfg), p
    finally:
        N._verify_panel = _orig

CAND = {"url": "https://b.example", "token": "TOK-B", "fp": "bb" * 32, "verify": False}
out, p = promote(CAND, lambda u, t, pn: False)
check("a target that never answers does NOT take the node — nothing is lost", out is None
      and p["url"] == "https://a.example" and p["token"] == "TOK-A", (out, p))
check("...and the candidate is KEPT, so the next pass tries again", N._XFER["cand"] is not None)
check("...and it was tried under BOTH postures, verified first then pinned",
      [c["verify"] for c in CALLS] == [True, False] and CALLS[1]["fp"] == "bb" * 32, CALLS)
out, p = promote(CAND, lambda u, t, pn: bool(pn.get("verify")))
check("a CA-verified target is adopted with no pin at all", out == "https://b.example/api/node/sync"
      and p["verify"] is True and "fingerprint" not in p, (out, p))
check("...with the far panel's OWN token, which is the whole point of the exchange",
      p["token"] == "TOK-B" and p["url"] == "https://b.example", p)
check("...and the candidate is consumed", N._XFER["cand"] is None)
out, p = promote(CAND, lambda u, t, pn: pn.get("fingerprint") == "bb" * 32)
check("a self-signed target is adopted ONLY against the certificate the sending panel saw",
      out and p["fingerprint"] == "bb" * 32 and p["verify"] is False, (out, p))
out, p = promote({**CAND, "fp": ""}, lambda u, t, pn: not pn.get("verify"))
check("⚠️ …and with no fingerprint to pin, an unverifiable target is NOT adopted on trust",
      out is None, (out, p))
check("the promotion mirrors the credential beside the URL — a container recreate must not undo it",
      os.path.exists(os.path.join(_STATE, "panel-token")), sorted(os.listdir(_STATE)))

_learn = lambda reply, panel=None: (N._learn_transfer(panel or {"url": "https://a.example"}, reply),
                                    N._XFER["cand"])[1]
N._persist_transfer(None)
check("a sync reply carrying no transfer leaves no candidate", _learn({}) is None)
c = _learn({"transfer": {"url": "https://b.example", "token": "TOK-B", "fp": "CC" * 32, "verify": False}})
check("...one that does is learned, and the fingerprint normalised", (c or {}).get("fp") == "cc" * 32, c)
check("...and it SURVIVES A RESTART — a transfer must not be lost to a reboot mid-flight",
      (N._XFER.update({"cand": None}), N._load_transfer(), (N._XFER["cand"] or {}).get("token"))[2] == "TOK-B")
check("⚠️ …and the panel withdrawing it drops it — a cancelled transfer must not leave another "
      "fleet's credential on the box", _learn({}) is None)
check("a candidate naming the panel we already dial is not a transfer at all",
      _learn({"transfer": {"url": "https://a.example/", "token": "X", "fp": "", "verify": True}}) is None)

print("\n[5] the users' keys — what travels, what lands, and the take-over the far browser asks for (TRANSFER-KEYS-PLAN)")
BOX = {"eph": "E", "ct": "C", "mac": "M"}
_plan = {"escrow": {"u1": {}, S.SUB_ORPHAN: {}}}
_s = S.transfer_seals(_plan, {"u1": BOX, "u2": BOX, S.sub_exit_bucket("n1"): BOX, S.SUB_ORPHAN: {"eph": "E", "ct": "", "mac": "M"}})
check("a sealed copy travels only for a bucket the transfer moves, and only well-formed (a router-key bucket never)",
      _s == {"u1": BOX}, _s)
check("...one over the size bound is dropped", S.transfer_seals(_plan, {"u1": {**BOX, "ct": "x" * 9000}}) == {})
check("a slot leaves without its own arrivals (wraps from a third panel, boxes sealed to THIS vault)",
      S._xfer_travel({"unlock_by_sk": "A1", "xfer": [{"by_sk": "Z"}]}) == {"unlock_by_sk": "A1"})

def land(esc, arriving, sealed=None, url="https://a.example"):
    return S.transfer_receive_escrow(json.loads(json.dumps(esc)), arriving, sealed, url)
e = land({}, {"u1": {"unlock_by_sk": "A1", "token_by_sk": "TA", "xfer": [{"by_sk": "Z", "from": "C"}]}}, {"u1": BOX})
check("no slot here: the arriving one is stored, noted as an arrival with its sealed copy, the sender's own notes dropped",
      e["u1"] == {"unlock_by_sk": "A1", "token_by_sk": "TA",
                  "xfer": [{"from": "https://a.example", "by_sk": "A1", "sealed": BOX}]}, e)
e = land({"u1": {"unlock_by_sk": "A1", "xfer": [{"from": "https://a.example", "by_sk": "A1"}]}},
         {"u1": {"unlock_by_sk": "A1"}}, {"u1": BOX})
check("a second landing of the same wrap (another node of the same user) refreshes the note's sealed copy — still one note",
      e["u1"]["xfer"] == [{"from": "https://a.example", "by_sk": "A1", "sealed": BOX}], e)
BOX2 = {"eph": "E2", "ct": "C2", "mac": "M2"}
e = S.transfer_receive_escrow({"u1": {"unlock_by_sk": "A1", "xfer": [{"from": "https://a.example", "by_sk": "A1", "sealed": BOX}]}},
                              {"u1": {"unlock_by_sk": "A1"}}, {"u1": BOX2}, "https://a.example", landing=False)
check("...a re-push leaves it as the landing push did — its own copy is not kept", e["u1"]["xfer"] == [
      {"from": "https://a.example", "by_sk": "A1", "sealed": BOX}], e)
e = land({"u1": {"unlock_by_sk": "A1", "token_by_sk": "TA"}}, {"u1": {"unlock_by_sk": "A1"}}, {"u1": BOX})
check("a slot that came on an older panel (no note) gets one when the same wrap arrives again",
      e["u1"]["xfer"] == [{"from": "https://a.example", "by_sk": "A1", "sealed": BOX}] and e["u1"]["token_by_sk"] == "TA", e)
e = land({"u1": {"unlock_by_sk": "B1"}}, {"u1": {"unlock_by_sk": "A1"}}, {"u1": BOX})
check("⚠️ a user slot of this panel's own is NEVER touched — a homecoming holds the same key under its own wrap",
      e["u1"] == {"unlock_by_sk": "B1"}, e)
_o = S.SUB_ORPHAN
e = land({_o: {"unlock_by_sk": "B0"}}, {_o: {"unlock_by_sk": "A0"}}, {_o: BOX})
check("the orphan bucket with a key of its own keeps it, and notes the arriving key beside it",
      e[_o]["unlock_by_sk"] == "B0" and e[_o].get("xfer") == [{"from": "https://a.example", "by_sk": "A0", "sealed": BOX}], e)
e = land(e, {_o: {"unlock_by_sk": "A0"}})
check("...once, however often it arrives", len(e[_o]["xfer"]) == 1, e)
e = land({}, {"u1": {"unlock_by_sk": "A1"}}, {"u1": {"eph": "E"}})
check("a malformed sealed copy is not kept — the arrival goes the paste way", "sealed" not in e["u1"]["xfer"][0], e)
e = S.transfer_receive_escrow({"u1": {"unlock_by_sk": "A1", "xfer": [{"from": "https://a.example", "by_sk": "A1"}]}},
                              {"u1": {"unlock_by_sk": "A1"}, "u2": {"unlock_by_sk": "X2"}}, {"u1": BOX, "u2": BOX},
                              "https://a.example", landing=False)
check("⚠️ a re-push (whoever holds the node's token, the node itself among them) lands its slots but NO sealed "
      "copy — anyone with the vault's public key can seal one", e["u1"]["xfer"] == [{"from": "https://a.example", "by_sk": "A1"}]
      and e["u2"]["xfer"] == [{"from": "https://a.example", "by_sk": "X2"}], e)
# The door decides which push lands; read in its source, as the door needs a whole panel to run.
_SRC = open(SERVER, encoding="utf-8").read()
_door = _SRC[_SRC.index("    def _node_transfer(self):"):]
_door = _door[:_door.index("\n    def ", 10)]
check("the push that lands the node keeps its sealed copies — onto a new node here, or one of ours coming home (whose users "
      "made on the other panel would otherwise need its key pasted here)",
      "landing = fresh or homecoming\n" in _door and 'b.get("escrow_sealed"), src.get("url"), landing=landing, links=links)' in _door)
check("the configs are written before the keys that open them (a browser between the two would forget the unassigned devices' key)",
      -1 < _door.find("save_sub_blobs(deps, uid, store)") < _door.find("save_sub_escrow(deps, esc)"))
check("the keys are written before the public links (a user enabled with no key here would be given a new one by the browser)",
      -1 < _door.find("save_sub_escrow(deps, esc)") < _door.find("save_sub_users(deps, smap)"))

# ── the link of a user both panels know: the one changed last wins (card transfer-backlog)
def links(esc, smap, arriving, subs, sent=1000, now=1000, landing=True):
    esc, smap = json.loads(json.dumps(esc)), json.loads(json.dumps(smap))
    arr, ln = S.transfer_receive_links(esc, smap, arriving, subs, sent, now, landing=landing)
    return S.transfer_receive_escrow(esc, arr, {"u1": BOX}, "https://a.example", landing=landing, links=ln), smap, ln
_H = lambda s, on=True: {"u1": {"token_sha": s, "enabled": on}}
_here = {"u1": {"unlock_by_sk": "B1", "token_by_sk": "TB1", "rotated": 100}}
_there = lambda at, **k: {"u1": {"unlock_by_sk": "A1", "token_by_sk": "TA2", "rotated": at, **k}}
e, m, ln = links(_here, _H("H1"), _there(200), _H("H2"))
_L = {"at": 200, "sha": "H2", "enabled": True, "token_by_sk": "TA2"}
check("⚠️ a newer link is only noted, whatever it says — the one held here stays until this vault's browser proves the arrival",
      m == _H("H1") and e["u1"]["unlock_by_sk"] == "B1" and e["u1"]["token_by_sk"] == "TB1"
      and e["u1"]["xfer"] == [{"from": "https://a.example", "by_sk": "A1", "sealed": BOX, "link": _L}], (m, e))
e, m, ln = links({"u1": {"unlock_by_sk": "A1", "token_by_sk": "TA1", "rotated": 100, "xfer": [{"from": "x", "by_sk": "A1"}]}},
                 _H("H1"), _there(200), _H("H2"))
check("...on the slot's own note too, while it is not taken over", len(e["u1"]["xfer"]) == 1
      and e["u1"]["xfer"][0].get("link") == _L and m == _H("H1"), (m, e))
check("an older link, one changed at the same second, and the same link are no news",
      not links(_here, _H("H1"), _there(50), _H("H0"))[2] and not links(_here, _H("H1"), _there(100), _H("H2"))[2]
      and not links(_here, _H("H1"), _there(200), _H("H1"))[2])
# made at 3800 by a clock an hour ahead (sent at 4600 = 1000 here): it was changed at 200 here; ours, at 300, is the later one
check("⚠️ the sender's clock an hour ahead brings no older link back", not links({"u1": {**_here["u1"], "rotated": 300}}, _H("H1"),
      _there(3800), _H("H2"), sent=4600)[2])
ln = links(_here, _H("H1"), _there(200 - 3600), _H("H2"), sent=1000 - 3600)[2]
check("...and one an hour behind hides no newer one", (ln.get("u1") or {}).get("at") == 200, ln)
ln = links(_here, _H("H1"), _there(9999), _H("H2"))[2]
check("...no time lies after now: whatever is changed here later is newer", (ln.get("u1") or {}).get("at") == 1000, ln)
_off = {"u1": {"unlock_by_sk": "A1", "rotated": 50, "disabled_at": 200}}
ln = links(_here, _H("H1"), _off, {})[2]
check("a link turned off there since is noted as off", ln == {"u1": {"at": 200, "sha": ""}}, ln)
e, m, ln = links({"u1": {"unlock_by_sk": "B1", "rotated": 50, "disabled_at": 300}}, {}, _there(200), _H("H2"))
check("a link turned off here since does not come back with the next node", m == {} and not ln, (m, ln))
e, m, ln = links({"u1": {"unlock_by_sk": "B1"}}, {}, _there(200), _H("H2"))
check("a user with no link here gets the arriving one at once, and its token is noted", m == _H("H2") and ln.get("u1") == _L, (m, ln))
e, m, ln = links({}, {}, _there(200), _H("H2"))
check("a user new here: the link lands as before, nothing to note", m == _H("H2") and not ln and "link" not in e["u1"]["xfer"][0], (m, e))
# the first push was cut after the escrow, before the public map; the second is a second quicker, so its times come out one earlier
def cut(esc):
    e1, _, _ = links(esc, {}, _there(200), _H("H2"), sent=999)
    return links(e1, {}, _there(200), _H("H2"), sent=1000)
e, m, ln = cut({})
check("⚠️ a push cut before the public links were written, sent again, lands the link of a user new here",
      m == _H("H2") and e["u1"]["unlock_by_sk"] == "A1" and e["u1"]["rotated"] == 201 and len(e["u1"]["xfer"]) == 1, (m, e))
e, m, ln = cut({"u1": {"unlock_by_sk": "B1"}})
check("⚠️ ...and of one this panel knew without a link, its token still noted for the browser",
      m == _H("H2") and e["u1"]["unlock_by_sk"] == "B1" and (e["u1"]["xfer"][0].get("link") or {}).get("sha") == "H2", (m, e))
check("⚠️ a re-push notes no link", not links(_here, _H("H1"), _there(200), _H("H2"), landing=False)[2])

_D = tempfile.mkdtemp(prefix="swg-xfer-keys-")
_deps = {"fleet": {}, "roster_path": os.path.join(_D, "users.json"), "nodes_path": os.path.join(_D, "nodes.json"),
         "sub_dir": os.path.join(_D, "subs"), "node_snaps": {}, "node_seen": {}, "panel_settings": {}, "now": lambda: 1}
json.dump({"users": {"u1": {"name": "alice"}, "u3": {"name": "carol"}},
           "peers": {"pu": {"name": "x"}, "pa": {"name": "y", "user_id": "u1"}}},
          open(_deps["roster_path"], "w"))
S.save_sub_blobs(_deps, S.SUB_ORPHAN, {"pu": {"sec": "S1", "at": 1}, "pa": {"sec": "S2", "at": 1}})
S.nodes_save(_deps["nodes_path"], {"n1": {"id": "n1", "name": "edge", "ifaces": {}, "links": {}}})
S.save_sub_escrow(_deps, {"u1": {"unlock_by_sk": "A1", "token_by_sk": "TA",
                                 "xfer": [{"from": "https://a.example", "by_sk": "A1", "sealed": BOX}]},
                          _o: {"unlock_by_sk": "B0", "xfer": [{"from": "https://a.example", "by_sk": "A0"}]},
                          S.sub_exit_bucket("n1"): {"unlock_by_sk": "X"}})
def _api(m, path, body=None, qs=None):
    return S.api(m, path, qs or {}, body or {}, _deps)
st, r = _api("GET", "/api/sub/users")
_u = ((r or {}).get("data") or {}).get("users") or {}
check("the admin's escrow read carries the arrivals (ciphertext only)", (_u.get("u1") or {}).get("xfer") ==
      [{"from": "https://a.example", "by_sk": "A1", "sealed": BOX}] and "xfer" not in (_u.get(S.sub_exit_bucket("n1")) or {}), _u)
check("...and, for the orphan bucket with an arrival, which devices' configs it holds — an assigned one's too, until it moves",
      (_u.get(_o) or {}).get("blob_peers") == ["pa", "pu"] and "blob_peers" not in (_u.get("u1") or {}), _u.get(_o))
st, r = _api("POST", "/api/sub/blob", {"user_id": _o, "peer_id": "pu", "sec": "S1"})
_ob = S.load_sub_blobs(_deps, _o)
check("⚠️ storing an unassigned device's config keeps an ASSIGNED device's config still waiting in the orphan bucket — its "
      "only copy until it moves (a take-over writes the one and then moves the other)",
      st == 200 and (_ob.get("pa") or {}).get("sec") == "S2" and (_ob.get("pu") or {}).get("sec") == "S1", (st, _ob))
st, r = _api("POST", "/api/sub/escrow/settle", {"user_id": "u1", "arrived": "OTHER", "unlock_by_sk": "B1"})
check("the take-over replaces ONLY the exact wrap examined (409 otherwise)", st == 409
      and S.load_sub_escrow(_deps)["u1"]["unlock_by_sk"] == "A1", (st, r))
st, r = _api("POST", "/api/sub/escrow/settle", {"user_id": "u1", "arrived": "A1", "token_by_sk": "TB"})
_e = S.load_sub_escrow(_deps)
check("a link token is replaced only beside its slot, behind the same check (400 alone, nothing written)", st == 400
      and _e["u1"]["token_by_sk"] == "TA" and _e["u1"]["xfer"], (st, _e.get("u1")))
st, r = _api("POST", "/api/sub/escrow/settle", {"user_id": "u1", "arrived": "A1", "unlock_by_sk": "B1", "token_by_sk": "TB"})
check("...and only in place of the wrap the browser examined (400 without it, nothing written)", st == 400
      and S.load_sub_escrow(_deps)["u1"]["unlock_by_sk"] == "A1", (st, r))
_ev0 = len(S._ev_load(_deps["roster_path"]))
st, r = _api("POST", "/api/sub/escrow/settle", {"user_id": "u1", "arrived": "A1", "unlock_by_sk": "B1", "token_by_sk": "TB",
                                                "token_arrived": "TA"})
_e = S.load_sub_escrow(_deps)
check("...and with it, the slot and the token are re-wrapped and the arrival's note goes", st == 200
      and _e["u1"] == {"unlock_by_sk": "B1", "token_by_sk": "TB"}, (st, _e.get("u1")))
_ev = S._ev_load(_deps["roster_path"])
check("...one row in the activity log, naming the user", len(_ev) == _ev0 + 1 and _ev[-1]["name"] == "alice", _ev[-1:])
S.save_sub_escrow(_deps, {**S.load_sub_escrow(_deps), "u3": {"unlock_by_sk": "A3", "token_by_sk": "TR", "xfer": [{"by_sk": "A3"}]}})
st, r = _api("POST", "/api/sub/escrow/settle", {"user_id": "u3", "arrived": "A3", "unlock_by_sk": "B3", "token_by_sk": "TOLD",
                                                "token_arrived": "TA3", "quiet": True})
_e = S.load_sub_escrow(_deps)
check("⚠️ a link rotated here while the pass ran keeps its token — the slot is taken over, the older token does not come back",
      st == 200 and _e["u3"] == {"unlock_by_sk": "B3", "token_by_sk": "TR"}, (st, _e.get("u3")))
check("...and a `quiet` one writes no row", len(S._ev_load(_deps["roster_path"])) == _ev0 + 1)
st, r = _api("POST", "/api/sub/escrow/settle", {"summary": 990})
_ev = S._ev_load(_deps["roster_path"])
check("the rest of a big pass is ONE row, its count declined by the browser (a thousand users don't push the history out)",
      st == 200 and len(_ev) == _ev0 + 2 and _ev[-1]["verb"] == "Took over more users' encryption keys"
      and _ev[-1]["detail_vars"] == {"count": {"n": 990, "noun": "user"}}, _ev[-1:])
def _status(m, path, body):          # what the panel would answer: an exception is its 500
    try:
        return _api(m, path, body)[0]
    except Exception:
        return 500
check("...a summary that is not a count is refused", _status("POST", "/api/sub/escrow/settle", {"summary": "990"}) == 400
      and _status("POST", "/api/sub/escrow/settle", {"summary": True}) == 400)
st, r = _api("POST", "/api/sub/escrow/settle", {"user_id": _o, "arrived": "A0"})
_e = S.load_sub_escrow(_deps)
check("an arrival settled without a slot (the orphan configs re-encrypted) only forgets the note — the own key stays",
      st == 200 and _e[_o] == {"unlock_by_sk": "B0"}, (st, _e.get(_o)))
st, r = _api("POST", "/api/sub/escrow/settle", {"user_id": S.sub_exit_bucket("n1"), "arrived": "X", "unlock_by_sk": "Y"})
check("a node's router-key bucket is never taken over (404)", st == 404
      and S.load_sub_escrow(_deps)[S.sub_exit_bucket("n1")]["unlock_by_sk"] == "X", (st, r))
S.save_sub_escrow(_deps, {**S.load_sub_escrow(_deps), "u2": {"unlock_by_sk": "A2"}})
st, r = _api("POST", "/api/sub/escrow/settle", {"user_id": "u2", "arrived": "A2", "unlock_by_sk": "B2", "token_by_sk": "T",
                                                "token_arrived": "X"})
check("a token is replaced only on a record that holds one (400, nothing written)", st == 400
      and S.load_sub_escrow(_deps)["u2"] == {"unlock_by_sk": "A2"}, (st, r))
st, r = _api("POST", "/api/sub/escrow/settle", {"user_id": "u2"})
check("...and an arrival must be named", st == 400, (st, r))

# the settle that sets a changed link
def _relink(rec, sub, body):
    S.save_sub_escrow(_deps, {**S.load_sub_escrow(_deps), "u1": rec}); S.save_sub_users(_deps, sub)
    st, r = _api("POST", "/api/sub/escrow/settle", {"user_id": "u1", "arrived": "A1", **body})
    return st, S.load_sub_escrow(_deps)["u1"], S.load_sub_users(_deps)
_note = lambda ln: [{"from": "https://a.example", "by_sk": "A1", "link": ln}]
st, e, m = _relink({**_here["u1"], "xfer": _note(_L)}, _H("H1", False), {"link": True, "token_by_sk": "TB2"})
check("a proved link becomes the user's: its hash, its token under this vault's key, its time; a blocked user's stays suspended",
      st == 200 and e == {"unlock_by_sk": "B1", "token_by_sk": "TB2", "rotated": 200} and m == _H("H2", False), (st, e, m))
st, e, m = _relink({"unlock_by_sk": "A1", "token_by_sk": "TA1", "rotated": 100, "xfer": _note(_L)}, _H("H1"),
                   {"link": True, "unlock_by_sk": "B1", "token_by_sk": "TB2"})
check("...together with its slot", st == 200 and e == {"unlock_by_sk": "B1", "token_by_sk": "TB2", "rotated": 200} and m == _H("H2"), (st, e, m))
st, e, m = _relink({**_here["u1"], "xfer": _note({"at": 200, "sha": ""})}, _H("H1"), {"link": True})
check("...a link turned off there goes off here", st == 200 and m == {} and "token_by_sk" not in e and e.get("disabled_at") == 200, (st, e, m))
st, e, m = _relink({**_here["u1"], "rotated": 300, "xfer": _note(_L)}, _H("H3"), {"link": True, "token_by_sk": "TB2"})
check("⚠️ a link changed here meanwhile stays, and the note goes", st == 200 and m == _H("H3")
      and e == {"unlock_by_sk": "B1", "token_by_sk": "TB1", "rotated": 300}, (st, e, m))
st, e, m = _relink({**_here["u1"], "xfer": _note(_L)}, _H("H1"), {"link": True})
check("...a changed link without its token is refused (400, nothing written)", st == 400 and m == _H("H1") and e.get("xfer"), (st, e, m))
st, e, m = _relink({"unlock_by_sk": "A1", "token_by_sk": "TA1", "rotated": 100, "xfer": _note(_L)}, _H("H1"),
                   {"unlock_by_sk": "B1", "token_by_sk": "TB1", "token_arrived": "TA1"})
check("⚠️ a slot taken over without its newer link keeps the note (nothing here opened that link: it waits for the paste)",
      st == 200 and e == {"unlock_by_sk": "B1", "token_by_sk": "TB1", "rotated": 100, "xfer": _note(_L)} and m == _H("H1"), (st, e, m))
st, e, m = _relink({"unlock_by_sk": "A1", "token_by_sk": "TA1", "rotated": 300, "xfer": _note(_L)}, _H("H3"),
                   {"unlock_by_sk": "B1", "token_by_sk": "TB3", "token_arrived": "TA1"})
check("...an older one's note goes with the slot", st == 200 and "xfer" not in e, (st, e, m))
S.save_sub_escrow(_deps, {**S.load_sub_escrow(_deps), "u1": {"unlock_by_sk": "B1", "xfer": _note(_L)}}); S.save_sub_users(_deps, _H("H2"))
_clock, _deps["now"] = _deps["now"], lambda: 300        # after the link was noted, as it is in life
_api("POST", "/api/sub/user/disable", {"user_id": "u1"})
_deps["now"] = _clock
st, r = _api("POST", "/api/sub/escrow/settle", {"user_id": "u1", "arrived": "A1", "link": True, "token_by_sk": "TB2"})
check("a link turned off here before its token was taken over does not come back with it", st == 200 and S.load_sub_users(_deps) == {},
      S.load_sub_users(_deps))

# a vault with no key pair (made before 1.4.0, escrow never turned on) gets one at its browser's unlock; escrow stays as it is
S.save_sub_vault(_deps, {"sk_by_pw": "W", "ivk_enabled": False})
st, r = _api("POST", "/api/sub/ivk", {"mint": True, "ivk_pub": "P1", "ivk_priv_by_sk": "K1"})
_v = S.load_sub_vault(_deps)
check("a vault with no key pair is given the browser's — and interface-key escrow stays off", st == 200
      and _v.get("ivk_pub") == "P1" and _v.get("ivk_priv_by_sk") == "K1" and _v.get("ivk_enabled") is False, (st, _v))
st, r = _api("POST", "/api/sub/ivk", {"mint": True, "ivk_pub": "P2", "ivk_priv_by_sk": "K2"})
_v = S.load_sub_vault(_deps)
check("⚠️ ...and a pair that exists is never replaced — every escrowed interface key is sealed to it", st == 200
      and _v.get("ivk_pub") == "P1" and _v.get("ivk_priv_by_sk") == "K1", (st, _v))
check("...a mint without both halves is refused", _api("POST", "/api/sub/ivk", {"mint": True, "ivk_pub": "P3"})[0] == 400)

# the commit's refusals, with the far panel answered in-process
_orig_call = S.transfer_call
_WHO = {"vault_pub": "VP"}
_META = {"verified": True}
S.transfer_call = lambda url, token, path, obj=None, timeout=25, pin="": (
    200, {"ok": True, "data": {"name": "b", **_WHO}}, {"fp": "", **_META})
try:
    _tok = "T" * 20
    st, r = _api("POST", "/api/nodes/transfer/preflight", {"node": "n1", "paste": xtok("https://b.example", _tok)})
    check("the pre-flight names the far vault's public key", st == 200
          and ((r.get("data") or {}).get("target") or {}).get("vault_pub") == "VP", (st, r))
    _WHO.clear()
    st, r = _api("POST", "/api/nodes/transfer/preflight", {"node": "n1", "paste": xtok("https://b.example", _tok)})
    check("...and an older far panel (it does not say) reads as None, not as 'no vault'", st == 200
          and ((r.get("data") or {}).get("target") or {}).get("vault_pub") is None, (st, r))
    _WHO["vault_pub"] = "VP"
    st, r = _api("POST", "/api/nodes/transfer", {"node": "n1", "paste": xtok("http://b.example", _tok),
                                                 "sealed": {"u1": BOX}, "seal_to": "VP"})
    check("⚠️ sealed keys never go over plain HTTP", st == 400 and r.get("code") == "sealed_http", (st, r))
    st, r = _api("POST", "/api/nodes/transfer", {"node": "n1", "paste": xtok("https://b.example", _tok),
                                                 "sealed": {"u1": BOX}, "seal_to": "OLD"})
    check("...nor to a vault that is not the one answering now (409)", st == 409 and r.get("code") == "vault_changed", (st, r))
    _META["verified"] = False
    st, r = _api("POST", "/api/nodes/transfer", {"node": "n1", "paste": xtok("https://b.example", _tok),
                                                 "sealed": {"u1": BOX}, "seal_to": "VP"})
    check("⚠️ ...nor to a self-signed certificate — whoever answered the check first named the vault key", st == 400
          and r.get("code") == "sealed_unverified", (st, r))
    _META["verified"] = True
    st, r = _api("POST", "/api/nodes/transfer", {"node": "n1", "paste": xtok("https://b.example", _tok),
                                                 "sealed": {"u1": BOX}, "seal_to": "VP"})
    check("...and the right vault over HTTPS passes those gates (this node is not reporting, so it stops there)",
          st == 400 and r.get("code") == "not_reporting", (st, r))
finally:
    S.transfer_call = _orig_call

import shutil
shutil.rmtree(_D, ignore_errors=True)
shutil.rmtree(_STATE, ignore_errors=True)
print()
if FAILS:
    print("FAILED: " + ", ".join(FAILS)); sys.exit(1)
print("ALL PASS")
