#!/usr/bin/env python3
"""Minimal fastboot client over pyusb, for debugging a bootloader that hangs on data transfers.

Usage:
  fbmini.py getvar NAME
  fbmini.py probe [SIZE] [CHUNK]        download SIZE zero bytes in CHUNK-byte writes (no boot)
  fbmini.py boot FILE [CHUNK]           download FILE in CHUNK-byte writes, then 'boot'
Every step is printed with timing, so we see exactly where the device stops answering.
"""
import sys, time
import usb.core, usb.util

VID = 0x0955
TIMEOUT = 5000  # ms per USB operation


def find():
    for dev in usb.core.find(find_all=True, idVendor=VID):
        for cfg in dev:
            for intf in cfg:
                if (intf.bInterfaceClass, intf.bInterfaceSubClass, intf.bInterfaceProtocol) == (0xFF, 0x42, 0x03):
                    ep_out = usb.util.find_descriptor(intf, custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_OUT)
                    ep_in = usb.util.find_descriptor(intf, custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_IN)
                    print(f"device {dev.idVendor:04x}:{dev.idProduct:04x} intf {intf.bInterfaceNumber} "
                          f"out 0x{ep_out.bEndpointAddress:02x} mps {ep_out.wMaxPacketSize} in 0x{ep_in.bEndpointAddress:02x} mps {ep_in.wMaxPacketSize}")
                    try:
                        if dev.is_kernel_driver_active(intf.bInterfaceNumber):
                            dev.detach_kernel_driver(intf.bInterfaceNumber)
                    except Exception:
                        pass
                    usb.util.claim_interface(dev, intf.bInterfaceNumber)
                    return dev, ep_out, ep_in
    sys.exit("no fastboot interface found")


T0 = time.time()


def log(msg):
    print(f"[{time.time() - T0:7.3f}] {msg}", flush=True)


def cmd(ep_out, ep_in, text):
    log(f"> {text}")
    ep_out.write(text.encode(), TIMEOUT)
    while True:
        r = bytes(ep_in.read(256, TIMEOUT))
        log(f"< {r!r}")
        if r[:4] == b"INFO":
            continue
        return r


def download(ep_out, ep_in, data, chunk):
    r = cmd(ep_out, ep_in, f"download:{len(data):08x}")
    if r[:4] != b"DATA":
        sys.exit("device refused download")
    sent = 0
    while sent < len(data):
        n = ep_out.write(data[sent:sent + chunk], TIMEOUT)
        sent += n
        if sent == n or sent == len(data) or sent % (256 * 1024) < chunk:
            log(f"  sent {sent}/{len(data)}")
    r = bytes(ep_in.read(256, TIMEOUT))
    log(f"< {r!r}")
    return r


def main():
    dev, ep_out, ep_in = find()
    op = sys.argv[1]
    if op == "getvar":
        cmd(ep_out, ep_in, f"getvar:{sys.argv[2]}")
    elif op == "probe":
        size = int(sys.argv[2]) if len(sys.argv) > 2 else 4096
        chunk = int(sys.argv[3]) if len(sys.argv) > 3 else 512
        download(ep_out, ep_in, bytes(size), chunk)
    elif op == "boot":
        data = open(sys.argv[2], "rb").read()
        chunk = int(sys.argv[3]) if len(sys.argv) > 3 else 16384
        if download(ep_out, ep_in, data, chunk)[:4] == b"OKAY":
            cmd(ep_out, ep_in, "boot")
    elif op == "flash":  # fbmini.py flash PARTITION FILE [CHUNK]
        data = open(sys.argv[3], "rb").read()
        chunk = int(sys.argv[4]) if len(sys.argv) > 4 else 16384
        if download(ep_out, ep_in, data, chunk)[:4] == b"OKAY":
            cmd(ep_out, ep_in, f"flash:{sys.argv[2]}")
    elif op == "reboot":
        cmd(ep_out, ep_in, "reboot")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
