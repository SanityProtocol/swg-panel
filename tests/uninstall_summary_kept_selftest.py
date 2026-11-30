#!/usr/bin/env python3
"""Self-test — uninstall's closing SUMMARY lists under "Kept" the data a run keeps for a re-install (1.8.12 card
item27-backlog; D7's real runs on alb-onyx, 2026-11-30).

An unattended run keeps /var/lib/swg-panel + /etc/swg-panel (its default answer) and a csqtt server's password store,
each said once where it is decided, ~100 lines above the SUMMARY — whose "Kept" named only the journals, so a reader of
the summary alone (an app run's log tail) took the box for clean. Each site that keeps DATA now adds its own line to
DID_KEEP beside its own "Kept" line.

  [1] rm_csqtt, as shipped (stubs for the system): a kept password store is in DID_KEEP; a deleted one is not
  [2] the five other keep sites, as shipped: each "Kept" line is followed by its DID_KEEP line — the panel's data
      (rm_panel), the Docker panel's data dir, a convert's leftover server state, a WDTT server's identity + passwords,
      the recovery archives
  [3] DID_KEEP is set empty before the component loop (a remover's line survives to the SUMMARY), and the SUMMARY prints
      it under "Kept"

Run: python3 tests/uninstall_summary_kept_selftest.py      (0 = pass)
     --perturb   each change taken back out must turn ITS OWN check red ("N plants, N caught")
"""
import os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PATH = os.environ.get("SWG_USK_UNINST") or os.path.join(ROOT, "uninstall.sh")
SRC = open(PATH, encoding="utf-8").read()

C1 = "[1] rm_csqtt: a kept password store is in the SUMMARY's Kept, a deleted one is not"
C2P = "[2] rm_panel: the kept panel data is in the SUMMARY's Kept"
C2D = "[2] the Docker panel's kept data dir is in the SUMMARY's Kept"
C2O = "[2] a convert's leftover server state, kept, is in the SUMMARY's Kept"
C2W = "[2] a WDTT server's kept identity + passwords are in the SUMMARY's Kept"
C2A = "[2] the kept recovery archives are in the SUMMARY's Kept"
C3 = "[3] DID_KEEP is set before the component loop, and the SUMMARY prints it under Kept"

PLANTS = [
    ("csqtt", '''    DID_KEEP+=("$CSQTT_DIR/$iface — a csqtt server's password store")\n''', "", C1),
    ("panel", '''\n                         DID_KEEP+=("the panel's data — $_kept"); }''', "; }", C2P),
    ("docker", '''; DID_KEEP+=("the Docker panel's data — $DOCKER_DIR/data$_env")''', "", C2D),
    ("orphan", '''; DID_KEEP+=("$_sd — a server's state a convert left")''', "", C2O),
    ("wdtt", '''    DID_KEEP+=("$WDTT_DIR/$iface — a WDTT server's identity + passwords")\n''', "", C2W),
    ("archives", '''    DID_KEEP+=("$_na recovery archive(s) — node token + interface keys"); fi''', "    fi", C2A),
    ("loop-order", "DID_REMOVE=(); DID_KEEP=(); NOT_DONE=()   # NOT_DONE", "DID_REMOVE=(); NOT_DONE=()   # NOT_DONE", C3),
]

if "--perturb" in sys.argv:
    bad = 0
    for name, old, new, must in PLANTS:
        if SRC.count(old) != 1:
            print("  %-12s STALE ANCHOR (%d) — this plant would plant nothing" % (name, SRC.count(old))); bad += 1; continue
        d = tempfile.mkdtemp(prefix="usk-plant-")
        f = os.path.join(d, "uninstall.sh")
        open(f, "w", encoding="utf-8").write(SRC.replace(old, new))
        r = subprocess.run([sys.executable, __file__], env=dict(os.environ, SWG_USK_UNINST=f), capture_output=True, text=True, timeout=120)
        shutil.rmtree(d, ignore_errors=True)
        red = ("FAIL " + must) in r.stdout and r.returncode != 0
        print("  %-12s %s" % (name, "caught" if red else ("CRASHED" if "Traceback" in r.stderr else "NOT CAUGHT")))
        bad += not red
    print("%d plants, %d caught" % (len(PLANTS), len(PLANTS) - bad))
    sys.exit(1 if bad else 0)

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:1200]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


def lift(name):
    m = re.search(r"^%s\(\)\{.*?^\}\n" % re.escape(name), SRC, re.S | re.M)
    return m.group(0) if m else ""


# ── [1] rm_csqtt, run ────────────────────────────────────────────────────────────────────────────────────────────────
print("[1] rm_csqtt, as shipped")
SB = tempfile.mkdtemp(prefix="usk-")
FN = lift("rm_csqtt")
check("[0] rm_csqtt lifts out of uninstall.sh", FN.startswith("rm_csqtt(){"))
STUBS = r'''
DRYRUN=false; SD="%s/units"; CSQTT_DIR="%s/csqtt"
info(){ echo "INFO $*"; }; ok(){ echo "OK $*"; }; run(){ echo "RUN $*"; }; rmrf(){ echo "RMRF $*"; }
_rm_egress_rules(){ :; }; rec_paths(){ :; }; ip(){ :; }
ask_yn(){ local v="$3"; [ -n "${!v:-}" ] || printf -v "$v" '%%s' "$2"; }
''' % (SB, SB)


def csqtt(answer):
    os.makedirs(os.path.join(SB, "units"), exist_ok=True)
    os.makedirs(os.path.join(SB, "csqtt", "c1"), exist_ok=True)
    unit = os.path.join(SB, "units", "swg-csqtt-c1.service")
    open(unit, "w").write("[Unit]\n")
    script = "\n".join(["set -uo pipefail", STUBS, FN, "DID_KEEP=()", 'rm_csqtt "%s"' % unit,
                        'printf "KEPT=%s\\n" "${DID_KEEP[@]-}"'])
    r = subprocess.run(["bash", "-c", script], env=dict(os.environ, CSQTT_DATA_DEL=answer), capture_output=True, text=True, timeout=60)
    return r.returncode, [l[5:] for l in r.stdout.splitlines() if l.startswith("KEPT=") and l[5:]], r.stdout + r.stderr


rc, kept, out = csqtt("no")
want = os.path.join(SB, "csqtt", "c1") + " — a csqtt server's password store"
rc2, kept2, out2 = csqtt("yes")
check(C1, rc == 0 and kept == [want] and rc2 == 0 and kept2 == [] and "RMRF " + os.path.join(SB, "csqtt", "c1") in out2,
      (rc, kept, rc2, kept2, out[-400:], out2[-400:]))
shutil.rmtree(SB, ignore_errors=True)

# ── [2] the other keep sites ─────────────────────────────────────────────────────────────────────────────────────────
print("\n[2] the other keep sites, as shipped")
PANEL = lift("rm_panel")
check(C2P, '[ -n "$_kept" ] && { ok "Kept $_kept — a re-install comes back as this same panel, and its nodes keep syncing"\n'
           '                         DID_KEEP+=("the panel\'s data — $_kept"); }' in PANEL, PANEL[:200])
check(C2D, 'ok "Kept $DOCKER_DIR/data$_env for a future reinstall"; DID_KEEP+=("the Docker panel\'s data — $DOCKER_DIR/data$_env")' in SRC)
LEFT = lift("rm_leftovers")
check(C2O, 'else ok "Kept $_sd"; DID_KEEP+=("$_sd — a server\'s state a convert left"); fi; done' in LEFT, LEFT[:200])
WDTT = lift("rm_wdtt")
check(C2W, 'ok "Kept $WDTT_DIR/$iface (server identity + passwords) for a future re-install"\n'
           '    DID_KEEP+=("$WDTT_DIR/$iface — a WDTT server\'s identity + passwords")' in WDTT, WDTT[:200])
check(C2A, '''  else info "  Kept — delete by hand once you no longer need them:"; _archives | sed 's/^/      /'   # …naming them\n'''
           '''    DID_KEEP+=("$_na recovery archive(s) — node token + interface keys"); fi''' in SRC)

# ── [3] the list's life ──────────────────────────────────────────────────────────────────────────────────────────────
print("\n[3] DID_KEEP's life, as shipped")
i = SRC.find("DID_REMOVE=(); DID_KEEP=(); NOT_DONE=()")
j = SRC.find('then "${CFN[$i]}" "${CARG[$i]}"')
k = SRC.find('''if [ "${#DID_KEEP[@]}" -gt 0 ]; then echo "  $(b Kept):"''')
check(C3, 0 < i < j < k, (i, j, k))

print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d\n  " % len(FAILS) + "\n  ".join(FAILS)))
sys.exit(1 if FAILS else 0)
