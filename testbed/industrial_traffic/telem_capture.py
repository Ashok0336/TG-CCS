#!/usr/bin/env python3
"""Per-packet telemetry tap (runs inside a container's network namespace).

  telem_capture.py <iface> <point> <seconds> <out.jsonl|-> [--gtp] [--dir in|out|any]
  (out "-" streams line-buffered records to stdout, for the live controller)

Captures packets of the industrial services (UDP dst ports 5201-5203) on <iface> with
kernel receive timestamps (SO_TIMESTAMPNS), extracts the message key from the payload
header written by gen.py, and writes one compact record per packet:
  [kernel_ts, kind, k1, k2]      kind 1=control (seq), 2=camera (frame, frag), 3=sensors (sensor, seq)
With --gtp, packets are GTP-U (UDP 2152) and the inner IP packet is parsed (N3 capture).
Only standard-library Python is used, so it runs in the UE, UPF and Ext-DN containers.
"""
import argparse, json, socket, struct, sys, time

ETH_P_ALL = 0x0003
SO_TIMESTAMPNS = 35
PORTS = {5201, 5202, 5203}
PACKET_OUTGOING = 4

def parse_ip(buf, off):
    """Return (dst_port, payload_offset) of a UDP-in-IPv4 packet at buf[off:], else None."""
    if len(buf) < off + 28 or (buf[off] >> 4) != 4:
        return None
    ihl = (buf[off] & 0x0F) * 4
    if buf[off + 9] != 17:  # UDP
        return None
    u = off + ihl
    dport = struct.unpack_from("!H", buf, u + 2)[0]
    return dport, u + 8

def gtp_inner(buf, off):
    """Given a GTP-U header at buf[off:], return the offset of the inner IP packet, else None."""
    if len(buf) < off + 8:
        return None
    flags, mtype = buf[off], buf[off + 1]
    if mtype != 0xFF:  # G-PDU only
        return None
    p = off + 8
    if flags & 0x07:  # E, S or PN present -> 4 more bytes (seq, N-PDU, next ext type)
        if len(buf) < p + 4:
            return None
        nxt = buf[p + 3]
        p += 4
        while nxt != 0:  # extension headers: length in 4-byte units, last byte = next type
            if len(buf) <= p:
                return None
            ln = buf[p] * 4
            if ln == 0 or len(buf) < p + ln:
                return None
            nxt = buf[p + ln - 1]
            p += ln
    return p

def key_from_payload(buf, p):
    kind = buf[p] if len(buf) > p else 0
    try:
        if kind == 1:
            _, seq = struct.unpack_from("!BQ", buf, p)
            return [1, seq, 0]
        if kind == 2:
            _, fr, frag = struct.unpack_from("!BQH", buf, p)
            return [2, fr, frag]
        if kind == 3:
            _, sid, seq = struct.unpack_from("!BIQ", buf, p)
            return [3, sid, seq]
    except struct.error:
        return None
    return None

def extract(buf, link_offset, gtp):
    r = parse_ip(buf, link_offset)
    if r is None:
        return None
    dport, p = r
    if gtp:
        if dport != 2152:
            return None
        inner = gtp_inner(buf, p)
        if inner is None:
            return None
        r = parse_ip(buf, inner)
        if r is None:
            return None
        dport, p = r
    if dport not in PORTS:
        return None
    return key_from_payload(buf, p)

def link_offset_for(iface):
    # tun/point-to-point interfaces carry raw IP; Ethernet-like ones carry a 14-byte header
    try:
        with open(f"/sys/class/net/{iface}/type") as f:
            arphrd = int(f.read().strip())
    except OSError:
        arphrd = 1
    return 0 if arphrd in (65534, 776) else 14   # ARPHRD_NONE (tun), ARPHRD_SIT

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("iface"); ap.add_argument("point"); ap.add_argument("seconds", type=float); ap.add_argument("out")
    ap.add_argument("--gtp", action="store_true"); ap.add_argument("--dir", default="any", choices=["in", "out", "any"])
    a = ap.parse_args()
    s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(ETH_P_ALL))
    s.bind((a.iface, 0))
    s.setsockopt(socket.SOL_SOCKET, SO_TIMESTAMPNS, 1)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 32 << 20)
    s.settimeout(0.5)
    off = link_offset_for(a.iface)
    end = time.time() + a.seconds
    n_seen = n_kept = 0
    f = sys.stdout if a.out == "-" else open(a.out, "w")
    if a.out == "-":
        sys.stdout.reconfigure(line_buffering=True)
    with f:
        f.write(json.dumps({"point": a.point, "iface": a.iface, "gtp": a.gtp, "dir": a.dir, "link_offset": off}) + "\n")
        while time.time() < end:
            try:
                data, anc, _flags, addr = s.recvmsg(4096, socket.CMSG_SPACE(16))
            except socket.timeout:
                continue
            n_seen += 1
            pkttype = addr[2]
            if a.dir == "out" and pkttype != PACKET_OUTGOING:
                continue
            if a.dir == "in" and pkttype == PACKET_OUTGOING:
                continue
            key = extract(data, off, a.gtp)
            if key is None:
                continue
            ts = None
            for lvl, typ, cdata in anc:
                if lvl == socket.SOL_SOCKET and typ == SO_TIMESTAMPNS:
                    sec, nsec = struct.unpack("qq", cdata[:16]); ts = sec + nsec / 1e9
            if ts is None:
                ts = time.time()
            f.write(json.dumps([round(ts, 6)] + key) + "\n")
            n_kept += 1
    if a.out != "-":
        print(json.dumps({"point": a.point, "seen": n_seen, "kept": n_kept}))

if __name__ == "__main__":
    main()
