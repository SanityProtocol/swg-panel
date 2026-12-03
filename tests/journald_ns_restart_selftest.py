#!/usr/bin/env python3
"""Self-test, LIVE on this box's systemd — journald@<namespace> restarts itself, and a server logging into it survives.

msk-forge 2026-12-02 08:05–08:09 UTC: a ~4-minute host stall, systemd's watchdog killed systemd-journald@swg-node. journald's
namespace template carries no Restart= (the main journald has one), so the unit went FAILED, PID 1 flushed its fd store and
every stdout stream into swg-node closed. Four Go turn proxies died at their next log line by SIGPIPE — a clean exit to
systemd, so their Restart=on-failure never fired — and stayed down for 32 h. swg-noded now writes
systemd-journald@swg-node.service.d/swg-restart.conf (LOG_NS_JOURNALD_TEXT). This runs the shipped text against the real
thing, in a throwaway namespace:

  [1] CONTROL, no drop-in: journald killed with SIGABRT (what its watchdog sends) → the writer — a server that dies by
      SIGPIPE on a broken stdout, as Go does, with Restart=on-failure — is gone and not restarted. The incident, reproduced.
  [2] the drop-in, written while that journald RUNS and read at a daemon-reload (noded writes it after boot): the same kill
      → journald back with a new pid, the writer the SAME process, its next lines in the namespace.
  [3] idle: the writer stopped → the namespace's journald exits by itself, cleanly, and stays down (Restart=always would
      start it again at once, and again at every idle exit).

Needs root or passwordless sudo, systemd-run and journald's namespace template; SKIPPED otherwise (exit 0). ~50 s.
Run: python3 tests/journald_ns_restart_selftest.py      (0 = pass or skipped)
     --plant always   the drop-in says Restart=always → RED on [3]
     --plant none     no drop-in is written → RED on [2] (and [3]: the journald it killed stays failed)
"""
import os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("SWG_SRC_ROOT") or os.path.abspath(os.path.join(HERE, ".."))
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else ""
FAILS = []


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


m = re.search(r'^LOG_NS_JOURNALD_TEXT = "((?:[^"\\]|\\.)*)"$', open(os.path.join(ROOT, "swg-noded"), encoding="utf-8").read(), re.M)
assert m, "LOG_NS_JOURNALD_TEXT not found in swg-noded — this run would measure nothing"
TEXT = m.group(1).encode().decode("unicode_escape")
if PLANT == "always":
    TEXT = TEXT.replace("Restart=on-failure", "Restart=always")
    assert "Restart=always" in TEXT, "plant anchor missing"

SUDO = [] if os.geteuid() == 0 else ["sudo", "-n"]
def sh(*argv, check_rc=False, timeout=30):
    r = subprocess.run(SUDO + list(argv), capture_output=True, text=True, timeout=timeout)
    if check_rc and r.returncode != 0:
        raise RuntimeError("%s: %s" % (" ".join(argv), (r.stderr or r.stdout).strip()))
    return r
def prop(unit, p):
    return sh("systemctl", "show", "-p", p, "--value", unit).stdout.strip()
def wait(cond, secs):
    end = time.time() + secs
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.5)
    return cond()

why = ("not systemd" if not os.path.isdir("/run/systemd/system")
       else "no journald namespace template" if not any(os.path.exists(d + "/systemd-journald@.service") for d in
                                                         ("/etc/systemd/system", "/usr/lib/systemd/system", "/lib/systemd/system"))
       else "no systemd-run" if subprocess.run(["sh", "-c", "command -v systemd-run"], capture_output=True).returncode
       else "needs root or passwordless sudo" if SUDO and subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode
       else "")
if why:
    print("SKIPPED — %s" % why)
    sys.exit(0)

NS = "swgjt%d" % os.getpid()
JD = "systemd-journald@%s.service" % NS
DROPDIR = "/run/systemd/system/%s.d" % JD
MID = open("/etc/machine-id").read().strip()
# a server that logs once a second and dies by SIGPIPE on a broken stdout — Go re-raises it with the default action
WRITER = ("import signal,time\nsignal.signal(signal.SIGPIPE,signal.SIG_DFL)\nn=0\nwhile True:\n"
          " n+=1; print('tick',n,flush=True); time.sleep(1)\n")
PY = subprocess.run(["sh", "-c", "command -v python3"], capture_output=True, text=True).stdout.strip() or "/usr/bin/python3"


def writer(name):
    sh("systemd-run", "--quiet", "--unit=" + name, "-p", "LogNamespace=" + NS, "-p", "Restart=on-failure", PY, "-c", WRITER,
       check_rc=True)
    assert wait(lambda: prop(name, "ActiveState") == "active" and prop(JD, "ActiveState") == "active", 10), "writer did not start"
    time.sleep(2)
    return prop(name, "MainPID")
def ticks(name):
    out = sh("journalctl", "--namespace=" + NS, "-u", name, "-o", "cat", "--no-pager").stdout
    return [int(x) for x in re.findall(r"^tick (\d+)$", out, re.M)]
def abort_journald():
    pid = prop(JD, "MainPID")
    sh("systemctl", "kill", "-s", "SIGABRT", "--kill-whom=main", JD, check_rc=True)
    return pid


try:
    print("[1] CONTROL — no drop-in: the incident")
    w1 = "swgjt-a-%d.service" % os.getpid()
    pid = writer(w1)
    abort_journald()
    gone = wait(lambda: not os.path.exists("/proc/" + pid), 10)
    time.sleep(4)                                       # Restart=on-failure would have started it again by now (3 s default…)
    check("journald killed → the writer died", gone, pid)
    check("…and was never restarted: a SIGPIPE death is a clean exit to systemd", prop(w1, "ActiveState") != "active",
          prop(w1, "ActiveState"))
    check("…journald itself stays failed (its template has no Restart=)", prop(JD, "ActiveState") in ("failed", "inactive")
          and prop(JD, "Restart") == "no", (prop(JD, "ActiveState"), prop(JD, "Restart")))
    sh("systemctl", "reset-failed", JD, w1)

    print("[2] the shipped drop-in, written while journald runs")
    w2 = "swgjt-b-%d.service" % os.getpid()
    pid = writer(w2)
    if PLANT != "none":
        sh("mkdir", "-p", DROPDIR, check_rc=True)
        sh("sh", "-c", 'printf %s "$1" > "$2"', "-", TEXT, DROPDIR + "/swg-restart.conf", check_rc=True)
    sh("systemctl", "daemon-reload", check_rc=True)
    jpid = abort_journald()
    back = wait(lambda: prop(JD, "ActiveState") == "active" and prop(JD, "MainPID") not in ("0", jpid), 10)
    before = max(ticks(w2) or [0])
    time.sleep(4)
    check("journald killed → back by itself, a new process", back, (prop(JD, "ActiveState"), prop(JD, "MainPID"), jpid))
    check("…the writer is the SAME process, never restarted", os.path.exists("/proc/" + pid)
          and prop(w2, "MainPID") == pid and prop(w2, "NRestarts") == "0", (pid, prop(w2, "MainPID"), prop(w2, "NRestarts")))
    after = max(ticks(w2) or [0])
    check("…and its lines still reach the namespace", after >= before + 2, (before, after))

    print("[3] idle: the namespace's journald exits by itself and stays down")
    sh("systemctl", "stop", w2)
    down = wait(lambda: prop(JD, "ActiveState") == "inactive", 60)
    time.sleep(3)
    check("no client left → journald exits cleanly, and is not started again",
          down and prop(JD, "ActiveState") == "inactive" and prop(JD, "Result") == "success",
          (prop(JD, "ActiveState"), prop(JD, "Result"), prop(JD, "NRestarts")))
finally:
    for u in ("swgjt-a-%d.service" % os.getpid(), "swgjt-b-%d.service" % os.getpid()):
        sh("systemctl", "stop", u); sh("systemctl", "reset-failed", u)
    sh("systemctl", "stop", JD, "systemd-journald@%s.socket" % NS, "systemd-journald-varlink@%s.socket" % NS)
    sh("systemctl", "reset-failed", JD)
    sh("rm", "-rf", DROPDIR, "/run/systemd/journal." + NS, "/var/log/journal/%s.%s" % (MID, NS), "/run/log/journal/%s.%s" % (MID, NS))
    sh("systemctl", "daemon-reload")

print("")
if PLANT:
    print("plant %s: %s" % (PLANT, "caught (RED)" if FAILS else "NOT caught"))
    sys.exit(0 if FAILS else 1)
print("ALL PASS" if not FAILS else "FAILED: %d — %s" % (len(FAILS), FAILS))
sys.exit(1 if FAILS else 0)
