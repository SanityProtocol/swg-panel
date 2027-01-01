<p align="center"><a href="README.md">English</a> · <a href="README.ru.md">Русский</a> · <b>Technical (EN)</b> · <a href="README.technical.ru.md">Техническое (RU)</a></p>

<p align="center"><code>1.8.14-beta</code></p>

<!-- WHATS-NEW:START -->
> **What's new in 1.8.14-beta** — [full changelog](CHANGELOG.md)
> - **Backup and restore.** One file with everything the panel knows, a copy every night, and a list of what will change before you restore.
> - **Exit groups and open ports.** Several servers under one name, where a dead one is replaced by itself; and a server's port that leads to a device or to a computer behind it.
> - **csqtt 2.6.1.** How many devices may use a link, which apps may connect and what those apps do, all in one window. Existing links go from 1 to 3 devices.
> - **Call links made by the panel.** Create link makes VK Teams links, and VK or Dion ones through a csqtt server with an account there.
<!-- WHATS-NEW:END -->

---

# swg-panel

A self-hosted control panel for running a small WireGuard / AmneziaWG service across one or more entry servers. The panel is the source of truth for your peers; each entry server (a **node**) syncs to it over **outbound HTTPS** and converges on the peer set it has been assigned — so nodes need no inbound access, no SSH, and no rsync.

Multi-hop in mind (edge entry → distant exit), and built to scale — from a couple of peers on one box to large fleets across many servers.

## How it works

- **Panel** (control plane) — serves the web UI, its own TLS + login, and a node-sync API. It owns the roster (your peers) and the node store. Pure Python, no database.
- **Node** (entry server) — runs `swg-noded`, which every few seconds posts a snapshot of its interface to the panel, receives the peers it *should* have, and reconciles locally through `swg-agent` (adding/removing peers on the live wg/awg interface). Outbound HTTPS only.
- **Declarative** — you change peers in the panel; nodes converge. A node that misses a beat self-heals on the next sync, and a transient panel outage never wipes a node's peers (a node only reconciles on a valid reply; its exits alone go on being judged by the last one).
- **WDTT** — a third server type, run by the node as a supervised process per interface: it owns its own tunnel (so it is *not* a front for a wg/awg interface the way a turn-proxy is) and authenticates users by **password** rather than a keypair. The panel owns the password set and writes it declaratively; the server reconciles on SIGHUP/mtime **without dropping live tunnels**. Binaries are our own patched builds of five upstream forks, versioned and rollback-able per instance.
- **csqtt** — a fourth server type. Self-contained like WDTT (its own tunnel, panel-owned passwords), but on a **raw-IP TUN** datapath instead of WireGuard. Same lifecycle: create it as an interface, adopt one the box already runs, assign peers. Its dataplane is `io_uring`, so a **Docker** node needs `SWG_NODE_SECCOMP=unconfined` or the server dies the instant it starts. csqtt is **noncommercial-only** — see [THIRD-PARTY.md](THIRD-PARTY.md).
- **Adoption** — anything the node finds that the panel didn't create (a wg/awg interface, a running or stopped WDTT install, a csqtt server) is reported as a **candidate**, not touched. You adopt it in place — same keys, port, subnet and peers, WDTT password store included — or ignore it, and ignored ones are remembered.
- **Keys are generated in your browser** — peer keypairs are always minted client-side. **By default** (`store_configs: encrypted`) the panel then keeps each generated config **encrypted at rest**, sealed with an **encryption key only you hold** (**Settings → Client configs**), so a peer's QR/download stays available whenever you're signed in while the server itself can never read a private key. Prefer nothing at rest? Set it to `off` and the panel keeps only the public key, the assigned IP, and the preshared key; the private key is shown **once** at creation. The PSK is always panel-owned, so every node a peer lives on stays consistent.

## Contents

- [Method × Role](#method--role)
- [The pieces](#the-pieces)
- [Quick start](#quick-start)
- [Installing the panel](#installing-the-panel)
- [Adding a node](#adding-a-node)
- [Failover nodes](#failover-nodes)
- [Managing peers](#managing-peers)
- [Networks, device access and groups](#networks-device-access-and-groups)
- [Subscriptions & access control](#subscriptions--access-control)
- [Docker](#docker)
- [Converting between bare-metal and Docker](#converting-between-bare-metal-and-docker)
- [Configuration reference](#configuration-reference)
- [Operations](#operations)
- [External API & Integrations](#external-api--integrations)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [Special thanks](#special-thanks)

## Method × Role

Two independent choices.

**Method** — how it is installed:
- **bare-metal** — systemd services, via `install-host.sh` / `install-node.sh`.
- **docker** — `docker compose` with the `swg-panel` / `swg-node` images.

**Role** — what a box does:
- **host** — the panel only.
- **master** — the panel *and* this box is also an entry server (auto-enrolled for you).
- **node** — an entry server only.

Mix freely: a Docker panel with bare-metal nodes, a bare-metal `master` plus extra Docker nodes, and so on.

## The pieces

| component | where | what it does |
|---|---|---|
| `swg-panel-server` | host | UI + node-sync API + roster/node store; serves its own TLS + login and the status board |
| `swg-noded` | each node | posts snapshots, pulls the desired peer set, reconciles locally — outbound HTTPS only |
| `swg-agent` | each node | applies a single peer add/remove to the live interface and its `.conf` |
| WDTT server | each node | our patched build of the operator's chosen fork — one supervised process per WDTT interface, driven by a panel-written `desired.json` |
| csqtt server | each node | same model on a raw-IP TUN datapath — one supervised process per csqtt interface |
| `swg-sub` | host | the public, read-only subscription surface; its own process/user, panel state mounted `:ro` |
| `users.json` | host | the **roster** — your peers (public key, IP, PSK, and which nodes each lives on) |
| `nodes.json` | host | the **node store** — node names, endpoints, and enrollment-token hashes; with MRTT calls from the server set up, also the key pair of that service |

You never edit `users.json` or `nodes.json` by hand — the UI does it.

## Quick start

Four one-liners — each **prompts for whatever it needs**. Choose a method (bare-metal or Docker) per box; mix freely. On **NixOS** there is no one-liner and the installers refuse — see C.

> On a root shell with no `sudo` (common on fresh Debian/VPS images), drop the `sudo` — `bash -c "$(curl …)" -- …`. bootstrap requires root either way and exits with a clear message if it isn't.

### A — bare-metal (systemd)

**Panel** — asks the role: master (panel + this box is a node) or host (panel only)

```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- bare-metal
```

**Node** — asks for the panel URL + the key from Nodes → Add node

```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- node
```

### B — Docker

**Panel** — installs Docker if needed, then asks the role (master: panel + this box is a node, auto-enrolled · host: panel only) and a domain + TLS choice (login auto-generated, change it later in the panel)

```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- docker
```

**Node** — asks for the panel URL + the key from Nodes → Add node

```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- docker node
```

### C — NixOS (declarative)

The installers refuse to run here, and that is the feature: they write into `/opt` and
`/etc/systemd/system`, which `nixos-rebuild` neither manages nor sees, so a run that *appeared* to
work would leave an install your configuration cannot update or remove. Import the flake and declare
the module instead. Both delivery methods are first-class — a container arm running these same
images, and a native arm running the programs from your own store.

```nix
{
  inputs.swg-panel.url = "github:SanityProtocol/swg-panel";

  # on the machine itself:
  imports = [ inputs.swg-panel.nixosModules.default ];
  services.swg-panel = {
    enable = true;
    domain = "panel.example.org";
    environmentFile = "/run/secrets/swg-panel.env";   # PANEL_PASSWORD=…
  };
}
```

`services.swg-node` is the same shape, and **Nodes → Add node** prints the whole block beside the
enrolment token. Every option, the master role, adoption of a box you already run, and the one
support boundary worth reading first: [`nix/README.md`](nix/README.md).

Open the panel URL, log in, and add entry servers from **Nodes → Add node** — it prints the exact bare-metal *and* Docker command (key pre-filled) for each. Details: [Installing the panel](#installing-the-panel) · [Adding a node](#adding-a-node) · [Docker](#docker).

**Update** any box later, in place (auto-detects what's installed):

```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- update
```

## Installing the panel

`install-host.sh` (run by `bootstrap.sh` for a `master`/`host` role, or directly from a clone) sets up the panel and, for a `master`, the local entry server. Two sequenced sections — **Panel setup**, then **Node setup** (master only):

| section | prompt | meaning |
|---|---|---|
| Panel · 1 | **Role** | `master` (default — panel + this box is an entry server) or `host` (panel only) |
| Panel · 2 | **Panel access** | IP, host, or host with a subpath (`vpn.example.com/swg`) to mount the panel under an existing site. Default is this host's public IP. |
| Panel · 3 | **TLS** | `letsencrypt` (default, needs a domain) · `letsencrypt-ip` (default when the panel URL is a public IP) · `cloudflare` · `cf15` · `selfsigned` · `skip` |
| Panel · 4 | **Serve mode** | `internal` (default, self-contained) · `nginx` · `caddy` · `skip` |
| Panel | **Port / admin** | port (default **443** for `internal`; the unit adds the bind capability for ports < 1024) and the web login — suggests `admin` + 3 digits; changeable later under **Settings → Authentication** |
| Node · 1 | **Node name** | *(master)* this box's node name (default: hostname) |
| Node · 2 | **Datapath tooling** | *(master)* no prompt. Installs nftables + dnsmasq (smart routing / Force-DNS), the AmneziaWG tools **and** the DKMS kernel module — plus the kernel's headers metapackage, so the module is rebuilt whenever a new kernel is installed — the pinned userspace **`amneziawg-go`** that `awg-quick` falls back to if a boot ever finds no module, and plain WireGuard — so the panel can create either type immediately — then detects the interfaces already on the box and hands them to the panel as adoption candidates. |

**TLS:**
- **letsencrypt** (default) — real cert via `acme.sh` (HTTP-01 standalone for `internal`/`caddy`, webroot behind `nginx`); needs port 80 reachable, as `letsencrypt-ip` does. With ufw on a bare-metal server, swg opens the ports it needs as ufw rules of its own: `swg-panel` (the panel's port), `swg-panel-acme` (80/tcp — the installer, and the panel when it orders a certificate later), `swg-panel-web` (443/tcp behind nginx or Caddy). Uninstalling removes exactly those, by name; a rule of yours for the same port stays. swg adds its rule again whenever it opens the port (a re-install, a certificate the panel orders), and a re-install with another serve or TLS mode leaves the earlier mode's rule until uninstall (`ufw delete allow <name>` removes one). To restrict such a port yourself (443 to Cloudflare's addresses, say), put your allows and a deny for the rest above swg's rule (`ufw insert <n> …`; `ufw status numbered` shows the order): ufw applies the first rule that matches, so swg's is never reached. The first rule follows the panel: change its port in Settings → Panel access, and swg lets the new port in and shuts the old one when the panel stops answering there. If you removed the rule `swg-panel`, swg opens nothing, and the page shows the command to run. The subscription page's port (8444 by default) gets a rule of its own, `swg-panel-sub`, when you turn subscriptions on; it follows the page's port and goes when you turn them off or uninstall. An update alone opens nothing: with subscriptions turned on before, turn them off and on once, or allow the port yourself (`ufw allow <port>/tcp`). So also after you take the page from behind a proxy to its own certificate. Behind nginx, Caddy or your own proxy the page needs no rule; if you make it listen on an outside address there, allow that port yourself. The same goes for the panel behind a proxy on another machine: swg does not open its plain HTTP port, allow it for the proxy's address alone (`ufw allow from <proxy address> to any port <port> proto tcp`). Only an install without a certificate (serve mode `internal`, TLS `none`) opens that port to everyone: close it first (`ufw delete allow swg-panel`). An update moves none of these rules.
- **letsencrypt-ip** — real cert for a **public IP**, no domain needed. Short-lived (**~6 days**); `acme.sh` renews it daily, so a renewal outage of about a week expires it. Offered only when the panel URL is a public IP.
- **Sharing acme.sh with another panel** (e.g. 3x-ui on the same box): acme.sh keeps one install target per address or domain, and the other panel's certificate menu takes it over. The panel does not depend on it — every 6 hours it takes the current certificate straight from acme.sh's entry when it is newer than the one it serves (behind the installer's nginx/caddy too, which it reloads), and says under **Settings → Panel access → Certificate** that another program renews it. Bare metal only; a Docker panel has its own acme.sh. A full uninstall (with the panel's data) also removes acme.sh when swg installed it (1.8.14 and later) and nothing else on the box uses it; otherwise it is kept, and the uninstaller says why.
- **Renew now** — when the certificate is expired, overdue or its renewal is failing, **Settings → Panel access → Certificate** offers **Renew now**: it runs acme.sh's own renewal (never forced — a certificate that is not due is reported as such) and shows acme.sh's error when it fails, instead of the silence of its cron job. Bare metal only.
- **cloudflare** — real cert via DNS-01; **never uses port 80**. The token needs `Zone:DNS:Edit` + `Zone:Read`.
- **cf15** — Cloudflare **Origin** certificate, **15 years**, issued via the CF API (needs an **API token** with `Zone` → `SSL and Certificates` → `Edit`; the legacy Origin CA Key is deprecated). ⚠️ Only trusted **behind Cloudflare's proxy** (orange cloud) — a direct hit to the origin shows an untrusted cert. No renewal needed for 15 years.
- **selfsigned** — instant; browsers warn once. Good for getting going or behind a tunnel.
- **skip** — bring your own cert (set `CERT_FULLCHAIN`/`CERT_KEY`), or terminate TLS elsewhere. With no cert the panel/proxy serves plain HTTP.

**Serve modes:** `internal` self-contained (own TLS + login); `nginx` / `caddy` reverse-proxy on loopback (TLS terminated by the proxy, with a `location`/`handle` block honoring any subpath); `skip` leaves the panel on a loopback port for you to front yourself. Every mode uses the panel's own pbkdf2 login, so the **Authentication** tab works throughout.

Unattended example (config via env):

```bash
sudo ROLE=master TLS_MODE=cloudflare CF_TOKEN=… PANEL_DOMAIN=panel.example.net \
     BASIC_USER=admin BASIC_PASS='…' \
     bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- bare-metal
```

The variables go **after** `sudo`, as above: sudo drops an environment set in front of it, and Ubuntu 26.04's sudo-rs
ignores `-E`. (The password this way is logged — see [Security](#security).)

**For a script that installs for you.** An install ends with status `0` when what it installed works, and `3` when it
is installed but not working: the panel did not start; or, when a result is asked for, the panel runs but did not
answer within the wait (a Docker panel may still be issuing its certificate), or the node's first sync did not reach
the panel. Set `SWG_RESULT_FILE` to the absolute path of a file that does not exist yet (a new one per run, e.g.
`/root/run-42/result.json`) to get the verdict as one JSON object, written as the installer's last act:
`{"v": 1, "ok": true, "why": "", "panel": {"up": true, "user": "…"}, "node": {"synced": true}}` — `panel` where a
panel was installed (`user` is the login in effect: a re-install keeps the one it had), `node` where a node's first
sync was checked. `synced` means the panel took a sync from the node (its key and its report); a panel that was busy
for the whole wait may not have answered it with the node's peers yet. The panel's address is the one you gave the
installer (it is in `install.conf`). **The exit status decides:** after `0` or `3` the file holds this run's verdict;
with any other status there is none. A path that already exists, or names a directory, or sits in a directory that
does not exist or cannot be written, is refused before anything is installed, and nothing at that path is ever removed.
A dry run writes none, and only an install writes it: a convert, an update and an uninstall refuse `SWG_RESULT_FILE`
before they change anything. No password is ever written there. The installers set their own `umask 022`, so a stricter one in the calling shell does not close the
installed files to the services.

**One panel per box.** If a panel of the *other* method is already running here (a Docker panel when you install bare-metal, or the reverse), the installer stops and asks: **abort** (default), **stop the other** (it is disabled / set to `restart=no` and left stopped — nothing is deleted, and `update.sh` leaves it stopped), or **keep both**. Two panels keep separate servers and settings and both answer at the same address, so the browser shows whichever replies. To *move* between methods, use `bootstrap.sh` with the other method — it converts. Unattended runs answer with `SWG_OTHER_PANEL=abort|stop|keep`; with neither a terminal nor that, the installer refuses.

## Adding a node

Nodes are managed entirely from the UI — the installer no longer asks about them.

1. **Nodes → Add node** — give it a name, the public IP/host clients dial, and a colour. You get a **one-time enrollment token** and the exact one-liner.
2. **On the entry server**, paste that one-liner — it fetches the repo and runs the node installer:
   ```bash
   sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" \
     -- node -key SECURE_NODE_KEY -host https://panel.example.net
   ```
   It installs the datapath tooling and starts `swg-noded` — it does **not** ask you to configure anything. Interfaces, turn-proxies, WDTT and csqtt servers are all created from the panel. Prefer Docker? The panel shows a `… -- docker node -key … -host …` command too.
3. Within a few seconds the node turns **online** in the Nodes screen.

**Adopting what the box already runs.** The node scans where wg/awg, WDTT and csqtt normally live — not only where *we* install them — and reports each interface or server install the panel did not create. They appear on the node's page as **candidate** cards with **Adopt** / **Ignore**:

- **wg/awg** — adopting reads the live device (keys, peers, port, subnet, MTU) and takes it over **add-only**: existing peers are imported, never wiped. On Docker, a `.conf` that only ever existed inside the container is reconstructed from the live device so it can be adopted at all.
- **WDTT** — the fork is identified from the running server process (not a UAPI socket), its subnet read off the live interface, and its **password store imported** as roster peers, so links already in circulation keep working. A **dormant** (stopped) install is discovered too, with whatever it can tell about itself, and **Adopt existing** takes a directory path directly for an install that was moved or renamed.
- **A server in another container** (AmneziaVPN) — invisible to every scan above, because it runs in its own network namespace with its config on a filesystem the node cannot see. Found instead by asking each foreign container directly (`docker exec … wg|awg show`), reported with its subnet, listen port and peers — named, when Amnezia's own client table is readable. **Take over** stops that container and stands the same server up natively, reusing its key, port, address and obfuscation params, so existing client configs keep working; the peers are imported by public key. It refuses, changing nothing, unless the interface is really running, its live key matches its config, and the name is free on the node — and if anything fails after the container is stopped, the node starts it again. Needs docker access: on a Docker node that means the socket is mounted (`TURN_MANAGE=panel`, the default).
- **csqtt** — scanned and adopted on its own path, like WDTT: the fork is read off the running server, its subnet off the live raw-TUN interface, and its password store imported as roster peers.
- **A WDTT or csqtt server in a container** — every fork ships a Docker install, and such a server's `-config-dir` is a path inside *its* filesystem, not the node's. Both the scan and the take-over resolve it through the server's own mount namespace (`/proc/<pid>/root`), so a box that has also run a fork on bare metal — where both sit at `/etc/wdtt` — cannot have the two attributed to each other: reading the wrong one would seed the adoption with the wrong identity and password store and break every client of both. Taking one over copies the identity and store from inside the container, then stops the **container** rather than only the process, the same way a systemd unit is disabled rather than killed — one set to `restart: unless-stopped` otherwise returns at once and holds the port. Needs docker access, as above.
- Ignored candidates are recorded and listed under **Settings → Interfaces**; one that later becomes managed drops off by itself.

Against a **self-signed** panel the installer **auto-pins the cert on first contact** (trust-on-first-use): the node stores its sha256 and checks it on every handshake, before the token is sent — so a man-in-the-middle can't impersonate the panel even without a CA. A **real-CA** panel is verified against the system trust store instead. Override with `TLS_VERIFY=yes|no` or an explicit `TLS_FINGERPRINT=<sha256-hex>`. If the panel later moves (host/port), a node **auto-re-points** to the new address — but only when it still presents the pinned/trusted cert. An **expired** real-CA certificate is never pinned as if it were self-signed (the node keeps verifying it and syncs once the panel is renewed). A pin that stops matching fails closed — the node cannot tell a renewed certificate from an impersonator's — and its log says what to do. **A re-install never takes a changed certificate on its own:** it decides whom the node trusts *before* it sends the node's token anywhere or changes anything — at a terminal it asks (Enter keeps the old pin), unattended it refuses; either way a refused run **stops there**, the box exactly as it was and serving its peers, the token sent nowhere. Accept the new certificate by answering `y`, or with `TLS_FINGERPRINT=<its sha256>` (`TLS_VERIFY=yes` when a public CA vouches for it — such a certificate is then verified, not pinned, since its CA re-issues it every few months). Every installer, updater, converter and uninstaller call that carries the node token checks the panel on the very connection it sends on — the pin, or the CA — exactly as the node does.

**Ports to open on a node**, beyond those of the interfaces and servers you create on it: **UDP 42821–42899** if it runs a dial-in exit (the router connects in; the panel draws the port from this range unless you type one), and **TCP and UDP 20000–29999** if torrents leave by its own address (each WireGuard / AmneziaWG device's incoming torrent port is forwarded from there). A provider or host firewall that keeps them closed fails quietly: the router never connects, and no peer reaches a seeding device. On NixOS the dial-in range goes in `services.swg-node.udpPortRanges` ([NixOS README, step 6](nix/README.md#step-6--open-the-udp-ports)).

A csqtt server (2.6.1 and newer) whose devices get their call **From the server** also takes that request through DNS, for a network
that lets nothing else through: open **UDP 53** at the hosting provider. The server's window says whether requests arrive, and
**Backup way through DNS** there switches it off. Port 53 stays whose it is: one nft table of the node's own, `ip swg_dns`, leads only the
names of such a request (below `_acme-challenge.<the address with dashes>.sslip.io`) to UDP 5453, where csqtt listens, and one iptables rule lets
in what the table led there. MRTT's DNS tunnel, or a DNS server of yours, keeps running on port 53. Whoever runs the network's DNS sees the
server's address in the name, and so does `sslip.io`, the public service that leads such a name to the server. On a Docker node with bridge networking publish the port at the server's own address, `<server address>:53:53/udp`: without the address it collides with the host's own resolver, and the container does not start. A firewall you wrote yourself in nftables needs one rule more in its input chain: `udp dport 5453 ct status dnat accept`.

**firewalld:** open these ports there yourself, the panel's own port, those of your interfaces and servers, and with
several servers those of the links between them (UDP from 9999 up, one a link) included
(`firewall-cmd --permanent --add-port=51820/udp`, then `--reload`): the installer opens ports only in ufw. The devices' way out needs
nothing from you: the node adds a firewalld policy of its own, `swg-fwd`, which lets its VPN subnets through and opens no port of the
server. It needs firewalld 0.9 or newer. Loading it takes one firewalld reload, and the node skips that while firewalld or iptables holds
rules a reload would drop; the server's page then says what to do. "Relay" stays off on a server with firewalld. Going back to a version
before 1.8.14 leaves the policy in place; `firewall-cmd --permanent --delete-policy=swg-fwd` removes it at the next `--reload`.

**Per-node actions:** **Edit** (endpoint/colour — the endpoint goes into client configs), **Rotate token** (the old one stops working immediately; re-enroll), **Remove** (revokes the token and unassigns the node).

## Failover nodes

A **failover node** is a second server that is a live, read-only mirror of one node: the same interfaces with the same
private keys, ports, subnets and AmneziaWG parameters, its WDTT servers with the same identity, its csqtt servers, its turn
proxies with the wrap key their clients hold, and every peer. A client config cannot tell the two apart, so the failover
is a DNS change: point the node's domain at the failover node and each device reconnects there — a WDTT or csqtt client
too, since the call relay dials the address the client hands it. Nobody re-imports, and the panel does not have to be up.

**Before you add one.** Every interface's key and every WDTT server's identity must be in the **Encryption Vault** (it is
sealed on the node's next sync once the vault is set up), and what clients dial should be a **domain** with a short TTL
(60 s): an interface's endpoint, a WDTT or csqtt server's or a turn proxy's Listen address. Anything clients reach by IP
can only fail over after a re-import, and the preview says which.

1. The node's page → the shield, **Add failover node** → read the preview: what is refused, what is only worth knowing (the
   UDP ports to open on the spare's firewall, an IP endpoint, a domain that does not point at the node, interfaces pinned to
   its own addresses, the exits it needs its own config for). The panel cannot see a host firewall: open those ports, and the mesh band, on the
   spare yourself.
2. Give it a name and run the install command on the spare server, as for any node.
3. If the panel asks, **Unlock vault**: this browser re-seals each interface key and WDTT identity to the spare; the panel
   never sees one.
   Both members then show **Failover · Ready**.
4. Do the drill once: point a throwaway hostname at the spare, change only that on one test device, connect. "Ready" cannot
   prove the provider's firewall lets clients in.

**Both serve at once.** A client gets the primary's routing on either box at any moment, so the hours a DNS change takes
to settle — both ways — never matter. A server the pair routes through sends each reply back the way its connection came
(it and both members need this version; otherwise the pair keeps routing through the member that is serving). A connection that starts outside —
a forwarded torrent port, another node reaching a device — reaches the member that is serving.

**Exits.** The failover node holds every exit the primary's routing uses, with its backups and kill-switch: a WARP exit
registers its own account there, a SOCKS5 proxy is copied, and a provider's profile or a dial-in exit — one config cannot
serve two servers — is created empty and reads *needs attention* on both pages until you fill in the failover node's own,
on its exits list. Until then it carries nothing there: its traffic leaves another way, and a torrent route set through it is blocked. A WARP exit over
MASQUE needs the failover node on 1.8.12 too; the panel refuses one until then.

**When the node goes down**, its page and the failover node's say *"Point its domain at …"*, with the address. Point it
back when the node returns; nothing else changes. To automate the repoint, the `node.offline` webhook carries the node id.

**The failover node is read-only.** Change settings on the node it mirrors; they follow, and its speed and volume limits
are enforced there too. Its own box stays its own: name, address, mesh, datapath, Update, Check, its connection cards.
The **Failover** panel on both pages shows who is serving and each copy that is not ready — an interface, a WDTT or csqtt
server, a turn proxy — worded with what to do: *Unlock vault* when keys are waiting, *Re-sync* when the copy runs an old key
or subnet (it deletes that copy and builds it again; it works while the primary is down, which is when an old copy
matters). The mirror never removes a turn proxy: one the failover node runs and the primary does not (its own, or one the
primary dropped) is listed there with a *Remove*. Its WDTT and csqtt servers run the build the primary runs; its turn
proxies update from the updates list, as the primary's do.

**Detach** (on the failover node's page): **Keep the devices on** the primary removes the copies and leaves an ordinary
node (refused while the primary is not reporting: it would delete the only running copy); **Move the devices to** the
failover node makes it an ordinary node holding them, for every interface and WDTT or csqtt server it runs as the
primary's, and drops them on the primary. Either way its turn proxies stay; remove the ones nothing needs on its page. Client configs stay byte-identical. An interface it has no usable copy of stays on the primary with its
peers, and the sheet names it first. Removing the primary moves its peers the same way; to remove it with its peers on
purpose, detach first, keeping them there.

**What it does not do:** clients still reconnect (a connected tunnel keeps dialling the old address until it restarts);
one failover node per node, no shared spare; a WDTT or csqtt device can get another tunnel address there (the server
hands it out; nothing on the device changes); a node others cascade *through* is not covered; it is a mirror, not a backup — deleting on the primary deletes on the failover node. Transfer is refused until
detached.

## Managing peers

A **peer** is one identity (a keypair + IP + PSK) that can be deployed to several nodes at once for redundancy. Each deployment has its own config, dialling its own node and marked **Primary** or **Backup**: a device switches by switching configs. To have a second server take over with no new config at all, see [Failover nodes](#failover-nodes).

- **New device** — pick the interface and one or more nodes, optionally a name. The panel allocates a free IP; your browser generates the keypair and PSK and builds the config(s). You are shown the **config + QR once** — the private key is never stored. The QR is large and tap-to-fullscreen for easy phone scanning.
- **Assign / unassign** — deploying the same identity to more nodes just adds its public key + PSK there; the device gets one more config, for that node.
- **Copy to another server** — from a peer's page, copy it to a server it isn't on yet. It reuses the same key + PSK but gets a **fresh IP** from that server's subnet (a distinct tunnel sharing the identity). Needs the client private key, so it works when `store_configs` is on or right after the peer was created.
- **Remove** — drops the peer from the roster; every node it lived on removes it on the next sync.

Live status (online, partial, dangling, …) is computed every refresh from the nodes' snapshots — a peer stays "online" while one replica is briefly unreachable. Each deployment also shows its **transport** — **direct** or **via turn-proxy** (inferred when the client's observed endpoint matches a node's turn-proxy) — and, where a turn-proxy is present, the proxy endpoint + **wrap key** to set up the vk-turn-proxy client app.

**WDTT peers** — a peer on a WDTT interface holds a **password** instead of a keypair (the panel owns it; the server never mints its own). Everything else is the same object: assign, block, expire, rotate and delete work identically, and **Rotate all keys** on a user re-keys their wg/awg peers and re-issues their WDTT passwords in one action.

**Authentication** — change the panel username/password under the **Authentication** tab; it takes effect immediately (you're asked to sign in again). Resetting it leaves the encryption vault intact — the recovery key is what restores access to escrowed keys.

## Networks, device access and groups

**Networks behind a device.** A peer can front up to 8 IPv4 networks (its **Networks** window) — an office LAN
behind a router, a home network behind a Raspberry Pi. The panel lowers them onto every node the peer is deployed
to as extra `allowed_ips` members after the peer's own `/32`. The node refuses a prefix that overlaps its own
addresses, an interface or mesh subnet, or the path to its gateway, the panel and its resolvers — checked from its
own kernel, and taken back if a route it installed moved any of them — and a node that does not report those
dependencies is sent no network at all. The panel refuses one that overlaps a tunnel subnet of another node: the rule for that subnet would win. An accepted network is routed into the tunnel and added to every forward,
smart-routing and kill-switch table, so clients reach it whatever their interface's egress. One device carries a
given prefix per node (the earliest-created wins; the other is shown as inert with the reason), and a blocked or
expired device carries nothing. **Test** asks the node to probe an address on the network through the device. On a
Force-DNS node, DNS to a server on a carried network is exempted from the redirect. A device sends back only its own
interface's subnet, so the node translates the clients of its other interfaces to its address on the device's interface
(one `MASQUERADE` rule per network, `swg-net-snat:` in `nat POSTROUTING`); the device's own interface is not translated,
and who may reach the network is decided before the translation.

**Behind a csqtt or WDTT device** the same window works, when its server carries networks: csqtt 2.6.1, and swgPanel's own builds of qWDTT
(1.5.1-3), TARVIS (22-3) and ildarmaga (1.5.0-6, WireGuard only) or newer. MRTT, amurcanov and xxCipherX cannot. There is no `allowed_ips` to add to:
the node gives the server the networks it has accepted, the server says in `networks.json` beside its store which it holds, and only those are
routed. csqtt also says which router carries them. A phone never does; csq-socks 1.3.0 on an OpenWrt router does once its owner has allowed it with
`csq-socks set -networks on`, and it then opens exactly the networks named here. On an older server or node the networks are kept and the window
says what to update. A network that a WireGuard device lists too stays with the WireGuard device, whichever is older. A route added by hand
into the tunnel of such a server, to a network no device carries, is removed: name the network in the device's window instead.

**A port of the server that leads to a device.** **Open ports**, in a device's window, opens a TCP or
UDP port of one of its nodes and sends each connection to the device, or to an address in a network behind it. The visitor
needs no VPN; the port lets in the IPv4 addresses you list, or anyone. The node does it with one nft table, `ip swg_portfwd`
(`nat` `dnat` and `masquerade`, one conntrack mark bit), and one `ip rule` at 6879 that sends the replies out by the main
table. The visitor always appears as the node's address on the device's interface, so the answers come back through the
tunnel as long as the device's config routes that interface's own network (its `AllowedIPs`). A csqtt or WDTT device gets its
address from its server when it connects, and its port opens then; when one link is on several devices, the port leads to the
one that has that address. A port that a program or a
container on the node already holds stays theirs and is reported as taken; once it is free, the port opens within a minute. A
forward written by hand in nftables or firewalld is not noticed. Ports of swgPanel itself can't be opened at all, whether
their program is running or not: the panel's own, the subscription page's, port 80 unless the panel's certificate is
self-signed or Cloudflare's own 15-year one, UDP ports of interfaces and of turn and csqtt servers, 20000–29999 (torrents) and 53. Where nginx or another
proxy stands in front of the panel, its port is reported as taken like any other program's. Closing a port, blocking the
device or its expiry ends the connections open through it. With an exit whose kill switch is on, an interface's ports don't
answer while that exit is down. **Private** doesn't close a device's open ports. A device handed to another user keeps them.
After the server restarts, its ports open again once it has reached its panel; a device that was sending nothing at that
moment can take about two minutes more to reconnect, and one without a keepalive is reached only once it sends something. The
port opens on the node's default-route interface only, at that interface's own addresses: a client of the VPN does not reach
it by the node's public address, and an address the node has elsewhere (on the loopback, a dummy interface or a second card) does
not answer. Where clients dial one on a second card, the window gives the default-route interface's address instead and names the
other as not answering; it does not look up a host name, and an address on the loopback it names only where the default-route
interface has a public one itself. A hosting provider's own firewall has to be opened there. A failover node opens the same ports. One
port a row, IPv4 only, up to 16 a device; a node in Docker without host networking, and one older than 1.8.14, cannot open
any.

**Who reaches a network.** Without a share, everyone on the node. With one, only the device's owner and the users
and groups it names, each until a date or for good. The node enforces it with one nft table, `inet swg_share`, in
prerouting; dates are kernel timeouts, so a grant lapses on time even with the panel unreachable. A node too old to
enforce a share carries that network for nobody. A WDTT or csqtt deployment counts as a source only where the build
the node **reports** is listed in `KEYLESS_SHARE_BUILDS` for that path — it must drop a spoofed source, keep each
address with one password at a time and report it with that password, and cut a revoked password's live session. The networks
behind such a device count on every build that carries them: it takes them only from the device they belong to.

**A node's own local network.** A client's traffic to the private network a node sits on (RFC 1918 or CGNAT) leaves
by the node's own card, so clients reach it by default. The node's page shows it; closing it loads `inet swg_lan`, a drop
from every client tunnel and mesh link to those networks. **Settings → Network** hides and closes it on every node.

**Who can reach a device.** Every interface, WDTT instance and csqtt instance has a level: **Everyone on this node**,
**Same user and their groups** (the default, and what an interface with no stored level gets), or **Nobody**. The
sync reply carries zones of device addresses and the sources allowed to open connections to them; the node enforces
them with `inet swg_reach` in prerouting, where an unlisted address of a protected subnet reaches nobody and replies always
pass, and reports per-interface drop counters. A peer marked **Private** is reachable only by its owner's other
devices, and its networks by its owner alone. A node that does not report the capability enforces nothing and the
interface reads **not enforced**. Internet access is not affected; a device at **Same user and their groups** or
**Nobody** is never reached from another node; and a proxy on the node itself connects as the node, so no level
applies to it.

**Groups.** The roster's top-level `groups` (`{id: {name, users}}`) is managed under **Users → Groups** or from a
user's sheet. The panel expands a group to its members wherever a share or a device-access zone is planned, so nodes
only ever receive per-device elements.

**Forward or Relay on a smart-routing leg.** Relay eligibility is decided per (interface, leg): a whole-interface
cascade is one instance, `<iface>`, and each peer node a smart-routing interface sends destinations to is another,
`<iface>.<peer>`, whose divert matches that leg's routing mark. An exit group is one instance too, `<iface>.<group id>`,
relayed when any of its members' links is on Relay. The divert takes only a new TCP connection whose
destination the kernel routes into a mesh link, and a watchdog removes it whenever the relay cannot be proven to be
accepting what it is handed. Every relay on a node shares one CPU-capped slice.

**Mesh links.** **Settings → Mesh → Mesh links** decides which node pairs get a link. A **full mesh** links every
pair: every leg is measured and a newly chosen forward target works at once, and each node carries one AmneziaWG
interface, one `/31` and one UDP port per other node. **On demand** links only the pairs a forward or a smart rule's
exit routes over (plus a link the operator configured — relay, dial address), creates a link in the same sync that
plans the traffic over it (the entry node creates the interface before it routes, so the interface's traffic is held
until the link is up, typically 10–15 s, rather than sent out directly — only a link the node fails to create lets it
out, as a failed rebuild already can), and removes a link nothing has used for an hour.
**Auto**, the default, is a full mesh up to 30 nodes and on demand above. A mesh subnet — per node or the panel's —
must be an IPv4 range of `/31` or larger, and a node's own must hold the links it anchors (every link takes its `/31`
from the pool of the pair's smaller node id); a pool that runs out is reported on that node, naming the peers it
cannot link.

## Subscriptions & access control

**Subscriptions (`swg-sub`)** — a separate, public-facing, **read-only** surface that serves each user a personal page at `https://sub.<domain>/<token>#<unlock-key>` with their config + QR for **every** node they're on: **WireGuard**, **AmneziaWG**, and each **TURN-PROXY fork** they're assigned (WINGS-N, hackdiaz, anton48, …), plus a FreeTurn VK-call-link field, protocol/relay badges, light/dark, RU/EN, and copy / download / share. **WDTT** peers appear in the same turn group with their import link (or QR, for the apps that scan one) and a per-OS **get the app** row resolved from the client you set as that fork's default. **Off by default** — enable it in **Settings → Subscriptions**.

- **Key custody.** The per-user **unlock key rides in the URL `#fragment`** — never sent to the server. The panel stores only **ciphertext** (encrypted config blobs) plus a public token map (`subs/users.json` = `{token_sha}`); the SK-wrapped unlock keys sit in a separate `subs/escrow.json` the sub surface can't read. A compromise of the internet-facing page yields no device's private key, only ciphertext (this is why plaintext `store_configs` was dropped).
- **Isolation.** `swg-sub` is its own process/container running as a dedicated low-privilege user: it mounts panel state `:ro` and **masks** every secret it must never open (`auth`, `panel-settings.json`, `subs/vault.json`, `subs/escrow.json`, the TLS key) with `/dev/null` + `tmpfs`. No login, write, or node code.
- > **Upgrading a Docker panel from before 1.2.12-beta?** The `swg-sub` service entered `docker-compose.yml` in that release, and **an update never restages the compose file** — so an older Docker panel keeps a compose with no `swg-sub` and Settings → Subscriptions has nothing to bind. Re-run the Docker installer (it re-copies `docker-compose.yml`) or paste the `swg-sub` block in by hand. An update now *tells* you when your compose is older than the release and names what is missing. On bare-metal, `update.sh`'s `ensure_sub_server` installs it for you.

**Serving.** Config mirrors to `subs/serve.json` (`enabled`, `serve.{host,port,tls_mode,cert_path,key_path}`, languages). `swg-sub` terminates its own TLS — its own Let's Encrypt cert for `sub.<domain>`, an explicit cert path, or `reverse-proxy` mode (plain HTTP behind your proxy). Docker: the `swg-sub` container (`:8444`, front with your reverse proxy / Cloudflare). Bare-metal: the `swg-sub` systemd service.

**Suspend / block access** — a declarative `disabled` flag on a **user** or on a single **peer** (there is no per-node variant: blocking a peer drops it from every node it is deployed on). Flip it and the next node reconcile **removes the peer** (tunnels drop) *and* **suspends the subscription** (the page goes dark) — but `token_sha` and keys are kept, so unblocking is instant: the peer is re-added and the page restored with **no re-issued keys**.

## Docker

**One-liners** — install Docker if missing, stage `docker-compose.yml` + `.env` under `/opt/swg-panel-docker`, bring up a profile, and **prompt for what they need**. Same two entry points as bare-metal:

**Panel** — Step 1 asks the role, exactly like bare-metal: **master** (panel + this box also runs WG/AWG as a co-located node container, auto-enrolled in one pass) or **host** (panel only). `master` is the default.

```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- docker
```

**Node** — a separate entry server; asks for the panel URL + the key from **Nodes → Add node** (this is how the `host` role's nodes are deployed)

```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- docker node
```

Flags skip the prompts (the panel's enroll command uses them): `-role master|host`, `-user`, `-pass`, `-domain`, `-base`, `-port`, `-tls`, `-email`, `-cf-token`, `-cf-origin`, `-key`, `-host`, `-endpoint`, `-iface`, `-ifaces`, `-net host|bridge`, `--build` — e.g. `… -- docker node -key NODE_KEY -host https://panel.example.net`.

**Or by hand** — one compose file, three profiles named after the roles. The `host` and `master` profiles bring up `swg-panel` **and** `swg-sub` (same image, port `8444`, idle until you enable subscriptions); `node` and `master` bring up `swg-node`.

**Panel + a local node** (role `master`)

```bash
docker compose --profile master up -d
```

**Panel only** (role `host`)

```bash
docker compose --profile host up -d
```

**Entry server only** (role `node`)

```bash
docker compose --profile node up -d
```

By hand the `master` profile does **not** auto-enroll the local node — add it in **Nodes → Add node**, set `NODE_TOKEN`, and point it at the panel's service name (`PANEL_URL=https://swg-panel:8443`). The `master` *installer role* does all of that for you. (`host-node` still works as an alias of `master` for older setups.)

Configure via `.env`:

- **Panel:** `PANEL_PASSWORD` (required), `PANEL_USER`, `PANEL_DOMAIN`, `PANEL_BASE` (optional subpath, e.g. `/swg`), `PANEL_PORT`, `CONSOLE_PORT` / `CONSOLE_BIND` (the operator console's own port when you move it off the public one — published on loopback by default, so you reach it over an SSH tunnel and nothing new is exposed; it stays inert until you switch the console over in the panel), and `TLS` — `letsencrypt` · `letsencrypt-ip` · `cloudflare` · `cf15` · `selfsigned` · `none`, issued in-container by the bundled `acme.sh` exactly like bare-metal (set `CF_TOKEN` / `CF_ORIGIN_TOKEN` as the chosen mode needs; `ACME_EMAIL` is optional — Let's Encrypt needs no account address, and no installer asks for one; see [TLS](#installing-the-panel)).
- **Node:** `PANEL_URL` (for a `master` on bridge use `https://swg-panel:8443`; host networking uses loopback), `NODE_TOKEN` (from the Nodes screen), `NODE_ENDPOINT`, `NODE_IFACE` / `NODE_IFACES`, `NODE_LISTEN_PORT`, `NODE_ADDRESS`, `NODE_MTU`, `NODE_PLAIN_WG`, `NODE_NET` (`host` · `bridge`), `TLS_VERIFY`, `TLS_FINGERPRINT`, `DNS`, and `SWG_NODE_SECCOMP=unconfined` (only on a node that runs **csqtt** — its `io_uring` dataplane is blocked by Docker's default seccomp profile).
- **Subscriptions:** the `swg-sub` container runs from the same `swg-panel` image under the `host`/`master` profiles — `SUB_PORT` (host port, default `8444`), `SUB_DOMAIN`, `SUB_BIND`, `SUB_TRUST_XFF`. It stays idle until you enable subscriptions in the panel.
- **Both:** `PULL_POLICY` (`missing` default; `always` re-pulls `:latest`), `PANEL_BIND` (`127.0.0.1` to keep the panel behind your own reverse proxy).

**Networking** — the installer puts the node on **`network_mode: host`** by default (`NODE_NET=host`), so every interface UDP port — **including interfaces you later create from the panel** — is reachable with no per-port mapping, and throughput is better (no `docker-proxy`). On a `master` the node reaches the co-located panel over loopback. Choose **`bridge`** to isolate the node's network namespace instead; then each interface's `ListenPort` must be **published** in `docker-compose.yml` (the panel flags this and prints the exact line when you create an interface on a bridge node). The node reports its mode to the panel so the guidance only shows where it's needed.

**Two images** (pulled prebuilt from GHCR by default; `--build` builds them locally). `swg-panel` is pure Python + the bundled `acme.sh`. `swg-node` carries the userspace **`amneziawg-go`** datapath + `awg` tools (a container can't load the host kernel module) and needs `NET_ADMIN` + `/dev/net/tun`. It comes up with **no interface by default** — you add them from the panel (Interfaces → Load new interface). Set `NODE_IFACE` for one bootstrap interface (AmneziaWG 2.0; `NODE_PLAIN_WG=yes` for plain WG), `NODE_IFACES` for several (`name:port:addr[:proto[:endpoint]],…`), or mount your own confs under `/etc/swg-node/*.conf`. Panel-created interfaces persist across `up -d` (the conf dir is a volume). Masquerade is automatic. For best throughput, prefer a **bare-metal** node with the kernel module. With turn-proxy management enabled, `swg-noded` runs each proxy as a sibling `swg-turn-*` container (host network, `--restart unless-stopped`) over the mounted Docker socket — editing one just recreates the container, no host systemd.

Prebuilt images: `ghcr.io/sanityprotocol/swg-panel` and `ghcr.io/sanityprotocol/swg-node`.

**Re-running an installer is safe** — it detects an existing install, keeps your `.env` + `./data` (token, login, certificate, interfaces), and offers the current values as defaults; the wg/awg and turn-proxy steps show what's already there and let you add more. To start fresh, run the uninstaller first. (Docker: re-apply with `PULL_POLICY=always … bootstrap.sh docker host|node` so the new image + compose land.) **One exception, on Docker:** re-running restages `docker-compose.yml` from the release, and the only per-interface UDP ports it publishes are the bootstrap one — so if you run the node on **bridge** networking and published extra ports by hand, re-add those lines afterwards. Host networking (the default) publishes nothing per interface and is unaffected.

## Converting between bare-metal and Docker

Switch a box's **method** in place: re-run the installer asking for the *other* method, and it offers **convert · keep · abort**.

Run the same one-liner with the other method. **To bare-metal** — a bare role word means bare-metal:

```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- master
```

**To Docker** — prefix the role with `docker`:

```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- docker master
```

A convert **keeps everything** — the panel's URL, login, roster, nodes and TLS cert, and (for a `master`) the local node's token, interfaces and turn-proxies. It is **copy-first**: the new method is staged in full *before* the old one is torn down, so the only downtime is the few seconds of the atomic switch — nodes self-heal on their next sync.

**Roles convert independently.** Converting a `master` first asks whether to move the whole box or just one half — **whole master** (panel + node, the default), **just the host** (only the panel), or **just the node** (only the node). A split leaves a **mixed-method box** (e.g. a Docker panel with a bare-metal node) that you manage in two places — handy for moving a node onto the kernel datapath while the panel stays on Docker.

**Interfaces and turn-proxies migrate in the node stage.** As the node converts it lists the wg/awg interfaces and turn-proxy servers it manages and asks **“Transfer these … into the … node? (Y/n)”** for each set; keys, ports and endpoints carry over (copy-first), and the originals keep serving until the switch. Decline to leave them on the old method and start the new node empty. Both directions behave the same.

**Live status.** The panel header — and the node tile, for a node or master — shows **converting → converted** as it runs (the *converting* tag the moment you confirm, *converted* with the final summary), so you can watch a convert from the console.

> For nodes, **docker → bare-metal** is preferred — the host kernel module out-performs the container's userspace `amneziawg-go`. A node split off a co-located Docker master is automatically pointed at the panel's loopback port, since the compose DNS name isn't reachable from outside the container network.

## Configuration reference

**Panel — `/etc/swg-panel/fleet.json`**:

```json
{
  "roster_path":   "/var/lib/swg-panel/users.json",
  "nodes_path":    "/var/lib/swg-panel/nodes.json",
  "stats_dir":     "/var/www/wgstats",
  "store_configs": "encrypted",
  "config_dir":    "/var/lib/swg-panel/configs",
  "node_interval": 5
}
```

`store_configs` is `"encrypted"` (the default) or `"off"`.

- **`encrypted`** — each client config is stored as a blob your browser sealed with your **encryption key**, so QR codes and downloads stay available any time you're signed in, and the server itself cannot read a private key. Set the key up under **Settings → Client configs**; subscriptions require it.
- **`off`** — nothing kept. The panel stores only the public key, IP and PSK, and each config's QR is shown once at creation. The panel flags when it's off (existing peers then need a one-time key rotation to re-capture a config).

This is the **legacy default** only: once you touch the setting in the UI it lives in `panel-settings.json` and that wins. The old booleans still resolve — `true` → `encrypted`, `false` → `off` — and the plaintext write path is gone, so "stored" now always means encrypted.

**Node — `/etc/swg-agent/config.json`**:

```json
{
  "interfaces": { "awg0": { "cmd": ["awg"], "conf": "/etc/amnezia/amneziawg/awg0.conf" } },
  "endpoint_host": "203.0.113.7",
  "dns": ["1.1.1.1"],
  "panel": { "url": "https://panel.example.net", "token": "…", "verify": false },
  "node":  { "interval": 5, "agent": "/opt/swg-agent/swg-agent", "sudo": false }
}
```

A node can serve several interfaces — list them all under `interfaces`; each peer is applied to the one it belongs to. Set `panel.verify: true` for a real cert, or add `panel.fingerprint: "<sha256-hex>"` to pin a self-signed one.

## Operations

- **Logs:** `swg-logs panel -f` (panel), `swg-logs noded -f` (node), `swg-logs turn <name>`, `swg-logs` for everything — swg writes into journals of its own (`swg-panel`, `swg-node`), each held to the disk budget set in Settings → Logs, so plain `journalctl -u swg-noded` shows only systemd's start/stop lines (and on Debian with rsyslog, swg's lines no longer reach /var/log/syslog). Other options go to journalctl. Docker: `docker compose logs -f`.
- **Live logs in the panel:** Settings → Logs shows any servers' and sources' lines as one stream, merged by time, with level filters, search, Pause and Download; the node page opens it on that node. Nothing is read on a node unless a viewer is open — the node follows its journal only while asked, and stops within ~20 s after.
- **Logs over a time range:** Settings → Logs → *Time range…* makes one file of the viewer's servers, sources and levels over the last 15 min to 7 days or a custom window — merged by time, a header saying what is missing and why, keys and tokens masked by default. Each server reads its share (50 MB divided between them; over it, the newest part) once, at low priority, only when asked.
- **Rotate a node's token:** Nodes → ⋯ → Rotate token, then re-run the install command (or update the node's `config.json`).
- **Remove a node:** Nodes → Remove. Stop `swg-noded` on the box itself to take it offline.
- **Back up:** Settings → Backup saves one file with the panel's whole state (roster, nodes, settings, subscriptions, the encrypted vault, saved configs, traffic history), with a password on it by default; the panel also keeps its last seven nightly copies on its own disk. `users.json` + `nodes.json` alone are not enough. Restoring, on the page or from a terminal (`swg-panel-server restore <file>`), and moving nodes to a new panel address (`bootstrap.sh panel-address <url>`): [README → Backups](README.md#backups).
- **Automatic backups + self-repair:** every write to a critical state file (`users.json`, `nodes.json`, `panel-settings.json`) also drops a timestamped copy beside it — `users.json.bak.<epoch>` — and prunes to the **last 8**. On startup the loader validates each primary and, if one is corrupt/empty (bad shutdown, full disk), **automatically restores the newest good backup** — no operator action. So a backup exists after *every change*, not on a schedule. With **no** good backup the panel does not start over such a file and never writes it: `systemctl status swg-panel-server` (Docker: `docker logs swg-panel`) names the file and the fix, and the panel starts once it is fixed. (Off-box copies are still recommended for whole-host loss.)
- **Update:** `sudo bash -c "$(curl -fsSL …/bootstrap.sh)" -- update` (or `./update.sh`). Pulls the latest code, auto-detects what's installed (bare-metal panel/node and/or Docker), refreshes the binaries/SPA, and restarts — config + state are preserved. `--dry-run` previews, `-y`/`--yes` takes every available upgrade unprompted, `-f`/`--force` re-applies components already on the latest version. The installed version is stamped in each component's `VERSION` file (repo: [`VERSION`](VERSION)).
- **Re-install keeps data:** re-running *any* installer on a box detects the existing install and preserves everything (login, cert, roster, nodes, node token, interfaces, turn-proxies), offering current values as defaults — safe after an interrupted run or to change an option. To start clean, uninstall first.
- **Recover a node's identity:** a re-installed or converted node persists its enrollment identity to `/var/lib/swg-recovery`, so it can rejoin **without re-enrolling**. Open that menu directly with `sudo bash -c "$(curl -fsSL …/bootstrap.sh)" -- recovery` (works even on a box that still has a live node — e.g. to reattach a leftover token after a rebuild).
- **Move the panel:** change its host/port and **pinned nodes auto-re-point** on their next sync — as long as the new address still presents their trusted cert — so a panel migration needs no per-node re-enroll.
- **Uninstall:** `sudo bash -c "$(curl -fsSL …/bootstrap.sh)" -- uninstall` (or `./uninstall.sh`). Lists every installed component — the panel, a bare-metal node, the Docker panel and node containers, AmneziaWG, WireGuard, and **each** turn-proxy server — then loops through and asks to uninstall or keep each one. Nothing is removed without a yes; can keep the roster / node store / Docker data dir for a reinstall. `--yes` removes everything, `--dry-run` previews.

## External API & Integrations

A **read-only** REST + Prometheus surface plus outbound **webhooks**, for wiring the panel into external monitoring and automation — Grafana, Uptime Kuma, Prometheus, Terraform/Ansible, or your own scripts. It exposes state the panel already collects from node syncs; it **never changes the fleet**.

- **Read-only.** No token is accepted on any mutating endpoint — a leaked token can observe, never modify.
- **It follows the panel, not the fleet.** If you turn on private panel access (**Settings → Panel access**), `/api/v1/*` and `/metrics` move onto the tunnelled address with it — the address your nodes dial then answers node routes (and the CSQTT app's and the control API's) only and 404s both. Point your scrapers through the tunnel, not at the fleet address.
- **Panel-only.** Nodes are untouched; they sync exactly as before. The API is served from the same in-memory snapshots + roster the panel already keeps — no extra load on nodes, no change to the sync loop.
- **Cheap.** Off the SPA's poll path; the whole-fleet view is cached ~3s and shared by every endpoint and scrape, so an aggressive Prometheus/Grafana setup can't degrade the panel.

Enable it in **Settings → Integrations**: mint a token (shown once), optionally add webhooks.

**The CSQTT app** is added there too (**Apps**), with a one-time code: **Nodes → Add node → Code for the app**, or `sudo swg-app-code` on the panel's own server (Docker: `docker exec swg-panel swg-app-code`). It gets an access of its own, not an API token: it can add a node, create, restart and delete a CSQTT server on it, make its own device there and hand that server its VK or Dion sign-in, and nothing else; the External API switch does not affect it, and **Revoke** ends it. Its routes: [API.md](API.md#the-csqtt-apps-api).

**Authentication.** Every endpoint except the liveness probes needs a token, sent one of three ways:

| where | how to send it | when to use it |
|---|---|---|
| header | `Authorization: Bearer <token>` | the default |
| header | `X-API-Key: <token>` | tools that reserve `Authorization` for their own auth |
| query | `?token=<token>` | tools that cannot set a header at all |

Tokens are minted in the UI (`swgp_…`); only a SHA-256 hash is stored. An admin session cookie also authenticates (so the settings page can preview). Turning the API **off** rejects all tokens immediately. `GET /healthz` and `GET /api/v1/health` are unauthenticated liveness probes and expose no secrets.

**Endpoints:**

| endpoint | auth | what it returns |
|---|---|---|
| `GET /healthz` | no | plain-text `ok` for uptime probes / load balancers |
| `GET /api/v1/health` | no | liveness + coarse node/peer counts + version |
| `GET /api/v1/servers` | yes | every node with status + counts + throughput (mesh links excluded) |
| `GET /api/v1/servers/{id}` | yes | one server by **id or name** (same shape as a `/servers` element) |
| `GET /api/v1/servers/{id}/peers` | yes | peers observed on that node, with last-handshake timing, roster-enriched |
| `GET /api/v1/peers` | yes | roster-wide peer identities with per-target presence |
| `GET /api/v1/summary` | yes | fleet totals + aggregate throughput |
| `GET /metrics` | yes | Prometheus text exposition (`v0.0.4`) |

**Prometheus metrics** — **per-node cardinality only** (never per-peer, which would explode the series count; peer detail lives in the JSON API):

| metric | type | labels | meaning |
|---|---|---|---|
| `swg_panel_up` | gauge | — | 1 whenever the panel answers |
| `swg_panel_build_info` | gauge | `version` | build info (value 1) |
| `swg_nodes_total` / `swg_nodes_online` | gauge | — | fleet node counts |
| `swg_peers_total` / `swg_peers_online` | gauge | — | fleet peer counts |
| `swg_fleet_rx_bytes_per_second` / `…_tx_…` | gauge | — | fleet aggregate throughput |
| `swg_node_up` | gauge | `node`,`name` | 1 online / 0 offline |
| `swg_node_peers` / `swg_node_peers_online` | gauge | `node`,`name` | per-node peer counts |
| `swg_node_rx_bytes_per_second` / `…_tx_…` | gauge | `node`,`name` | per-node throughput |
| `swg_node_last_seen_timestamp_seconds` | gauge | `node`,`name` | last sync (unix) |
| `swg_node_cpu_percent` / `_memory_percent` / `_disk_percent` | gauge | `node`,`name` | host health |
| `swg_node_cpu_max_percent` | gauge | `node`,`name` | busiest single logical CPU |
| `swg_node_cpu_saturated_cores` | gauge | `node`,`name` | logical CPUs at or above 90% |
| `swg_node_cpu_iowait_percent` | gauge | `node`,`name` | time waiting on I/O — **not** CPU |
| `swg_node_uptime_seconds` | gauge | `node`,`name` | host uptime |

**Webhooks.** The panel POSTs a signed JSON body to each configured URL when a subscribed event fires: `peer.added`, `peer.removed`, `node.online`, `node.offline`.

```json
{ "event": "node.offline", "ts": 1783620181,
  "data": { "id": "1b8e0bcb0b4c", "name": "moscow-1", "last_seen": 1783620090 } }
```

Every delivery carries a signature header so you can verify it came from the panel:

```http
X-SWG-Signature: sha256=<hex HMAC-SHA256(secret, raw_body)>
```

The secret is generated when you add the webhook (shown once). Delivery is best-effort with one retry; node online/offline is derived from sync staleness, so `node.offline` fires when a node misses syncs past the offline window (`NODE_OFFLINE`, 30s). The watcher does **no work at all** when no webhooks are configured.

**Examples.** Liveness, no auth:

```bash
curl -s https://panel.example.com/api/v1/health
```

The whole fleet, with a token:

```bash
curl -s -H 'Authorization: Bearer swgp_…' https://panel.example.com/api/v1/servers | jq
```

One node's peers, with handshake timing:

```bash
curl -s -H 'Authorization: Bearer swgp_…' https://panel.example.com/api/v1/servers/moscow-1/peers | jq
```

Prometheus scrape config:

```yaml
scrape_configs:
  - job_name: swg-panel
    metrics_path: /metrics
    authorization:
      credentials: swgp_…            # your API token
    static_configs:
      - targets: ['panel.example.com']
```

Uptime Kuma: add an **HTTP(s) - Keyword** monitor on `/api/v1/health`, keyword `"ok"`. Terraform/Ansible: read `/api/v1/servers` and `/api/v1/peers` to discover fleet state for inventory or drift checks (`/api/v1` is read-only; creating and changing users is the [control API](API.md#control-api)'s).

Full reference, with a response body for every endpoint: **[API.md](API.md)**.

## Security

- **Transport & panel identity:** nodes only ever connect *out* to the panel over TLS. A **real-CA** panel is verified against the system trust store; a **self-signed** one is **auto-pinned (trust-on-first-use)** at enrollment, so a man-in-the-middle can't impersonate it. If the panel later moves (host/port), a node **auto-re-points** to the new address only when it still presents the pinned/trusted cert.
- **Private access / node door:** each of the panel's listeners carries a **role**. Under **Settings → Panel access** the panel's own pages can be moved onto a loopback listener reached over an SSH tunnel; the public one then drops to `role="node"` and serves *exactly* what a node dials — `GET /api/node/{whoami,list,turn-binary}`, `POST /api/node/{sync,goodbye,proc-status,rename,c}` and `/healthz` — plus the CSQTT app's `/api/app/v1/*` (its pairing code carries the address nodes dial), which tells a caller with no app token or valid code nothing about the panel and never makes the panel's writes wait on it, and the control API's `/api/v2/*`, which without a valid token answers as any unknown path does — and **404s everything else**, the SPA, `/api/state`, `/metrics` and `/api/v1/*` included. So **your read-only integration API follows the console, not the fleet**: move the console and that is where Prometheus and the REST surface are. The allow-list is derived from the real dispatch table and asserted at startup, so a node route cannot silently fall off it and 404 for the whole fleet. `/healthz` stays on the node door only because `install-node.sh` probes it during enrollment — that door is quieter, not silent. Turning it on is **confirm-or-revert**: both addresses serve until you open the panel **through the tunnel** and confirm there, and the door policy puts itself back if you don't — so a forgotten firewall rule, a wrong port or a tunnel that never came up all leave the panel exactly where it was.
- **Request signing (replay-resistant):** every node→panel request carries `X-SWG-TS` + `X-SWG-MAC` = HMAC-SHA256(the node's `token_sha`, `ts`·sha256(body)); the panel verifies it inside a short time window (rejecting replays) and looks the node up by a per-node `token_sha` index — constant-time, so a bogus token can't force pbkdf2 amplification.
- **Node tokens** authenticate a node to the panel. They are shown once, stored only as a hash, and can be rotated. Treat the node's `config.json` (which holds the live token) as a secret — it is mode `600`.
- **PSKs** are generated per peer and stored in the roster so every node stays consistent; keep `/var/lib/swg-panel` readable only by the panel user.
- **Private keys** are generated in your browser and never sent to the panel in the clear. By default (`store_configs: encrypted`) the panel keeps each config as a blob your browser sealed with **your** encryption key, so QR/download stay available while the server cannot read the key; set `store_configs: off` for nothing at rest, and each private key is shown only once at creation. Either way, if a peer's key is lost, re-issue the peer.
- **API tokens** are read-only and hashed at rest (SHA-256); a leaked token can observe fleet state but never modify it, and disabling the API in **Settings → Integrations** revokes every token immediately.
- **What a bare-metal panel can read on its own host:** its live log viewer reads swg's journal, so the panel's service runs in the `systemd-journal` group — and that group reads every journal on the host, not only swg's. A panel taken over could read the host's other services' lines too (it already steers every node it manages).
- **A password given on the command line is logged:** sudo logs the command it runs, so an unattended install given the panel password (`-pass`, `BASIC_PASS=`) leaves it in plaintext in that host's `auth.log` and journal — readable by root, `adm` and `systemd-journal` (the panel's process included, above) — in the `bash -c "$(curl …)"` form and the piped one alike. Let the installer ask for it, or change it under **Settings → Authentication** afterwards.
- **A WDTT or csqtt server's owner password** is on the server's command line: `ps` shows it to every local account on that server.

## Troubleshooting

- **A node stays "awaiting enroll" / never connects.** It hasn't synced yet. Check `swg-logs noded -f` on the node: a `fingerprint mismatch` means the pin is wrong; an HTTP `401` means the token is wrong or was rotated; a connection error means the panel URL/port or firewall is off.
- **A node logs `sync HTTP 502` now and then.** It reaches the panel through Cloudflare, which answers a check-in with a 502 of its own from time to time. The node logs one line and skips that check-in; its peers stay as they are (while a panel-address change is pending, it may move to the new address, as on any failed check-in). To be rid of it, point the node at the panel directly: a DNS-only (grey-cloud) record for the panel's name, or an `/etc/hosts` line on the node mapping that name to the panel's own IP (on Docker, an `extra_hosts:` entry for the `swg-node` service in `docker-compose.yml`). Only for a panel with a public certificate (Let's Encrypt) that answers on the port in its URL and lets more than Cloudflare in. A panel on a Cloudflare Origin certificate (`cf15`) stays behind Cloudflare, where the 502 is harmless: nodes check the panel's certificate by default (the installer's TLS question, `TLS_VERIFY=yes` on Docker), and only Cloudflare's edge shows them one they trust — reached directly, every check-in fails.
- **A node is "offline."** It synced before but has gone quiet — check the daemon and the node's outbound network.
- **Peers don't appear on a node.** Confirm the peer is assigned to that node and that its interface matches one the node actually serves. Reads come from the node's latest snapshot, so a freshly added node needs one sync first.
- **Browser warns about the certificate.** Expected with `selfsigned`. Use a real cert for production, or accept the warning behind a trusted tunnel.
- **Client connects (handshake works) but has no internet / `rx` climbs while `tx` stays ~0.** The node is decrypting packets but not routing them out. Interfaces created by the installer set this up automatically; for a hand-made interface, enable forwarding (`net.ipv4.ip_forward=1`) and add a masquerade for the tunnel subnet out the WAN nic (`iptables -t nat -A POSTROUTING -s <subnet> -o <wan> -j MASQUERADE`).
- **Smart routing doesn't switch instantly — give it a minute or two.** Enabling a list/category or changing its exit is *eventually consistent*, not immediate. The node applies routing on a periodic reconcile (~60s) after pulling the resolved list from the panel, so there's a short delay before matched traffic starts leaving via the new exit — and longer if a connection is already open, since it keeps flowing the old way until it reconnects. Category attribution lags a little further: a destination's IP set fills lazily (as its domains are resolved/seen), so freshly routed traffic can show as **uncategorized** for a bit before it lands in its category. Both converge on their own; nothing is wrong — re-checking after a minute or reconnecting the client speeds it up.
- **The node says Secure Boot refuses its AmneziaWG module (awg interfaces run on the slower userspace datapath).** DKMS signed the module with its own key, and the firmware does not trust that key yet. Enrol it once on the box: `sudo mokutil --import /var/lib/shim-signed/mok/MOK.der` (Ubuntu; `/var/lib/dkms/mok.pub` on Debian), set a one-time password, reboot, and choose *Enroll MOK* on the blue screen at the console. Updating the node does not help: the module is already built, and the installer stops rebuilding it.
- **The node says its package manager has unfinished work.** An apt run stopped half-way (often a kernel module that failed to build), and every apt run on the box fails until it is finished. On the node: `sudo dpkg --configure -a`, then `sudo apt-get -f install` if anything is left. The node reports this only after dpkg has been idle for ten minutes, so an update in progress never raises it.
- **`acme.sh` failed to issue.** `letsencrypt` needs port 80 reachable; if 80 is taken, use `cloudflare` (DNS-01, no port 80).

## Special thanks

swgPanel integrates several excellent open-source projects — huge thanks to their authors.
Licences, pinned commits and source for everything we build or bundle: **[THIRD-PARTY.md](THIRD-PARTY.md)**.
Note that **csqtt is noncommercial-only** — commercial use needs a separate licence from its author.

**Turn-proxy forks** — wrap WireGuard/AmneziaWG through VK TURN relays to get past tough blocks:

- [cacggghp](https://github.com/cacggghp/vk-turn-proxy) — the original
- [WINGS-N](https://github.com/WINGS-N/vk-turn-proxy) — ❤️
- [hackdiaz](https://github.com/hackdiaz-dev/free-turn-proxy) (formerly samosvalishe)
- [anton48](https://github.com/anton48/vk-turn-proxy)

**WDTT** — the self-contained, key-owning VPN server the panel runs as an interface, and the apps people connect with:

- [amurcanov](https://github.com/amurcanov/csqtt) — the original, and csqtt, its successor
- [luminescq](https://github.com/luminescq/focsq)
- [Endlad2](https://github.com/Endlad2/LaLune)
- [ildarmaga](https://github.com/ildarmaga/wdtt)
- [Ivan4537](https://github.com/Ivan4537/WDTT-Plus)
- [SpaceNeuroX](https://github.com/SpaceNeuroX/proxy-turn-vk-android)
- [lebrit](https://github.com/lebrit/qwdtt-legacy-android)

**Routing / geo-data lists** — the domain & IP lists behind smart routing:

- [MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat)
- [v2fly](https://github.com/v2fly/domain-list-community)
- [Loyalsoldier](https://github.com/Loyalsoldier/geoip)
- [1andrevich](https://github.com/1andrevich/Re-filter-lists)
- [blackmatrix7](https://github.com/blackmatrix7/ios_rule_script)

**Content filters / block lists** — the ad, tracker, malware & threat-IP feeds behind content filtering:

- [HaGeZi](https://github.com/hagezi/dns-blocklists)
- [The Block List Project](https://github.com/blocklistproject/Lists)
- [UT1 · Toulouse](https://github.com/olbat/ut1-blacklists)
- [OISD](https://oisd.nl)
- [FireHOL](https://github.com/firehol/blocklist-ipsets)
- [Tor Project](https://check.torproject.org)
- [StevenBlack](https://github.com/StevenBlack/hosts)
- [Peter Lowe](https://pgl.yoyo.org/adservers/)
- [1Hosts](https://github.com/badmojr/1Hosts)
- [CERT Polska](https://cert.pl/en/warning-list/)
- [Phishing Army](https://phishing.army)

And, of course, [WireGuard](https://www.wireguard.com/) and [AmneziaWG](https://github.com/amnezia-vpn/amneziawg-go).
