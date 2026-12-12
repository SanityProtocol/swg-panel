#!/usr/bin/env python3
"""Gate for the browser gates' own harness (tests/cdp_pipe.py): a download link a gate clicks saves nothing.

Chrome saves a download to the user's ~/Downloads unless told otherwise, and no gate reads a downloaded file. The subscription
page's gate clicks the apps' APK links and a device's .conf button, so every sweep left its copies there and nothing removed
them: 5,587 files, 123 GB, from 11-20 to 12-09, until the disk was full. The harness now refuses downloads.

  [1] a served file (an app's APK, as from a release page) is not saved
  [2] a file the page makes itself (a device's .conf, as the panel builds it) is not saved
  [3] the click leaves the gate on the page it opened

Chrome runs with HOME in a temporary folder, so this gate never writes to the user's own Downloads, even when it fails.
Each check is a page of its own origin: Chrome lets one page start one download by itself and blocks the next.
Needs google-chrome (or $CHROME). A missing browser is a FAIL, never a skip.
Run: python3 tests/cdp_pipe_downloads_selftest.py      (0 = pass)
     --perturb-allowed   runs the harness with its refusal undone and expects RED ([1] and [2])
"""
import http.server, os, shutil, sys, tempfile, threading, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
PERTURB = "--perturb-allowed" in sys.argv
FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — %s" % (detail,)) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)

HOME = tempfile.mkdtemp(prefix="cdp-dl-home-")
os.environ["HOME"] = HOME
for k in ("XDG_CONFIG_HOME", "XDG_DOWNLOAD_DIR"):
    os.environ.pop(k, None)

src = open(os.path.join(HERE, "cdp_pipe.py"), encoding="utf-8").read()
if PERTURB:
    anchor = '        self.send("Browser.setDownloadBehavior", {"behavior": "deny"})\n'
    assert src.count(anchor) == 1, "perturbation anchor missing — would FALSE-PASS: " + anchor.strip()
    src = src.replace(anchor, "")
cdp_pipe = types.ModuleType("cdp_pipe")
cdp_pipe.__file__ = os.path.join(HERE, "cdp_pipe.py")
exec(compile(src, cdp_pipe.__file__, "exec"), cdp_pipe.__dict__)

if not cdp_pipe.CHROME:
    print("  FAIL no Chrome/Chromium (set $CHROME) — this gate cannot run, which is not a pass")
    sys.exit(1)

PAGES = {
    "served": b'<a id=go href="/CSQTT-universal.apk">Download</a>',
    "made": b'<a id=go download="q-node_1_1.conf" href="data:text/plain,%5BInterface%5D">Save</a>',
}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_GET(self):
        if self.path.endswith(".apk"):
            body, kind = b"\0" * 65536, "application/vnd.android.package-archive"
            extra = [("Content-Disposition", 'attachment; filename="CSQTT-universal.apk"')]
        else:
            body, kind, extra = PAGES[self.server.page], "text/html", []
        self.send_response(200)
        for k, v in [("Content-Type", kind), ("Content-Length", str(len(body)))] + extra:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

def saved():
    d = os.path.join(HOME, "Downloads")
    return sorted(os.listdir(d)) if os.path.isdir(d) else []

br = cdp_pipe.Browser()
try:
    for n, (page, what) in enumerate((("served", "a served file (an app's APK)"), ("made", "a file the page makes (a .conf)")), 1):
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        srv.page = page
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        tab = cdp_pipe.Tab(br)
        url = "http://127.0.0.1:%d/" % srv.server_port
        tab.goto(url)
        end = time.time() + 10
        while time.time() < end and not tab.ev("!!document.getElementById('go')"):
            time.sleep(0.1)
        before = saved()
        tab.ev("document.getElementById('go').click(); 1")
        end = time.time() + 5
        while time.time() < end and saved() == before:
            time.sleep(0.2)
        check("[%d] %s is not saved" % (n, what), saved() == before, "saved: %s" % saved())
        check("[3] after [%d] the gate is still on the page it opened" % n,
              tab.ev("location.href") == url and tab.ev("!!document.getElementById('go')"))
        tab.close()
        srv.shutdown()
finally:
    br.close()
    shutil.rmtree(HOME, ignore_errors=True)

if FAILS:
    print("RED — %d failed: %s" % (len(FAILS), ", ".join(FAILS)) + ("  (RED as expected: the refusal was undone)" if PERTURB else ""))
    sys.exit(1)
print("GREEN — 0 failed" + ("  — STILL GREEN with the refusal undone: PERTURB FAILED" if PERTURB else ""))
sys.exit(3 if PERTURB else 0)
