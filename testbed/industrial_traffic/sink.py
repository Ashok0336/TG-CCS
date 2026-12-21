#!/usr/bin/env python3
"""Measurement sink (runs in the Ext-DN). Records raw arrivals for every industrial service.

  sink.py <seconds> <out.json> <port,port,...>

Raw records (all times relative to sink start, seconds; delays in ms):
  control: [arrival, seq, delay_ms]
  camera:  [arrival, frame, frag, n_frags, frame_gen_rel]
  sensors: [arrival, sensor_id, seq, gen_rel]
Metrics are computed offline by metrics.py, so the sampling schedule is identical for every mode.
"""
import json, selectors, socket, struct, sys, time

CTRL = struct.Struct("!BQd"); CAM = struct.Struct("!BQHHd"); SENS = struct.Struct("!BIQd")

def main(seconds, out, ports):
    sel = selectors.DefaultSelector()
    for p in ports:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 16 << 20)
        s.bind(("0.0.0.0", p)); s.setblocking(False)
        sel.register(s, selectors.EVENT_READ, p)
    t0 = time.time()
    rec = {"control": [], "camera": [], "sensors": []}
    while time.time() - t0 < seconds:
        for key, _ in sel.select(timeout=0.05):
            while True:
                try:
                    d = key.fileobj.recv(2048)
                except BlockingIOError:
                    break
                now = time.time(); kind = d[0]
                if kind == 1:
                    _, seq, g = CTRL.unpack_from(d)
                    rec["control"].append([round(now - t0, 4), seq, round((now - g) * 1000, 3), round(g - t0, 5)])
                elif kind == 2:
                    _, fr, i, n, g = CAM.unpack_from(d)
                    rec["camera"].append([round(now - t0, 4), fr, i, n, round(g - t0, 4)])
                elif kind == 3:
                    _, sid, seq, g = SENS.unpack_from(d)
                    rec["sensors"].append([round(now - t0, 4), sid, seq, round(g - t0, 4)])
    json.dump(rec, open(out, "w"))

if __name__ == "__main__":
    main(float(sys.argv[1]), sys.argv[2], [int(p) for p in sys.argv[3].split(",")])
