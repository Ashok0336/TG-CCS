#!/usr/bin/env python3
"""Constant-rate background uplink (R4 radio-contention disturbance).

  bulk.py <src_ip> <dst> <port> <seconds> <mbps> [packet_bytes]

Sends UDP packets of packet_bytes at a constant bit rate. The receiver is not measured; the flow only
loads the radio uplink of the sending UE's slice.
"""
import socket, sys, time


def main(src, dst, port, seconds, mbps, size=1200):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind((src, 0))
    s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4 << 20)
    gap = size * 8 / (mbps * 1e6)
    pad = b"b" * size
    t0 = time.perf_counter(); n = 0
    while time.perf_counter() - t0 < seconds:
        try:
            s.sendto(pad, (dst, port))
        except OSError:
            pass
        n += 1
        d = t0 + n * gap - time.perf_counter()
        if d > 0:
            time.sleep(d)
    print(f"bulk sent={n} mbps={mbps}")


if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], int(a[3]), float(a[4]), float(a[5]), int(a[6]) if len(a) > 6 else 1200)
