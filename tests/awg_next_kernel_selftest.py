#!/usr/bin/env python3
"""Self-test: AmneziaWG's kernel module for the kernel a restart starts (1.8.14, card debian-next-kernel-1814).

A Debian server still on its install image's kernel, whose headers the archive has dropped: no module can be built for it.
apt then installed nothing of "dkms linux-headers-<running>", DKMS included, nothing was registered, and after the restart
the installer recommends awg interfaces stayed on the slower userspace datapath until some later update.

  [1] lib/common.sh's REAL awg_build_from_source, driven on a fake box: DKMS installed by itself, the module registered and
      built for the newer kernel, never for the running one; the userspace answer (rc 1) for now
  [2] CONTROLS: the running kernel's headers are here → built for it as before; no newer kernel → no DKMS, nothing registered;
      the package's DKMS already built it → no clone at all
  [3] a module that does not compile for the newer kernel: recorded for THAT kernel, the registration taken back, not built
      again at the next run; a still newer kernel, or the running one's headers, is tried. One the box cut short is not
      recorded and is finished at the next run
  [4] the installers' last word: slower until the restart onto that kernel; CONTROL: the usual words without one
  [5] awg_next_kernel: by version, not by text; never an older one; the installed kernel a restart starts, not one that has
      headers only; nothing when that one has no headers, and nothing in a container

Run: python3 tests/awg_next_kernel_selftest.py      (0 = pass)
     --plant running    the module is built for the running kernel whatever headers there are, as before → RED on [1], [3]
     --plant nodkms     DKMS is not installed by itself → RED on [1], [3]
     --plant norecord   a module that does not compile for the newer kernel is not recorded → RED on [3]
     --plant wrongkernel  …is recorded against the running one → RED on [3]
     --plant leftover   a tree registered before is not built for the newer kernel → RED on [2], [3]
     --plant unsaid     its failure to compile never reaches the log, so it is not recorded → RED on [3]
     --plant older      a kernel older than the one a restart starts is built for → RED on [5]
     --plant headersonly  headers alone choose the next kernel → RED on [5]
     --plant container  a container is offered a kernel → RED on [5]
     --plant words      the installers' last word does not ask for the newer kernel → RED on [4]
     --plant lexsort    the newest kernel by text → RED on [5]
"""
import os, shutil, subprocess, sys, tempfile
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else ""
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = open(os.path.join(ROOT, "lib/common.sh"), encoding="utf-8").read()
FAILS, SEC = [], [0]
def sec(n, t): SEC[0] = n; print("[%d] %s" % (n, t))
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + ("" if cond else "  - " + str(detail)[-700:]))
    if not cond: FAILS.append((SEC[0], name))
PLANTS = {
    "running": ('  k="$(_awg_build_kernel)"\n  run make', '  k="$(uname -r)"\n  run make', {1, 3}),
    "nodkms": ('have dkms || ! have apt-get || run apt-get install -y --no-install-recommends dkms >/dev/null 2>&1 || true', ':', {1, 3}),
    "norecord": ('[ -n "$_bk" ] && ! awg_mod_built', '[ -e "$(_awg_kbuild)" ] && ! awg_mod_built', {3}),
    "wrongkernel": ('local k old=""; k="$(_awg_build_kernel)"', 'local k old=""; k="$(uname -r)"', {3}),
    "leftover": ('awg_dkms_build_for "$_bk" >"$w/dkms.log" 2>&1', ': >"$w/dkms.log"', {2, 3}),
    "unsaid": ('cat "$w/dkms.log" >>"$w/mod.log" 2>/dev/null || true', ':', {3}),
    "headersonly": ('if [ -n "$img" ] && [ -e "$L/$img/build" ]; then k="$img"; else k="$hd"; fi', 'k="$hd"', {5}),
    "older": ('  [ "$(printf \'%s\\n%s\\n\' "$img" "$k" | sort -V | tail -n1)" = "$k" ] || return 1\n', '', {5}),
    "container": ('[ ! -e "${SWG_CONTAINER_MARK:-/run/systemd/container}" ] || return 1', ':', {5}),
    "words": ('if k="$(awg_reboot_kernel)"; then\n    warn', 'if false; then\n    warn', {4}),
    "lexsort": ('img="$(printf \'%s\\n%s\\n\' "$img" "$k" | sort -V | tail -n1)"', 'img="$(printf \'%s\\n%s\\n\' "$img" "$k" | sort | tail -n1)"', {5}),
}
if PLANT:
    a, b, WANT = PLANTS[PLANT]
    assert SRC.count(a) == 1, "plant anchor missing - this run would measure nothing"
    SRC = SRC.replace(a, b)
T = tempfile.mkdtemp(prefix="nextk-")
LIB = T + "/common.sh"; open(LIB, "w", encoding="utf-8").write(SRC)
OLD, NEW = "6.1.0-53-cloud-amd64", "6.1.0-59-cloud-amd64"

# The box: apt-get refuses a line that names the running kernel's headers (gone from the archive) and installs none of it;
# dkms needs the headers of the kernel it builds for; modprobe loads only what the running kernel has.
APT = r'''#!/bin/bash
echo "apt-get $*" >> "$B/calls"
for a; do [ "$a" = "linux-headers-$KR" ] && [ ! -e "$B/mods/$KR/build" ] && exit 100; done
for a; do case "$a" in dkms) cp "$B/dkms.real" "$B/bin/dkms";; esac; done; exit 0
'''
DKMS = r'''#!/bin/bash
[ "$1" = status ] || echo "dkms $*" >> "$B/calls"
k=$(sed -n 's/.* -k \([^ ]*\).*/\1/p' <<< "$*")
case $1 in
  status) [ ! -e "$B/tree" ] || echo "amneziawg/1.0.0: added";;
  add) touch "$B/tree";;
  remove) rm -rf "$B/tree" "$B/dkms";;
  build) [ -e "$B/mods/$k/build" ] || exit 1
    if [ -e "$B/broken" ]; then mkdir -p "$B/dkms/amneziawg/1.0.0/build"; cat "$B/broken" > "$B/dkms/amneziawg/1.0.0/build/make.log"; exit 10; fi;;
  install) [ ! -e "$B/broken" ] || { mkdir -p "$B/dkms/amneziawg/1.0.0/build"; cat "$B/broken" > "$B/dkms/amneziawg/1.0.0/build/make.log"; exit 10; }; mkdir -p "$B/mods/$k/updates/dkms"; touch "$B/mods/$k/updates/dkms/amneziawg.ko";;
esac; exit 0
'''
def box(kernels, dkms=False, tree=False):
    """kernels: {release: (headers, module)} -> a fresh fake box."""
    b = tempfile.mkdtemp(dir=T); os.makedirs(b + "/bin"); os.makedirs(b + "/mods"); os.makedirs(b + "/boot")
    for k, (hd, mod) in kernels.items():
        os.makedirs(b + "/mods/" + k); open(b + "/boot/vmlinuz-" + k, "w").close()
        if hd: os.makedirs(b + "/mods/" + k + "/build")
        if mod: os.makedirs(b + "/mods/" + k + "/updates/dkms"); open(b + "/mods/" + k + "/updates/dkms/amneziawg.ko", "w").close()
    def prog(n, s): open(b + "/" + n, "w").write(s); os.chmod(b + "/" + n, 0o755)
    prog("bin/apt-get", APT); prog("dkms.real", DKMS); open(b + "/calls", "w").close()
    prog("bin/make", '#!/bin/sh\necho "make $*" >> "$B/calls"\n')
    for n in ("awg", "awg-quick"): prog("bin/" + n, "#!/bin/sh\n# HeaderProtectionKey\n")
    prog("bin/modprobe", '#!/bin/sh\n[ -e "$B/mods/$KR/updates/dkms/amneziawg.ko" ]\n')
    prog("bin/modinfo", '#!/bin/sh\n[ -e "$B/mods/$KR/updates/dkms/amneziawg.ko" ]\n')
    if dkms: prog("bin/dkms", DKMS)
    if tree: open(b + "/tree", "w").close()
    return b
STUBS = r'''
uname(){ if [ "$1" = -r ]; then echo "$KR"; else command uname "$@"; fi; }
have(){ [ "$1" != dkms ] || { [ -x "$B/bin/dkms" ]; return; }; command -v "$1" > /dev/null 2>&1; }
run(){ "$@"; }; info(){ echo "INFO $*"; }; warn(){ echo "WARN $*"; }; note(){ echo "NOTE $*"; }
DRYRUN=false; AWG_MOD_FAILED="$B/failed"
ensure_awg_headers_follow(){ return 0; }; awg_module_head(){ echo abc1234; }; awg_compat_patch(){ return 0; }; 
awg_dkms_build_all_kernels(){ local k; [ -e "$B/tree" ] || return 0   # as the real one: installed kernels with headers, the registered tree
  for k in "$B"/mods/*; do k="${k##*/}"; if [ -e "$B/boot/vmlinuz-$k" ] && [ -e "$B/mods/$k/build" ]; then dkms install -m amneziawg -v 1.0.0 -k "$k"; fi; done; return 0; }
awg_dkms_build_for(){ [ ! -e "$B/tree" ] || dkms install -m amneziawg -v 1.0.0 -k "$1" || cat "$B/dkms/amneziawg/1.0.0/build/make.log"; return 0; }   # as the real one
git_clone_depth1(){ echo clone >> "$B/calls"; mkdir -p "$2/src"; echo 'PACKAGE_VERSION="1.0.0"' > "$2/src/dkms.conf"; }
'''
def go(b, body="awg_build_from_source; echo RC=$?", kr=OLD):
    open(b + "/calls", "w").close()
    e = dict(os.environ, B=b, KR=kr, PATH=b + "/bin:" + os.environ["PATH"], SWG_LIB_MODULES=b + "/mods", SWG_BOOT=b + "/boot", SWG_CONTAINER_MARK=b + "/container", SWG_DKMS_TREE=b + "/dkms", TMPDIR=b)
    r = subprocess.run(["bash", "-c", 'source "$1" > /dev/null 2>&1; set +e\n' + STUBS + body, "_", LIB], capture_output=True, text=True, env=e)
    return r.stdout + r.stderr, open(b + "/calls").read()
ko = lambda b, k: os.path.exists(b + "/mods/%s/updates/dkms/amneziawg.ko" % k)
COMPILE = "/var/lib/dkms/amneziawg/1.0.0/build/compat/compat.h:812:9: error: too many arguments to function 'setup_udp_tunnel_sock'\n"
SHORT = "gcc-12: fatal error: Killed signal terminated program cc1\n"

sec(1, "the running kernel's headers are gone, a newer kernel is here")
b = box({OLD: (False, False), NEW: (True, False)}); o, c = go(b)
check("DKMS is installed by itself", "install -y --no-install-recommends dkms\n" in c, c)
check("the module is registered and built for the newer kernel", ko(b, NEW) and "dkms add" in c and os.path.exists(b + "/tree"), c)
check("...and nothing is built for the running one", "-k " + OLD not in c and "make -C" not in c.replace("dkms-install", "").replace("make -C " + b, "") and not ko(b, OLD), c)
check("userspace for now, and no word of a failed build", "RC=1" in o and "did not build" not in o, o)
check("nothing is recorded as not compiling", not os.path.exists(b + "/failed"))
o, c = go(b, kr=NEW)
check("after the restart the module loads: nothing to do", "RC=0" in o and not c, (o, c))

sec(2, "controls")
b = box({OLD: (True, False), NEW: (True, False)}); o, c = go(b)
check("the running kernel's headers are here: built for it, as before", "RC=0" in o and ko(b, OLD) and "dkms build -m amneziawg -v 1.0.0 -k " + OLD in c, (o, c))
b = box({OLD: (False, False)}); o, c = go(b)
check("no newer kernel: DKMS is not installed for nothing, nothing is registered", "RC=1" in o and "recommends dkms\n" not in c and "dkms add" not in c, (o, c))
check("...the reason is the missing headers", "did not build for %s: error: the headers of the running kernel are not available" % OLD in o, o)
b = box({"6.1.0-50-cloud-amd64": (True, False), OLD: (False, False)}, dkms=True); o, c = go(b)
check("only an OLDER kernel has headers: registered for the next kernel to come, as before, built for none", "RC=1" in o and "dkms add" in c and not ko(b, "6.1.0-50-cloud-amd64"), (o, c))
b = box({OLD: (False, False), NEW: (True, False)}, dkms=True, tree=True); o, c = go(b)
check("a tree registered before (the package's, the operator's or ours): built for the newer kernel, no clone, nothing removed", "RC=1" in o and ko(b, NEW) and "clone" not in c and "remove" not in c and "did not build" not in o, (o, c))
b = box({OLD: (False, False), NEW: (True, True)}, dkms=True, tree=True); o, c = go(b)
check("the package's DKMS built it for the newer kernel already: no clone, no build", "RC=1" in o and "clone" not in c and "did not build" not in o, (o, c))

sec(3, "the module does not build for the newer kernel")
b = box({OLD: (False, False), NEW: (True, False)}); open(b + "/broken", "w").write(COMPILE); o, c = go(b)
check("said for that kernel, with the compiler's words", "did not build for %s: " % NEW in o and "too many arguments" in o, o)
check("the registration is taken back", not os.path.exists(b + "/tree") and "dkms remove" in c, c)
check("recorded, for the kernel it was built for", os.path.exists(b + "/failed") and open(b + "/failed").read().split() == ["kernel=" + NEW, "src=abc1234"])
o, c = go(b)
check("...and the next run does not build it again", "RC=1" in o and "clone" not in c and "dkms build" not in c, (o, c))
o, c = go(b, kr=NEW)
check("...nor after the restart onto that kernel", "RC=1" in o and "dkms build" not in c, (o, c))
os.remove(b + "/broken"); os.makedirs(b + "/mods/" + OLD + "/build"); o, c = go(b)
check("...the running kernel's headers arrive: it is built for that one, never tried before", "RC=0" in o and ko(b, OLD), (o, c))
b = box({OLD: (False, False), NEW: (True, False)}); open(b + "/broken", "w").write(COMPILE); go(b); os.remove(b + "/broken")
N3 = "6.1.0-60-cloud-amd64"; os.makedirs(b + "/mods/" + N3 + "/build"); open(b + "/boot/vmlinuz-" + N3, "w").close(); o, c = go(b)
check("...a still newer kernel is installed: it is built for that one", ko(b, N3) and "did not build" not in o, (o, c))
b = box({OLD: (False, False), NEW: (True, False)}); open(b + "/broken", "w").write(SHORT); o, c = go(b)
check("a build the box cut short: not recorded", not os.path.exists(b + "/failed") and "did not build for " + NEW in o, (o, c))
os.remove(b + "/broken"); o, c = go(b)
check("...and tried again at the next run", ko(b, NEW) and "did not build" not in o, (o, c))
b = box({OLD: (False, False), NEW: (True, False)}); os.remove(b + "/boot/vmlinuz-" + NEW); open(b + "/broken", "w").write(SHORT); go(b); os.remove(b + "/broken"); o, c = go(b)
check("...also for a kernel whose headers alone are here", ko(b, NEW) and "did not build" not in o, (o, c))
b = box({OLD: (False, False), NEW: (True, False)}, dkms=True, tree=True); open(b + "/broken", "w").write(COMPILE); o, c = go(b)
check("a tree registered before does not compile: recorded, and left where it is", os.path.exists(b + "/failed") and os.path.exists(b + "/tree"), (o, c))
o, c = go(b)
check("...and not built again", "dkms install" not in c and "clone" not in c, (o, c))

sec(4, "the installers' last word")
b = box({OLD: (False, False), NEW: (True, True)}); o, _ = go(b, "awg_userspace_warn")
check("slower until the restart onto the newer kernel", "AmneziaWG runs slower until you restart this server: its kernel module is ready for the new kernel %s." % NEW in o and "SLOWER" not in o, o)
os.remove(b + "/boot/vmlinuz-" + NEW); o, _ = go(b, "awg_userspace_warn")
check("...its headers here but not the kernel itself: the system updates first, then the restart", "its kernel module is ready for kernel %s, which is not installed yet. Install the system updates, then restart." % NEW in o and "SLOWER" not in o, o)
b = box({OLD: (False, False), NEW: (True, False)}); o, _ = go(b, "awg_userspace_warn")
check("CONTROL: it has no module there: the usual words", "will run on the SLOWER userspace datapath" in o and "runs slower" not in o, o)
for f in ("install-host.sh", "install-node.sh"):
    t = open(os.path.join(ROOT, f), encoding="utf-8").read()
    check(f + " says it", t.count("awg_userspace_warn\n") == 1 and "SLOWER" not in t)
u = open(os.path.join(ROOT, "update.sh"), encoding="utf-8").read()
check("update.sh's heal closes with the restart", 'have amneziawg-go && _rk="$(awg_reboot_kernel)"; then   # built' in u and u.index('_rk="$(awg_reboot_kernel)"; then   # built') < u.index("AmneziaWG healed — running the slower USERSPACE"))

sec(5, "awg_next_kernel")
q = 'k="$(awg_next_kernel)" && echo "K=$k" || echo NONE'
h = lambda *ks: {k: (True, False) for k in ks}
o, _ = go(box(h("6.8.0-99-generic", "6.8.0-149-generic", "6.8.0-35-generic")), q, kr="6.8.0-40-generic")
check("149 over 99", "K=6.8.0-149-generic" in o, o)
o, _ = go(box(h("6.8.0-99-generic")), q, kr="6.8.0-149-generic")
check("never an older one", "NONE" in o, o)

b = box(h("6.8.0-149-generic", "7.0.0-38-generic")); os.remove(b + "/boot/vmlinuz-7.0.0-38-generic"); o, _ = go(b, q, kr="6.8.0-35-generic")
check("149 is installed, 7.0.0-38 has headers only: 149", "K=6.8.0-149-generic" in o, o)
os.remove(b + "/boot/vmlinuz-6.8.0-149-generic"); o, _ = go(b, q, kr="6.8.0-35-generic")
check("...none installed: the newest whose headers are here", "K=7.0.0-38-generic" in o, o)
b = box({**h("6.1.0-59-cloud-amd64"), "6.12.0-1-cloud-amd64": (False, False)}); o, _ = go(b, q)
check("the kernel a restart starts has no headers: nothing", "NONE" in o, o)
b = box({"6.1.0-56-cloud-amd64": (False, False), **h("6.1.0-59-cloud-amd64")}); os.remove(b + "/boot/vmlinuz-6.1.0-59-cloud-amd64"); o, _ = go(b, q)
check("...but a still newer one has them, not installed yet: that one", "K=6.1.0-59-cloud-amd64" in o, o)
b = box(h("6.8.0-149-generic")); open(b + "/container", "w").close(); o, _ = go(b, q, kr="6.8.0-35-generic")
check("in a container: nothing", "NONE" in o, o)

shutil.rmtree(T, ignore_errors=True)
got = {n for n, _ in FAILS}
if PLANT:
    print("plant %s: %s" % (PLANT, "RED as it must be" if got and got <= WANT else "NOT CAUGHT" if not got else "also red elsewhere: %s" % FAILS))
    sys.exit(0 if got and got <= WANT else 1)
print("%s - %d failed" % ("RED" if FAILS else "GREEN", len(FAILS))); sys.exit(1 if FAILS else 0)
