# Interactive Networking Lab (PacketLab)

A Computer Networks (EE-347) course project. Modules for each course topic, a packet-level simulator,
a web interface, PCAP export for Wireshark, and an optional hardware helper (knob, button, LEDs over serial).
The theory follows Kurose & Ross, _Computer Networking: A Top-Down Approach_, 8th ed.

## Layout

```
packetlab/
  link_layer/          frame, CRC, ARP, learning switch, CSMA/CD, STP/RSTP, link aggregation
  network_layer/       subnet planner, router (longest prefix match), DHCP
  transport_layer/     UDP, TCP connection, TCP reliable transfer, sliding window, congestion control
  application_layer/   DNS, HTTP, apps (DNS -> TCP -> HTTP flow, port scan, flood)
  security/            ACL, firewall, NAT, ARP/security checks, IDS
  simulation/          packets, events, faults, topology, scenarios, PCAP export
  analysis/            dashboard, incident comparison, graphs, NS-3 comparison
  interface/           local web server, Packet Journey, quizzes
  hardware/            sensor / serial input
godot_app/             Godot 4 replay viewer: animated topology, packets, effects (reads out/events.jsonl)
examples/              one runnable demo per module
tests/                 pytest tests
docs/                  detailed notes per part
samples/               sample PCAP and dashboard output
demo.py                end-to-end demo, writes to out/
```

## Setup

```
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```
python demo.py                               # simulation + PCAP + dashboard + graphs into out/
python -m packetlab.interface.server         # web interface at http://localhost:8000
python -m examples.router_demo               # any module demo (see examples/)
python -m pytest                             # all tests
# animation: open godot_app/ in Godot 4.2+ and press F5 (see godot_app/README.md)
```

Run every command from the project root.

## Module format (network and transport layers)

Each teaching module has a `MODULE` dict (`name`, `layer`, `explanation`, `inputs`, `quiz`) and a
`run(inputs)` function returning `{"steps": [...], "result": {...}}`, so an app can show any module the same way.
Details: [docs/transport_and_network_layer.md](docs/transport_and_network_layer.md) and
[docs/simulation_and_interface.md](docs/simulation_and_interface.md).

## Team

| Part                                               | Owner  |
| -------------------------------------------------- | ------ |
| Data link layer                                    | _name_ |
| Transport and network layer                        | _name_ |
| Application layer, security, simulation, interface | _name_ |
