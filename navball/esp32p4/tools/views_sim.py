#!/usr/bin/env python3
"""Sends the binary frames of the board's other views (same formats as the KSP plugin
plugin/KSP1_Serial), at the plugin's rates: DOCKING (0x02, 30 Hz: approach from 60 m), FLIGHT
(0x03, 15 Hz: Mun descent, orbit, maneuver node) and RENDEZVOUS (0x04, 2 Hz). Pick the view in the
board's menu (button lower right), or send "V <n>" lines.

usage: views_sim.py [--port /dev/ttyACM0] [--rate 30] [--duration 60] [--log]
"""
import argparse
import math
import struct
import sys
import time

import serial


def crc8(data, crc=0):
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def frame(ftype, payload):
    body = bytes([ftype, len(payload)]) + payload
    return b'\xEE\x5A' + body + bytes([crc8(body)])


def docking(t, duration):
    k = min(1.0, t / duration)
    dist = 60 * (1 - k) + 0.3
    trans_x = 25 * (1 - k) * math.sin(0.4 * t)
    trans_y = 15 * (1 - k) * math.cos(0.3 * t)
    orient_x = 70 * (1 - k) ** 2 * math.cos(0.25 * t)   # starts beyond 60 deg: arrow
    orient_y = 40 * (1 - k) ** 2 * math.sin(0.2 * t)
    roll = (360 + 40 * (1 - k) * math.sin(0.15 * t)) % 360
    tvel_x = 0.8 * (1 - k) * math.cos(0.4 * t)
    tvel_y = -0.6 * (1 - k) * math.sin(0.3 * t)
    closure_v = 0.2 + 1.5 * (1 - k)
    payload = struct.pack('<B10f', 1, trans_x, trans_y, orient_x, orient_y, roll,
                          tvel_x, tvel_y, closure_v, dist * 0.98, dist)
    return frame(0x02, payload)


def flight(t, duration):
    k = min(1.0, t / duration)
    alt_r = 3000 * (1 - k) ** 2 + 2
    vs = -6000 * (1 - k) / duration - 0.5
    f = [alt_r + 640, alt_r, vs, 3.0, math.hypot(vs, 3.0), 2 * math.sin(0.3 * t), 1.5 * math.cos(0.2 * t),
         1.63, 7.5, 1.1, 0.0, 0.0, 85.0,
         45000 + 2000 * math.sin(0.05 * t), 12000, 700 - t, 2100 - t, 0.12, 4.5, 2820, (t * 5) % 360, 200000,
         80 - t % 100, 180.0, 210.0, math.sin(0.2), 0.0, math.cos(0.2),
         15000.0, 0.05, 40.0, 30000.0]
    flags = 0x01 | 0x08 | 0x10                          # valid, node, orbit after the node
    return frame(0x03, struct.pack('<B8s32f', flags, b'MUN', *f))


def rendezvous(t):
    span = 2820.0
    curve = [9000 - 7000 * math.cos(2 * math.pi * (i / 31 - 0.4)) for i in range(32)]
    payload = struct.pack('<B8f32f', 0x03, curve[0], 25.0, 4.0, 2000.0, 0.4 * span, 18.0, 1.2, span, *curve)
    return frame(0x04, payload)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', default='/dev/ttyACM0')
    ap.add_argument('--rate', type=float, default=30)
    ap.add_argument('--duration', type=float, default=60)
    ap.add_argument('--log', action='store_true', help='print the board log')
    a = ap.parse_args()
    s = serial.Serial(a.port, 115200, timeout=0)
    t0 = time.time()
    n = 0
    while (t := time.time() - t0) < a.duration:
        out = docking(t, a.duration)
        if n % 2 == 0:
            out += flight(t, a.duration)
        if n % 15 == 0:
            out += rendezvous(t)
        s.write(out)
        n += 1
        if a.log:
            sys.stdout.write(s.read(4096).decode(errors='replace'))
        time.sleep(1 / a.rate)
    s.close()


if __name__ == '__main__':
    main()
