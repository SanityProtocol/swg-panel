#!/usr/bin/env python3
"""Self-test — no GHCR prune deletes an image a docker run is still publishing (docker.yml's guard 3).

docker.yml's build jobs push each arch by digest, UNTAGGED, and only the merge job tags them. A prune that reads the
package list in between takes them as untagged leftovers: on 2026-12-12 main's prune deleted the dev run's swg-node
arches 2½ min after that run had tagged them `sha-36cad7d` (the 1.8.12 commit's own tag). Every
dataaxiom/ghcr-cleanup-action step therefore carries `older-than`, at least as long as the digest artifacts live
(`retention-days` of docker.yml's upload): past that, no merge can tag those arches anyway.

  [1] the prunes: docker.yml and ghcr-cleanup.yml each hold one cleanup step, and nothing else does unseen.
  [2] every cleanup step has `older-than`, written as the action parses it (`<n> <unit>`).
  [3] it is at least the digest artifacts' retention-days.

Run: python3 tests/ghcr_prune_age_selftest.py    (0 = pass)
     --perturb   drops `older-than` from docker.yml's prune; expects RED on [2].
"""
import glob, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PERTURB = "--perturb" in sys.argv
FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)) if detail and not cond else ""))
    if not cond: FAILS.append(name)
ind = lambda l: len(l) - len(l.lstrip(" "))

def steps(text):                                  # each cleanup step's own lines, by indentation (stdlib: no YAML)
    lines, out = text.split("\n"), []
    for i, l in enumerate(lines):
        if not re.match(r"\s*(- )?uses: dataaxiom/ghcr-cleanup-action@", l): continue
        s = i
        while not lines[s].lstrip().startswith("- "): s -= 1
        k, e = ind(lines[s]), i + 1
        while e < len(lines) and (not lines[e].strip() or ind(lines[e]) > k): e += 1
        out.append(lines[s:e])
    return out

UNIT = {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 604800, "month": 2592000, "year": 31536000}
wfs = {os.path.basename(p): open(p).read() for p in sorted(glob.glob(os.path.join(ROOT, ".github/workflows/*.y*ml")))}
if PERTURB:
    wfs["docker.yml"] = re.sub(r"\n\s*older-than:[^\n]*", "", wfs["docker.yml"])

# [1]
found = {n: steps(t) for n, t in wfs.items()}
uses = {n: len(re.findall(r"dataaxiom/ghcr-cleanup-action", re.sub(r"#[^\n]*", "", t))) for n, t in wfs.items()}
check("[1] docker.yml and ghcr-cleanup.yml each hold one cleanup step, no other workflow one",
      {n: len(v) for n, v in found.items() if v} == {"docker.yml": 1, "ghcr-cleanup.yml": 1}
      and all(uses[n] == len(found[n]) for n in wfs), {n: (len(found[n]), uses[n]) for n in wfs if uses[n]})

# [2] + [3]
ret = re.search(r"name: digest-[^\n]*\n(?:[^\n]*\n){0,4}?\s*retention-days: (\d+)", wfs["docker.yml"])
check("[3] docker.yml's digest artifacts name their retention-days", bool(ret))
floor = int(ret.group(1)) * 86400 if ret else 86400
for n, ss in found.items():
    for st in ss:
        v = [re.match(r"\s*older-than:\s*(.*?)\s*(#.*)?$", l) for l in st]
        v = [m.group(1).strip("'\"") for m in v if m]
        m = re.fullmatch(r"(\d+) (second|minute|hour|day|week|month|year)s?", v[0]) if len(v) == 1 else None
        check("[2] %s: the cleanup step has one older-than, as `<n> <unit>`" % n, bool(m), v or "absent")
        if m:
            check("[3] %s: older-than %s is at least the digest artifacts' %d s" % (n, v[0], floor),
                  int(m.group(1)) * UNIT[m.group(2)] >= floor, int(m.group(1)) * UNIT[m.group(2)])

print("RED (%d): %s" % (len(FAILS), ", ".join(FAILS)) if FAILS else "GREEN")
sys.exit(1 if FAILS else 0)
