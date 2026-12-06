"""matplotlib graphs for the report (saved as PNG)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = {"bar": "#b9a2ff", "alt": "#7fd6b0", "alert": "#ff7a8a"}


def traffic_timeline(events, alerts, path, bin_ms=250):
    tx = [e["t"] for e in events if e["kind"] == "tx"]
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.hist(tx, bins=max(1, int(max(tx) // bin_ms) + 1) if tx else 1, color=COLORS["bar"])
    for a in alerts:
        ax.axvline(a["t"], color=COLORS["alert"], lw=2)
    ax.set(xlabel="simulated time (ms)", ylabel=f"packets per {bin_ms} ms", title="Traffic and IDS alerts (red)")
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def before_after(comparison, path):
    labels = [r["metric"].replace("_", "\n") for r in comparison]
    x = range(len(labels))
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.bar([i - 0.2 for i in x], [r["before"] for r in comparison], 0.4, label="before firewall", color=COLORS["bar"])
    ax.bar([i + 0.2 for i in x], [r["after"] for r in comparison], 0.4, label="after firewall", color=COLORS["alt"])
    ax.set_xticks(list(x)); ax.set_xticklabels(labels, fontsize=8); ax.legend()
    ax.set_title("Port-scan experiment: before vs after the firewall rule")
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)
