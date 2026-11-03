#!/usr/bin/env python3
"""Configure the RJ45#1 PHY (MAE0621A, RTL8211F-register-compatible) LEDs.

The PHY on the SoM has no datasheet-public LED register and the generic
C22 driver never touches it, so its power-on default (speed-split style,
LEDCR=0x6251: green=100M link+act, yellow=1000M link+act) rules unless
software rewrites the register after every reset.

This script writes the LED control register (extended page 0xd04, reg
0x10) via the SIOCGMIIREG/SIOCSMIIREG ioctls on the stmmac netdev and
verifies the readback.  It retries for up to 90s because at boot the
netdev may not exist yet when this unit starts.

Target style 0xC360 (mode B, per-LED 5-bit fields [ACT|1000|-|100|10]):
  green (LED1) = link at any speed, solid + activity blink
  yellow (LED2) = pure activity blink

Exit status: 0 = applied and verified, 1 = still failing after 90s.
"""
import socket
import struct
import fcntl
import time
import sys

IFNAME = "end1"
PHY_ADDR = 1
PAGE_REG = 0x1F
LEDCR_PAGE = 0xD04
LEDCR_REG = 0x10
LEDCR_VALUE = 0xC360
DEFAULT_PAGE = 0x0A42

SIOCGMIIREG = 0x8948
SIOCSMIIREG = 0x8949


def mii(reg, cmd, val=0):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ifr = bytearray(40)
    ifr[0:len(IFNAME) + 1] = IFNAME.encode() + b"\x00"
    ifr[16:24] = struct.pack("4H", PHY_ADDR, reg, val, 0)
    fcntl.ioctl(s, cmd, ifr)
    return struct.unpack_from("4H", ifr, 16)[3]


def apply_once():
    mii(PAGE_REG, SIOCSMIIREG, LEDCR_PAGE)
    mii(LEDCR_REG, SIOCSMIIREG, LEDCR_VALUE)
    v = mii(LEDCR_REG, SIOCGMIIREG)
    mii(PAGE_REG, SIOCSMIIREG, DEFAULT_PAGE)
    return v


def main():
    for i in range(45):
        try:
            v = apply_once()
            if v == LEDCR_VALUE:
                print("RJ45#1 PHY LEDCR = 0x%04x ok (after %ds)" % (v, i * 2))
                return 0
        except OSError:
            pass  # netdev not up yet, keep retrying
        time.sleep(2)
    print("RJ45#1 PHY LEDCR apply FAILED after 90s", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
