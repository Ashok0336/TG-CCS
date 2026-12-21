#!/usr/bin/env python3
"""N6 enforcement probe: bulk UDP load plus identical control probes on several ports.

send <dst> <seconds> <bulk_mbps> <bulk_procs> <probe_ports_csv>
recv <seconds> <out.json> <probe_ports_csv>
Probes: 128 B every 10 ms per port, carrying (seq, send_time). The sender and receiver
must share a clock (single host).
"""
import json, multiprocessing as mp, os, selectors, socket, struct, sys, time

BULK_PORT = 5201
SRC = os.environ.get("SRC")  # optional source IP (e.g. the UE's PDU address for policy routing)

def _sock():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    if SRC:
        s.bind((SRC, 0))
    return s

def _probe(dst, port, seconds):
    s = _sock()
    start = time.perf_counter(); seq = 0
    while time.perf_counter() - start < seconds:
        s.sendto(struct.pack("!Qd", seq, time.time()) + b"c" * 112, (dst, port))
        seq += 1
        d = start + seq * 0.010 - time.perf_counter()
        if d > 0:
            time.sleep(d)

def _bulk(dst, seconds, mbps):
    s = _sock()
    payload = b"x" * 1400
    interval = 1400 * 8 / (mbps * 1e6)
    start = time.perf_counter(); n = 0
    while True:
        el = time.perf_counter() - start
        if el >= seconds:
            break
        target = int(el / interval)
        for _ in range(min(256, target - n)):
            s.sendto(payload, (dst, BULK_PORT)); n += 1
        if target <= n:
            time.sleep(interval)
    print(f"bulk_offered_mbps={n * 1400 * 8 / seconds / 1e6:.1f}", flush=True)

def send(dst, seconds, bulk_mbps, procs, ports):
    ps = [mp.Process(target=_probe, args=(dst, p, seconds)) for p in ports]
    ps += [mp.Process(target=_bulk, args=(dst, seconds, bulk_mbps / procs)) for _ in range(procs)]
    for p in ps: p.start()
    for p in ps: p.join()

def recv(seconds, out, ports):
    sel = selectors.DefaultSelector()
    for port in [BULK_PORT] + [p for p in ports if p != BULK_PORT]:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8 << 20)
        s.bind(("0.0.0.0", port)); s.setblocking(False)
        sel.register(s, selectors.EVENT_READ, port)
    start = time.time(); bulk = {}; probes = {str(p): [] for p in ports}
    while time.time() - start < seconds:
        for key, _ in sel.select(timeout=0.2):
            while True:
                try:
                    data = key.fileobj.recv(2048)
                except BlockingIOError:
                    break
                now = time.time()
                if key.data == BULK_PORT and len(data) > 200:
                    sec = int(now - start); bulk[sec] = bulk.get(sec, 0) + len(data)
                else:
                    seq, sent = struct.unpack("!Qd", data[:16])
                    probes[str(key.data)].append([round(now - start, 3), seq, round((now - sent) * 1000, 3)])
    json.dump({"bulk_bytes_per_sec": bulk, "probes": probes}, open(out, "w"))

if __name__ == "__main__":
    if sys.argv[1] == "send":
        send(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]),
             [int(p) for p in sys.argv[6].split(",")])
    else:
        recv(float(sys.argv[2]), sys.argv[3], [int(p) for p in sys.argv[4].split(",")])
