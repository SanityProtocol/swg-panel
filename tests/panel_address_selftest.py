"""Self-test — `panel-address`: a node is pointed at its panel's new address by one command. What it writes on bare metal and
on Docker, and that nothing at all is written when the panel there does not know the node or is not the pinned one.
Runs bootstrap.sh itself against a panel stand-in on 127.0.0.1; systemctl, docker and id are stubs in a folder of its own.

Run: python3 tests/panel_address_selftest.py     (0 = pass)
     --perturb       the panel is not asked first: a node is pointed at a panel that does not know it, red
     --perturb-pin   the learned pin is not written: a Docker node keeps the old panel's, red
     --perturb-dir   the state folder is the default one, not the container's: written where nobody reads, red
     --perturb-dry   a dry run goes on: red
     --perturb-known the certificate this node trusts already is not tried: red
"""
import hashlib, http.server, json, os, shutil, ssl, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "..", "bootstrap.sh"), encoding="utf-8").read()
FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:600]) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


for flag, old, new in (("--perturb", '  local out="" rc=4 x o r n=0 c; x=""', '  return 0; local out="" rc=4 x o r n=0 c; x=""'),
                       ("--perturb-pin", '&& _pa_put "$1" panel-fp "$PA_PIN" ', ""),
                       ("--perturb-dir", '_pa_ddir="$(docker inspect swg-node --format', '_pa_ddir="$SWG_T/state"; : "$(docker inspect swg-node --format'),
                       ("--perturb-dry", '*" --dry-run "*) info', '*" --no-such "*) info'),
                       ("--perturb-known", 'for c in "$_pa_verify:$PA_PIN" yes: "no:$(_pa_stored "$2")"; do', 'for c in "$_pa_verify:$PA_PIN" yes:; do')):
    if flag in sys.argv:
        assert SRC.count(old) == 1, "anchor lost: " + flag
        SRC = SRC.replace(old, new)
T = tempfile.mkdtemp(prefix="swg-paddr-")
boot = os.path.join(T, "bootstrap.sh")
open(boot, "w", encoding="utf-8").write(SRC)
os.makedirs(T + "/bin")


def stub(name, body):
    with open(T + "/bin/" + name, "w") as f:
        f.write("#!/bin/sh\n" + body + "\n")
    os.chmod(T + "/bin/" + name, 0o755)


stub("id", "echo 0")
stub("systemctl", 'echo "systemctl $*" >> "$SWG_T/calls"')
stub("docker", '''echo "docker $1 $2" >> "$SWG_T/calls"
[ -e "$SWG_T/has-docker" ] || exit 1
case "$1 $3 $4" in "inspect --format "*Mounts*) [ -e "$SWG_T/no-mount" ] || echo "$SWG_T/dock/data/node";; "inspect --format "*) echo "PATH=/x"; echo "NODE_TOKEN=tok-docker";; esac; exit 0''')
for n in ("curl", "git"):
    stub(n, 'echo "FETCH" >> "$SWG_T/calls"; exit 1')
ASKED = []
KNOWN = {"tok-bare", "tok-docker", "tok-moved"}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        ASKED.append(self.path)
        ok = self.path.split("?")[0] == "/swg/api/node/whoami" and self.headers.get("Authorization", "")[7:] in KNOWN
        b = json.dumps({"ok": ok, "data": {"name": "n"}}).encode()
        self.send_response(200 if ok else 401)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", T + "/k", "-out", T + "/c", "-days", "2", "-subj", "/CN=x"], check=True, capture_output=True)
pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(open(T + "/c").read())).hexdigest()
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
cx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); cx.load_cert_chain(T + "/c", T + "/k")
srv.socket = cx.wrap_socket(srv.socket, server_side=True)
threading.Thread(target=srv.serve_forever, daemon=True).start()
NEW = "https://127.0.0.1:%d/swg" % srv.server_address[1]


def box(bare="tok-bare", docker=False, learned=""):
    for n in ("calls", "has-docker"):
        if os.path.exists(T + "/" + n):
            os.unlink(T + "/" + n)
    for d in ("etc", "state", "dock"):
        shutil.rmtree(T + "/" + d, ignore_errors=True); os.makedirs(T + "/" + d)
    if bare:
        json.dump({"interfaces": {"awg0": {}}, "panel": {"url": "https://old", "token": bare, "verify": False, "fingerprint": "0" * 64}, "node": {"interval": 5}}, open(T + "/etc/config.json", "w"))
        os.chmod(T + "/etc/config.json", 0o640)
    if docker:
        open(T + "/has-docker", "w").close()
        os.makedirs(T + "/dock/data/node")
        for n, v in (("panel-url", "https://old"), ("panel-fp", "0" * 64), ("panel-url-cand", "https://older"), *([("panel-token", learned)] if learned else [])):
            open(T + "/dock/data/node/" + n, "w").write(v + "\n")


def run(*a):
    env = {k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy")}
    env.update(PATH=T + "/bin:" + os.environ["PATH"], SWG_T=T, SWG_AGENT_CONFIG=T + "/etc/config.json", SWG_NODED_STATE=T + "/state")
    env.pop("SWG_DOCKER_DIR", None)                        # the owner's own folder, which the command on the page does not name
    p = subprocess.run(["bash", boot, "panel-address", *a], env=env, capture_output=True, text=True, timeout=90, stdin=subprocess.DEVNULL, start_new_session=True)
    calls = open(T + "/calls").read() if os.path.exists(T + "/calls") else ""
    return p.returncode, p.stdout + p.stderr, calls


def snap():
    out = {}
    for d in ("etc", "state", "dock"):
        for r, _x, names in os.walk(T + "/" + d):
            for n in names:
                out[os.path.join(r, n)] = open(os.path.join(r, n)).read()
    return out


box()
rc, out, calls = run(NEW, "--pin", ":".join(pin[i:i + 2] for i in range(0, 64, 2)).upper())
c = json.load(open(T + "/etc/config.json"))
check("bare metal: the new address and pin are in config.json", rc == 0 and c["panel"] == {"url": NEW, "token": "tok-bare", "verify": False, "fingerprint": pin}, (rc, out, c))
check("the rest of the file and its mode stay", c["interfaces"] == {"awg0": {}} and c["node"] == {"interval": 5} and os.stat(T + "/etc/config.json").st_mode & 0o777 == 0o640)
check("the daemon is stopped before the write and started after it", calls.index("systemctl stop swg-noded") < calls.index("systemctl start swg-noded"), calls)
check("nothing is downloaded", "FETCH" not in calls, calls)
check("the node's key is never printed", "tok-" not in out, out)

box(docker=True)
for d, xid, rec in (("state", "0a1b2c3d", {"provider": "profile", "priv": "SECRET", "device": "wgx-a"}), ("dock/data/node", "11223344", {"device": "wgx-b", "priv": "SECRET"}), ("state", "notes", {"device": "x"})):
    os.makedirs(T + "/" + d + "/exits", exist_ok=True)
    json.dump(rec, open(T + "/" + d + "/exits/" + xid + ".json", "w"), indent=1)
ASKED.clear()
rc, out, calls = run(NEW, "--pin", pin)
check("the exits made on each node are named to the panel before it is stopped, never a key",
      rc == 0 and ASKED == ["/swg/api/node/whoami?exits=0a1b2c3d:wgx-a:profile", "/swg/api/node/whoami?exits=11223344:wgx-b:warp"], (rc, out, ASKED))

box(bare="", docker=True)
rc, out, calls = run(NEW, "--pin", pin)
rd = lambda n: open(T + "/dock/data/node/" + n).read().strip() if os.path.exists(T + "/dock/data/node/" + n) else None
check("Docker: the learned address, pin and trust are written", rc == 0 and (rd("panel-url"), rd("panel-fp"), rd("panel-verify")) == (NEW, pin, "no"), (rc, out, snap()))
check("Docker: a half-done earlier address change is forgotten", rd("panel-url-cand") is None)
check("Docker: the container is stopped, then started", calls.index("docker stop swg-node") < calls.index("docker start swg-node"), calls)
box(bare="", docker=True, learned="tok-moved")
KNOWN.discard("tok-docker")
rc, out, calls = run(NEW, "--pin", pin)
check("Docker: a node moved between panels is asked for with its present key", rc == 0 and rd("panel-token") == "tok-moved", (rc, out))
KNOWN.add("tok-docker")

for name, prep, args, word in (
        ("a panel that does not know the node", dict(bare="tok-stranger"), (NEW, "--pin", pin), "does not know this server"),
        ("one of two nodes on the box is unknown there", dict(bare="tok-bare", docker=True, learned="tok-stranger"), (NEW, "--pin", pin), "does not know this server"),
        ("another certificate than the pinned one", {}, (NEW, "--pin", "1" * 64), "pinned"),
        ("a self-signed certificate and no pin", {}, (NEW,), "--pin"),
        ("no panel there", {}, ("https://127.0.0.1:1", "--pin", pin), "no panel answers"),
        ("half a pin", {}, (NEW, "--pin", pin[:40]), "whole sha256"),
        ("no address", {}, (), "needs the panel's address"),
        ("an address with a command in it", {}, ("https://x/$(id)",), "needs the panel's address"),
        ("no node on this box", dict(bare=""), (NEW, "--pin", pin), "no swg node")):
    box(**prep)
    was = snap()
    rc, out, calls = run(*args)
    check("refused, nothing written or stopped: " + name, rc != 0 and word in out and snap() == was and " stop " not in calls, (rc, out, calls))

box(bare="", docker=True); open(T + "/no-mount", "w").close(); was = snap()
rc, out, calls = run(NEW, "--pin", pin); os.unlink(T + "/no-mount")
check("Docker: a container that keeps nothing on this box is refused: the address would go into a folder nobody reads", rc != 0 and "keeps nothing" in out and snap() == was and " stop " not in calls, (rc, out, calls))
box(); was = snap()
rc, out, calls = run(NEW, "--pin", pin, "--dry-run")
check("a dry run asks the panel and changes nothing", rc == 0 and "dry run" in out and snap() == was and " stop " not in calls, (rc, out, calls))
box(); c = json.load(open(T + "/etc/config.json")); c["panel"]["fingerprint"] = pin; json.dump(c, open(T + "/etc/config.json", "w"))
rc, out, calls = run(NEW, "--pin", "1" * 64); c = json.load(open(T + "/etc/config.json"))
check("a proxy shows another certificate than the panel's own: the one this node trusts already is good", rc == 0 and c["panel"]["url"] == NEW and c["panel"]["fingerprint"] == pin, (rc, out, c))
srv.shutdown()
shutil.rmtree(T, ignore_errors=True)
print("\n%s" % ("FAILED: " + ", ".join(FAILS) if FAILS else "ok"))
sys.exit(1 if FAILS else 0)
