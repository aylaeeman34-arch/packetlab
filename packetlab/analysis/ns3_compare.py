"""Compare the lab's TCP throughput with NS-3.

Both CSV files need the columns:  loss_rate,throughput_mbps   (loss_rate as a fraction, 0.01 = 1 %)
Ayla's measurements produce 'ours'; an NS-3 run produces 'ns3'. This module only compares them.
"""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def load_csv(path):
    with open(path, newline="") as f:
        return {round(float(r["loss_rate"]), 6): float(r["throughput_mbps"]) for r in csv.DictReader(f)}


def compare(ours, ns3):
    rows = []
    for loss in sorted(set(ours) & set(ns3)):
        o, n = ours[loss], ns3[loss]
        rows.append({"loss_rate": loss, "ours_mbps": o, "ns3_mbps": n,
                     "difference_pct": round(100 * (o - n) / n, 1) if n else None})
    return rows


def table_text(rows):
    lines = ["loss    ours (Mbps)  NS-3 (Mbps)  difference"]
    lines += [f"{r['loss_rate']:<7.3f} {r['ours_mbps']:<12.3f} {r['ns3_mbps']:<12.3f} {r['difference_pct']}%" for r in rows]
    return "\n".join(lines)


def plot(rows, path):
    fig, ax = plt.subplots(figsize=(6.5, 4))
    x = [r["loss_rate"] * 100 for r in rows]
    ax.plot(x, [r["ours_mbps"] for r in rows], "o-", color="#b9a2ff", label="our TCP")
    ax.plot(x, [r["ns3_mbps"] for r in rows], "s--", color="#7fd6b0", label="NS-3")
    ax.set(xlabel="packet loss (%)", ylabel="throughput (Mbps)", title="Throughput under packet loss")
    ax.legend(); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)
