#!/usr/bin/env bash
# Clone the phone's Bluetooth MAC onto a CSR8510 dongle so the Titan watch
# accepts this machine as its paired phone. Requires: phone BT OFF, root, a
# GENUINE CSR8510 adapter (USB 0a12:0001).
#
# Usage: sudo ./spoof.sh <hciX> <phone_mac>     e.g. sudo ./spoof.sh hci1 AA:BB:CC:DD:EE:FF
# Use it only with your own phone and watch.
set -euo pipefail

usage="usage: sudo ./spoof.sh <hciX> <phone_mac>"
HCI="${1:?$usage}"          # the CSR dongle (NOT the built-in hci0)
PHONE_MAC="${2:?$usage}"    # Bluetooth MAC of the phone the watch is paired with

echo "== verifying $HCI is a spoofable CSR chip =="
hciconfig "$HCI" >/dev/null 2>&1 || { echo "!! $HCI not found"; exit 1; }
if lsusb | grep -qi '0a12:0001'; then
    echo "   genuine CSR8510 detected (0a12:0001) — good"
else
    echo "   WARNING: no 0a12:0001 CSR device seen; a Realtek/other clone may NOT spoof."
fi

echo "== current address =="
hciconfig "$HCI" | grep -o 'BD Address: [0-9A-F:]*'

echo "== writing $PHONE_MAC via bdaddr (CSR vendor cmd) =="
if command -v bdaddr >/dev/null; then
    sudo bdaddr -i "$HCI" "$PHONE_MAC"
    sudo hciconfig "$HCI" reset
else
    echo "!! 'bdaddr' not installed. Install/build it:"
    echo "   git clone https://github.com/bluez/bluez && cd bluez && ./bootstrap && ./configure && make tools/bdaddr && sudo cp tools/bdaddr /usr/local/bin/"
    echo "   (or on some distros: apt-get install bluez-tools / the bdaddr package)"
    exit 2
fi

sleep 1
echo "== new address =="
hciconfig "$HCI" | grep -o 'BD Address: [0-9A-F:]*'
echo "== done. Now: keep phone BT OFF, then run the read via this adapter. =="
