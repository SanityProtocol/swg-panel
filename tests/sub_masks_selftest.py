"""Self-test — what the subscription container must not see: every file and folder docker-compose.yml puts an empty mount over is
made before the containers are (its state is mounted read-only, so Docker cannot make the place and it would not start), an install
from before 1.8.14 gets the backups hidden at its next update, and the NixOS module hides the same.

Run: python3 tests/sub_masks_selftest.py      (0 = pass)
     --perturb       the folder of the nightly copies is not made: red
     --perturb-old   the update leaves an older docker-compose.yml as it is: red
     --perturb-form  a subscription container is known by how its folder is mounted: red
     --perturb-named a subscription container is not asked for by its program: red
     --perturb-told  the panel is told only where there were folders to hide: red
     --perturb-unit  an update leaves an older swg-sub unit as it is: red
     --perturb-made  a folder made after swg-sub started does not start it anew: red
     --perturb-inst  the installer leaves the folders to be made later: red
     --perturb-watch swg-sub does not look whether a folder is still hidden: red
     --perturb-loop  …and starts anew also for a folder that never was: red
     --perturb-nix   the NixOS module leaves one of them out: red
"""
import os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = lambda n: open(os.path.join(HERE, "..", n), encoding="utf-8").read()
FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:800]) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


ONE = re.compile(r"""\{ \[ "\$\(grep -cE [^\n]*?" = 1 \]( && ! grep [^\n]*?); \}; \}; then""")
compose, lib, upd, nix = R("docker-compose.yml"), R("lib/common.sh"), R("update.sh"), R("nix/modules/panel.nix")
if "--perturb" in sys.argv:
    assert lib.count("for f in backups restore; do") == 1, "anchor lost"
    lib = lib.replace("for f in backups restore; do", "for f in restore; do")
if "--perturb-old" in sys.argv:
    assert upd.count('for d in ("backups", "restore")]') == 1, "anchor lost"
    upd = upd.replace('for d in ("backups", "restore")]', "for d in ()]")
if "--perturb-told" in sys.argv:
    assert len(ONE.findall(upd)) == 1, "anchor lost"
    upd = ONE.sub("false; }; then", upd)
if "--perturb-form" in sys.argv:
    assert len(ONE.findall(upd)) == 1, "anchor lost"
    upd = ONE.sub(lambda m: "! grep -q ':/var/lib/swg-panel:ro' \"$DOCKER_DIR/docker-compose.yml\"; }; then", upd)
if "--perturb-named" in sys.argv:
    assert len(ONE.findall(upd)) == 1, "anchor lost"
    upd = upd.replace(ONE.search(upd).group(1), "")
for flag, old_, new_ in (("unit", "      for f in backups restore; do\n        grep -q", "      for f in; do\n        grep -q"), ("made", 'ensure_sub_mask_dirs "$st" && redo=yes', 'ensure_sub_mask_dirs "$st" || true')):
    if "--perturb-" + flag in sys.argv:
        assert upd.count(old_) == 1, "anchor lost"
        upd = upd.replace(old_, new_)
if "--perturb-nix" in sys.argv:
    assert nix.count('        "d ${stateDir}/restore 0700 swgpanel swg -"\n') == 1, "anchor lost"
    nix = nix.replace('        "d ${stateDir}/restore 0700 swgpanel swg -"\n', "")
sub = compose[compose.index("\n  swg-sub:"):compose.index("\n  swg-node:")]
files = re.findall(r"^\s+- /dev/null:(\S+):ro", sub, re.M)
dirs = re.findall(r"^\s+- (/\S+)", sub[sub.index("    tmpfs:"):], re.M)
check("the compose file hides the login, the settings, the vault, the stored configs and the backups",
      {"/etc/swg-panel/auth", "/var/lib/swg-panel/panel-settings.json", "/var/lib/swg-panel/subs/vault.json", "/var/lib/swg-panel/subs/escrow.json"} <= set(files)
      and {"/etc/swg-panel/tls", "/var/lib/swg-panel/configs", "/var/lib/swg-panel/backups", "/var/lib/swg-panel/restore"} == set(dirs), (files, dirs))
check("the panel is told that its copies are hidden: it makes them only then", re.search(r'^\s+SWG_BACKUPS_HIDDEN: "1"', compose[:compose.index("\n  swg-sub:")], re.M)
      and re.search(r'SWG_BACKUPS_HIDDEN = "1";', nix))
check("the NixOS module makes each folder before the containers are", all('"d ${stateDir}/%s 0700 root root -"' % os.path.basename(d) in nix for d in dirs if d.startswith("/var/lib/swg-panel/")))
check("the NixOS module hides the same", all('"--tmpfs=%s"' % d in nix for d in dirs) and all('"/dev/null:%s:ro"' % f in nix for f in files))
T = tempfile.mkdtemp(prefix="swg-masks-")
fn = re.search(r"^ensure_docker_mask_files\(\)\{.*?^\}", lib, re.S | re.M).group(0)
subprocess.run(["bash", "-c", fn + '\nensure_docker_mask_files "$1"\nensure_docker_mask_files "$1"', "x", T], check=True)
host = lambda p: T + p.replace("/etc/swg-panel", "/data/etc").replace("/var/lib/swg-panel", "/data/lib")
left = [p for p in files if not os.path.isfile(host(p))] + [p for p in dirs if p != "/etc/swg-panel/tls" and not os.path.isdir(host(p))]
check("each is made before the containers are", not left, left)
check("the backups are the panel's alone", all(os.stat(host("/var/lib/swg-panel/" + d)).st_mode & 0o77 == 0 for d in ("backups", "restore") if os.path.isdir(host("/var/lib/swg-panel/" + d))))
step = upd[upd.index("  # 1d)"):upd.index("  # 2) The operator console's own port")]
old = "".join(l for l in compose.splitlines(True) if not re.match(r"\s+(- /var/lib/swg-panel/(backups|restore)\b|SWG_BACKUPS_HIDDEN:)", l))
p = T + "/docker-compose.yml"


def update(text):
    """The update's step 1d on a compose file: (the file after it, what it said)."""
    open(p, "w", encoding="utf-8").write(text)
    r = subprocess.run(["bash", "-c", 'DRYRUN=false; DOCKER_DIR="$1"; note(){ echo "$*"; }\n' + step, "x", T], capture_output=True, text=True)
    return open(p, encoding="utf-8").read(), r.stdout + r.stderr


now, said = update(old)
bare = lambda t: [l.split("#")[0].rstrip() for l in t.splitlines()]
check("an older compose file becomes the present one at an update, its other lines untouched", bare(now) == bare(compose) and old != compose, said)
check("it is done once", update(now) == (now, ""), update(now)[1])
nosub = old[:old.index("\n  swg-sub:")] + old[old.index("\n  swg-node:"):]
one, said = update(nosub)
check("a panel without the subscription container makes its nightly copies too", one.count('SWG_BACKUPS_HIDDEN: "1"') == 1 and update(one) == (one, ""), said)
seen = old.replace("      - /var/lib/swg-panel/configs", "      - /var/lib/swg-panel/confs")
check("one whose subscription container would still read them does not", seen != old and update(seen) == (seen, ""), update(seen)[1])
other = [seen.replace("- ./data/lib:/var/lib/swg-panel:ro", "- ./data/lib:/var/lib/swg-panel" + s) for s in ("", ":z,ro")] + [seen.replace("\n  swg-sub:", "\n  subs:")]
ent = 'entrypoint: ["/opt/swg-panel/swg-sub"]'
other += [seen.replace("\n  swg-sub:", "\n  subs:").replace(ent, 'entrypoint: ["./swg-sub"]').replace("- ./data/lib:/var/lib/swg-panel:ro", m)
          for m in ("- ./data/lib:/var/lib/swg-panel/:ro", "- { type: bind, source: ./data/lib, target: /var/lib/swg-panel, read_only: true }", '- "./data/lib:/var/lib/swg-panel:ro"',
                    '- { type: bind, source: ./data/lib, target: "/var/lib/swg-panel", read_only: true }', "- ./data:/data:ro", "- *state")]
check("(the entrypoint is where it was)", ent in seen)
check("…however its folder is mounted and whatever it is called", all(t != seen and update(t) == (t, "") for t in other), [update(t)[1] for t in other])
none, said = update(nosub.replace("  swg-panel:\n", "  swg-panel:\n    # was beside: swg-sub: with ./data/lib:/var/lib/swg-panel:ro\n", 1))
check("a mount in a comment is none", none.count('SWG_BACKUPS_HIDDEN: "1"') == 1, said)

print("on bare metal: systemd skips a folder that is not there when swg-sub starts")
S = T + "/state"
os.makedirs(S, mode=0o750)
mk = re.search(r"^ensure_sub_mask_dirs\(\)\{.*?^\}", lib, re.S | re.M)
mk = mk.group(0) if mk else ""
heal = upd[upd.index("ensure_sub_server(){"):]
heal = heal[:heal.index("\n}\n") + 3].replace("local unit=/etc/systemd/system/swg-sub.service", 'local unit="$T/swg-sub.service"')
unit = re.search(r"^InaccessiblePaths=.*$", upd, re.M).group(0).replace("${etc}", "/etc/swg-panel").replace("${tls}", "/etc/swg-panel/tls").replace("${st}", S)
before = unit[:unit.index(" -" + S + "/backups")]


def healed(line):
    """An update's look at swg-sub's unit: (the unit after it, what it asked of systemd)."""
    open(T + "/swg-sub.service", "w").write("[Service]\nUser=swgsub\n%sEnvironment=X=1\n" % (line and line + "\n"))
    open(T + "/log", "w").close()
    os.makedirs(T + "/sub", exist_ok=True)
    open(T + "/sub/swg-sub", "w").close()
    r = subprocess.run(["bash", "-c", 'set -euo pipefail; T="$1"; DRYRUN=false; SRC="$T/sub"; SUB_DIR="$T/sub"; STATE_DIR="$2"; info(){ :; }; ok(){ :; }; warn(){ :; }; note(){ :; }\n'
                        'bare_panel_parked(){ return 1; }; id(){ return 0; }; systemctl(){ echo "$*" >> "$T/log"; }\n' + mk + "\n" + heal + "ensure_sub_server", "x", T, S], capture_output=True, text=True)
    return open(T + "/swg-sub.service").read(), [l for l in open(T + "/log").read().splitlines() if not l.startswith("is-")], r.stderr


u, did, err = healed(before)
check("an update hides the backups and what a restore works with from an swg-sub installed before 1.8.14", u == "[Service]\nUser=swgsub\n%s\nEnvironment=X=1\n" % unit, (u, err))
check("…makes their folders first, the panel's alone", all(os.path.isdir(S + "/" + d) and os.stat(S + "/" + d).st_mode & 0o77 == 0 for d in ("configs", "backups", "restore")), os.listdir(S))
check("…and a running swg-sub starts anew, a stopped one stays stopped", did == ["daemon-reload", "try-restart swg-sub"], did)
check("the next update leaves it alone", healed(unit)[:2] == (u, []), healed(unit))
os.rmdir(S + "/restore")
check("a folder that was not there when it started: it starts anew once it is", healed(unit)[1] == ["daemon-reload", "try-restart swg-sub"], healed(unit)[1])
own_ = "InaccessiblePaths=/srv/other"
check("a unit the owner wrote stays as it is", [healed(x)[0].count(S) for x in ("", own_)] == [0, 0] and healed(own_)[1] == [], healed(own_))
inst = R("install-host.sh")
if "--perturb-inst" in sys.argv:
    assert inst.count('$DRYRUN || ensure_sub_mask_dirs "$PREFIX$STATE_DIR" || true\n') == 1, "anchor lost"
    inst = inst.replace('$DRYRUN || ensure_sub_mask_dirs "$PREFIX$STATE_DIR" || true\n', "")
check("a new install makes the folders before swg-sub's unit", 0 < inst.find('ensure_sub_mask_dirs "$PREFIX$STATE_DIR"') < inst.index("then write_sub_unit; run systemctl daemon-reload; fi"))
native = nix[nix.index("The installer's exact ownership and modes"):]
check("…and so does the NixOS module", all('"d ${stateDir}/%s ' % d in native for d in ("configs", "backups", "restore")) and "optional cfg.storeConfigs" not in native)

print("a folder that takes a hidden one's place (a restore, configs)")
src = R("swg-sub")
if "--perturb-watch" in sys.argv:
    assert src.count("                os._exit(1)\n") == 1, "anchor lost"
    src = src.replace("                os._exit(1)\n", "                pass\n")
if "--perturb-loop" in sys.argv:
    assert src.count("if seen(n) is False]") == 1, "anchor lost"
    src = src.replace("if seen(n) is False]", "]")
watch = re.search(r"^def _watch_masks\(.*?(?=^\S)", src, re.S | re.M).group(0)
import contextlib, types


class Ended(BaseException):
    pass


def ends(*looks, uid=0):
    """The look at which swg-sub ends, None if at none; a look: {folder: its device}, the state's own is 1, a folder left out is not there."""
    at, said_ = [0], []

    def stat(p):
        dev = 1 if p == "/state" else looks[at[0]].get(os.path.basename(p))
        if dev is None:
            raise FileNotFoundError(p)
        return types.SimpleNamespace(st_dev=dev)

    def sleep(_s):
        at[0] += 1
        if at[0] == len(looks):
            raise Ended("all looks done")

    def out(code):
        raise Ended(code)
    ns = {"contextlib": contextlib, "os": types.SimpleNamespace(path=os.path, stat=stat, _exit=out, geteuid=lambda: uid), "_NOBODY": 65534, "time": types.SimpleNamespace(sleep=sleep), "_MASK_WATCH_S": 5, "LOG_WARNING": 4,
          "log": lambda prio, msg, *a: said_.append(msg % a)}
    exec(watch, ns)
    try:
        ns["_watch_masks"]("/state")
    except Ended as e:
        return (at[0], said_) if e.args[0] == 1 else None


all_ = {"configs": 7, "backups": 8, "restore": 9}
got = ends(all_, all_, {**all_, "configs": 1}, all_)
check("swg-sub ends once a folder that was hidden can be seen: it is started again with the folder hidden", got and got[0] == 2 and len(got[1]) == 1 and "configs" in got[1][0], got)
check("…not once it has given up root: the folder is closed to it", ends(all_, {**all_, "configs": 1}, all_, uid=65534) is None)
check("…not while the folder is away between two", ends(all_, {**all_, "configs": None}, all_) is None and ends(all_, {**all_, "configs": None}, {**all_, "configs": 1}) is not None)
check("where nothing hides them, or not any more after a new start, it runs on: no start after start", ends({"configs": 1, "backups": 1}, {"configs": 1, "backups": 1, "restore": 1}) is None)
m_ = src[src.index("\ndef main():"):]
check("…and it looks from its start on", "threading.Thread(target=_watch_masks" in m_ and m_.index("target=_watch_masks") < m_.index("waiting for the panel's"))
check("whoever runs it starts it again when it ends so", re.search(r"restart: unless-stopped", sub) and "Restart=on-failure" in inst[inst.index("write_sub_unit(){"):inst.index("write_sub_unit(){") + 4000]
      and 'Restart = "on-failure";' in native)
shutil.rmtree(T, ignore_errors=True)
print("\n%s" % ("FAILED: " + ", ".join(FAILS) if FAILS else "ok"))
sys.exit(1 if FAILS else 0)
