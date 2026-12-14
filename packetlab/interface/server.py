"""Local web server for the interactive interface (stdlib only).  python -m packetlab.interface.server"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from packetlab.application_layer import apps
from packetlab.analysis import dashboard
from packetlab.interface import journey
from packetlab.interface import quizzes
from packetlab.simulation.scenarios import ALICE_IP, ATTACKER_IP, DNS_IP, HOSTNAME, WEB_IP, build_lab_network, run_port_scan_experiment

STATE = {"net": build_lab_network(), "comparison": None}

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>NetForge Lab</title><style>
body{font:15px system-ui;margin:0;padding:22px;background:#f6f1ff;color:#3b3552}button{background:#c9b8ff;border:0;border-radius:999px;
padding:8px 16px;margin:4px;font:inherit;cursor:pointer}button:hover{background:#b9a2ff}input{padding:7px;border-radius:10px;border:1px solid #c9b8ff}
pre{background:#fff;border-radius:14px;padding:12px;overflow:auto;max-height:340px;white-space:pre-wrap}</style>
<h1>NetForge Lab</h1><div>
<input id=url size=34 value="http://%(host)s/index.html"> <button onclick="go('/api/web?url='+encodeURIComponent(url.value))">Open page</button>
<button onclick="go('/api/journey?url='+encodeURIComponent(url.value))">Packet Journey</button><br>
Packet loss <input id=loss type=range min=0 max=50 value=0 oninput="lv.textContent=this.value+'%%'"><span id=lv>0%%</span>
<button onclick="go('/api/loss?rate='+loss.value/100)">Apply</button>
<button onclick="go('/api/scan')">Run port-scan experiment</button>
<button onclick="go('/api/alerts')">Alerts</button><button onclick="go('/api/events?last=40')">Event log</button>
<button onclick="go('/api/quiz')">Quiz</button><a href="/dashboard"><button>Dashboard</button></a></div><pre id=out>Pick something.</pre>
<script>async function go(p){out.textContent='...';const r=await fetch(p);out.textContent=JSON.stringify(await r.json(),null,2)}</script>"""


def _json(handler, obj, code=200):
    body = json.dumps(obj, default=str).encode()
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, body, ctype="text/html"):
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        net = STATE["net"]
        if u.path == "/":
            return self._send(PAGE % {"host": HOSTNAME})
        if u.path == "/dashboard":
            return self._send(dashboard.render(net.log.events, net.ids.alerts, STATE["comparison"],
                                               getattr(net.nodes["web"], "sensor_readings", [])))
        if u.path == "/api/journey":
            return _json(self, journey.run({"url": q.get("url", journey.MODULE["inputs"][0]["default"])}))
        if u.path == "/api/web":
            res = apps.web_request(net, "alice", q.get("url", f"http://{HOSTNAME}/"), DNS_IP)
            res["body"] = res["body"].decode(errors="replace")
            return _json(self, res)
        if u.path == "/api/loss":
            net.faults.set_loss(float(q.get("rate", 0)))
            net.log.emit(net.now, "fault", "lab", detail=f"packet loss {q.get('rate', 0)} on every link")
            return _json(self, {"loss": net.faults.default_loss})
        if u.path == "/api/scan":
            STATE["comparison"] = None
            exp = run_port_scan_experiment(net)
            from packetlab.analysis.incident import compare
            STATE["comparison"] = compare(exp["before"], exp["after"])
            return _json(self, {"scan_before": exp["scan_before"], "scan_after": exp["scan_after"],
                                "comparison": STATE["comparison"]})
        if u.path == "/api/alerts":
            return _json(self, net.ids.alerts)
        if u.path == "/api/events":
            return _json(self, net.log.events[-int(q.get("last", 200)):])
        if u.path == "/api/quiz":
            return _json(self, [{"i": i, **{k: v for k, v in qq.items() if k not in ("answer", "why")}}
                                for i, qq in enumerate(quizzes.questions(q.get("layer", "all")))])
        self.send_error(404)

    def do_POST(self):
        if urlparse(self.path).path == "/api/quiz/grade":
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            return _json(self, quizzes.run(body))
        self.send_error(404)


def main(port=8000):
    print(f"NetForge lab on http://localhost:{port}")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()