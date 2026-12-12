#!/usr/bin/env python3
"""Third-party notices for a Go binary we publish (the output of a forks/*/build.sh): the licence files of the Go standard
library and of every module the binary was linked with — BSD-3 and Apache-2.0 ask for their notices with a binary copy.

The module list is the binary's own build info (`go version -m`, which `-trimpath -ldflags "-s -w"` keep), so it is exactly
what the release carries, never what a go.mod merely mentions. Each module's files come from the module cache through
`go mod download -json` (a module the build did not leave there is fetched). A module that cannot be read fails the run
with go's own reason, so a published file never leaves a licence out unsaid. A module that was read and holds no licence
file, or a local replacement whose source went with the build's temp tree, is named in the file and warned about.
Usage: go-notices.py <binary> <out.txt> [<title>] — with the `go` that built it on PATH. stdlib only."""
import json
import os
import re
import subprocess
import sys
import textwrap

LICENCE = re.compile(r"^(licen[cs]e|copying|notice|patents|unlicense)([._-][a-z0-9._-]+)?$", re.I)   # LICENSE.md, COPYING-MIT
RULE = "=" * 78


def go(*args):
    return subprocess.run(["go", *args], check=True, capture_output=True, text=True).stdout


def build_info(binary):
    """(go version, [(module path, version)]) from `go version -m`; a `=>` line replaces the dep above it."""
    out = go("version", "-m", binary).splitlines()
    gover = out[0].rpartition(":")[2].strip() if out else ""
    mods = []
    for line in out[1:]:
        f = [x for x in line.split("\t") if x]
        if len(f) >= 2 and f[0] == "dep":
            mods.append((f[1], f[2] if len(f) > 2 else ""))
        elif len(f) >= 2 and f[0] == "=>" and mods:
            mods[-1] = (f[1], f[2] if len(f) > 2 and not f[2].startswith("h1:") else "")
    return gover, mods


def licence_files(d):
    try:
        names = sorted(n for n in os.listdir(d) if LICENCE.match(n) and os.path.isfile(os.path.join(d, n)))
    except OSError:
        return []
    out = []
    for n in names:
        with open(os.path.join(d, n), encoding="utf-8", errors="replace") as fh:
            out.append((n, fh.read().strip()))
    return out


def module_dir(path, ver):
    """The module's directory, by `go mod download -json` — or the run fails with go's reason. With -json go puts an error
    in the JSON's `Error` on stdout, not on stderr; a fetch that fails (a proxy or sum.golang.org timeout) must not read as
    a module without a licence."""
    try:
        d = json.loads(go("mod", "download", "-json", "%s@%s" % (path, ver))).get("Dir") or ""
    except subprocess.CalledProcessError as e:
        try:
            why = json.loads(e.stdout or "{}").get("Error") or ""
        except ValueError:
            why = ""
        sys.exit("go-notices: %s@%s could not be read: %s" % (path, ver, why or (e.stderr or "").strip() or e))
    except ValueError as e:
        sys.exit("go-notices: %s@%s: go answered no JSON (%s)" % (path, ver, e))
    if not os.path.isdir(d):
        sys.exit("go-notices: %s@%s: go named no module directory (%r)" % (path, ver, d))
    return d


def warn(msg):
    print("::warning::go-notices: " + msg, file=sys.stderr)


def main(binary, dest, title=None):
    title = title or os.path.basename(binary)
    gover, mods = build_info(binary)
    if not gover.startswith("go"):
        sys.exit("go-notices: %s carries no Go build info" % binary)
    goroot = go("env", "GOROOT").strip()
    intro = ("%s is a Go program built with %s. Besides its own code (its licence is named in swg-panel's THIRD-PARTY.md),"
             " the binary contains the Go standard library and the %d module(s) below, each under the licence that follows"
             " its name." % (title, gover, len(mods)))
    parts = ["THIRD-PARTY NOTICES — %s" % title, "", textwrap.fill(intro, 78), "",
             RULE, "Go standard library — %s" % gover, RULE]
    std = licence_files(goroot)
    if not std:
        warn("no LICENSE in GOROOT %s" % goroot)
    for n, text in std:
        parts += ["", "--- %s ---" % n, "", text]
    for path, ver in mods:
        parts += ["", RULE, "%s %s" % (path, ver) if ver else path, RULE]
        if not ver or path.startswith((".", "/")):
            parts += ["", "(a local replacement inside the upstream source tree: its licence is the program's own)"]
            warn("%s is a local replacement — no module to read" % path)
            continue
        d = module_dir(path, ver)
        files = licence_files(d)
        if not files:
            parts += ["", "(no licence file found in this module)"]
            warn("%s@%s has no licence file" % (path, ver))
        for n, text in files:
            parts += ["", "--- %s ---" % n, "", text]
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts) + "\n")
    print("go-notices: %s — the Go standard library and %d module(s) → %s" % (title, len(mods), dest))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__.rsplit("Usage: ", 1)[1].split(" — ")[0])
    main(*sys.argv[1:])
