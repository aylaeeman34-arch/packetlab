"""End-to-end demo for Checkpoint 2.  python demo.py   -> writes everything into ./out/"""
import os

from packetlab.application_layer import apps
from packetlab.analysis import dashboard
from packetlab.analysis import graphs
from packetlab.analysis import incident
from packetlab.interface import journey
from packetlab.simulation import pcap
from packetlab.simulation.scenarios import (ATTACKER_IP, DNS_IP, HOSTNAME, build_lab_network, run_port_scan_experiment)
from packetlab.hardware import sensor

os.makedirs("out", exist_ok=True)
net = build_lab_network()

print("1) Normal visit: DNS -> TCP -> HTTP")
res = apps.web_request(net, "alice", f"http://{HOSTNAME}/index.html", DNS_IP)
print("  ", res["status"], f"{res['elapsed_ms']} ms")

print("2) Sensor readings through the network (simulated, no hardware needed)")
src = sensor.open_sensor(None)
for _ in range(5):
    sensor.publish(net, "sensor", "10.0.2.80", src.read())
    net.advance(500)

print("3) Fault injection: 30% loss on the router link, then reload the page")
net.inject("loss", 0.3, "sw1", "r1")
res2 = apps.web_request(net, "alice", f"http://{HOSTNAME}/", DNS_IP, retries=6)
print("  ", res2["status"], f"{res2['elapsed_ms']} ms, retries:", len(net.log.filter(kind="retry")))
net.faults.clear()
net.advance(2000)

print("4) Port-scan experiment: scan -> IDS alert -> firewall rule -> scan again")
exp = run_port_scan_experiment(net)
for row in incident.compare(exp["before"], exp["after"]):
    print(f"   {row['metric']:<22} before={row['before']:<3} after={row['after']}")
comparison = incident.compare(exp["before"], exp["after"])

print("5) Incident replay of the first alert")
print(incident.timeline_text(incident.replay(net.log.events, net.ids.alerts[0])[:10]))

net.log.save("out/events.jsonl")
n = pcap.write_pcap("out/lab.pcap", net.captures)
dashboard.write("out/dashboard.html", net.log.events, net.ids.alerts, comparison, net.nodes["web"].sensor_readings)
graphs.traffic_timeline(net.log.events, net.ids.alerts, "out/traffic.png")
graphs.before_after(comparison, "out/before_after.png")
print(f"\nWrote out/events.jsonl, out/lab.pcap ({n} packets), out/dashboard.html, out/traffic.png, out/before_after.png")
print("Packet Journey steps:", len(journey.run({"url": 'http://www.netforge.lab/'})["steps"]))
