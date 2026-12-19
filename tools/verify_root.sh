#!/system/bin/sh
# Read-only verification for a Magisk-rooted NW-WM1ZM2.
# Usage: adb shell su -c /data/local/tmp/verify_root.sh
# This script does not write any partition or setting.

echo "=== identity ==="
id
getenforce
getprop ro.boot.vbmeta.device_state
getprop ro.boot.verifiedbootstate
getprop ro.boot.slot_suffix
getprop ro.build.display.id

echo "=== magisk ==="
magisk -v 2>&1
magisk -V 2>&1
ls -l /data/adb/magisk 2>&1 | head -n 14

echo "=== partition readback hashes (read-only) ==="
for p in boot_b boot_a dtbo_a vendor_boot_a vbmeta_a; do
  sha256sum /dev/block/by-name/$p
done

echo "=== done ==="
