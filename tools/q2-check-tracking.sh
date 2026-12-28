#!/bin/bash
# Run as root inside SteamOS. No network probes, writes or service changes.
set -euo pipefail
host=$(readlink /proc/1/ns/net)
echo "boot=$(cat /proc/sys/kernel/random/boot_id) host=$host"
grep '^PRETTY_NAME=' /etc/os-release
grep -E 'SLOT:|boot_id=' /run/q2-init.log /var/log/q2/island/run.txt 2>/dev/null || :
grep 'unshare ' /usr/bin/q2island || :
ip -br link | awk '{print $1,$2}'
nmcli -c no -t -f DEVICE,STATE device | grep '^wlan' || :
timeout 8 steamos-log-submitter status || echo 'SteamOS log submission status unavailable'
# A namespace change alone does not close previously opened sockets.
# Compare socket FDs with the host's Internet socket tables, without sending traffic.
host_sockets=$(awk 'FNR>1 && $10+0>0 {print $10}' /proc/1/net/{tcp,tcp6,udp,udp6,raw,raw6})
tracker=0
shared=0
seen=" "
for proc in /proc/[0-9]*; do
    exe=$(readlink "$proc/exe") || continue
    case "$exe" in
        /run/q2island/root/*|*/system/bin/*|*/vendor/bin/*|*/odm/bin/*|*/q2island-inner|*/trackingservice|*oculus*|*/telemetry) ;;
        *) continue ;;
    esac
    net=$(readlink "$proc/ns/net") || exit 2
    echo "${proc##*/} $exe $net"
    if [[ $net == "$host" ]]; then shared=1; continue; fi
    sockets=$(ls -l "$proc/fd" | sed -n 's/.*socket:\[\([0-9]*\)\]$/\1/p')
    if [[ -n "$sockets" ]] && grep -Fx -f <(echo "$sockets") <<< "$host_sockets"; then
        echo "Host Internet socket held by $exe"
        exit 1
    fi
    if [[ ${exe##*/} == trackingservice ]]; then tracker=1; fi
    [[ $seen != *" $net "* ]] || continue
    seen+="$net "
    nsenter -t "${proc##*/}" -n -- bash -ec '
        links=$(ip -o link show up)
        echo "$links"
        [[ $(awk "{print \$2}" <<< "$links") == lo: ]]
        for v in -4 -6; do
            routes=$(ip "$v" route show table all)
            echo "$v $routes"
            awk "NF && !/ dev lo( |$)/ {exit 1}" <<< "$routes"
        done'
done
if ((shared)); then echo 'Host network shared by at least one listed process'; exit 1; fi
if ((!tracker)); then echo 'No isolated trackingservice observed'; exit 2; fi
echo 'Tracker isolated. No host TCP, UDP or raw IP sockets found in the listed processes.'
