# Run from the repository root on the v0.1 internal image's init, once.
/^  # desk-334: touch .*autopc/,+1d
/^Description=Quest 2 port: PC mode by itself/,/^ExecStart=\/usr\/bin\/q2usbpc$/c\
Description=Quest 2 automatic USB serial console\
ConditionPathExists=!/var/lib/q2/usb-host\
After=local-fs.target\
[Service]\
ExecStart=/usr/bin/q2usbpc --serial\
Restart=always\
RestartSec=3
/^  cat > .*q2usbpc <<.*Q2USBPC_EOF/,/^Q2USBPC_EOF$/ {
    /^M=\/sys\/devices\/platform\/soc\/a600000.ssusb\/mode$/r headset/boot/q2-usb-console.sh
}
