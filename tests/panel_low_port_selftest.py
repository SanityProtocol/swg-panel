#!/usr/bin/env python3
"""Self-test — the panel may bind a port below 1024 however it was installed (1.8.14; the operator, 2026-12-29).

The installer gave the right (CAP_NET_BIND_SERVICE) only to a panel that served itself on such a port, so one behind nginx or on
8443 could never move to its own TLS on 443 from Settings: the bind was refused.

  [1] install-host.sh's own write_panel_unit, driven: the unit carries the right in every serve mode, on every port
  [2] update.sh's own install_update_unit, driven in a root of its own: an existing panel gets it by the drop-in, once
  [3] …but not where the owner's unit bounds its rights: such a unit would not start
  [4] a re-install with another port takes away all of what Settings had left in the drop-ins, with the same port nothing
  [5] …and the port it offers is the one the panel runs on, not the one a 1.8.13 panel left in install.conf

Run: python3 tests/panel_low_port_selftest.py      (0 = pass)
     --perturb   each fix taken out again: its check must turn red
"""
import os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RIGHT = "AmbientCapabilities=CAP_NET_BIND_SERVICE"
PLANTS = [("install-host.sh", '>/dev/null; } || extra="$extra\n' + RIGHT + '"', '>/dev/null; } || [ "$SERVE_MODE" != internal ] || [ "$PORT" -ge 1024 ] || extra="$extra\n' + RIGHT + '"', "[1]"),
          ("install-host.sh", '{ [ "$PORT" -ge 1024 ] && systemctl cat', '{ systemctl cat', "[1]"),
          ("install-host.sh", "| grep -c '^CapabilityBoundingSet=' >", "| grep -c nothing-has-this >", "[3]"),
          ("update.sh", "|| echo '" + RIGHT + "'", "|| true", "[2]"),
          ("update.sh", "| grep -c '^CapabilityBoundingSet=' >", "| grep -c nothing-has-this >", "[3]"),
          ("install-host.sh", '"$_acc/11-cert.conf" "$_acc/12-base.conf" "$_acc/13-local.conf"', "", "[4]"),
          ("install-host.sh", 'internal/*|*/internal) _same=no;;', "", "[4]"),
          ("install-host.sh", '[ -n "$_pl" ] && PORT_SAVED="$_pl"', "true", "[5]")]

if "--perturb" in sys.argv:
    bad = 0
    for name, old, new, must in PLANTS:
        src = open(os.path.join(ROOT, name)).read()
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, name), "w").write(src.replace(old, new))
            r = subprocess.run([sys.executable, os.path.abspath(__file__)], env={**os.environ, "SWG_LOWPORT": d}, capture_output=True, text=True)
        ok = src.count(old) == 1 and "FAIL " + must in r.stdout; bad += not ok
        print("  %s %s" % ("caught" if ok else "MISSED", must), "" if ok else (src.count(old), r.stdout[-400:], r.stderr[-400:]))
    print("%d plants, %d caught" % (len(PLANTS), len(PLANTS) - bad))
    sys.exit(1 if bad else 0)

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else "  — " + str(detail)[:900]))
    if not ok: FAILS.append(name)

def func(name, fn):
    p = os.path.join(os.environ.get("SWG_LOWPORT", ""), name)
    src = open(p if os.path.exists(p) else os.path.join(ROOT, name)).read()
    return re.search(r"(?ms)^%s\(\)\{.*?^\}\n" % fn, src).group(0)

unit = func("install-host.sh", "write_panel_unit"); bad = {}
for mode, port, have in (("internal", 443, ""), ("internal", 8443, ""), ("nginx", 8088, ""), ("skip", 8088, ""), ("nginx", 8088, "CapabilityBoundingSet=CAP_CHOWN"),
                         ("internal", 443, "CapabilityBoundingSet=CAP_NET_BIND_SERVICE")):
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(["bash", "-c", '''writef(){ mkdir -p "$PREFIX$(dirname "$1")"; cat > "$PREFIX$1"; }
swg_log_ns_ok(){ false; }; swg_log_ns_clear(){ :; }; getent(){ false; }; mk_update_unit(){ :; }; systemctl(){ printf '%s\\n' "$HAVE"; }
''' + unit + "write_panel_unit"], capture_output=True, text=True, env={**os.environ, "HAVE": have, "PREFIX": d, "SERVE_MODE": mode, "PORT": str(port), "SRC": d, "PANEL_USER": "swgpanel",
            "PANEL_DIR": "/opt/swg-panel", "ETC_DIR": "/etc/swg-panel", "STATE_DIR": "/var/lib/swg-panel", "STATS_DIR": "/var/lib/swg-stats", "PANEL_BASE": "", "_HAS_LOCAL_NODE": "no"})
        try: text = open(d + "/etc/systemd/system/swg-panel-server.service").read()
        except OSError as e: text = "%s %s" % (e, r.stderr)
        if have and port >= 1024: bounded = text; continue
        if text.split("[Install]")[0].count("\n" + RIGHT + "\n") != 1 or "Restart=on-failure" not in text: bad[mode, port] = text[-700:]
check("[1] a new install's unit has the right to low ports: serving itself on 443 (the owner's bounds on the unit or not) or 8443, behind nginx, behind the owner's proxy", not bad, bad)

wire = func("update.sh", "install_update_unit")
def update(have, times=1):
    with tempfile.TemporaryDirectory() as d:
        for p in ("etc/systemd/system", "usr/local/bin", "var/lib/swg-panel"): os.makedirs(os.path.join(d, p))
        body = re.sub(r"(?<![\w./])/(etc/systemd|usr/local/bin|var/lib)", lambda m: d + "/" + m.group(1), wire)
        subprocess.run(["bash", "-c", '''DRYRUN=false; STATE_DIR="$1"; HAVE="$2"; swg_update_wrapper_text(){ echo w; }; swg_update_check_text(){ echo c; }; chown(){ :; }; warn(){ :; }
systemctl(){ [ "$1" != cat ] || printf '%s\\n' "$HAVE"; }
''' + body + "install_update_unit\n" * times, "-", d + "/var/lib/swg-panel", have], capture_output=True, text=True)
        try: return open(d + "/etc/systemd/system/swg-panel-server.service.d/zz-swg-update.conf").read().replace(d, "")
        except OSError as e: return str(e)
plain = "[Service]\nUser=swgpanel\nNoNewPrivileges=true"
one, two = update(plain), update(plain, 2)
check("[2] an update gives it to a panel that is there, and says it once", one == two and one.count(RIGHT + "\n") == 1 and "SWG_UPDATE_TRIGGER=" in one, one)
own = update(plain + "\nCapabilityBoundingSet=CAP_CHOWN")
check("[3] a unit whose rights the owner bounded is left as it is, by an update and by a re-install", RIGHT not in own + bounded and "SWG_UPDATE_TRIGGER=" in own and "Restart=on-failure" in bounded, (own, bounded))
def again(port, was="nginx"):                                              # the drop-ins left when the installer has written the unit
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(d + "/swg-panel-server.service.d")
        for f, t in (("10-access", "SWG_PANEL_PORT=8443"), ("11-cert", "SWG_PANEL_TLS_CERT="), ("12-base", "SWG_PANEL_BASE=/x"), ("13-local", "SWG_PANEL_LOCAL_PORT=8088"), ("zz-swg-update", "A=b")):
            open(d + "/swg-panel-server.service.d/%s.conf" % f, "w").write("[Service]\nEnvironment=%s\n" % t)
        subprocess.run(["bash", "-c", "writef(){ cat >/dev/null; }; swg_log_ns_ok(){ false; }; swg_log_ns_clear(){ :; }; getent(){ false; }; mk_update_unit(){ :; }\n"
                        + unit.replace("/etc/systemd/system", d) + "write_panel_unit"], env={**os.environ, "PREFIX": "", "SERVE_MODE": "nginx", "SERVE_SAVED": was, "PORT": str(port), "SRC": d, "PANEL_BASE": "", "_HAS_LOCAL_NODE": "no"})
        return sorted(f[:2] for f in os.listdir(d + "/swg-panel-server.service.d"))
got = again(8088), again(8443, "internal"), again(8443)
check("[4] another port given at a re-install, or a proxy put before it, takes the certificate, the path and the local port of the old address along; else nothing goes", got == (["zz"], ["zz"], ["10", "11", "12", "13", "zz"]), got)
p = os.path.join(os.environ.get("SWG_LOWPORT", ""), "install-host.sh"); src = open(p if os.path.exists(p) else os.path.join(ROOT, "install-host.sh")).read()
def saved(moved):
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(d + "/u.service.d")
        if moved: open(d + "/u.service.d/10-access.conf", "w").write("[Service]\nEnvironment=SWG_PANEL_HOST=0.0.0.0\nEnvironment=SWG_PANEL_PORT=8443\n")
        return subprocess.run(["bash", "-euo", "pipefail", "-c", '_unit="$1/u.service"; PORT_SAVED=443\n' + re.search(r'(?m)^  _pl=.*$', src).group(0) + '\necho "$PORT_SAVED"', "-", d], capture_output=True, text=True).stdout.strip()
got = saved(True), saved(False)
check("[5] the port a re-install offers is the one the panel runs on", got == ("8443", "443"), got)
print("ALL PASS" if not FAILS else "%d FAIL" % len(FAILS))
sys.exit(1 if FAILS else 0)
