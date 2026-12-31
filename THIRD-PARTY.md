# Third-party software

· Русский: [THIRD-PARTY.ru.md](THIRD-PARTY.ru.md)

swgPanel itself is MIT (see [LICENSE](LICENSE)). It also **builds, ships and runs** software written by other
people, under their own licences. This file says exactly what, under which licence, and where the source is —
in one place, so you can check it without reading the build scripts.

Two things here affect what **you** may do, not just us:

- **csqtt is noncommercial-only.** Running a csqtt server commercially needs a separate written licence from
  its author. See [csqtt](#csqtt-noncommercial) below.
- **Most WDTT forks are GPL-3.0.** You are free to use, study, modify and redistribute them, and the source for
  every binary we publish is linked below.

---

## Server binaries we publish

The panel and nodes never download an unknown binary: each fork's server is built by us from a **pinned upstream
commit** with a **small patch** that lets the panel own the peer set, and published as a GitHub release. The
recipe and the patch are in this repository, so any release can be reproduced and diffed against upstream.

| Server | Upstream | Licence | Pinned commit | Our patch + recipe | Release |
|---|---|---|---|---|---|
| WDTT (original) | [amurcanov/proxy-turn-vk-android](https://github.com/amurcanov/proxy-turn-vk-android) | **GPL-3.0** | `51057cc` (v1.2.4) | [`forks/wdtt/`](forks/wdtt/) | `wdtt-amurcanov-1.2.4-4` |
| WDTT — ildarmaga | [ildarmaga/wdtt](https://github.com/ildarmaga/wdtt) | **GPL-3.0** ‡ | `ef697994` (v1.5.0 ‡) | [`forks/wdtt/ildarmaga/`](forks/wdtt/ildarmaga/) | `wdtt-ildarmaga-1.5.0-6` |
| TARVIS (ex WDTT-Plus) | [Ivan4537/WDTT-Plus](https://github.com/Ivan4537/WDTT-Plus) | **GPL-3.0** | `d5b1048b` (v22) | [`forks/wdtt/wdttplus/`](forks/wdtt/wdttplus/) | `wdtt-wdttplus-22-3` |
| qWDTT — SpaceNeuroX | [SpaceNeuroX/proxy-turn-vk-android](https://github.com/SpaceNeuroX/proxy-turn-vk-android) | **GPL-3.0** | `81179e54` (v1.5.1) | [`forks/qwdtt/`](forks/qwdtt/) | `wdtt-qwdtt-1.5.1-3` |
| csqtt | [amurcanov/csqtt](https://github.com/amurcanov/csqtt) | **PolyForm Noncommercial 1.0.0** | `446293aa` (v2.1.9) | [`forks/csqtt/`](forks/csqtt/) | `csqtt-2.1.9-4` |
| csqtt 2.5 | [Afteroid/csqttr](https://github.com/Afteroid/csqttr) (amurcanov's csqtt 2.5) | **PolyForm Noncommercial 1.0.0** | `001caa4` | [`forks/csqtt/`](forks/csqtt/) | `csqtt-2.5.3` ¶ |
| csqtt 2.6 (our continuation of amurcanov's csqtt) | [SanityProtocol/csqtt](https://github.com/SanityProtocol/csqtt) | **PolyForm Noncommercial 1.0.0** | v2.6.1 | [`forks/csqtt/2.6/`](forks/csqtt/2.6/) (no patch) | `csqtt-2.6.1` ¶ |
| csqtt Android app 2.6 (the same source, `app/`) | [SanityProtocol/csqtt](https://github.com/SanityProtocol/csqtt) | **PolyForm Noncommercial 1.0.0** | v2.6.1 | in its repository (`ci/`) | — (its own repository's `v2.6.1`) ¶ |
| csqtt Android app 2.5 (our build of amurcanov's app) | [Afteroid/csqttr](https://github.com/Afteroid/csqttr) `app/` | **PolyForm Noncommercial 1.0.0** | `001caa4` | in the release: `csqtt-app-2.5.3.patch`, `Dockerfile.android`, `build-apk.sh` | `csqtt-app-2.5.3` ¶ |
| csqtt Android app 2.1.9 (amurcanov's APKs, unmodified) | [amurcanov/csqtt](https://github.com/amurcanov/csqtt) v2.1.9 | **PolyForm Noncommercial 1.0.0** | v2.1.9 | — (a mirror: his signed APKs, digests checked) | `csqtt-app-2.1.9` ¶ |
| amneziawg-go (userspace AmneziaWG datapath — bare-metal nodes' fallback) | [amnezia-vpn/amneziawg-go](https://github.com/amnezia-vpn/amneziawg-go) | MIT | `b5928efb` (v3.1.20260828) § | [`forks/amneziawg-go/`](forks/amneziawg-go/) | `amneziawg-go-3.1.20260828` § |
| usque (the MASQUE client of a WARP exit over MASQUE) | [Diniboy1123/usque](https://github.com/Diniboy1123/usque) | MIT | `6aa03fc` (2026-07-20) § | [`forks/usque/`](forks/usque/) | `usque-20260720-6aa03fc` § |

Each row names the newest release; older builds of a fork stay published as rollback targets. A Go build published
from 1.8.12 on (usque's first) carries `<asset>.NOTICES.txt`: the licences of the Go standard library and of every
module that binary contains. The XXcipherX WDTT
server, hidden in the panel since 1.8.9, is no longer offered: we published its builds until 2026-10-14, and their
recipe and patch stay in [`forks/wdtt/xxcipherx/`](forks/wdtt/xxcipherx/).

**MRTT** — the csqtt fork `mrtt`, ttrroyy's Go server on qWDTT's core ([ttrroyy/MRTT](https://github.com/ttrroyy/MRTT),
**GPL-3.0**) — is not in the table: since 1.8.12 we neither build nor publish it. Each panel downloads upstream's own
release, `mrtt_server-v<version>.tar.gz`, checks it against the `.sha256` published beside it, and takes the server program
out of it for its nodes; the panel's operator decides when it moves to a newer version. Upstream's release is that
binary's source. The same archive holds `mdtt-server`, the DNS tunnel a node runs only where its operator set up MRTT calls from the
server: **MIT**, © 2026 Amin Mahmoudi, based on [MasterDnsVPN](https://github.com/masterking32/MasterDnsVPN); its source and licence
are in `mdtt/` of that repository. Our earlier MRTT builds, which no panel release ever named, were withdrawn when 1.8.12 was published:
`csqtt-mrtt-1.0-1`, our Rust port of MRTT 1.0 (`17259c2`, **PolyForm Noncommercial 1.0.0**; its recipe and patch are in this repository's history at `forks/csqtt/mrtt/`, last at `7a867611`), and
`csqtt-mrtt-1.8` / `csqtt-mrtt-1.9` (MRTT `273ae67` / `11ff7cb`, **GPL-3.0**, built unpatched by `forks/mrtt/build.sh`,
in this repository's history, last at `ff11e610`).

§ **amneziawg-go and usque are not patched forks.** Each is built from upstream unchanged: the recipe only pins the
commit, the Go toolchain (go1.27.1) and the build flags, so the binary reproduces byte for byte against the sha256 its
users verify (amneziawg-go's in `lib/common.sh`, usque's in `swg-noded`). Bare-metal nodes install amneziawg-go as the
userspace datapath `awg-quick` falls back to when the kernel module is missing; a node downloads usque when it runs its
first WARP exit over MASQUE.

‡ **ildarmaga: two things this table cannot say in a cell.** The repository's `LICENSE` is the full text of
the **GNU GPL v3**, with a copyright header for the WDTT server/panel and the bundled PWDTT client binaries
prepended to it. GitHub's own detector reports the repository as "Other" / `NOASSERTION`, because that header
stops the file matching the GPL template byte-for-byte — but the grant it carries is the standard one, so the
binary we publish is a GPL binary and the source offer below covers it. Separately, the version in brackets is
not a distinguishing identifier: upstream's tags `v1.5.2` through `v1.5.40` **all point at commit `ef697994`**,
whose own message is "docs: changelog for v1.5.0". The commit is what pins our build, so from `1.5.0-3` on we label
the release by that source; the earlier `1.5.40` releases were built from the same commit.

¶ **csqtt 2.5.1** is our build of amurcanov's published 2.5.0 (`d02da9b`), server and Android app, released "as is"
by him with his support ended. The server carries the swg-panel integration and the downlink half of a speed fix (a
small-UDP pin that held bulk QUIC traffic on one relay stream); the app carries the uplink half, its own app ID
(`net.sanityprotocol.csqtt`) and our signature. The server's release holds its exact source archive, from which both
binaries rebuild bit for bit (the patch is in that release; `forks/csqtt/build.sh` builds it with
`CSQTT_PIN=d02da9b…` and `CSQTT_PATCH=` that patch, as `forks/csqtt/2.5/build.sh` did before 2.5.3). The 2.5.1 app's recipe is not in
this repository: its release holds the patch against `d02da9b`, `Dockerfile.android` and `build-apk.sh`.
`csqtt-app-2.1.9` mirrors his 2.1.9 app for 2.1 servers, so subscription pages do not depend on his repository. The
earlier `csqtt-2.5.0` build (his pre-release source; a GitHub release 2026-10-16…20, never in a panel release) was
withdrawn. **csqtt 2.5.3**, the 2.5 server the panel runs since 1.8.11, is amurcanov's 2.5 server as the community
repository Afteroid/csqttr carries it at `001caa4` (its `main`, with the swg-panel integration merged) plus our version
label — `forks/csqtt/2.5/csqtt-swgpanel-2.5.3.patch`, built by `forks/csqtt/2.5/build.sh`; its release holds the source
archive. 2.5.1-2 stays on offer for a rollback. The Android app subscription pages hand out for 2.5 is `csqtt-app-2.5.3`,
built the same way on `001caa4`: its release holds the patch against `001caa4`, `Dockerfile.android` and `build-apk.sh`.
**csqtt 2.6.1**, the server the panel runs since 1.8.14, is built from our own repository,
[SanityProtocol/csqtt](https://github.com/SanityProtocol/csqtt), which carries amurcanov's csqtt on under his licence and
notices; `forks/csqtt/2.6/build.sh` builds it and refuses a result that is not, byte for byte, the server the 2.6.1 app
carries. 2.6.0 stays on offer for a rollback. The licences of every library in it are in that repository's `app/src/main/assets/THIRD-PARTY.txt`, and inside the
server itself. Subscription pages hand out the 2.6 app from that repository's releases.

### Source for the GPL binaries

For every GPL-licensed binary above, the Corresponding Source is:

1. the **upstream repository at the pinned commit** in the table, plus
2. our **patch and build script**, in the linked directory of this repository.

`build.sh` in each directory clones that exact commit, applies that exact patch, and produces the published
binary — nothing else is added. Those directories are the source offer for the binaries we distribute, which is
why they stay in the repository rather than living only on a build machine.

### <a id="csqtt-noncommercial"></a>csqtt is noncommercial

csqtt is published by its author under the **PolyForm Noncommercial License 1.0.0**, whose notice reads:

> Copyright 2026 amurcanov. Commercial use of CSQTT requires a separate written license from the licensor.

That restriction travels with the software: it applies to our build too, and therefore to you. Use csqtt for
personal or other noncommercial purposes, or obtain a commercial licence from the author. Every other server
kind the panel supports (WireGuard, AmneziaWG, the turn-proxies, the WDTT forks) is free of that restriction.

---

## Bundled in the Docker images

Our images on GHCR contain third-party programs compiled at build time:

| Image | Component | Licence | Source |
|---|---|---|---|
| `swg-node` | amneziawg-go (userspace datapath) | MIT | [amnezia-vpn/amneziawg-go](https://github.com/amnezia-vpn/amneziawg-go) |
| `swg-node` | amneziawg-tools (`awg`, `awg-quick`) | **GPL-2.0** | [amnezia-vpn/amneziawg-tools](https://github.com/amnezia-vpn/amneziawg-tools) |
| `swg-panel` | acme.sh (TLS issuance/renewal) | **GPL-3.0** | [acmesh-official/acme.sh](https://github.com/acmesh-official/acme.sh) |

Each is built from its upstream default branch, unmodified — see [`Dockerfile.node`](Dockerfile.node) and
[`Dockerfile`](Dockerfile) for the exact steps. Because we make no changes to them, upstream is the complete
Corresponding Source.

---

## Turn-proxy forks

The turn-proxy forks are **not** built or redistributed by us. A node downloads each fork's own release binary
directly from its author's GitHub releases, so those projects distribute their own work and their licences apply
between you and them. They are credited in the READMEs. The panel shows which fork each proxy runs.
The forks hidden in the panel since 1.8.9 — cacggghp, MYSOREZ and Moroka8 — are no longer offered; a node that still
runs one keeps it.

## Client apps

The subscription page and the peer sheet link the apps people connect with to **their authors' own GitHub releases**;
we neither build nor rehost them. Two of them, added in 1.8.12, carry licences worth knowing:

- **MCRF** ([vnenapravo7-source/mcrf](https://github.com/vnenapravo7-source/mcrf), Android, and
  [vnenapravo7-source/mcrf-desktop](https://github.com/vnenapravo7-source/mcrf-desktop), Windows) has no licence file in
  either repository, so all rights are its author's: we name it and link its releases, nothing more. Its engines carry
  their own licences (csqtt: PolyForm Noncommercial). The Android app runs our csqtt 2.5 client core; the Windows app runs
  ttrroyy's csqtt-rebirth (`fd936ef`) for 2.5 and amurcanov's csqtt for 2.0 / 2.1.5 / 2.1.9.
- **Rawline** ([ttrroyy/Rawline](https://github.com/ttrroyy/Rawline)) and **RawlineMobile**
  ([ttrroyy/RawlineMobile](https://github.com/ttrroyy/RawlineMobile)) are **GPL-3.0**.

---

## Vendored in the browser app

The SPA has no build step, so these ship as files in this repository and are served as-is:

| Component | Licence | Source |
|---|---|---|
| Preact + hooks | MIT | [preactjs/preact](https://github.com/preactjs/preact) |
| htm | Apache-2.0 | [developit/htm](https://github.com/developit/htm) |
| qrcode-generator | MIT | [kazuhikoarase/qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) |
| JetBrains Mono, Hanken Grotesk, Onest (woff2) | SIL Open Font License 1.1 | Google Fonts |

---

If anything here is wrong or out of date — a licence we have misread, or a component we have missed — please
open an issue. Getting this right matters more to us than getting it short.
