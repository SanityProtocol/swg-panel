/* Self-test: the command for an OpenWrt router behind a WDTT server ("Set up the device's side", js/sheets-crud.js openLanCmd), run for
 * real in sh against stand-ins for ip, fw4, uci and service.
 *
 * [1] the tunnel in a zone of its own: that zone may enter lan, saved and reloaded; a second tunnel in another zone takes nothing from it
 * [2] nothing is changed: other connections in the zone (the internet's card), the zone wan, the tunnel in lan already, in no zone, not up
 *
 * Run: node tests/spa_router_command_selftest.mjs     --perturb wan|shared|onename
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { spa, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {
  wan: ['[ "$z" = wan ] || ', ""],                                                        // [2]
  shared: ['[ "$(fw4 -q zone "$z" | sort -u)" != "$d" ]', "false"],                       // [2]
  onename: ['s=swg_$(echo "$z" | tr -c "A-Za-z0-9\\n" _)_lan', "s=swg_lan"],             // [1]
};
if (MODE && !PLANTS[MODE]) { console.log("unknown plant " + MODE); process.exit(1); }
const { openLanCmd } = await spa("sheets-crud.js");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "spa-lancmd-"));
try {
  const bin = (n, s) => fs.writeFileSync(path.join(dir, n), "#!/bin/sh\n" + s + "\n", { mode: 0o755 });
  // ZONES: "zone:dev,dev zone:dev" · the addresses of two tunnels and the internet's card
  bin("ip", 'printf "%s\\n" "1: lo    inet 127.0.0.1/8 scope host lo" "4: eth1    inet 203.0.113.9/24 scope global eth1" "7: tun0    inet 10.66.0.5/24 scope global tun0" "8: tun1    inet 10.77.0.5/24 scope global tun1"');
  bin("fw4", 'for z in $ZONES; do n=${z%%:*}; l=$(echo "${z#*:}" | tr , "\\n"); case $2 in device) echo "$l" | grep -qx "$3" && echo "$n" && exit 0;; zone) [ "$n" = "$3" ] && echo "$l" && exit 0;; esac; done; exit 1');
  bin("uci", 'echo "$@" >> "' + dir + '/uci.log"');
  bin("service", 'echo "service $@" >> "' + dir + '/uci.log"');
  const run = (addr, zones) => {
    let cmd = openLanCmd(addr);
    if (MODE) { if (cmd.split(PLANTS[MODE][0]).length !== 2) { console.log("PERTURB FAILED — anchor missing for " + MODE); process.exit(1); } cmd = cmd.replace(PLANTS[MODE][0], () => PLANTS[MODE][1]); }
    fs.rmSync(dir + "/uci.log", { force: true });
    const r = spawnSync("sh", ["-c", cmd], { encoding: "utf8", env: { PATH: dir + ":/usr/bin:/bin", ZONES: zones } });
    return { said: r.stdout.trim(), err: r.stderr.trim(), did: fs.existsSync(dir + "/uci.log") ? fs.readFileSync(dir + "/uci.log", "utf8").trim().split("\n") : [] };
  };
  const src = l => l.filter(x => /\.(src|dest)=/.test(x)).map(x => x.replace("set firewall.", ""));
  let a = run("10.66.0.5", "lan:br-lan wan:eth1 vpn:tun0 my-vpn:tun1");
  check("[1] its own zone may enter lan, saved and in force", a.said.startsWith("Done") && !a.err && JSON.stringify(src(a.did)) === JSON.stringify(["swg_vpn_lan.src=vpn", "swg_vpn_lan.dest=lan"])
    && a.did.slice(-2).join() === "commit firewall,service firewall reload", a);
  const b = run("10.77.0.5", "lan:br-lan wan:eth1 vpn:tun0 my-vpn:tun1");
  check("[1] a second tunnel: a section of its own", JSON.stringify(src(b.did)) === JSON.stringify(["swg_my_vpn_lan.src=my-vpn", "swg_my_vpn_lan.dest=lan"]), b);
  for (const [what, addr, zones, says] of [["the internet's card is in the zone", "10.66.0.5", "lan:br-lan net:eth1,tun0", "Other connections"],
    ["the zone is wan", "10.66.0.5", "lan:br-lan wan:tun0", "Other connections"], ["it is in lan already", "10.66.0.5", "lan:br-lan,tun0 wan:eth1", "The tunnel is already"],
    ["it is in no zone", "10.66.0.5", "lan:br-lan wan:eth1", "The tunnel is not in the firewall"], ["it is not up", "10.66.0.9", "lan:br-lan wan:eth1", "The tunnel 10.66.0.9 is not up"]]) {
    a = run(addr, zones);
    check("[2] " + what + ": nothing is changed, and it says so", a.did.length === 0 && a.said.startsWith(says) && !a.err, a);
  }
} finally { fs.rmSync(dir, { recursive: true, force: true }); }
done(!!MODE, MODE);
