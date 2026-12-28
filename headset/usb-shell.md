# PC-side USB shell

On Linux run `tools/q2sh 'id; cat /proc/1/comm'` as a user with access to
the Quest serial port. It waits for the device, locks it, retries only the
handshake and sends the command once. `systemd` indicates SteamOS; `init`
indicates the early fallback console. It requires an existing root prompt.

`Q2_WAIT` is the discovery/handshake deadline (60 seconds by default).
`Q2_TIMEOUT` is the idle read timeout (30 seconds). A disconnect after a
command is sent does not tell you whether the command finished.
