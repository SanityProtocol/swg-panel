<p align="center"><b>English</b> · <a href="README.ru.md">Русский</a> · <a href="README.technical.md">Technical (EN)</a> · <a href="README.technical.ru.md">Техническое (RU)</a></p>

<p align="center"><code>1.8.14-beta</code></p>

<!-- WHATS-NEW:START -->
> **What's new in 1.8.14-beta** — [full changelog](CHANGELOG.md)
> - **Backup and restore.** One file with everything the panel knows, a copy every night, and a list of what will change before you restore.
> - **Exit groups and open ports.** Several servers under one name, where a dead one is replaced by itself; and a server's port that leads to a device or to a computer behind it.
> - **csqtt 2.6.1.** How many devices may use a link, which apps may connect and what those apps do, all in one window. Existing links go from 1 to 3 devices.
> - **Call links made by the panel.** Create link makes VK Teams links, and VK or Dion ones through a csqtt server with an account there.
<!-- WHATS-NEW:END -->

---

# swgPanel

**Easy-to-use self-hosted WireGuard & AmneziaWG control panel with TURN-PROXY support. Deploy your own VPN in minutes.**

swgPanel is a control panel for running your own WireGuard / AmneziaWG VPN across one or more servers.
You add your users in the browser, hand them a QR code, and they’re connected. Everything — who has
access, which servers they use, how much they’re using — lives on one dashboard that you host yourself.

Run it for yourself, your household, your team, or a whole community — a fast private VPN with no monthly
subscription and no one else sitting in the middle of your traffic.

> This is a complete, plain-language guide — enough to install swgPanel and use it even if you’re not
> technical. If you *are* technical and want the internals — architecture, every flag, the API, security —
> read the **[Technical guide](README.technical.md)**.

<p align="center">
  <a href="screenshots/overview.png"><img src="screenshots/overview.png" alt="Dashboard" width="270"></a>
  <a href="screenshots/flow-map.png"><img src="screenshots/flow-map.png" alt="Traffic flow map" width="270"></a>
  <a href="screenshots/distribution.png"><img src="screenshots/distribution.png" alt="Traffic distribution" width="270"></a>
  <a href="screenshots/live-users.png"><img src="screenshots/live-users.png" alt="Live users" width="270"></a>
  <a href="screenshots/top-charts.png"><img src="screenshots/top-charts.png" alt="Top talkers & destinations" width="270"></a>
  <a href="screenshots/node.png"><img src="screenshots/node.png" alt="A server up close" width="270"></a>
</p>

<p align="center"><sub>Click any tile to enlarge · more screenshots throughout this guide</sub></p>

## Contents

- [What it does](#what-it-does)
- [Before you begin](#before-you-begin)
- [The three roles (in plain words)](#the-three-roles-in-plain-words)
- [Step 1 — Install the panel](#step-1--install-the-panel)
  - [swgPanel on NixOS](nix/README.md)
- [Step 2 — Add your servers](#step-2--add-your-servers)
- [Step 3 — Add users and hand out access](#step-3--add-users-and-hand-out-access)
- [Subscriptions & access control](#subscriptions--access-control)
- [Who can reach a device](#who-can-reach-a-device)
- [Using it day to day](#using-it-day-to-day)
- [Keeping it running](#keeping-it-running)
- [A few things worth knowing](#a-few-things-worth-knowing)
- [Learn more](#learn-more)
- [Special thanks](#special-thanks)

## What it does

- **One page to run everything.** Add servers, add users, hand out access — all from the web panel.
- **Access in a QR code.** Create a person, show them the QR, they scan it in the WireGuard/AmneziaWG app — no fiddly config files to email around.
- **Subscriptions — one private link per user.** Instead of a one-off QR, each person gets their own **swgSub** page: a link with the config and QR for every server they're on — laid out for a phone, a tablet and a computer each — [WireGuard](screenshots/sub-wireguard.jpg), [AmneziaWG](screenshots/sub-amneziawg.jpg), and TURN-PROXY forks like [WINGS-N](screenshots/sub-wings-n.jpg), [hackdiaz](screenshots/sub-samosvalishe.jpg), [anton48](screenshots/sub-anton48.jpg) and others — plus protocol/relay badges, light/dark mode, and one-tap copy / download / share. The unlock key rides in the link's `#fragment`, so the server stores only ciphertext and never sees anyone's private keys. [How to set them up ↓](#subscriptions--access-control)
- **Suspend access in one click.** Block a person — or just one of their devices — instantly, without deleting them. Their tunnels stop and their subscription page goes dark; unblock to restore with the same keys, nothing to re-issue.
- **Speed limits.** Cap a person, a group, one device or one connection in Mbit/s — download and upload, or one figure for both. A person's or a group's limit is one budget per server, shared by the devices in use. The live view shows who is held at their limit, and the editor warns where a server can't enforce one yet.
- **Volume limits.** Give a person, a group or a device so many GB a day, week or month (or in total); at the limit the device is cut off or slowed to 1 Mbit/s, and it comes back when the period resets. Their subscription page shows what is used and what is left.
- **See what’s happening, live.** Who’s online, how much they’re downloading, which servers are busy — updated every few seconds.
- **Single or multiple servers.** Put servers in different countries; a person can fail over between them.
- **A spare server that takes over.** Give a server a **failover node** (the shield on its page → *Add failover node*):
  a second server that keeps a live, read-only copy of it — the same interfaces, keys, ports, subnets and devices, its WDTT
  and csqtt servers and turn proxies, with its speed and volume limits. If the first one goes down, point its domain at the spare and devices reconnect there; nobody
  re-imports a config. Set it up once, with the Encryption Vault and a domain as the interfaces' endpoint, and do the
  drill once on a test device. Not copied: exits. Gone for good? *Detach → Move the devices*
  makes the spare an ordinary server holding them.
- **Panel here or apart.** Run the panel on the same server as a VPN node, or on a separate box that only manages your nodes — either works.
- **Hard to block.** Uses **AmneziaWG** (a stealthier WireGuard) and can route traffic cleverly by
  destination, so it keeps working where plain VPNs get blocked.
- **AmneziaWG 3.1 when you want it.** Each AmneziaWG interface runs 2.0, which every AmneziaWG app
  understands, or 3.1, which adds header protection and random trailers. Pick it when you create the
  interface and switch either way later: the panel first shows who the switch cuts off until they
  re-import, network gateways first, and refuses while a WINGS-N turn proxy points there. A 3.1 interface
  wears a blue badge. [Which apps connect ↓](#a-few-things-worth-knowing)
- **Leave an AmneziaWG field out, and pick the mesh's protocol.** Type `-` in any AmneziaWG cell — an interface's
  or the defaults' — and that line is not written at all (a blank cell stays automatic); the servers need this
  update to hold one. Links between your servers are AmneziaWG 2.0 by default, or 3.1 or plain WireGuard, for the
  whole fleet or for one link; a pair where one server cannot run 3.1 is linked at 2.0, and its server says why.
- **Disguise the handshake.** On an AmneziaWG interface, *Edit interface* → *Advanced settings* has **Disguise as**:
  Off, a QUIC (HTTP/3) packet or a DNS query, drawn fresh each time you pick one, sent before every handshake in
  place of the built-in set every install uses by default (one pick brings it back). Devices keep working when you
  change it — each side sends its own — and pick up the new disguise when they next re-import. The panel shows the
  size and monthly cost of what it sends, and refuses a line some app could not read.
- **Filter out the junk.** Block ads, trackers, malware, adult content, gambling and more — per server, from
  curated category lists — and watch a live **Protection** panel show what's being caught, per category, plus
  which user is behind the torrents and port-scans it flags. One wrong entry in a public list? Put the site or address on
  the fleet-wide **Never block** list (Settings → Geo data providers → Blocking) instead of switching the list off: no block
  list blocks it anywhere, and your routing rules still route it. Addresses leave the address lists on every server; site
  names leave the site lists on Force-DNS and Hybrid SNI, once the server is updated. Torrents are blocked, allowed or
  routed per server — or, under **Each interface decides**, per interface, WDTT and csqtt server: Block, Allow, Allow only
  out the server's own address, or Route through one of the server's exits or another server; a route that can't be used
  blocks those torrents, and the server's card says which interface. A device that is a router — several
  devices behind one address — can be marked as one in its settings: one device's torrent then no longer cuts the
  others' VPNs, calls and games, while torrent connections are still blocked one by one. A device the torrent filter has
  flagged keeps its connections to the ports you list (Settings → Geo data providers → Blocking; OpenVPN, WireGuard, calls
  and Steam by default, and a node can keep its own list — or choose no exceptions at all), while torrents to those ports
  are still caught. A switch to Block applies to new connections; one already open to a host on a low or never-cut port
  runs until it closes.
- **Turn-proxies built in.** Integrates with the leading **vk-turn-proxy** relay servers and their client
  apps — wrap traffic through VK TURN relays to slip past even the toughest blocks, all from the panel. A shared pool of
  call links — VK, VK Teams and Dion — hands each user links of every kind, each going only to the apps that read it, and
  every 6 hours (a switch, on by default) asks VK Teams and Dion whether their links still work, moving the users of a
  dead one to another. VK tells only a signed-in account about its links, so they are checked through a csqtt 2.6.1 server that has
  a VK account of its own; without one, a dead VK link is marked by you. **Create link** makes a new one: VK Teams by the panel
  itself, VK and Dion through a csqtt 2.6.1 server that has an account there. A server's host can be **Auto**: the node's own
  address, followed when it changes.
- **WDTT servers.** A whole VPN server that hides inside a VK-video-call-shaped stream. Where a
  turn-proxy fronts a tunnel you already have, a **WDTT** server *is* the tunnel — create it like any
  other interface, pick one of four forks, and hand people a password instead of a key. Its config
  lands on their subscription page next to everything else, app download included.
- **csqtt servers too.** The same idea on a newer, faster datapath — create it like any other interface
  and hand out a password. Each server runs csqtt 2.1 or 2.6 (a 2.1 server can be moved to 2.6, keeping its users; a new one starts on 2.6, which answers only apps that pass its check and takes no WRAP — a server made before keeps both protections off until you turn them on); a 2.6 server can tell
  every user's app which apps, domains and addresses skip the tunnel — with exceptions for chosen people, groups or
  devices, who get their own rule or none (a device's beats its user's, a user's beats a group's). From csqtt 2.6.1 on
  one link works on up to three phones or computers at once unless you set another number, and a server can refuse old
  apps or bind each link to the devices that used it first; a routing rule can be required, so that a user may only add to it, and
  the calls, the provider, the number of streams, DNS and the local network can each be set for everyone.
  One window holds it all, with a menu: Server, Calls, Who can connect, Traffic, In people's apps, Advanced. Note that **csqtt is free for personal use only**; running one commercially
  needs a licence from its author ([details](THIRD-PARTY.md)).
- **Reach what stands behind a device.** **Networks** in a device's window lets your other devices into the network behind it,
  a home or an office behind a router. **Open ports** sends a port of the server to the device, or to a computer in that network,
  for people without the VPN: only from the addresses you list, or from anywhere.
  [How both work](README.technical.md#networks-device-access-and-groups).
- **Bring what you already have.** Already running WireGuard, AmneziaWG, WDTT or csqtt on a box by hand? The
  panel finds those servers and offers to **adopt** them — keys, port, subnet and existing users
  intact, nothing to re-issue and no downtime.
- **Leave through a router behind NAT.** A server's traffic can leave by Cloudflare WARP, a WireGuard profile from
  anywhere, or a **dial-in exit**: an upstream that can't be reached — a home router abroad — connects to the server,
  and the server's users go out through it. In **Settings → WARP & exits → Add a dial-in exit** the panel makes both sides —
  WireGuard or AmneziaWG, a free port of 42821–42899 or one you choose, an address, and the AmneziaWG parameters drawn or
  set by you (also editable later) — and shows the router's config with a QR and the steps for Keenetic, OpenWrt or another router,
  kept encrypted with your client configs (when the panel keeps encrypted configs) so the exit's row shows it again, or
  shown once otherwise; or paste a server config you already have. The server's users reach the internet through a dial-in
  exit, never the network behind it: the router's LAN and its private addresses stay out of reach.
- **Leave through a SOCKS5 proxy.** A residential or mobile proxy, or an xray / 3x-ui SOCKS inbound, is an exit too:
  **Settings → WARP & exits → Add a SOCKS5 proxy**, paste it the way the provider shows it (`host:port:user:password`,
  `user:password@host:port` or `socks5://…`), **Test** it from the server before saving, and pick it like any other exit —
  for a whole interface, a routing rule or the server's default. The server runs a pinned tunnel program for it; names are
  resolved by the proxy, so sites see a location that matches the exit, and when the proxy carries no UDP, calls and games
  are refused at once (QUIC falls back to TCP) rather than left to time out. The password is never shown again.
  Every exit is watched: one that stays up but carries nothing — WARP, a profile, a SOCKS5 proxy, or a TUN you run yourself
  (your own tun2socks or sing-box) — has its traffic moved to the server's own address, or held when its kill-switch is on,
  until it works again.
- **WARP over MASQUE, and backup exits.** A WARP exit runs over WireGuard or over MASQUE — HTTP/3 or HTTP/2 on port 443,
  which a filter sees as ordinary HTTPS — chosen when you register it, or switched either way later with its Cloudflare
  account kept (the Encryption Vault keeps it too, and a WARP exit that stays dead re-enrols itself). MASQUE is slower: use
  it where WireGuard to Cloudflare is cut. From a server in Russia it lands at Cloudflare's Moscow site, where sites
  blocked in Russia stay blocked, which the exits grid says. On a failover pair both nodes need 1.8.12 for it. Any exit
  the panel creates can also name **backup exits** on its server, in order: while it is down, its traffic leaves by the
  first backup that works, and comes back by itself.
- **You’re in control.** It’s self-hosted, stores no passwords or keys it doesn’t need, and never phones home. (It does
  ask VK Teams and Dion, and VK through a csqtt server with a VK account, whether the links in your call-link pool still
  work, every 6 hours — a switch you can turn off.)

<details>
<summary>📸 <b>More screenshots</b> — click to expand</summary>

| | |
|---|---|
| **Devices** — every device you’ve given access to, at a glance | ![Devices](screenshots/peers.png) |
| **Activity log** — every change, and anything that needs attention | ![Activity log](screenshots/activity-log.png) |
| **Smart routing** — send chosen sites out through a chosen server | ![Smart routing](screenshots/smart-routing.png) |
| **Routing lists** — pick a routing mode and manage lists per server | ![Routing lists](screenshots/settings-routing.png) |
| **List providers** — curated + community geo/domain lists | ![Geo data](screenshots/settings-geo-data.png) |
| **Content filters** — block ads, trackers, malware & adult per server | ![Content filters](screenshots/content-filters.png) |
| **Filter providers** — the curated block-list feeds behind the filters | ![Filter providers](screenshots/geo-data-filters.png) |
| **Protection dashboard** — a live view of what filtering catches, per category | ![Protection dashboard](screenshots/dashboard-protection.png) |
| **Turn-proxy** — wrap traffic through relays to beat blocks | ![Turn proxy](screenshots/turn-proxy.png) |
| **Turn-proxy catalog** — which relay forks are offered, and auto-updates | ![Turn proxies](screenshots/settings-turn-proxies.png) |

**Subscription pages** — each user's private swgSub link, with config + QR for every server (WireGuard, AmneziaWG, and TURN-PROXY forks):

<p align="center">
  <a href="screenshots/sub-wireguard.jpg"><img src="screenshots/sub-wireguard.jpg" alt="WireGuard subscription" width="150"></a>
  <a href="screenshots/sub-amneziawg.jpg"><img src="screenshots/sub-amneziawg.jpg" alt="AmneziaWG subscription" width="150"></a>
  <a href="screenshots/sub-wings-n.jpg"><img src="screenshots/sub-wings-n.jpg" alt="WINGS-N subscription" width="150"></a>
  <a href="screenshots/sub-samosvalishe.jpg"><img src="screenshots/sub-samosvalishe.jpg" alt="hackdiaz subscription" width="150"></a>
  <a href="screenshots/sub-anton48.jpg"><img src="screenshots/sub-anton48.jpg" alt="anton48 subscription" width="150"></a>
  <a href="screenshots/sub-cacggghp.jpg"><img src="screenshots/sub-cacggghp.jpg" alt="cacggghp subscription" width="150"></a>
</p>

</details>

## Before you begin

You need **one server** to run the panel on — a cheap VPS (virtual server) from any hosting provider is
plenty. It should have:

- A **public IP address** (so your users can reach it).
- A recent **Linux** (Ubuntu/Debian and most others are fine).
  - **NixOS** is fully supported too — panel, node, or both. It does not take the command below; there
    you declare swgPanel in your `configuration.nix` instead. See the [NixOS guide](nix/README.md).
- **`sudo`/root** access, and a way to paste a command into it (SSH).

That’s it. If you want a domain name (like `vpn.example.com`) you can point it at the server first — the
installer will get a real HTTPS certificate for it automatically. No domain? It still works — and if the
server has a public IP, the installer can get a real certificate for the bare IP as well.

You can add **more servers** later — each extra server is one more command, run the same way.

## The three roles (in plain words)

Every server you set up plays one of three roles. You don’t have to memorise these — the installer asks
you in plain language — but it helps to know the words:

- **Host** — *just the control panel.* The web page and the brains. It doesn’t carry any VPN traffic itself.
- **Master** — *the control panel **and** a VPN server on the same box.* Simplest for a one-server setup:
  one command gives you the panel and your first VPN server together.
- **Node** — *just a VPN server.* An extra server that carries traffic and reports back to your panel.

And there are **two ways** to install any of them — pick whichever you like:

- **Bare-metal** — installs straight onto the server (a little faster).
- **Docker** — runs in containers (tidy, easy to move around).

You can mix freely: a Docker panel with bare-metal servers, and so on.

## Step 1 — Install the panel

Copy the command onto your server and run it. It **asks you a few simple questions** and sets everything
up, including HTTPS.

```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)"
```

> **Already `root`?** Many fresh Debian/VPS images log you in as root with **no `sudo` installed** — just drop
> the leading `sudo` and run `bash -c "$(curl …)" …`. (The same applies to every command below.)

> **Why not `curl … | sudo bash`?** On Ubuntu 26.04 `sudo` is sudo-rs, which runs a piped script in the background
> of your terminal — the installer then freezes at its first question. Handing the script to `bash -c`, as above,
> works with every `sudo`.

> **On NixOS?** This command refuses to run, on purpose — it would write into `/opt`, which
> `nixos-rebuild` neither manages nor sees, and leave you an install your own configuration cannot
> update or remove. Import this repo's flake and declare `services.swg-panel` instead:
> [NixOS guide](nix/README.md).

The **first question is how to run it** — **bare-metal** (directly on the host, best throughput) or
**Docker** (in containers). The **second is the role**: choose **Master** to make this box your panel
*and* your first VPN server in one go (recommended if you only have one server), or **Host** for just the
panel. It then asks for your domain and a password, and when it finishes prints your panel’s web address
and login — open it and sign in.

> Want the details on bare-metal vs Docker, or to run `docker compose` yourself? See the
> [Technical guide](README.technical.md#quick-start).

## Step 2 — Add your servers

If you chose **Master** above, you already have your first VPN server — you can skip to Step 3. To add
**more** servers (called **nodes**), do this for each one:

1. In the panel, open **Nodes → Add node**. It shows you a ready-to-paste command with a key already
   filled in — one for bare-metal, one for Docker. They look like this.

   For a **bare-metal** server:

   ```bash
   sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- node
   ```

   For a **Docker** server:

   ```bash
   sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- docker node
   ```

2. Run that command on the new server. It asks for your panel’s address and the key (both pre-filled if
   you copied the panel’s command), then connects itself back to the panel. It doesn’t ask you to
   configure any VPN — you do that in the panel, where you can see what you’re doing.

If that server was **already running** WireGuard, AmneziaWG, WDTT or csqtt, those show up on its page in the
panel as cards offering **Adopt** or **Ignore** — or **Take over**, when something is still running it.
Either way the server is taken over exactly as it is — same keys, same port, same users — so
everyone’s existing configs keep working and nothing goes down.
That includes a server run by the **AmneziaVPN** app in its own Docker container. The panel can see it
even though it lives in a separate network namespace, shows you its subnet, port and users first, and
**Take over** stands the same server up natively — same key, same port, same obfuscation — so the
configs already on your users’ phones keep working. Its users come across with the names you gave them
in Amnezia. That container is only stopped, never deleted: start it again to go back.

The same goes for a **WDTT or csqtt** server installed in Docker — every fork ships that option. The panel
reads such a server’s settings from inside its container, so a machine that also ran one directly on the
box (both sitting at the same default path) can’t have the two mixed up. Taking one over copies its
identity and its users from the container and stops the **container**, not just the program inside it: one
set to restart would otherwise come straight back and fight the new server for the port.

The new server reaches out to the panel on its own — **you never have to open special access to it**,
no inbound ports, no SSH keys shared around. Within a few seconds it shows up in your Nodes list.

## Step 3 — Add users and hand out access

1. Go to **Devices → New device**, give it a name (e.g. a person or a device), and pick which server(s) it
   may use.
2. The panel shows a **QR code and a config file**. The person opens the **WireGuard** or **AmneziaWG**
   app on their phone/computer, scans the QR (or imports the file), and they’re online.
3. Using a **turn-proxy** on that server? Getting its config is just as easy — the panel shows the proxy’s
   address and a **wrap key** to drop into the vk-turn-proxy client app, right alongside the QR.
4. On a **WDTT** or **csqtt** server there’s no key to scan: the person gets a link that opens straight
   in the matching app (or a QR, for the apps that scan one), and the panel points them at the right app
   for their phone or computer.

That’s the whole flow. The secret half of their key is created in your browser and shown **once** — so
save/hand over the config there and then. Need to give the same person a second device? Just make another
one.

## Subscriptions & access control

Rather than sending someone a QR every time, give each person **one private link**. It opens a
phone-friendly page with the config and QR for every server they're on, and it keeps itself up to date —
put them on another server and it simply appears there. Here's one:
[WireGuard](screenshots/sub-wireguard.jpg) · [AmneziaWG](screenshots/sub-amneziawg.jpg) ·
[WINGS-N](screenshots/sub-wings-n.jpg).

**Turn it on** (once, for the whole panel):

1. **Settings → Client configs** — set your **encryption key**. Subscription pages are built from
   encrypted configs, so this comes first.
2. **Settings → Subscriptions → On.** Switch on **Auto-generate subscription links for new users** if
   you'd like every new person to get one without you asking.
3. **Settings → Panel access** — set the address the page is served on. If the panel tells you the
   subscription server isn't installed, re-run the install command from
   [Step 1](#step-1--install-the-panel) — that adds the missing piece and keeps everything you already have.

**Give someone their link.** Open them under **Users**, press **Enable subscription**, and copy the link.
Send it however you like — but treat it like a password: whoever holds it holds that person's configs.

**Taking access away.** Three controls that look alike and aren't:

- **Block** is the one that actually cuts access — on a person, or on a single device. Their tunnels stop
  within seconds and their page goes dark. **Unblock** puts it all back with the same keys, so there's
  nothing to re-issue and nothing for them to re-scan.
- **Disable URL** only switches off the *link*. Anyone already connected stays connected. It's for a link
  that has gone somewhere it shouldn't — not for cutting someone off.
- **Rotate token** hands them a fresh link and kills the old one, without interrupting their access.

You can also give a subscription an **expiry date**, and the panel warns you a few days before it runs out.

## Who can reach a device

Every device on a server has an address inside the tunnel, and without a rule any other device on that server
could open connections to it — its shared folders, printer, remote desktop. Each interface has a setting for
that, **Who can open connections to devices here**, with three levels:

| Level | Who can open a connection to a device on this interface |
|---|---|
| **Everyone on this node** | any device on the same server |
| **Same user and their groups** *(default)* | the owner's other devices, and the devices of people who share a group with the owner |
| **Nobody** | no other device — the device's own connections still work |

- **The default protects.** An interface nobody has set is at **Same user and their groups** — including every
  interface that existed before this setting, so after the upgrade strangers' devices stop reaching each other.
  **Settings → Interfaces** holds the level new interfaces start with; changing it never touches an existing
  interface, and the same place lists the interfaces set to **Everyone on this node**.
- **Groups.** Put people who should reach each other — a family, a team — in a group under **Users → Groups**.
  A group only matters on interfaces set to **Same user and their groups**.
- **You can see what it stopped.** An interface's settings show how many packets to its devices were stopped,
  and the Nodes screen tells you while anything was.

Its limits:

- It never affects internet access, or the networks behind a device — those have their own "who can reach
  them" setting.
- A device at **Same user and their groups** or **Nobody** is never reached from another server, not even by
  its owner's device there.
- A WDTT or csqtt server whose build can't prove which user a device belongs to (today: csqtt before 2.1.9-2,
  xxcipherx before 2.0.0.72, ildarmaga before 1.5.0-3, qWDTT's RAW connections before 1.4.3-2, and ildarmaga's
  RAW connections on every build) treats **Same user and their groups** as **Nobody**, and its settings say so.
- The server's own LAN machines and containers can open connections only to devices at **Everyone on this
  node**.
- A proxy running on the server itself connects as the server, so the level does not apply to it.
- IPv6 addresses added to a config by hand are not covered: any device on the server reaches them over IPv6.
- With flow offloading on the server, a connection already open when a level tightens keeps working until it has
  been idle for the offload timeout (30 s by default); new connections are refused at once.
- The level relies on connection tracking: a host firewall rule that turns it off (NOTRACK) for client traffic
  breaks the replies to a protected device's own connections.
- A server running an older version doesn't enforce it: the interface shows **not enforced** until you update
  that server.
- Nothing is kept across a restart: after a server reboots, its devices can reach each other until it next hears
  from the panel — seconds normally, the whole outage if the panel is unreachable.
- Going back to a version without this setting on a **Docker** or **NixOS** server leaves the last rules in force
  until the server reboots or you run `nft delete table inet swg_reach` on it. A bare-metal server removes them
  itself.

## Using it day to day

- **Watch the dashboard.** The **Overview** page shows who’s online, the busiest servers, and where
  traffic is going — live, or over the last hour, day, week, month, or any days you pick from the last 33
  (**Custom** on the side rail). Its top talkers are counted exactly, the same way as the **Devices** and **Users** pages.
- **Add or remove users anytime.** Changes reach your servers within seconds. Remove someone and their
  access stops on the next check-in.
- **Change the panel’s login** under **Settings → Authentication** — it takes effect immediately. While you’re there, switch on **two-factor authentication** (Google Authenticator) for stronger sign-in security.
- **Count days in your own time zone.** Servers usually run on UTC, so the panel’s day would end at 03:00 in
  Moscow. Pick your zone under **Settings → Display → Days are counted in**: traffic totals, the charts and the
  turn-proxy update hour follow it. The charts draw what they recorded before the change shifted by the
  difference until it scrolls out of them (up to 33 days).
- **See how much each person used — for any stretch of days.** The **Devices** and **Users** pages (users and groups) count
  every device’s traffic through counter restarts and reinstalls, for **All time**, a **Day**, **Week** or **Month**, or any
  dates you pick from the menu on the right edge; a user’s or a group’s graph icon opens their graph with every device
  (or member) behind it, including devices deleted or handed to someone else.
  A person’s total adds up their devices, so traffic between two of their own devices (for example to a home network
  shared through the VPN) counts on both. History is kept for ever by default — **Settings → Display → Data** shows how
  much disk it uses, and can keep the hour-by-hour detail for the last 33 days only; totals for any period are always kept.
- **Route certain sites through a certain country (optional).** For example, send streaming out through a
  server abroad and keep everything else local. Set it per server under **Settings → Routing & Blocking**.
  A rule can also apply to chosen people only: open its settings (the sliders button before its destination) and choose
  people, groups or single devices. The same window is where a rule that forwards to another server picks
  **which of that server's addresses** the traffic leaves it by — useful when a server has several and a site
  expects one of them. For a **Direct** rule it picks this server's own address — one for the whole interface.
  The same window narrows a rule to **ports**: TCP, UDP or both, and ports or ranges (`443, 8000-8100`), so
  "Google → server A" and "Google on UDP 19302-19309 → server B" work side by side, in either order when both are for the
  same people; otherwise put the port rule first — the list marks one that can never fire. For **every address**, type
  `0.0.0.0/0` as the destination. Ports are for an interface's rules (not a server's default list) and need the servers
  updated; on the SNI modes UDP 443 never reaches a rule (QUIC is dropped first), with Force-DNS the server answers port 53
  itself (a Block on it drops your clients' DNS), the interface's SMTP and QUIC filters drop their ports first, and a site
  name off TCP 443 matches only what the mode can see — the rule's chip says which.
  A server's own default can be a rule list too — **Settings → Network → Default exit → Routing (smart cascade)**:
  one list for its interfaces set to **Auto** and for the traffic other servers send out through it, and each rule
  can narrow itself to **this node's own clients** or to **traffic cascaded in**. A **Forward to node** rule there
  sends traffic cascaded in one hop further — to a server the first one can't reach — and that server lets it out
  and never forwards it again.
- **Exit groups.** Several servers under one name (**Settings → Mesh → Exit groups**), chosen wherever one is: in a rule, for an
  interface, in a server's default list. **In order**: the first that works carries everything. **Evenly**: all work at once, each
  device has its own. **The fastest**: the one with the least delay and loss on the way to it. A server that stops answering is
  replaced within about a minute, with the panel off too (up to 20 seconds later if the panel has only just gone). It comes back
  by itself; with **The fastest** the traffic stays where it moved until another server is clearly better. If none works, the
  group's traffic stops, or leaves as if there were no group: you choose. Needs 1.8.14 on the server the devices connect to; the servers in the group may
  be older.
- **Get past tougher blocks (optional).** If plain VPN traffic is blocked on a network, swgPanel can wrap
  it through a **turn-proxy** — set up under a server’s details and in **Settings → Turn proxies**.
  Where a server runs both csqtt lines, **Settings → Turn proxies → Default client apps** keeps a default app per line:
  a **2.1 / 2.6** switch above the operating systems picks which line you are choosing for, and each line lists only
  the apps that speak it. Leave 2.6 unset and its servers follow 2.1's choice, as before.
  The default app is the one a subscription page recommends; where other apps fit the server on that device, the person
  taps the app's badge on its card to pick one of them, and the device remembers it for every server of that kind.
  Slow plain-mode apps and, on a phone, command-line clients are offered only when they are your default.
  WireGuard and AmneziaWG cards work the same way: AmneziaVPN by default (on an iPhone DefaultVPN, except for AmneziaWG 3.1),
  or AmneziaWG, WireGuard, MCRF, Rawline and, on Android, WINGS V — wherever the app exists for that device.
- **Let the server make the MRTT calls (optional).** An MRTT app connects through a VK call it makes itself. Where phones cannot
  open VK's site, the server can make the call instead, with a VK account of its own; the phone must still reach VK's call servers. In the MRTT server's window open **Calls** →
  **Set up…**; it needs three things once per server, and MRTT 2.6:
  1. **a name inside a domain you own**, like `t.example.com`, used for nothing else. Save it, and the panel shows the DNS record
     to add where the domain is managed (one NS record; a server known by its address needs a second one);
  2. **port 53 open on the server**, UDP and TCP, and not taken by another DNS server (a Docker node in `bridge` networking must
     also publish it: `53:53/udp` and `53:53/tcp`);
  3. **a separate VK account**, not your own: VK may close it. It stays on the server; the panel does not keep it.

  When every check in the window is green, choose who gets these calls: everyone on the server, or only some groups, users or
  devices; a device's own window has the switch too. Each of these people opens their subscription page again, adds the new MRTT link to
  the app and picks the new profile. The name stays once the links carry it. From then on their connection depends on this setup: if it breaks, the panel shows it on the Overview,
  and a person can go back alone in the MRTT app: Настройки → Транспорт → Свой аккаунт. Nobody is switched until you choose it.
- **See the streams each server holds.** Point at the online count on a csqtt, WDTT or hackdiaz card in a server's
  **Turn proxies** (tap it on a phone): the list shows how many streams the server holds open, and how many are each
  device's; MRTT gives its total only. A server that does not report streams — a WDTT build older than 1.8.14's, csqtt before
  2.6, a hackdiaz proxy on Docker or one whose log lines are not kept — shows the list as before.
- **Write to your users.** **Users → Messages** (the third icon beside Groups, there once you have a csqtt server):
  write a message once — to everyone, or to chosen servers, groups, users and devices — and keep it up for 1 to 90 days.
  The panel sends it to every csqtt server where they have a device, and the csqtt 2.6 app shows it: at once on a
  connected phone, on the others at their next connection. Plain text, up to 1 000 characters, 20 live at a time; each
  one says how many devices already have it, and an edit or a delete reaches the phones the same way. Older app
  versions don't show messages.
- **Manage it from your phone.** On a phone the panel opens in its own layout — a tab bar at the bottom, lists as cards,
  windows that slide up and close with a swipe down or the phone's Back. Swipe a row left (or tap its ⋮) for its actions.
  **More → Desktop view** switches to the full desktop layout and back. It can be added to the home screen as an app.
- **Feed other tools (optional).** The panel can share live status with dashboards like **Grafana** or
  **Uptime Kuma**, and ping a webhook when a server goes offline — **Settings → Integrations**.

## Keeping it running

Everything below is **one command**, run on the server, the same way you installed. Each one **asks
before it does anything** and keeps your data safe.

### Update to the latest version

Run this on any server (panel or VPN server) — it figures out what’s installed and updates it in place,
keeping all your settings and users:
```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- update
```

While a server is updated, re-installed, moved to or from Docker, or uninstalled, the panel says so in one line and holds back
the warnings that work itself causes: services down, interfaces not up, devices missing. Two minutes after a good end anything
still wrong is shown as usual. A failed update, a full disk and trouble on your other servers are shown at once.

When a server waits for a restart, for example after the system installed a new kernel, its page says so in one line with the reason
and the command, until it has been restarted. A server with only the panel has that line on the Overview. The panel never restarts
a server itself. It says nothing for a Docker server whose node may not use Docker on its host, unless the panel runs there too: that
node cannot see it.

**Coming from 1.8.6?** A plain-WireGuard interface you **restored** under 1.8.6 came back as AmneziaWG.
1.8.7 restores the right kind, but it can't tell such an interface from one that really is AmneziaWG, so it
stays that way: its users need the **AmneziaWG** app with the config the panel shows now — or delete the
interface and create it again as WireGuard.

**Going back to an older version?** From 1.8.9, on a **bare-metal** server, two things stay: swg's services go on
logging into the journals 1.8.9 gave them (an older version's `journalctl -u …` shows only systemd's lines; `swg-logs`
still reads them), and 1.8.9's torrent guard stays in force with its last policy, whatever the older version's card
says. A reboot ends the guard; once the older version runs, this ends both now:
```bash
sudo rm -f /etc/systemd/system/*.service.d/swg-ns.conf && sudo systemctl daemon-reload
sudo systemctl try-restart 'swg-*.service'        # back to the system journal (a reboot moves them too)
sudo nft delete table inet swg_p2p; while sudo ip rule del pref 6880 2>/dev/null; do :; done   # the torrent guard (a rule per route)
sudo nft delete table ip swg_p2pfwd 2>/dev/null   # from 1.8.11: the devices' incoming torrent ports
sudo nft delete table ip swg_portfwd 2>/dev/null; sudo ip rule del pref 6879 2>/dev/null   # from 1.8.14: the open ports (an update back removes them itself)
sudo nft delete table ip swg_grp 2>/dev/null   # from 1.8.14: exit groups that share devices evenly (an update back removes it itself)
sudo nft delete table ip swg_dns 2>/dev/null; sudo iptables -D INPUT -p udp --dport 5453 -m conntrack --ctstate DNAT -m comment --comment swg-dns -j ACCEPT 2>/dev/null   # from 1.8.14: csqtt's calls through DNS (left in place they lead nowhere)
for p in 6996 6997; do while sudo ip rule del pref $p 2>/dev/null; do :; done; done   # from 1.8.14: a server others exit through (an update back removes them itself)
```
From 1.8.11, a server that ran a **SOCKS5 exit** keeps its tunnel and its DNS rules too — the older version can't see
them, so they stay until a reboot or until you remove them:
```bash
sudo systemctl stop 'swg-s5x-*'; sudo nft delete table inet swg_s5x 2>/dev/null
while sudo ip rule del pref 6870 2>/dev/null; do :; done                                # traffic cascaded in: its DNS
sudo iptables -t nat -S PREROUTING | grep -- '--comment "\?swg-s5x-dns' | sed 's/^-A/-D/' | xargs -rL1 sudo iptables -t nat
```
From 1.8.12, a server that both members of a failover pair route through keeps its return-by-link rules — the older
version can't see them, and they send replies back by the wrong link. Remove them once the older version runs (a reboot
clears them too):
```bash
sudo nft delete table ip swg_rbl 2>/dev/null; while sudo ip rule del pref 6995 2>/dev/null; do :; done
for t in $(seq 7101 7355); do sudo ip route flush table $t 2>/dev/null; done
```
From 1.8.12, switch every WARP exit on MASQUE to WireGuard **before** going back (its account is kept): an older version
has no MASQUE exits.
A **Docker** server keeps the guard too (the same `nft` / `ip rule` line), and one started on an image older than 1.8.7
keeps two more firewall tables that version can't manage, which go on refusing connections the panel has since allowed.
Remove them on that server (a reboot clears them too):
```bash
sudo nft delete table inet swg_reach; sudo nft delete table inet swg_share
```
**Open ports on a Docker server stay open to the internet** after going back below 1.8.14: that version can't close them.
Close them in the panel first, or run this on the server once the older version runs (a reboot does it too). A Docker server
that others exit through needs it without open ports as well: its newer routing rules stay in front of the older version's.
```bash
sudo nft delete table ip swg_portfwd; sudo ip rule del pref 6879
sudo nft delete table ip swg_grp 2>/dev/null   # exit groups that share devices evenly
for p in 6996 6997; do while sudo ip rule del pref $p 2>/dev/null; do :; done; done   # a server others exit through
```
On NixOS there is a little more — see [Going back to an older build](nix/README.md#going-back-to-an-older-build).
A server's own mesh AWG params are kept on its links since 1.8.9: an older panel shows none on the server's card, and a
link it rebuilds gets the fleet's default. Each release's notes in the [changelog](CHANGELOG.md) say what else going back
from it takes.

### Backups

**Settings → Backup → Save a backup** gives you one file with everything the panel knows: users, devices, nodes, routing,
settings, traffic. Keep it somewhere other than the panel's server. With a password on it, nobody can open it without the
password, you included; without one, whoever gets the file gets everyone's access. The panel also makes a copy every night
and keeps the last seven, but those are lost together with the server.

**Settings → Backup → Restore from a backup** first shows what will change, by name. Nothing changes until you press
**Restore**, so you can check a file beforehand. A backup from a newer version is refused: update the panel first.

**I broke something**

1. Under "Copies on this server" press "Restore" next to the last good copy. If you have the copy as a file, press "Restore from a backup".
2. Look at what will change and press "Restore".
3. Changed your mind: "Undo the restore".

**The panel's server is gone, the new one has the same address**

1. If the old server is still alive, stop the panel on it.
2. Point the domain at the new server.
3. Install the panel only (the `host` role), with the same address and port, and sign in.
4. "Restore from a backup". The nodes come back by themselves within a minute, and users do nothing.
5. Sign in again: the panel asks for the old password or the encryption key, to open the saved configs.

**The new panel has another address**

1. The same, but without the domain.
2. A minute after the restore, the Backup page shows one ready command with a "Copy" button. Run it on each node.
3. Users' connections lead to the nodes and go on working. Only subscription links have to be given out again, if they led
   to the old address.

**The server of a node is gone too, or it was the same server**

1. First bring the panel back, as described above.
2. Open the node, press "Restore or migrate" and run its command on the new server.
3. When the panel asks for the old password or the encryption key, enter it: the node's keys come back with it. Without it
   everyone on that node needs a new connection.
4. If connections lead to the server's address, not to a domain, and the address is new, give them out again.

What you changed by hand in files on the server itself is not in the copy.

**The panel does not start, so it has no page.** Copy the file to its server under exactly this name:
`/root/restore.swgbackup`. Delete it there once the panel is back. With the panel installed without Docker:

```bash
sudo systemctl stop swg-panel-server
sudo /opt/swg-panel/swg-panel-server restore /root/restore.swgbackup
sudo systemctl start swg-panel-server
```

With Docker, in place of those three:

```bash
sudo docker stop swg-panel
sudo docker run --rm -it --volumes-from swg-panel -v /root/restore.swgbackup:/backup:ro \
  --entrypoint /opt/swg-panel/swg-panel-server "$(sudo docker inspect -f '{{.Config.Image}}' swg-panel)" restore /backup
sudo docker start swg-panel
```

On NixOS neither of the two exists. There you start the panel empty, with the sign-in it had, and restore on its page. If the server is
also a node, the node is stopped first, as here: an empty panel would take its devices away.

```bash
sudo systemctl stop swg-noded   # only if this server is also a node
sudo systemctl stop swg-panel-server && sudo sh -c "mkdir /root/swg-panel-old && mv /var/lib/swg-panel/* /root/swg-panel-old/"
sudo systemd-tmpfiles --create
sudo systemctl start swg-panel-server
```

After the restore: `sudo systemctl start swg-noded`

With containers it is Docker, unless your configuration says `backend = "podman"`.

Docker:

```bash
sudo systemctl stop docker-swg-node   # only if this server is also a node
sudo systemctl stop docker-swg-panel && sudo sh -c "mkdir /root/swg-panel-old && mv /var/lib/swg-panel/* /root/swg-panel-old/"
sudo systemd-tmpfiles --create
sudo systemctl restart swg-panel-access-seed docker-swg-panel docker-swg-sub
```

After the restore: `sudo systemctl start docker-swg-node`

Podman:

```bash
sudo systemctl stop podman-swg-node   # only if this server is also a node
sudo systemctl stop podman-swg-panel && sudo sh -c "mkdir /root/swg-panel-old && mv /var/lib/swg-panel/* /root/swg-panel-old/"
sudo systemd-tmpfiles --create
sudo systemctl restart swg-panel-access-seed podman-swg-panel podman-swg-sub
```

After the restore: `sudo systemctl start podman-swg-node`

**A panel older than 1.8.14** has no Backup page. Update it first, or copy two folders by hand: `/var/lib/swg-panel` and
`/etc/swg-panel` (with Docker, the install folder's `data`). They hold keys and passwords: keep them private. Without
`/etc/swg-panel/tls` a self-signed certificate is not the one your nodes trust, and they do not come back by themselves.

**Nodes older than 1.8.14** come back too. Do not restart them while the panel is away: an older one that starts again before it
has reached the restored panel drops an exit you added after the backup. The `panel-address` command takes care of this itself, except on
NixOS: there, create such an exit again.

### Recover / reinstall without losing anything

- **Re-running any installer is safe.** It notices there’s already an install and **keeps your data**
  (login, certificate, users, servers) — handy if a command got interrupted, or to change an option.
- **Rebuilding a VPN server?** Run the recovery helper on it and it finds the server’s leftover identity so
  it rejoins your panel **without re-enrolling**:
  ```bash
  sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- recovery
  ```
- **Server box gone for good?** When the old machine is truly lost — nothing left to recover from — the
  panel can **rebuild** the node onto fresh hardware from the identity *it* holds: the same public keys, so
  every config and QR already handed out keeps working. It shows exactly what the rebuild will change
  before the token rotates. Open the node in the panel and rebuild it.
- **Lost the whole panel box?** Install the panel on a new one and restore your backup: see [Backups](#backups).

### Switch between bare-metal and Docker

Changed your mind about how a server is installed? You can **convert** it in place, keeping everything.
Just re-run the installer asking for the *other* method — it offers **convert · keep · abort**.

To move a server **to bare-metal**:

```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- master
```

To move it **to Docker**:

```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- docker master
```

It stages the new version fully **before** removing the old one, so the switch takes only a few seconds and
your users barely notice. (A “master” box can convert as a whole, or just its panel half or just its
server half.)

### Uninstall

Removes swgPanel, asking about **each piece** first (the panel, a VPN server, the VPN software, any
turn-proxies) — nothing goes without a yes, and you can keep your users/servers data for a future
reinstall:
```bash
sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)" -- uninstall
```

## A few things worth knowing

- **You decide how private it is.** A person’s keys are always created in your browser. **By default**, the
  panel keeps each config **encrypted**, locked with an **encryption key that only you hold** — so you can
  re-show a QR code any time you’re signed in, while the server itself can never read anyone’s secret key.
  You set that key up once, under **Settings → Client configs**. Want nothing kept at all? Switch the same
  setting to **off** and the panel keeps only the public parts (public key, address, preshared key); the
  secret key is then shown **once** and never stored anywhere.
- **Your control panel can be kept off the internet entirely.** By default your servers and your
  browser arrive through the same door. Under **Settings → Panel access** you can switch the panel's
  pages to **your server only**, reached over an SSH tunnel — and the address your servers use then
  answers **only what a server, the CSQTT app or a program with a control API token asks for** and nothing else. Your servers don't notice.
  Neither can it lock you out: both addresses keep working until you open the new one and confirm it,
  and everything goes back on its own if you don't.
- **A new address for the panel is tried before it is saved.** Change its address, port or certificate under **Settings →
  Panel access**, and the panel answers at the new place while the old one goes on working. Open the new one to finish; if
  nobody does, everything stays as it was.
- **A hiccup won’t lock anyone out.** If the panel is briefly unreachable, your servers keep running with
  the access they already have and catch up on the next check-in. They also keep watching their **exits**: the
  traffic of one that dies meanwhile moves to its backup, is held by its kill-switch or, with neither, leaves by the server's
  own address, and returns when the exit works again.
- **A server that reboots while the panel is away** gets its routing back only when the panel answers. Until then an
  interface that goes out whole by an exit with its kill-switch on has no internet, a few seconds during the start aside,
  and does not reach the networks behind devices. The same holds for an interface set to an exit group itself, if without a
  working server that group blocks, or goes back to a default exit that is another server, another group that blocks or an exit
  with its kill-switch on.
  Other WireGuard and AmneziaWG interfaces leave by the server's own address, those in Routing mode and those left on Auto
  too, whatever their rules or the server's default rules say. Users of WDTT and CSQTT servers have no internet.
- **Servers that reach the panel through Cloudflare see an occasional 502.** Cloudflare now and then answers a server's
  check-in with a 502 of its own: the server logs one line (`sync HTTP 502: … Bad gateway`), skips that check-in and
  its users stay connected as they are. To be rid of it, let the servers reach the panel directly — a DNS-only
  (grey-cloud) record for the name they use, or an `/etc/hosts` line on each server that points the name at the panel's
  own IP (on a Docker server, an `extra_hosts:` entry for the `swg-node` service in `docker-compose.yml`). This works only
  for a panel with a public certificate (Let's Encrypt) that answers on the port in its address: a panel on a Cloudflare
  Origin certificate, or one that lets only Cloudflare in, must stay behind Cloudflare — there the 502 is harmless.
- **Force-DNS sees encrypted DNS; it doesn’t stop it.** In the Force-DNS routing mode a server answers its
  users’ ordinary DNS and routes by the site names it sees. A device that uses its own encrypted DNS (DoH, DoT
  or DoQ) is marked instead of cut off: its rules by site name don’t match, its rules by IP still do. To stop
  encrypted DNS, turn on the interface’s **DoH / DoT / DoQ** block.
- **AmneziaWG 3.1 needs a 3.1 app.** These connect: Amnezia VPN 5.0.1.5 or newer, AmneziaWG on iPhone
  and Mac (App Store), on Android (the GitHub release — the Google Play build is still 2.0) and on Windows,
  WG Tunnel 5.6 or newer, FreeTurn 4.3, WINGS V 6.1, Rawline 1.2.1 and RawlineMobile 1.1.7 or newer. These cannot:
  the Google Play AmneziaWG, Keenetic and MikroTik routers — and Amnezia VPN 5.0.0.5 or older imports a 3.1 config without complaint and never
  connects. The server needs 3.1 too (its AmneziaWG kernel module, or `amneziawg-go` where there is none,
  and its `awg` tools); on one that isn't, the switch is greyed out and says which part. 3.1
  uses a little more CPU for its header masks, and on a server whose CPU is already full it lowers the top speed; no
  setting takes that back.
- **Blocking by site name, per mode.** **Hybrid SNI** and **Kernel SNI** refuse each connection to a blocked name and
  never block another site on its address. **Force-DNS** blocks by the address a name resolves to, so a blocked site
  that shares its address with an allowed one stays reachable. Domain **block lists** (ads, malware) run on Force-DNS
  and Hybrid SNI only — on Kernel SNI they are too long for an in-kernel scan. A Kernel SNI site rule matches the site
  and its subdomains, and can also catch a longer name that carries it inside (`example.com.evil.net`). No mode sees
  a name hidden by ECH, or a request sent inside a connection already open to another site on the same server.
- **A rule for chosen people covers the devices a server can tell apart.** Their WireGuard and AmneziaWG devices
  always; WDTT and csqtt devices only where the server's build can prove which user is sending — the same builds as
  in **Who can reach a device** — and the rule's row says how many devices it doesn't cover. A server running an
  older version applies such rules to nobody until you update it, and its card says so. They match site names in
  every mode that does, **Kernel SNI** included — except on a server whose kernel can't tie an address to its device:
  there they match by IP address and network only, and the rule's list says so. On **Kernel SNI**, an address or
  network **Block** rule that overlaps a site-name rule blocks those sites whatever order the two rules are in, for
  everyone as for chosen people: the site name is checked after the address. Going back to an
  older panel and saving an interface there drops the chosen people from its rules for good. Going back to an
  older version on a server that ran these rules — or, on **Hybrid SNI** or **Kernel SNI**, a **Block** rule below an
  Exit or Direct rule — run `nft delete table inet swg_smart` on it once: it rebuilds its routing within a minute.
- **The address is one per interface and server.** Every rule that sends one interface through that server
  leaves by it — it's a property of the pair, not of a single rule, which is why it shows on all of them.
  The far server needs no update: even an older one applies it. An older panel ignores it while it runs —
  the rules keep forwarding to the right server and that server picks the address itself — and it starts
  applying again when you upgrade. If a server stops reporting an address something is pinned to, the rule
  says so: traffic would leave with a source that server can't receive replies on.
- **A server's routing list applies to traffic cascaded in once that server is updated.** Until then it sends
  all of it out the list's **Everything else** as a plain default — or out its own address when that is Direct or
  Block — and its card says so. Traffic an interface pins to one of that server's addresses skips the list, as it
  skips a plain default. An interface whose own **Everything else** is left on **Node default** goes through the
  server's list after its own rules; on **Hybrid SNI** and **Force-DNS** a more specific site in the server's list
  wins over the interface's broader one, and the interface's rule says so. Once the list has a rule for this
  server's own clients, its interfaces set to **Auto** are routed by it the way a smart interface is: their IPv6 is
  dropped, and on **Hybrid SNI** or **Kernel SNI** they lose HTTP/3 too. A list with only **Everything else** changes
  nothing for them. Clients cascaded into a **Hybrid SNI**
  or **Kernel SNI** server lose HTTP/3, as on a smart interface. Their traffic is counted on the dashboard of the
  server they connected to. Going back to an older version on a server that ran such a list: run
  `nft delete table inet swg_smart` on it once (and on **Kernel SNI** also `ipset destroy swga`).
- **An onward hop hides the clients from the last server.** Traffic a server's list forwards one hop further reaches
  that server as coming from the middle server, so abuse is traced through the middle server's connections. A
  server behind heavy filtering that cascades everything to a neighbour shows its own links abroad as down under
  **Full mesh**; switch the fleet to **On demand**, which never creates them.
- **A default exit now also catches routed traffic.** Traffic another server sends through this one by a routing
  rule now leaves by this server's default exit, as whole-interface forwarding always did — with the exit's
  kill-switch on, it now stops when the exit is down instead of leaving by the server's own address.
- **Two servers can't share a subnet across a cascade.** An interface's traffic is never sent to a server that uses an
  overlapping subnet itself, or that another server already sends one — the installers' 10.8.0.0/24 and 10.9.0.0/24,
  or a server added from another panel — because its replies couldn't be told apart. Rules toward that server are
  skipped for the interface, a forward to it is off (its traffic leaves by this server's own address), and the
  sending server's card names both sides; give one of them a different subnet.
- **Torrents run fastest over TCP.** Through the tunnel a torrent client's default mix of µTP and TCP downloads
  several times slower than TCP only, because other torrent clients send µTP in packets too large for the tunnel, which
  the server has to split, and no server setting changes that. Where torrents get through, the subscription page shows a magnet beside the config's name; tap or
  hover it for the setting to use: TCP only, or µTP-TCP mixed mode *Prefer TCP* (qBittorrent: *Options → Connection* /
  *Advanced*). Where torrents are blocked there is no magnet.
- **Each WireGuard / AmneziaWG device has its own incoming torrent port.** Where torrents leave by the server's own
  address — a server on *Direct*, or an interface whose own choice is *Direct* — every such device gets a fixed port
  (20000–29999, the same on every server it is on), and the server forwards it from its address to the device on a
  WireGuard or AmneziaWG interface (one per server: its primary connection there): other torrent clients can connect in, which
  is what seeding and private trackers need. The magnet's bubble then opens with that port; set it as the client's
  listening port and turn off the random port at startup. Each server has the 10,000 ports to itself, and a device keeps
  its port. In rare cases — once the panel has handed out 10,000 ports, or after a server is transferred in — two
  devices on one server can hold the same port: the one that held it there first keeps it (after a transfer, the device
  this panel already had), and the other gets a new port, free on all its servers, or, when none is, keeps its own and
  is not forwarded on that server. The bubble shows the port only where it is forwarded to this device. Where nothing is
  forwarded — a WDTT or csqtt connection, a Docker node in bridge mode, a port another program on the server already
  uses — the bubble shows no port. Keep 20000–29999 free on the servers: the panel refuses it for a new interface,
  turn-proxy, WDTT or csqtt server, or dial-in exit. A switch to Block also ends the incoming connections already open.
- **A busy server moves its connections to a fast lane.** When forwarding keeps a server's CPU at 70 % or more, it hands
  the connections already under way to the Linux kernel's fast path, which skips the per-packet rules, and takes them
  back once its CPU stays 20 points lower for about a minute. While the fast lane is on, traffic by category and Top
  destinations are read from short samples, and a new block can take a few seconds to cut a connection that is already
  open. Each server has its own start, or Off: its settings (the gear on its card) → Datapath → Fast lane.
- **In Docker, the panel keeps port 80 for its certificate.** With a Let's Encrypt certificate (for a domain or the
  bare IP), the panel's container holds the server's port 80, so it renews on its own with nothing to set up. Another
  certificate tool on the same server (your own acme.sh or certbot) then can't use port 80: give it hooks that stop the
  panel for the few seconds it needs, `--pre-hook "docker stop swg-panel" --post-hook "docker start swg-panel"`. If
  something else already held port 80 when you installed, the panel names it when its renewal fails.
- **It’s early.** This is a Beta — great for tinkering and small setups, not yet for anything critical.

## Learn more

- **[Technical guide](README.technical.md)** — architecture, every install option and flag,
  Docker by hand, converting, smart routing, backups & security, and troubleshooting.
- **[External API](API.md)** — the read-only REST surface, Prometheus metrics and webhooks; the control API, for a bot or a script that manages users; and the CSQTT app's own API.
- **[NixOS](nix/README.md)** — the flake, both delivery methods, and moving a server you already run onto it.
- **[For LLM agents](AGENTS.md)** — the unattended contract: the environment variable for every prompt,
  health probes that need no credentials, and the handful of things an agent must never touch.
- **[Русский](README.ru.md)** · **[Техническое (RU)](README.technical.ru.md)**

## Special thanks

swgPanel integrates several excellent open-source projects — huge thanks to their authors.
Licences, pinned commits and source for everything we build or bundle: **[THIRD-PARTY.md](THIRD-PARTY.md)**.
Note that **csqtt is noncommercial-only** — commercial use needs a separate licence from its author.

**Turn-proxy forks** — wrap WireGuard/AmneziaWG through VK TURN relays to get past tough blocks:

- [WINGS-N](https://github.com/WINGS-N/vk-turn-proxy) — ❤️
- [hackdiaz](https://github.com/hackdiaz-dev/free-turn-proxy) (formerly samosvalishe — proxies installed from samosvalishe keep running, and now update from its new repository, hackdiaz-dev/free-turn-proxy)
- [anton48](https://github.com/anton48/vk-turn-proxy)

**WDTT** — the self-contained, key-owning VPN server the panel runs as an interface, and the apps people connect with:

- [amurcanov](https://github.com/amurcanov/csqtt) — the original, and csqtt, its successor
- [luminescq](https://github.com/luminescq/focsq)
- [Endlad2](https://github.com/Endlad2/LaLune)
- [ildarmaga](https://github.com/ildarmaga/wdtt)
- [Ivan4537](https://github.com/Ivan4537/WDTT-Plus)
- [SpaceNeuroX](https://github.com/SpaceNeuroX/proxy-turn-vk-android)
- [lebrit](https://github.com/lebrit/qwdtt-legacy-android)
- [vnenapravo7-source](https://github.com/vnenapravo7-source/mcrf) — MCRF, a client for csqtt, WDTT and WireGuard on Android and
  [Windows](https://github.com/vnenapravo7-source/mcrf-desktop)
- [ttrroyy](https://github.com/ttrroyy/MRTT) — MRTT (a server on qWDTT's core with its own app: VK Teams by default, a VK or MAX account as fallback), [Rawline](https://github.com/ttrroyy/Rawline) (desktop) and [RawlineMobile](https://github.com/ttrroyy/RawlineMobile), clients for csqtt 2.5, MRTT (from Rawline 1.2.3 and RawlineMobile 1.2.0), WDTT and hackdiaz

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
