# Local Quest 2 only. ABL clears the success flag on flash/set_active.
q2_mark_boot_a() {
    local node disk part attrs wanted
    wanted=GUID:48,49,50,52,53,54
    for node in /sys/class/block/sd*/uevent; do
        grep -qx PARTNAME=boot_a "$node" 2>/dev/null || continue
        node=$(readlink -f "${node%/*}") || return 1
        case "$node" in */usb*/*) continue ;; esac
        disk=${node%/*}
        disk=/dev/${disk##*/}
        part=$(cat "$node/partition") || return 1
        [ -b "$disk" ] && [ -b "$disk$part" ] || return 1
        [ "$(sfdisk --part-label "$disk" "$part")" = boot_a ] || return 2
        attrs=$(sfdisk --part-attrs "$disk" "$part") || return 2
        log "SLOT: boot_a on $disk$part before=$attrs"
        case "$attrs" in
            "$wanted") return 0 ;;
            GUID:48,49,50,52,53) ;;
            *) return 2 ;;
        esac
        sfdisk --verify "$disk" || return 2
        sfdisk --part-attrs "$disk" "$part" "$wanted" || return 2
        sync
        sfdisk --verify "$disk" || return 2
        [ "$(sfdisk --part-attrs "$disk" "$part")" = "$wanted" ] || return 2
        log "SLOT: boot_a readback=$wanted"
        return 0
    done
    return 1
}
q2_wait=0
# PID 1 may have no stdin/stdout/stderr. With stdout closed sfdisk --verify
# returns 1 even on a valid table. /run is moved into SteamOS at switch_root.
until q2_mark_boot_a </dev/null >>/run/q2-slot.log 2>&1; do
    [ "$?" = 1 ] && [ "$q2_wait" -lt 30 ] || fail "boot_a unavailable or unexpected GPT; stopping"
    q2_wait=$((q2_wait+1))
    sleep 1
done
