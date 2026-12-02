#!/usr/bin/env python3
"""Self-test — a turn proxy's loopback source ports from ONE sock_diag dump, /proc only where the box cannot give them.

`wg_sports` (turn_wg_sports_proc_selftest.py says what it is for) was read by walking every pid's cgroup, the proxies' fds
and /proc/net/udp — which the kernel re-walks for every page it prints: ~130 ms a pass at 20,000 streams. One
NETLINK_SOCK_DIAG dump lists the connected IPv4 UDP sockets with the id of the cgroup each was made in (kernel 5.7+), the
inode of the unit's cgroup2 directory: ~7.5 ms at 20,000 (1.8.12 item 20's analysis; 4.1 → 0.3 ms on swgt).

  [1] The real kernel: this process opens sockets and is named a proxy unit — the dump reports exactly its connected UDP
      sockets from 127.0.0.1 to 127.0.0.1 (not one to 127.0.0.53, an unconnected one, a TCP pair, one to a remote
      address), with the same ports as the /proc read; another unit's sockets are not its.
  [2] The cgroup tree: every directory whose path names a turn-proxy unit (system.slice, a slice of its own, an LXC
      container's hierarchy) maps its inode to the unit; other units do not.
  [3] The cache: a new cgroup id walks the tree once, a known one never; a non-proxy id is remembered too, so a socket
      that comes and goes (a lookup through a resolver on 127.0.0.1) never walks again; a unit's restart (a new id) walks
      again; past _SD_KEEP ids the unseen ones go.
  [4] Where the box cannot give it: a socket with no cgroup id (a kernel before 5.7), this process not in a cgroup2
      directory (a cgroup v1 box), no cgroup2 hierarchy, no sock_diag / udp_diag (ENOENT, EPROTONOSUPPORT) → None and
      /proc from then on (no dump again); the dump refused otherwise, or a loopback socket in the cgroup2 root (its owner
      unknown: 5.7–5.14 kernels put every socket there while net_cls / net_prio is in use) → None this pass only, the
      dump's answer again once it is gone; _attach_turn_wg_sports then reads /proc.
  [5] The cgroup2 mount: /sys/fs/cgroup, a hybrid box's /sys/fs/cgroup/unified, none on a cgroup v1 box.
  [6] A Docker node: nothing asked, no dump.
  [7] The kernel's answer, parsed: a socket's port (network order), addresses and cgroup id; a dump that ends in an
      error (-ENOENT: no udp_diag on this kernel) is a refused dump, not "no sockets", and so is an NLMSG_ERROR — each
      with its errno; parts read 64 KiB at a time.
  [1] is skipped where this kernel names no socket's cgroup, or this process is not in a cgroup2 directory.

Run: python3 tests/turn_wg_sports_diag_selftest.py   (0 = pass)
  --plant <x>  plant one defect and expect RED on its own check (exit 0 when caught).
     anypeer     the peer address is not checked (a socket to 127.0.0.53 counts)
     byteorder   the port is read in host byte order
     nocgfall    a socket without a cgroup id is taken as "not a proxy" instead of falling back to /proc
     noself      a box whose processes are not in cgroup2 (v1) is read by the dump
     walkeach    the cgroup tree is walked on every pass
     dropeach    ids this dump did not show are dropped on every pass (a socket that comes and goes walks again)
     neverdrop   ids are kept past _SD_KEEP
     offonerr    a refused dump switches the box to /proc for good
     rootcg      a loopback socket in the cgroup2 root is taken as no proxy's (a net_cls box answers {} for good)
     enoentkeep  no udp_diag (ENOENT) asks the kernel again every pass
     errnoerr    an NLMSG_ERROR's errno is not carried
     doneerr     a dump that ends in an error reads as "no sockets"
"""
import importlib.machinery, importlib.util, io, os, socket, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else None
SRC = open(os.path.join(ROOT, "swg-noded"), encoding="utf-8").read()
FAILS = []


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — %s" % (detail,)) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


PLANTS = {
    "anypeer": ("""if src == lo and dst == lo]""", """if src == lo]"""),
    "byteorder": ("""rows.append((struct.unpack_from(">H", data, b + 4)[0]""", """rows.append((struct.unpack_from("=H", data, b + 4)[0]"""),
    "nocgfall": ("""    if any(cg is None for _p, cg in mine):""", """    if False:"""),
    "noself": ('        st["root"] = _cg2_root() if _cg2_holds_us() else ""', '        st["root"] = _cg2_root()'),
    "walkeach": ("""    if any(cg not in units for _p, cg in mine):""", """    if mine:"""),
    "dropeach": ("""    if len(units) > _SD_KEEP:""", """    if True:"""),
    "neverdrop": ("""    if len(units) > _SD_KEEP:""", """    if False:"""),
    "offonerr": ("""        if e.errno in (2, 93):""", """        if True:"""),
    "rootcg": ("""    if any(cg == top for _p, cg in mine):
        return None""", """    pass"""),
    "enoentkeep": ("""        if e.errno in (2, 93):""", """        if e.errno == 93:"""),
    "errnoerr": ("""raise OSError(-min(0, struct.unpack_from("=i", data, off + 16)[0]), "sock_diag refused")""",
                 """raise OSError("sock_diag refused")"""),
    "doneerr": ("""                    if err < 0:""", """                    if False:"""),
}
if PLANT:
    a, b = PLANTS[PLANT]
    assert SRC.count(a) == 1, "plant anchor not unique/absent — this run would measure nothing: " + PLANT
    SRC = SRC.replace(a, b)

T = tempfile.mkdtemp(prefix="wgsdiag-")
prog = os.path.join(T, "swg-noded")
open(prog, "w", encoding="utf-8").write(SRC)
os.environ["SWG_NODED_STATE"] = os.path.join(T, "state")
ld = importlib.machinery.SourceFileLoader("wsd_noded", prog)
N = importlib.util.module_from_spec(importlib.util.spec_from_loader("wsd_noded", ld))
try:
    ld.exec_module(N)
except SystemExit:
    pass
sys.excepthook, threading.excepthook = sys.__excepthook__, threading.__excepthook__
N.log = lambda *a, **k: None
REAL = {k: getattr(N, k) for k in ("_udp4_connected", "_cg2_turn_units", "_cg2_root", "_cg2_holds_us", "_service_of_pid")}
U, OTHER = "vk-turn-proxy-WINGS-N-56004", "vk-turn-proxy-samosvalishe-56007"


def reset(**over):
    for k, v in REAL.items():
        setattr(N, k, v)
    N._cg2_holds_us = lambda: True          # [1] keeps the real one (see there)
    for k, v in over.items():
        setattr(N, k, v)
    N._SD.update(root=None, units={}, off=False)


# ── [1] the real kernel ──────────────────────────────────────────────────────────────────────
print("[1] the real kernel")
root = REAL["_cg2_root"]()
cgpath = ""
with open("/proc/self/cgroup") as f:
    for ln in f:
        if ln.startswith("0::"):
            cgpath = ln.strip()[3:]
mycg = os.stat(root + cgpath).st_ino if root and cgpath else None
probe = None
if mycg is not None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0)); s.connect(("127.0.0.1", 9))
        with __import__("contextlib").suppress(OSError):
            probe = [r for r in REAL["_udp4_connected"]() if r[3] == mycg]   # by its cgroup, not its port: a port read
if not probe or not REAL["_cg2_holds_us"]():                                      # wrong must not skip the checks below
    print("  SKIP this kernel gives no socket cgroup id (cgroup2 %r, kernel before 5.7?) — [2]–[6] still run" % root)
else:
    keep = []
    def sock(kind, bind, peer=None):
        s = socket.socket(socket.AF_INET, kind); keep.append(s)
        s.bind(bind)
        if peer:
            s.connect(peer)
        return s.getsockname()[1]
    lsn = socket.socket(socket.AF_INET, socket.SOCK_STREAM); keep.append(lsn); lsn.bind(("127.0.0.1", 0)); lsn.listen(1)
    good = {str(sock(socket.SOCK_DGRAM, ("127.0.0.1", 0), ("127.0.0.1", 51820))) for _ in range(3)}
    dns = str(sock(socket.SOCK_DGRAM, ("127.0.0.1", 0), ("127.0.0.53", 53)))
    unc = str(sock(socket.SOCK_DGRAM, ("127.0.0.1", 0)))
    tcp = str(sock(socket.SOCK_STREAM, ("127.0.0.1", 0), lsn.getsockname()))
    remote = None
    with __import__("contextlib").suppress(OSError):
        remote = str(sock(socket.SOCK_DGRAM, ("0.0.0.0", 0), ("203.0.113.9", 443)))
    def same_cg(pid):     # every process of this cgroup is the "unit", as its cgroup makes it for the dump
        try:
            with open("/proc/%s/cgroup" % pid) as f:
                return any(ln.strip() == "0::" + cgpath for ln in f)
        except OSError:
            return False
    reset(_cg2_turn_units=lambda r: {mycg: U}, _service_of_pid=lambda pid: U if same_cg(pid) else "",
          _cg2_holds_us=REAL["_cg2_holds_us"])
    got = N._turn_wg_sports_diag([U, OTHER])
    old = N._turn_wg_sports_proc([U, OTHER])
    mine = (got or {}).get(U, set())
    check("[1] the connected UDP sockets 127.0.0.1 → 127.0.0.1 of the unit's cgroup, as strings", good <= mine, (got, good))
    check("[1] not one to 127.0.0.53, an unconnected one, a TCP pair, one to a remote address",
          not ({dns, unc, tcp, remote} & mine), got)
    check("[1] the same ports as the /proc read of the same sockets", got == old, (got, old))
    check("[1] another unit's sockets are not this one's", OTHER not in (got or {}), got)
    reset(_cg2_turn_units=lambda r: {}, _service_of_pid=lambda pid: "", _cg2_holds_us=REAL["_cg2_holds_us"])
    check("[1] a cgroup that names no proxy: nothing", N._turn_wg_sports_diag([U]) == {}, N._turn_wg_sports_diag([U]))
    for s in keep:
        s.close()

# ── [2] the cgroup tree ───────────────────────────────────────────────────────────────────────
print("\n[2] the cgroup tree")
reset()
fake = os.path.join(T, "cg")
dirs = {"system.slice/%s.service" % U: U, "swg-turn.slice/vk-turn-proxy-own-56010.service": "vk-turn-proxy-own-56010",
        "lxc.payload.c1/system.slice/vk-turn-proxy-lxc-56012.service": "vk-turn-proxy-lxc-56012",
        "system.slice/other.service": None, "user.slice": None}
for d in dirs:
    os.makedirs(os.path.join(fake, d))
m = N._cg2_turn_units(fake)
want = {os.stat(os.path.join(fake, d)).st_ino: u for d, u in dirs.items() if u}
check("[2] system.slice, a slice of its own, an LXC container's hierarchy: each unit's directory by its inode", m == want, (m, want))

# ── [3] the cache ────────────────────────────────────────────────────────────────────────────
print("\n[3] the cache")
LO = b"\x7f\x00\x00\x01"
WALKS, ROWS = [], []
reset(_cg2_root=lambda: fake, _udp4_connected=lambda: list(ROWS),
      _cg2_turn_units=lambda r: (WALKS.append(r), {101: U, 202: OTHER})[1])
ROWS[:] = [(50000, LO, LO, 101), (50001, LO, LO, 101), (50002, LO, LO, 999)]
got = N._turn_wg_sports_diag([U, OTHER])
check("[3] a new id walks the tree once; the unit's ports; a non-proxy id answers nothing",
      len(WALKS) == 1 and got == {U: {"50000", "50001"}}, (WALKS, got))
got = N._turn_wg_sports_diag([U, OTHER])
check("[3] known ids (the proxy's and the non-proxy's) never walk again", len(WALKS) == 1 and got == {U: {"50000", "50001"}},
      (WALKS, got))
ROWS[:] = [(50000, LO, LO, 101)]
N._turn_wg_sports_diag([U, OTHER])
ROWS[:] = [(50000, LO, LO, 101), (50004, LO, LO, 999)]
got = N._turn_wg_sports_diag([U, OTHER])
check("[3] a non-proxy socket that comes and goes (a lookup through 127.0.0.1) never walks again", len(WALKS) == 1, WALKS)
ROWS[:] = [(50003, LO, LO, 202)]
got = N._turn_wg_sports_diag([U, OTHER])
check("[3] a unit's restart (a new id) walks again", len(WALKS) == 2 and got == {OTHER: {"50003"}}, (WALKS, got))
check("[3] up to _SD_KEEP ids are remembered, unseen ones too", set(N._SD["units"]) == {101, 202, 999}, N._SD["units"])
ROWS[:] = [(50003, LO, LO, 202)] + [(40000 + i, LO, LO, 5000 + i) for i in range(N._SD_KEEP)]
N._turn_wg_sports_diag([U, OTHER])
ROWS[:] = [(50003, LO, LO, 202)]
N._turn_wg_sports_diag([U, OTHER])
check("[3] past _SD_KEEP, the ids this dump did not show go", set(N._SD["units"]) == {202}, len(N._SD["units"]))

# ── [4] where the box cannot give it ──────────────────────────────────────────────────────────
print("\n[4] where the box cannot give it")
DUMPS = []
def dump_of(rows):
    return lambda: (DUMPS.append(1), list(rows))[1]
reset(_cg2_root=lambda: fake, _udp4_connected=dump_of([(50000, LO, LO, None)]), _cg2_turn_units=lambda r: {101: U})
DUMPS.clear()
a = N._turn_wg_sports_diag([U]); b = N._turn_wg_sports_diag([U])
check("[4] a socket with no cgroup id (a kernel before 5.7): None, and /proc from then on (no second dump)",
      a is None and b is None and len(DUMPS) == 1, (a, b, DUMPS))
reset(_cg2_root=lambda: fake, _udp4_connected=dump_of([(50000, LO, LO, 101)]), _cg2_turn_units=lambda r: {101: U},
      _cg2_holds_us=lambda: False)
DUMPS.clear()
check("[4] this process not in a cgroup2 directory (a cgroup v1 box): None, no dump", N._turn_wg_sports_diag([U]) is None
      and not DUMPS and N._SD["off"], DUMPS)
top = os.stat(fake).st_ino
ROWS4 = [(50000, LO, LO, 101), (50009, LO, LO, top)]
reset(_cg2_root=lambda: fake, _udp4_connected=lambda: (DUMPS.append(1), list(ROWS4))[1], _cg2_turn_units=lambda r: {101: U})
DUMPS.clear()
a = N._turn_wg_sports_diag([U]); b = N._turn_wg_sports_diag([U])
ROWS4[:] = [(50000, LO, LO, 101)]
c = N._turn_wg_sports_diag([U])
check("[4] a loopback socket in the cgroup2 root (owner unknown): None this pass, the dump again the next, its answer once "
      "the socket is gone", a is None and b is None and c == {U: {"50000"}} and len(DUMPS) == 3 and not N._SD["off"],
      (a, b, c, DUMPS))
for code, label in ((2, "ENOENT: no udp_diag / inet_diag"), (93, "EPROTONOSUPPORT: no sock_diag")):
    def nodiag(code=code):
        DUMPS.append(1)
        raise OSError(code, "sock_diag")
    reset(_cg2_root=lambda: fake, _udp4_connected=nodiag)
    DUMPS.clear()
    a = N._turn_wg_sports_diag([U]); b = N._turn_wg_sports_diag([U])
    check("[4] %s: None, and /proc from then on (no second dump)" % label, a is None and b is None and len(DUMPS) == 1,
          (a, b, DUMPS))
reset(_cg2_root=lambda: "", _udp4_connected=dump_of([]))
DUMPS.clear()
check("[4] no cgroup2 hierarchy: None, no dump", N._turn_wg_sports_diag([U]) is None and not DUMPS and N._SD["off"], DUMPS)
def refused():
    DUMPS.append(1)
    raise OSError(105, "No buffer space available")       # a transient refusal (a dump overrun), not a missing module
reset(_cg2_root=lambda: fake, _udp4_connected=refused)
DUMPS.clear()
a = N._turn_wg_sports_diag([U]); b = N._turn_wg_sports_diag([U])
check("[4] the dump refused: None this pass, asked again the next", a is None and b is None and len(DUMPS) == 2, (a, b, DUMPS))
PROC = []
reset(_cg2_root=lambda: fake, _udp4_connected=refused)
N._turn_wg_sports_proc = lambda svcs: (PROC.append(svcs), {U: {"50100"}})[1]
N.TURN_DOCKER = False
tp = [{"service": U}]
N._attach_turn_wg_sports(tp)
check("[4] _attach_turn_wg_sports then reads /proc", PROC == [[U]] and tp[0].get("wg_sports") == ["50100"], (PROC, tp))
reset(_cg2_root=lambda: fake, _udp4_connected=dump_of([(50000, LO, LO, 101)]), _cg2_turn_units=lambda r: {101: U})
PROC.clear(); tp = [{"service": U}]
N._attach_turn_wg_sports(tp)
check("[4] … and only then: a dump that answers is the answer", not PROC and tp[0].get("wg_sports") == ["50000"], (PROC, tp))

# ── [5] the cgroup2 mount ─────────────────────────────────────────────────────────────────────
print("\n[5] the cgroup2 mount")
real_open = open
def mounts(text):
    def o(path, *a, **k):
        if path == "/proc/self/mounts":
            return io.StringIO(text)
        return real_open(path, *a, **k)
    return o
for label, text, want in (
        ("a cgroup2 box", "sysfs /sys sysfs rw 0 0\ncgroup2 /sys/fs/cgroup cgroup2 rw 0 0\n", "/sys/fs/cgroup"),
        ("a hybrid box", "tmpfs /sys/fs/cgroup tmpfs ro 0 0\ncgroup2 /sys/fs/cgroup/unified cgroup2 rw 0 0\n"
                         "cgroup /sys/fs/cgroup/systemd cgroup rw,name=systemd 0 0\n", "/sys/fs/cgroup/unified"),
        ("a cgroup v1 box", "tmpfs /sys/fs/cgroup tmpfs ro 0 0\ncgroup /sys/fs/cgroup/pids cgroup rw,pids 0 0\n", "")):
    reset()
    N.open = mounts(text)
    got = N._cg2_root()
    del N.open
    check("[5] %s: %r" % (label, want), got == want, got)

# ── [6] a Docker node ────────────────────────────────────────────────────────────────────────
print("\n[6] a Docker node")
reset(_udp4_connected=dump_of([]))
DUMPS.clear()
N.TURN_DOCKER = True
tp = [{"service": U}]
N._attach_turn_wg_sports(tp)
check("[6] no dump, nothing attached", not DUMPS and "wg_sports" not in tp[0], (DUMPS, tp))
N.TURN_DOCKER = False

# ── [7] the kernel's answer, parsed ───────────────────────────────────────────────────────────
print("\n[7] the kernel's answer, parsed")
reset()
import struct
def msg(port, src, dst, cg):
    body = struct.pack("=BBBB", 2, 1, 0, 0) + struct.pack(">HH", port, 51820) + src + b"\0" * 12 + dst + b"\0" * 12
    body += b"\0" * 12 + struct.pack("=IIIII", 0, 0, 0, 0, 4242)                     # if, cookie, expires…uid, inode
    if cg is not None:
        body += struct.pack("=HH", 4, 14) + struct.pack("=HHQ", 12, 21, cg)            # a PAD, then INET_DIAG_CGROUP_ID
    return struct.pack("=IHHII", 16 + len(body), 20, 2, 1, 0) + body
def done(err=0):
    return struct.pack("=IHHII", 20, 3, 2, 1, 0) + struct.pack("=i", err)
class FakeNL:
    def __init__(self, parts): self.parts, self.sizes = list(parts), []
    def settimeout(self, t): pass
    def sendto(self, m, a): pass
    def recv(self, n): self.sizes.append(n); return self.parts.pop(0)
    def close(self): pass
def run_parse(parts):
    nl = FakeNL(parts)
    N.socket = type("S", (), {"socket": staticmethod(lambda *a: nl), "AF_INET": 2, "IPPROTO_UDP": 17,
                              "AF_NETLINK": 16, "SOCK_RAW": 3})
    try:
        return N._udp4_connected(), nl
    finally:
        N.socket = socket
got, nl = run_parse([msg(50000, LO, LO, 777) + msg(50001, LO, b"\x7f\x00\x00\x35", None), done()])
check("[7] each socket: its port in network order, its addresses, its cgroup id (none when the kernel gives none)",
      got == [(50000, LO, LO, 777), (50001, LO, b"\x7f\x00\x00\x35", None)], got)
check("[7] parts read 64 KiB at a time (a dump part is at most 32 KiB)", nl.sizes and all(32768 <= n <= 65536 for n in nl.sizes),
      nl.sizes)
err = None
try:
    run_parse([done(-2)])
except OSError as e:
    err = e
check("[7] a dump that ends in -ENOENT (no udp_diag on this kernel) is refused, not \"no sockets\" — with its errno",
      err is not None and err.errno == 2, err)
def nlerr(e):
    return struct.pack("=IHHII", 36, 2, 0, 1, 0) + struct.pack("=i", e) + b"\0" * 16
err = None
try:
    run_parse([nlerr(-2)])
except OSError as e:
    err = e
check("[7] an NLMSG_ERROR (-ENOENT: no inet_diag) is refused with its errno", err is not None and err.errno == 2, err)

import shutil
shutil.rmtree(T, ignore_errors=True)
print("\n%s — %d failed" % ("RED" if FAILS else "GREEN", len(FAILS)))
if PLANT:
    print("(--plant %s expects RED above)" % PLANT)
    sys.exit(0 if FAILS else 1)
sys.exit(1 if FAILS else 0)
