"""The lab network used by the demo, the tests and the API server."""
from packetlab.application_layer import apps
from packetlab.hardware import sensor
from packetlab.application_layer.dnssrv import DNSServer
from packetlab.application_layer.httpsrv import HTTPServer
from packetlab.analysis.incident import summarize
from packetlab.security.ids import IDS
from packetlab.simulation.topology import Network

DNS_IP, WEB_IP, ATTACKER_IP, ALICE_IP = "10.0.2.53", "10.0.2.80", "10.0.1.66", "10.0.1.10"
HOSTNAME = "www.netforge.lab"


def build_lab_network(seed=1, tap="r1", with_ids=True):
    net = Network(seed=seed, tap=tap)
    net.add_host("alice", ALICE_IP, "02:00:00:00:01:10", gateway="10.0.1.1")
    net.add_host("mallory", ATTACKER_IP, "02:00:00:00:01:66", gateway="10.0.1.1")
    net.add_host("sensor", "10.0.1.50", "02:00:00:00:01:50", gateway="10.0.1.1")
    net.add_switch("sw1")
    net.add_router("r1", {"10.0.1.1/24": "02:00:00:00:00:01", "10.0.2.1/24": "02:00:00:00:00:02"})
    net.add_switch("sw2")
    net.add_host("dns", DNS_IP, "02:00:00:00:02:53", gateway="10.0.2.1")
    net.add_host("web", WEB_IP, "02:00:00:00:02:80", gateway="10.0.2.1")
    for a, b, ms in [("alice", "sw1", 1), ("mallory", "sw1", 1), ("sensor", "sw1", 1),
                     ("sw1", "r1", 2), ("r1", "sw2", 2), ("sw2", "dns", 1), ("sw2", "web", 1)]:
        net.connect(a, b, ms)
    DNSServer({HOSTNAME: WEB_IP}).install(net.nodes["dns"])
    sensor.install_sensor_service(net.nodes["web"])
    web = net.nodes["web"]
    HTTPServer({
        "/": "<h1>NetForge lab server</h1><p>Hello from the custom network stack.</p>",
        "/index.html": "<h1>NetForge lab server</h1><p>Hello from the custom network stack.</p>",
        "/sensor": lambda req: (200, "application/json", __import__("json").dumps(web.sensor_readings[-10:])),
    }).install(web)
    net.ids = IDS(log=net.log) if with_ids else None
    if net.ids:
        net.log.subscribe(net.ids.process)
    return net


def run_port_scan_experiment(net):
    """Scan, apply a firewall rule, scan again. Returns the data the dashboard/graphs use."""
    ports = [21, 22, 23, 25, 53, 80, 110, 143, 443, 3306, 8080]
    t0 = net.now
    net.mark("BEFORE: port scan with no firewall rule")
    scan_before = apps.port_scan(net, "mallory", WEB_IP, ports)
    t1 = net.now
    net.advance(6000)                     # quiet period so the IDS cooldown expires
    net.mark("Student applies firewall rule: deny mallory -> web")
    net.nodes["r1"].firewall.add_rule("deny", src=f"{ATTACKER_IP}/32", dst=f"{WEB_IP}/32")
    t2 = net.now
    net.mark("AFTER: same port scan")
    scan_after = apps.port_scan(net, "mallory", WEB_IP, ports)
    t3 = net.now
    ev = net.log.events
    before = summarize(ev, WEB_IP, ATTACKER_IP, t0, t1)
    after = summarize(ev, WEB_IP, ATTACKER_IP, t2, t3)
    return {"ports": ports, "scan_before": scan_before, "scan_after": scan_after,
            "before": before, "after": after}
