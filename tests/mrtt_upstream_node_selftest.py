#!/usr/bin/env python3
"""Self-test — MRTT from upstream, the node's half (1.8.12 item 33, docs/MRTT-UPSTREAM-UPDATES-PLAN.md D5, D6).

swg-noded is loaded as a module with its csqtt roots in a temp dir. For D6's docker shape a server is a supervised CHILD
PROCESS — a "binary" is a shell script that really runs and really dies; its tunnel is `lo`, the one interface the
stable verify can see here. The systemd shape is a fake systemctl that answers what a crash-looping unit would.

  [1] D5 direct    MRTT has no release of ours: when the panel's mirror does not serve it, the node takes upstream's
                   archive — its .sha256 checked, the ONE member for its arch taken out (755, beside the slot, renamed in),
                   the archive deleted, said in the log; GitHub silent → the SWG_TURN_MIRROR prefix; a checksum mismatch,
                   no .sha256, no member for this arch, a version that is not one → refused, the slot untouched; the
                   archive's curl gives a slow line the time it needs and goes on where it was cut (1.8.14 card 17; nothing waits on it — [1b]);
                   _csqtt_fetch_bin goes there for the mrtt line only (2.5 keeps our release)
  [1b] 9b          (1.8.13 item 9b) the download runs in the BACKGROUND, never in the pass: the first call returns at once
                   with the fixed words and starts one thread; a call meanwhile — this version or another — starts none;
                   every curl runs on that thread; a server that waits for it sets no _CSQTT_FETCH_LATER wait, the slot
                   is untouched until the next call moves it in (bytes, 755, nothing beside it); a failed download is said
                   once, then the next call starts anew; a thread that dies of an exception, or one that could not start,
                   is a failure, never a take of a .bg left before; _csqtt_fetch_bin passes the words through; the server page knows the same words
  [1c] removed     (1.8.14, docs/MRTT-GONE-RELEASE-1814-PLAN.md) the author deleted the named version: an EMPTY slot takes his
                   newest, stamped as what it is; a slot with a program keeps it (an update, a rollback, a hold), also when it
                   was filled while the newest came; an HTTP error that is not 404, no answer, and no newer one take nothing;
                   the words are fixed ones the panel's screens know, without «GitHub was unreachable» or SWG_TURN_MIRROR
  [2] D6 docker    an update whose build does not stay up is undone: the old program back in the slot (its bytes), its
                   version stamped, the server running again, no .prev left, the reason returned and memoed (for a build
                   that exits at once, the server's own last words); the snapshot
                   reports ver_failed; the reconcile does not try that version again (no fetch, no restart), and another
                   named version clears the memo and is installed; with no server running before the swap nothing is
                   judged (as before: the new build stays); a fetch that fails leaves the slot as it was; a good build on
                   2.5 stays, its .prev removed; a line switch into a version this node undid fetches nothing and ends as
                   line_failed (memo True); a process's age is read from /proc (a server just started is under 5 s)
  [3] D6 systemd   the same on systemd: a unit whose process keeps changing after the restart is judged failed, the old
                   program goes back and every server of the line restarts on it; a unit that stays up keeps the new build;
                   a unit that was not running before is not judged, nor one crash-looping for its own reason (its process
                   younger than 5 s): the healthy server after it judges, and a good build stays

Run: python3 tests/mrtt_upstream_node_selftest.py   (0 = pass)
     --plant NAME    the defect it names, planted → RED  (names: see PLANTS)
"""
import contextlib, hashlib, importlib.machinery, importlib.util, io, json, os, shutil, subprocess, sys, tarfile, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NODED = os.environ.get("SWG_NODED") or os.path.join(ROOT, "swg-noded")
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else ""
PLANTS = {
    "ours":      ('_mrtt_walk(ver, arch, tmp, first) if line == "mrtt"', '_mrtt_walk(ver, arch, tmp, first) if False'),
    "unchecked": ("            if os.path.getsize(part) > MRTT_ARCHIVE_MAX or not _turn_sha_ok(part, want[0].lower()):",
                  "            if os.path.getsize(part) > MRTT_ARCHIVE_MAX:"),
    "nomirror":  ('    err, pres = "", [""] + [p.rstrip("/") + "/" for p in (os.environ.get("SWG_TURN_MIRROR") or "").split()]',
                  '    err, pres = "", [""]'),
    "inplace":   ('    arc, tmp = dest + ".arc.dl", dest + ".dl"   # beside it', '    arc, tmp = dest + ".arc.dl", dest   # beside it'),
    "norevert":  ("    why = _csqtt_verify_stable(judge)\n    if not why:", "    why = \"\"\n    if not why:"),
    "nolink":    ("        os.link(binshared, prevp); kept = True", "        kept = True"),
    "anyjudge":  ('    judge = next((i for i in ifs if not (insts.get(i) or {}).get("stopped") and _csqtt_up_s(_csqtt_main_pid(i)) >= 5), "")',
                  '    judge = next((i for i in ifs if not (insts.get(i) or {}).get("stopped")), "")'),
    "noslow":    ('"--speed-limit", "1000", "--speed-time", "60",', ''),
    "highfloor": ('"--speed-limit", "1000",', '"--speed-limit", "80000",'),
    "noresume":  ('*more, "-C", "-", url, "-o", tmp]', '*more, url, "-o", tmp]'),
    "young":     ("and _csqtt_up_s(_csqtt_main_pid(i)) >= 5), \"\")", "and _csqtt_main_pid(i)), \"\")"),
    "agefield":  ('        return up - int(st.rsplit(")", 1)[1].split()[19]) / os.sysconf("SC_CLK_TCK")',
                  '        return up - int(st.rsplit(")", 1)[1].split()[20]) / os.sysconf("SC_CLK_TCK")'),
    "switchmemo": ("    if _rf and _rf.get(\"ver\") == ver:             # undone on this node (D6): never into the slot", "    if False:             # undone on this node (D6): never into the slot"),
    "nostamp":   ("    os.replace(prevp, binshared)\n    _csqtt_write_ver(old, line)\n", "    os.replace(prevp, binshared)\n"),
    "norestart": ("    os.replace(prevp, binshared)\n    _csqtt_write_ver(old, line)\n    _csqtt_restart_line(binshared, ifs, insts, line)\n",
                  "    os.replace(prevp, binshared)\n    _csqtt_write_ver(old, line)\n"),
    "nomemo":    ('    _CSQTT_RUN_FAILED[line] = {"ver": ver, "why": why[:200]}\n', ""),
    "retry":     ("                if (not _switched and _run_ver and _run_ver != _csqtt_installed_ver(_cur) and not _rf\n",
                  "                if (not _switched and _run_ver and _run_ver != _csqtt_installed_ver(_cur)\n"),
    "sticky":    ("                    _CSQTT_RUN_FAILED.pop(_cur, None); _rf = None   # another version named", "                    pass   # another version named"),
    "noreport":  ('                    **({"ver_failed": dict(_vf)} if _vf else {}),\n', ""),
    "nowords":   ("    why = err or why                              # docker:", "    pass                              # docker:"),
    "keepprev":  ("    if not why:\n        with contextlib.suppress(OSError): os.remove(prevp)\n", "    if not why:\n"),
    # 1.8.14 mrtt-gone-release
    "goneany":   ('        if not pre and r.returncode == 22 and (r.stdout or "").split()[-1:] == ["404"]:', '        if not pre and r.returncode == 22:'),
    "nonewest":  ("    if why == MRTT_GONE and first:", "    if False:"),
    "overrun":   ("    if why == MRTT_GONE and first:", "    if why == MRTT_GONE:"),
    "gonestamp": ("        _csqtt_write_ver(why or ver, line)\n", "        _csqtt_write_ver(ver, line)\n"),
    "gonefilled": ('        if job["got"] and not first:', '        if False:'),
    "goneolder": ("        if new and num(new) > num(ver):", "        if new:"),
    "gonewords": ("    if okd is None or why == MRTT_GONE: ", "    if okd is None: "),
    "goneslot":  ("    first = not os.path.exists(binshared)\n", "    first = True\n"),
    "olderr":    ("            _csqtt_drop_old_error(iface, inst, {_line, _cur}, res[\"errors\"])\n", ""),
    "olderrmemo": (" and not (lines & set(_CSQTT_RUN_FAILED))\n", "\n"),
    "olderrwait": ("            and not any(k[0] in lines and not str(k[1]).startswith(\"mdtt-\") and time.monotonic() < t\n                        and _dl_why(_csqtt_bin_shared(k[0]), k) in (\"\", MRTT_GONE)\n                        for k, t in _CSQTT_FETCH_LATER.items())\n", ""),
    "olderrdl":  ("                        and _dl_why(_csqtt_bin_shared(k[0]), k) in (\"\", MRTT_GONE)\n", ""),
    "olderrgone": ("_dl_why(_csqtt_bin_shared(k[0]), k) in (\"\", MRTT_GONE)", "not _dl_why(_csqtt_bin_shared(k[0]), k)"),
    "olderryoung": ("            and _csqtt_up_s(_csqtt_main_pid(iface)) >= 5):\n", "            and _csqtt_main_pid(iface)):\n"),
    "whyown":    ("    return why if why == MRTT_GONE else DlWait(why or", "    return DlWait(why or"),
    # 1.8.13 item 9b
    "inpass":    ('        job["thread"].start()\n    except Exception as e:', '        job["thread"].start(); job["thread"].join()\n    except Exception as e:'),
    "twice":     ("    if t is not None and t.is_alive():\n        return (None, busy)", "    if False:\n        return (None, busy)"),
    "busywait":  ("    if _err and not _dl_busy(_err):\n        _CSQTT_FETCH_LATER[_fk]", "    if _err:\n        _CSQTT_FETCH_LATER[_fk]"),
    "sayagain":  ('        job.update(key=None, thread=None)     # taken or said, once', '        pass       # taken or said, once'),
    "deadtake":  ('        ok, why = False, "the download did not finish"', '        ok, why = True, "the download did not finish"'),
    "startraise": ("    except Exception as e:                    # no thread to be had", "    except ZeroDivisionError as e:                    # no thread to be had"),
    "startkeep": ('        job.update(key=None, thread=None)\n        return no("could not start the download: "', '        return no("could not start the download: "'),
    "noexcept":  ('        except Exception as e:\n            why = "the download stopped: " + str(e)[:120]\n', ""),
    "wrapped":   ("    if okd is None or why == MRTT_GONE: ", "    if why == MRTT_GONE: "),
}
FAILS = []
def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)

src = open(NODED, encoding="utf-8").read()
if PLANT:
    a, b = PLANTS[PLANT]
    assert src.count(a) == 1, "plant anchor not unique/absent — this run would measure nothing: " + PLANT
    src = src.replace(a, b)
TMP = tempfile.mkdtemp(prefix="mrtt-upstream-node-")
p = os.path.join(TMP, "swg-noded"); open(p, "w", encoding="utf-8").write(src)
os.environ["SWG_NO_REEXEC"] = "1"
ld = importlib.machinery.SourceFileLoader("swgnoded_mrtt_upstream", p)
N = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld))
try:
    ld.exec_module(N)
except SystemExit:
    pass
sys.excepthook = sys.__excepthook__              # noded's own hook sends a traceback to its log, where nobody reads it

LOG = []
N.log = lambda lvl, msg, *a: LOG.append(msg % a if a else msg)
N._turn_arch = lambda: "amd64"
N._turn_arch_ok = lambda: True
N.CSQTT_ROOT = os.path.join(TMP, "csqtt"); N.CSQTT_BIN_DIR = N.CSQTT_ROOT + "/.bin"
N.CSQTT_RECORD = os.path.join(TMP, "csqtt.json")

# ── upstream, faked: curl answers from these archives; a host listed in DOWN does not answer ─────────────────────────
REL, DOWN, CURLS, ARGS = {}, set(), [], []
LATEST, HTTP = [""], {}                          # upstream's Latest tag ("" = no answer) · version → the HTTP error its files give (404)
def release(x, members=None, sha=None):
    if members is None:
        members = {"mrtt-server-v%s/mrtt-server-linux-%s" % (x, a): ("#!/bin/sh\n# MRTT %s %s\n" % (x, a)).encode() for a in ("amd64", "arm64", "armv7")}
        members["mrtt-server-v%s/deploy.sh" % x] = b"#!/bin/sh\n"
    bio = io.BytesIO()
    with tarfile.open(fileobj=bio, mode="w:gz") as tf:
        for n, body in members.items():
            ti = tarfile.TarInfo(n); ti.size, ti.mode = len(body), 0o755
            tf.addfile(ti, io.BytesIO(body))
    raw = bio.getvalue()
    REL[x] = {"tgz": raw, "sha": sha if sha is not None else hashlib.sha256(raw).hexdigest() + "  mrtt_server-v%s.tar.gz\n" % x}
    return members
class R:
    def __init__(s, rc, out="", err=""): s.returncode, s.stdout, s.stderr = rc, out, err
def fake_run(args, **kw):
    if not args or args[0] != "curl":
        return R(1)
    url = next(a for a in args if "://" in a)
    CURLS.append(url); ARGS.append(list(args))
    if any(url.startswith(h) for h in DOWN):
        return R(7, "", "curl: (7) Failed to connect")
    if url.endswith("/releases/latest"):
        return R(0, "https://github.com/ttrroyy/MRTT/releases/tag/" + LATEST[0]) if LATEST[0] else R(6, "", "curl: (6) no host")
    x = url.split("/download/v", 1)[1].split("/", 1)[0] if "/download/v" in url else ""
    rel = REL.get(x)
    if not rel or x in HTTP:
        return R(22, "\n" + HTTP.get(x, "404"), "curl: (22) " + HTTP.get(x, "404"))   # as curl -f -w "\n%{http_code}" says it
    if url.endswith(".sha256"):
        return R(0, rel["sha"] + "\n200")
    open(args[args.index("-o") + 1], "wb").write(rel["tgz"])
    return R(0)
N.run = fake_run
N.DL_PAUSE_S = 0                                 # between the tries of one address

def mget(ver, slot, first=False):
    """MRTT `ver` → slot as _csqtt_fetch_bin asks for it, past the mirror: (True, version or "") | (None, busy) | (False, why)."""
    return N._dl_get(slot, ("mrtt", ver), lambda tmp: N._mrtt_walk(ver, "amd64", tmp, first), N.MRTT_DL_BUSY, first)
def ended(slot):
    t = (N._DL_JOBS.get(slot) or {}).get("thread")
    if t: t.join(10)

GOOD = "#!/bin/sh\ntrap '' HUP\nexec sleep 300\n"
DIES = "#!/bin/sh\nsleep 2\nexit 2\n"            # as a build that exits on a flag it does not know, a beat after starting

try:
    print("[1] D5 upstream's archive, direct")
    m = release("2.3")
    dest = os.path.join(TMP, "slot", "csqtt-server")
    ok, why = N._mrtt_release_dl("mrtt-2.3", "amd64", dest)
    check("fetched: this arch's member, byte for byte, executable", ok and os.path.isfile(dest) and open(dest, "rb").read() == m["mrtt-server-v2.3/mrtt-server-linux-amd64"]
          and os.stat(dest).st_mode & 0o777 == 0o755, (ok, why))
    check("…nothing left beside it (archive, temp file)", sorted(os.listdir(os.path.dirname(dest))) == ["csqtt-server"], os.listdir(os.path.dirname(dest)))
    check("…its .sha256 and the archive were asked of upstream's release v2.3",
          CURLS[-2:] == ["https://github.com/ttrroyy/MRTT/releases/download/v2.3/mrtt_server-v2.3.tar.gz.sha256",
                         "https://github.com/ttrroyy/MRTT/releases/download/v2.3/mrtt_server-v2.3.tar.gz"], CURLS[-2:])
    check("…and said: it came from GitHub direct", any("came from GitHub direct" in l for l in LOG), LOG)
    a = ARGS[-1]
    check("…the archive's curl leaves a 20 KB/s line the time it needs (v2.1's 46,974,854 bytes), stops on a dead one, and goes on where it was cut",
          int(a[a.index("--max-time") + 1]) * 20000 >= 46974854 and "--speed-limit" in a and int(a[a.index("--speed-limit") + 1]) <= 10000
          and "--speed-time" in a and "-C" in a and a[a.index("-C") + 1] == "-", a)
    os.environ["SWG_TURN_MIRROR"] = "https://ghproxy.test/"
    DOWN.add("https://github.com/"); CURLS.clear(); os.remove(dest)
    ok, why = N._mrtt_release_dl("mrtt-2.3", "amd64", dest)
    check("GitHub silent → the operator's mirror prefix, checksum through it", ok and CURLS[-1].startswith("https://ghproxy.test/https://github.com/"), (ok, why, CURLS))
    DOWN.clear(); os.environ.pop("SWG_TURN_MIRROR")
    if not os.path.exists(dest):                 # the mirror leg failed: the next checks still need a slot to compare
        N._mrtt_release_dl("mrtt-2.3", "amd64", dest)
    old = open(dest, "rb").read()
    release("2.4", sha="ab" * 32 + "  mrtt_server-v2.4.tar.gz\n")
    ok, why = N._mrtt_release_dl("mrtt-2.4", "amd64", dest)
    check("a checksum mismatch → refused, the slot untouched", not ok and "checksum mismatch" in why and open(dest, "rb").read() == old, why)
    ok, why = N._mrtt_release_dl("mrtt-2.5", "amd64", dest)
    check("no .sha256 (no release) → refused, said: removed", not ok and why == N.MRTT_GONE and open(dest, "rb").read() == old, why)
    release("2.6", members={"mrtt-server-v2.6/mrtt-server-linux-arm64": b"arm"})
    ok, why = N._mrtt_release_dl("mrtt-2.6", "amd64", dest)
    check("no member for this arch → refused, said", not ok and "no server for amd64" in why and open(dest, "rb").read() == old, why)
    CURLS.clear()
    ok, why = N._mrtt_release_dl("2.5.3", "amd64", dest)
    check("a version that is not an MRTT one → refused, nothing asked", not ok and not CURLS, why)
    check("no temp file left by any of them", sorted(os.listdir(os.path.dirname(dest))) == ["csqtt-server"], os.listdir(os.path.dirname(dest)))
    SRC = []
    N._csqtt_panel_fetch = lambda *a, **k: False
    real_mrtt, real_swg = N._mrtt_walk, N._swg_release_get
    N._mrtt_walk = lambda *a, **k: SRC.append("upstream") or (False, "")
    N._swg_release_get = lambda *a: SRC.append("ours") or (False, "")
    N._csqtt_fetch_bin({"ver": "mrtt-2.3"}, dest, "mrtt"); ended(dest); N._csqtt_fetch_bin({"ver": "2.5.3"}, dest + "25", "2.5"); ended(dest + "25")
    N._mrtt_walk, N._swg_release_get = real_mrtt, real_swg; N._DL_JOBS.clear()
    check("_csqtt_fetch_bin after the mirror: upstream for the mrtt line, our release for 2.5", SRC == ["upstream", "ours"], SRC)

    print("\n[1b] 9b the download in the background, never in the pass")
    import threading
    m7 = release("2.7")
    dest = os.path.join(TMP, "slot2", "csqtt-server"); os.makedirs(os.path.dirname(dest), exist_ok=True)
    GATE, ONMAIN = threading.Event(), []
    def gated_run(args, **kw):
        ONMAIN.append(threading.current_thread() is threading.main_thread())
        GATE.wait(10)
        return fake_run(args, **kw)
    N.run = gated_run
    t0 = time.monotonic(); ok, why = mget("mrtt-2.7", dest); dt = time.monotonic() - t0
    check("the first call returns at once with the fixed words (None: downloading)", ok is None and why == N.MRTT_DL_BUSY and dt < 2, (ok, why, dt))
    job = N._DL_JOBS[dest]["thread"]
    ok2, _ = mget("mrtt-2.7", dest)
    ok3, _ = mget("mrtt-2.8", dest)
    check("…a call meanwhile, for this version or another, starts no second download",
          ok2 is None and ok3 is None and N._DL_JOBS[dest]["thread"] is job and N._DL_JOBS[dest]["key"] == ("mrtt", "mrtt-2.7"), N._DL_JOBS)
    GATE.set(); job.join(10)
    check("every curl ran on the download's own thread, none in the pass", ONMAIN and not any(ONMAIN), ONMAIN)
    check("…and the slot is untouched until a call takes it", not os.path.exists(dest), os.listdir(os.path.dirname(dest)))
    N.run = fake_run
    ok, why = mget("mrtt-2.7", dest)
    check("the next call moves it into the slot: this arch's member, byte for byte, executable",
          ok is True and open(dest, "rb").read() == m7["mrtt-server-v2.7/mrtt-server-linux-amd64"] and os.stat(dest).st_mode & 0o777 == 0o755, (ok, why))
    check("…nothing left beside it", sorted(os.listdir(os.path.dirname(dest))) == ["csqtt-server"], os.listdir(os.path.dirname(dest)))
    old = open(dest, "rb").read()
    release("2.9", sha="ab" * 32 + "  mrtt_server-v2.9.tar.gz\n")
    mget("mrtt-2.9", dest); ended(dest)
    ok, why = mget("mrtt-2.9", dest)
    check("a download that failed: said once, with its reason, the slot untouched", ok is False and "checksum mismatch" in why and open(dest, "rb").read() == old, (ok, why))
    ok, why = mget("mrtt-2.9", dest)
    check("…and the next call starts a new one", ok is None and N._DL_JOBS[dest]["key"] == ("mrtt", "mrtt-2.9") and N._DL_JOBS[dest]["thread"] is not None, N._DL_JOBS)
    ended(dest); mget("mrtt-2.9", dest)   # said, cleared
    open(dest + ".bg", "w").write("stale")       # left by an earlier download of this noded's life
    real_dl = N._mrtt_release_dl
    N._mrtt_release_dl = lambda *a: 1 / 0
    mget("mrtt-2.7", dest); ended(dest)
    ok, why = mget("mrtt-2.7", dest)
    N._mrtt_release_dl = real_dl
    check("a download that dies of an exception is a failure that says so, never a take of a .bg left before",
          ok is False and "stopped" in why and open(dest, "rb").read() == old, (ok, why))
    class NoThread:                               # the process can get no thread (review F1)
        def __init__(self, *a, **k): pass
        def start(self): raise RuntimeError("can't start new thread")
        def is_alive(self): return False
    real_thread = N.threading.Thread
    N.threading.Thread = NoThread
    ok, why = mget("mrtt-2.7", dest)
    N.threading.Thread = real_thread
    ok2, why2 = mget("mrtt-2.7", dest); ended(dest)
    check("a download that could not start: said, and never a take of a .bg left before (the next call starts one)",
          ok is False and "could not start" in why and ok2 is None and open(dest, "rb").read() == old, (ok, why, ok2))
    mget("mrtt-2.7", dest)   # the started one's result: taken or said, cleared
    with contextlib.suppress(OSError): os.remove(dest + ".bg")
    e = N._csqtt_fetch_bin({"ver": "mrtt-2.7"}, dest, "mrtt"); ended(dest); N._DL_JOBS.clear()
    with contextlib.suppress(OSError): os.remove(dest + ".bg")
    check("_csqtt_fetch_bin says the download's own words, not «couldn't fetch … set SWG_TURN_MIRROR»", e == N.MRTT_DL_BUSY, e)
    TJS = open(os.path.join(ROOT, "js", "turn.js"), encoding="utf-8").read()
    check("the server page knows the same words, letter for letter (js/turn.js MRTT_DL_BUSY)",
          ('export const MRTT_DL_BUSY = "' + N.MRTT_DL_BUSY + '";') in TJS)

    print("\n[1c] the author removed the named version")
    REL.clear(); m6 = release("2.6"); LATEST[0] = "v2.6"
    def get(ver, slot, fill=None):
        """_csqtt_fetch_bin as two passes make it: the first starts the download, the second takes what it brought."""
        N._DL_JOBS.clear()
        CURLS.clear(); e1 = N._csqtt_fetch_bin({"ver": ver}, slot, "mrtt")
        ended(slot)
        if fill: open(slot, "wb").write(fill)
        return e1, N._csqtt_fetch_bin({"ver": ver}, slot, "mrtt")
    slot = N._csqtt_bin_shared("mrtt"); os.makedirs(os.path.dirname(slot), exist_ok=True)
    with contextlib.suppress(OSError): os.remove(slot)
    e = get("mrtt-2.1", slot)
    check("an empty slot: his newest is taken, in the background, byte for byte", e == (N.MRTT_DL_BUSY, "") and os.path.isfile(slot)
          and open(slot, "rb").read() == m6["mrtt-server-v2.6/mrtt-server-linux-amd64"], e)
    check("…stamped as what it is, not as what was asked", N._csqtt_installed_ver("mrtt") == "mrtt-2.6", N._csqtt_installed_ver("mrtt"))
    check("…and the log says why", any("mrtt-2.1 was removed by its author" in l for l in LOG), LOG[-3:])
    release("2.9"); LATEST[0] = "v2.9"; had = open(slot, "rb").read()
    e = get("mrtt-2.2", slot)
    check("a slot with a program keeps it: a removed version (an update, a rollback, a hold) is refused, the newest not even asked for",
          e[1] == N.MRTT_GONE and open(slot, "rb").read() == had and N._csqtt_installed_ver("mrtt") == "mrtt-2.6"
          and not any(u.endswith("/releases/latest") for u in CURLS), (e, CURLS))
    os.remove(slot)
    e = get("mrtt-2.2", slot, fill=b"filled meanwhile")
    check("…also one filled while the newest came down: not replaced, nothing left beside it",
          e[1] == N.MRTT_GONE and open(slot, "rb").read() == b"filled meanwhile" and not os.path.exists(slot + ".bg"), (e, os.listdir(os.path.dirname(slot))))
    os.remove(slot); LATEST[0] = "v2.6"
    e = get("mrtt-2.8", slot)
    check("his newest is OLDER than the removed one: not taken", e[1] == N.MRTT_GONE and not os.path.exists(slot), e)
    LATEST[0] = ""
    e = get("mrtt-2.1", slot)
    check("the newest not known: nothing taken, the fixed words", e[1] == N.MRTT_GONE and not os.path.exists(slot), e)
    LATEST[0] = "v2.6"; release("2.1"); HTTP["2.1"] = "503"
    e = get("mrtt-2.1", slot)
    check("HTTP 503 is not a removal: nothing taken, and not said as one", e[1] and e[1] != N.MRTT_GONE and not os.path.exists(slot)
          and not any(u.endswith("/releases/latest") for u in CURLS), (e, CURLS))
    HTTP.clear(); REL.pop("2.1"); DOWN.add("https://github.com/")
    e = get("mrtt-2.1", slot)
    check("GitHub silent: today's words, not «removed»", "GitHub was unreachable" in e[1] and not os.path.exists(slot), e)
    DOWN.clear()
    check("the fixed words blame neither the network nor SWG_TURN_MIRROR, and js/turn.js and js/lang/ru.js hold them letter for letter",
          "unreachable" not in N.MRTT_GONE and "SWG_TURN_MIRROR" not in N.MRTT_GONE and ('export const MRTT_GONE = "' + N.MRTT_GONE + '";') in TJS
          and ('  "' + N.MRTT_GONE + '": "') in open(os.path.join(ROOT, "js", "lang", "ru.js"), encoding="utf-8").read())
    N._DL_JOBS.clear()
    # two new servers on one version: they share the wait, so they share its reason (review F1)
    two = lambda: [N._csqtt_install({"iface": i, "line": "mrtt", "fork": "mrtt", "ver": "mrtt-2.8"}) for i in ("csqtt1", "csqtt2")]
    N._CSQTT_FETCH_LATER.clear(); GATE.clear(); N.run = gated_run
    e = two()
    check("two new servers, one download: both say it is downloading, neither that it failed, and neither waits 5 minutes for it",
          e == [N.MRTT_DL_BUSY] * 2 and not N._CSQTT_FETCH_LATER, (e, N._CSQTT_FETCH_LATER))
    N.NODE_ERRORS.update(csqtt1=e[0], csqtt2=e[1])   # as the main loop keeps them
    GATE.set(); ended(slot); N.run = fake_run
    e = two()
    check("…it ends, the version removed and nothing newer to take: both say so, as an error of their own", e == [N.MRTT_GONE] * 2 and not any(isinstance(x, N.DlWait) for x in e), e)
    N.NODE_ERRORS.clear(); N._CSQTT_FETCH_LATER.clear(); N._DL_JOBS.clear()

    print("\n[2] D6 a build that does not stay up — docker")
    N.NODE_KIND = "docker"
    N._csqtt_clear_stale_tun = lambda iface: None
    N._csqtt_argv = lambda inst, binp: [binp, N._csqtt_dir(inst["iface"])]
    N._csqtt_adopted_users = lambda *a, **k: {}
    N._csqtt_env_drifted = lambda *a, **k: False
    N.bind_heal_due = lambda *a, **k: False
    def guard(cmd, *a, **k):
        if "link" in str(cmd) and "del" in str(cmd):
            raise AssertionError("the test reached a link delete: " + str(cmd))
        return R(0)
    N.host_sh = guard
    BUILD, FETCHES = {}, []
    def fake_fetch(inst, dest, line="2.1"):
        v = inst.get("ver") or ""
        FETCHES.append(v)
        if BUILD.get(v) is None:
            return "the mirror had no " + v
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        open(dest + ".pdl", "w").write(BUILD[v]); os.chmod(dest + ".pdl", 0o755); os.replace(dest + ".pdl", dest)   # as every fetch: a new inode
        N._csqtt_write_ver(v, line)
        return ""
    N._csqtt_fetch_bin = fake_fetch
    BUILD.update({"mrtt-2.1": GOOD, "mrtt-2.2": DIES, "mrtt-2.3": GOOD + "# 2.3\n", "mrtt-2.4": DIES,
                  "mrtt-2.5": "#!/bin/sh\necho 'flag provided but not defined: -no-such-flag' >&2\nexit 2\n"})
    slot = N._csqtt_bin_shared("mrtt")
    REC = {"lo": {"iface": "lo", "listen": "0.0.0.0:46000", "tun_addr": "10.66.67.1/24", "line": "mrtt", "fork": "mrtt",
                  "panel_managed": True, "pw_seen": True, "passwords": {"pw1": {}}, "password": "owner", "web_pass": "w"}}
    json.dump(REC, open(N.CSQTT_RECORD, "w"))
    fake_fetch({"ver": "mrtt-2.1"}, slot, "mrtt")
    os.makedirs(N._csqtt_dir("lo"), exist_ok=True); N._csqtt_relink(N._csqtt_dir("lo") + "/server", slot)
    N._csqtt_docker_start(dict(REC["lo"]))
    p0 = N._csqtt_docker_pid("lo")
    real_up = N._csqtt_up_s
    check("a process's age from /proc: the server just started is under 5 s, PID 1 is older, no pid is 0",
          0 <= real_up(p0) < 5 and real_up(1) > 5 and real_up(0) == 0, (real_up(p0), real_up(1)))
    N._csqtt_up_s = lambda pid: 60.0 if pid else 0.0   # the servers below count as up a while before each swap
    t0 = time.time()
    err = N._csqtt_update_binary(dict(REC["lo"]), "mrtt-2.2", ["lo"], "mrtt")
    check("the update says it did not stay up, and what it went back to", "mrtt-2.2 did not stay up" in err and "back on mrtt-2.1" in err, err)
    check("…the old program is back in the slot, its version stamped", open(slot).read() == GOOD and N._csqtt_installed_ver("mrtt") == "mrtt-2.1",
          (open(slot).read()[:40], N._csqtt_installed_ver("mrtt")))
    check("…the server runs again (on it)", bool(N._csqtt_docker_pid("lo")) and N._csqtt_docker_pid("lo") != p0, (p0, N._csqtt_docker_pid("lo")))
    check("…no .prev left", not os.path.exists(slot + ".prev"))
    check("…memoed: this version, and why", (N._CSQTT_RUN_FAILED.get("mrtt") or {}).get("ver") == "mrtt-2.2"
          and (N._CSQTT_RUN_FAILED["mrtt"].get("why") or ""), N._CSQTT_RUN_FAILED)
    check("…within the stable verify's bound (about 10 s, not a loop)", time.time() - t0 < 30, time.time() - t0)
    N._csqtt_read_store = lambda *a, **k: {}
    row = next((r for r in N.csqtt_snapshot() if r.get("iface") == "lo"), {})
    check("the snapshot reports ver_failed on the line's server, beside what it runs",
          (row.get("ver_failed") or {}).get("ver") == "mrtt-2.2" and row.get("version") == "mrtt-2.1", row)
    want = {"lo": {"listen": "0.0.0.0:46000", "tun_addr": "10.66.67.1/24", "passwords": {"pw1": {}}, "line": "mrtt", "fork": "mrtt", "ver": "mrtt-2.2"}}
    FETCHES.clear(); p1 = N._csqtt_docker_pid("lo")
    res = N.reconcile_csqtt(want)
    check("the reconcile does not try that version again: no fetch, no restart, no error every pass",
          FETCHES == [] and N._csqtt_docker_pid("lo") == p1 and not res.get("errors"), (FETCHES, res))
    N.NODE_ERRORS["lo"] = "undone"; N.reconcile_csqtt(want)
    check("…the error of a build that was undone is kept while its memo is", N.NODE_ERRORS.get("lo") == "undone", N.NODE_ERRORS)
    want["lo"]["ver"] = "mrtt-2.3"
    N.reconcile_csqtt(want)
    N.NODE_ERRORS["lo"] = "old"; N._CSQTT_FETCH_LATER[("mrtt", "mrtt-9.1")] = time.monotonic() + 60; N.reconcile_csqtt(want)
    check("an error is kept while a fetch of the server's line waits for its next try", N.NODE_ERRORS.get("lo") == "old", N.NODE_ERRORS)
    lk = ("mrtt", "mrtt-9.1"); ls = N._csqtt_bin_shared("mrtt"); N._DL_JOBS[ls] = {"key": None, "thread": None, "err": "", "got": "", "failed": (lk, N.MRTT_GONE)}; N.reconcile_csqtt(want)
    check("…also when that fetch found the version removed by its author", N.NODE_ERRORS.get("lo") == "old", N.NODE_ERRORS)
    N._DL_JOBS[ls]["failed"] = (lk, "curl: (28) timed out"); N.reconcile_csqtt(want)
    check("…a download that failed is no error of the server's: it keeps none (1.8.14 card 17)", "lo" not in N.NODE_ERRORS, N.NODE_ERRORS)
    N._DL_JOBS.pop(ls); N.NODE_ERRORS["lo"] = "old"
    N._CSQTT_FETCH_LATER.clear(); young, N._csqtt_up_s = N._csqtt_up_s, lambda pid: 2.0 if pid else 0.0; N.reconcile_csqtt(want)
    check("…and until the server has been up 5 s", N.NODE_ERRORS.get("lo") == "old", N.NODE_ERRORS)
    N._csqtt_up_s = young; N.reconcile_csqtt(want)
    check("…then it goes: the panel's screens would give it as the reason at the next restart (1.8.14 mrtt-gone-release)", "lo" not in N.NODE_ERRORS, N.NODE_ERRORS)
    check("another version named: the memo goes, it is fetched and installed", FETCHES == ["mrtt-2.3"] and "mrtt" not in N._CSQTT_RUN_FAILED
          and N._csqtt_installed_ver("mrtt") == "mrtt-2.3" and not os.path.exists(slot + ".prev"), (FETCHES, N._CSQTT_RUN_FAILED))
    row = next((r for r in N.csqtt_snapshot() if r.get("iface") == "lo"), {})
    check("…and the snapshot no longer reports it", "ver_failed" not in row, row)
    err = N._csqtt_update_binary(dict(REC["lo"]), "mrtt-2.5", ["lo"], "mrtt")
    check("a build that exits at once: the reason is the server's own last words (an unknown flag)",
          "flag provided but not defined: -no-such-flag" in err and "flag provided" in (N._CSQTT_RUN_FAILED.get("mrtt") or {}).get("why", "")
          and N._csqtt_installed_ver("mrtt") == "mrtt-2.3" and bool(N._csqtt_docker_pid("lo")), (err, N._CSQTT_RUN_FAILED))
    N._CSQTT_RUN_FAILED.clear()
    N._csqtt_docker_stop("lo")
    err = N._csqtt_update_binary(dict(REC["lo"]), "mrtt-2.4", ["lo"], "mrtt")
    check("no server running before the swap: nothing judged — the new build stays, nothing memoed (as before)",
          N._csqtt_installed_ver("mrtt") == "mrtt-2.4" and "mrtt" not in N._CSQTT_RUN_FAILED and not os.path.exists(slot + ".prev"), err)
    N._csqtt_docker_stop("lo")
    ino = os.stat(slot).st_ino
    err = N._csqtt_update_binary(dict(REC["lo"]), "mrtt-9.9", ["lo"], "mrtt")
    check("a fetch that fails: the slot as it was (same file), no .prev, the reason, nothing memoed",
          "no mrtt-9.9" in err and os.stat(slot).st_ino == ino and not os.path.exists(slot + ".prev") and "mrtt" not in N._CSQTT_RUN_FAILED, err)
    BUILD.update({"2.5.3": GOOD, "2.5.4": GOOD + "# 2.5.4\n"})
    REC["lo"]["line"] = "2.5"; json.dump(REC, open(N.CSQTT_RECORD, "w"))
    s25 = N._csqtt_bin_shared("2.5"); fake_fetch({"ver": "2.5.3"}, s25, "2.5"); N._csqtt_relink(N._csqtt_dir("lo") + "/server", s25)
    N._csqtt_docker_start(dict(REC["lo"])); p2 = N._csqtt_docker_pid("lo")
    err = N._csqtt_update_binary(dict(REC["lo"]), "2.5.4", ["lo"], "2.5")
    check("csqtt 2.5: a build that stays up stays — restarted onto it, its .prev removed",
          err == "" and N._csqtt_installed_ver("2.5") == "2.5.4" and open(s25).read().endswith("# 2.5.4\n")
          and N._csqtt_docker_pid("lo") not in (None, p2) and not os.path.exists(s25 + ".prev"), err)
    N._CSQTT_RUN_FAILED["mrtt"] = {"ver": "mrtt-2.2", "why": "the server exited within seconds of starting"}
    FETCHES.clear(); stamp = N._csqtt_installed_ver("mrtt"); p3 = N._csqtt_docker_pid("lo")
    res = N._csqtt_switch_line(dict(REC["lo"]), "2.5", "mrtt", "mrtt-2.2", siblings=(), stopped=())
    check("a line switch into a version this node undid: nothing fetched, the slot and the server as they were, line_failed",
          res[1] is True and "mrtt-2.2 did not stay up here" in res[0] and FETCHES == [] and N._csqtt_installed_ver("mrtt") == stamp
          and N._csqtt_docker_pid("lo") == p3, (res, FETCHES, N._csqtt_installed_ver("mrtt")))
    N._CSQTT_RUN_FAILED.clear()
    N._csqtt_docker_stop("lo")

    print("\n[3] D6 — systemd")
    N.NODE_KIND = "systemd"
    UNITS = {}                                  # unit -> {"pid", "loop"}
    SH = []
    def systemctl(cmd, *a, **k):
        SH.append(cmd)
        if "systemctl start" in cmd:                # a new build: stopped, then started
            u = cmd.split("systemctl start ", 1)[1].split()[0]
            own = (UNITS.get(u) or {}).get("own")   # crash-looping for its own reason, whatever the build
            UNITS[u] = {"pid": UNITS.get(u, {}).get("pid", 100) + 1, "own": own,
                        "loop": own or open(N._csqtt_bin_shared("mrtt")).read() == DIES}
        if "show -p MainPID" in cmd:
            u = cmd.split("--value ", 1)[1].split()[0]
            st = UNITS.get(u) or {}
            if st.get("loop"):
                st["pid"] += 1                 # Restart=on-failure: a new process every time it is looked at
            return R(0, str(st.get("pid", 0)))
        if "is-active" in cmd:
            u = cmd.split("is-active ", 1)[1].split()[0]
            return R(0, "active" if u in UNITS else "inactive")
        return R(0)
    N.host_sh = systemctl
    N._csqtt_lay = lambda *a, **k: ""
    REC2 = {i: dict(REC["lo"], iface=i, line="mrtt") for i in ("lo", "csqtt2")}
    N._csqtt_load = lambda: REC2
    fake_fetch({"ver": "mrtt-2.1"}, slot, "mrtt")
    N._CSQTT_RUN_FAILED.clear()
    for i in REC2:
        UNITS[N._csqtt_svc(i)] = {"pid": 50, "loop": False}
    SH.clear()
    err = N._csqtt_update_binary(dict(REC2["lo"]), "mrtt-2.2", ["lo", "csqtt2"], "mrtt")
    rs = [c for c in SH if "systemctl start" in c]
    check("a unit whose process keeps changing is judged failed: the old program back, its version stamped, memoed",
          "did not stay up" in err and open(slot).read() == GOOD and N._csqtt_installed_ver("mrtt") == "mrtt-2.1"
          and (N._CSQTT_RUN_FAILED.get("mrtt") or {}).get("ver") == "mrtt-2.2", (err, N._CSQTT_RUN_FAILED))
    check("…every server of the line restarted twice: onto the new build, then back", len(rs) == 4
          and sum(N._csqtt_svc("csqtt2") in c for c in rs) == 2
          and [c.split()[1] for c in SH if N._csqtt_svc("csqtt2") in c and c.startswith(("systemctl stop ", "systemctl start "))]
          == ["stop", "start"] * 2, SH)
    N._CSQTT_RUN_FAILED.clear(); SH.clear()
    err = N._csqtt_update_binary(dict(REC2["lo"]), "mrtt-2.3", ["lo", "csqtt2"], "mrtt")
    check("a unit that stays up keeps the new build, one restart each", err == "" and N._csqtt_installed_ver("mrtt") == "mrtt-2.3"
          and len([c for c in SH if "systemctl start" in c]) == 2 and not os.path.exists(slot + ".prev"), (err, SH))
    BUILD["mrtt-2.6"] = GOOD + "# 2.6\n"
    UNITS[N._csqtt_svc("csqtt2")] = {"pid": 1000, "loop": True, "own": True}   # a server crash-looping on its own config
    N._csqtt_up_s = lambda pid: 0.0 if not pid else (1.0 if pid >= 1000 else 60.0)   # …so each of its runs is young
    err = N._csqtt_update_binary(dict(REC2["lo"]), "mrtt-2.6", ["csqtt2", "lo"], "mrtt")
    check("a server crash-looping for its own reason is not the judge: the healthy one after it is, and a good build stays",
          err == "" and N._csqtt_installed_ver("mrtt") == "mrtt-2.6" and "mrtt" not in N._CSQTT_RUN_FAILED
          and not os.path.exists(slot + ".prev"), (err, N._CSQTT_RUN_FAILED))
    N._csqtt_up_s = lambda pid: 60.0 if pid else 0.0
    UNITS.clear(); SH.clear()
    N._csqtt_verify = lambda iface: ""
    err = N._csqtt_update_binary(dict(REC2["lo"]), "mrtt-2.4", ["lo", "csqtt2"], "mrtt")
    check("no unit running before the swap: not judged, the new build stays", N._csqtt_installed_ver("mrtt") == "mrtt-2.4"
          and "mrtt" not in N._CSQTT_RUN_FAILED and not os.path.exists(slot + ".prev"), err)
except Exception as e:                           # a defect that raises is a check that could not pass: said as one
    check("the run reached its end", False, "%s: %s" % (type(e).__name__, e))
finally:
    N.NODE_KIND = "docker"
    for i in ("lo",):
        try:
            N._csqtt_docker_stop(i)
        except Exception:
            pass
    shutil.rmtree(TMP, ignore_errors=True)

print()
if FAILS:
    print("FAIL (%d): %s" % (len(FAILS), "; ".join(FAILS)))
    sys.exit(1)
print("ALL PASS" + (" — but plant %r was planted and should have gone RED" % PLANT if PLANT else ""))
sys.exit(2 if PLANT else 0)
