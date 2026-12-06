"""DNS: real wire format (so Wireshark decodes it), an authoritative server and a caching resolver."""
import struct
from packetlab.simulation.packets import Packet


def encode_name(name):
    return b"".join(bytes([len(p)]) + p.encode() for p in name.rstrip(".").split(".")) + b"\x00"


def build_query(txid, name):
    return struct.pack("!HHHHHH", txid, 0x0100, 1, 0, 0, 0) + encode_name(name) + struct.pack("!HH", 1, 1)


def build_response(txid, name, ip, ttl=300):
    rcode = 0 if ip else 3                       # 3 = NXDOMAIN
    msg = struct.pack("!HHHHHH", txid, 0x8180 | rcode, 1, 1 if ip else 0, 0, 0)
    msg += encode_name(name) + struct.pack("!HH", 1, 1)
    if ip:
        msg += b"\xc0\x0c" + struct.pack("!HHIH", 1, 1, ttl, 4) + bytes(int(x) for x in ip.split("."))
    return msg


def _read_name(data, off):
    labels, jumped, end = [], False, off
    while True:
        n = data[off]
        if n == 0:
            off += 1
            break
        if n & 0xC0 == 0xC0:
            ptr = ((n & 0x3F) << 8) | data[off + 1]
            if not jumped:
                end = off + 2
            off, jumped = ptr, True
            continue
        labels.append(data[off + 1:off + 1 + n].decode())
        off += 1 + n
    return ".".join(labels), (end if jumped else off)


def parse_message(data):
    txid, flags, qd, an, _, _ = struct.unpack("!HHHHHH", data[:12])
    qname, off = _read_name(data, 12)
    off += 4
    answers = []
    for _ in range(an):
        _, off = _read_name(data, off)
        rtype, _, ttl, rdlen = struct.unpack("!HHIH", data[off:off + 10])
        off += 10
        if rtype == 1 and rdlen == 4:
            answers.append((".".join(str(b) for b in data[off:off + 4]), ttl))
        off += rdlen
    return {"txid": txid, "response": bool(flags & 0x8000), "rcode": flags & 0xF,
            "qname": qname, "answers": answers}


class DNSServer:
    """Authoritative server for the lab's zone. Install on a Host with install(host)."""

    def __init__(self, records, ttl=300):
        self.records, self.ttl = {k.lower(): v for k, v in records.items()}, ttl

    def install(self, host):
        host.services[("UDP", 53)] = self.handle
        return self

    def handle(self, pkt, host, net):
        q = parse_message(pkt.payload)
        ip = self.records.get(q["qname"].lower())
        net.log.emit(net.now, "dns_query", host.name, pkt, status="ok" if ip else "nxdomain",
                     detail=f"{q['qname']} -> {ip or 'NXDOMAIN'}")
        return [pkt.reply_to(payload=build_response(q["txid"], q["qname"], ip, self.ttl))]


class Resolver:
    """Client-side resolver with a TTL cache and retries (retries matter once packet loss is on)."""

    def __init__(self):
        self.cache = {}

    def resolve(self, net, client, name, dns_ip, retries=3, timeout_ms=200):
        from packetlab.application_layer.apps import exchange              # local import avoids a cycle
        host = net.nodes[client]
        hit = self.cache.get(name)
        if hit and hit[1] > net.now:
            net.log.emit(net.now, "dns_cache_hit", client, detail=f"{name} = {hit[0]} (cached)")
            return hit[0]
        txid = net.rng.randrange(1, 65535)
        sport = net.next_port()
        query = Packet(host.ip, dns_ip, "UDP", sport, 53, payload=build_query(txid, name))
        reply = exchange(net, client, query,
                         lambda p: p.proto == "UDP" and p.sport == 53 and p.dport == sport,
                         retries, timeout_ms)
        if reply is None:
            return None
        msg = parse_message(reply.payload)
        if msg["rcode"] != 0 or not msg["answers"]:
            net.log.emit(net.now, "dns_answer", client, status="nxdomain", detail=f"{name} does not exist")
            return None
        ip, ttl = msg["answers"][0]
        self.cache[name] = (ip, net.now + ttl * 1000)
        net.log.emit(net.now, "dns_answer", client, detail=f"{name} = {ip} (ttl {ttl}s)")
        return ip
