"""Security dashboard as one self-contained HTML file (also served live by server.py)."""
import html

CSS = """
:root{--bg:#f6f1ff;--card:#fff;--ink:#3b3552;--mute:#8a84a3;--lav:#c9b8ff;--mint:#c7f0de;--pink:#ffd3e0;--peach:#ffe2c6;--blue:#cfe6ff;--red:#ff7a8a}
*{box-sizing:border-box}body{margin:0;padding:24px;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
h1{margin:0 0 4px}h2{margin:28px 0 10px;font-size:18px}.sub{color:var(--mute);margin-bottom:20px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.card{background:var(--card);border-radius:18px;padding:14px 16px;box-shadow:0 4px 14px #7a63c022}
.card b{display:block;font-size:26px}.card span{color:var(--mute);font-size:13px}
.panel{background:var(--card);border-radius:18px;padding:14px 16px;box-shadow:0 4px 14px #7a63c022;overflow-x:auto}
table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:6px 10px;border-bottom:1px solid #eee8fb;white-space:nowrap}
th{color:var(--mute);font-weight:600}td.wrap{white-space:normal}
.sev{border-radius:999px;padding:2px 10px;font-size:12px;font-weight:600}
.high{background:var(--red);color:#fff}.medium{background:var(--peach)}.low{background:var(--blue)}
.ok{background:var(--mint)}.none{color:var(--mute)}svg{max-width:100%;height:auto}
"""


def _e(x):
    return html.escape(str(x))


def _chart(events, alerts, bin_ms=250):
    tx = [e["t"] for e in events if e["kind"] == "tx"]
    if not tx:
        return "<p class='none'>No traffic yet.</p>"
    end = max(tx)
    n = int(end // bin_ms) + 1
    bins = [0] * n
    for t in tx:
        bins[int(t // bin_ms)] += 1
    w, h, m = 760, 160, 24
    bw, top = (w - 2 * m) / n, max(bins)
    bars = "".join(f"<rect x='{m + i * bw:.1f}' y='{h - m - (c / top) * (h - 2 * m):.1f}' width='{max(bw - 1, 1):.1f}' "
                   f"height='{(c / top) * (h - 2 * m):.1f}' rx='2' fill='#b9a2ff'/>" for i, c in enumerate(bins) if c)
    marks = "".join(f"<line x1='{m + (a['t'] / bin_ms) * bw:.1f}' x2='{m + (a['t'] / bin_ms) * bw:.1f}' y1='6' "
                    f"y2='{h - m}' stroke='#ff7a8a' stroke-width='2'/>" for a in alerts)
    return (f"<svg viewBox='0 0 {w} {h}' role='img' aria-label='Packets sent per {bin_ms} ms; red lines are alerts'>"
            f"{bars}{marks}<text x='{m}' y='{h - 6}' font-size='11' fill='#8a84a3'>0 ms</text>"
            f"<text x='{w - m}' y='{h - 6}' font-size='11' fill='#8a84a3' text-anchor='end'>{end:.0f} ms</text></svg>")


def render(events, alerts, comparison=None, sensor=None, title="NetForge Security Dashboard"):
    kinds = lambda k: sum(1 for e in events if e["kind"] == k)
    cards = [("Packets sent", kinds("tx")), ("Dropped", kinds("drop")), ("Blocked by firewall", kinds("firewall_block")),
             ("Retries", kinds("retry")), ("IDS alerts", len(alerts))]
    rows = "".join(f"<tr><td>{a['id']}</td><td>{a['t']:.0f} ms</td><td><span class='sev {_e(a['severity'])}'>"
                   f"{_e(a['severity'])}</span></td><td>{_e(a['rule'])}</td><td>{_e(a['src'])} &rarr; {_e(a['dst'])}</td>"
                   f"<td class='wrap'>{_e(a['reason'])}</td></tr>" for a in alerts) \
        or "<tr><td colspan='6' class='none'>No alerts. Everything looks normal.</td></tr>"
    out = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
           f"<title>{_e(title)}</title><style>{CSS}</style></head><body><h1>{_e(title)}</h1>"
           f"<div class='sub'>Rule-based IDS reading the lab's event log</div><div class='cards'>"]
    out += [f"<div class='card'><b>{v}</b><span>{_e(k)}</span></div>" for k, v in cards]
    out += ["</div><h2>Traffic over time</h2><div class='panel'>", _chart(events, alerts), "</div>",
            "<h2>Security alerts</h2><div class='panel'><table><tr><th>#</th><th>Time</th><th>Severity</th><th>Rule</th>"
            f"<th>Hosts</th><th>Why it fired</th></tr>{rows}</table></div>"]
    if comparison:
        out.append("<h2>Before and after the firewall rule</h2><div class='panel'><table><tr><th>Metric</th><th>Before</th><th>After</th></tr>")
        out += [f"<tr><td>{_e(r['metric'].replace('_', ' '))}</td><td>{r['before']}</td><td>{r['after']}</td></tr>" for r in comparison]
        out.append("</table></div>")
    if sensor:
        out.append("<h2>IoT sensor readings (through the network)</h2><div class='panel'><table><tr><th>Time</th><th>Temp (C)</th><th>Humidity (%)</th><th>Source</th></tr>")
        out += [f"<tr><td>{r['t_ms']:.0f} ms</td><td>{r['temp_c']}</td><td>{r['humidity']}</td><td>{_e(r['source'])}</td></tr>" for r in sensor[-10:]]
        out.append("</table></div>")
    out.append("<h2>Latest events</h2><div class='panel'><table><tr><th>Time</th><th>Kind</th><th>Node</th><th>Flow</th><th>Detail</th></tr>")
    for e in events[-60:]:
        flow = f"{e['src']}:{e['sport']} &rarr; {e['dst']}:{e['dport']} {e['proto']} {e['flags']}" if e["src"] else ""
        out.append(f"<tr><td>{e['t']:.1f}</td><td>{_e(e['kind'])}</td><td>{_e(e['node'])}</td><td>{flow}</td><td>{_e(e['detail'])}</td></tr>")
    out.append("</table></div></body></html>")
    return "".join(out)


def write(path, *args, **kw):
    with open(path, "w", encoding="utf-8") as f:
        f.write(render(*args, **kw))
