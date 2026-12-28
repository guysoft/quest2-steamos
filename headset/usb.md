# Automatic wired console

The development headset needs its PC console even after a power cycle
without a button press. `sed -f headset/boot/usb.sed init > init.new`
from the repository root modifies a clean v0.1 internal-image `init`.
It changes the generated `q2-autopc` unit and adds `q2usbpc --serial`.
The ordinary upstream build does not enable it.

This mode dedicates the port to an **unauthenticated root shell** over USB
ACM at 115200 baud. It skips the log-drive build and timeout, and keeps
the gadget bound across cable disconnects. Only use it with trusted USB
hosts. The device ID is `1d6b:0104`, product `Quest 2 SteamOS`.

To use a keyboard, hub or manual Q2LOGS mode, create `/var/lib/q2/usb-host`
and reboot. Remove that marker and reboot to return to automatic serial.
The separate PC-side helper `tools/q2sh` is optional.
