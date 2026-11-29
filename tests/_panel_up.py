"""start_panel(server, env, log_path) — a throwaway panel on a free port, up when ITS OWN log says it serves there.

A port picked free is bound by the panel a moment later, and with gates side by side another one can take it in between.
The panel then exits on its bind, and a /healthz on that port is ANOTHER gate's panel answering: a node token minted there
is refused here ("invalid node token"), a rotate is answered by a panel with a login ("KeyError: 'data'") — measured
2026-11-29 in csqtt_side_by_side (1 run of 12 under load) and in the nightly's sweep of csqtt_lines_panel (a plant read
BROKEN). So the panel is up when its log names its port AND /healthz answers; one that could not bind is started again on
a new port. app_api_selftest.py's Panel.start holds the same rule for a panel with a login.

Returns (proc, port). Raises RuntimeError with the log's tail when the panel fails for any other reason."""
import os
import socket
import subprocess
import sys
import time
import urllib.request


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def start_panel(server, env, log_path, tries=5, wait=60):
    for _ in range(tries):
        port = free_port()
        with open(log_path, "ab") as lg:
            mark = lg.tell()
            proc = subprocess.Popen([sys.executable, server], stdout=lg, stderr=subprocess.STDOUT,
                                    env={**env, "SWG_PANEL_PORT": str(port)})
        own = ("swg-panel-server on http://127.0.0.1:%d" % port).encode()
        end = time.time() + wait
        while time.time() < end and proc.poll() is None:
            if own in open(log_path, "rb").read()[mark:]:
                try:
                    urllib.request.urlopen("http://127.0.0.1:%d/healthz" % port, timeout=2)
                    return proc, port
                except Exception:
                    pass
            time.sleep(0.05)
        out = open(log_path, "rb").read()[mark:].decode("utf-8", "replace")
        if proc.poll() is None:
            proc.kill()
            proc.wait(5)
        if "Address already in use" not in out:
            raise RuntimeError("the panel did not start: " + out[-3000:])
    raise RuntimeError("no free port for the panel in %d tries" % tries)
