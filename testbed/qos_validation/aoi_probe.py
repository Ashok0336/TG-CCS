#!/usr/bin/env python3
"""Sensor freshness (Age of Information) probe.

send <dst> <seconds> <n_sensors> <total_pps> [bulk_mbps]
  - n_sensors round-robin status updates (200 B: sensor id, seq, generation time) to UDP 5203
  - optional bulk background load to UDP 5201
recv <seconds> <out.json>
  - per-sensor AoI sampled every 10 ms: AoI(t) = t - generation time of the newest update received
Sender and receiver must share a clock (single host).
"""
import json, multiprocessing as mp, selectors, socket, struct, sys, time

SENSOR_PORT, BULK_PORT = 5203, 5201

def _sensors(dst, seconds, n, pps):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    start = time.perf_counter(); k = 0
    while time.perf_counter() - start < seconds:
        sid = k % n
        s.sendto(struct.pack("!IQd", sid, k // n, time.time()) + b"s" * 180, (dst, SENSOR_PORT))
        k += 1
        d = start + k / pps - time.perf_counter()
        if d > 0:
            time.sleep(d)
    print(f"sensor_updates_sent={k}", flush=True)

def _bulk(dst, seconds, mbps):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    payload = b"x" * 1400; interval = 1400 * 8 / (mbps * 1e6)
    start = time.perf_counter(); n = 0
    while time.perf_counter() - start < seconds:
        target = int((time.perf_counter() - start) / interval)
        for _ in range(min(64, target - n)):
            s.sendto(payload, (dst, BULK_PORT)); n += 1
        if target <= n:
            time.sleep(interval)

def send(dst, seconds, n, pps, bulk_mbps):
    ps = [mp.Process(target=_sensors, args=(dst, seconds, n, pps))]
    if bulk_mbps > 0:
        ps.append(mp.Process(target=_bulk, args=(dst, seconds, bulk_mbps)))
    for p in ps: p.start()
    for p in ps: p.join()

def recv(seconds, out):
    sel = selectors.DefaultSelector()
    socks = {}
    for port in (SENSOR_PORT, BULK_PORT):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8 << 20)
        s.bind(("0.0.0.0", port)); s.setblocking(False)
        sel.register(s, selectors.EVENT_READ, port); socks[port] = s
    start = time.time(); newest = {}; samples = []; received = 0; delays = []
    next_sample = start + 0.01
    while time.time() - start < seconds:
        for key, _ in sel.select(timeout=0.005):
            while True:
                try:
                    data = key.fileobj.recv(2048)
                except BlockingIOError:
                    break
                if key.data != SENSOR_PORT:
                    continue
                now = time.time()
                sid, _seq, gen = struct.unpack("!IQd", data[:20])
                received += 1
                delays.append(round((now - gen) * 1000, 3))
                if gen > newest.get(sid, 0):
                    newest[sid] = gen
        now = time.time()
        while now >= next_sample:
            if newest:
                ages = [next_sample - g for g in newest.values()]
                samples.append([round(next_sample - start, 3), round(sum(ages) / len(ages) * 1000, 3),
                                round(max(ages) * 1000, 3)])
            next_sample += 0.01
    json.dump({"aoi_samples_ms": samples, "received": received, "delays_ms": delays,
               "sensors_seen": len(newest)}, open(out, "w"))

if __name__ == "__main__":
    if sys.argv[1] == "send":
        send(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]),
             float(sys.argv[6]) if len(sys.argv) > 6 else 0.0)
    else:
        recv(float(sys.argv[2]), sys.argv[3])
