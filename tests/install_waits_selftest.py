#!/usr/bin/env python3
"""Self-test — NO STEP OF AN INSTALL WAITS FOR EVER ON A PEER THAT TOOK THE CONNECTION AND SAYS NOTHING.

install-docker.sh reads the new panel's certificate in a loop with a budget, and looked at the budget only BETWEEN the looks:
one "openssl s_client" whose connection was accepted and never answered waited for ever. Most likely that
is what kept a user's install from the CSQTT app at 30 % for an hour (2026-12-23; not shown on their server). The same step
must not cut a panel that is only SLOW.

  [1] a port that takes the connection and never answers: the certificate step ends within its budget and says its warning
  [2] a slow panel is not cut: a handshake answered after 5 s, the real limit → its certificate is read, no warning
  [3] silent at the first look, answering at the second → its certificate is read, no warning
  [4] the installers' downloads: every curl / wget / git clone that runs has a limit (a time, or a speed it stands still under)
  [5] …and the limit of the big ones cuts a transfer that stands still, never one that only crawls (4 KB/s)

Run: python3 tests/install_waits_selftest.py          (0 = pass)
     --perturb   three plants (the look with no limit; a limit a slow panel runs into; a download with none)
"""
import os, re, socket, ssl, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FILES = {"IDOCK": "install-docker.sh", "IHOST": "install-host.sh", "INODE": "install-node.sh", "UPD": "update.sh",
         "COMMON": os.path.join("lib", "common.sh"), "BOOT": "bootstrap.sh"}
SRC = {k: open(os.environ.get("SWG_DEP_" + k) or os.path.join(ROOT, f), encoding="utf-8").read() for k, f in FILES.items()}
PLANTS = [
    ("no-limit", "IDOCK", ' && _cert_to="timeout --foreground -k 2 10"', "",
     "[1] the step ends within its budget"),
    ("too-short", "IDOCK", "timeout --foreground -k 2 10", "timeout --foreground -k 2 3",
     "[2] a handshake answered after 5 s: the certificate is read"),
    ("bare-curl", "BOOT", 'curl -fsSL $_dl_lim "$REPO/archive/refs/tags', 'curl -fsSL "$REPO/archive/refs/tags',
     "[4] every download that runs has a limit"),
]
if "--perturb" in sys.argv:
    bad = 0
    for name, key, old, new, must in PLANTS:
        if SRC[key].count(old) != 1:
            print("  %-16s STALE ANCHOR (%d)" % (name, SRC[key].count(old))); bad += 1; continue
        f = tempfile.NamedTemporaryFile("w", delete=False, suffix="-" + name); f.write(SRC[key].replace(old, new)); f.close()
        r = subprocess.run([sys.executable, __file__], env=dict(os.environ, **{"SWG_DEP_" + key: f.name}), capture_output=True, text=True, timeout=300)
        os.unlink(f.name)
        red = ("FAIL " + must) in r.stdout and r.returncode != 0
        print("  %-16s %s" % (name, "caught" if red else ("CRASHED" if "Traceback" in r.stderr else "NOT CAUGHT")))
        bad += not red
    print("%d plants, %d caught" % (len(PLANTS), len(PLANTS) - bad))
    sys.exit(1 if bad else 0)

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "\n     " + str(detail)[:900]))
    if not ok:
        fails.append(name)


T = tempfile.mkdtemp(prefix="waits-")
subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-days", "2",
                "-subj", "/CN=Some Real CA", "-keyout", T + "/k.pem", "-out", T + "/c.pem"], check=True, capture_output=True)
CTX = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
CTX.load_cert_chain(T + "/c.pem", T + "/k.pem")


def panel(plan):
    """a listener on loopback: for its n-th connection plan(n) → None (never answers) or the seconds before the handshake"""
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", 0)); s.listen(16)
    held, n = [], [0]

    def one(c, wait):
        try:
            time.sleep(wait)
            CTX.wrap_socket(c, server_side=True).recv(1)
        except OSError:
            pass

    def loop():
        while True:
            c, _ = s.accept()
            n[0] += 1
            w = plan(n[0])
            if w is None:
                held.append(c)
            else:
                threading.Thread(target=one, args=(c, w), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()
    return s.getsockname()[1], n


# the step as install-docker.sh has it, from its own condition to its end
A = SRC["IDOCK"].index('if [ "$PROFILE" != node ] && [ "$TLS" != none ] && ! $DRYRUN && have openssl; then')
STEP = SRC["IDOCK"][A:SRC["IDOCK"].index("\nfi\n", A) + 4]
assert "s_client" in STEP and "letsencrypt|letsencrypt-ip) _cert_wait=90" in STEP
PRE = ('set -euo pipefail\nhave(){ command -v "$1" >/dev/null 2>&1; }; b(){ printf %s "$*"; }; ok(){ echo "OK $*"; }\n'
       'warn(){ echo "WARN $*"; }\nDRYRUN=false PROFILE=master TLS=letsencrypt-ip PANEL_DOMAIN=203.0.113.7 COMPOSE="docker compose" '
       'INSTALL_DIR=/opt/x\n')


def step(port, budget, cap):
    src = STEP.replace("letsencrypt|letsencrypt-ip) _cert_wait=90", "letsencrypt|letsencrypt-ip) _cert_wait=%d" % budget)
    t0 = time.time()
    p = subprocess.Popen(["bash", "-c", PRE + "PANEL_PORT=%d\n" % port + src + "\necho WENT-ON\n"], stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, start_new_session=True)
    try:
        out = p.communicate(timeout=cap)[0]
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, 9)
        out = p.communicate()[0] + "\n(still waiting after %d s)" % cap
    return out, time.time() - t0


print("[1] a port that takes the connection and never answers")
port, n = panel(lambda i: None)
out, took = step(port, 4, 30)
check("[1] the step ends within its budget", "WENT-ON" in out and took < 4 + 10 + 3 + 3, "%.1f s: %s" % (took, out))
check("[1] …and says the certificate was not read", "WARN couldn't read the panel's certificate" in out and n[0] >= 1, (n, out))

print("\n[2] a panel that is only slow")
port, n = panel(lambda i: 5)
out, took = step(port, 20, 60)
check("[2] a handshake answered after 5 s: the certificate is read",
      "OK panel is serving a real certificate" in out and "Some Real CA" in out and "WARN" not in out, "%.1f s: %s" % (took, out))

print("\n[3] silent at first, then answering")
port, n = panel(lambda i: None if i == 1 else 0)
out, took = step(port, 40, 60)
check("[3] the next look reads the certificate", "OK panel is serving a real certificate" in out and "WARN" not in out and n[0] == 2,
      "%.1f s, %d looks: %s" % (took, n[0], out))

print("\n[4] the installers' downloads")
RUNS = re.compile(r"(?<![\w./-])(?:curl\s+-|wget\s+-|git\s+(?:-c\s+\S+\s+)*clone\s)")
LIMIT = re.compile(r"--max-time|--speed-time|\$_dl_lim|lowSpeedTime|GIT_HTTP_LOW_SPEED_TIME")
bare, seen = [], 0
for key, text in SRC.items():
    # a printed command is not run here: comments, and the lines that tell a user what to type
    for i, ln in enumerate(text.split("\n"), 1):
        ln = re.split(r"\s{2,}# ", ln)[0]
        if ln.lstrip().startswith("#") or not RUNS.search(ln):
            continue
        if re.search(r"^\s*(?:warn|info|die|echo|printf|sub|ok)\b|\\?\$\(curl|bs=|_bs_cmd=", ln):
            continue
        seen += 1
        if not LIMIT.search(ln):
            bare.append("%s:%d %s" % (FILES[key], i, ln.strip()[:150]))
check("[4] every download that runs has a limit", seen >= 15 and not bare, (seen, bare))

print("\n[5] a transfer that stands still, and one that crawls")
lim = re.search(r'^_dl_lim="([^"]+)"$', SRC["BOOT"], re.M)
check("[5] bootstrap.sh names its limit", bool(lim))


def source(rate):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(4)

    def loop():
        c, _ = s.accept()
        try:
            c.recv(4096)
            c.sendall(b"HTTP/1.0 200 OK\r\nContent-Length: 32768\r\n\r\n" + b"x" * 1024)
            left = 32768 - 1024
            while rate and left > 0:
                time.sleep(0.25)
                c.sendall(b"x" * min(left, rate // 4)); left -= rate // 4
            time.sleep(60)
        except OSError:
            pass
    threading.Thread(target=loop, daemon=True).start()
    return s.getsockname()[1]


# (the same limit, its minute made 3 s)
args = (lim.group(1).replace("--speed-time 60", "--speed-time 3") if lim else "").split()
env = {k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy")}
for rate, want in ((0, 28), (4096, 0)):
    t0 = time.time()
    r = subprocess.run(["curl", "-fsSL"] + args + ["-o", "/dev/null", "http://127.0.0.1:%d/x" % source(rate)], env=env,
                       capture_output=True, text=True, timeout=50)
    check("[5] %s" % ("one that stands still is given up" if not rate else "one that crawls at 4 KB/s arrives whole"),
          r.returncode == want and time.time() - t0 < 30, (r.returncode, r.stderr, "%.1f s" % (time.time() - t0)))

print("\n" + ("ALL PASS" if not fails else "%d FAILED: %s" % (len(fails), ", ".join(fails))))
sys.exit(1 if fails else 0)
