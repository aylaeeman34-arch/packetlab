import json, struct, threading, urllib.request
from http.server import HTTPServer as StdHTTPServer

from packetlab.application_layer import apps
from packetlab.analysis import dashboard
from packetlab.analysis import incident
from packetlab.interface import journey
from packetlab.analysis import ns3_compare
from packetlab.simulation import pcap
from packetlab.interface import quizzes
from packetlab.hardware import sensor
from packetlab.interface import server
from packetlab.application_layer.dnssrv import build_query, build_response, parse_message
from packetlab.simulation.events import EventLog
from packetlab.simulation.packets import Packet, build_frame, inet_checksum
from packetlab.simulation.scenarios import *
from packetlab.security.ids import IDS

URL = f"http://{HOSTNAME}/index.html"


def test_web_request_chain():
    net = build_lab_network()
    r = apps.web_request(net, "alice", URL, DNS_IP)
    assert r["ok"] and r["status"] == 200 and b"NetForge" in r["body"] and r["ip"] == WEB_IP
    kinds = [e["kind"] for e in net.log.events]
    assert kinds.index("arp_request") < kinds.index("dns_query") < kinds.index("http_request")


def test_404_and_dns_failure_and_refused():
    net = build_lab_network()
    assert apps.web_request(net, "alice", f"http://{HOSTNAME}/nope", DNS_IP)["status"] == 404
    assert apps.web_request(net, "alice", "http://missing.lab/", DNS_IP)["error"] == "dns_failed"
    assert apps.web_request(net, "alice", f"http://{HOSTNAME}:8081/", DNS_IP)["error"] == "connection_refused"


def test_dns_cache():
    net = build_lab_network()
    apps.web_request(net, "alice", URL, DNS_IP)
    apps.web_request(net, "alice", URL, DNS_IP)
    assert len(net.log.filter(kind="dns_query")) == 1 and len(net.log.filter(kind="dns_cache_hit")) == 1


def test_dns_wire_roundtrip():
    msg = parse_message(build_response(7, "a.b.lab", "1.2.3.4", 60))
    assert msg["answers"] == [("1.2.3.4", 60)] and msg["qname"] == "a.b.lab"
    assert parse_message(build_query(9, "x.lab"))["qname"] == "x.lab"


def test_faults_loss_corruption_linkdown():
    retries = 0
    for seed in range(1, 6):
        net = build_lab_network(seed=seed)
        net.inject("loss", 0.3, "sw1", "r1")
        assert apps.web_request(net, "alice", URL, DNS_IP, retries=10)["ok"]
        retries += len(net.log.filter(kind="retry"))
    assert retries > 0
    bad = 0
    for seed in range(1, 6):
        net2 = build_lab_network(seed=seed)
        net2.inject("corrupt", 0.3, "sw2", "web")
        assert apps.web_request(net2, "alice", URL, DNS_IP, retries=12)["ok"]
        bad += len(net2.log.filter(status="bad_checksum"))
    assert bad > 0
    net3 = build_lab_network()
    net3.inject("down", "sw1", "r1")
    assert apps.web_request(net3, "alice", URL, DNS_IP, retries=1)["error"] == "dns_failed"
    net3.inject("up", "sw1", "r1")
    assert apps.web_request(net3, "alice", URL, DNS_IP)["ok"]


def test_ttl_expiry():
    net = build_lab_network()
    net.send("alice", Packet(net.nodes["alice"].ip, WEB_IP, "UDP", 1, 9, ttl=1))
    assert net.log.filter(status="ttl_expired")


def test_pcap_valid(tmp_path):
    net = build_lab_network()
    apps.web_request(net, "alice", URL, DNS_IP)
    path = tmp_path / "a.pcap"
    assert pcap.write_pcap(path, net.captures) == len(net.captures) >= 10
    for _, frame in pcap.read_pcap(path):
        if frame[12:14] == b"\x08\x00":
            ip = frame[14:34]
            assert inet_checksum(ip) == 0                      # IP header checksum verifies
            seg, proto = frame[34:], ip[9]
            pseudo = ip[12:20] + struct.pack("!BBH", 0, proto, len(seg))
            assert inet_checksum(pseudo + seg) == 0            # TCP/UDP checksum verifies


def test_ids_port_scan_and_firewall_experiment():
    net = build_lab_network()
    exp = run_port_scan_experiment(net)
    assert exp["scan_before"][80] == "open" and exp["scan_before"][22] == "closed"
    assert set(exp["scan_after"].values()) == {"filtered"}
    assert exp["before"]["reached_victim"] == 11 and exp["after"]["reached_victim"] == 0
    assert exp["after"]["blocked_by_firewall"] == 11
    assert all(a["rule"] == "port_scan" and a["src"] == ATTACKER_IP for a in net.ids.alerts)
    a = net.ids.alerts[0]
    assert a["reason"] and a["t"] and a["hosts"]
    assert incident.replay(net.log.events, a)


def test_no_false_positive_on_normal_use_even_with_loss():
    net = build_lab_network()
    net.inject("loss", 0.2, "sw1", "r1")
    for _ in range(5):
        apps.web_request(net, "alice", URL, DNS_IP, retries=8)
        net.advance(1000)
    assert net.ids.alerts == []


def test_ids_other_rules_offline():
    net = build_lab_network(with_ids=False)
    apps.repeat_connect(net, "mallory", WEB_IP, 80, 10, gap_ms=100)
    apps.udp_flood(net, "mallory", WEB_IP, 60)
    net.send("alice", Packet(ALICE_IP, WEB_IP, "UDP", 1, 9))      # learns gateway MAC
    net.forge_arp("mallory", "10.0.1.1", victims=["alice"])
    net.nodes["alice"].arp_cache.pop("10.0.1.1", None)
    net.send("alice", Packet(ALICE_IP, WEB_IP, "UDP", 1, 9))
    net.nodes["mallory"].arp_cache.clear()
    net.forge_arp("mallory", "10.0.1.1")
    rules = {a["rule"] for a in IDS().run(net.log.events)}
    assert {"repeated_connections", "traffic_spike", "arp_spoofing"} <= rules


def test_live_ids_writes_alert_events():
    net = build_lab_network()
    apps.port_scan(net, "mallory", WEB_IP, list(range(20, 30)))
    assert net.log.filter(kind="alert") and net.ids.alerts


def test_event_log_save_load(tmp_path):
    net = build_lab_network()
    apps.web_request(net, "alice", URL, DNS_IP)
    net.log.save(tmp_path / "e.jsonl")
    assert EventLog.load(tmp_path / "e.jsonl") == net.log.events


def test_sensor_through_network_and_http_route():
    net = build_lab_network()
    src = sensor.open_sensor(None)
    for _ in range(3):
        assert sensor.publish(net, "sensor", WEB_IP, src.read())
    r = apps.web_request(net, "alice", f"http://{HOSTNAME}/sensor", DNS_IP)
    assert len(json.loads(r["body"])) == 3
    assert sensor.parse_line("T=24.5,H=41") == {"temp_c": 24.5, "humidity": 41.0, "source": "serial"}
    assert isinstance(sensor.open_sensor("/dev/does-not-exist"), sensor.SimulatedSensor)


def test_journey_and_quiz():
    out = journey.run({"url": "www.netforge.lab/index.html"})
    assert len(out["steps"]) == 9 and out["result"]["ttl_after_router"] == 63
    qs = quizzes.questions()
    perfect = quizzes.run({"answers": {i: q["answer"] for i, q in enumerate(qs)}})
    assert perfect["result"] == {"score": len(qs), "total": len(qs)}
    assert all(q["answer"] < len(q["options"]) for q in qs)


def test_dashboard_and_ns3(tmp_path):
    net = build_lab_network()
    exp = run_port_scan_experiment(net)
    page = dashboard.render(net.log.events, net.ids.alerts, incident.compare(exp["before"], exp["after"]))
    assert "port_scan" in page and "Before and after" in page
    ours, ns3 = tmp_path / "o.csv", tmp_path / "n.csv"
    ours.write_text("loss_rate,throughput_mbps\n0.01,4.0\n0.05,1.5\n")
    ns3.write_text("loss_rate,throughput_mbps\n0.01,5.0\n0.05,1.5\n0.1,0.9\n")
    rows = ns3_compare.compare(ns3_compare.load_csv(ours), ns3_compare.load_csv(ns3))
    assert [r["difference_pct"] for r in rows] == [-20.0, 0.0]
    ns3_compare.plot(rows, tmp_path / "c.png")
    assert (tmp_path / "c.png").stat().st_size > 1000


def test_api_server():
    srv = StdHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    get = lambda p: urllib.request.urlopen(base + p).read()
    assert json.loads(get("/api/web?url=http://www.netforge.lab/"))["status"] == 200
    assert len(json.loads(get("/api/journey"))["steps"]) == 9
    assert json.loads(get("/api/scan"))["scan_after"]["80"] == "filtered"
    assert json.loads(get("/api/alerts"))
    assert b"Security alerts" in get("/dashboard")
    req = urllib.request.Request(base + "/api/quiz/grade", json.dumps({"answers": {"0": 0}}).encode(), method="POST")
    assert json.loads(urllib.request.urlopen(req).read())["result"]["score"] == 1
    srv.shutdown()


def test_router_resolves_web_before_syn_and_web_learns_gateway():
    net = build_lab_network()
    assert apps.web_request(net, "alice", URL, DNS_IP)["ok"]
    events = net.log.events
    def first(kind, node, dst, src=None):
        return next(e["seq"] for e in events
                    if (e["kind"], e["node"], e["dst"]) == (kind, node, dst) and (src is None or e["src"] == src))
    gw = "10.0.2.1"
    assert (first("arp_request", "r1", WEB_IP) < first("arp_reply", "web", gw)
            < first("mac_learn", "sw2", gw, WEB_IP) < first("rx", "web", WEB_IP))
    assert net.nodes["web"].arp_cache[gw] == net.ip_mac[gw]
    assert net.nodes["r1"].arp_cache[WEB_IP] == net.nodes["web"].mac
    assert not any(e["kind"] == "arp_request" and e["node"] == "web" for e in events)
