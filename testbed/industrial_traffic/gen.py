#!/usr/bin/env python3
"""Industrial traffic generators (run inside a UE container, bound to the UE's PDU address).

  gen.py control <src> <dst> <port> <seconds> <cycle_ms> <payload>
  gen.py camera  <src> <dst> <port> <seconds> <fps> <mbps> <fragment>
  gen.py sensors <src> <dst> <port> <seconds> <n_sensors> <hz_per_sensor> <payload> [sensor_id_offset]

Every packet carries a header with the generation time (time.time(), shared host clock),
so the sink can compute one-way delay, deadline misses, frame lateness and AoI.
Senders follow an absolute schedule (no drift) and never wait for the network:
a late schedule slot is sent immediately, so offered load stays at the configured rate.
"""
import socket, struct, sys, time

CTRL = struct.Struct("!BQd")        # kind=1, seq, gen_time
CAM = struct.Struct("!BQHHd")       # kind=2, frame, frag, n_frags, frame_gen_time
SENS = struct.Struct("!BIQd")       # kind=3, sensor_id, seq, gen_time

def sock(src):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind((src, 0))
    s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4 << 20)
    return s

def sleep_until(t):
    d = t - time.perf_counter()
    if d > 0:
        time.sleep(d)

def control(src, dst, port, seconds, cycle_ms, payload):
    s = sock(src); t0 = time.perf_counter(); seq = 0; pad = b"c" * max(0, payload - CTRL.size)
    while time.perf_counter() - t0 < seconds:
        s.sendto(CTRL.pack(1, seq, time.time()) + pad, (dst, port))
        seq += 1
        sleep_until(t0 + seq * cycle_ms / 1000)
    print(f"control sent={seq}")

RATE_CMD = "/tmp/camera_rate_mbps"   # application action: the edge controller writes a new rate here

def _read_rate_cmd(default):
    try:
        with open(RATE_CMD) as f:
            v = float(f.read().strip())
        return v if v > 0 else default
    except (OSError, ValueError):
        return default

def camera(src, dst, port, seconds, fps, mbps, frag):
    """Camera frames at `fps`; the rate can be changed live via RATE_CMD (checked at every frame boundary)."""
    s = sock(src); t0 = time.perf_counter(); frame = 0
    pad = b"v" * (frag - CAM.size)
    rate = mbps; changes = []
    while time.perf_counter() - t0 < seconds:
        new = _read_rate_cmd(mbps)
        if new != rate:
            changes.append((round(time.time(), 3), new)); rate = new
        n = max(1, -(-int(rate * 1e6 / 8 / fps) // frag))
        g = time.time()
        for i in range(n):
            s.sendto(CAM.pack(2, frame, i, n, g) + pad, (dst, port))
        frame += 1
        sleep_until(t0 + frame / fps)
    print(f"camera frames={frame} final_mbps={rate} rate_changes={changes}")

def sensors(src, dst, port, seconds, n_sensors, hz, payload, sid0=0):
    """sid0 offsets the sensor ids, so that a second generator (a sensor burst) adds new sensors."""
    s = sock(src); t0 = time.perf_counter(); k = 0
    rate = n_sensors * hz; pad = b"s" * max(0, payload - SENS.size)
    while time.perf_counter() - t0 < seconds:
        sid = sid0 + k % n_sensors
        s.sendto(SENS.pack(3, sid, k // n_sensors, time.time()) + pad, (dst, port))
        k += 1
        sleep_until(t0 + k / rate)
    print(f"sensors updates={k}")

if __name__ == "__main__":
    role, src, dst, port, seconds = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5])
    a = sys.argv[6:]
    if role == "control":
        control(src, dst, port, seconds, float(a[0]), int(a[1]))
    elif role == "camera":
        camera(src, dst, port, seconds, float(a[0]), float(a[1]), int(a[2]))
    elif role == "sensors":
        sensors(src, dst, port, seconds, int(a[0]), float(a[1]), int(a[2]), int(a[3]) if len(a) > 3 else 0)
    else:
        raise SystemExit(f"unknown role {role}")
