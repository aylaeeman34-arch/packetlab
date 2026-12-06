"""Packet model + wire-format builders (Ethernet / ARP / IPv4 / TCP / UDP).

DRAFT of the shared format for week 1. The Packet dataclass is what every module
passes around; build_frame() turns it into real bytes so PCAP files open in Wireshark.
"""
import itertools
import struct
import zlib
from dataclasses import dataclass, field, replace

_pid = itertools.count(1)
BROADCAST_MAC = "ff:ff:ff:ff:ff:ff"
TCP_FLAGS = {"F": 0x01, "S": 0x02, "R": 0x04, "P": 0x08, "A": 0x10}


def ip_to_bytes(ip):
    return bytes(int(x) for x in ip.split("."))


def mac_to_bytes(mac):
    return bytes(int(x, 16) for x in mac.split(":"))


def inet_checksum(data):
    """Standard 16-bit one's-complement Internet checksum."""
    if len(data) % 2:
        data += b"\x00"
    total = sum(struct.unpack(f"!{len(data) // 2}H", data))
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return (~total) & 0xFFFF


@dataclass
class Packet:
    src_ip: str
    dst_ip: str
    proto: str                      # "TCP", "UDP" or "ARP"
    sport: int = 0
    dport: int = 0
    flags: str = ""                 # TCP: letters from FSRPA. ARP: "request"/"reply"
    seq: int = 0
    ack: int = 0
    payload: bytes = b""
    ttl: int = 64
    src_mac: str = ""
    dst_mac: str = ""
    checksum: int = 0               # end-to-end check (like the TCP/UDP checksum)
    pid: int = field(default_factory=lambda: next(_pid))

    def _digest(self):
        head = (f"{self.src_ip}|{self.dst_ip}|{self.proto}|{self.sport}|{self.dport}|"
                f"{self.flags}|{self.seq}|{self.ack}").encode()
        return zlib.crc32(head + self.payload)

    def seal(self):
        self.checksum = self._digest()
        return self

    def valid(self):
        return self.checksum == self._digest()

    def size(self):
        if self.proto == "ARP":
            return 14 + 28
        return 14 + 20 + (20 if self.proto == "TCP" else 8) + len(self.payload)

    def copy(self):
        return replace(self)

    def reply_to(self, flags="", payload=b"", seq=0, ack=0, proto=None):
        return Packet(self.dst_ip, self.src_ip, proto or self.proto, self.dport, self.sport,
                      flags, seq, ack, payload)


def build_frame(p):
    """Return the Ethernet frame bytes for a Packet (checksums computed properly)."""
    eth = mac_to_bytes(p.dst_mac or BROADCAST_MAC) + mac_to_bytes(p.src_mac or "00:00:00:00:00:00")
    if p.proto == "ARP":
        op = 1 if p.flags == "request" else 2
        target_mac = "00:00:00:00:00:00" if op == 1 else (p.dst_mac or "00:00:00:00:00:00")
        arp = (struct.pack("!HHBBH", 1, 0x0800, 6, 4, op) + mac_to_bytes(p.src_mac or "00:00:00:00:00:00")
               + ip_to_bytes(p.src_ip) + mac_to_bytes(target_mac) + ip_to_bytes(p.dst_ip))
        return eth + b"\x08\x06" + arp
    if p.proto == "TCP":
        flags = sum(TCP_FLAGS[c] for c in p.flags)
        seg = struct.pack("!HHIIBBHHH", p.sport, p.dport, p.seq & 0xFFFFFFFF, p.ack & 0xFFFFFFFF,
                          5 << 4, flags, 65535, 0, 0) + p.payload
        proto_num, cs_off = 6, 16
    else:
        seg = struct.pack("!HHHH", p.sport, p.dport, 8 + len(p.payload), 0) + p.payload
        proto_num, cs_off = 17, 6
    pseudo = ip_to_bytes(p.src_ip) + ip_to_bytes(p.dst_ip) + struct.pack("!BBH", 0, proto_num, len(seg))
    cs = inet_checksum(pseudo + seg) or (0xFFFF if proto_num == 17 else 0)
    seg = seg[:cs_off] + struct.pack("!H", cs) + seg[cs_off + 2:]
    ip_hdr = struct.pack("!BBHHHBBH", 0x45, 0, 20 + len(seg), p.pid & 0xFFFF, 0x4000, p.ttl, proto_num, 0) \
        + ip_to_bytes(p.src_ip) + ip_to_bytes(p.dst_ip)
    ip_hdr = ip_hdr[:10] + struct.pack("!H", inet_checksum(ip_hdr)) + ip_hdr[12:]
    return eth + b"\x08\x00" + ip_hdr + seg
