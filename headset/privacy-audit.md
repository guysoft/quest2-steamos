# Inspect tracking network isolation

Run `tools/q2-audit` on the Linux PC over USB, or `bash q2-check-tracking.sh`
as root on the headset. No test traffic is sent. The report includes the
current boot, host and tracking namespace IDs, interfaces, IPv4/IPv6 routes,
host socket matches and the SteamOS log submission setting.

The check requires a live tracker. It fails if a listed process shares
PID 1's network, if a checked namespace has non-loopback connectivity or
if the scan finds a matching host TCP, UDP or raw IP socket. Check that
the telemetry HAL is listed when testing that service. Log submission is
reported separately. This snapshot cannot exclude a host-side relay,
future namespace changes or traffic from Steam itself.
