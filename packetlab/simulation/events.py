"""Event log: the single source of truth that the IDS, dashboard, PCAP export and Godot all read."""
import json


class EventLog:
    def __init__(self):
        self.events = []
        self._subs = []
        self._seq = 0

    def subscribe(self, fn):
        """fn(event) is called for every new event (the live IDS uses this)."""
        self._subs.append(fn)

    def emit(self, t, kind, node="", pkt=None, status="ok", detail="", **extra):
        self._seq += 1
        ev = {"seq": self._seq, "t": round(float(t), 3), "kind": kind, "node": node,
              "src": "", "dst": "", "proto": "", "sport": 0, "dport": 0, "flags": "",
              "size": 0, "status": status, "detail": detail}
        if pkt is not None:
            ev.update(src=pkt.src_ip, dst=pkt.dst_ip, proto=pkt.proto, sport=pkt.sport,
                      dport=pkt.dport, flags=pkt.flags, size=pkt.size(), pid=pkt.pid,
                      src_mac=pkt.src_mac, dst_mac=pkt.dst_mac)
        ev.update(extra)
        self.events.append(ev)
        for fn in list(self._subs):
            fn(ev)
        return ev

    def filter(self, **match):
        return [e for e in self.events if all(e.get(k) == v for k, v in match.items())]

    def save(self, path):
        with open(path, "w") as f:
            for e in self.events:
                f.write(json.dumps(e) + "\n")

    @staticmethod
    def load(path):
        with open(path) as f:
            return [json.loads(line) for line in f if line.strip()]
