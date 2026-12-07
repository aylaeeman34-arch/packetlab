# Person 3: Applications, interface and security monitoring

Run `python demo.py` (needs `pip install matplotlib pytest`; `scapy` only for the extra PCAP check in tests).
It writes `out/events.jsonl`, `out/lab.pcap`, `out/dashboard.html`, `out/traffic.png`, `out/before_after.png`.
Interactive interface: `python -m packetlab.interface.server`, then open http://localhost:8000.

## What is where

| Task                                                              | File                                                                   |
| ----------------------------------------------------------------- | ---------------------------------------------------------------------- |
| DNS resolver (cache, TTL, retries) + DNS server, real wire format | `packetlab/application_layer/dnssrv.py`                                |
| HTTP/1.1 server + client helpers                                  | `packetlab/application_layer/httpsrv.py`                               |
| DNS -> TCP handshake -> HTTP -> close, port scan, flood           | `packetlab/application_layer/apps.py`                                  |
| Event log                                                         | `packetlab/simulation/events.py`                                       |
| Topology runner (hosts, switches, router, ARP, firewall stand-in) | `packetlab/simulation/topology.py`                                     |
| Fault injector (loss, corruption, delay, link down)               | `packetlab/simulation/faults.py`                                       |
| PCAP export (Wireshark)                                           | `packetlab/simulation/pcap.py`, frame bytes in `simulation/packets.py` |
| Godot playback of the event log                                   | `godot_app/scripts/event_replay.gd`                                    |
| Interface, Packet Journey, quizzes                                | `server.py`, `journey.py`, `quizzes.py`                                |
| IDS rules, alerts                                                 | `security.py`                                                          |
| Dashboard, incident replay, before/after                          | `dashboard.py`, `incident.py`                                          |
| NS-3 comparison, graphs                                           | `ns3_compare.py`, `graphs.py`                                          |
| Optional serial/hardware input (+ simulated fallback)             | `sensor.py`                                                            |

## Event format (the agreement with Ayla and Person 1)

One JSON object per line. Time `t` is simulated milliseconds.
`seq, t, kind, node, src, dst, proto, sport, dport, flags, size, status, detail` (+ `pid, src_mac, dst_mac` for packets).
Kinds: `tx` (host sends), `hop` (switch/router forwards), `rx` (host receives), `drop` (status = lost, link_down,
bad_checksum, ttl_expired, no_route, arp_failed), `firewall_block`, `refused`, `arp_request`, `arp_reply`
(status `forged` for spoofing), `mac_learn`, `retry`, `dns_query`, `dns_answer`, `dns_cache_hit`, `http_request`,
`http_response`, `http_start`, `http_done`, `sensor_reading`, `fault`, `marker`, `attack_start`, `alert`.
The IDS only needs `tx`, `arp_request` and `arp_reply`, so if the real modules emit those, it works unchanged.

## IDS rules (defaults, all adjustable in `IDS(...)`)

port_scan: 5+ different ports on one host within 3 s. repeated_connections: 8+ SYNs to one host:port within 5 s.
traffic_spike: 40+ packets from one host within 1 s. arp_spoofing: an IP claimed by a different MAC than first seen.
arp_flood: 10+ ARP requests from one host within 1 s. An alert repeats at most once per 5 s per rule and host pair.

## Things to know

- `topology.py` has simple stand-ins for the router, switch and firewall so this part runs on its own. Swap in
  Ayla's router and Person 1's switch/firewall; keep emitting the events above.
- The firewall sits at the router. The IDS watches `tx` (before the firewall), so it still alerts after the rule is
  applied; the firewall's effect shows in `reached_victim` and `blocked_by_firewall`.
- NS-3: `ns3_compare.py` compares two CSVs (`loss_rate,throughput_mbps`). The NS-3 run itself is not included.
- The Godot viewer (`godot_app/`, see its README) is written for Godot 4.2+. It was written without access to the Godot editor, so run it once and report any error to fix.
- Not implemented here: DHCP, NAT, VLANs, STP (Person 1), TCP congestion control (Ayla). The web request uses
  simple client-side retries instead of the full TCP retransmission.
