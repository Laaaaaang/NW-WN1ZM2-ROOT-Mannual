#!/system/bin/sh
# Read-only DDR busfreq / CPUFreq / thermal diagnostic for NW-WM1ZM2 1.03.00.
# Usage:
#   adb push tools/read_ddr_status.sh /data/local/tmp/read_ddr_status.sh
#   adb shell chmod 755 /data/local/tmp/read_ddr_status.sh
#   adb shell su -c /data/local/tmp/read_ddr_status.sh
#
# It does NOT write /sys/devices/platform/busfreq/enable or any other control.

echo "=== kernel ==="
uname -a
echo "=== boot / power ==="
getprop ro.boot.slot_suffix
getprop ro.boot.verifiedbootstate
echo "=== busfreq (root-only read) ==="
cat /sys/devices/platform/busfreq/enable 2>&1
echo "=== busfreq driver ==="
ls -l /sys/devices/platform/busfreq/driver 2>&1
ls -l /sys/devices/platform/3d400000.memory-controller/driver 2>&1
echo "=== devfreq class ==="
ls -la /sys/class/devfreq 2>&1
echo "=== CPUFreq policy0 ==="
for f in scaling_driver scaling_governor scaling_available_governors scaling_available_frequencies scaling_cur_freq scaling_min_freq scaling_max_freq cpuinfo_min_freq cpuinfo_max_freq; do
  printf '%s: ' "$f"
  cat "/sys/devices/system/cpu/cpufreq/policy0/$f" 2>&1
done
echo "=== thermal ==="
for z in /sys/class/thermal/thermal_zone*; do
  printf '%s ' "$z"
  cat "$z/type" 2>&1
  cat "$z/temp" 2>&1
done
echo "=== done ==="
