#!/usr/bin/env python3
"""Self-test — a turn proxy's loopback ports: the socket table from ONE sock_diag dump, its owner from the fds as before.

`wg_sports` (turn_wg_sports_proc_selftest.py says what it is for, and holds the owner walk and the /proc/net/udp read) was
read from /proc/net/udp, which the kernel re-walks for every page it prints: 250 ms of CPU a pass at 20,000 streams on a
laptop. One NETLINK_SOCK_DIAG dump gives the same table: 65 ms with the owner walk (1.8.12 item 20's analysis). Which
proxy owns a socket is still read from its fds — never from anything the dump says about the socket.

  [1] The real kernel: this process opens sockets and is named a proxy unit — the answer is the dump's (one dump,
      /proc/net/udp never opened), exactly its connected UDP
      sockets from 127.0.0.1 to 127.0.0.1 (not one to 127.0.0.53, an unconnected one, a TCP pair, one to a remote
      address, nor another process's loopback socket), and the same ports as the /proc/net/udp read of the same sockets.
  [2] Where the dump cannot be had: refused → /proc/net/udp this pass, the dump again on the next; a kernel without the
      module (ENOENT, EPROTONOSUPPORT) → /proc/net/udp for good, no dump again.
  [3] The kernel's answer, parsed from crafted messages: a socket's port (network order), addresses and inode; a dump
      that ends in an error (DONE -ENOENT) or an NLMSG_ERROR is refused with its errno, not read as "no sockets"; a
      short or overlong message is refused (an OSError, so the caller falls back), never a struct.error; parts read
      64 KiB at a time.

Run: python3 tests/turn_wg_sports_diag_selftest.py   (0 = pass)
  --plant <x>  plant one defect and expect RED on its own check (exit 0 when caught).
     anypeer     the peer address is not checked (a socket to 127.0.0.53 counts)
     byteorder   the port is read in host byte order
     anyowner    a loopback socket counts whoever holds it
     offonerr    a refused dump switches the box to /proc/net/udp for good
     enoentkeep  a kernel without udp_diag is asked again every pass
     doneerr     a dump that ends in an error reads as "no sockets"
     errnoerr    a refusal does not carry the kernel's errno
     shortmsg    a message longer than what arrived is parsed (a struct.error escapes)
     nodump      _turn_wg_sports_proc ignores the dump's answer (reads /proc/net/udp every pass)
     nocall      _turn_wg_sports_proc never asks for the dump
"""
import contextlib, importlib.machinery, importlib.util, os, socket, struct, subprocess, sys, tempfile, threading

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
    "anyowner": ("""                if str(ino) in owner:
                    out.setdefault(owner[str(ino)], set()).add(str(port))""",
                 """                if True:
                    out.setdefault(next(iter(owner.values())), set()).add(str(port))"""),
    "offonerr": ("""        if e.errno in (2, 93):
            _SD_OFF[0] = True""", """        if True:
            _SD_OFF[0] = True"""),
    "enoentkeep": ("""        if e.errno in (2, 93):
            _SD_OFF[0] = True""", """        if e.errno == 93:
            _SD_OFF[0] = True"""),
    "doneerr": ("""                    if err < 0:
                        raise OSError(-err, "sock_diag refused")""", """                    if typ == 2 and err < 0:
                        raise OSError(-err, "sock_diag refused")"""),
    "errnoerr": ("""raise OSError(-err, "sock_diag refused")""", """raise OSError("sock_diag refused")"""),
    "nodump": ("""        if rows is not None:""", """        if False:"""),
    "nocall": ("""        rows = _udp4_loopback()""", """        rows = None"""),
    "shortmsg": ("""                if ln < 16 or off + ln > len(data):
                    raise OSError("sock_diag: a short message")""", """                if ln < 16:
                    raise OSError("sock_diag: a short message")"""),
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
REAL = {k: getattr(N, k) for k in ("_udp4_connected", "_service_of_pid")}
U, OTHER = "vk-turn-proxy-WINGS-N-56004", "vk-turn-proxy-samosvalishe-56007"


def reset(**over):
    for k, v in REAL.items():
        setattr(N, k, v)
    for k, v in over.items():
        setattr(N, k, v)
    N._SD_OFF[0] = False


# ── [1] the real kernel ──────────────────────────────────────────────────────────────────────
print("[1] the real kernel")
probe = None
with contextlib.suppress(OSError):
    probe = REAL["_udp4_connected"]()
if probe is None:
    print("  SKIP this kernel gives no sock_diag dump of UDP sockets — [2] [3] still run")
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
    with contextlib.suppress(OSError):
        remote = str(sock(socket.SOCK_DGRAM, ("0.0.0.0", 0), ("203.0.113.9", 443)))
    child = subprocess.Popen([sys.executable, "-c", "import socket,sys,time\ns=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)\n"
                              "s.bind(('127.0.0.1',0));s.connect(('127.0.0.1',51820))\nprint(s.getsockname()[1],flush=True)\n"
                              "time.sleep(60)"], stdout=subprocess.PIPE, text=True)
    try:
        theirs = child.stdout.readline().strip()
        me = str(os.getpid())
        CALLS, OPENS, real_open = [], [], open
        def counted():
            CALLS.append(1)
            return REAL["_udp4_connected"]()
        def watched(path, *a, **k):
            if path == "/proc/net/udp":
                OPENS.append(path)
            return real_open(path, *a, **k)
        reset(_service_of_pid=lambda pid: U if pid == me else "", _udp4_connected=counted)
        N.open = watched
        try:
            got = N._turn_wg_sports_proc([U, OTHER])
        finally:
            del N.open
        check("[1] the answer is the dump's: one dump, /proc/net/udp never opened", CALLS == [1] and not OPENS, (CALLS, OPENS))
        N._SD_OFF[0] = True
        old = N._turn_wg_sports_proc([U, OTHER])
        N._SD_OFF[0] = False
        mine = got.get(U, set())
        check("[1] the unit's connected UDP sockets 127.0.0.1 → 127.0.0.1, as strings", good <= mine, (got, good))
        check("[1] not one to 127.0.0.53, an unconnected one, a TCP pair, one to a remote address",
              not ({dns, unc, tcp, remote} & mine), got)
        check("[1] another process's loopback socket is not the unit's", theirs and theirs not in mine, (theirs, got))
        check("[1] the same ports as the /proc/net/udp read of the same sockets", got == old, (got, old))
    finally:
        child.kill(); child.wait()
        for s in keep:
            s.close()

# ── [2] where the dump cannot be had ──────────────────────────────────────────────────────────
print("\n[2] where the dump cannot be had")
DUMPS = []
for code, label, good_for in ((105, "refused (ENOBUFS)", False), (2, "no inet_diag / udp_diag (ENOENT)", True),
                              (93, "no sock_diag (EPROTONOSUPPORT)", True)):
    def refused(code=code):
        DUMPS.append(1)
        raise OSError(code, "sock_diag")
    reset(_udp4_connected=refused)
    DUMPS.clear()
    a = N._udp4_loopback(); b = N._udp4_loopback()
    if good_for:
        check("[2] %s: /proc/net/udp, and for good (no second dump)" % label, a is None and b is None and len(DUMPS) == 1,
              (a, b, DUMPS))
    else:
        check("[2] %s: /proc/net/udp this pass, the dump again on the next" % label, a is None and b is None and len(DUMPS) == 2,
              (a, b, DUMPS))

# ── [3] the kernel's answer, parsed ───────────────────────────────────────────────────────────
print("\n[3] the kernel's answer, parsed")
reset()
LO, DNS = b"\x7f\x00\x00\x01", b"\x7f\x00\x00\x35"


def msg(port, src, dst, ino):
    body = struct.pack("=BBBB", 2, 1, 0, 0) + struct.pack(">HH", port, 51820) + src + b"\0" * 12 + dst + b"\0" * 12
    body += b"\0" * 12 + struct.pack("=IIIII", 0, 0, 0, 0, ino)                       # if, cookie; expires … uid, inode
    body += struct.pack("=HHQ", 12, 21, 4242)                                         # an attribute (a cgroup id): unread
    return struct.pack("=IHHII", 16 + len(body), 20, 2, 1, 0) + body


def done(err=0):
    return struct.pack("=IHHII", 20, 3, 2, 1, 0) + struct.pack("=i", err)


def nlerr(err):
    return struct.pack("=IHHII", 36, 2, 0, 1, 0) + struct.pack("=i", err) + b"\0" * 16


class FakeNL:
    def __init__(self, parts): self.parts, self.sizes = list(parts), []
    def settimeout(self, t): pass
    def sendto(self, m, a): pass
    def recv(self, n): self.sizes.append(n); return self.parts.pop(0)
    def close(self): pass


def run_parse(parts):
    nl = FakeNL(parts)
    N.socket = type("S", (), {"socket": staticmethod(lambda *a: nl), "AF_INET": 2, "IPPROTO_UDP": 17, "AF_NETLINK": 16,
                              "SOCK_RAW": 3})
    try:
        return N._udp4_connected(), nl
    finally:
        N.socket = socket


got, nl = run_parse([msg(50000, LO, LO, 7001) + msg(50001, LO, DNS, 7002), done()])
check("[3] each socket: its port in network order, its addresses, its inode", got == [(50000, LO, LO, 7001), (50001, LO, DNS, 7002)],
      got)
check("[3] parts read 64 KiB at a time (a dump part is at most 32 KiB)", nl.sizes and all(32768 <= n <= 65536 for n in nl.sizes),
      nl.sizes)
for label, parts in (("a dump that ends in -ENOENT (no udp_diag)", [msg(50000, LO, LO, 7001) + done(-2)]),
                     ("an NLMSG_ERROR -ENOENT (no inet_diag)", [nlerr(-2)])):
    err = None
    try:
        run_parse(parts)
    except OSError as e:
        err = e
    check("[3] %s: refused with its errno, not \"no sockets\"" % label, err is not None and err.errno == 2, err)
for label, part in (("a message longer than what arrived", msg(50000, LO, LO, 7001)[:60]),
                    ("an NLMSG_ERROR cut after its header", struct.pack("=IHHII", 36, 2, 0, 1, 0))):
    err = None
    try:
        run_parse([part])
    except Exception as e:
        err = e
    check("[3] %s: refused (an OSError, so the caller falls back)" % label, isinstance(err, OSError), repr(err))

import shutil
shutil.rmtree(T, ignore_errors=True)
print("\n%s — %d failed" % ("RED" if FAILS else "GREEN", len(FAILS)))
if PLANT:
    print("(--plant %s expects RED above)" % PLANT)
    sys.exit(0 if FAILS else 1)
sys.exit(1 if FAILS else 0)
