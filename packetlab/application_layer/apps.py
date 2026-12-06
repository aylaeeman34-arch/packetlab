"""Client-side programs: web request (DNS + TCP + HTTP), and the attacker's test traffic."""
from urllib.parse import urlparse

from packetlab.application_layer.dnssrv import Resolver
from packetlab.application_layer.httpsrv import build_request, parse_response
from packetlab.simulation.packets import Packet


def _take(host, match):
    for i, p in enumerate(host.inbox):
        if match(p):
            return host.inbox.pop(i)
    return None


def exchange(net, client, pkt, match, retries=3, timeout_ms=200):
    """Send pkt, wait for a reply matching `match`; resend after a timeout (logged as 'retry')."""
    host = net.nodes[client]
    for attempt in range(retries + 1):
        net.send(client, pkt)
        reply = _take(host, match)
        if reply:
            return reply
        net.advance(timeout_ms)
        if attempt < retries:
            net.log.emit(net.now, "retry", client, pkt, status="timeout",
                         detail=f"no reply, resend {attempt + 1}/{retries}")
    return None


def web_request(net, client, url, dns_ip, retries=3, timeout_ms=200):
    """The whole chain: DNS -> TCP handshake -> HTTP GET -> TCP close. Returns a result dict."""
    u = urlparse(url if "://" in url else "http://" + url)
    name, path, port = u.hostname, u.path or "/", u.port or 80
    host = net.nodes[client]
    host.resolver = host.resolver or Resolver()
    t0 = net.now
    res = {"url": url, "ok": False, "ip": None, "status": None, "body": b"", "error": None}
    net.log.emit(net.now, "http_start", client, detail=f"user opens {url}")

    def finish(err=None):
        res["error"], res["elapsed_ms"] = err, round(net.now - t0, 2)
        res["ok"] = err is None
        return res

    ip = host.resolver.resolve(net, client, name, dns_ip, retries, timeout_ms)
    if ip is None:
        return finish("dns_failed")
    res["ip"] = ip
    sport, isn = net.next_port(), net.rng.randrange(1000, 100000)
    syn = Packet(host.ip, ip, "TCP", sport, port, "S", seq=isn)
    synack = exchange(net, client, syn, lambda p: p.proto == "TCP" and p.sport == port
                      and p.dport == sport and p.flags in ("SA", "RA"), retries, timeout_ms)
    if synack is None:
        return finish("connect_timeout")
    if synack.flags == "RA":
        return finish("connection_refused")
    net.send(client, Packet(host.ip, ip, "TCP", sport, port, "A", seq=isn + 1, ack=synack.seq + 1))
    req = Packet(host.ip, ip, "TCP", sport, port, "PA", seq=isn + 1, ack=synack.seq + 1,
                 payload=build_request(name, path))
    for attempt in range(retries + 1):
        net.send(client, req)
        segs = []
        while True:
            p = _take(host, lambda p: p.proto == "TCP" and p.sport == port and p.dport == sport and p.payload)
            if not p:
                break
            segs.append(p)
        parsed = parse_response(b"".join(s.payload for s in sorted(segs, key=lambda s: s.seq)))
        if parsed:
            res["status"], _, res["body"] = parsed
            break
        net.advance(timeout_ms)
        if attempt < retries:
            net.log.emit(net.now, "retry", client, req, status="timeout",
                         detail=f"incomplete response, resend {attempt + 1}/{retries}")
    else:
        return finish("http_timeout")
    fin = Packet(host.ip, ip, "TCP", sport, port, "FA", seq=isn + 1 + len(req.payload), ack=synack.seq + 1)
    net.send(client, fin)
    _take(host, lambda p: p.sport == port and p.dport == sport and "F" in p.flags)
    net.send(client, Packet(host.ip, ip, "TCP", sport, port, "A", seq=fin.seq + 1, ack=synack.seq + 2))
    net.log.emit(net.now, "http_done", client, detail=f"{res['status']} from {name} in {net.now - t0:.1f} ms")
    return finish()


def port_scan(net, attacker, target_ip, ports, gap_ms=5):
    """Controlled SYN scan inside the virtual network. Returns {port: open|closed|filtered}."""
    host = net.nodes[attacker]
    net.log.emit(net.now, "attack_start", attacker, detail=f"port scan of {target_ip}, {len(ports)} ports")
    result = {}
    for port in ports:
        sport = net.next_port()
        net.send(attacker, Packet(host.ip, target_ip, "TCP", sport, port, "S", seq=net.rng.randrange(1000, 90000)))
        reply = _take(host, lambda p: p.sport == port and p.dport == sport)
        result[port] = "filtered" if reply is None else ("open" if reply.flags == "SA" else "closed")
        net.advance(gap_ms)
    return result


def repeat_connect(net, attacker, target_ip, port, count, gap_ms=100):
    """Repeated connection attempts to one service (like password guessing against SSH)."""
    host = net.nodes[attacker]
    net.log.emit(net.now, "attack_start", attacker, detail=f"{count} connection attempts to {target_ip}:{port}")
    for _ in range(count):
        sport = net.next_port()
        net.send(attacker, Packet(host.ip, target_ip, "TCP", sport, port, "S", seq=net.rng.randrange(1000, 90000)))
        _take(host, lambda p: p.sport == port and p.dport == sport)
        net.advance(gap_ms)


def udp_flood(net, attacker, target_ip, count, gap_ms=1.0, port=9):
    host = net.nodes[attacker]
    net.log.emit(net.now, "attack_start", attacker, detail=f"UDP flood of {count} packets to {target_ip}")
    for _ in range(count):
        net.send(attacker, Packet(host.ip, target_ip, "UDP", net.next_port(), port, payload=b"x" * 32))
        net.advance(gap_ms)
