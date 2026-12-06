# journey.py - Packet Journey module (all layers). Same shared format as subnet_planner.py.
import struct
import zlib
from urllib.parse import urlparse

from packetlab.application_layer.httpsrv import build_request
from packetlab.simulation.packets import Packet, build_frame

MODULE = {
    "name": "Packet Journey",
    "layer": "All layers",
    "explanation": (
        "Follow one web request. The browser's HTTP message is wrapped in a TCP segment, then an IP packet, "
        "then an Ethernet frame (encapsulation). Switches read the MAC address, the router reads the IP "
        "address and lowers the TTL, and the server unwraps each layer in the reverse order."),
    "inputs": [{"name": "url", "label": "URL", "default": "http://www.netforge.lab/index.html"}],
    "quiz": [{"q": "Which header does a router change when forwarding a packet?",
              "options": ["TTL in the IP header", "TCP sequence number", "HTTP method", "Server port"],
              "answer": 0}],
}


def _hex(b):
    return " ".join(f"{x:02x}" for x in b)


def run(inputs):
    u = urlparse(inputs["url"] if "://" in inputs["url"] else "http://" + inputs["url"])
    name, path = u.hostname, u.path or "/"
    client_ip, server_ip = "10.0.1.10", "10.0.2.80"
    http = build_request(name, path)
    pkt = Packet(client_ip, server_ip, "TCP", 49153, 80, "PA", seq=5001, ack=1001, payload=http,
                 src_mac="02:00:00:00:01:10", dst_mac="02:00:00:00:00:01")
    frame = build_frame(pkt)
    eth, ip, tcp = frame[:14], frame[14:34], frame[34:54]
    sp, dp, seq, ack, _, fl, win, cs, _ = struct.unpack("!HHIIBBHHH", tcp)
    ttl, proto, ipcs = ip[8], ip[9], struct.unpack("!H", ip[10:12])[0]
    fcs = zlib.crc32(frame) & 0xFFFFFFFF
    steps = [
        {"layer": "Application", "title": "The browser writes an HTTP request",
         "detail": http.decode().replace("\r\n", "\n").strip() + f"\n({len(http)} bytes). First DNS turns "
                   f"{name} into {server_ip} (UDP port 53)."},
        {"layer": "Transport", "title": "TCP wraps it in a segment",
         "detail": f"source port {sp} -> destination port {dp}, seq {seq}, ack {ack}, flags PSH+ACK, "
                   f"window {win}, checksum 0x{cs:04x}\nheader (20 bytes): {_hex(tcp)}"},
        {"layer": "Network", "title": "IP wraps the segment in a packet",
         "detail": f"{client_ip} -> {server_ip}, protocol {proto} (TCP), TTL {ttl}, header checksum 0x{ipcs:04x}\n"
                   f"header (20 bytes): {_hex(ip)}"},
        {"layer": "Link", "title": "Ethernet wraps the packet in a frame",
         "detail": f"destination MAC {pkt.dst_mac} (the router, because the server is on another subnet), "
                   f"source MAC {pkt.src_mac}, type 0x0800 (IPv4)\nheader (14 bytes): {_hex(eth)}\n"
                   f"CRC-32 over the frame: 0x{fcs:08x}"},
        {"layer": "Physical", "title": "The frame becomes bits on the wire",
         "detail": f"{len(frame)} bytes total. First 4 bytes: {' '.join(format(b, '08b') for b in frame[:4])}"},
        {"layer": "Link", "title": "The switch looks only at the MAC address",
         "detail": f"It learns that {pkt.src_mac} is on the port toward alice, then forwards the frame toward "
                   f"the router."},
        {"layer": "Network", "title": "The router looks at the IP address",
         "detail": f"Longest-prefix match: 10.0.2.0/24 -> out of the interface facing the server. "
                   f"TTL {ttl} -> {ttl - 1}. New MAC header: source = router, destination = web server."},
        {"layer": "Transport", "title": "The server unwraps frame, packet and segment",
         "detail": "Frame checked (CRC), IP header read, TCP delivers the data to the program listening "
                   "on port 80."},
        {"layer": "Application", "title": "The HTTP server answers",
         "detail": "HTTP/1.1 200 OK + page. The reply travels back through the same layers in reverse."},
    ]
    result = {"url": inputs["url"], "frame_bytes": len(frame), "payload_bytes": len(http),
              "overhead_bytes": len(frame) - len(http), "ttl_after_router": ttl - 1}
    return {"steps": steps, "result": result}


if __name__ == "__main__":
    out = run({"url": MODULE["inputs"][0]["default"]})
    for i, s in enumerate(out["steps"], 1):
        print(f"Step {i} [{s['layer']}]: {s['title']}\n{s['detail']}\n")
    print(out["result"])
