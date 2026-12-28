# Included in q2usbpc after it acquires the port lock. Manual PC mode still
# builds Q2LOGS; the automatic console must not depend on building a FAT image.
if [ "${1:-}" = --serial ]; then
  set -e
  echo peripheral > "$M"
  mountpoint -q /sys/kernel/config || mount -t configfs none /sys/kernel/config
  G=/sys/kernel/config/usb_gadget/q2serial
  mkdir -p "$G"
  cd "$G"
  if [ -z "$(cat UDC)" ]; then
    echo 0x1d6b > idVendor
    echo 0x0104 > idProduct
    echo 0x02 > bDeviceClass
    mkdir -p strings/0x409 configs/c.1/strings/0x409 functions/acm.usb0
    echo q2port > strings/0x409/manufacturer
    echo "Quest 2 SteamOS" > strings/0x409/product
    echo q2-steamos > strings/0x409/serialnumber
    echo ACM > configs/c.1/strings/0x409/configuration
    echo 500 > configs/c.1/MaxPower
    [ -L configs/c.1/acm.usb0 ] || ln -s functions/acm.usb0 configs/c.1/
    set -- /sys/class/udc/*
    [ -d "$1" ] || exit 1
    echo "${1##*/}" > UDC
  fi
  port=$(cat functions/acm.usb0/port_num 2>/dev/null || echo 0)
  tty=ttyGS$port
  [ -c "/dev/$tty" ] || exit 1
  L "automatic serial on $tty"
  # Keep the gadget bound on logout, DTR drop, and cable disconnect.
  while [ -n "$(cat UDC)" ] && [ -c "/dev/$tty" ]; do
    setsid --wait agetty -a root -L 115200 "$tty" xterm-256color || :
    sleep 1
  done
  exit 1
fi
