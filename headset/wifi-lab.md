# Local-only Wi-Fi isolation test

This is the test rig used with the USB shell and `tools/q2-audit`. It is
specific to a Linux PC running NetworkManager with wired `eth0` as the
preferred IPv4/IPv6 route and `wlp2s0` connected as a Wi-Fi station.
The PC needs `iw`, `nft`, `tcpdump`, `curl`, `openssl`, systemd and the
local `sudo-approve` terminal wrapper. The Quest must have no saved Wi-Fi
profiles, no default route, and both tracking and the telemetry HAL running.

1. With USB connected, run `tools/q2-wifi-lab check`. This validates both
   profiles offline and reads the headset state.
2. From a local or Ethernet terminal, run `tools/q2-wifi-lab run`. This
   **temporarily disconnects the PC's Wi-Fi**. After approval it creates
   a WPA2 AP on channel 11, checks wired HTTPS and starts a packet summary.
   No internet sharing, DHCP or DNS is provided. The lab firewall permits
   only the test ping requests and replies on the Wi-Fi interface.
3. SteamOS should be able to ping the PC at `192.0.2.1` from `192.0.2.2`.
   The tracker and telemetry HAL should both report `Network is unreachable`
   for that same address before and after the 30-second observation window.
   The script checks Ethernet while the client runs and restores the original
   station profile. Separate timers back up cleanup on both ends.

On the reference headset the PC received three pings. The capture contained
six ICMP packets and 52 local multicast observations (IGMP, mDNS, LLMNR
and SSDP). Both connected audits passed. The test has no default gateway:
it cannot show which internet connections would be attempted on a routed
network or identify the source process from a packet summary alone.
