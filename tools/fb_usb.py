#!/usr/bin/env python
"""Small fastboot-over-libusb client for the Sony Walkman i.MX U-Boot gadget.

The stock Windows fastboot binary does not enumerate this device on this PC.
libusb does. This client speaks the fastboot USB bulk protocol directly.

For research on your own device only. Flashing the wrong partition or image
can brick the device. The tested boot slot was boot_b; always verify first.

Set LIBUSB_PATH to your own libusb-1.0 DLL before running (Windows Python).

Usage:
  fb_usb.py list
  fb_usb.py cmd <fastboot command text> [timeout_ms]
  fb_usb.py getvar <name>
  fb_usb.py flash <partition> <image-file>
"""
import ctypes
import os
import sys
import time

LIBUSB_PATH = os.environ.get("LIBUSB_PATH")
VID = 0x0525
PID = 0xA4A5

if not LIBUSB_PATH:
    raise SystemExit("Set LIBUSB_PATH to the full path of your libusb-1.0.dll")

lib = ctypes.WinDLL(LIBUSB_PATH)
VOID_P = ctypes.c_void_p
VOID_PP = ctypes.POINTER(VOID_P)


class DeviceDescriptor(ctypes.Structure):
    _fields_ = [
        ("bLength", ctypes.c_uint8),
        ("bDescriptorType", ctypes.c_uint8),
        ("bcdUSB", ctypes.c_uint16),
        ("bDeviceClass", ctypes.c_uint8),
        ("bDeviceSubClass", ctypes.c_uint8),
        ("bDeviceProtocol", ctypes.c_uint8),
        ("bMaxPacketSize0", ctypes.c_uint8),
        ("idVendor", ctypes.c_uint16),
        ("idProduct", ctypes.c_uint16),
        ("bcdDevice", ctypes.c_uint16),
        ("iManufacturer", ctypes.c_uint8),
        ("iProduct", ctypes.c_uint8),
        ("iSerialNumber", ctypes.c_uint8),
        ("bNumConfigurations", ctypes.c_uint8),
    ]


lib.libusb_init.argtypes = [ctypes.POINTER(VOID_P)]
lib.libusb_init.restype = ctypes.c_int
lib.libusb_exit.argtypes = [VOID_P]
lib.libusb_exit.restype = None
lib.libusb_get_device_list.argtypes = [VOID_P, ctypes.POINTER(VOID_PP)]
lib.libusb_get_device_list.restype = ctypes.c_ssize_t
lib.libusb_free_device_list.argtypes = [VOID_PP, ctypes.c_int]
lib.libusb_get_device_descriptor.argtypes = [VOID_P, ctypes.POINTER(DeviceDescriptor)]
lib.libusb_get_device_descriptor.restype = ctypes.c_int
lib.libusb_open.argtypes = [VOID_P, ctypes.POINTER(VOID_P)]
lib.libusb_open.restype = ctypes.c_int
lib.libusb_close.argtypes = [VOID_P]
lib.libusb_claim_interface.argtypes = [VOID_P, ctypes.c_int]
lib.libusb_claim_interface.restype = ctypes.c_int
lib.libusb_release_interface.argtypes = [VOID_P, ctypes.c_int]
lib.libusb_release_interface.restype = ctypes.c_int
lib.libusb_bulk_transfer.argtypes = [VOID_P, ctypes.c_ubyte, ctypes.c_void_p, ctypes.c_int,
                                     ctypes.POINTER(ctypes.c_int), ctypes.c_uint]
lib.libusb_bulk_transfer.restype = ctypes.c_int


def errname(n):
    return f"LIBUSB_ERROR({n})" if n < 0 else str(n)


def find_device():
    ctx = VOID_P()
    r = lib.libusb_init(ctypes.byref(ctx))
    if r != 0:
        raise RuntimeError("libusb_init " + errname(r))
    devs = VOID_PP()
    n = lib.libusb_get_device_list(ctx, ctypes.byref(devs))
    if n < 0:
        raise RuntimeError("get_device_list " + errname(n))
    found = []
    for i in range(n):
        d = devs[i]
        desc = DeviceDescriptor()
        rr = lib.libusb_get_device_descriptor(d, ctypes.byref(desc))
        if rr != 0:
            continue
        if desc.idVendor == VID and desc.idProduct == PID:
            found.append((d, desc))
        else:
            print(f"other USB device {desc.idVendor:04x}:{desc.idProduct:04x} class={desc.bDeviceClass:02x}")
    if not found:
        lib.libusb_free_device_list(devs, 1)
        lib.libusb_exit(ctx)
        raise SystemExit("Sony fastboot gadget 0525:a4a5 not found. Is it in bootloader mode and connected?")
    d, desc = found[0]
    handle = VOID_P()
    r = lib.libusb_open(d, ctypes.byref(handle))
    lib.libusb_free_device_list(devs, 1)
    if r != 0:
        lib.libusb_exit(ctx)
        raise RuntimeError("libusb_open " + errname(r))
    r = lib.libusb_claim_interface(handle, 0)
    if r != 0:
        lib.libusb_close(handle)
        lib.libusb_exit(ctx)
        raise RuntimeError("libusb_claim_interface " + errname(r))
    print(f"opened {desc.idVendor:04x}:{desc.idProduct:04x} bcdDevice={desc.bcdDevice:04x}", file=sys.stderr)
    return handle, ctx


def bulk_out(handle, data, timeout=5000):
    buf = ctypes.create_string_buffer(data, len(data))
    transferred = ctypes.c_int(0)
    r = lib.libusb_bulk_transfer(handle, 0x02, buf, len(data), ctypes.byref(transferred), timeout)
    return r, transferred.value


def bulk_in(handle, length=4096, timeout=5000):
    buf = ctypes.create_string_buffer(length)
    transferred = ctypes.c_int(0)
    r = lib.libusb_bulk_transfer(handle, 0x81, buf, length, ctypes.byref(transferred), timeout)
    return r, buf.raw[:transferred.value]


def send_command(handle, cmd, timeout=5000):
    data = cmd.encode("ascii")
    r, sent = bulk_out(handle, data)
    if r != 0:
        raise RuntimeError(f"bulk OUT failed {errname(r)} sent={sent}")
    parts = []
    deadline = time.time() + timeout / 1000.0
    while True:
        left = max(1, int((deadline - time.time()) * 1000))
        r, chunk = bulk_in(handle, timeout=left)
        if r != 0:
            raise RuntimeError(f"bulk IN failed {errname(r)} after {parts!r}")
        parts.append(chunk)
        joined = b"".join(parts)
        # Fastboot responses are complete text packets; stop once terminal OKAY/FAIL is present.
        if b"OKAY" in joined or b"FAIL" in joined or joined.startswith(b"DATA"):
            return joined
        if time.time() >= deadline:
            raise TimeoutError(f"timeout after {parts!r}")


def read_status(handle, timeout=30000):
    parts = []
    deadline = time.time() + timeout / 1000.0
    while True:
        left = max(1, int((deadline - time.time()) * 1000))
        r, chunk = bulk_in(handle, timeout=left)
        if r != 0:
            raise RuntimeError(f"bulk IN failed {errname(r)} after {parts!r}")
        parts.append(chunk)
        joined = b"".join(parts)
        if b"OKAY" in joined or b"FAIL" in joined:
            return joined
        if time.time() >= deadline:
            raise TimeoutError(f"timeout after {parts!r}")


def download_data(handle, data, timeout=15000, chunk_size=65536):
    resp = send_command(handle, f"download:{len(data):x}", 5000)
    if not resp.startswith(b"DATA"):
        raise RuntimeError("download command rejected: %r" % (resp,))
    maxsize = int(resp[4:12], 16)
    if len(data) > maxsize:
        raise RuntimeError(f"image {len(data)} exceeds max download {maxsize}")
    sent_total = 0
    started = time.time()
    for off in range(0, len(data), chunk_size):
        chunk = data[off:off + chunk_size]
        r, sent = bulk_out(handle, chunk, timeout=timeout)
        if r != 0 or sent != len(chunk):
            raise RuntimeError(f"bulk OUT data failed at {off}: r={errname(r)} sent={sent}/{len(chunk)}")
        sent_total += sent
        if off and off % (4 * 1024 * 1024) == 0:
            print(f"  sent {sent_total}/{len(data)} bytes ({time.time()-started:.1f}s)", file=sys.stderr)
    resp = read_status(handle, timeout=30000)
    if b"OKAY" not in resp or b"FAIL" in resp:
        raise RuntimeError("download not acknowledged: %r" % (resp,))
    return sent_total


def flash_partition(handle, partition, path):
    with open(path, "rb") as f:
        data = f.read()
    print(f"download {len(data)} bytes for {partition}", file=sys.stderr)
    download_data(handle, data)
    print("data received; issuing flash command", file=sys.stderr)
    resp = send_command(handle, "flash:" + partition, 120000)
    if not resp.startswith(b"OKAY"):
        raise RuntimeError("flash failed: %r" % (resp,))
    print("flash OKAY: " + repr(resp))


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    if args[0] == "list":
        ctx = VOID_P()
        lib.libusb_init(ctypes.byref(ctx))
        devs = VOID_PP()
        n = lib.libusb_get_device_list(ctx, ctypes.byref(devs))
        for i in range(n):
            desc = DeviceDescriptor()
            lib.libusb_get_device_descriptor(devs[i], ctypes.byref(desc))
            print(f"{desc.idVendor:04x}:{desc.idProduct:04x} bcdDevice={desc.bcdDevice:04x} class={desc.bDeviceClass:02x} configs={desc.bNumConfigurations}")
        lib.libusb_free_device_list(devs, 1)
        lib.libusb_exit(ctx)
        return
    handle, ctx = find_device()
    try:
        if args[0] == "cmd":
            timeout = int(args[2]) if len(args) > 2 else 5000
            print(repr(send_command(handle, args[1], timeout)))
        elif args[0] == "getvar":
            print(repr(send_command(handle, "getvar:" + args[1], 5000)))
        elif args[0] == "flash" and len(args) == 3:
            flash_partition(handle, args[1], args[2])
        else:
            raise SystemExit("unknown mode")
    finally:
        lib.libusb_release_interface(handle, 0)
        lib.libusb_close(handle)
        lib.libusb_exit(ctx)


if __name__ == "__main__":
    main()
