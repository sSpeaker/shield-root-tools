# shield-root-tools

Notes and small tools from rooting an NVIDIA Shield TV 2017 (darcy) on SHIELD Experience 9.2.4 with Magisk.

## fastboot that actually transfers data: `fbmini.py`

On this Shield the bootloader answers `fastboot getvar`, but every data transfer from stock fastboot
(platform-tools 29, 33, 37; macOS and Windows; with or without a USB 2.0 hub) hangs at `Sending ...`, even for
4 KB. Sending the same data in 16 KB USB writes works (26 MB in under a second). `fbmini.py` is a minimal
fastboot client over pyusb/libusb that does that:

```sh
python3 fbmini.py getvar product
python3 fbmini.py probe 4096 512          # download test, nothing is booted or written
python3 fbmini.py boot boot_patched.img   # temporary boot (download + boot)
python3 fbmini.py flash boot boot.img     # flash (partition names on this device: boot, recovery, ...)
python3 fbmini.py reboot
```

Use a USB A-A cable to the Shield's USB port (the bootloader tells you if you used the wrong one) and enter
fastboot with `adb reboot bootloader`.

## Rooting outline (what worked)

1. Unlock the bootloader from the bootloader menu (wipes the device).
2. Get a stock `boot` image that matches the installed firmware (check `uname -v` and the security patch level;
   `bootinfo2.py` prints a boot image's kernel build string and Magisk state).
3. Temporarily boot a Magisk-patched image of that `boot` with `fbmini.py boot`.
4. In the Magisk app: Install -> Direct Install, **Recovery Mode off**. The stock boot image has no ramdisk;
   Magisk patches the kernel (`skip_initramfs` -> `want_initramfs`) so the boot partition works.

The boot warning "software cannot be checked for corruption" stays while the bootloader is unlocked. Never
`fastboot oem lock` with a patched boot image.

## `adbroot-module`

The Android TV build of the Magisk app hides the Superuser settings, so `adb shell su` is rejected
(`su: request rejected (2000)`) without ever showing a prompt. Installing this one-shot module from the Magisk
app sets root access to "Apps and ADB", grants root to the adb shell (uid 2000) and removes itself on the
next reboot.
