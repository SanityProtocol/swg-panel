"""Self-test — what the subscription container must not see: every file and folder docker-compose.yml puts an empty mount over is
made before the containers are (its state is mounted read-only, so Docker cannot make the place and it would not start), an install
from before 1.8.14 gets the backups hidden at its next update, and the NixOS module hides the same.

Run: python3 tests/sub_masks_selftest.py      (0 = pass)
     --perturb       the folder of the nightly copies is not made: red
     --perturb-old   the update leaves an older docker-compose.yml as it is: red
     --perturb-form  a subscription container is known by how its folder is mounted: red
     --perturb-told  the panel is told only where there were folders to hide: red
"""
import os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = lambda n: open(os.path.join(HERE, "..", n), encoding="utf-8").read()
FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:800]) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


compose, lib, upd, nix = R("docker-compose.yml"), R("lib/common.sh"), R("update.sh"), R("nix/modules/panel.nix")
if "--perturb" in sys.argv:
    assert lib.count("for f in backups restore; do") == 1, "anchor lost"
    lib = lib.replace("for f in backups restore; do", "for f in restore; do")
if "--perturb-old" in sys.argv:
    assert upd.count('for d in ("backups", "restore")]') == 1, "anchor lost"
    upd = upd.replace('for d in ("backups", "restore")]', "for d in ()]")
if "--perturb-told" in sys.argv:
    assert upd.count(""" || ! grep -qE '^ *swg-sub:|^[^#]*swg-panel/swg-sub' """) == 1, "anchor lost"
    upd = upd.replace(""" || ! grep -qE '^ *swg-sub:|^[^#]*swg-panel/swg-sub' "$DOCKER_DIR/docker-compose.yml"; }""", "; }")
if "--perturb-form" in sys.argv:
    assert upd.count("! grep -qE '^ *swg-sub:|^[^#]*swg-panel/swg-sub' ") == 1, "anchor lost"
    upd = upd.replace("! grep -qE '^ *swg-sub:|^[^#]*swg-panel/swg-sub' ", "! grep -q ':/var/lib/swg-panel:ro' ")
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
check("…however its folder is mounted and whatever it is called", all(t != seen and update(t) == (t, "") for t in other), [update(t)[1] for t in other])
shutil.rmtree(T, ignore_errors=True)
print("\n%s" % ("FAILED: " + ", ".join(FAILS) if FAILS else "ok"))
sys.exit(1 if FAILS else 0)
