"""Rule-based IDS. Reads only the event log, so it works live (subscribe) or offline (run)."""
from collections import defaultdict, deque


class IDS:
    def __init__(self, log=None, scan_ports=5, scan_window=3000, repeat_count=8, repeat_window=5000,
                 spike_count=40, spike_window=1000, arp_flood=10, cooldown=5000):
        self.log = log
        self.cfg = dict(scan_ports=scan_ports, scan_window=scan_window, repeat_count=repeat_count,
                        repeat_window=repeat_window, spike_count=spike_count, spike_window=spike_window,
                        arp_flood=arp_flood, cooldown=cooldown)
        self.alerts, self._last = [], {}
        self._scan = defaultdict(deque)       # (src,dst) -> (t, dport, seq)
        self._repeat = defaultdict(deque)     # (src,dst,dport) -> (t, seq)
        self._spike = defaultdict(deque)      # src -> (t, seq)
        self._arp_req = defaultdict(deque)    # src ip -> (t, seq)
        self.bindings = {}                    # ip -> first MAC seen (trust on first use)

    @staticmethod
    def _trim(dq, now, window):
        while dq and now - dq[0][0] > window:
            dq.popleft()

    def _raise(self, rule, severity, ev, src, dst, reason, evidence):
        k = (rule, src, dst)
        if k in self._last and ev["t"] - self._last[k] < self.cfg["cooldown"]:
            return []
        self._last[k] = ev["t"]
        alert = {"id": len(self.alerts) + 1, "rule": rule, "severity": severity, "t": ev["t"],
                 "src": src, "dst": dst, "hosts": [src, dst], "reason": reason, "evidence": list(evidence)}
        if self.log is not None:
            alert["event_seq"] = self.log.emit(ev["t"], "alert", "ids", status=severity, detail=reason,
                                               src=src, dst=dst, rule=rule)["seq"]
        self.alerts.append(alert)
        return [alert]

    def process(self, ev):
        if ev["kind"] == "alert":
            return []
        out, t, c = [], ev["t"], self.cfg
        if ev["kind"] == "tx":
            src, dst = ev["src"], ev["dst"]
            dq = self._spike[src]
            dq.append((t, ev["seq"]))
            self._trim(dq, t, c["spike_window"])
            if len(dq) >= c["spike_count"]:
                out += self._raise("traffic_spike", "medium", ev, src, dst,
                                   f"{src} sent {len(dq)} packets within {c['spike_window']} ms "
                                   f"(threshold {c['spike_count']})", [s for _, s in dq])
            if ev["proto"] == "TCP" and ev["flags"] == "S":
                dq = self._scan[(src, dst)]
                dq.append((t, ev["dport"], ev["seq"]))
                self._trim(dq, t, c["scan_window"])
                ports = {p for _, p, _ in dq}
                if len(ports) >= c["scan_ports"]:
                    out += self._raise("port_scan", "high", ev, src, dst,
                                       f"{src} probed {len(ports)} different ports on {dst} within "
                                       f"{c['scan_window']} ms", [s for _, _, s in dq])
                dq = self._repeat[(src, dst, ev["dport"])]
                dq.append((t, ev["seq"]))
                self._trim(dq, t, c["repeat_window"])
                if len(dq) >= c["repeat_count"]:
                    out += self._raise("repeated_connections", "medium", ev, src, dst,
                                       f"{len(dq)} connection attempts from {src} to {dst}:{ev['dport']} "
                                       f"within {c['repeat_window']} ms", [s for _, s in dq])
        elif ev["kind"] == "arp_reply":
            ip, mac = ev["src"], ev.get("src_mac", "")
            if ip in self.bindings and self.bindings[ip] != mac:
                out += self._raise("arp_spoofing", "high", ev, ip, ev.get("node", ""),
                                   f"{ip} was at {self.bindings[ip]} but {mac} now claims it", [ev["seq"]])
            else:
                self.bindings.setdefault(ip, mac)
        elif ev["kind"] == "arp_request":
            dq = self._arp_req[ev["src"]]
            dq.append((t, ev["seq"]))
            self._trim(dq, t, 1000)
            if len(dq) >= c["arp_flood"]:
                out += self._raise("arp_flood", "medium", ev, ev["src"], "broadcast",
                                   f"{len(dq)} ARP requests from {ev['src']} within 1000 ms", [s for _, s in dq])
        return out

    def run(self, events):
        for ev in events:
            self.process(ev)
        return self.alerts
