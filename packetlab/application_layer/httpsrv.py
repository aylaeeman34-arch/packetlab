"""HTTP/1.1 server and request/response helpers. Runs on TCP port 80 of a lab Host."""
MSS = 1400


def build_request(host, path):
    return (f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUser-Agent: PacketLab/1.0\r\n"
            f"Connection: close\r\n\r\n").encode()


def parse_request(data):
    head = data.decode(errors="replace").split("\r\n\r\n")[0].split("\r\n")
    method, path, _ = head[0].split(" ", 2)
    headers = dict(h.split(": ", 1) for h in head[1:] if ": " in h)
    return method, path, headers


REASONS = {200: "OK", 400: "Bad Request", 404: "Not Found", 405: "Method Not Allowed"}


def build_response(status, body, ctype="text/html"):
    if isinstance(body, str):
        body = body.encode()
    head = (f"HTTP/1.1 {status} {REASONS.get(status, '')}\r\nContent-Type: {ctype}\r\n"
            f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n").encode()
    return head + body


def parse_response(data):
    """Return (status, headers, body) or None if the response is not complete yet."""
    if b"\r\n\r\n" not in data:
        return None
    head, body = data.split(b"\r\n\r\n", 1)
    lines = head.decode(errors="replace").split("\r\n")
    status = int(lines[0].split(" ")[1])
    headers = dict(h.split(": ", 1) for h in lines[1:] if ": " in h)
    if len(body) < int(headers.get("Content-Length", 0)):
        return None
    return status, headers, body


class HTTPServer:
    """routes: path -> str/bytes body, or a callable(request) -> (status, content_type, body)."""

    def __init__(self, routes):
        self.routes = routes

    def install(self, host, port=80):
        host.services[("TCP", port)] = self.handle
        return self

    def respond(self, data):
        try:
            method, path, headers = parse_request(data)
        except ValueError:
            return build_response(400, "Bad request")
        if method != "GET":
            return build_response(405, "Only GET is supported")
        route = self.routes.get(path.split("?")[0])
        if route is None:
            return build_response(404, "<h1>404 Not Found</h1>")
        if callable(route):
            status, ctype, body = route({"path": path, "headers": headers})
            return build_response(status, body, ctype)
        return build_response(200, route)

    def handle(self, pkt, host, net):
        _, path, _ = parse_request(pkt.payload) if pkt.payload.startswith(b"GET") else (0, "?", 0)
        net.log.emit(net.now, "http_request", host.name, pkt, detail=f"GET {path}")
        data = self.respond(pkt.payload)
        out, seq = [], host.isn + 1
        for i in range(0, len(data), MSS):
            chunk = data[i:i + MSS]
            out.append(pkt.reply_to("PA", chunk, seq=seq, ack=pkt.seq + len(pkt.payload)))
            seq += len(chunk)
        status = int(data.split(b" ", 2)[1])
        net.log.emit(net.now, "http_response", host.name, pkt.reply_to(), detail=f"{status}, {len(data)} bytes")
        return out
