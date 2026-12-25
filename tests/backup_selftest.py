"""Self-test — THE BACKUP FILE: what goes in, that it is one moment, that damage and a wrong password are told apart, and
that a cut-off making leaves nothing behind. Drives the panel's own functions on a state dir made here.

Run: python3 tests/backup_selftest.py      (0 = pass)
     --perturb       the sum is not compared: a damaged file must then pass, and the gate go red
     --perturb-seen  a rebuild does not read what was kept of a node that has not reported
     --perturb-vault a WARP account sealed for an earlier vault is promised back
     --perturb-size  an appended file is read to its end, not to the size it had at the moment of the copy
"""
import gzip, hashlib, importlib.machinery, importlib.util, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.environ.get("SWG_PANEL_SERVER") or os.path.join(HERE, "..", "swg-panel-server")
os.environ["SWG_NO_REEXEC"] = "1"
FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


src = open(PANEL, encoding="utf-8").read()
for flag, old, new in (
        ("--perturb", 'if not hmac.compare_digest(_backup_sum(f, line, key).encode(), str(head.get("sum")).encode()):', "if False:"),
        ("--perturb-seen", "snaps.get(nid) or load_json(os.path.join(_backup_state_dir(deps), \"nodes-seen.json\"), {}).get(nid) or {}", "snaps.get(nid) or {}"),
        ("--perturb-vault", 'if _ivk_now_rb and (x.get("key_blob") or {}).get("vault") == _ivk_now_rb else "account"', 'if (x.get("key_blob") or {}).get("ct") else "account"'),
        ("--perturb-size", "got.append((arc, t, os.path.getsize(t)))", "got.append((arc, path, os.path.getsize(path)))")):
    if flag in sys.argv:
        assert src.count(old) == 1, "anchor lost: " + flag
        src = src.replace(old, new)
T = tempfile.mkdtemp(prefix="swg-backup-")
mod = os.path.join(T, "swg-panel-server")
open(mod, "w", encoding="utf-8").write(src)
spec = importlib.util.spec_from_loader("panel", importlib.machinery.SourceFileLoader("panel", mod))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

S = os.path.join(T, "state")
FILES = {"users.json": json.dumps({"users": {"u1": {}, "u2": {}}, "peers": {"p1": {}, "p2": {}, "p3": {}}}),
         "nodes.json": json.dumps({"n1": {"name": "msk", "create": {"awg9": {}}}}), "panel-settings.json": "{}",
         "events.jsonl": '{"eid":1}\n', "turn-ips.json": "{}", "subs/vault.json": '{"salt":"x"}', "subs/users.json": "{}",
         "subs/blobs/u1.json": "{}", "history/index.json": "[]", "history/base.bin": "B" * 5000, "history/day-2026-12.bin": "D" * 100,
         "history/" + time.strftime("fine-%Y-%m-%d.bin"): "F" * 50}
NOT = {"session.key": "k", "2fa.json": "{}", "users.json.bak.1": "{}", "subs/serve.json": "{}", "subs/vault.reset": "", "history/base.bin.prev": "x",
       "history/fine-2020-01-01.bin": "old", "history/diag.json": "{}", "netctl/queue/x": "x", "subs/blobs/evil.sh": "x"}
for n, t in {**FILES, **NOT}.items():
    os.makedirs(os.path.dirname(os.path.join(S, n)), exist_ok=True)
    open(os.path.join(S, n), "w").write(t)
deps = {"nodes_path": S + "/nodes.json", "roster_path": S + "/users.json", "panel_settings_path": S + "/panel-settings.json",
        "sub_dir": S + "/subs", "fleet": {}}
B = os.path.join(S, "backups")


def entries(path):
    with open(path, "rb") as f:
        P.backup_head(f)
        with tarfile.open(fileobj=gzip.GzipFile(fileobj=f), mode="r|") as t:
            return {m.name: t.extractfile(m).read() for m in t}


def code(fn):
    try:
        fn()
    except P.BackupError as e:
        return e.code
    return ""


a = os.path.join(T, "a")
P.backup_make(deps, a)
got = entries(a)
man = json.loads(got.pop("manifest.json"))
check("the copy holds the state files and nothing else", set(got) == set(FILES), sorted(set(got) ^ set(FILES)))
check("every file is as it was", all(got.get(n) == t.encode() for n, t in FILES.items()))
check("the counts are right", man["counts"] == {"users": 2, "devices": 3, "nodes": 1}, man["counts"])
check("the file is owner-only", os.stat(a).st_mode & 0o777 == 0o600)
check("nothing is left behind", os.listdir(B) == [], os.listdir(B))

# what only a node's report says: kept with the copy, and still there for a node that has not reported since the start
seen = lambda: json.load(open(S + "/nodes-seen.json"))["n1"]
tp = {"service": "vk-turn-proxy-amurcanov-56002", "listen": "192.0.2.1:56002", "connect": "127.0.0.1:51820", "params": "-wrap-key k", "title": "T"}
deps["node_snaps"] = {"n1": {"interfaces": {"awg7": {"meta": {"listen_port": 51827, "awg_params": {"Jc": 4}, "public_key": "K"}, "peers": {"SECRETPEER": {}}}}, "node_ips": ["192.0.2.1"],
                             "wdtt": [{"iface": "wdtt1", "server_pub": "S", "passwords": {"SECRETPW": {}}}], "mrtt_calls": {"on": True, "acct": True},
                             "csqtt": [{"iface": "csqtt1", "passwords": {"SECRETPW": {}}, "store": {"vk_account": {"state": "ok", "user_id": 5}, "dion_account": {"state": "none"}}},
                                       {"iface": "csqtt9", "passwords": {"SECRETPW": {}, "b": {}}}],
                             "turn_proxies": [dict(tp, active="active")]}, "gone": {"interfaces": {}}}
P.backup_make(deps, a)
kept = {"node_ips": ["192.0.2.1"], "interfaces": {"awg7": {"meta": {"listen_port": 51827, "awg_params": {"Jc": 4}}}}, "wdtt": [{"iface": "wdtt1", "server_pub": "S", "users": 1}],
        "csqtt": [{"iface": "csqtt1", "users": 1, "store": {"vk_account": {"state": "ok"}}}, {"iface": "csqtt9", "users": 2, "store": {}}],
        "mrtt_calls": {"acct": True}, "turn_proxies": [tp]}
check("the copy has each node's call proxies and server keys, as last reported", json.loads(entries(a)["nodes-seen.json"]) == {"n1": kept}, entries(a).get("nodes-seen.json"))
check("…with no device's password or key in it", "SECRET" not in open(S + "/nodes-seen.json").read())
check("…and the file is owner-only", os.stat(S + "/nodes-seen.json").st_mode & 0o777 == 0o600)
deps["node_snaps"] = {}
P.backup_make(deps, a)
check("a node that has not reported since the panel's start keeps them", seen() == kept, seen())
vault = {"ivk_pub": "V", "ivk_enabled": True}
P.save_sub_vault(deps, vault)
X = lambda i, **k: dict({"id": i, "device": "d" + i, "label": "L" + i, "producer": "imported"}, **k)
rec = {"name": "msk", "csqtt": {"csqtt1": {}}, "mrtt_srv": {"domains": ["d"]},
       "exits": [X("1", provider="socks5", socks={"pass": "SECRETPW"}), X("2", provider="warp"), X("3", provider="warp-masque", key_blob={"ct": "x", "vault": "V"}), X("4", producer="adopted"),
                 X("5", provider="profile", kept="found"), X("6", provider="profile", profile={"private_key": "SECRETKEY"}), X("7", provider="socks5", kept="found"), X("8", provider="warp", key_blob={"ct": "x", "vault": "OLD"})],
       "wdtt": {"wdtt1": {"listen": "192.0.2.1:56000", "key_blob": {"pub": "S", "ct": "x", "vault": "V"}}}}
plan = P.rebuild_plan(deps, {"n1": rec}, "n1", {}, {})
check("a rebuild with no report installs the call proxy again", [t["service"] for t in plan["turn"]] == [tp["service"]] and plan["turn"][0]["params"] == tp["params"], plan["turn"])
check("…and does not call a WDTT server lost whose key the vault has", plan["needs_vault"] == ["wdtt1"] and not plan["no_escrow"], plan["no_escrow"])
pub = P.rebuild_public(plan)
check("it names an interface and a server the panel holds no record of, with its number of devices",
      sorted((u["iface"], u["kind"], u.get("users")) for u in pub["unrestorable"]) == [("awg7", "unrecorded", None), ("csqtt9", "unrecorded_turn", 2)], pub["unrestorable"])
check("it says of every exit what a new server has of it", [x["fate"] for x in pub["exits"]] == ["back", "account", "account_kept", "device", "gone", "back", "gone", "account"], pub["exits"])
check("…without a password or a key", "SECRET" not in json.dumps(pub["exits"]))
check("it names the sign-ins for calls a new server does not have", pub["signins"] == [{"iface": "csqtt1", "kind": "vk"}, {"iface": "", "kind": "vk"}], pub["signins"])
for n in ("nodes-seen.json", "subs/vault.json"):
    os.unlink(os.path.join(S, n))
open(S + "/subs/vault.json", "w").write(FILES["subs/vault.json"])

# one moment: stores change and a log grows between taking the files and packing them
real = P._backup_counts
def later(files):
    P.atomic_write(S + "/users.json", '{"users":{},"peers":{}}')
    open(S + "/events.jsonl", "a").write('{"eid":2}\n')
    return real(files)
P._backup_counts = later
b = os.path.join(T, "b")
try:
    P.backup_make(deps, b)
    got = entries(b)
    check("a change made while the file is packed is not in it", got["users.json"] == FILES["users.json"].encode()
          and got["events.jsonl"] == FILES["events.jsonl"].encode(), got["events.jsonl"])
except Exception as e:
    check("a change made while the file is packed is not in it", False, repr(e))
P._backup_counts = real

# the password
PW = "correct horse 7"
c = os.path.join(T, "c")
P.backup_lock_file(a, c, PW)
raw = open(c, "rb").read()
head = json.loads(raw.split(b"\n", 1)[0])
check("with a password nothing of the state can be read", b"manifest" not in raw and head["enc"] and head["product"] == "swgPanel")
check("the right password opens it", code(lambda: P.backup_verify(open(c, "rb"), PW)) == "")
check("a wrong password is called that", code(lambda: P.backup_verify(open(c, "rb"), PW + "x")) == "password")
out = subprocess.run(["openssl", "enc", "-d", "-aes-256-ctr", "-pbkdf2", "-iter", str(head["iter"]), "-pass", "pass:" + PW],
                     input=raw.split(b"\n", 1)[1], capture_output=True).stdout
check("openssl alone opens it", out == open(a, "rb").read().split(b"\n", 1)[1])

# damage: one byte, a cut end, and the clear line
for what, path, pw in (("without a password", a, ""), ("with a password", c, PW)):
    r = open(path, "rb").read()
    n = r.index(b"\n") + 1
    for how, bad in (("one byte changed", r[:(n + len(r)) // 2] + bytes([r[(n + len(r)) // 2] ^ 1]) + r[(n + len(r)) // 2 + 1:]), ("the end cut off", r[:-10]),
                     ("the date in line 1 changed", re.sub(rb'"made": (\d)', lambda m: b'"made": ' + (b"2" if m[1] != b"2" else b"3"), r, count=1))):
        check("%s, %s: damaged" % (how, what), code(lambda: P.backup_verify(io.BytesIO(bad), pw)) == "damaged")
check("another file is not ours", code(lambda: P.backup_verify(io.BytesIO(b"PK\x03\x04 a zip"))) == "product")
check("a newer format is refused", code(lambda: P.backup_verify(io.BytesIO(
    open(a, "rb").read().replace(b'"format": 1', b'"format": 2', 1)))) == "newer")

# the nights
now = time.mktime((2026, 12, 24, 4, 0, 0, 0, 0, -1))
check("no copy before its hour", not P._backup_night(deps, now - 3 * 3600))
for i in range(9):
    P._backup_night(deps, now + i * 86400)
have = [r["id"] for r in P.backup_nightlies(deps)]
check("the last seven nights stay, newest first", len(have) == 7 and have[0] == "nightly-2027-01-01.swgbackup", have)
check("one a day", not P._backup_night(deps, now + 8 * 86400 + 60))
du, P.shutil.disk_usage = P.shutil.disk_usage, lambda p: type("U", (), {"free": 1})()
P._backup_night(deps, now + 9 * 86400)
P.shutil.disk_usage = du
check("a full disk is said, and the old copies stay", P._BACKUP_NIGHT["err"] == "disk" and len(P.backup_nightlies(deps)) == 7)

# the doors: a copy's name never becomes a path
for bad in ("../users.json", "nightly-2027-01-01.swgbackup/../../users.json", "dl-x"):
    check("no copy called %s" % bad, P.backup_api_post("/api/backup/make", {"copy": bad}, deps)[0] == 404)
check("a short password is refused", P.backup_api_post("/api/backup/make", {"password": "short"}, deps)[0] == 400)
st, r = P.backup_api_post("/api/backup/make", {"password": PW, "copy": have[0]}, deps)
for _ in range(200):
    j = P.backup_api_get("/api/backup/job", {"id": [r["data"]["id"]]}, deps)[1]["data"]
    if j["phase"] != "making":
        break
    time.sleep(0.05)
check("a nightly copy is saved again with a password", j["phase"] == "ready" and j["name"].startswith("swgpanel-backup-2"), j)
check("the password is in no log or event", PW not in open(S + "/events.jsonl").read())
os.makedirs(B + "/.take-old"); open(B + "/dl-old", "w").close()
P.threading.Thread = lambda **k: type("X", (), {"start": lambda s: None})()
P.backup_init(deps)
check("a start removes what a cut-off making left", not [n for n in os.listdir(B) if not n.startswith("nightly-")], os.listdir(B))

shutil.rmtree(T, ignore_errors=True)
print("\n%s" % ("FAILED: " + ", ".join(FAILS) if FAILS else "ok"))
sys.exit(1 if FAILS else 0)
