"""Incident replay and before/after comparison."""


def replay(events, alert, before_ms=300, after_ms=300, only_related=True):
    """Events around an alert: from just before its first evidence packet to just after the alert.
    With only_related, traffic that does not involve the alert's hosts is left out."""
    ev_ts = [e["t"] for e in events if e["seq"] in set(alert["evidence"])] or [alert["t"]]
    start, end = min(ev_ts) - before_ms, alert["t"] + after_ms
    hosts = set(alert["hosts"])
    return [e for e in events if start <= e["t"] <= end and
            (not only_related or e["src"] in hosts or e["dst"] in hosts or e["kind"] in ("alert", "marker", "fault"))]


def timeline_text(events):
    lines = []
    for e in events:
        who = f"{e['src']}:{e['sport']} -> {e['dst']}:{e['dport']}" if e["src"] else ""
        lines.append(f"{e['t']:9.1f} ms  {e['kind']:<14} {e['node']:<8} {e['proto']:<4} {e['flags']:<3} "
                     f"{who}  {e['status'] if e['status'] != 'ok' else ''} {e['detail']}".rstrip())
    return "\n".join(lines)


def summarize(events, victim_ip, attacker_ip, t_from=0.0, t_to=float("inf")):
    ev = [e for e in events if t_from <= e["t"] <= t_to]
    probes = [e for e in ev if e["kind"] == "tx" and e["src"] == attacker_ip and e["dst"] == victim_ip]
    return {
        "probes_sent": len(probes),
        "reached_victim": sum(1 for e in ev if e["kind"] == "rx" and e["src"] == attacker_ip and e["dst"] == victim_ip),
        "blocked_by_firewall": sum(1 for e in ev if e["kind"] == "firewall_block" and e["src"] == attacker_ip),
        "replies_to_attacker": sum(1 for e in ev if e["kind"] == "rx" and e["src"] == victim_ip and e["dst"] == attacker_ip),
        "ids_alerts": sum(1 for e in ev if e["kind"] == "alert" and e["src"] == attacker_ip),
    }


def compare(before, after):
    return [{"metric": k, "before": before[k], "after": after[k]} for k in before]
