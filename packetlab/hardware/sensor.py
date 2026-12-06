"""Optional hardware input. Works without hardware: SimulatedSensor gives the same readings format.

Arduino sketch should print one line per reading, e.g.  T=24.5,H=41  (or JSON {"t":24.5,"h":41}).
"""
import json
import math
import random

from packetlab.simulation.packets import Packet

SENSOR_PORT = 5000


class SimulatedSensor:
    def __init__(self, seed=7):
        self.rng, self.i = random.Random(seed), 0

    def read(self):
        self.i += 1
        return {"temp_c": round(24 + 2 * math.sin(self.i / 5) + self.rng.uniform(-0.3, 0.3), 1),
                "humidity": round(45 + 5 * math.cos(self.i / 7) + self.rng.uniform(-1, 1), 1),
                "source": "simulated"}


def parse_line(line):
    line = line.strip()
    if line.startswith("{"):
        d = json.loads(line)
        return {"temp_c": float(d["t"]), "humidity": float(d["h"]), "source": "serial"}
    d = dict(p.split("=") for p in line.split(","))
    return {"temp_c": float(d["T"]), "humidity": float(d["H"]), "source": "serial"}


class SerialSensor:
    def __init__(self, port, baud=9600):
        import serial                    # pip install pyserial (only needed with hardware)
        self.ser = serial.Serial(port, baud, timeout=2)

    def read(self):
        return parse_line(self.ser.readline().decode(errors="ignore"))


def open_sensor(port=None):
    """Serial sensor if a port is given and pyserial works, otherwise the simulated one."""
    if port:
        try:
            return SerialSensor(port)
        except Exception as exc:         # missing pyserial, wrong port, board unplugged ...
            print(f"[sensor] serial unavailable ({exc}); using simulated readings")
    return SimulatedSensor()


def install_sensor_service(host):
    host.sensor_readings = []

    def handle(pkt, h, net):
        reading = json.loads(pkt.payload)
        reading["t_ms"] = net.now
        h.sensor_readings.append(reading)
        net.log.emit(net.now, "sensor_reading", h.name, pkt, detail=f"{reading['temp_c']} C, {reading['humidity']} %")
        return []
    host.services[("UDP", SENSOR_PORT)] = handle


def publish(net, sensor_host, server_ip, reading):
    host = net.nodes[sensor_host]
    return net.send(sensor_host, Packet(host.ip, server_ip, "UDP", net.next_port(), SENSOR_PORT,
                                        payload=json.dumps(reading).encode()))
