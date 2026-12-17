"""Topology runner: hosts, switches, a router, links, ARP, a simple firewall and the packet carrier.

Everything is synchronous and deterministic (seeded). net.now is the simulated clock in ms.
This is a stand-in for the real router/switch/firewall logic by Ayla and Person 1: they can replace
Router/Switch/Firewall, as long as events keep using the formats in docs/PERSON3_README.md.
"""
import ipaddress
import random
from collections import deque

from packetlab.simulation.events import EventLog
from packetlab.simulation.faults import FaultInjector, key
from packetlab.simulation.packets import Packet, BROADCAST_MAC


class Firewall:
    """First-match rules on source, destination, protocol and port. Default: allow."""

    def __init__(self):
        self.rules = []

    def add_rule(self, action, src="any", dst="any", proto="any", dport="any"):
        rule = {"action": action, "src": src, "dst": dst, "proto": proto, "dport": dport}
        self.rules.append(rule)
        return rule

    @staticmethod
    def _in(ip, cidr):
        return cidr == "any" or ipaddress.ip_address(ip) in ipaddress.ip_network(cidr, strict=False)

    def evaluate(self, pkt):
        for r in self.rules:
            if (self._in(pkt.src_ip, r["src"]) and self._in(pkt.dst_ip, r["dst"])
                    and r["proto"] in ("any", pkt.proto) and r["dport"] in ("any", pkt.dport)):
                return r["action"], r
        return "allow", None


class Node:
    kind = "node"

    def __init__(self, name):
        self.name = name


class Host(Node):
    kind = "host"

    def __init__(self, name, ip, prefix, mac, gateway=None):
        super().__init__(name)
        self.ip, self.prefix, self.mac, self.gateway = ip, prefix, mac, gateway
        self.services = {}      # (proto, port) -> handler(pkt, host, net) -> [reply packets]
        self.inbox = []         # packets that no service wanted (replies for client programs)
        self.arp_cache = {}
        self.resolver = None    # filled by apps.py
        self.isn = 1000

    def receive(self, pkt, net):
        if pkt.proto == "UDP":
            handler = self.services.get(("UDP", pkt.dport))
            if handler:
                return handler(pkt, self, net)
            self.inbox.append(pkt)
            return []
        handler = self.services.get(("TCP", pkt.dport))
        if "S" in pkt.flags and "A" not in pkt.flags:                    # incoming SYN
            if handler:
                return [pkt.reply_to("SA", seq=self.isn, ack=pkt.seq + 1)]
            net.log.emit(net.now, "refused", self.name, pkt, status="refused",
                         detail=f"port {pkt.dport} closed, sending RST")
            return [pkt.reply_to("RA", seq=0, ack=pkt.seq + 1)]
        if handler is None:
            self.inbox.append(pkt)                                         # reply for a local client
            return []
        if "F" in pkt.flags:
            return [pkt.reply_to("FA", seq=self.isn + 1, ack=pkt.seq + 1)]
        if pkt.payload:
            return handler(pkt, self, net)
        return []                                                          # bare ACK


class Switch(Node):
    kind = "switch"

    def __init__(self, name):
        super().__init__(name)
        self.mac_table = {}


class Router(Node):
    kind = "router"

    def __init__(self, name, ifaces):
        super().__init__(name)
        self.ifaces = [(ipaddress.ip_interface(i), m) for i, m in ifaces.items()]
        self.arp_cache = {}
        self.firewall = Firewall()

    def iface_for(self, ip):
        addr = ipaddress.ip_address(ip)
        for iface, mac in self.ifaces:
            if addr in iface.network:
                return iface, mac
        return None, None


class Network:
    def __init__(self, seed=1, tap=None):
        self.nodes, self.links, self.adj = {}, {}, {}
        self.log = EventLog()
        self.faults = FaultInjector(seed)
        self.rng = random.Random(seed)
        self.now = 0.0
        self.captures = []
        self.tap = tap                  # node name where the "Wireshark" capture is taken; None = at sender
        self.ip_owner, self.ip_mac = {}, {}
        self._port = 49151

    # ---- building the topology ----
    def _add(self, node):
        self.nodes[node.name] = node
        self.adj.setdefault(node.name, [])
        return node

    def add_host(self, name, ip, mac, prefix=24, gateway=None):
        h = self._add(Host(name, ip, prefix, mac, gateway))
        self.ip_owner[ip], self.ip_mac[ip] = name, mac
        return h

    def add_switch(self, name):
        return self._add(Switch(name))

    def add_router(self, name, ifaces):
        r = self._add(Router(name, ifaces))
        for iface, mac in r.ifaces:
            self.ip_owner[str(iface.ip)], self.ip_mac[str(iface.ip)] = name, mac
        return r

    def connect(self, a, b, latency_ms=1.0):
        self.links[key(a, b)] = latency_ms
        self.adj[a].append(b)
        self.adj[b].append(a)

    # ---- helpers ----
    def advance(self, ms):
        self.now += ms

    def next_port(self):
        self._port += 1
        return self._port

    def mark(self, text):
        return self.log.emit(self.now, "marker", "lab", detail=text)

    def inject(self, fault, *args):
        """Fault injector with logging, e.g. net.inject('loss', 0.2, 'sw1', 'r1')."""
        getattr(self.faults, {"loss": "set_loss", "corrupt": "set_corruption", "delay": "set_delay",
                              "down": "link_down", "up": "link_up"}[fault])(*args)
        self.log.emit(self.now, "fault", "lab", detail=f"{fault} {args}")

    def path(self, src, dst):
        prev, q = {src: None}, deque([src])
        while q:
            n = q.popleft()
            if n == dst:
                break
            for m in self.adj[n]:
                if m not in prev:
                    prev[m] = n
                    q.append(m)
        if dst not in prev:
            return None
        out, n = [], dst
        while n is not None:
            out.append(n)
            n = prev[n]
        return out[::-1]

    def _capture(self, node_name, pkt):
        if self.tap == node_name:
            self.captures.append((self.now, pkt.copy()))

    # ---- ARP ----
    def _learn(self, sw, port, frame):
        if sw.mac_table.get(frame.src_mac) != port:
            sw.mac_table[frame.src_mac] = port
            self.log.emit(self.now, "mac_learn", sw.name, frame,
                          detail=f"{frame.src_mac} on port to {port}")

    def _arp(self, host, target_ip):
        if host.kind == "router":
            iface, src_mac = host.iface_for(target_ip)
            if not iface:
                return False
            src_ip = str(iface.ip)
        else:
            src_ip, src_mac = host.ip, host.mac
        req = Packet(src_ip, target_ip, "ARP", flags="request",
                     src_mac=src_mac, dst_mac=BROADCAST_MAC)
        self.log.emit(self.now, "arp_request", host.name, req, detail=f"who has {target_ip}?")
        # Each lab LAN is a single switch. Only the addressed peer replies.
        peer = None
        for name in self.adj[host.name]:
            sw = self.nodes[name]
            if sw.kind != "switch":
                continue
            if host.kind == "router" and not any(
                    self.nodes[n].kind == "host" and ipaddress.ip_address(self.nodes[n].ip) in iface.network
                    for n in self.adj[name]):
                continue
            if self.tap in (None, name):
                self.captures.append((self.now, req.copy()))
            self._learn(sw, host.name, req)
            for port in self.adj[name]:
                if port == host.name:
                    continue
                candidate = self.nodes[port]
                if candidate.kind == "host" and candidate.ip == target_ip:
                    peer, mac = candidate, candidate.mac
                elif candidate.kind == "router":
                    for local, addr in candidate.ifaces:
                        if str(local.ip) == target_ip and ipaddress.ip_address(src_ip) in local.network:
                            peer, mac = candidate, addr
            if peer:
                break
        self.advance(0.5)
        if not peer:
            self.log.emit(self.now, "drop", host.name, req, status="arp_failed", detail="no ARP answer")
            return False
        peer.arp_cache[src_ip] = src_mac
        rep = Packet(target_ip, src_ip, "ARP", flags="reply", src_mac=mac, dst_mac=src_mac)
        self.log.emit(self.now, "arp_reply", peer.name, rep, detail=f"{target_ip} is at {mac}")
        self._learn(sw, peer.name, rep)
        if self.tap in (None, sw.name):
            self.captures.append((self.now, rep.copy()))
        host.arp_cache[target_ip] = mac
        return True

    def _tap_arp(self, host, pkt):
        near = self.adj[host.name][0] if self.adj[host.name] else None
        if self.tap in (None, near):
            self.captures.append((self.now, pkt.copy()))

    def forge_arp(self, attacker, claimed_ip, victims=()):
        """ARP spoofing demo: attacker claims claimed_ip; victims' caches are poisoned."""
        a = self.nodes[attacker]
        pkt = Packet(claimed_ip, claimed_ip, "ARP", flags="reply", src_mac=a.mac, dst_mac=BROADCAST_MAC)
        self.log.emit(self.now, "arp_reply", attacker, pkt, status="forged",
                      detail=f"{claimed_ip} is at {a.mac} (unsolicited)")
        self._tap_arp(a, pkt)
        for v in victims:
            self.nodes[v].arp_cache[claimed_ip] = a.mac

    # ---- sending ----
    def send(self, origin, pkt):
        """Transmit pkt from host `origin`. Returns True if it reached the destination host."""
        host = self.nodes[origin]
        pkt = pkt.copy()
        pkt.src_mac = host.mac
        same = ipaddress.ip_address(pkt.dst_ip) in ipaddress.ip_network(f"{host.ip}/{host.prefix}", strict=False)
        next_hop = pkt.dst_ip if same else host.gateway
        if next_hop is None:
            self.log.emit(self.now, "drop", origin, pkt, status="no_route", detail="no gateway")
            return False
        if next_hop not in host.arp_cache and not self._arp(host, next_hop):
            return False
        pkt.dst_mac = host.arp_cache[next_hop]
        pkt.seal()
        self.log.emit(self.now, "tx", origin, pkt, src_name=origin,
                      dst_name=self.ip_owner.get(pkt.dst_ip, ""))
        if self.tap is None:
            self.captures.append((self.now, pkt.copy()))
        dest = self.ip_owner.get(pkt.dst_ip)
        route = self.path(origin, dest) if dest else None
        if not route:
            self.log.emit(self.now, "drop", origin, pkt, status="no_route", detail="destination unreachable")
            return False
        return self._carry(route, pkt)

    def _carry(self, route, pkt):
        for i in range(1, len(route)):
            a, b = route[i - 1], route[i]
            lk = key(a, b)
            verdict, pkt = self.faults.apply(lk, pkt)
            if verdict in ("lost", "link_down"):
                self.log.emit(self.now, "drop", a, pkt, status=verdict, detail=f"{a}->{b} {verdict}")
                return False
            self.advance(self.links[lk] + self.faults.extra_delay(lk))
            node = self.nodes[b]
            self._capture(b, pkt)
            if node.kind == "switch":
                self._learn(node, a, pkt)
                port = node.mac_table.get(pkt.dst_mac)
                # Track the accepted copy along this lab's selected path.
                if port is None:
                    ports = [n for n in self.adj[b] if n != a]
                    detail = "unknown unicast flood to " + ", ".join(ports)
                else:
                    ports = [port] if port != a else []
                    detail = f"switch forwards to {port}"
                self.log.emit(self.now, "hop", b, pkt, detail=detail)
                if route[i + 1] not in ports:
                    self.log.emit(self.now, "drop", b, pkt, status="filtered", detail="wrong output port")
                    return False
            elif node.kind == "router":
                pkt.ttl -= 1
                if pkt.ttl <= 0:
                    self.log.emit(self.now, "drop", b, pkt, status="ttl_expired", detail="TTL reached 0")
                    return False
                action, rule = node.firewall.evaluate(pkt)
                if action == "deny":
                    self.log.emit(self.now, "firewall_block", b, pkt, status="blocked",
                                  detail=f"denied by rule {rule}")
                    return False
                iface, mac = node.iface_for(pkt.dst_ip)
                if not mac:
                    self.log.emit(self.now, "drop", b, pkt, status="no_route", detail="no connected subnet")
                    return False
                if pkt.dst_ip not in node.arp_cache and not self._arp(node, pkt.dst_ip):
                    return False
                pkt.src_mac, pkt.dst_mac = mac, node.arp_cache[pkt.dst_ip]
                self.log.emit(self.now, "hop", b, pkt, detail=f"router forwards, TTL now {pkt.ttl}")
            else:
                if not pkt.valid():
                    self.log.emit(self.now, "drop", b, pkt, status="bad_checksum",
                                  detail="checksum mismatch, packet discarded")
                    return False
                self.log.emit(self.now, "rx", b, pkt)
                for reply in node.receive(pkt, self):
                    self.send(b, reply)
                return True
        return False
