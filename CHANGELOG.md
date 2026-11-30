# Changelog

All notable user-facing changes to **swgPanel**. This file starts at `1.3.11-beta`;
earlier releases predate the changelog — see the git history. · Русский: [CHANGELOG.ru.md](CHANGELOG.ru.md)

## [Unreleased]

### Added

- **People pick their own app on the subscription page.** A connection's card names its app as "<app> by <author>";
  where more than one app on that device can connect, the badge opens the list — your default app first, marked
  Recommended, then every other app that fits, each with its author and how it imports (one tap, scan the QR, paste the
  link). The pick is kept on that device for every server of the same kind, and the card's link, QR, Start and download
  follow it; the cards keep their order, the page does not move, and a pick that no longer fits (the server changed
  line, the app was retired) quietly falls back to your default. After a pick, the page offers the same app for the
  other connections it also works for ("Use it there too"). Slow plain-mode apps, and command-line clients on a phone,
  are listed only where they are your default. Once per device the badge rolls through the other apps, to show it can
  be tapped. On a turn proxy's card the word beside the badge now names the server's author instead of WG / AWG.
- **WireGuard and AmneziaWG cards pick their app too.** The card reads "AmneziaWG · AmneziaVPN", and its list holds
  every app that imports the config on that device: AmneziaVPN (the default), AmneziaWG, WireGuard, MCRF, and now
  Rawline / RawlineMobile (all four operating systems) and WINGS V (Android). Start opens the app picked — AmneziaVPN by
  its vpn:// link, Rawline by rawline://, WINGS V by its own profile link; an app without a link of its own gets the
  config file saved and the steps to import it. "Get <app> manually" lists that app's own downloads; MCRF's engine
  packages, which the app fetches itself, are no longer among them. WINGS V keeps an old profile of the same server on
  a new import, so its card says to delete that one first.
- **The subscription page has its own computer and tablet layouts.** On a computer (and a tablet on its side) your
  devices and their connections are listed down the side, and one connection is shown beside them: its QR, its app,
  Start with what it opens, and the other actions by name, with the config or link next to the QR to copy — Download
  there saves that file rather than a picture of the QR. A tablet held upright shows the devices as tabs above the card.
  Phones keep their layout. Every pop-up (the app and connection lists, an import hint, the enlarged QR) now holds the
  keyboard focus, and the page behind it can't be reached until it closes; the Download button's label says what it
  saves (the QR, the config or the link).

- **MRTT, a csqtt fork.** A csqtt server's fork can now be MRTT (ttrroyy's fork of csqtt, built by us with the panel's
  integration), chosen when it is created or switched later from amurcanov's csqtt and back: for the MRTT app (Android,
  with MAX calls) and Rawline, which open its mrtt:// link in one tap on the subscription page, with its own app choice
  per OS. The server keeps its users and their passwords across a switch; the iPhone app does not connect to it. A panel
  that has saved its own list of turn proxies offers MRTT once it is ticked in Settings → Turn proxies.

- **Two more client apps: MCRF and Rawline.** MCRF (Android 10+, Windows) connects to csqtt 2.1 and 2.5 and every WDTT
  server — one-tap on Android — and imports plain WireGuard / AmneziaWG configs; its download is the app's own newest release, never a beta
  or an engine pack. Rawline (Windows, Linux, macOS) and RawlineMobile (Android) connect to csqtt 2.5, WDTT and
  hackdiaz servers, one-tap too: Start opens the app with the server through its rawline:// link — on the desktop
  after one "Open the app, or install it?" — instead of showing import steps. On hackdiaz their relay transport is
  udp, like the FreeTurn app's (tcp can be picked in Settings). Rawline does not speak csqtt 2.1, so it is not offered
  there, and on csqtt 2.5 its uploads of many small packets are slower than in the CSQTT app (its download says so).
  Where no default app is saved, a one-tap app now leads: on the desktop Rawline replaces PWDTT on WDTT servers, La Lune
  on csqtt 2.5 servers and the command-line client on hackdiaz; ildarmaga's Android users get MCRF instead of
  WDTT-Plus; csqtt 2.5 servers are now offered on macOS. A saved default stays as it is.

- **Failover nodes: a spare server that takes over with no new config.** A node's page → the shield → *Add failover
  node* makes a second server a live, read-only copy of it — the same interfaces, keys, ports, subnets, AmneziaWG
  parameters and peers, its WDTT servers (same identity), csqtt servers and turn proxies (same wrap key), with its speed
  and volume limits — so if the node goes down, pointing its domain at the spare is
  the whole failover: devices reconnect there and nobody re-imports. The preview first says what stops it (an interface
  key or WDTT identity not in the Encryption Vault, one the panel never captured) and what is worth knowing (the UDP
  ports to open on the spare's firewall, anything clients reach by IP, a domain that does not point at the node, what is
  not copied: exits). Both pages carry a *Failover* badge and panel: who is serving, every copy not ready yet with what
  to do (*Unlock vault*, *Re-sync* an old copy, update AmneziaWG), a turn proxy only the spare runs with a *Remove*, and,
  while the node is down, "point its domain at …" with the address. The spare's settings follow the node and cannot be edited on it. *Detach*
  keeps the peers on the node (the copies go) or moves them to the spare for good, client configs unchanged; removing
  the node moves them the same way. A fleet without a failover node runs none of it.

- **A Limits button on a user's and a device's QR page.** It replaces Set expiry and holds all three: the access date, the
  speed limit and the volume limit (with what is used so far), in one sheet with one Save. The button shows how many are
  set, and turns amber while the person or device is slowed and red while it is cut off. Edit user and Edit peer keep the
  same fields.
- **Volume limits on users, groups and devices.** Edit user, the group editor and Edit peer each have a Volume limit:
  download and upload, or one combined figure, in GB, per day, week (from Monday), month, or in total, and at the limit the
  device is either cut off or slowed to 1 Mbit/s (one 1 Mbit/s for all of a person's devices on a server). A group's limit
  is one budget for all its members; a person's own, their device's and their group's limits all apply, and whichever runs
  out first acts. The editor shows what has been used in the period you pick, before you save, and when it resets. The panel counts from its traffic history every 30 seconds, with nothing on the nodes; a cut-off
  works like an expiry, WDTT and csqtt included, and lifts on its own when the period resets. The subscription page shows
  used and left, and a cut-off person sees "Limit reached" with the day access returns. With the traffic history off, no
  volume limit is enforced, and the editor says so.
- **Speed limits on users, groups, devices and deployments.** Edit user, the group editor and Edit peer each have a
  Speed limit: download and upload separately, or one combined figure, in Mbit/s; a deployment gets its own from the gauge
  on its row in Edit peer. The most specific one applies — a deployment's own, then the device's, then the user's, then
  the lowest of their groups' — and each editor says which one a record falls back to. A user's or a group's limit is one
  budget per server, shared between the devices in use, so someone on two servers can reach it on each. The node enforces
  it in the kernel, with no cost to a node or a device without one. Live tints a device's rate amber while a limit is
  holding it, the device's view shows the limit each deployment runs under, an editor warns about a node whose version
  cannot enforce it, and a limiter a node could not load shows among its issues — nothing is cut then; the traffic runs
  unlimited.
- **A node short of CPU hands established connections to the kernel's fast path.** When a node's CPU stays at its start
  or more under real traffic — 70 % by default, set per node in Node settings → Datapath → Fast lane (50 to 90 %, or
  Off) — a connection past its first 32 packets skips the firewall rules entirely, and the CPU they cost is freed. Every
  5 seconds the node puts every connection back on the rules for half a second and reads its statistics there, so while
  it is on, a block, a cut or a routing change reaches a running connection within one pass (5 seconds) instead of on
  its next packet, and Top destinations and the internet lane are rougher. It turns itself off after a minute 20 points
  below its start, so a node that never reaches its start never runs it.
- **The torrent filter can keep no exceptions.** "Ports the torrent filter never cuts" (Settings → Geo data providers →
  Blocking, and per node in Filters & abuse) has a No exceptions choice: while a device is flagged, every connection it
  makes to a port from 1024 up — its VPN, calls and games too — is treated like its torrents, cut or routed with them.
  Who gets flagged does not change: game and call traffic still never counts toward a flag. A cleared list is still
  refused, and now says to pick No exceptions instead. A node not yet updated keeps its built-in list, and its card
  says so.

- **Nodes can compress what they send the panel.** Settings → Network → Node uploads → Compress (off by default):
  each node gzips the state it sends every few seconds, about a third of the bytes for a few milliseconds of its CPU —
  for a panel whose inbound traffic is limited or paid for. A node older than the panel sends it uncompressed, and a
  node whose compressed uploads are refused on the way (a proxy that rewrites them) falls back to uncompressed by itself.

- **A WDTT server can change its fork after it is created.** The WDTT-proxy sheet has a Server fork field: amurcanov,
  ildarmaga, Ivan4537 (WDTT-Plus) and SpaceNeuroX (qWDTT). Every WDTT fork speaks the same protocol, so a switch keeps
  the server's users, passwords, links, address and key — nobody re-imports anything. Before it runs, the sheet says how
  many users the server has and what a device connected at that moment will see: on amurcanov and qWDTT it carries on by
  itself within about half a minute; ildarmaga and WDTT-Plus need the VPN turned off and on once, as after any restart of
  theirs. It also names the extra flags, and RAW mode, that go with the old fork. The node checks that the new fork
  stays up and goes back to the old one by itself if it does not, and the card says why. A node is updated first; until
  then the field says so. A fork changed by a direct API call is no longer applied to a running server unchecked.

### Changed

- **One name for each level: users → devices → connections.** The screens called a person's device a "peer" in some
  places and a "device" in others, and its config on one server a "deployment" or a "target". Every screen now says
  device and connection — in Russian «устройство» and «подключение»: the Devices tab and list, the users grid, the device
  editor and its Connections, the Overview, node and interface pages, Settings, the subscription page, the activity log
  (rows already on disk included) and the panel's messages. On a phone the users list puts a row's status before the name,
  so its device count has the second line to itself. Stored names, the API's fields and values (`by=peer`), a config's
  own `[Peer]` section and "connections" for live traffic do not change.
- **Every device gets its incoming torrent port on a big fleet too.** A device's port was unique across the whole fleet,
  so past 10,000 devices with a WireGuard or AmneziaWG connection a device got none, without a word. Now each server
  has the 10,000 ports to itself, and a device's port is still the same on every server it is on. A device keeps its
  port. In rare cases — once the panel has handed out 10,000 ports, or after a server is transferred in — two devices on
  one server can hold the same port: the one that held it there first keeps it (after a transfer, the device this panel
  already had), and the other gets a new port, free on all its servers, or, when none is, keeps its own and is not
  forwarded on that server. The subscription shows the port only where it is forwarded to that device — the one to set
  in the torrent client.
- **The panel keeps up with more users.** Saving `users.json` at 10,000 users takes about 55 ms instead of about 385:
  the roster is serialised once, without indentation (a third smaller), for the file and its backup alike. The panel
  accepts 128 waiting connections instead of 5, so nodes reconnecting together after a panel restart are no longer
  refused. A server's sync now reads only that server's devices, and syncs and refreshes of an open page share one
  parsed `users.json` until it changes, instead of each parsing it again: at 10,000 users a sync costs about half what
  it did. The console no longer freezes for seconds on a big fleet: at 10,000 users the Overview's longest pause on a
  mid-range laptop is about 0.4 s instead of 4, the Users list's 0.2 s instead of 1.9. An open console no longer
  downloads the whole user list every 5 seconds, only when something in it has changed: at 10,000 users each refresh
  carries about half the data, and most are answered in milliseconds instead of about half a second. The first sync
  after a change no longer reads `users.json` twice — the traffic history now uses the copy the sync reads: at 10,000
  users that sync takes about 250 ms instead of 420. The Peers screen pauses about 0.2 s instead of 0.35 at 10,000
  devices.
- **A busy node no longer runs out of room for connections.** Every connection through a node takes a place in the
  kernel's connection table, and a full table refuses new connections for every user at once. The kernel makes it small:
  8,192 places on a 1 GB server. The node now raises it to 65,536 places for each GB of RAM, and never lowers a larger
  value you set; on a Docker node the installer and the update do it on the host. The node page warns from 80 % full.
- **A node taking on thousands of peers at once no longer reads offline.** It used to apply every new peer before it
  reported again — 2,500 peers were one stretch of minutes on a small server, so the panel showed the node offline and
  sent its offline webhook. It now applies peers for at most 10 seconds at a time, reports, and goes straight on; the
  peers arrive just as fast.
- **A big block list no longer eats a Hybrid SNI node's memory.** A pulled hostname list of a megabyte or more is no
  longer copied into the node's memory twice: the SNI reader looks names up in the list file itself. A node with a
  1.2-million-name block list held about 580 MB for it, nearly twice that for a moment at the daily list refresh; the
  names now stay in the file. What is routed or blocked does not change. Force-DNS and Kernel SNI
  still load the names, as they need them.
- **A full WDTT or csqtt server says so instead of failing in silence.** Each one has a fixed number of addresses for its
  users — 249 on WDTT and csqtt 2.1, 248 on csqtt 2.5, the size of its subnet on qWDTT — and the user past it used to be
  created as usual and then could not connect. The interface list in New peer and Peer targets now shows each server's
  users against that number (red when full), and the panel refuses one more there, naming the server. Blocked and expired
  users count: their seat is kept, so unblocking one always finds an address. A change that would give a server fewer
  addresses than the users it holds — a smaller qWDTT subnet, another WDTT fork, RAW on, csqtt 2.1 → 2.5 — is refused too,
  saying how many users to move first. A server that filled up some other way — an import, a transfer — gets a line on its
  node card: how many users cannot get an address.
- **New users are spread over the VK call links by the users each link really serves.** A link's load used to count
  every user holding it; now blocked and expired users, and users whose devices are all plain WireGuard or AmneziaWG
  with no turn-proxy in front, no longer count. A user with no device yet still does, so users created one after
  another are still spread out.
- **Traffic statistics no longer slow a busy node down.** Top destinations, the internet lane and Traffic by exit were
  counted by firewall rules that every forwarded packet read, one copy for each client subnet and category: up to 1,450
  rules a packet on a node with 11 subnets, most of the CPU a packet cost. They are one rule per category now, and above
  about 10 Mbit a node counts a sample of the packets and scales it up, so **above about 10 Mbit these three figures are
  estimates** (within a few percent over a minute, a little rougher in a single 5-second reading); below it they are
  exact, as before. Per-person traffic, the traffic totals and Top talkers are not affected: they never came from these
  rules. Day, week and month views of a destination or an exit now count a quiet minute as zero, so a short burst no
  longer reads as if it had lasted the whole hour or day.
- **Routing rules cost a packet a fraction of what they did.** A node with routing rules made every packet it forwarded
  read the rules of every interface, even a reply from the internet that none of them could match: about 235 rules a
  packet on a node with 11 client subnets. A packet now reads only the rules of the subnet it comes from, and a reply,
  the tunnels' own packets and traffic passing through read a few, however many subnets the node has. The rules beside
  them follow: the free blocking (SMTP, QUIC, port scans) and the encrypted-DNS check cost a packet from anywhere else
  one rule, an IPv6 packet two, and the rules that drop IPv6 on routed interfaces and reset a connection's first hit in
  the SNI modes are one rule each, not one per subnet and interface (about 40 a forwarded packet read on a node with 11
  subnets, now at most 5). What each rule decides is unchanged, and so is its order.
- **samosvalishe's fork is shown as hackdiaz, no longer hack-diaz** — on the panel, on the subscription page and in server
  names built with `{fork}`, where importing the link again can add the server a second time, under the new name. Its
  GitHub account stays hackdiaz-dev, and its servers and settings do not change.

### Fixed

- **A csqtt server on a full disk is no longer restarted every few seconds after a version switch fails.** A failed
  switch is remembered, so the node does not try the same build again on every sync. On a full disk that memory could
  not be saved, and every sync stopped and started the server again, cutting its users each time. The node now also
  keeps it in memory. And switching a stopped server's version says the truth: it moves at once and starts on the new
  version when you start it, with nothing checking it before then.
- **Moving the panel from its IP address to a domain with a Let's Encrypt certificate works.** A panel installed with a
  self-signed certificate (or none) had no acme.sh, the program that gets Let's Encrypt certificates, so the move failed
  with "acme.sh not found". The panel now installs acme.sh the first time it needs it, the same way the installer does
  (cron first, so the certificate renews on its own). A server that cannot reach GitHub gets the two commands that
  install it by hand. And on the same port, the move asked Let's Encrypt for a certificate naming the old IP address
  too, which Let's Encrypt refuses, so the whole request failed; the old IP address is now left out.
- **A WARP exit can be created on networks that block Cloudflare's WARP registration address.** Some Russian
  providers block `api.cloudflareclient.com` by name while the WARP tunnel itself works, so the node could never
  register and the exit stayed "registration failed". When the registration gets no answer, the node now tries once more
  with its connection opening split so the name is not read, and keeps doing so for later registrations. If even that
  is blocked, the exit says the network blocks WARP registration.
- **`master` on a server that holds only a node converts the node and stops there.** Running the installer with
  `master` to move a node-only server between Docker and bare-metal took the panel's road: the check before the move
  promised a panel that wasn't there, then the move stopped with "couldn't stage the panel state" and left a marker that
  offered the same failing move on every later run. It now says the server has only a node and which panel it belongs
  to, converts the node, and says afterwards that no panel was installed (`host` adds one). A marker left by the old
  attempt is cleared on the next run.
- **A WARP or WireGuard exit on a server whose IPv6 goes nowhere now switches to IPv4 by itself.** WireGuard looks up
  the exit's server name once and takes its IPv6 address on any server that has IPv6 configured, whether or not that
  IPv6 reaches anything — so such an exit never connected, while its latency column (always measured over IPv4) showed
  the server as reachable and the row blamed a network blocking WARP. When the tunnel gets no answer over IPv6, the node
  now points it at the server's IPv4 address on the live device, within the first pass and before it fails over; a
  tunnel that loses its IPv6 later moves the same way once its session has expired. If IPv4 gets no answer either, it
  goes back to IPv6 and keeps trying both, so an exit that works only over IPv6 recovers once IPv6 does. The exit row
  says which family it dials and whether IPv6 got no answer, and the advice about networks that block WARP now appears
  only once both families have been tried.
- **An exit no longer cuts a VPN interface's clients off the panel and other containers on a Docker node.** Docker
  hands a published container's traffic to its own internal network before routing, and an interface with an exit sent
  that traffic out of the exit, so a Docker master's panel (and the subscription page, or any other published container
  on the box) stopped loading for that interface's clients. The node now routes its Docker networks directly, beside its
  own client subnets. And when the panel's files get no answer at all, its loading screen now says the connection is
  failing instead of blaming an interrupted update.
- **WARP and WireGuard exits come up on Ubuntu 25.04 and later.** From 25.04, Ubuntu limits `wg-quick` to configs in
  /etc/wireguard, and a node keeps its exits' configs elsewhere (they survive a Docker container being recreated), so
  every such exit failed with "wg-quick: … exits/….conf: Permission denied". Install and Update now add a read-only rule
  for exactly that directory to /etc/apparmor.d/local/wg-quick, and uninstall removes it. Where it could not be added,
  the exit says so in plain words instead of the raw error.
- **Undoing an edit no longer leaves an editor asking to discard it.** Edit user, Edit peer and the group editor now ask
  on close only when something still differs from what they opened with. A date removed with its Clear button now asks
  too; before, the editor closed without a word and the change was lost.
- **Device access says when a device is reached over WG only.** On a qWDTT 1.4.3 server, whose build vouches for the WG
  path and not RAW, a device at "Same user and their groups" is unreachable by others while it connects over RAW. The
  reach and group bubbles now say "not over RAW" beside it, and a Private device there at "Everyone on this node" warns that it is not
  protected over RAW.
- **A WDTT or csqtt server keeps its protections when its outbound NAT fails to write.** For that pass the node also
  dropped the server from its tunnel firewall, its MSS clamp and the LAN block, and a WDTT server's RAW tunnel was
  skipped altogether. Only the NAT is retried now; everything else stays in place.
- **A node waiting for a reboot is told to reboot, not to update.** When the running kernel had no AmneziaWG module but
  a newer installed kernel had one built, the panel said "running Update rebuilds it", and every update spent minutes on
  a build that could not succeed (the running kernel's headers were no longer available). The panel now names the kernel
  that has the module and says to reboot the server, with no "Run update" or "repair node" button for it, and an update
  skips the build when it cannot succeed (the running kernel's headers can no longer be had, or the module does not
  compile on it) and says the same in one line.

- **Moving a device to a full turn server no longer leaves it on neither.** Peer targets applied a Deploy as separate
  steps: the new deployments, then the address changes, then the removals. When the new server refused the device (its
  address pool was full), the old deployment was still removed. A Deploy is now applied as a whole or not at all: if any
  part is refused, nothing changes and the sheet lists every reason. A Deploy whose answer was lost can be sent again
  safely, and a sheet that is out of date (the device was changed in another tab) asks you to reopen it. A new
  deployment at an address another device already holds on that interface is now refused, as an address change there
  already was; before, both were stored and the node refused one of them on every sync.

- **SNI mode says so when another program holds its packet queue.** The SNI classifier never checked that the kernel gave
  it the queue: with another program on queue 0 (an intrusion-prevention tool, a leftover reader) it saw no traffic,
  routed and blocked nothing by name, and the node still reported it running. It now exits with a log line naming the
  cause, the node card shows the SNI parser down, and the node tries again once a minute.
- **One-click address changes on a Docker panel no longer fall back to a 10-second delay for good.** A request the panel
  was still writing made the host's helper start back to back until systemd disabled its watch until the next reboot. The
  helper now waits for the write in the same run.
- **Top destinations under Kernel SNI.** A category's rate was counted twice when its address was both in its IP list and
  learned by name (a 210 KB/s download read about 430), a provider category showed as two rows, one with a raw id, and
  the rate refreshed every 5–10 seconds instead of every 5. Each category is one row with its name now; where both
  engines see it, the larger of the two counts. Provider categories also read by name in the ranged views.
- **A deleted node's live chart file is removed** with it; the panel's next start removes those left by earlier removals.
- **The Protection card no longer shows a burst of torrents every time a node restarts.** A node's first report after a
  restart arrives before it has read its torrent guard, and the panel took the missing count for zero: the next report's
  lifetime count then read as one 5-second burst, hundreds of thousands of torrents an hour on the card at every restart
  of the node's service. The panel now keeps the last count until the node reports it again, for nodes of any version.
- **A mistyped command no longer re-installs instead of uninstalling.** `bootstrap.sh` handed every word it did not
  know to the installer, which ignores what it does not read, so `-- uninstal`, or an `uninstall` that a copy and paste
  on a phone had changed, ran a full re-install on the server being removed. A word it does not know now stops the run
  before anything happens, names the command it may have meant, and shows a hidden character if the word holds one.
  `--uninstall` and `--update` work as well, and so does `uninstall` without the `--` in front of it.
- **The node on a Docker master no longer stays "waiting for connection" after a re-install.** While the panel was down
  during the re-install, the node could re-point itself at another local port of the server and save that address
  ahead of the one in `.env`; the panel's own local port was not among the ones it tried, so it never came back. It now
  tries the address it was configured with and the panel's local port first, and a master install clears an address
  the node saved, as a node install already did. A node stuck like this recovers on its own after the update.

## [1.8.11-beta] — 2026-11-01

### Added

- **A panel built for your phone.** On a phone the panel opens in its own layout: a tab bar at the bottom, lists as
  cards, windows that slide up and close with a swipe down or the phone's Back, a row's actions behind a swipe left (or
  its ⋮), filters and sorting in a Filters sheet, and a full-screen search for routing rules. More → Desktop view
  switches back to the full layout, and the panel can be added to the home screen as an app.
- **Dial-in exits: leave through an upstream that cannot be reached.** A home router behind NAT dials the server
  instead. Under Settings → WARP & exits ("Add a dial-in exit") the panel makes both sides — WireGuard, AmneziaWG 2.0
  or 3.1 — on a free port of 42821–42899 drawn at random (or a port and MTU you type), and shows the router's config
  once, whole, with a QR, Download and Copy, and steps per router (Keenetic, OpenWrt, other Linux) with their commands
  to copy. The AmneziaWG parameters sit in an accordion under the protocol and stay editable on the exit's sheet;
  Regenerate gives both sides new keys and keeps the port and address. You can also paste the server side of a config
  you made. The server's users reach the internet through it, never the home network behind it: the router's LAN, its
  admin page and its tunnel address are cut on the node, and the Linux router steps let the node's traffic out to the
  internet only. When the panel keeps encrypted configs, the router config is kept with them and the QR button on the
  exit's row shows it again. The row says when the router has not connected, or connects but passes no traffic, and
  that the tunnel is recovering once it carries again. Needs the 1.8.11 node.
- **SOCKS5 exits.** A SOCKS5 proxy can be an exit: paste it as host:port:user:password (or the other forms providers
  show), test it from the node before saving, and use it like any other exit. The node runs a pinned tunnel program for
  it, resolves names through the proxy, and refuses UDP at once when the proxy does not carry it. Needs the 1.8.11 node.
- **Exits you run yourself are health-checked.** A device exit (your own tun2socks, sing-box or WireGuard client) is
  checked like a WARP exit: when it stays up but carries nothing, its traffic falls back to the node's own IP — or is
  held when its kill-switch is on — and moves back once it carries again; the exit's row says so. Network cards are not
  checked.
- **The shared VK call-link pool checks its links with VK.** Every 6 hours (a switch, on by default) or on "Check all",
  the panel asks VK about each live link, one a second; a link VK says no longer exists is marked dead and its users
  move to another link, and a row's Check asks about any one link. The pool has no 64-link limit any more, and a VK link
  can be entered as its bare hash — in the pool, a user's QR window and their Manage sheet. The "no live links left"
  note now tells the truth: users lose their pool links and new users get none until a working link is added.
- **Torrents / P2P: each interface picks its own way.** Under "Each interface decides", every interface, WDTT and
  csqtt server picks Block, Allow (not checked), Allow only out the server's own address, or Route through one of the
  node's exits or another node — instead of an on/off switch. A route that cannot be used blocks those torrents, and
  the node card names the interfaces whose route is down; a SOCKS5 exit without UDP is marked as passing no DHT or
  µTP. Needs the 1.8.11 node.
- **Torrents / P2P: every WireGuard / AmneziaWG device gets its own incoming port.** Where torrents leave by a
  server's own address — a node on Direct, or an interface whose own choice is Direct — every WireGuard / AmneziaWG
  device has its own incoming port (20000–29999, the same on every server it is on), forwarded from the server's
  address, so other peers can connect in (seeding, private trackers). The subscription page's magnet bubble opens with
  that port to set in the torrent client; a port another program on the server uses is not forwarded and not shown.
  WDTT / csqtt-only devices take none. The panel keeps 20000–29999 for this: a new interface, WDTT or csqtt server
  port, turn-proxy move or dial-in exit port is refused there (one a server already holds stays savable). Needs the
  1.8.11 node.
- **Torrents / P2P: a device can be marked as a router.** "Router — several devices share this address", in the
  device's settings: the torrent guard then never cuts it as a whole, so one device's torrent behind a NAT router no
  longer stops the others' VPNs, calls and games, while torrent connections from it are still blocked one by one. The
  Protection card's torrent list points to it. Needs the 1.8.11 node.
- **Torrents / P2P: the ports a flagged device may still reach are yours to set** — fleet-wide in Settings ▸ Geo data
  providers ▸ Blocking (under Never block) and per node in Filters & abuse — instead of a fixed list. OpenVPN 1194 and
  WireGuard 51820 are on it by default, so a laptop that torrents keeps its own VPN; torrents to those ports are still
  caught by their contents. Needs the 1.8.11 node.
- **Torrent users are told the setting for full speed.** Where torrents get through — on the server and on every server
  they cross — the subscription page shows a magnet beside the config's name; tap or hover it for the one client
  setting that matters through the tunnel: TCP only, or µTP-TCP mixed mode "Prefer TCP" (measured: 117 Mbit/s with the
  default mix, 369 with Prefer TCP, 540 with TCP only).
- **Never block: one list of sites and addresses no block list may block.** One wrong entry in a public list no longer
  means switching the whole list off: put the site or address on the fleet-wide Never-block list (Settings → Geo data
  providers → Blocking) and it comes out of every block list on every interface of every node, while your routing rules
  still route it as before. Addresses come out of the address lists on every server; site names out of the site lists
  on Force-DNS and Hybrid SNI (a node that needs an update for it says so). Your own Block rules and the abuse
  protections are untouched.
- **Ports on routing rules.** An interface rule (WDTT and csqtt included) can name a protocol — TCP, UDP or both — and
  ports or ranges, so "Google → server A" and "Google on UDP 19302-19309 → server B" work side by side; "every address"
  is a 0.0.0.0/0 rule. Servers need the update to apply them (the server card says so); the rule chip says what the
  routing mode does with the ports, and the list marks a port rule that can never fire.
- **App routing per device, user or group (csqtt 2.5).** Under a server's App routing, Exceptions give chosen people,
  groups or single devices their own rule, or No App routing at all. A device's exception beats its user's, a user's
  beats a group's, and a person in two groups gets the upper one in the list. Servers need the update to apply them
  (the sheet says so); until then everyone gets the server's rule.
- **Default client apps per csqtt line.** Where a server runs both csqtt lines, Default client apps keeps a default app
  per line (a 2.1 / 2.5 switch); left unset, 2.5 follows 2.1 as before.

### Changed

- **csqtt 2.5.3 on your servers.** csqtt 2.5 servers move to 2.5.3 with this update, restarting once; their users
  reconnect by themselves. An expired password's open session is now cut within a minute (before, it only could not
  reconnect); 2.5.1-2 stays in the Version picker for a rollback. A 2.5 server whose address was .2–.250 is moved to .1
  of its subnet, which 2.5.3 needs. The subscription page offers La Lune and our csq-socks (Linux, Windows) for csqtt
  2.5 too, follows our newest 2.5.x app release (later 2.5.x apps reach every panel without a panel update), and
  Settings → Turn proxies shows both csqtt versions a server runs.
- **WDTT-Plus v20 and qWDTT v1.4.4.** WDTT-Plus servers move to v20 (build 20-1) and qWDTT servers to v1.4.4 (build
  1.4.4-2, which also stops rewriting the password store on every RAW reconnect), each restarting once; users reconnect
  by themselves. The v20 WDTT-Plus app works with WDTT-Plus servers on v20 and on the previous 18-2.
- **Live names the turn server a csqtt or WDTT device came through.** Its Endpoint says "turn-proxy" in the server's
  colour with "Connected via `<server>`" (dimmed while idle), and its status badge, when online, is the turn badge — as
  for a WireGuard device that comes in through a turn-proxy.
- **The torrent flag lasts while the torrent client runs.** Every BitTorrent signature restarts the 10 minutes, under
  Block too. Before, the flag lapsed every 10 minutes and the user's new connections took their normal route for a few
  seconds until the next signature.
- **A proxy's error is logged as one line.** A node that reaches the panel through a proxy such as Cloudflare logs
  "sync HTTP 502: … 502: Bad gateway" once, instead of one red row per line of the proxy's HTML page.
- **The exits table times an exit that answers no ping.** A custom exit whose server does not answer ping
  shows "~N ms", timed through the tunnel and explained in the hover bubble.
- **Light theme:** the amber "from `<ref>`" beside the version, the update dot, "awaiting enroll" and the queued tags
  are a darker amber that reads on white (it was 2.2:1).

### Fixed

- **Taking over a csqtt server no longer cuts it off.** A foreign csqtt server is adopted on the version it runs (2.1
  or 2.5, read from its binary), so a 2.5 server — in place of 2.1.9 or next to it — is no longer taken over as 2.1; a
  stock 2.1.9 (no --iface) is found and stopped on csqtt1 instead of losing its live interface; with two servers on one
  box the take-over of one never touches the other. While it runs the node page says "adopting" and the server page
  shows the take-over notice (no "missing", no Recreate); a failed attempt shows the node's reason and names what keeps
  restarting the old server, which is stopped at most once a minute; the node never installs over or removes under a
  csqtt it does not manage; a take-over that cannot finish is dropped after 5 minutes and the server is offered again.
  The adopt sheet disables
  Adopt, and says why, for a csqtt version this panel doesn't offer. The node card and the adopt sheet show the version.
- **Taking over a WDTT server that something keeps restarting no longer cuts it off**: the stop is checked, what
  restarts it is named, its interface is left alone and nothing is installed over it, and the take-over completes once
  it stays down. Found-server cards show the whole server name.
- **Docker panel certificates.** A Let's Encrypt certificate for the bare IP keeps renewing when the subscription page
  shares the IP: the page no longer takes over the panel's renewal, a start repairs one it already took, the page's copy
  follows each renewal (also when an acme entry for a host it had before is still in the store, or its own entry was
  issued in other letter case), a short-lived certificate is judged by the share of its life left, a converted panel
  stops the host's old copy renewing beside the container, and a renewal that fails because port 80 is held says what
  holds it. An IPv6 page's self-signed
  certificate is reused instead of made again on every start.
- **Port checks.** A server no longer reads as clashing with itself — a WDTT or csqtt server whose node has not applied
  a port move yet, or a turn-proxy moved earlier, saves back onto the port it runs on, while another server on that port
  is still refused. The panel's own port pick for mesh links avoids every port the node already uses,
  WDTT, csqtt and the host's own listeners included (the mesh allocator used to miss some).
- **Exits.** An AmneziaWG I-line or S/H value no app can read is refused when a pasted exit is saved, as it is for an
  interface (an exit already holding one can still be edited). An exit kind this panel does not know is refused instead
  of being saved as a WARP account.
- **Updates.** A master's own node says "own update command" when its Update button runs it, and a Docker update names
  a compose key that one service has and the other lacks.
- **Subscription page:** the WDTT "Faster mode available" note no longer sits under the arrow on a phone or above the
  badges on a desktop.
- **Enter in a panel window** on a focused button (Cancel, Remove, a switch) is that button's again; it used to run the
  window's Save or Create.
- **Docker: a subscription page whose host changed** no longer gets the old host's certificate back when that host's
  certificate renews (the old host's renewal is dropped once the page has its new certificate).
- **Docker without its Compose plugin.** On a server whose Docker came without Compose (the distribution's own
  docker.io, for one), the install — or a conversion from bare metal — stops before it installs anything and names
  what to install for that Docker (apt install docker-compose-v2 for Ubuntu's docker.io, docker-compose-plugin for
  Docker's docker-ce), instead of failing at its end with "unknown flag: --profile".

### Upgrading

- **Nodes that sync through Cloudflare** see an occasional 502 from Cloudflare (now one log line, above).
  README.technical, Troubleshooting, says when such a node can reach the panel directly instead.
- Several features need the 1.8.11 node; their screens say so until the node is updated.

## [1.8.10-beta] — 2026-10-21

### Added

- **The subscription page names the csqtt version.** Each csqtt card says CSQTT 2.1 or CSQTT 2.5, and its download
  names the app's version (CSQTT 2.5.1), so a 2.1 and a 2.5 server no longer look alike until the app is downloaded.
- **A server that doesn't update to releases says so.** A server installed or last updated from a branch other than
  main keeps updating from it; its page now shows "from dev" beside its version, with the way back to releases. One
  with a hand-set update command of its own says "own update command". The panel's header does the same for the
  panel's own server.

### Fixed

- **The panel stayed blank for anyone with an ad or tracker blocker** (uBlock Origin, AdGuard, Brave): the common block
  lists refuse the name one of its files had, the log viewer's. It has another name now.
- **A Docker update asked to re-run the installer for nothing.** It named an optional setting nobody had set
  (SWG_NFT_CLI_ONLY) as missing from docker-compose.yml.
- **The csqtt 2.5 server logged a web-panel password and address it never uses.** csqtt 2.5 servers move to 2.5.1-2
  with this update, restarting once; their users reconnect by themselves.

## [1.8.9-beta] — 2026-10-20

### Added

- **Log levels.** Settings → Logs sets how much the panel and every server log: Off, Errors, Warnings, Info (the
  default) or Debug, which can switch itself off after an hour or a day. The sites your users open are no longer logged
  at the default level.
- **A disk budget for logs.** swg now writes to journals of its own, capped per server (100 MB by default), so it never
  pushes out the server's other logs. Read them with the new `swg-logs` command — `swg-logs noded -f`, `swg-logs panel`,
  `swg-logs turn <name>`; plain `journalctl -u swg-noded` now shows only start and stop lines.
- **Live logs in the panel.** Settings → Logs streams any servers and sources — the node, smart DNS, relays, turn
  proxies, WDTT and csqtt servers, interfaces, the kernel — merged by time, with level filters, search and download.
  Servers read their logs only while someone is watching.
- **Logs for a time range, as one file.** Pick servers, sources and a period of up to 7 days or your own window, and the
  panel builds one file, with keys and tokens masked.
- **csqtt 2.5, beside 2.1.** Each csqtt server runs 2.1 or 2.5, and you can switch it either way, keeping its users and
  their passwords. The two versions don't talk to each other: every device needs the app of its server's version, and
  the iPhone app works with 2.1 only. The panel asks before switching, hands out the encrypted links and QR codes the
  2.5 app needs, and puts a server back on its old version by itself if the new one won't start.
- **csqtt 2.5.1 — our build, at full speed.** amurcanov released 2.5.0 and ended his support; we ship 2.5.1, his 2.5.0
  with one fix: QUIC traffic (YouTube, Google) and nested VPNs now use every relay stream instead of one — in our tests
  downloads went from 2.1 to 20 Mbit/s and uploads from 10 to 20. Its Android app, CSQTT 2.5.1, carries the upload half,
  resumes the tunnel after a Wi-Fi auto-pause again, and installs beside his app. Subscription pages hand out the csqtt apps (2.1.9 or 2.5.1, by the server's version) from
  our own releases, so they keep working whatever happens to the original repository.
- **App routing for csqtt 2.5.** Choose which apps, domains and addresses bypass the tunnel — or which alone use it —
  optionally with the built-in list of Russian sites. The server sends the rule to each user's app when it connects.
- **The subscription page offers the app version the server runs**, for apps built from the server's own repository
  (CSQTT, WDTT and their kin).
- **Half the memory.** The panel and each server's swg-noded use about half the RAM they did — on our servers the panel
  went from 134 to about 50 MB and a node from 96 to about 47 MB.
- **Far less CPU at rest.** On our busiest test servers swg-noded went from about 11 % of one core to about 3 % while
  nothing changes.
- **Almost no disk writes at rest.** swg-noded no longer rewrites its unchanged state files every few seconds — an idle
  server's writes went from hundreds of kilobytes a minute to a few.
- **AmneziaWG 3.1 without a reboot.** When an update installs a newer AmneziaWG module than the one running, **Load
  now** restarts the server's AmneziaWG interfaces on it (devices reconnect within about 15 seconds); otherwise it loads
  at the next reboot.
- **Mesh links can be AmneziaWG 2.0, 3.1 or plain WireGuard** — as the fleet's default or per link, with AWG
  parameters per link.
- **Disguise as.** An AmneziaWG interface can disguise its handshake as a QUIC packet or a DNS query (Edit interface →
  Advanced settings).
- **Any AmneziaWG field can be left out** by typing `-` in it.
- **The node page says why AmneziaWG's module won't load** — Secure Boot, with the steps to enrol its key; a module that
  doesn't build on that kernel; or an apt run left unfinished.
- **⚠️ Torrents are blocked by default**, on every way out of a server: its interfaces, traffic other nodes send through
  it, and programs on the server itself. Encrypted clients are caught too; web, calls and games aren't affected. A server
  can instead allow them, route them through an exit or another node, or leave it to each interface as before — pick
  **Each interface decides** to keep the old behaviour (the server's settings → Filters & abuse).
- **The Port-scan / Brute-force filter catches slow scans** — one client reaching many different servers on SSH, RDP,
  database or router-admin ports, the kind of abuse that gets a server's network blocked by its host. Exempt your own
  addresses in Settings → Network → Trusted sources.

### Changed

- **⚠️ Updates upgrade AmneziaWG's packages.** A server that installed AmneziaWG from the PPA used to keep its original
  build for good; every update now upgrades amneziawg-dkms and amneziawg-tools when the PPA has a newer one. Tools you
  built yourself and packages held with apt-mark are left alone.
- **Mesh AWG parameters are set per link.** A server's own mesh AWG parameters moved onto the links they applied to;
  nothing changes on the wire.
- **MYSOREZ, Moroka8 and XXcipherX are hidden**, with the MYSOREZ and XXcipherX apps — their development has stopped.
  Servers already running them keep working. samosvalishe's fork is now shown as hackdiaz.

### Fixed

- **Two server logs could grow until the disk filled** — the SNI classifier's host-name file, and the log of a
  long-running WDTT or csqtt server in Docker.
- **A Docker server flooded the system log** with up to 200,000 lines a day from its helper container.
- **AmneziaWG's module builds on Ubuntu's kernel 7.0.0-38** (Ubuntu 26.04 and 24.04 HWE), and upgrading to that kernel
  no longer leaves apt broken.
- **On Ubuntu 26.04 the installer froze at its first question.** Every install command is now
  `sudo bash -c "$(curl …)" -- …`, which works with any sudo.
- **A pasted AmneziaWG 3.1 profile works as an exit** — it came up green and carried nothing.
- **The port-scan filter cut ordinary bursts**: a tunnel running inside another tunnel never came up, and busy pages lost
  connections. A client may now open 200 connections at once.
- **A turn server can use any address its clients dial, a DDNS name included** — a home server behind its router used to
  crash-loop.
- **Editing a server's exits dropped the WARP keys kept in the vault**, losing the earlier account (since 1.8.6).
- **A server carrying another server's traffic out to the internet could rebuild its routing every minute**, briefly
  dropping replies each time.
- **Re-provisioning a server reset its mesh links' relay and dial settings.**
- **An iPhone was handed a VK TURN Proxy config for an AmneziaWG interface**, which could never connect.
- **Typing `list:all` into a routing rule** silently disabled every rule below it.
- **The panel could delete a turn-proxy, WDTT or csqtt build a server still needed** after a rollback, and never fetch
  it again.
- **Right after a release, the update bubble could show the previous release's notes.**
- **A Docker server's update no longer asks to re-run the installer for nothing** — a Docker node was told its
  docker-compose.yml lacked the panel's settings. The check now looks only at the services the server runs.

### Security

- **Each server's latest report, which includes every connection's preshared key, was readable by any user on the
  panel's server.** Now only the panel and the subscription service can read it.
- **Editing a blocked user (name, note, expiry, VK links) unblocked them.** Their devices went back onto every
  server while the subscription page still said "disabled". A blocked user now stays blocked until unblocked.

### Upgrading

- **The first update upgrades AmneziaWG on servers that installed it from the PPA.** It takes about a minute and doesn't
  interrupt traffic; the new module is used after a reboot or **Load now**.
- **Going back to an older version:** first clear every AmneziaWG field set to `-`, and set the mesh link type back to
  AmneziaWG 2.0 and re-provision — an older panel can't handle either.

## [1.8.8-beta] — 2026-09-29

### Added

- **Traffic totals per device, person and group, for any stretch of days.** The Peers, Users and Groups screens
  count every device's traffic through counter restarts, reinstalls and container recreates. A rail on the right
  edge sets the window for all three — **All time** (the default), **Day**, **Week**, **Month** or **Custom** dates
  — and the live counter moved into the figure's bubble. A person's total keeps their deleted devices and the ones
  handed to someone else (up to the handover), and traffic between two of one person's own devices counts on both;
  clicking a user's total opens their graph and every device they had, and a group's row adds up its members'.
  **Settings → Display → Data** shows how much disk the history uses and how fast it grows, sets its detail
  (**History resolution**, 5 minutes to a day), and with **Infinite history** off keeps that detail for the last 33
  days only — totals for any period stay either way. Counting starts when the panel is updated: each device's
  counter at that moment becomes its opening balance, so its lifetime includes what that counter held — the traffic
  since it last restarted. Servers need no update for it.
- **The Overview for any days you pick.** **Custom** on the Overview's side rail shows every chart and figure for
  chosen days from the last 33, counted in the panel's days.
- **Days are counted in your own time zone.** Servers usually run on UTC, so the panel's day ended at 03:00 in
  Moscow. **Settings → Display → Days are counted in** picks the zone — your browser's is one click — and traffic
  totals, the charts and the turn-proxy update hour follow it. Left on **This server's zone** (the default), nothing
  changes. After a change the charts draw what they recorded before it shifted by the difference, until it scrolls
  out of them (up to 33 days).
- **A routing rule can apply to chosen people.** The sliders button before a rule's destination opens **Rule
  settings**: where the rule leaves by, and for whom — **Everyone on this interface**, or **Chosen people and
  devices**: people, groups and single devices. A user's new device is covered with no edit, and a group follows its
  members. The rule's chip counts the devices it covers here and how many it can't — those on a WDTT or csqtt build
  that can't prove which user is sending — with who and why in its bubble. A server that needs an update applies
  such rules to nobody, and its card says so. They match site names too — except on a server whose kernel can't tie
  an address to its device: there they match by IP address and network only, and the rule's list says so.
- **Kernel SNI blocks a site by name, and sends one direct.** A **Block** rule by site name refuses every connection
  to that site — the first included — and never touches another site on the same address; a **Direct** rule by site
  name sends it out of the server's own address even under a catch-all that forwards everything else. Both keep the
  engine's order: a rule above that names the same site wins. Lists work the same way (their sites and their
  addresses alike). Domain **block lists** (ads, malware and the like) stay with Force-DNS and Hybrid SNI: at tens of
  thousands of names they are too long for an in-kernel scan, and the Blocking tab still says so.
- **A rule can choose the address its traffic leaves by.** In **Rule settings**, **As address** sits beside **Leaves
  by**: for a **Forward to …** rule it picks one of that server's addresses, for **Direct** one of this server's;
  left on **Auto**, the server picks. The address belongs to the interface and that server, so every rule sending
  the interface there — or every Direct rule on it — leaves by it, and each of those rules shows it. The far server
  needs no update: even an older one applies it. If a server stops reporting an address you chose, the rule turns
  amber and says so — its traffic still leaves with that address, and those connections fail until you choose
  another. Moving that server to a new box (**Migrate**) puts such choices back to Auto, unless the move names the
  new box's address.
- **A server's default can be a rule list.** **Settings → Network → Default exit → Routing (smart cascade)**: one
  list routes the server's interfaces set to Auto, what its smart interfaces leave unsaid, and the traffic other
  servers send out through it — by site, list or address; out one of its exits, directly, or blocked. A rule's
  settings can narrow it to **Own clients** or to traffic **Cascaded in**, and the line under the list says whom it
  affects. A **Forward to …** rule there sends traffic cascaded in one hop further, to a server the first one cannot
  reach: the middle server masquerades it to its own link address, and the last one lets it out and never forwards
  it again. A routing list named only there is sized, refreshed and kept like any other.
- **AmneziaWG 3.1.** An AmneziaWG interface can run AmneziaWG 3.1 — header protection, random trailers and
  Amnezia's 3.1 timings. Pick it under **AmneziaWG version** when you create the interface, or switch either way from
  its Edit sheet, where flipping to 3.1 shows the 3.1 values at once, so one Save switches with the values you want.
  Before a switch the panel shows every device it cuts off until they re-import, network gateways first, and refuses
  while a WINGS-N turn proxy points at the interface, naming it — WINGS V carries AmneziaWG 2.0 only, so a WINGS-N
  proxy cannot be pointed at a 3.1 interface either; subscription pages serve the new config at once. Only apps that
  carry 3.1 can connect: Amnezia VPN 5.0.1.5 or newer (an older one imports the config without complaint and never
  connects), AmneziaWG from the App Store or GitHub (not the Google Play build), WG Tunnel 5.6 or newer and
  FreeTurn 4.3 — not WINGS V, Keenetic or MikroTik. A server offers 3.1 only when its AmneziaWG module (or
  amneziawg-go) and tools are 3.1; where they are not — a NixOS node on a 2.0 channel, say — the switch says why. 3.1
  interfaces wear a blue badge, with its own swatch in **Settings → Interfaces** beside WG and AWG 2.0. That section
  also sets the version new interfaces start on (2.0 by default) and the 3.1 values an interface takes when it is
  created on 3.1 or switched to it — padding and timings; the header protection key is always its own.
- **Client DNS for WDTT and csqtt servers.** Each of these servers hands its clients a DNS server when they
  connect, and the panel never set one, so every fork gave its own — 1.1.1.1, 8.8.8.8 or Yandex's — and csqtt's
  could not be changed anywhere. A WDTT or csqtt interface's **Edit interface** sheet now has **Client DNS** under
  **Advanced settings**: one or two IPv4 addresses. Left empty, clients get what the server gave before, which the
  field shows; saving restarts the server. A build that cannot take the setting says so — ildarmaga takes it from
  1.5.0-4. Taking over a WDTT server that runs with its own DNS keeps it.
- **Force-DNS asks the resolver you choose.** On a server in Force-DNS mode every client's plain DNS is answered by
  the server's own resolver, which always asked 1.1.1.1 and 8.8.8.8. **Settings → Routing & Blocking** now has
  **Upstream DNS** for a server in that mode: up to four IPv4 or IPv6 addresses, each optionally with `#port` — a
  local resolver such as `127.0.0.1#5335` works. Left empty, nothing changes. The field says whether the server
  already uses what is saved.
- **Renew now.** acme.sh's scheduled renewal fails in silence — port 80 taken, a firewall, a CA error — while the
  certificate runs out. **Settings → Panel access → Certificate** now has **Renew now** inside the certificate
  warning: it runs acme.sh's renewal there and then and shows the new expiry, "not due yet", or acme.sh's own error.
  When another program owns the acme.sh entry it asks first, since acme.sh then runs that program's reload command.
  Settings also says when another program renews the certificate, or when nothing does; a certificate that lives ten
  days or less (an IP certificate) warns once two-thirds of its life have passed, not from the day it was issued; and
  panels behind the installer's nginx or caddy get the warning and the button too. It is not for a Docker panel,
  which renews its certificate itself every 12 hours, or a NixOS one.
- **Mesh links on demand.** **Settings → Network → Mesh links**: **Full mesh** (every pair, as before), **On demand**
  (only the pairs a forward or a smart rule routes over; a link nothing uses is removed after an hour) or **Auto**
  (the default: a full mesh up to 30 nodes, on demand above). **Fleets of up to 30 nodes see no change.** Above that
  the panel no longer keeps a link for every pair — a 200-node fleet's sync costs the panel about 29 ms instead of
  490 on a laptop (a one-core server takes roughly twice as long), and nodes.json shrinks from 68 MB to under 3 MB —
  and each node carries only the links it uses. On demand, a
  newly chosen forward target takes 10–15 s to come up; its traffic waits for the link rather than leaving directly.
- **A notice when two different panels answer at one address.** A panel installed beside another — bare metal and
  Docker, or a leftover from a reinstall — keeps its own servers, settings and lists, and the page showed whichever
  one answered: one fleet on one reload, another on the next, and saves that never reached the servers. The page
  now says **Two different panels are answering at this address**, naming each one's install, version, state
  directory and how many servers report to it: keep that one, stop the other. The installers now ask before starting
  a panel beside a running one of the other kind — abort, stop the other (its data stays) or keep both; an unattended
  install refuses unless `SWG_OTHER_PANEL=stop` or `keep` says otherwise. A panel stopped that way stays stopped
  through updates, and so does its subscription page. An update reports its result to the panel that is running, and
  the install that stopped the other one ends with its own login. Removing either panel with the uninstaller leaves the other its
  one-click update and its address changes, and starts it again if it was the one stopped.

### Changed

- **⚠️ On Kernel SNI a site rule matches that site and its subdomains, not any name containing its letters.** A rule
  for `x.com` also caught `netflix.com`, and one for `ya.ru` caught `vanya.ru` — a Direct rule sent such sites out
  unprotected, and an Exit rule forwarded them. Now `x.com` matches `x.com` and `api.x.com` only. What can still
  match is a longer name that carries the site inside it (`x.com.example.net`). If a rule of yours relied on the
  looser match, add the other sites to it by name.
- **⚠️ On Force-DNS, a blocked site that shares its address with an allowed one stays reachable.** Force-DNS decides
  by the address a name resolves to, and trackers share addresses with the services beside them — so blocking a
  tracker used to block YouTube or Instagram on the same front end (see Fixed). An address that an allowed site also
  resolved to is no longer dropped, which lets the tracker through there too. To block such names as well, use
  **Hybrid SNI**, which refuses each connection by its name.
- **Kernel SNI reads each new connection for less.** Every site name was searched for twice in each packet it scanned,
  and the scan went on past the server's reply into the client's request. Each name is now searched once, and only
  in the connection's opening message — on a 1-vCPU server with four large lists, a new connection to a site no rule
  names costs about half the processor time it did. A site's first connection is still reset while its address is
  learned, as before. Kernel SNI servers rebuild their routing chain once.
- **⚠️ A content-filter category switched off for a server stops filtering there.** Switching **Filter on
  <server>** off hid the category's chip on every interface of that server, while those interfaces kept blocking it
  — a filter nobody could see or untick. It is now enforced only where it is on, and switching it back on restores
  it as it was. If you relied on that hidden filter, switch the category back on for that server.
- **The Users screen filters by group, and groups get a grid of their own.** The Users | Groups switch is gone: a
  **Groups** filter narrows the list to one group's members, and an icon beside the title opens the groups grid.
  There each group is a row — its members and how many are online, peers, nodes, the networks shared with it, and
  its members' speed and traffic added together, all sortable — which opens onto its members; a group's traffic
  window draws its graph and lists each member's figure. A new **Online** filter shows only users with a device
  online, and **New peer** moved to the Peers screen.
- **Every VK call link reaches the apps that take a list, and a new user starts with three.** Each call link is its
  own pool of TURN streams, so a config carrying one link runs at a fraction of what the user's links allow. FreeTurn
  (samosvalishe), the MYSOREZ app and the free-turn and MYSOREZ command lines now carry every link; they carried only
  the first. A new user now gets 3 links from the pool — distinct, least-used first — where it got 1: **Settings →
  Turn proxies → Links per new user** sets the number (0–16). Existing users keep what they have.
- **kiper292 and its WireGuard-TURN client are gone.** The fork was already hidden from every picker; it is now
  removed, with its Android client (the "plain" WINGS-N pairing included) and the subscription page's .conf import
  walkthrough. A kiper292 proxy a node still runs keeps syncing and stays listed: its config falls back to the
  panel's command-line one, and the subscription page hides it. A saved default of WireGuard-TURN falls back to the
  fork's next app.
- **Hybrid SNI does less work per connection.** It is now handed only the packets that carry the ClientHello — one
  or two a connection, where it was every packet the client sent during the handshake (4.5 on average, up to 6 for
  Chrome) — and no longer wakes 40 times a second with nothing to learn. On a busy server that is under a third of
  its CPU time per connection (about 48 → 14 µs on a workstation core).
- **A Docker panel stops cleanly.** As the container's first process it ignored `docker stop`'s signal and was
  killed ten seconds later; it now saves its traffic history and exits, waiting up to about 8 seconds for an
  operator action in progress. A bare-metal panel does the same on `systemctl stop` and `restart`.
- **Every release's Docker images stay available, tagged with the version.** Each release's push deleted the
  previous release's images, so a Docker server had nothing to go back to — the 1.8.5 and 1.8.6 images are gone.
  From 1.8.7 on they are kept, and from this release on each is also published as
  `ghcr.io/sanityprotocol/swg-panel:<version>` and `swg-node:<version>` — this one as `1.8.8-beta`.
- **Newer server builds.** csqtt 2.1.9-4, qWDTT 1.4.3-4, WDTT-Plus 18-2 and ildarmaga 1.5.0-4; what they fix is
  under Fixed and Security, and ildarmaga 1.5.0-4 also takes the client DNS setting (see Added).

### Fixed

- **⚠️ A content filter blocked YouTube, Instagram and other sites that share addresses with trackers.** Blocking a
  name blocked every site on the address it was seen on — on **Hybrid SNI** for as long as trackers kept being seen,
  on **Force-DNS** until the server's rules were rebuilt. Hybrid SNI now refuses each connection to a blocked name, the
  first included, and never the address; Force-DNS keeps an address open when a site that isn't blocked resolved to it
  too (see Changed for what that costs). An address or network in a Block rule or an IP list blocks as before.
- **A block IP list cut clients off from their own devices and home network.** FireHOL level1, the source of the
  "Malware / C2 IPs" filter, lists the private ranges (10.0.0.0/8, 192.168.0.0/16, 100.64.0.0/10 and others), and the
  server blocked them with the rest. Block lists no longer block private, local or reserved addresses; an address you
  type into a Block rule still does. Servers get the corrected list as soon as the panel is updated.
- **A server's own clients could lose all their traffic when another server sent it a subnet it also used** — the
  installers' 10.8.0.0/24 and 10.9.0.0/24 are the usual pair. Such traffic is no longer sent there: rules toward that
  server are skipped for that interface, a forward to it is off, and the sending server's card names both interfaces
  and both subnets. Give one of them a different subnet.
- **On Hybrid SNI, sites opened in current Chrome, Edge and other Chromium browsers were missed on about half their
  connections,** which took the default route or got past a Block rule: their ClientHello now spans two packets, and
  only the first was read. Both are read now.
- **A healthy server read "stale", with every action on its page greyed out, when your computer's clock differed from
  the server's.** The panel now judges a server by when its sync arrived, on its own clock, and a peer's last handshake
  is the server's own measurement.
- **An operator's edit could be quietly undone by a node sync** — a change made in the seconds after creating
  something, a cancelled transfer, a pending turn-proxy delete. The sync now re-reads the store before it saves. While
  the panel is busy with a long action a node may be answered "busy" and skip a pass, which is safe — **update your
  nodes together with the panel**: an older node takes "busy" for a failure.

#### Routing and blocking

- **⚠️ On Hybrid SNI and Kernel SNI, an Exit or Direct rule above an overlapping Block rule lost its connections**
  after their first packet. The rule above now takes them, as "first match wins" says and as **IP only** always did.
  The other side: a Block placed below such a rule — a country's addresses above a range inside that country, say — no
  longer stops the destinations the two share, where before it looked as if it did. To block them, move the Block
  above the other rule; the routing list gives no warning for this overlap. On Kernel SNI an address or network Block
  that overlaps a site-name rule still blocks those sites in either order.
- **Hybrid SNI sent some connections by the wrong rule:**
  - a learned site's address expired an hour after it was first seen, however busy it was, and new connections took
    the interface's other rules until it was learned again;
  - a rule turned off and back on routed nothing it had already learned, for up to half an hour;
  - two rules naming the same site — most often an interface's own and the server's default list — could send its
    first connection by the lower one;
  - on a server whose exits go through the relay accelerator, a site's first connection was not reset to follow its
    rule.
- **Learned addresses outlived what made them.** After a routing-mode switch, what the old mode had learned went on
  deciding until **Reset learned IPs** or a reboot; the first pass on the new mode now clears it, keeping lists. On
  Kernel SNI, turning IP learning on or off, and **Reset all routing**, now reach a running server at once.
- **Content filters did less than they showed.** Their lists were downloaded once and never refreshed; an IP list
  (FireHOL, Tor) in a custom category blocked nothing; and the Overview's **Protection** figures counted filters that
  were not running and left out WDTT and csqtt servers. Lists now refresh on the update schedule, with each list's
  count — or why it has none — on the **Blocking** tab; IP lists block by address; the Overview counts what the servers
  enforce.
- **Two figures were wrong.** The Overview's top talkers were estimated from one speed reading a minute and could show
  a third of the real figure, or many times it; they now come from the same exact totals as the Users screen. An
  interface's **Drops** read 40–50% from kernel counters that are not loss; it now counts only what the server itself
  lost and shows the rest apart as **Not counted**.

#### Links between servers

- **One value in Settings → Network could stop every node's sync** — a mesh subnet of /32 or an IPv6 range. Both mesh
  fields take only an IPv4 range of /31 or larger now, and a pool that runs out is reported on the node, naming the
  peers it cannot link.
- **Links between servers failed in several ways:**
  - servers with only private addresses — on a LAN or behind NAT — never got a peer on their link; the panel now falls
    back to the address each server hands its clients;
  - after a server changed its address, a restart dialled the old one until the far end made contact;
  - a server moved to another panel and back lost the link's NAT rule at both ends, and two interfaces on one subnet
    collided the same way; each interface now removes only its own rule, and a rule already lost is put back when the
    node starts;
  - after a master's re-install a link stayed down for up to a minute (the far server needs this update);
  - a raised mesh MTU sent every full-size packet as two fragments, roughly halving throughput;
  - switching a node from a container back to native left its relays running in containers.
- **A WARP outage made the node read offline,** its exits tested one after another for about a minute per pass. They
  are tested together now.
- **On a Docker node, an interface stopped from the panel came back at the next container start.** It stays down until
  it is started from the panel, as on bare metal.

#### AmneziaWG

- **An update could leave AmneziaWG unable to start after the next reboot on a node whose awg tools were built by hand
  before AmneziaWG 3** (`Unable to modify interface: Invalid argument`). Nodes our installer set up are not affected.
  Such a node now keeps the module it has or runs on the userspace fallback, and the update says to rebuild
  amneziawg-tools. **If a node already fails this way:** build amneziawg-tools from
  https://github.com/amnezia-vpn/amneziawg-tools (`make -C src && make -C src install PREFIX=/usr WITH_WGQUICK=yes`),
  then `systemctl daemon-reload && systemctl restart awg-quick@<interface>` — no reboot needed.
- **Configs the panel rebuilt could be refused:** a client config rebuilt after Edit cut `I1`–`I5` at the first space,
  and a conf rebuilt from a live AmneziaWG 3.x device carried lines only the 3.x kernel accepts. Both come out whole
  and portable now.

#### Turn proxies

- **One config now works on another phone, on every server the panel ships.** A csqtt password stayed tied to the
  first device that used it; it now moves to the newest one, keeping its address. On qWDTT a device taking over a RAW
  session got about half its replies, and in WireGuard mode three of a client's four connections were refused; a
  WDTT-Plus password bound to a device before the panel managed the server was refused on every device. Fixed in csqtt
  2.1.9-4, qWDTT 1.4.3-4 and WDTT-Plus 18-2.
- **An iPhone that imported a csqtt link kept one VK call link and lost the rest.** The iPhone now gets its own
  `vkturnproxy://` link, on the subscription page and in the panel, carrying every call link — **update VK TURN Proxy
  to build 364 or newer first**; an older build imports it as a server without keys. A csqtt server's card in a peer's
  config gains **Alternatives**: pick the device and the app, and get that app's link.
- **A stopped WDTT or csqtt server started again when it moved to a new build,** and a fork updated from **Settings →
  Turn proxies** showed its old version until the page was reloaded. A stopped server stays down, and the row reads
  **updating…** until every server it reached reports the new version.

#### Certificates and sign-in

- **Certificates:**
  - a panel could serve an expired certificate while acme.sh renewed it on time, because another program sharing the
    name (3x-ui, swg-sub) had taken acme.sh's install target; the panel now picks up renewed certificates itself, and
    nothing of ours takes or deletes another program's entry;
  - a bare-metal panel on a system without cron never renewed its Let's Encrypt certificate (Debian cloud images,
    some minimal VPS templates); cron is installed first now;
  - a node installed while the panel's certificate had expired pinned it and dropped out once the panel was renewed —
    **re-run the node installer on such a node** (its log says so once an hour);
  - a certificate reload while the panel was starting could stop it for good.
- **A panel that refuses every sign-in now says why and names the fix** — a password file it cannot read, one that is
  gone or empty, or a hash no password can match, which used to read as a plain "wrong password". On Docker it names
  `docker exec -it swg-panel swg-passwd`, not `systemctl`.
- **Panel access settings undid themselves:** an IPv6 listen address was accepted and then rolled back in silence (it
  is refused now, with what to use instead), and behind a reverse proxy every update and the next panel start flipped
  the TLS setting back and forth.
- **A Docker address change that expired while its check ran was applied anyway,** and on Cloudflare its confirmation
  could report a failed dry-run that was still running. An expired change is refused and says so, and the page waits
  as long as the panel does.

#### Updates

- **Updates:**
  - an update could sit for about three and a half minutes after "Update complete" when the panel was unreachable, and 25
    seconds when the panel had already refused the server's key; it now stops at the time it prints, or at the first
    refusal;
  - pressing **Update** again did nothing on a node whose last update found nothing to do;
  - a Docker panel never learned that a new release was out;
  - rolling a server back to an older version switched its updates to `main`;
  - updating a Docker node without a panel gave it a panel's files;
  - Docker panels upgraded from an earlier release kept that release's one-click updater, without 1.8.8's second way
    to fetch an update when raw.githubusercontent.com is filtered;
  - with its containers stopped, a Docker box's update did not show the version it was on.

#### Install, re-install, convert and uninstall

- **On Debian 12, a Docker node broke the host's own nft:** every nft tool on the host crashed while the node ran, an
  uninstall left a table in the kernel while saying it had removed it, and a Docker node converted to bare-metal could
  not change its routing or blocking until a reboot. The node now declares its sets in a form every nft reads (a
  running node's tables are converted when it starts on the new image), and the uninstall — and a convert, when the host
  cannot read them — removes a Docker node's tables with the node's own nft. **On Debian, installing AmneziaWG also
  looked like a failed install** — a Python traceback from the Ubuntu-only PPA before the source build; the PPA is tried
  on Ubuntu only now.
- **Re-running an installer undid what it was told or what the box had:**
  - a Docker re-install ignored `-domain`, `-port`, `-user`, `-base` and `-endpoint`, dropped settings from `.env`, and
    issued a new self-signed certificate that every pinned node refused;
  - a re-install given a new password (`-pass`, `BASIC_PASS=`) kept the old one;
  - a bare-metal re-install reset the node's client DNS to 1.1.1.1, dropped its links to other servers from its config,
    and moved the subscription server back to port 8444;
  - an unattended re-install could rename the node on the panel after the box;
  - a Docker node moved to another panel re-installed against the panel it had left, and one moved to a panel with a
    publicly trusted certificate stopped syncing at its next restart;
  - `--dry-run` typed after another flag ran a real bare-metal install.
- **A bare-metal panel uninstalled with its data kept did not come back as itself.** The login, certificate and install
  settings were deleted, so a re-install made new ones that every node refused. Keeping the data now keeps all of it,
  and a re-install comes back with the same login, certificate, address and node name. A bare-metal install also no
  longer deletes Docker data an uninstall kept.
- **Converting between Docker and bare metal lost things along the way:** the one-click updater, each interface's
  endpoint, a node's pinned certificate and the panel address it had learned, the node's client DNS, `SWG_LATEST_URL`,
  `SWG_TURN_MIRROR` and your own service drop-ins, the console's port, an adopted interface's own PostUp and PostDown —
  and a Docker master came back as a panel without a node. All of it is carried now; what cannot be is named and kept
  in a dated directory.
- **Uninstalling left things behind, or reached too far:** ip rules, `swg-passwd`, the installer's firewall rule, the
  Docker network and an acme.sh renewal stayed; a kept interface's clients lost DNS on Force-DNS; every Docker install
  and uninstall added another copy of an interface's NAT rules; a later uninstall could delete a firewall rule that was
  by then your own; and `uninstall.sh --dry-run` took a Docker node's interfaces down for real. A dry run changes
  nothing now.
- **A check for a running swg container could read "none" on a loaded box, and act on it** — taking a Docker master for
  a node, or deleting a Docker install's directory as a cancelled convert's leftover. Every such check reads the whole
  list now.
- **Installer and uninstaller messages said something other than what happened** — raw terminal errors in unattended
  runs, answers given in advance taken without a word, "couldn't reach the panel" for a refused key, a dry run that
  claimed to issue a certificate or printed another panel's login, a panel install that said the panel had not started.
  Each line now says what happened, and a dry run says it changed nothing. A node's service is labelled with its name
  on the panel, and bare-metal installs no longer leave empty `claims.untrusted.*` directories.

#### Subscriptions

- **The subscription server's port and state did not stay as set.** A `SUB_PORT=` given at install was never recorded:
  Settings showed 8444, the links carried `:8444`, and a re-install or the panel's second start moved it there. The
  address the panel put back could wait for swg-sub's next restart, and the panel's start and every update started a
  subscription server you had stopped. The panel now records and keeps the port it runs on, and a stopped or disabled
  swg-sub stays that way.

#### Panel screens

- **Keyboard and unsaved changes:** Enter in a user search pressed the window's main button; Escape in a list search
  closed the window behind it, or a pinned bubble under an open list; a change made by a click in **Edit interface**
  vanished on Escape; and text typed into a routing rule without Enter was dropped by Save. Enter now picks the typed
  name, Escape closes the top thing first, and the sheet asks before it drops a change or text not yet added.
- **About forty labels and messages were English in the Russian panel** — chart dates, the online count, page counts,
  the built-in blocking categories and the descriptions of their lists, and more; a check now reads each page's own
  text. Sentences that sent you to a Settings section by a name the sidebar does not show now say **Routing &
  Blocking**.
- **Small display fixes:** Block, Delete and Rotate all keys were a size smaller than the buttons beside them; the
  Blocking legend broke into columns; an interface's route read "Throughput" where it means traffic; two turn-proxy
  servers by the same author shared one name on the Overview; a server kept an empty counter for each interface that
  left device access; and a node's uninstaller said the panel had closed the connection without a reply.

### Security

- **A blocked or expired device kept its tunnel on an adopted interface — and, after a Docker → bare-metal convert or
  a re-install, on the panel's own interfaces too.** An adopted interface keeps the peers it came with, so a server
  removed only the devices the panel deleted or re-keyed there: a device you blocked, whose owner you blocked, or whose
  date ran out kept connecting. A Docker → bare-metal convert marked every interface it carried that way, the panel's
  own and the links between servers included, and so did a server taking back its interfaces after a re-install that
  had kept them. The panel now has every server drop the blocked and expired devices it still carries, on any
  interface — servers need no update for this — and unblocking or extending brings a device back. Updated installers
  and servers no longer mark: a convert or a re-install leaves each interface as it was, and a link between servers
  keeps no key the panel did not send. An interface marked earlier stays marked, since nothing on a server tells one
  the panel made from one it adopted; now that only means a key the panel has never seen stays on it, listed there as
  an orphan.
- **Traffic another server routed into a server by rule leaked out by that server's own address, even with the
  exit's kill-switch on.** It ignored the server's default exit, which whole-interface forwarding took, so the sites
  it reached saw the server's own address instead of the exit's — a privacy leak, and the one the kill-switch exists
  to prevent. It now takes the default exit the same way, unless you chose the address it leaves that server by, and
  with the kill-switch on it stops when the exit is down. Servers need no update for this.
- **On Force-DNS and Hybrid SNI, a Block on one interface could be bypassed through another interface's rule.** A
  site named by one interface's rule was taken away from a broader rule on another interface: a Block on
  `example.com` for wg0 stopped blocking `shop.example.com` the moment wg1 had any rule naming `shop.example.com`.
  That no longer happens, and a rule for chosen people likewise changes nothing for anyone it does not choose. Where
  two rules for the same devices overlap, the more specific one still wins, as before.
- **A client holding a valid password could crash a qWDTT server and drop every client on it.** A device switch, a
  revoked password or an idle timeout that closed a connection while data was on its way to it ended the server — by
  chance, or on purpose by a client switching its config between two devices. The fault was in every earlier build;
  fixed in qWDTT 1.4.3-4.
- **Re-installing with a saved Cloudflare token showed the token on the screen** — it was the prompt's default,
  printed beside the question. The installers now read a token with echo off and offer a saved one as `keep current`;
  nothing prints it, an unattended install's log included.
- **Re-installing a node could leave it trusting a certificate nobody had checked — or send its panel token to one.**
  A Docker node re-install turned off its check of the panel's certificate: a node that had pinned a self-signed panel
  came back verifying nothing. A bare-metal one pinned whatever certificate answered, even one that had changed since,
  or one that answered in place of a panel it had verified through a CA. A machine in the middle presents a different
  certificate too, and the node would then have sent it its panel token. Both keep their pin now while the panel
  presents that certificate or cannot be reached, and a node that verifies through a CA keeps doing so. When the
  certificate has changed, a re-install at a terminal asks, and Enter keeps the old pin. Without a terminal it never
  takes the new one: it keeps the old pin and says how to accept the new one once you have checked it on the panel's
  box — re-run with `TLS_FINGERPRINT=<new>`, or with `TLS_VERIFY=yes` when a public CA vouches for it, which is then
  verified rather than pinned. The pin is decided first: a re-install used to tell the panel "re-installing", with the
  node's token, to whatever answered, and drop the node's key backups before it compared the certificate at all. A run
  that keeps the old pin now stops right there, with nothing on the box changed and the token sent nowhere; and every
  call the installers, updates, converts and uninstalls make with a node's token checks the panel on that same
  connection — against the node's pin or its CA — as the node itself does.
- **A node's config file, which holds its panel token, became readable by every user on the box** after the first
  interface the node changed. It keeps its mode and owner now, and a file an older version left open is closed again on
  the next change.
- **Anything running as the panel's user could have root overwrite a `.json` file anywhere on the box.** The root
  helper that carries out the panel's privileged actions wrote its answers through the panel's own `netctl/`
  directory, which that user can rearrange — a folder there swapped for a link sent root's write wherever the link
  pointed — and the Docker helper took a request id holding `../` as a path. The helper now works there only through
  directories it has checked are root's own, follows no link the panel's user controls, and takes a request id as a
  plain file name. Its answers no longer pile up there either: the panel could never delete them (26 had gathered on
  one server), and the helper now sweeps those older than an hour.
- **An install printed a password you gave it.** `BASIC_PASS=` on bare metal and `-pass` on Docker appeared in the
  install's summary, so the log of an unattended install held the panel password in plain text (1.8.7 did the same). A
  password you give is never printed now — the summary says it is the one you gave; one the install generates is shown
  once, as before. The recovery menu of a node re-install, which runs unattended too, shows a leftover node key only by
  its first six and last four characters.
- **A bare-metal panel behind your own reverse proxy moved its subscription server off loopback at its second start.**
  Installed that way (your own proxy, nginx or Caddy), swg-sub listens on 127.0.0.1 and only the proxy reaches it. The
  panel's start-up check read Settings together with their defaults and took the default subscription address,
  0.0.0.0:8444, for one you had set: at the panel's next start it wrote that into swg-sub's drop-in, and swg-sub then
  listened on every address, around the proxy. 1.8.7 did the same. An address nobody set is no longer written; one you
  set in **Settings → Panel access → Subscription address** is kept, as before. Where it already happened, the update
  undoes it: the subscription server goes back to the address it was installed with, and the panel's log says so, and
  how to choose every address on purpose. That includes every address chosen in Settings under 1.8.7, which kept no
  record of the choice and so cannot be told from the panel's own: to keep it, set it again there. A server installed
  without a proxy, an address set in Settings under this release and a drop-in of your own are left alone.
- **A deleted interface's private key stayed on its server.** The Delete dialog says the interface's server key is
  removed; the node kept its own backup of it (`/var/lib/swg-noded/iface-keys/<name>.json`, on Docker under
  `data/node`) until its next re-install, and an interface created later under the same name took that old backup as
  its own. The backup now goes with the interface, and an interface created under the name of one deleted before takes
  its own key as its backup. Other backups of interfaces deleted before this update stay until the next re-install (a
  lost interface's backup, which restores it, is never touched).
- **A fresh Docker install kept the panel password in its `.env`** (readable by root only) until the next re-install.
  Once the panel holds its login, the password leaves the file and the install says so; an update takes it out of a
  Docker panel installed before. And the placeholder left in its place can no longer become the login: a panel whose
  login file was lost starts no more with `(preserved)` as its password — it refuses to start and says what to do — and
  a re-install makes a new one.
- **An uninstall handed the panel's recovery archives to whichever accounts the box created next.** A convert moves
  the panel's state aside together with its owners (`/etc/swg-panel.converted-*`, `/var/lib/swg-panel.converted-*`);
  the uninstall kept those archives and deleted the accounts that owned them, and the next accounts created on the box
  took over their user and group ids. An ordinary user account could then read the archived login hash and the live
  panel's TLS key and write into the archive; a system account could read the panel's session key — enough to sign in
  as an operator — its settings and every device's pre-shared key. Every earlier release did this. An archive now
  belongs to root alone from the moment it is moved aside, and the uninstaller hands every file it keeps to root before
  it deletes an account or the `swg` group. The next install, update or convert does the same to the archives an
  earlier build left. A box uninstalled with an earlier build keeps them as they are: delete the ones you no longer
  need, or give them to root (`chown -R root:root` and `chmod 700` on each). If accounts were created on such a box
  since, also replace the panel's session key (delete `session.key` from its state directory and restart the panel;
  everyone signs in again) and its TLS key (servers pinned to the old certificate then need their pin updated).
- **A Docker panel's container kept the panel password in its configuration** (`docker inspect`, readable by root)
  until the next update. The password left `.env` only after the containers were recreated from it — at every update,
  and after an install that set a new login. It leaves before the containers are created now, and after a new login the
  panel's container is created again without it.

### Upgrading

- **⚠️ A Docker panel on 1.8.7 does not tell you this release is out** (fixed in this one). Update it on the box:
  `sudo /usr/local/bin/swg-update`, or `docker compose pull && docker compose up -d` with its profile in the install's
  directory.
- **⚠️ Update the servers together with the panel.** Until a server reports the new version it takes the panel's new
  "busy" answer for a failure; rules for chosen people apply to nobody there, and its card says so; traffic other
  servers send out through it leaves by its default list's **Everything else** as a plain default — through that exit
  when it is one, by the server's own address when it is **Direct**, **Block** or **Forward to …** — and its card
  says so when that changes where traffic cascaded in goes; and **Upstream DNS**, **Client DNS**, the new **Drops**
  figure and the server-side fixes above wait for it. On a NixOS native node a rebuild does not restart the daemon:
  run `sudo systemctl restart swg-noded` once it is done.
- **A server's first sync after the update records its routing mode and resets nothing.** A server switched between
  modes before the update keeps what the old mode learned until you press **Reset learned IPs** or it reboots.
  Servers on Hybrid SNI or Kernel SNI also rebuild their routing chains once.
- **csqtt, qWDTT, WDTT-Plus and ildarmaga servers move to the new builds on their next sync** and restart once, so
  their clients reconnect. A server you rolled back to a chosen build stays on it; taking qWDTT back to 1.4.3-3 or
  earlier brings back the crash fixed in 1.4.3-4.
- **⚠️ Three things that looked blocked may get through.** A category switched off with **Filter on <server>** stops
  filtering on that server — switch it back on where you relied on it (see Changed). On Hybrid SNI and Kernel SNI, a
  **Block** rule below an Exit or Direct rule whose destinations overlap it no longer stops the overlap — move the
  Block above (see Fixed). And on Force-DNS a blocked site that shares its address with an allowed one now gets
  through — block such sites on **Hybrid SNI** (see Changed).
- **Two things that got through are blocked.** On Kernel SNI a **Block** rule by site name never blocked, and now does
  — check such rules before the update if you kept them only because they did nothing. And a Kernel SNI site rule no
  longer matches names that merely contain its letters (see Changed).
- **Servers with a Block rule or a content filter rebuild their routing chains once** (Hybrid SNI, Force-DNS and
  Kernel SNI), and a Hybrid SNI server's name checker restarts with the update, so the connections it was just
  starting to learn from are reset once.
- **Drops after the update.** On a kernel WireGuard or AmneziaWG client interface you reset before this update,
  **Since reset** starts over once, at the update.
- **Going back to 1.8.7 — the panel.** Saving an interface, a WDTT or a csqtt server on an older panel drops the
  chosen people from its rules for good; the rules stay, switched off — and switching one on there applies it to
  everyone on the interface. An older panel never reads a server's default list, so none of its rules apply: a server
  whose **Everything else** is an exit or **Direct** keeps that as a plain default, and one whose **Everything else**
  is **Block** or **Forward to …** lets traffic out by its own address. An address chosen under **As address** and a
  server's **Upstream DNS** only pause — Force-DNS servers ask 1.1.1.1 and 8.8.8.8 meanwhile — and apply again after
  the upgrade. The first save in **Settings** there clears the AmneziaWG 3.1 defaults under **Settings → Interfaces**;
  note them first.
- **⚠️ Going back moves turn servers to the older builds.** On their next sync csqtt, qWDTT, WDTT-Plus and ildarmaga
  servers take 1.8.7's builds and restart once, and the fixes above go with them: one config on a second phone is
  refused again, a client can crash a qWDTT server, and ildarmaga clients get 1.1.1.1 whatever **Client DNS** says. A
  server you rolled back to a chosen build stays on it. Coming forward moves them up again.
- **⚠️ AmneziaWG 3.1 interfaces on an older panel.** Devices already set up keep connecting, but every config, QR code
  and subscription page 1.8.7 produces for a 3.1 interface lacks the 3.1 lines and does not connect, and saving the
  interface there drops its 3.1 values from the panel. Right after going back, every 3.1 interface there is marked
  **modified** ("A setting was edited directly on the server") with nothing saved, and pressing **Adopt** there drops
  its 3.1 values just as a save does. To stay on 1.8.7, switch those interfaces to 2.0 before going back. Coming
  forward after such a save, the interface's Edit sheet says **Edited directly on the server** — press **Adopt**;
  **Restore panel value** turns the server to 2.0 and cuts every 3.1 device.
- **Going back on a fleet of more than 30 nodes** (or with **Mesh links** on **On demand**) links every pair of nodes
  again on the older panel's first sync — a new link on every node for every other node. Coming forward removes the
  unused ones within an hour.
- **Going back takes links between servers with only private addresses down again**: 1.8.7 cannot find their address
  (see Fixed). Coming forward brings them back on the first sync.
- **Traffic totals across a stint on 1.8.7.** Its days show no traffic; what flowed then is counted on the day you
  come forward, and traffic of peers created or deleted there, or sent before a server restarted there, is partly
  missing.
- **Going back to 1.8.7 — a server.** A server taken back keeps routing chains and sets it does not know — from rules
  for chosen people, a default list, and any Block rule below an Exit or Direct rule on Hybrid SNI or Kernel SNI. On
  Hybrid SNI they stop it applying the next change to IP learning. Run `sudo nft delete table inet swg_smart` on it
  once (on a Kernel SNI server that ran a default list, also `sudo ipset destroy swga`); it rebuilds within a minute.
  A Kernel SNI server that ran rules for chosen people also keeps unused `swgs_*` ipsets until a reboot — harmless;
  `ipset destroy` them to tidy. Its Force-DNS resolver asks 1.1.1.1 and 8.8.8.8 again, a WDTT server's **Client DNS**
  lasts only until the server is next reconfigured or restarted, and its **Drops** figure counts the kernel counters
  that are not loss again. A Docker node taken back adds an untagged copy beside each interface's NAT rule at its start
  — a harmless duplicate, removed on the way forward.
- **Going back takes one command.** On bare metal `SWG_REF` now takes a commit:
  `curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh | sudo SWG_REF=df3bb45 bash -s update`
  installs 1.8.7-beta, and the box's **Update** button goes on following the branch it followed — the header offers
  this release again, and one press brings it back. On Docker, set `SWG_IMAGE_TAG=sha-df3bb45` in the install's
  `.env` and run `docker compose pull` and `docker compose up -d` with its profile; remove the line to come forward.
  Every release's images now stay published (see Changed).

## [1.8.7-beta] — 2026-09-17

### Added

- **Networks behind a device.** A device can front a network — the office LAN behind a router, the home
  network behind a Raspberry Pi. List it in the device's **Networks** window and the node carries it, so
  clients reach it whether their interface sends traffic direct, forwards it to another node or routes it by
  rule. The window shows how to set up the device's side — an OpenWrt, MikroTik or Keenetic router, or a Linux
  computer — and the device only has to send its own interface's subnet back: the node gives clients of its
  other interfaces its own address there. The node can test on request that the network answers. You choose
  who reaches it: everyone on the node, or only its owner and the people and groups you share it with, each
  until a date or for good — enforced on the node itself. WDTT and csqtt users count where their server build
  can prove which user is sending. A user's sheet lists the networks they can reach, their subscription page
  does too, and DNS to a server on the network gets past Force-DNS, so its names resolve.
- **Who can reach a device, and Private devices.** Every interface, WDTT server and csqtt server has a setting,
  **Who can open connections to devices here**: **Everyone on this node**, **Same user and their groups**, or
  **Nobody**. The node enforces it, and the interface shows how many packets it stopped. A device's own
  connections, its internet access and the networks behind devices are not affected. A device marked
  **Private** is reachable only by its owner's other devices, and the networks behind it are the owner's alone,
  whatever its interface allows. ⚠️ The default applies to the interfaces you already have — see Changed.
- **User groups.** Put people in named groups under **Users → Groups** or from a person's own sheet. Members
  reach each other's devices on interfaces set to **Same user and their groups**, and a network can be shared
  with a whole group at once.
- **Relay works on smart-routing legs.** Forward or Relay was a choice only for a mesh leg carrying a whole
  interface. A leg that an interface uses for some destinations now has the same switch: only those
  destinations are relayed and the rest of its traffic goes on as before. The relay terminates TCP, so a rule's
  UDP always forwards. One switch can start several relays, and the CPU cap is shared by every relay on the node.
- **AmneziaWG survives a kernel upgrade.** A reboot onto a kernel without matching headers took every
  AmneziaWG interface down, mesh links included, with "Unknown device type". Bare-metal installs and updates
  now put in headers that follow the kernel and a pinned userspace AmneziaWG to fall back on. The panel says
  an interface is running on the slower fallback instead of calling it broken, and an update moves it back to
  the kernel module once the module loads.
- **Desktop apps for csqtt.** A csqtt server offered desktop users nothing. FOCSQ (Windows, Linux) and La Lune
  (Windows, Linux, Android) are now offered, and La Lune on Android is one-tap, like the CSQTT app.

### Changed

- **⚠️ After the update, devices of different users on one interface stop reaching each other.** An interface
  nobody has set is at **Same user and their groups**, and that includes every interface that existed before.
  Where people should reach each other's devices, put them in a group or set the interface to **Everyone on
  this node**. **Settings → Interfaces** holds the level new interfaces start with and lists the interfaces set
  to Everyone.
- **A node says that its clients can reach its own local network, and you can close it.** A client's traffic
  to the private network a node sits on has always left by the node's own network card, and nothing said so.
  The node's page now shows that network with a switch to keep clients off it, and **Settings → Network**
  hides and closes it on every node at once. Nothing changes until you use either.
- **Smart routing is offered on a single node.** It appeared only once the panel had a second node, so a lone
  server with a WARP account or another exit could not send chosen destinations out through it.
- **Updates get through where GitHub is filtered.** The version check, the release notes and the updater's
  first download came from `raw.githubusercontent.com`, the address such networks block. Each now falls back
  to GitHub's API — the same files from the same repository. The updater is also downloaded in full before any
  of it runs; a dropped connection used to run part of it.
- **The update check says what stopped it, and an update says how it ended.** The check retries within a short
  budget and names the cause when it cannot get through: DNS, a certificate, a refused or reset connection, no
  route, a rate limit, or a page that was not a version. A node's update reports one of three outcomes —
  updated, already up to date, or failed with the last of the updater's output — on its next sync, instead of
  "never reported a new version" five minutes later on a node that was already current.
- **A mesh leg without a Forward/Relay choice says why.** The control used to vanish. It now names the reason:
  the other end sends the traffic and owns the choice, nothing forwards through the link yet, or its routes
  have not been worked out yet.
- **Arming and disarming a relay is written to the node's log,** with the interface, the port and, when it is
  disarmed, the reason.
- **Force-DNS says what it does with encrypted DNS.** The mode card promised to block DoH and DoT; it flags a
  client that bypasses it, and the interface's DoH / DoT / DoQ block is what stops one. The flag now fires only
  where a lookup really got past Force-DNS, and it offers the remedies that exist.
- **Newer server builds.** WDTT-Plus 18, xxcipherx 2.0.0.72, amurcanov 1.2.4-3, qWDTT 1.4.3-2, ildarmaga
  1.5.0-3 and csqtt 2.1.9-2; what they fix is under Fixed and Security. ildarmaga is labelled 1.5.0-3 because
  v1.5.0 is the newest source its author has published — the builds called 1.5.40 were made from it too.
  WDTT-Plus 18 refuses the in-tunnel update, download, HTTPS and deploy requests that upstream 18 adds.

### Fixed

- **A relay could be driven into connecting to itself.** One TCP connection to its port, from anywhere that
  could reach the node, made it dial itself over and over: 6 open files to 47,780 in six seconds, then no
  answer at all. The port is closed to everything but the divert, and the relay refuses its own address.
- **A relay that had stopped serving anyone still counted as healthy,** so its interface swallowed every TCP
  connection while the panel showed it working. The node now compares the traffic handed to the relay with the
  connections it took, and withdraws the divert when one moves without the other.
- **On a relay-mode interface, a device could not accept a TCP connection from elsewhere on its node.** The
  divert took every TCP packet from the interface: the device's replies went to the relay, the watchdog read
  them as failures and switched the relay off, and a client dialling the node's own address looped through the
  relay thousands of times. The divert now takes only a new connection that leaves by a mesh link.
- **A relay switched back to Forward kept running after a restart** — a listener on every address that nothing
  supervised. It is now stopped on the next pass.
- **Removing a node left every interface that forwarded to it pointing at a ghost.** Their clients quietly left
  by the node's own address and the egress control rendered blank. They are reset to direct, on the removal and
  on any later save, and the node whose routing changed is named.
- **A client on a forward-mode interface could not reach other devices on its own node.** Its packets went out
  the mesh leg and bounced between the two nodes until they expired.
- **An interface routing to two device exits NATed only one of them at a time.** The rule moved between the
  exits on every pass, so traffic out the other one left with the client's private address.
- **An imported exit whose tunnel stopped carrying traffic still counted as up.** A WARP account or a pasted
  profile whose device is up but whose far side has answered nothing for 30 seconds is now routed around like
  a down exit — by the node's own address with the kill-switch off, refused with it on — and the node says
  which happened.
- **An interface whose `Address` line lists IPv6 first was read as IPv6.** Its clients got no NAT and no
  forwarding, and every peer add was refused.
- **A newly enabled routing-list provider showed no lists until the page was reloaded,** and no provider could
  be found by its own name.
- **After Reset learned IPs or Reset routing, Force-DNS sent cached sites out the wrong way.** Names dnsmasq
  already had cached stayed out of their sets until their TTL ran out, so they left by the entry node instead
  of their rule's exit. The node now clears dnsmasq's cache when it empties a set.
- **Restoring a plain WireGuard interface brought it back as AmneziaWG,** and its clients could no longer
  connect. See Upgrading.
- **A plain WireGuard interface outside `/etc/wireguard` could not be restarted, stopped or deleted** — on every
  Docker node once its container was recreated, and on a node carried from Docker to bare metal. Delete removed
  the config but left the device up with its peers, and a copy in the other directory brought it back at boot.
- **A peer whose preshared key was changed in the panel could stay disconnected for days.** The node now
  compares the live key and re-applies one that has drifted.
- **A new peer could be given an address the node already uses itself.** The picker skipped other peers and the
  interface's own address, but not an exit's tunnel address inside the same range — an imported profile's
  address, say. That peer showed online while nothing reached it. The picker now skips every address the node
  holds, a disabled exit's included; a peer already given one keeps it until its address is changed.
- **Mesh links read 0/N on NixOS and Docker nodes.** Neither had `ping`, so the probe never measured a link;
  links named with a custom prefix were never measured on any node.
- **On a distribution that confines the WireGuard tools with AppArmor, no interface could be created.** The node
  daemon ran with `NoNewPrivileges`, which stopped the kernel executing `ip`, `wg` and `awg`, and the panel
  blamed the port. The directive is gone, including from installed units, and a refused bring-up now says which
  of the two refusals happened. Interfaces read through `/run/wireguard/*.sock` (WDTT, csqtt, userspace
  AmneziaWG) showed no peers on those hosts; installing or updating a node adds the two AppArmor rules they need,
  or says where to add them.
- **A NixOS node was told to run commands that cannot stick,** such as editing a `docker-compose.yml` its host
  does not have. Advice now asks whether the node is declared before it asks whether it is a container.
- **The abuse-blocking table stayed empty after being flushed in place.** SMTP, QUIC, torrent and port-scan
  blocking read as applied while it blocked nothing; the node now rebuilds it.
- **A Docker node pinned to a build ran its host helpers from `swg-node:latest`** — an image nobody chose,
  pulled on hosts that had never fetched it. Helpers now run from the node's own image.
- **samosvalishe was not offered for AmneziaWG interfaces,** although it has carried AmneziaWG since v3.2.0.
- **A turn-proxy that kept crashing read as running.** A proxy bound to an address its box no longer had died
  262 times in ninety minutes behind a green card, cutting every session each time. The node now reports a
  crash loop for as long as it lasts, and the node card, the proxy's card and its sheet say the same.
- **A new turn-proxy was offered an address the box no longer had,** and the warning meant for that could never
  fire. The form now pre-selects the address only while the node reports having it.
- **When a box changed its address, nothing said what still pointed at the old one.** A node whose stored dial
  address has left the box says so on its card, and so does a WDTT server, a csqtt server or an exit still bound
  to a departed address.
- **A `wingsv://` link could switch a client option on but never off.** A device that had once imported "no
  obfuscation" kept sending plain WireGuard, which an AmneziaWG interface drops in silence. Links now state
  every option either way.
- **A NixOS node's take-over of a WDTT or csqtt server running in a container left two servers.** The stop never
  ran and the container's restart policy brought the old server back. The node now stops the container with
  the right tool, or refuses the take-over and says why; podman containers are stopped too.
- **The subscription page offered macOS a csqtt cell for an app that does not exist there,** plus a tab that
  led nowhere. "by" before an app's author was English on Russian pages and in the panel's app pickers.
- **The NixOS enrolment the panel prints failed on a stock box.** It needed git, which NixOS does not ship, and
  opened no UDP ports, so clients never connected while the node reported healthy.
- **A fresh NixOS container node rebuilt itself about half a minute after installing,** restarting the node
  container for an update nobody asked for.
- **`uninstall.sh --dry-run` without root reported that the host was NixOS.**
- **Converting from Docker to bare metal left the kept login unreadable by the panel,** which then refused every
  request, and lost the graph history.
- **`--dry-run` on the Docker installer wrote four files into the install directory.**
- **Dates followed the browser's language instead of the panel's.**
- **A password manager could fill a saved login into a user's sheet,** where the vault unlock field sits beside
  other text fields.
- **«Датапас» was not a Russian word.** Two labels now read «Путь данных».
- **amurcanov and WDTT-Plus servers deleted the owner password's device on every reconcile,** cutting its
  session. Fixed in amurcanov 1.2.4-3 and WDTT-Plus 18.
- **xxcipherx 2.0.0.70 broke under ordinary roster changes.** A password added from the panel could not connect
  until a restart, any removal made the next start fail and loop, and every change reassigned addresses between
  users. Fixed in 2.0.0.72.

### Security

- **A panel that could not read its password file served everything without a login.** An unreadable file was
  treated like no password at all — a documented mode — so a published panel whose `/etc/swg-panel/auth` only
  root could read handed its roster to anyone. A named password file that cannot be read, or is empty, now
  closes the panel: every data request is refused, `/metrics` and the API included, and the login page names
  the file and the fix. Nodes keep syncing throughout.
- **`swg-passwd` left signed-in sessions valid.** Resetting a lost or leaked password with it kept every existing
  session for its full week; it now ends them, as a change inside the panel does.
- **On Docker older than 28 with a FORWARD policy of DROP, VPN clients could reach containers' unpublished
  ports.** The node's tunnel accepts sat above Docker's own rules. Traffic bound into Docker's bridges now goes
  back to Docker to decide.
- **A WDTT or csqtt client with a valid password could take another client's address or outlast its own
  revocation.** csqtt accepted any source address inside the tunnel and let a second password adopt another
  client's device; qWDTT's RAW path let a second password take a device's address and receive its traffic, and
  kept a revoked password's live RAW session; ildarmaga kept a revoked password's WireGuard and RAW sessions, and
  accepted a spoofed source on RAW. Fixed in csqtt 2.1.9-2, qWDTT 1.4.3-2 and ildarmaga 1.5.0-3.

### Upgrading

- **⚠️ Devices of different users on one interface stop reaching each other** as soon as a node is updated —
  the first entry under Changed. Decide per interface before or right after updating: a group, or **Everyone on
  this node**.
- **Update the nodes as well as the panel.** A node still on 1.8.6 carries no networks, does not enforce who can
  reach a device (its interfaces show **not enforced**), and keeps its node-side defects. On a NixOS native node
  a rebuild does not restart the daemon: run `sudo systemctl restart swg-noded` once it is done.
- **WDTT and csqtt servers move to the new builds on their next sync** and restart once, so their clients
  reconnect. A server you rolled back to a chosen build stays on it.
- **A plain WireGuard interface you restored under 1.8.6 stays AmneziaWG.** 1.8.7 cannot tell it from a real
  AmneziaWG interface. Its users need the AmneziaWG app with the config the panel shows now, or delete the
  interface and create it again as WireGuard.
- **Going back to 1.8.6.** Bare metal needs nothing. A Docker node keeps two firewall tables that version cannot
  manage: `sudo nft delete table inet swg_reach; sudo nft delete table inet swg_share`, or reboot. On NixOS, see
  [Going back to an older build](nix/README.md#going-back-to-an-older-build).

## [1.8.6-beta] — 2026-09-11

### Added

- **A node can now leave by something other than its own address.** Register a free Cloudflare WARP account
  in one click — or paste a WARP+ licence from the mobile app and the exit comes up on WARP+ — paste a
  WireGuard profile from anywhere else, or point at a network card or tunnel the box already runs. Any of them can be the node's default way out, one interface's way out, or the destination of
  a single routing rule — the same question, asked the same way, in every picker that asks it.
- **A kill-switch per exit.** With it on, traffic using that exit is refused the moment the exit stops
  working, instead of quietly falling back to the node's own address — which is the one thing an exit exists
  to prevent. It is a route installed whether the device is up or not, so the very next packet is refused,
  with nothing of ours having to notice first.
- **An exit's original account survives losing the node's key.** The key is sealed under your encryption key
  and the panel only ever holds ciphertext it cannot open. If a node re-registers and the address websites
  see changes, the row says so and offers the old account back.
- **Hybrid SNI routing.** The kernel matches IP categories and reads the TLS handshake for host categories in
  one pass, with no helper process — the throughput of the IP engine with the reach of the name engine.
- **Recreating a lost interface puts back what it was.** Its endpoint, port, MTU, DNS, keepalive and
  obfuscation band all come from what the panel held, instead of the fleet defaults; and an AmneziaWG
  interface comes back as AmneziaWG.
- **A NixOS node reports which build it is running.** Two builds of the same branch used to be
  indistinguishable to the panel.
- **The iPhone app can open a csqtt server.** anton48's VK TURN Proxy added csqtt in build 364, so a csqtt
  server is no longer Android-only — the same `csqtt://` link serves both apps, and iOS users are offered the
  app instead of "no client for this platform".
- **Speeds can be shown in bits.** Settings → Display → Throughput units. Bytes stay the default — it is
  what the node counts, and what totals are shown in — but a panel set to bits reads 200 Mbit/s where a
  speed test reads 200, with no dividing by eight. Totals are always in bytes.
- **Every leg of the mesh is either Forward or Relay, and the panel says which case you are in.** Forward
  sends packets across the link untouched: the cheapest option, nothing in the path to fail, and the right
  one while the leg is healthy. Relay makes the node answer the client itself and open its own connection
  onward, so loss on a bad leg stops reaching the user — in exchange it costs noticeably more CPU and buys
  nothing on a clean link. The card reads the leg's live loss and names the choice that fits, and a CPU cap
  bounds what the relay may take. ⚠️ A divert whose relay is not serving is a blackhole, not a no-op, so the
  rule exists only while a watchdog has just proven the relay answering from inside its own event loop —
  anything that cannot be proven is removed on that pass, and "could not check" counts as cannot.

### Changed

- **Every dropdown in the panel is one control.** The last 35 native selects were replaced, so grouping,
  keyboard navigation, disabled rows that say *why* they are disabled, and the way a long list scrolls now
  behave identically everywhere — including the ones you reach with the keyboard alone.
- **The exits you can see and the exits you can manage are on one screen.** They were on two, which meant a
  device you could route through was not a device you could rename, switch off or remove.
- **A box installed from a branch or a tag keeps tracking it.** One-click Update used to fetch `main` on
  every box, whatever it was installed from — so a panel tracking a pre-release branch silently rolled
  itself backwards. Nodes track their own installed ref too, and an update heals a box that never recorded
  one.
- **A routing rule says when it cannot run here, and when it points at nothing.** The summary counts both,
  separately, without opening the section — a target this node's mode cannot match is a different problem
  from a destination that has been deleted.
- **The exits grid explains its two switches.** Kill-switch and Active are the only controls there that
  change what happens to traffic and to an account, and neither said what it did.
- **Each routing mode says what it can and cannot match.** IP-only takes ranges and networks; Force-DNS
  adds sites and zones; Kernel-SNI takes sites as text and text patterns; Hybrid SNI takes all of them. A
  rule whose target the node's current mode cannot run now says so on the rule itself instead of quietly
  matching nothing, and the summary counts it without opening the section. Punycode names are shown the way
  they were written.

### Fixed

- **A rule whose destination node had been deleted rendered as a blank control and routed nothing.** All of
  that interface's traffic went out the node's default instead, with nothing on screen saying so.
- **Force-DNS reported its resolver "down" whenever there was nothing to resolve.** Both other host engines
  already knew that idle is not broken.
- **Recreating a ghost interface was refused at its own port,** with a message naming the very interface
  being recreated.
- **`convert.sh --dry-run` converted.** The flag every other installer honours was accepted, ignored, and
  the conversion ran — and the front door announced a preview of it.
- **An uninstall left a systemd override behind** that the next install of that name silently inherited, and
  which suppressed the heal that would have corrected it.
- **`--build` on the docker installer named nothing it built.** The flip that switches compose from the
  published images to a local build matched a tag that had not been a literal for two releases, so it left
  every service carrying both. Corrected — and a build install now pins its own image tag, so what a box
  built from source is distinguishable from what CI publishes from `main`, and cannot be replaced by it.
- **An interface name the box does not have became a permanent per-sync error.** `MANAGE_IFACES=none`
  installed cleanly, printed a green summary, and wrote a managed interface called `none` into the node's
  config — after which the node reported `none: cannot read interface` on every pass, for ever. Both the
  node and the master installer now refuse a name that is not there, and say what the box does have.
- **Russian read "1 пир получат"** — a count as the subject of a verb that cannot agree with it — in four
  places, and two more the audit could not see.
- **Reordering your nodes did not reach every screen.** The Nodes screen is drag-reorderable, but the peer
  sheet, the interface picker, the turn-proxy list and the mesh grid each re-sorted nodes alphabetically —
  so the server you put at the top was third everywhere else, with nothing explaining the disagreement.
- **Opening the panel at `/index.html` was reported as "a previous address".** The migration ribbon
  compared the raw path against the mount base, which never carries a file name — so a bookmark, a
  hand-typed URL or a proxy that does not rewrite `/` produced a banner offering to send you to the address
  you were already on.
- **A speed said which unit it was in — and then stopped, exactly where it mattered.** Small rates read
  "512 B/s"; large ones read "23.8 M/s", the B dropped the moment the number could be misread. On a screen
  about network speed a bare "M/s" is read as megabits, because bits are what every speed test and ISP plan
  quotes — so a panel showing 23.8 beside a speed test showing 200 looked like it was under-counting by an
  order of magnitude. It was not: 200 Mbit/s *is* 23.8 MB/s. Every hop from the node's counters to the graph
  was measured and carries the rate exactly; the unit letter now stays on at every size.

## [1.8.5-beta] — 2026-09-02

### Added

- **A newer server build for every fork the panel builds, with the one you were on kept as a rollback
  target.** csqtt 2.1.9, qWDTT 1.4.3, WDTT-Plus 15, xxcipher 2.0.0.70 and ildarmaga 1.5.40-2, each published
  for amd64 and arm64, as every fork build always has been. The version picker still lists the build you were
  on, so an upgrade stays reversible.
- **ildarmaga's RAW-IP datapath is now the panel's to place.** It used to derive its own listener from the
  DTLS port and always bind it, on a fixed interface name — a port the panel never allocated, and a name two
  servers on one machine would fight over. RAW is now an explicit choice per server, on the port the panel
  reserves, with its own interface and subnet.
- **The panel now tells you when a proxy on a node is behind, not just the panel itself.** The header update
  bubble covers the whole fleet: which forks have a newer build, which nodes are running the old one, and —
  before you press anything — exactly which servers will restart. Updates are grouped by fork rather than
  listed once per node, so a fleet of ten servers no longer produces ten rows saying the same thing, and a
  node's own page says when that node in particular has servers behind.

### Changed

- **Every client app a fork can actually drive is now offered.** Which apps a proxy can hand out is decided
  by one table — the compatibility matrix — instead of a second, hand-kept list beside it. The practical
  effect is more choice where it was silently missing: the legacy qWDTT client on the four WDTT forks, and
  FreeTurn on WINGS-N, Moroka8 and anton48. Apps are ordered by how well they fit: a fork's own app first,
  then compatible apps, then command-line builds, with connections that work but lose obfuscation last.
- **Forks are named by their author and their product, never by an internal id.** "SpaceNeuroX" tells you
  who maintains a server and "qWDTT" tells you what is running; neither on its own is enough, and the raw id
  was leaking into places meant for a name. Update lists sort by that name too, so the order matches what
  you are reading rather than a key you cannot see.
- **A node sizes its UDP buffers to the machine and keeps them across a reboot.** Proxy handshakes were
  being dropped under load because the kernel's socket ceiling was left at its default; the node now raises
  it against what the box can actually give and how many listeners it is running.

### Fixed

- **RAW mode refused to work with a portable config on qWDTT.** The server bound each generated password to
  one device, which is exactly what a portable config is not, so every RAW data worker was turned away while
  the one that fetches the config was let in. The tunnel came up and carried DNS and then delivered nothing —
  "connected, but no internet".
- **xxcipher stopped loading its own peers on any tunnel subnet but the default.** It re-checked stored
  devices against a hardcoded address range, so records written for a different subnet were rejected on
  startup and the server died — after the peer had connected once, which made it look like the server had
  broken by itself.
- **A config could be issued for a different vendor's app that shares a name.** Two different clients are
  both called "PWDTT" — one from luminescq, one shipped inside ildarmaga's own release — and they take
  different link formats. The panel handed ildarmaga users the wrong one, and their app rejected it outright
  as corrupt. A fork's own app is now always offered and preferred, on the panel and on subscription pages
  alike.
- **An app was offered on the one proxy that cannot run it, and hidden on the one that can.** The VK TURN app
  by MYSOREZ loads a fork's own core, so it only works where that core exists. It was listed for anton48,
  which has no such core, and withheld from samosvalishe, which ships one — the obfuscated Android path that
  fork is best used with.
- **A RAW peer flickered between online and ready.** Liveness was judged on instantaneous byte movement, so
  an idle-but-connected peer read as offline every time it stopped sending. It now gets the same grace period
  a WireGuard peer has always had, and a RAW peer's tunnel address reaches the panel instead of being dropped
  on the way.
- **A peer's QR code could be squeezed to nothing.** The note about the panel's fallback VK link sat beside
  the code in the same row and took its width; it is now a footnote under the config, and it no longer tells
  an unassigned peer about a subscription page it does not have.
- **Clients using encrypted DNS were disconnected instead of being named.** Forced DNS treated DoH and DoT as
  something to break; it now identifies those clients and says so, keeps its status badges legible on the
  live view, and no longer lets a client's own DNS cache outlive the routing decision that changed.
- **A stored config could stay silent about a key that no longer opens it.** Re-keying the vault left older
  entries unreadable with nothing said, a locked vault was reported as a missing config rather than a locked
  one, and a key that had stopped working simply produced nothing. Each of those now states what happened.
- **An update could be offered that changed nothing, or a newer build could be called out of date.** One
  version was advertised over another that differed only in formatting, and a proxy running something newer
  than the published release was reported as behind. The update check also pins its version and changelog
  fetch to an immutable commit, so a moving branch cannot change what it reports.
- **A mesh link showed as up with only one end reporting.** Both ends are required in the link card, matching
  what the map already did.
- **The provider catalogue sat on the request path and remembered failures.** A lookup that failed once kept
  answering from that failure; it is now off the request path and a failed fetch is not cached.
- **A routing category's address list was discarded instead of treated as a floor.** Rebuilding a category
  could shrink it below the addresses it is defined to contain.
- **A traffic rate and its unit were split across a line break** in the proxy chart, so a number could be read
  against the wrong scale.
- **Two messages had no Russian translation** and rendered in English.

### Security

- **An unreadable panel pin silently disabled pinning.** A node that could not read its stored certificate pin
  carried on without one rather than refusing to sync — a downgrade that looked exactly like a healthy node.
  It now fails closed and says why.

## [1.8.4-beta] — 2026-08-30

### Added
- **A node can be rebuilt onto a new box, because the panel — not the box — holds its identity.** A server
  that died, or that you are replacing on purpose, no longer takes its interfaces with it. The panel keeps
  every interface's keypair, address and peer set, shows you **what the rebuild will change before the token
  rotates**, and puts the identity back on the new machine: the same public keys, so every client config and
  QR already in someone's hands keeps working. Interfaces the panel escrowed keys for come back *as
  themselves*; ones it never held a key for are listed as such, up front, instead of quietly reappearing
  empty. The old box, if it is still out there, is marked — a rebuild is not a thing you should have to
  guess the state of.
- **A node can be moved to another panel, and moved back.** Transfer hands the whole node across: its
  record, its interfaces, its peers with their titles and users, the subscription token map that keeps
  existing sub links opening, and each peer's stored config byte-for-byte. The receiving panel gets a
  **fingerprint baseline** so it can diff its own capture against where the node came from. The far panel
  can hand it back, and it comes home *as itself* — same node id, so nothing keyed on it moves. What
  travels is authorised by a **transfer token**: one value to paste, not a whole enrolment command, and a
  panel refuses a bundle for a node it already holds.
- **Reclaim a turn-family server the node is still running and no panel claims.** After a migration or a
  re-enrolment, a WDTT/csqtt server could be live on the box with no record anywhere. It is now adoptable
  from the panel, **with its users**, instead of being invisible until something collided with it.
- **Mesh egress — which of a node's own addresses it dials the rest of the fleet from.** A box with several
  addresses no longer leaves this to the kernel's default. It is set per node in Network settings, and a box
  with a `/32` address and an onlink gateway can pin a source too.
- **A node can answer to more than one name.** "Hostnames for this node" takes the extra names a node is
  reachable at, and every address picker in the panel offers them.

### Changed
- **The node record mirrors what the node manages, instead of being a hand-kept list.** Onboarding an
  interface brings its peers with it, the turn family mirrors too, and a mesh link a previous panel left
  behind is no longer invisible just because the registry is new.
- **An interface's kind is asked of the kernel.** The panel used to believe whatever the record said, which
  is how obfuscation parameters ended up written into a plain-WireGuard conf and how a `wg` interface could
  wear an AWG badge. The kernel is now the answer, and the agent skips obfuscation on anything that is not
  AmneziaWG.

### Fixed
- **Interfaces built from source did not survive a reboot** — on any box that compiled the tools, nothing
  on the machine could start them again, and every screen showed them healthy right up until the reboot.
  This hit both AmneziaWG and plain-WireGuard interfaces. The panel now reports boot persistence per
  interface, each interface is enabled under its own tool, and a down interface is repairable from the panel
  instead of being a grey card with no reason and no button.
- **A queued peer removal could be cancelled by a sync that mentioned no interfaces.** A node that reported
  nothing — briefly, for any reason — cleared work the panel had queued. Absence of an interface is not
  evidence about its peers, and is no longer treated as any.
- **The installer refused a bare port.** Answering `8443` where it asked for an address was read as a
  hostname. A bare port is now a port.
- **A Docker install published `:80` blind and could take the panel down at switch-over** on any box whose
  port 80 was already someone's. It checks first; `SWG_FORCE_PORT80=1` overrides.
- **TLS, four ways.** The subscription surface can need a certificate of its own; `skip` meant two things
  and four places read only one of them; "Existing certificate files" now covers a certificate the panel
  serves but does not issue; and a failed order left behind a key that refused every retry.
- **`SWG_PANEL_WEB=.` served nothing but 403s**, and a panel on plain HTTP said so instead of throwing a
  `TypeError`.
- **A panel following a pre-release branch downgraded itself on every update.** The one-click update fetched
  the right branch's installer and then installed the *stable* branch from it, because the branch lived only
  in the URL and nothing read it back out. The ref is now taken from the address the installer came from.
- **A leftover directory could send a bare-metal box down the Docker path.** An `/opt/swg-panel-docker` left
  behind by an earlier conversion was treated as an installation, and the update failed on container
  networking having never touched the panel that was actually there. Both the update and the closing summary
  now want real evidence — containers that have actually run, and the environment they came from — so an
  aborted conversion's remains stop outranking the install beside them. The same summary no longer reports a
  bare-metal master as a Docker host with a blank address and an unknown certificate.
- **Turn proxies stayed on the image they were first started from.** A node moved to a different build left
  them running the old one indefinitely — the node checked that they were running, never what they were
  running. A proxy on the wrong build is now noticed and restarted onto the right one.
- **A failed certificate renewal was invisible until the certificate was nearly gone.** Renewal could fail
  every hour for weeks while the console showed a healthy certificate, because the panel watched only the
  expiry date — and the result it did compute was never shown anywhere. Renewal health is now reported in
  Settings → Panel access, and it is judged on *this* panel's certificate: a store carried over from another
  host can hold domains that have nothing to do with the panel, and one of those failing is not this
  panel's problem. A converted panel also no longer floods its log with errors from the previous host's
  paths on every renewal attempt.
- **An unreachable panel could talk you into re-issuing a working peer.** A momentary connection failure
  made the QR/config sheet report "No stored config — re-issue this peer" for a peer whose config was on
  disk the whole time, and it *persisted* that verdict — it survived a reload, and the only thing that
  cleared it was the very re-issue the message recommended, which destroys the config it was wrong about.
  The sheet now tells "could not reach the panel" apart from "this peer has no config", records nothing for
  a request it never completed, and the false markers an earlier build wrote are cleared once on upgrade.
- **A full uninstall could leave pieces of the panel running.** On a bare-metal master it left the Docker
  network-control units behind — one of them a *running* timer, polling for a panel that no longer existed —
  along with an orphaned enablement symlink systemd then reported for ever, and our container images
  (removal matched a single tag, not the repository). And an unattended Docker uninstall kept the panel data
  and node configs it had been told to delete, because a local default shadowed the preset before it was
  read. All of these are now cleared.

### Security
- **A sealed key is only escrow if the *current* vault can open it — and the browser now proves that.** The
  panel stops asking nodes to seal keys it could never store, records the proof when a vault opens one, and
  a re-install no longer severs the link to a key the panel holds escrow for. The check covers the WDTT
  family too, which the first pass left behind.

## [1.8.3-beta] — 2026-08-27

### Added
- **Private panel access — the console moves behind an SSH tunnel, and the fleet never notices.** Settings →
  Panel URL can now serve the operator console on a loopback port you reach over `ssh -L`, leaving the public
  address answering **node routes only**: a browser hitting it gets a 404 where the panel used to be, while
  every node keeps syncing across the change. This is the answer to *"switch 0.0.0.0 to 127.0.0.1 without
  hurting the nodes"* — the UI disappears from the internet without a second certificate, a second hostname
  or a firewall rule, and nothing about the node connection changes. The move is **confirm-or-revert**: the
  panel binds the new console alongside the old one, and unless your browser lands on it and confirms, the
  timer puts everything back. A wrong port, a tunnel that never came up and a forgotten firewall rule are all
  the same case, and none of them can lock you out.
- **Docker and NixOS can wire the console port up front.** A fresh Docker install publishes
  `127.0.0.1:8445` for it (set `CONSOLE_BIND`/`CONSOLE_PORT` in `.env`), and the NixOS module gains
  `consolePort` / `consoleHost`. ⚠️ An **updated** Docker panel keeps its existing compose and therefore has
  no console port — the panel says so in as many words and tells you to re-run the installer, which restages
  `docker-compose.yml`.

- **Updating the panel updates the fleet with it.** Update the panel from its own Update button and every
  node that can update itself is asked to follow in the same pass, instead of you visiting each server.
  Nodes that cannot are skipped with the reason said out loud: one that shares the box with the panel
  updates *with* it, one may be already current, one may not have reported recently, and a declarative or
  container node's installation belongs to the configuration that built it. Nothing is ever staged whose
  only possible outcome is a red tag.
  ⚠️ **This first takes effect on your _next_ update.** The sweep is run by the panel you are updating
  **from**, and 1.8.2 does not have it — so updating *to* 1.8.3 still leaves each node to be updated on its
  own, from that node's Update button. Updating 1.8.3 → 1.8.4 is the first one that carries the fleet along.
### Security
- **Brute force now costs the attacker time, and never costs you your panel.** Repeated failures on
  `/api/login`, on a node token or on the external API token draw a growing, capped delay. The credential is
  checked **first**, so a caller holding a working one is served no matter what the counters say — a node with
  a valid token can never be delayed, refused or stranded by this, whatever else is happening to the panel.
  The second factor is the one that is genuinely breakable by guessing, so it is hard-capped; recovery codes
  are exempt, which is what stops the cap from becoming a lockout an attacker could arm on purpose. It is
  deliberately **not** per-IP: most panels sit behind a reverse proxy or Cloudflare, where every request
  carries the proxy address, so a per-IP bucket would be one bucket for everybody and a single attacker could
  lock the operator out of their own panel.

### Fixed
- **NixOS: removing a node left its WDTT and csqtt servers running.** On the native arm,
  `services.swg-node.enable = false` followed by `nixos-rebuild switch` removed the node and left every WDTT
  and csqtt server it managed still running and still bound to its public port — the reaper that stops them
  knew only the turn-proxy unit names. Nothing was exposed that had not been exposed before, but the operator
  had been told those servers were gone. The container arm was never affected (those run as children of the
  node container and go with it), and bare metal is handled by the uninstaller.
- **Certificates the panel issued itself had no renewer and expired silently at 90 days.** acme.sh keeps its
  state under `$HOME`, and the panel's TLS helper runs from systemd with no `HOME` — so a certificate issued
  from the Access screen went into a second store that the renewal cron never looked at. Every address change
  made from the panel produced a certificate nothing would renew, and nothing said so. There is now one store,
  pinned explicitly, and updating moves any domain the canonical store is missing into it. Nothing is deleted:
  a domain present in both is left alone and the stray tree is kept, so a bad merge is reversible by hand.
  ⚠️ **If you ever changed the panel's address from the Access screen, this update is what gives that
  certificate a renewer.**
- **A failed certificate order could be stored as though it had succeeded, and abort an install half-way.**
  acme.sh 3.1.3 and older write the certificate authority's reply into the certificate file even when that
  reply is an error, so a failed issuance left behind something shaped like a certificate. The installer
  believed it, skipped the self-signed fallback it would otherwise have used, and then died on the chain that
  was never there — leaving TLS unwired and a proxied panel answering 525. The check now insists on a real
  certificate, a failed install step no longer aborts the run, and both the installer and the Docker image
  require acme.sh 3.1.4 or newer.
- **Reverting an address change could not be retried.** Dropping a certificate kept the domain registered, so
  the second attempt was refused while the dialog told you to try again.
- **On Docker, the check that reports how a certificate turned out gave up before the certificate arrived.**
  It allowed a few seconds; a DNS-01 issuance takes a minute or more. It now waits for the mode it is watching.
- **A hover bubble on a phone was a trap.** The node deployment bubble opened on tap and had no way out — no
  Update button of its own and nothing to dismiss it but reloading. It now carries the action it describes and
  closes when you tap outside it. The `+N` bubble also grew the row it was meant to float above.
- **The update dialog could show a stale changelog.** A corrected release note could not reach the operator
  until the panel restarted; checking for updates now refetches it.

## [1.8.2-beta] — 2026-08-26

### Added
- **A deployment is primary, backup, or neither — and the order follows.** The star on each deployment is a
  three-state control (unmarked → primary → backup → unmarked) and the label is the operator's, not something
  derived from position: a peer nobody has marked now shows no role at all, where its first deployment used to
  be called "Primary" and every other one a "Backup" of it. Roles are deliberately not exclusive — a peer that
  spans protocols can carry a primary in each family, since a turn proxy is no fallback for a WireGuard tunnel.
  The panel and the subscription both order by it: primary first, unmarked next, backups last. The mark moves
  on the click rather than after a poll.
- **A server name for samosvalishe relays.** It labels the connection in the FreeTurn app's own list, and takes
  the same `{fork}` / `{host}` / `{port}` templates every other fork's name does — "Frankfurt {port}"
  becomes "Frankfurt 56009". The link already carried the field; there was simply no setting to fill it.
- **A relay running a TCP tunnel says so in its link.** `mode` (udp = WireGuard, tcp = Xray/sing-box) and the
  `kcp` ARQ profile it implies are mirrored from the relay's own flags, so a client can no longer be told a
  different mode than the server is running.

### Fixed
- **The VK call link never reached the FreeTurn app.** It was written under `link`/`links`, mirroring the CLI's
  flags — keys the app's importer does not read — so the call dropped while the tunnel itself looked healthy.
  It now rides in the field the client actually reads.
- **A relay's obfuscation profile could disagree with the link it handed out.** The profile was fixed at
  `rtpopus` in the link, the flag chip and the CLI command, while the setting that offered rtpopus2/rtpopus3
  was honoured only for one app. A relay running rtpopus3 therefore gave its clients rtpopus, and the result
  is the worst kind: the connection comes up, the tunnel reports healthy, and not one byte passes. The profile
  now comes from the running relay itself.
- **Only one of several identical relays was published.** Two samosvalishe relays fronting one interface are
  two servers a user can choose between — different port, different key — but the subscription deduplicated by
  fork and silently dropped all but the first. Where one fork appears more than once, its port now
  distinguishes the entries.
- **The subscription asked users to paste a VK link it had already sent them.**
- **Switching theme or language on the subscription page threw the reader back to the first card.**
- **The connections picker showed "Backup" but never "Primary"**, so a deployment marked primary looked
  exactly like an unmarked one.
- **The peer editor described a gear that was not there** when a peer's client config could not be rebuilt.
- **Programming ligatures made correct text look wrong.** The mono font drew `https://` as `https: /` and
  similar for `->`, `!=` and `::` — so a valid DoH URL read as corrupt and a key could not be transcribed by
  eye. Ligatures are off wherever exact text is shown or typed, in the panel and the subscription page.
- **URL and template fields no longer invite a phone keyboard to autocapitalise or autocorrect them.**

## [1.8.1-beta] — 2026-08-25

### Added
- **`AGENTS.md` — an operating contract for automation.** The installers ask their questions on `/dev/tty`,
  so an agent that pipes the curl one-liner gets a prompt it cannot answer rather than an error. The new file
  writes down the environment variable behind every question — bare-metal, Docker and NixOS alike — together
  with health checks that need no credentials and the short list of state nothing should ever write by hand.

### Fixed
- **Every operator was signed out whenever the panel restarted.** The panel could not read its own
  session-signing secret and fell back to a throwaway one without saying so, which is indistinguishable from
  healthy. It now separates "no key yet" (first run) from "cannot read or replace it" (an error), reports the
  second with the errno and a paste-able `chown`, and surfaces it in the panel's own service view.
- **State outliving its service user.** An uninstall removes the panel's account but deliberately keeps
  `/var/lib/swg-panel`, so its files were left holding a numeric uid that belongs to nobody — and the next
  service account created on that box inherits it. Installing and uninstalling now leave the directory owned
  correctly, which is what let the panel lose access to its own secret in the first place.
- **On NixOS the panel owns its whole state directory**, not just the three files the module named. A box
  whose state outlived a service user is handed the secret back on the next rebuild, and each file keeps its
  own permissions.
- **Two build notes under `forks/` pointed at design documents that are not published**, and one carried an
  internal reference that meant nothing to a reader.

## [1.8.0-beta] — 2026-08-25

### Added
- **NixOS is now a first-class way to run swgPanel** — the panel, a node, the subscription surface, and a
  master that is both. There is no installer to curl: your `configuration.nix` *is* the installation.
  `services.swg-panel` and `services.swg-node` each offer two delivery methods that are equally supported —
  `delivery = "container"` runs the published images, `delivery = "native"` runs the programs from your Nix
  store — and a panel does not learn how a node was installed, so any panel still drives any node whatever
  the mix. Ships as a flake (and a `default.nix` for channel users) with the module, the package, and a VM
  test that stands a real panel and a real node up and watches them converge.
- **The master role in a single rebuild.** One machine, one `nixos-rebuild`: the panel enrols its own node
  from a token file you provide, and nothing is minted into the world-readable Nix store.
- **The Update button works on a declarative host, as a rebuild.** Off unless you turn it on, honest about
  being off, and when a rebuild fails the panel shows the reason instead of waiting for a version that never
  arrives.
- **The enrolment screen offers NixOS beside bare-metal and Docker** and hands you the config block to paste,
  with the endpoint filled in — it has no default, so the block as it used to read failed the first rebuild.
- **Moving an existing install onto NixOS keeps what your clients trust.** `nix/adopt.sh` reports what a box
  carries, carries the server identities and password stores across, and releases the old units — reusing
  the token the box already holds, because a re-minted one comes up as a second node and strips the first.
- **The panel says what a node runs on.** A platform badge beside the run-model badge, a podman node that
  says podman rather than Docker, and a declarative node whose controls stand down where the host owns them.
- **One peer, any mix of protocols.** A peer used to be all WireGuard, or all WDTT, or all csqtt. It can now
  hold wg, AmneziaWG, WDTT and csqtt deployments at once, and gets exactly the credentials its servers call
  for — a keypair for the tunnels, one access password per turn family. A device that falls back from a
  tunnel to a turn server is one entry in the roster now, not three that have to be kept in step by hand.
- **Name your own WDTT and csqtt servers.** Creating one no longer forces `wdtt0`–`wdtt999` /
  `csqtt0`–`csqtt9999`; any safe name works, as taking over someone else's server always has. That pattern
  was standing in for "the name tells you what it is", and the panel no longer needs it to: what it knows
  about an interface decides how it is treated, so a server you named yourself is no longer filed under
  WireGuard in the filters, the dropdowns and the badges.
- **Client settings belong to the deployment, not the peer.** DNS, MTU, allowed IPs and keepalive moved from
  one block per peer to a gear on each WireGuard row — so two deployments of one peer can route differently,
  and a peer that also has turn servers is no longer shown fields that mean nothing for them.
- **A Group switch on the Peers screen** collapses the grid to one row per peer, its other deployments behind
  the same +N the server and interface filters already produce. The grid lists deployments by default, which
  is right when you are looking at where things run and wrong when you are looking for a device.
- **The subscription page leads with Connections.** The picker moved off a floating pill into the action bar,
  in turn-proxy colours, under a mark that draws one arrow per protocol in that protocol's own colour. Copy
  went with it: Download and Share already cover the file and the text, and every config box on the page
  keeps its own copy button.

### Changed
- **Access & TLS is a read-only view on a declaratively managed host** — it shows the address the module
  gave the panel, and a sample reverse-proxy configuration built from this panel's own values, rather than
  offering changes the next rebuild would undo.
- **The installers refuse to run on a declaratively managed host** instead of laying down a second install
  that host's own tooling cannot see. Uninstall refuses the same way, and refuses to delete state whose
  services it could not actually stop.
- **A node's turn-proxy, WDTT and csqtt records moved in with the rest of its state**, so changing how a node
  runs no longer leaves two copies to drift apart — a change to a proxy's port or wrap key used to be
  silently reverted by the older one, which breaks every client of that proxy.
- **Stored client configs are on by default**, matching every other installation method.
- **A hover bubble no longer competes with the browser's own tooltip.** Anything that opens one sits inside
  something that carries a tooltip, and often carries its own — so both appeared, and the native one covered
  the bubble it duplicated.

### Fixed
- **Podman is recognised as a container runtime.** A node running under podman reported itself as though it
  were running on bare metal, so the panel offered it host-level controls that could not work, and every
  firewall rule the node writes failed for want of one capability Docker grants and podman does not.
- **A plain WireGuard interface stays plain WireGuard.** Config files are collected into one directory
  whenever a node changes how it runs, and the directory used to decide the protocol — so a converted or
  adopted WireGuard interface came back as AmneziaWG: the panel re-badged it, the tools stopped reading it,
  and setting obfuscation on it later would have broken every client. Each config now says what it is.
- **An interface the panel manages is no longer stranded as "missing" while it is running.** The panel now
  states which interfaces it owns, so a node that has lost a config file re-adopts the live interface instead
  of offering a Restore that refuses because the device already exists.
- **Moving a node to a different panel no longer leaves it unable to mesh.** The previous panel's mesh link
  stayed on the box for ever, holding the address the new panel's link needs, and nothing in the interface
  gave you a way to remove it.
- **An interface's outbound NAT rule stops multiplying.** Every restart added another copy and a delete
  removed only one, so an interface could accumulate dozens and deleting it left one behind, silently
  masquerading traffic for a subnet that no longer existed.
- **Taking a server over from another container no longer takes the node offline while it happens**, no
  longer reports "nothing was changed" about a container that is in fact down, and finds containers under
  podman as well as Docker.
- **A container that shares the host's network no longer offers the host's own interfaces for adoption.**
- **A WDTT server whose service file drifted heals itself** instead of restarting every three seconds for
  ever, and one the panel expects to be running is started rather than only watched.
- **Blocking a user from their own editor now offers to unblock them.** The button kept saying Block and
  re-ran the block; you had to close the editor and reopen it before Unblock existed at all.
- **Updating from the command line can report its errors again.** Every warning and failure this script can
  raise had been going to nowhere since its lock landed, so a failed update looked like a silent one.
- **A state directory the panel cannot read is no longer reported as another copy of the panel holding a
  lock** — it names the directory, the owner, and the command that fixes it.
- **A convert to Docker carries the settings your servers actually have.** It was reading them from where
  they used to be kept, so on a recent installation it carried an out-of-date copy, or none at all — and for
  WDTT and csqtt that means the owner password, without which the server comes back up rejecting every
  client it already had. Removing the last such server now clears its record too, instead of leaving one the
  node reinstalls from with a fresh identity.
- **Adoption records which tool an adopted interface needs**, so an interface you adopted survives a later
  convert; before, it came back under the wrong tool and every operation on it failed.
- **A comment in the generated `.env` was running a command on every Docker install**, printing what looked
  like a real failure over the installer's output and losing the words it was trying to explain.
- **The subscription page is offered an address when you turn subscriptions on**, instead of asking you to
  enable something that cannot serve anything yet.
- **A port outside the firewall range a declarative host declares now says so** rather than silently
  refusing connections.
- **Four English nouns are pluralised correctly** in the panel's own messages.
- **A peer can no longer be deployed to a turn server the panel does not manage.** A node can be running a
  WDTT or csqtt server this panel knows nothing about — a machine that changed fleets brings its old panel's
  servers with it — and those were offered as targets. Nothing was ever sent to them, because the password
  set is derived from what the panel manages, yet the deployment reported Ready. Take the server over first.

## [1.7.15-beta] — 2026-08-22

### Added
- **Any connection in two taps on the subscription page** — a device with several servers or proxies used to
  be a dozen swipes away. Tap the device name, or the new **Connections** button, to get an index of every
  device on the subscription; tap a device, tap a connection, and the page is already there. Levels with
  nothing to choose are skipped, and a subscription holding a single config doesn't show the button at all.
  Special thanx to @GoSSy4691 for ideas.
- **An update now tells you when your `docker-compose.yml` is older than the release.** Compose is patched
  key by key rather than replaced, because it carries settings nothing else records — so anything added to
  the shipped file reaches only fresh installs. The update now names the difference instead of leaving you
  to discover it.
- **THIRD-PARTY notices in Russian**, kept in step with the English page by a check that fails if the two
  ever disagree.

### Changed
- **On iPhone, VK TURN Proxy now opens the moment you tap.** Its app used to accept a connection only from
  Settings → Import, so the page showed a screenshot of that screen and held the app back five seconds behind
  a countdown so you had time to read it. The app imports from its main screen as of build 350, so the wait and
  the screenshot are gone — both when the page already knows you have the app, and when you pick "Open" from
  the two buttons it offers the first time.
- **Up and down now feel like left and right on the subscription page.** Moving between devices tracks your
  finger and lands on exactly one device per swipe, the same way moving between a device's servers always
  has. A soft swipe used to do nothing at all.
- **Full-screen hints close on a swipe in either direction**, up or down, following your finger the whole
  way — let go short of the threshold and the card springs back.
- **The connection list shows each app's real logo** and each connection's own colour, so you can pick one
  without reading it.
- **A blocked or expired device reads more clearly** — room around the status word, and the explanation on
  two lines.
- **The published guides were rewritten**: a plain-language subscriptions section, one command per copy
  button, and the Russian pages now name the Settings tabs the way the Russian panel does.

### Fixed
- **A WDTT or csqtt server installed in Docker is no longer read as a different install.** Every fork ships a
  Docker option, and a containerised server's configuration directory is a path inside that container — but the
  node looked for it on the host. On a machine that had ever run one on bare metal both sit at the same default
  path, so the panel offered to adopt the containerised server while showing the OTHER install's users, and
  adopting it would have taken over the wrong identity and password store, breaking every client of both. The
  node now reads each server's configuration the way that server itself sees it. Taking one over reads and stops it the same
  way: it copies the identity and passwords from inside the container, and stops the container rather than only
  the process — a container set to restart simply came back, held the port, and the take-over timed out saying
  the server was still running.
- **A csqtt server can now be taken over whatever it is called.** Adoption reused the naming rule meant for
  instances the panel creates, so a server someone else installed was refused with "invalid iface
  (csqtt0..csqtt9999)" — for a server the panel had just listed as adoptable. Names we choose are still
  `csqtt0`–`csqtt9999`; a server we adopt keeps the name it already has, exactly as WDTT already did.
- **A card for an interface owned by a container no longer prints a path that doesn't exist on the node.** It
  showed both the container and a "Found at" directory, but that directory is inside the container — the
  container name is the thing you can act on, so it is now shown on its own.
- **An unattended uninstall no longer throws away the interface keys and peers it offered to keep.** Every
  keep-by-default question silently resolved to "no" whenever there was no terminal to ask on — so running
  the uninstaller from a script, a pipe, or a non-interactive connection deleted `data/node-confs`, which is
  exactly what that prompt promises to leave behind for a future re-install. The same defect also left a
  container whose interface had been taken over switched off, reporting only "start one by hand".
- **Re-installing after an uninstall that kept your data no longer leaves the Encryption Vault sealed.** The
  uninstaller keeps `/var/lib/swg-panel` by default but removes the login the vault is wrapped under, so the
  re-install minted a new password the vault could not follow — and the one prompt that accepts your
  encryption key never appeared, while Settings went on showing a configured vault. Nothing was ever
  destroyed; the panel now asks you to reconnect it at the next sign-in, with the old password or your
  encryption key, and the uninstaller says so while you still have that password.
- **The subscription page could go down exactly when its certificate arrived.** Serving without a
  certificate yet, `swg-sub` waited for the panel to issue one — but the signal that says "it's ready" had
  no handler installed until after that wait, so it killed the process instead. Subscribers went from a TLS
  error to no server at all, and nothing restarted it.
- **A Docker panel reported the subscription service healthy while every subscriber got a TLS error.** The
  certificate check was switched off on Docker, and once switched on it was still discarded before it could
  be shown. Both halves are fixed.
- **The certificate alert now offers a remedy that can fix it** — Reissue certificate, rather than "Run
  update", which reinstalls a service that is already installed and then reports success.
- **Updating from the command line no longer raises a CRITICAL alert about the AmneziaWG module**, which was
  true only because the update was rebuilding it — and sat next to a button that started a second update on
  top of the first. Only one update can now run at a time.
- **An update no longer leaves its "in progress" marker behind**, which made later runs think one was still
  going.
- **Re-running the installer on a master no longer unenrols the rest of the fleet.** Every other node kept
  syncing, got rejected, and showed as never-enrolled while its peers still pointed at it.
- **Re-installing a Docker node with a new key no longer locks it out permanently** with "invalid node
  token" every five seconds.
- **Taking over an AmneziaVPN container no longer breaks its clients.** The interface was brought up with
  obfuscation settings the existing clients knew nothing about; handshakes still completed, so the server
  looked healthy while traffic silently stopped.
- **Uninstalling gives back a container whose interface was taken over**, on bare metal and on Docker,
  instead of leaving the machine with no server at all.
- **Adopting a running WDTT server no longer leaves the panel offering to adopt it again.**
- **Container discovery stopped asking containers for tools their image doesn't have** — around 1,400
  failed calls a day on a busy box, burying anything real in the logs.
- **Uninstalling and converting now disable the units they delete**, instead of leaving a permanently
  failing service behind.
- **`bootstrap.sh` says why it stopped** instead of exiting silently when there's no terminal, and no longer
  risks answering a destructive prompt on your behalf.
- **A turn proxy is no longer labelled a backup of the tunnel it fronts.** Primary and Backup now compare
  like with like, and a preferred deployment marked in the panel is finally honoured by the subscription
  page.
- **Two more English sentences on a Russian panel** — the irreversible half of the Reassign warning, and the
  interface breakdown on the Overview.

## [1.7.14-beta] — 2026-08-21

### Changed
- **New AmneziaWG interfaces are harder to fingerprint.** A new interface used to carry a single junk-packet
  definition; it now carries all five, two of them timestamped, so the traffic that precedes a handshake varies
  between sessions instead of repeating one fixed shape. This applies to interfaces you create from now on —
  existing interfaces keep exactly the parameters they already have, and nobody needs a new config.
- **Adopting an interface no longer copies a client's address into the server's configuration.** Rebuilding a
  config from a running interface picked up whichever address each peer last spoke from — transient information
  about a person, not configuration — and wrote it into a file that backups and the Docker/bare-metal conversion
  then carry around. It is left out now, except where it genuinely is configuration: a node-to-node link that
  dials out keeps its address.

### Added
- **The AmneziaWG obfuscation a new interface gets is now yours to set.** Panel settings → Interfaces →
  Defaults holds the full parameter grid beside DNS, MTU and keepalive, and it behaves like they do: what you
  fill in is applied to every new AmneziaWG interface, and you can still override it per interface afterwards.
  A cell left blank keeps the built-in behaviour, which the placeholder text spells out — the constants for
  Jc/Jmin/Jmax and I1–I5, and for S1–S4 and H1–H4 a fresh roll **per interface**, so two interfaces never
  carry the same fingerprint and learning one server's headers tells an observer nothing about the rest.
  Fill those in only if you want the whole fleet to share them. WireGuard interfaces ignore all of it.

### Fixed
- **A take-over the node never answered stayed pending for ever** — and on most nodes the timeout that was
  supposed to end it never ran at all. It only ran on nodes that also happened to run a WDTT server, so a plain
  server taking over a container, or one running only csqtt, kept a request open indefinitely: the panel went on
  asking the node to stop a container that was long since back up, and you watched a row that said it was still
  trying. A take-over that gets no answer now gives up after five minutes and says so, naming the container, and
  you can start a fresh one.
- **A peer that had never connected was reported as "Restricted".** That status means the client is reaching the
  server and being stopped, and it sent people looking at DPI, MTU and obfuscation for someone who had simply
  never connected. It was reached whenever the server's config already held an address for the peer, which
  happens after a Docker-to-bare-metal conversion. The panel now requires that something actually arrived from
  the peer, so a genuinely blocked client still reads as blocked and one that never connected reads as ready.
- **An interface stuck on "Creating" now tells you when it is a dead end.** If the node holds a record for the
  name but no such interface exists on it any more, it stayed silent while the panel asked again every five
  seconds, so the card said "Creating" indefinitely with no reason given. The node now says what is wrong.
  Re-creating the interface is left to you deliberately: it would mint a new server key and break every existing
  client config, where Restore reuses the original key.
- **A server's own outbound tunnel was offered for adoption.** WDTT-Plus can send its users out through
  Cloudflare WARP, an imported WireGuard profile or another VPS; choosing one of those exits in its bot creates
  a second interface (`wg-wdtt-exit`) that is your box dialling **out**, not a server anyone connects to. The
  panel listed it as an orphan and offered to take it over — which would have handed it your server's egress
  and presented its single upstream as though it were one of your users. Interfaces of that shape — a host
  address, plus a peer with an endpoint that takes the default route — are no longer discovered at all. A
  hand-rolled WARP or wgcf tunnel looks the same and is skipped for the same reason.
- **A WDTT server's card counted live connections where the page it opens counted accounts.** The card showed
  the peers currently programmed onto the kernel device, so a server with five users could read "1" and then
  list five when opened. Both numbers were honest — WDTT puts a peer on the device when someone connects and
  removes it when their password expires — but the card now counts accounts, which is what you are deciding
  about when you adopt it.
- **A create the node refused sat on "creating" for ever, next to its own error icon.** The card only cleared
  when the node reported the interface — which a failed one never does. It now reads **failed** the moment the
  node reports why, and the line beneath says to open the error rather than claiming work is still happening.
- **The panel stopped telling you to run a command that cannot work.** When AmneziaWG tools were missing it
  always named the Amnezia PPA, which is Ubuntu-only — and even on Ubuntu `add-apt-repository` ends in an
  unreadable Python traceback whenever Launchpad is unreachable. Since the installer now builds from source on
  any distribution, it simply says to re-run it.
- **Messages from your nodes are translated.** Sixteen of them — including every "cannot create this
  interface" reason — arrived as English inside an otherwise translated page.
- **A take-over that could not succeed no longer stops the server first.** The tools needed to stand the
  interface up were only checked once the container was already down, so a node without them took a working
  VPN offline for the stop-fail-restart cycle just to discover a precondition. It is checked before anything
  is touched now, and says which protocol and which two binaries are needed.
- **Updating now installs AmneziaWG on a node that never got it.** The update already healed a kernel module
  that failed to build, but it skipped any node where the tools were missing entirely — "this node doesn't use
  AmneziaWG, nothing to heal" — which is exactly the node that needed it. That is how an install could report
  success and leave a server permanently unable to create or take over an AmneziaWG interface. The update now
  brings such a node up to what a fresh install would have given it: the package route where it works, a source
  build where it doesn't, and the userspace datapath where no kernel module can load. It tells you which one you
  ended up on, and stays a silent no-op on a node that is already fine.
- **AmneziaWG now installs on Debian — and on anything else, not just Ubuntu.** The installer only ever knew
  one way to get it: the Amnezia PPA, which is Ubuntu-only. Everywhere else it warned and carried on, so the
  install "succeeded" onto a node that could not run AmneziaWG at all — and nothing said so until you tried
  to create or take over an interface. It now builds the tools and the kernel module from source when the
  package route is unavailable, so a Debian node gets the same fast kernel datapath an Ubuntu one does. If
  the module genuinely cannot load — no headers for the running kernel, or a container-based VPS that cannot
  load modules at all — it falls back to the userspace datapath instead of leaving you with nothing, and says
  which one you ended up on and how to get the faster one.
- **A container's interface could be labelled WG when it was AmneziaWG** — and taking it over then failed
  asking for tools you had no reason to think you needed. The card named the protocol by whichever tool
  answered inside the container, but on a host whose AmneziaWG module backs everything, `wg` lists AWG
  interfaces too, and Amnezia names its AmneziaWG interface `wg0`. The card now reads the interface's own
  config, which is what the take-over has always used.
- **That failure then told you to run a command that cannot work on your system.** The install hint always
  named the Amnezia PPA, which is Ubuntu-only — on anything else it is the very command that already failed
  during install. It now says what applies to the system it is running on, and distinguishes "not installed"
  from "installed, but `awg-quick` is missing", which looks identical from the panel and is not.
- **…and the message was cut off mid-command**, at 120 characters, so the install line could not even be
  copied. Node messages now travel whole.
- **Taking over a second container that shares a subnet is refused, before anything is stopped.** Two
  AmneziaVPN containers routinely use the same tunnel subnet: each has its own network namespace, so they
  never meet. Taking both over moves them into one namespace where that stops being true, and the second
  one's users break. Their names differ, so nothing caught it. The panel now explains the overlap and leaves
  both servers running.
- **A mesh link's graph used only a quarter of its width on Live and Hour.** The per-pair history is folded at
  most once a minute, but those two ranges read a ring whose buckets are 15 seconds wide — so three out of
  four slots were always empty and the chart, which deliberately fills from the right while a ring is still
  filling, sat pinned at a quarter width no matter how long the link had been up. These graphs now size their
  axis to the resolution the data actually has. A range that is genuinely still filling — a month view on a
  ring only a few days old — still fills from the right, because that one is true.
- **A line in the client-app sheet read "[object Object]".** The footer that tells you which app a platform's
  users will be offered has rendered the app name and author as `[object Object], ,by ,[object Object]` since
  1.7.11: the name is styled markup, and it was being pushed through plain text substitution. It reads properly
  again — "iOS users will be offered VK TURN Proxy by anton48".
- **"Device" and "Client" stopped sharing a row** as soon as their labels grew — a longer app name or the Russian
  wording was enough to push the two pickers onto separate lines. The row no longer wraps at any width.

## [1.7.13-beta] — 2026-08-20

### Added
- **Take over an AmneziaVPN server that runs in its own Docker container.** The panel could not see one at all:
  it lives in a separate network namespace, with its config on a filesystem the node has no access to, so you
  opened a node's page and saw an empty grid on a machine that was plainly running a VPN. Such servers now
  appear there — with their subnet, listen port and peers, carrying the names you gave them in Amnezia itself.
  **Take over** stops that container and stands the same server up natively: same key, same port, same
  obfuscation, so the configs already on your users' devices keep working and nobody has to reinstall anything.
  Its peers are imported with their names. The container is only stopped, never deleted — start it again to go
  back. And it refuses, changing nothing, if the running interface does not match its own config or if the name
  is already taken on that node, saying which and what to do about it; if anything fails after the container is
  stopped, the node starts it again by itself.

### Security
- **Unassigning a peer did not revoke csqtt access.** Deleting a user unassigns every peer they hold precisely
  so their saved configs stop working. That never applied to csqtt: it authenticates on a password alone, and
  the password was left unchanged — the link kept working indefinitely while the panel showed the peer as
  safely parked. The same applied to the explicit Unassign action. The password is now rotated with the
  unassignment. If you unassigned or deleted anyone on an earlier version, update and unassign them again.

### Fixed
- **The subscription page returned nothing at all on 1.7.11–1.7.12.** The connection was accepted and no reply
  ever came, so Cloudflare answered 520. What made it hard to spot is that the panel itself, its API and its
  health check all answered normally throughout — nothing on the panel side looked wrong. Fixed, and the step
  that caused it can no longer take the whole page down with it.
- **The rotate-link button stuck for ever on a keyless peer** (csqtt, WDTT) and rotated nothing while it sat
  there. It works now and reports what happened.
- **VK links are authorised against the hash the link actually carries**, rather than the first one on record,
  and the panel says plainly when the fallback link is the one in use.
- **The client roster's "couldn't check" notice names the real cause** — a GitHub rate limit is reported once
  for the whole check, together with how to raise it, and a client that is deliberately not tracked is now
  described as exactly that.

### Changed
- **Less needless work on your servers.** Panels no longer each walk GitHub for client build information — it
  is published once, so a rate limit no longer hits everyone at the same time. A node's scan of foreign
  containers got considerably cheaper. And the helper timer on Docker hosts stopped starting a unit every
  second: it now waits for the queue to change instead, which is visible both in the journal and in load.

## [1.7.12-beta] — 2026-08-19

### Added
- **Name the server a VK TURN Proxy link creates on the phone.** Recent builds of the app keep a list of named
  servers rather than one configuration, so importing two of our links left a subscriber with "Server1" and
  "Server2" and nothing to tell them apart. There is now a **Server name** setting for that client: fill it in
  and the imported connection appears under that name, and the servers already on the device are kept. Leave it
  blank — as it is by default — and nothing changes: the app names it itself, as before.

### Fixed
- **A WireGuard interface went missing after updating a Docker node.** Only one directory inside a node
  container survives a container being recreated, and a plain-WireGuard interface's config was not written
  there. Updating the node destroyed the file while the interface itself kept running, so the node no longer
  recognised an interface that was right in front of it: the panel showed it as missing, and every five
  seconds after that the node was told to create an interface that already existed and could not be created
  again. Three things now stop this. New interfaces are written where they survive. An update carries across
  any config still in the old place, so nothing is lost in the first place. And a node that finds itself
  running an interface the panel owns but it has no config for adopts it back — keeping its key, port and
  peers, so the peers on it never notice. That last one also repairs nodes this already happened to.
- **csqtt on a Docker node needed a file edited over SSH before it would start.** Its dataplane uses a set of
  syscalls Docker's default security profile blocks, so it died the instant it started, with a message about
  io_uring that named nothing an operator could act on. The panel has explained the fix for a while, but
  applying it meant editing `.env` on the box by hand. Now it is applied for you — when converting a node
  that already ran csqtt, when updating one, and when you add your first csqtt server to a node that is
  already running. If you have set that value yourself, whatever it is, it is left alone.
- **The client roster said "couldn't check" about a client it never checks.** Amurcanov's WDTT is
  deliberately not watched — upstream stopped in August — but the roster had no way to say so and reported a
  failed check instead. It now says "not watched", and both states explain which of the two happened.
- **"Couldn't check" also meant GitHub was rate-limiting the panel.** The roster reads nineteen upstream
  files against an hourly budget, and being refused for budget looked identical to a file that could not be
  fetched — so there was no way to tell "wait a few minutes" from "this source is wrong". Rate-limiting is
  now recognised and reported once for the whole check, with the option of setting a GitHub token to raise
  the budget.

## [1.7.11-beta] — 2026-08-19

### Fixed
- **PWDTT could not import the links the panel handed out.** ildarmaga's build stopped reading the older link
  format in June and now takes a different one; the panel kept sending the old, so importing failed with
  "the wdtt:// link is damaged — no ip/port/password inside" for a link every other WDTT app accepts. It sends
  the format that build reads now. luminescq's PWDTT, a separate build of the same app, still takes the old one
  and is unaffected — they are offered separately in the app picker for exactly this reason.
- **A client setting that no client could receive.** "Workers per hash" and "Custom DNS" were offered for csqtt
  and every WDTT server, saved, and then delivered to nobody: those apps take their settings on the device, and
  no link format for them can carry either value. csqtt's app confirms it — the link it reads has room for the
  server, the password and the VK hashes, and ignores anything else. The two boxes are gone, except the one that
  IS delivered: qWDTT reads a worker count from its link, and now receives the one you set.
- **A fork with servers running on it read "not yet used".** The node reported which csqtt servers were running
  but not which fork they were, so the fork list on the Settings page could not match them up and showed csqtt as
  never deployed on a node running two of them.
- **A control panel could be found in a search engine.** Nothing told crawlers to leave it alone, so installs
  were being indexed — a list of panels for anyone who goes looking. Both the panel and the subscription page now
  ask to be left out. Sharing a link still shows a proper title and summary, in the panel's language and, for a
  subscription, in the default language you chose for subscriptions.
- **csqtt configs are handed over as a link, not a QR.** The csqtt app cannot scan one yet, so a QR was a dead
  end. It will go back to a QR when the app gains a scanner.
- **The app picker described every app as needing a pasted link**, including the ones that open the config on a
  tap and the ones that scan a QR. It now says which of the three that app actually does.

### Changed
- **A deployment's badges now fade together when the peer is offline.** The interface tag dimmed and the
  turn-proxy tag beside it stayed lit, which read as two different states for one deployment. The fade is
  also lighter than it was, and a source you have switched off the subscription page keeps its own look
  rather than being dimmed twice over.
- **A config on a peer card is now the same copyable box used everywhere else** — click it to copy, with the copy
  button in its corner. Cards, the alternatives sheet and the config panels all behave the same way.
- **The Russian panel translates the parts of the app pickers that were still English** — every server and client
  setting, their explanations, and the instruction line under each client. Fork names, protocol names and
  blocklist providers stay as they are, which is what they are called everywhere.

## [1.7.10-beta] — 2026-08-18

### Fixed
- **csqtt could not start on any Docker node installed before this week, and the fix the panel offered did not
  exist.** csqtt's data path uses io_uring, which Docker blocks under its default security profile, so the server
  died the instant it started and the node kept retrying it every few seconds. The panel diagnosed that correctly
  and told you to set `SWG_NODE_SECCOMP=unconfined` — but that setting reads a line in the Docker configuration
  file, an update never rewrites that file, and the line only exists in installations created after it was added.
  So the instruction was right and impossible to follow. Updating now adds the setting to an existing installation.
  It stays **off** by default, which is Docker's own default and today's behaviour: turning it off is your
  decision and is only needed on a node that runs csqtt.
- **The container log limit from 1.7.9 reached only brand-new installations.** It lived in the same Docker
  configuration file, so an update never delivered it — leaving it inapplicable to exactly the installations that
  had been running long enough to fill a disk. It is now added on update, and applies to each container as it is
  recreated.

## [1.7.9-beta] — 2026-08-18

### Fixed
- **A csqtt server the panel didn't create was invisible on Docker nodes.** Adopting one has been possible since
  1.7.8, but only on bare metal: on Docker the node looks for such servers by name, and it did not know the name
  csqtt's own installer gives the program. So the node page showed nothing while a hand-installed server ran on
  that machine — in the case that brought this to light, one that had pinned every CPU for hours and was filling
  the disk. It is now found there too, and offered for adoption like any other.
- **A server the panel didn't create could have its tunnel deleted underneath it.** Before starting a csqtt server
  the node clears a tunnel device left behind by a previous one, and skips that when a server it does not manage
  is holding the name. On a Docker node that check relied on the search above, so it never triggered — and the
  device was deleted out from under a running third-party server, which then spun on its own errors without
  carrying traffic. Two things now prevent it: a search that does not complete is no longer read as "nothing is
  there", so nothing destructive follows an answer the node never got; and the panel no longer offers or accepts
  an interface name such a server already holds, pointing you at adopting it instead.
- **Adopting one could take it over and serve nobody.** The node read the server's password store from a path that,
  inside a Docker node, is its own rather than the machine's — so every user would have been reported as none, and
  the take-over would have stopped a working server and replaced it with an empty one. It now reads the real store.
  Where it genuinely cannot reach it, the panel says so and asks you to confirm losing those users, rather than
  promising they are kept.
- **Adopting one that runs as its own container never completed.** Stopping it signalled the program, which Docker
  simply started again a moment later, so the panel could never take the port. The container is now stopped as a
  container.
- **A runaway server could fill the disk with its own log.** Docker keeps a container's output forever unless told
  otherwise, and nothing told it to: one server logging an error on every pass wrote 9.6G of a single repeated
  line. Every container the panel runs now keeps at most 30MB, and the logs of servers running inside a node are
  rotated the same way. Applies as each container is recreated, which updating does.

## [1.7.8-beta] — 2026-08-18

### Added
- **Every third-party licence in one place.** [THIRD-PARTY.md](THIRD-PARTY.md) now lists everything swgPanel
  builds, bundles or distributes — each server fork with its upstream, licence, pinned commit and the patch we
  apply, plus what the Docker images and the browser app carry. One item affects what you may do: **csqtt is
  noncommercial-only**, and running one commercially needs a separate licence from its author. Everything else
  the panel supports is free of that restriction.
- **csqtt servers.** csqtt is amurcanov's rewrite of WDTT and its successor: a raw-IP tunnel with no
  WireGuard inside it, which makes it markedly faster over the same VK relay. It is now a first-class kind
  in the panel, not a special case — you create one like any other interface, it carries its own routing,
  filtering and egress, its users appear in Peers with everyone else, and each one gets a one-tap
  `csqtt://` link on their subscription page. A csqtt user's whole credential is a password the panel
  issues, so there is no key to hand out and nothing for them to import.
- **Adopting a csqtt server the panel didn't create.** If csqtt is already running on a node — installed by
  hand, or left behind when a panel's records were lost — the node now finds it and offers it on the node
  page. Adopting keeps every user: the panel takes the server over on its own address and port, keeps
  serving the passwords it already had so nobody is disconnected, and imports each user as a peer you can
  see and manage. Without this the only way back was to delete the server, which would have destroyed
  every user on it.
- **csqtt runs on Docker nodes, not only bare metal.** A container has no systemd, so each server runs as a
  supervised process inside the node and is started again if it ever dies. One thing you set yourself: csqtt's
  dataplane is io_uring, which Docker's default syscall profile blocks outright, so a Docker node that will run
  csqtt needs `SWG_NODE_SECCOMP=unconfined` in its `.env`. Miss it and the panel names that as the reason rather
  than leaving you with a server that silently won't start.
- **Moving or removing a node keeps its csqtt servers straight.** Converting between bare metal and Docker carries
  each server's password store across and takes the old one down before the new one comes up, instead of leaving
  both to fight over the same port and interface. Uninstalling lists every csqtt server, asks per server before
  deleting its password store — the one step that cannot be undone — and on Docker says up front which servers are
  about to leave with the node.
- **qWDTT servers** (SpaceNeuroX's fork) can be created and adopted like the other WDTT forks, including
  its **RAW-IP mode** — a second listener that carries traffic without WireGuard for roughly six times the
  throughput, at the cost of forward secrecy. It is off by default, one switch to turn on, and the panel
  says plainly what you give up.
- **Choose what each peer publishes.** The protocol tag on a deployment is now a switch: click it and that
  kind of config stops appearing on the holder's subscription page. Turn off the direct WireGuard config
  and leave the turn-proxies, or the reverse. The deployment keeps running either way — this is about what
  the holder is offered — and a peer can never be left publishing nothing.

### Changed
- **A node can fetch a server binary itself when the panel can't.** WDTT and csqtt binaries came only through the
  panel's mirror, so anything that stopped the panel reaching GitHub stopped every node installing or updating one
  of those servers. Nodes now fall back to the release directly, and to any mirror you have configured — and say
  in their log when they had to, because a mirror that has quietly stopped working should not look like health.
- **Server fork binaries are current again.** The WDTT forks ship at their latest upstream releases
  (ildarmaga 1.5.40, WDTT-Plus 14, XXcipherX 2.0.0.68), and qWDTT and csqtt are now published like the
  rest — before this, a fresh install had no way to get either of them.
- **RAW-IP is a switch, not a port.** The app it talks to resolves that port from a single app-wide setting
  and ignores whatever a link says, so a port you chose could only ever reach users who had edited their
  app by hand. The panel now fixes it, keeps it free on every node, and allows one RAW server per address —
  turning it on elsewhere on the same address moves it, and says so first.

### Fixed
- **Reusing the name of a deleted csqtt server broke it permanently.** The panel remembered every deletion for the
  life of the node and never forgot one, so creating a new server with the same interface name — `csqtt1` is the
  name the first one gets — left the node being told to delete it and to run it in the same breath, every few
  seconds. It was stopped, wiped and rebuilt on a loop with a new owner password each time, so no connection ever
  lasted: the server showed no online peers, and clients connected to something that was already gone. Deletions
  are now forgotten once carried out, and a server you have asked for is never also queued for deletion.
- **csqtt servers restarted every few seconds on bare metal.** The service definition tried to permit the io_uring
  system calls csqtt's data path depends on, but named a permission group that does not exist — so it was quietly
  ignored and those calls were refused. The server could not carry traffic, the node kept restarting it, and every
  connected client dropped with it. Docker installs were never affected. Updating repairs the service definition of
  any csqtt server you already have, restarting it once.
- **A server's own address now wins over the node's.** On a node with several public IPs, a WDTT or csqtt server
  binds the one you picked for it — but both the panel and the subscription page published the node's address with
  that server's port, a pair nothing listens on. The address the server actually binds now takes precedence, and
  the node's endpoint applies only where a server is bound to every address. This is the rule interfaces already
  followed, where a per-interface endpoint beats the node's.
- **Two delete dialogs could not open at all.** Deleting a turn-proxy, or deleting an interface, failed before the
  confirmation window appeared: the "type the name to confirm" label the delete dialogs share had been left private
  to one screen when the interface was split into modules, so the code was present but unreachable from the other
  two. Deleting a peer or a user was never affected, and nothing was ever removed by accident — the window simply
  never opened.
- **A csqtt server could never install.** The panel resolved a node's request for the csqtt binary to amurcanov's
  own repository — asking for a file only we build, at a tag he spells differently — so it was a 404 every time,
  on every install, from the day csqtt shipped. A node has no other source for that binary, so the server simply
  never appeared: no files, no service, and an error saying the build had not been published yet. It had.
- **The one-click update on a Docker master updated only the node.** The panel and subscription containers were
  left on their old images while the update reported success, so the panel never changed version and its own
  Update button sat on "updating…" indefinitely. The updater was reading a marker written at install time, which
  says `node` on a box converted from bare metal; it now goes by what is actually running.
- **A stopped WDTT or csqtt server still read "starting".** Stopping one from the panel worked, but its card kept
  the same tag it wears before a server has ever come up — so an intentional stop looked identical to one that
  never started, on both the interface and the turn-proxy card. It now reads "stopped", like a stopped interface.
- **Traffic charts that sat at zero.** Fleet throughput, turn-proxy throughput and Online peers had been
  flat for days on a panel whose history files were left owned by another user — every write failed
  silently and nothing said why. A file the panel cannot write is now replaced and logged.
- **csqtt and qWDTT traffic was missing from the graphs**, and their peers showed no rate or total at all:
  a keyless server has no WireGuard peer to read counters from, so the numbers were there but nothing
  looked for them.
- **A csqtt server's card did nothing when clicked.** Its settings sheet referenced a control that only
  exists for WDTT, so the whole dialog failed to open.
- **Adopting a server could pick the wrong fork.** qWDTT stores its files exactly like amurcanov's, so the
  panel guessed wrong and would have managed it with another fork's binary, hiding its RAW mode. It is now
  identified by a flag only that fork has.
- **A stopped server offered up no ports or fork on adoption.** The scan that reads them gave up at the
  first unreadable file in the system's service directory — and on a stock Debian that file sorts second,
  so it almost always gave up, and the operator was asked for values the server's own service file spells
  out.

## [1.7.1-beta] — 2026-08-10

### Added
- **The panel speaks Russian.** Every screen, every message, every confirmation — about 2,400 strings,
  including the panel's own error messages and the activity log, which stays readable for records written
  months ago because verbs are stored in English and translated on display. Switch with the **EN / РУ**
  button in the app bar; the choice is remembered per browser, and the release notes shown in the panel
  follow it too. Dates and numbers follow the panel's language rather than the machine's.
- **Cyrillic in the panel's own typefaces.** The bundled faces carried only Latin, so Russian text fell back
  to whatever the operating system had — a different look on every machine. Both families now ship Cyrillic
  cuts, matched to the Latin x-height so a translated screen keeps its rhythm.

### Changed
- **Settings: "System mesh" and "Nodes egress" are now one section, "Mesh & egress".** They were two
  per-node forms with identical chrome, and egress was two fields; they also interact, since traffic that
  exits through another node travels the mesh to get there. Existing links to the mesh settings still work.
- **The interface is delivered as ES modules** instead of one large file. It loads in a single wave rather
  than three, and the panel can now tell you *which* file is missing if an update is interrupted.

### Fixed
- **A panel that could not come back after a restart.** If the TLS key was left owned by root alone, the
  panel could not read it and the service died on the next start — a reboot, or the restart at the end of an
  update, which made a years-old permission problem look like the update had broken the install. It stayed
  invisible until then, because a running panel holds the certificate it already loaded. Updating now
  repairs the ownership before the restart that would have exposed it.
- **Every update on a Docker install failed.** The step that refreshes the host's addresses built a `sed`
  command whose separator also appears in the value, so the update aborted part-way — after reporting the
  new version, before any of the repair steps ran. It had failed this way since the first Docker release;
  bare-metal was never affected.
- **A failed install could report success.** When the chosen port was already in use, the unattended
  installer printed "Host install complete" and a panel URL over a service that never started. It now
  checks that the panel actually answers, and if it doesn't, says which port is taken and by what.
- **A broken or partial deploy showed a blank page.** If one of the interface's files went missing or
  arrived damaged, nothing rendered and the only trace was a line in the browser console. The panel now
  names the files that failed to load and offers a reload; installs verify the interface after copying it,
  and a Docker image build fails outright rather than shipping an incomplete one. An unsupported browser
  gets its own message instead of the same blank page — the interface needs Safari 16.4+, Firefox 108+ or
  Chrome/Edge 89+.
- **Status colours were missing.** Since `1.6.0-beta` most peer and user statuses were drawn in plain grey,
  so a lost peer read like a ready one. Green, blue, amber and red are back across the roster.
- **Deleting a user or peer left its editor open** behind the confirmation, showing something that no longer
  existed.
- **The subscription page's images never reached the server.** The import-hint screenshot and the
  AmneziaVPN / AmneziaWG / WireGuard logos were tracked and served, but no installer copied them — so the
  iOS import instructions rendered with a blank space where the screenshot should be, and the client logos
  were missing, on every install since they were added. One shared list now drives every copy site, so an
  asset added to the subscription page can't drift out of the installers again.
- **The subscription page's app-open countdown could run under the close button** on a narrow phone. The
  card reserved less room than the fixed × actually occupies; a longer translation pushed it into the
  overlap reliably, where the English text mostly escaped it.
- **A WDTT interface page showed no turn section at all.** A WDTT server is a turn-family server that owns
  its own transport, so nothing "forwards to" it and the section hid itself. Its card now appears there,
  without the add-proxy button, since nothing can be pointed at that interface.
- **Long names no longer break a row.** A peer title that didn't fit is cut with an ellipsis instead of
  pushing its warning icon onto a line of its own, and the widest editor's buttons fit on one row.
- Subscription pages no longer log an error for a peer that simply has no stored config yet.
- **A panel that fails while drawing a screen says so too.** The message above covers files that never
  arrived; a panel whose files are all present but which throws while drawing a screen used to leave
  "connecting…" on screen forever with nothing else. It now says which case it is: the files that didn't
  load, by name — or that all of them loaded and the interface failed while drawing, with where to find
  the error.

## [1.6.4-beta] — 2026-08-08

### Security
- **A queued host request could run commands as root (Docker installs only).** Two places in the Docker host
  helper built a shell command out of values taken from the panel's own request queue, so a crafted port
  could have run arbitrary commands on the host. Neither place needed a shell — both now pass every value as
  an argument, and a port is checked where it is used rather than once per action. The queue itself is also
  verified for the first time: a request is acted on only if it is an ordinary file belonging to the panel,
  which is the rule the bare-metal helper has always applied. Reported by
  [@anupamme](https://github.com/anupamme) (OrbisAI Security).

### Added
- **"Don't offer" a server on a given operating system.** Each server already lets you choose which app its
  users are handed per platform; now you can also choose to offer **nothing**. The server then simply doesn't
  appear on those users' subscription pages — no card, no download link — instead of offering an app that
  can't connect to it. Useful when a server has no sensible client on a platform: iOS users of a
  Windows-only server now see nothing for it, rather than something that fails.

## [1.6.3-beta] — 2026-08-06

### Fixed
- **A node with a pinned dial source reported an error every few seconds.** Mesh links that pin which
  outbound address they dial from made the node log a `dial-src` fault on every sync and show as erroring
  in the panel — while the routing itself was applied correctly the whole time. The same fault stopped the
  node recording what it had pinned, so **clearing** a dial source afterwards left its route in place until
  the machine was rebooted.
- **The colour previews in settings were see-through.** Hovering a colour swatch shows how that colour reads
  against each theme's real background; the preview had lost its backdrop, so the page behind it showed
  through and the colour was impossible to judge.
- **A node could report "SNI parser down — host routing degraded" while working correctly.** Picking an
  SNI routing mode before any interface has a routing category assigned leaves nothing to classify, so the
  classifier is deliberately never started — and the health badge read that deliberate absence as a failure.
  It now tells *idle by design* apart from *down*, which the kernel-SNI engine already did.

### Changed
- **Settings → Authentication is a single panel again.** The password form and two-factor sat in two separate
  boxes; they are now two sections of one card, like every other settings screen.

## [1.6.1-beta] — 2026-08-01

### Fixed
- **Adopting a WDTT server this machine had run before deleted all of its users.** If the box had hosted that
  server in an earlier life — after a re-install, or with a panel restored from an older backup — the take-over
  quietly did nothing and the server was then emptied: every user removed, and the owner password replaced.
  Adoption now runs whenever the panel doesn't already manage the server, whatever the machine has left over.
- **A server's users are never deleted just because the panel hasn't heard of them yet.** Until the panel has
  actually held a password for a server, its existing users are handed up and imported instead of removed —
  which also covers creating a server on top of an older install's directory, and a node that lost its records
  while the server's own store survived. Removing a user now requires you to remove it.
- **Adopting a server no longer resets its clients' addresses.** Each device kept the address it had.
- **The panel could report its TLS type as self-signed while serving a real certificate.** On a fresh install's
  first start it guessed before it had anything to go on, then never corrected itself — so Settings → Access
  read "self-signed" over a working Let's Encrypt certificate for the life of the box. It now reads the
  certificate, and repairs the stored value when a real certificate contradicts it.
- **WDTT configs that import by link were unreadable**, printed one character per line beside the "no VK call
  link" notice. **WDTT-Plus** was also offered a QR code its app can't scan — it takes a link, like the others.
- **The VK call link field was missing for users who only have a WDTT server.** Their config needs the link,
  but the field only appeared for users behind a turn-proxy.

## [1.6.0-beta] — 2026-08-01

The **WDTT** release: a third kind of server you can run from the panel, and the ability to **adopt
servers you already have** instead of rebuilding them.

### Added
- **WDTT servers — a self-contained, disguised VPN server, run from the panel.** WDTT carries a
  WireGuard tunnel inside a stream shaped like a VK video call, so to a network watching the wire it
  doesn't look like a VPN at all. Unlike a turn-proxy (which fronts an interface you already have), a
  WDTT server *is* the interface — it owns its own tunnel — so you create it exactly like a WireGuard
  or AmneziaWG interface, on its own name, subnet and ports, several per server if you like.
- **Four WDTT server forks to choose from** — **amurcanov** (the original), **ildarmaga**,
  **Ivan4537** and **XXcipherX** — each with its own client apps. Pick the fork when you
  create the server; all four are offered by default.
- **WDTT users work like everyone else.** A WDTT user is an ordinary peer in the panel with a
  password instead of a key: add, block, expire, rotate and delete them the same way, on the same
  screens, and the server picks the change up **without dropping anyone's tunnel**.
- **WDTT on subscription pages and in the QR modal.** Each user's page shows their WDTT server
  alongside their WireGuard / AmneziaWG configs, with a one-tap **import link** for the client apps
  that support it, a QR for the ones that scan, and a **download row** for getting the app itself —
  picked per operating system from the client you set as the default for that fork.
- **Routing, content filters and egress apply to WDTT too** — the same per-interface controls as
  wg/awg, and its traffic is counted everywhere: the flow map (as its own relay), per-node totals,
  the protocol and turn-proxy breakdowns, and the interface tags on the nodes list.
- **WDTT builds are versioned, and roll back.** The panel tracks which build each server runs, ships
  new ones as they're published, and lets you pin an older build per server if a new one misbehaves.
- **Adopt the interfaces a server already has.** The node reports every WireGuard / AmneziaWG
  interface and WDTT install it finds that the panel didn't create, and each one shows up on the node
  page as a card you can **Adopt** or **Ignore**. Adopting takes it over **as it is** — same keys,
  same port, same subnet, and its existing peers come across — so nobody re-imports anything and
  nothing goes down. This is how you move an existing hand-rolled server onto the panel.
- **Stopped installs are found too.** A WDTT install that isn't running still shows up (with what it
  knows about itself — fork, ports, subnet, and its users), so you can adopt a server that's been
  switched off, and **Adopt existing** takes a path directly for an install that was moved or renamed.
- **Adopted WDTT users are imported.** Their passwords come across into the roster as peers, so the
  links people already have **keep working** — and the server keeps serving throughout the take-over.
- **Ignored interfaces are remembered**, listed under Settings, and can be un-ignored later; one that
  later becomes managed drops off the list on its own.
- **Rotate every key a user has, in one action.** New in the user editor: re-key all their WireGuard
  peers *and* re-issue their WDTT passwords at once, with each config re-rendering as it flips over.
- **The subscription page tells you when its certificate is wrong** — missing, expired, or issued for
  a different address — as a proper alert, re-issues it when you save the address (even if nothing
  changed), and re-checks it as part of the ongoing self-heal. Only for direct HTTPS: behind a reverse
  proxy the certificate stays the administrator's business.
- **A native arm64 Docker node image.** Both images are now built natively for amd64 *and* arm64, so
  ARM boxes (Ampere, Graviton, Pi-class hardware) run the node image without emulation.

### Changed
- **The installers no longer ask about VPN configuration.** They install the software, stand the
  service up, and stop there — interfaces, turn-proxies and WDTT servers are created in the panel,
  where you can see what you're doing. Anything the box already had is offered for adoption instead
  of being asked about at a prompt. WireGuard and AmneziaWG are always installed, so a fresh panel is
  ready to create an interface the moment you log in.
- **Client apps are chosen per operating system.** Turn-proxy and WDTT settings now show a per-OS
  matrix of the apps that work with each fork — named by their author, coloured, and marked by how
  well they fit — and the default you pick there is what users get offered on their subscription page.
- **Uninstall says exactly what it will remove**, including Docker turn-proxies and WDTT servers on a
  node, and labels interfaces plainly as "AmneziaWG/WireGuard interfaces".
- **One panel password, plus a recovery key.** Resetting the login no longer destroys the encryption
  vault; the recovery key is what restores access to escrowed keys.

### Fixed
- **Converting between bare-metal and Docker no longer loses things.** A convert used to leave behind
  the WireGuard configs that only existed inside the container, the node's pulled routing lists
  (which showed up afterwards as "SNI scanner down"), the subscription service's port and bind (every
  subscription link silently pointed at a dead port), the reverse proxy (left un-reloadable), and — on
  docker→bare — the panel's own roster. Each of those is carried across now, and the conversion never
  tears the old side down before proving the new one starts.
- **Adoption on Docker nodes.** An interface whose config file lives only inside the container is
  rebuilt from the live device (keys, peers, port, MTU) so it can be adopted at all; a foreign WDTT
  server is now identified by its own process — including which fork it is, and its real subnet read
  off the live interface — instead of being guessed at and mislabelled.
- **A Docker node restart no longer un-manages plain-WireGuard interfaces.**
- **Deleting a WDTT server removes its users** from the roster, so a server created afterwards on the
  same name can't inherit the previous one's peers.
- **An uninstall on a box with a WDTT server used to die mid-run**, leaving the install half-removed.
- **The panel could come up with no login at all** on Docker when the subscription service's auth
  mount pre-created an empty file.
- **A WDTT link with an empty password**, a WDTT subnet change that left clients online but without
  internet, and WDTT servers that vanished from the panel while being created, deleted or adopted —
  an operation in flight now shows as a card with its state, not as an empty space.
- **Certificates on Docker** are no longer issued for a domain the panel isn't advertising, and the
  subscription page can now get a Let's Encrypt certificate there at all.
- **Typing in turn-proxy settings is no longer wiped** by the background poll mid-edit.

## [1.5.1-beta] — 2026-07-26

The big one: **content filtering** and a live **Protection** dashboard on the Overview.

### Added
- **Content filtering (blocking).** Block **ads, trackers, malware, adult content, gambling** and more —
  per interface, from curated category lists. Filtering runs on the **entry node** (where the client's tunnel
  lands); domain filters enforce in **Force-DNS** and **Hybrid-SNI** modes, and IP / threat-IP lists enforce in
  **every** mode. Every enabled feed merges into **one set per node** for an O(1) match, and the panel builds
  those lists with a **streaming resolver** so even multi-million-domain lists won't run a small box out of
  memory. Each category ships a small, Force-DNS-safe **default** list — add bigger ones when the server has the RAM.
- **Overview "Protection" card.** A live, range-aware view of what filtering is doing: **Blocked** (packets
  dropped, plus distinct sites broken down **per category**), **Torrents caught**, and **Scanners flagged** — each
  with a hover **"who"** bubble that attributes torrents and scanners to the **user · peer** behind them, newest first.
- **Memory-aware filtering.** The node gates the Force-DNS list fill against available RAM so a large list can
  never thrash a small node offline (it degrades honestly and reports it), and the panel **warns** — with a rough
  "≈130 MB per 1M domains" estimate — before you turn on a big list.

### Changed
- **The flow map's card height is now rock-stable** — it no longer resizes on every poll (which used to scroll
  the page out from under you). Denser fleets get a little more vertical room.
- **The Overview now shows both** *Top nodes by peers* (online, range-aware) **and** *Top nodes by traffic*.
- **Routing / Blocking mode card** tidied up — the lists line sits under the four mode buttons, the info popover
  is clamped to the screen, and **Reset routing** is a compact red icon.
- **Toasts last a little longer (5.5 s), and saving an interface now confirms with a toast.**

### Fixed
- **Panel out-of-memory when resolving large block lists.** The block-union builder now **streams and
  external-sorts** to disk instead of holding the whole union in RAM — a multi-million-domain list no longer
  OOM-kills a 1 GB panel.
- **Hybrid content-blocking could stop dropping learned destinations** after a brief per-source-counter
  experiment; reverted to the known-good path, enforcement verified.
- **Kernel-SNI** now steers domain blocks to the DNS/SNI path (they can't match by destination IP), and block
  sets no longer leak into **Top destinations**.

## [1.4.2-beta] — 2026-07-24

A follow-up to 1.4.1: the AmneziaWG datapath now **actually rebuilds** on repair, and you can trigger a
repair from the panel **even when there's no new version**.

### Fixed
- **The AmneziaWG kernel-module heal now forces a DKMS rebuild.** 1.4.1 installed the build dependencies but,
  on a box where the `amneziawg` package was already present, `apt install` was a no-op and never compiled the
  module — so the interface still failed to come up. The installers and the updater now run `dkms autoinstall`
  (with an `amneziawg-dkms` reinstall fallback) to actually build and load the module for the running kernel.

### Changed
- **The panel's Update repairs even when you're already up to date.** The "up to date" indicator is now a
  button that re-runs the updater — reinstalling anything missing, re-enabling services, and rebuilding the
  datapath (e.g. the AmneziaWG module) — so you can fix a broken node without waiting for a new release. The
  update dialog spells this out.

## [1.4.1-beta] — 2026-07-24

A maintenance release that makes **AmneziaWG install reliably on a fresh box**, and lets the panel's
**Update** button repair a broken datapath on its own.

### Fixed
- **AmneziaWG interfaces failing to come up** — `ip link add … type amneziawg → Unknown device type`.
  Installing the `amneziawg` package only lays down the `awg` *tool*; the datapath is a **DKMS kernel
  module** that has to compile against your running kernel. The installers now also install `dkms` +
  `linux-headers-$(uname -r)` and verify the module actually loads (success is no longer "the CLI exists").
  When you create an interface from the panel, the node now reports the **real cause — with the exact fix —**
  instead of the misleading "a port or subnet may be in use".

### Changed
- **Update now rebuilds the AmneziaWG kernel module when it's missing or stale** — e.g. after a kernel
  upgrade left the previous DKMS build behind, so awg interfaces silently stopped coming up. Clicking
  **Update** in the panel (or running `swg-update`) repairs the node automatically.
- **Turn-proxy platform chips** in the fork list get a cleaner solid-neon look, filled by client kind.

### Docs
- The install one-liner now **asks the method** (bare-metal / Docker) **and role** instead of silently
  installing a panel with no node.
- Noted that on a root shell without `sudo` (common on fresh Debian / VPS images) you simply drop the `sudo`.

## [1.4.0-beta] — 2026-07-23

The headline of this release is **client apps for turn proxies**: the panel now manages the whole client
side, so end-users get a ready-to-use connection from their subscription page with nothing to assemble.

### Added
- **Client apps for turn proxies.** For each fork, choose which app your end-users get on each platform
  (Android / iOS / desktop) — VK TURN Proxy, WINGS V, FreeTurn, WireGuard-TURN, or the CLI sidecar — with
  the compatible choices ranked (native · cross-fork · plain). The subscription page then hands out exactly
  that app's config, matched to the visitor's device: a tap-to-open deep link, a scannable QR, a config
  file, or a ready-to-paste command. Adds the **MYSOREZ** fork, typed per-proxy obfuscation settings,
  panel-mirrored fork binaries with one-click version rollback, and drift detection for the app formats.
- **Reworked subscription page.** One **Start** button per connection that does the right thing for the
  chosen app, an OS picker that re-generates the config and downloads for the selected platform, per-app
  "Get the app" install links, and one-tap **Amnezia VPN** import for WireGuard / AmneziaWG.
- **Expiry dates** for a peer or a subscription — expired and blocked peers are clearly flagged throughout.
- **Multiple VK call links per user**, handed to each app in the form it supports.
- **Redesigned add-peers** — a two-panel layout (this user's peers · the unassigned pool) and a
  primary / backup connection picker.
- **`swg-passwd` — reset the panel login from the shell.** `sudo swg-passwd` resets the admin username and
  password and re-keys the Encryption Vault in place; you're signed back in on the next login, and stored
  configs / subscription links keep working (no re-issue).

### Changed
- **Updating now self-heals a panel or node that's missing pieces** — a lost service, unit, or root helper
  is reinstalled in place (never re-created), so a plain update fixes it with no reinstall. A server that
  lost a keyless interface now has it recreated and re-keyed, and service-health problems are surfaced
  under a new *needs attention* panel.
- **Interface-key escrow is now on by default** (previously off) and moved into the Interfaces screen —
  each node seals its interface private keys to a vault key only you hold, so a wiped node's keys can be
  restored without the panel ever seeing them.
- The peer and turn-proxy status model was reworked for clearer at-a-glance state.

### Fixed
- A fresh **Docker** install no longer fails to start the subscription container.
- Each device is now offered only an app that actually connects to its server, with the right obfuscation —
  plain servers use the plain transport, obfuscated forks use their own — and blocked / expired peers no
  longer show as *dangling*.
- Stopped a background flood of 404s from the subscription surface.

## [1.3.13-beta] — 2026-07-20

### Fixed
- **Updating now repairs a panel that was missing its subscription server.** If a box ended up with the
  subscription files but no `swg-sub` service — an older install, or one where the unit was lost — the
  panel could not start or move the subscription server, and Settings → Subscriptions failed with
  "couldn't bind the subscription server" and rolled back. An update now installs the service (and its
  own unprivileged user) when it's absent, the same way it already heals the privileged network helper —
  so a plain update fixes it, with no need to reinstall. The panel's configured subscription address is
  preserved.

## [1.3.12-beta] — 2026-07-19

### Added
- **Restore a missing or broken interface — keys and all.** If a server loses an interface (its config
  wiped, or the whole box rebuilt), the panel flags it as *dangling* and offers a one-click **Restore**
  that recreates the interface with the **same keys** and re-adds every peer — clients keep working, with
  no configs to redistribute. A peer whose address has drifted out of its interface's subnet shows as
  *broken* with a **Fix** button that corrects the address in place. Both work on a single peer or as a
  batch across a whole node, including rebuilding a node from scratch.
- **Optional interface-key escrow.** Turn on escrow and each node seals its interface private keys to a
  vault key that only you hold; the panel keeps only the ciphertext. A wiped node's keys can then be
  restored from the vault — the panel never sees a private key. Off by default.

### Fixed
- **Switching the panel between a subpath reverse proxy and its own HTTPS now works both ways.** A reverse
  proxy mounted under a path (e.g. `/panel`) can be flipped to built-in TLS at the root — and back —
  without the confirmation failing, and remote nodes re-point themselves to the new address during the
  switch instead of stranding on the old one.
- **A peer's address is validated against its interface subnet before it's applied**, so a bad or
  multi-range address can't quietly break a peer.
- **Converting between Docker and bare-metal keeps your panel address and settings** and no longer trips a
  port collision on the co-located node.
- Assorted robustness fixes to the address-change flow — out-of-range ports are rejected instead of
  silently clamped, and cancel / confirm now report their outcome clearly.

### Changed
- The peer status model and the "needs attention" and missing-interface cards were reworked for clearer
  at-a-glance state — *online / partial / broken / dangling*.

## [1.3.11-beta] — 2026-07-18

### Added
- **Change the panel's own address from the UI.** Switch the panel between a reverse proxy
  (nginx / Cloudflare) and its own built-in HTTPS, or change its path, port, or domain — no SSH
  needed. Connected nodes follow the new address automatically, and the old address keeps serving
  during the switch, so a wrong value can never lock you out.
- **Address-migration ribbon with one-click undo.** A banner appears when you're viewing a previous
  panel address; for moves the panel fully controls (built-in TLS), a single click cancels the move.

### Fixed
- **"The root helper is not available."** Older installs missing the privileged helper now get it
  installed automatically on `update`, so setting the subscription address and other Access changes
  work again.
- **Address no longer reverts when converting to Docker or re-installing.** A confirmed address change
  is now written to the install config (and the Docker `.env`), so a later convert/re-install keeps
  your current address instead of the one from first install.
- **Docker: a path or port change survives a container restart.** Previously a `docker restart` or a
  reboot could quietly roll the panel back to its old address.
- **Switching a Docker panel to its own built-in HTTPS is now safe.** The panel issues *and verifies* the
  certificate before committing; if it can't be issued (missing/blocked credential, DNS not ready), it
  **rolls back automatically** to the working address instead of going down. A stale self-signed certificate
  left by an earlier failed attempt no longer shadows re-issuance, and switching to a mode that needs a
  Cloudflare token is refused up front when the token is missing.

### Changed
- On Docker, TLS and address changes apply through a container-aware path and are made restart-safe.
