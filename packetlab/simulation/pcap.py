"""PCAP export (opens in Wireshark) plus a tiny reader used by the tests."""
import struct
from packetlab.simulation.packets import build_frame

EPOCH = 1_700_000_000          # fixed base so exports are reproducible
MAGIC = 0xA1B2C3D4


def write_pcap(path, captures):
    """captures: list of (t_ms, Packet). Writes Ethernet (linktype 1) frames."""
    with open(path, "wb") as f:
        f.write(struct.pack("<IHHiIII", MAGIC, 2, 4, 0, 0, 65535, 1))
        for t_ms, pkt in captures:
            data = build_frame(pkt)
            sec = EPOCH + int(t_ms // 1000)
            usec = int((t_ms % 1000) * 1000)
            f.write(struct.pack("<IIII", sec, usec, len(data), len(data)))
            f.write(data)
    return len(captures)


def read_pcap(path):
    out = []
    with open(path, "rb") as f:
        magic, _, _, _, _, _, link = struct.unpack("<IHHiIII", f.read(24))
        assert magic == MAGIC and link == 1
        while True:
            hdr = f.read(16)
            if len(hdr) < 16:
                break
            sec, usec, caplen, _ = struct.unpack("<IIII", hdr)
            out.append((sec - EPOCH + usec / 1e6, f.read(caplen)))
    return out
