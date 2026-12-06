# congestion_control.py  -  Transport layer module (TCP congestion control:
#                           slow start, congestion avoidance, fast recovery, AIMD)
# Follows Kurose & Ross, 8th ed., Section 3.7.1 (Classic TCP Congestion Control,
# Figures 3.51 to 3.53, "Macroscopic Description of TCP Reno Throughput").
# One step of the simulation = one transmission round (about one RTT).
# cwnd is counted in MSS, like Figure 3.52.

import random

MODULE = {
    "name": "TCP Congestion Control (Slow Start, AIMD)",
    "layer": "Transport",
    "explanation": (
        "The sender limits how much unacknowledged data it has in flight to cwnd. "
        "Slow start: cwnd starts at 1 MSS and doubles every RTT until it reaches "
        "ssthresh. Congestion avoidance: cwnd grows by 1 MSS per RTT. On a "
        "triple-duplicate-ACK loss event, Reno halves ssthresh and keeps going "
        "(fast recovery); on a timeout, cwnd goes back to 1 MSS and slow start "
        "begins again. Tahoe goes back to 1 MSS on either loss event. Additive "
        "increase plus multiplicative decrease gives the saw-tooth pattern."
    ),
    "inputs": [
        {"name": "algorithm", "label": "Algorithm", "default": "reno",
         "choices": ["reno", "tahoe", "aimd"]},
        {"name": "rounds", "label": "Transmission rounds", "default": 15},
        {"name": "ssthresh", "label": "Initial ssthresh (MSS)", "default": 8},
        {"name": "loss_events", "label": "Loss events just after round n: {n: '3dup' or 'timeout'}",
         "default": {8: "3dup"}},
        {"name": "capacity", "label": "Loss when cwnd reaches this many MSS (None = off)", "default": None},
        {"name": "loss_prob", "label": "Chance of a random 3dup loss per round (0 = off)", "default": 0.0},
        {"name": "seed", "label": "Random seed", "default": 1},
        {"name": "mss_bytes", "label": "MSS in bytes", "default": 1460},
        {"name": "rtt_ms", "label": "RTT in ms", "default": 100},
    ],
    "quiz": [
        {
            "q": "In slow start, how does cwnd grow?",
            "options": ["It doubles every RTT", "It grows by 1 MSS every RTT",
                        "It stays at 1 MSS", "It halves every RTT"],
            "answer": 0,
        },
        {
            "q": "A triple duplicate ACK arrives while cwnd = 12 MSS. In TCP Reno, what is ssthresh afterwards?",
            "options": ["6 MSS", "12 MSS", "9 MSS", "1 MSS"],
            "answer": 0,
        },
        {
            "q": "What does TCP Tahoe do after a triple duplicate ACK?",
            "options": ["Sets cwnd to 1 MSS and enters slow start",
                        "Halves cwnd and continues linearly", "Doubles cwnd", "Does nothing"],
            "answer": 0,
        },
        {
            "q": "In the book's macroscopic model, the average throughput of a long-lived TCP Reno connection is about:",
            "options": ["0.75 * W / RTT", "W / RTT", "0.5 * W / RTT", "2 * W / RTT"],
            "answer": 0,
        },
    ],
}

SLOW_START = "slow start"
CONG_AVOID = "congestion avoidance"


def simulate(algorithm="reno", rounds=15, ssthresh=8, loss_events=None,
             capacity=None, loss_prob=0.0, seed=1):
    """Returns a list of dicts, one per round: round, cwnd, ssthresh, phase, event, note."""
    loss_events = dict(loss_events or {})
    rng = random.Random(seed)
    cwnd, phase = 1, SLOW_START
    history = []
    for rnd in range(1, rounds + 1):
        row = {"round": rnd, "cwnd": cwnd, "ssthresh": ssthresh, "phase": phase,
               "event": None, "note": ""}
        history.append(row)

        event = loss_events.get(rnd)
        if event is None and capacity is not None and cwnd >= capacity:
            event = "3dup"                      # the network drops a packet at capacity
        if event is None and loss_prob > 0 and rng.random() < loss_prob:
            event = "3dup"
        row["event"] = event

        if event == "timeout" or (event == "3dup" and algorithm == "tahoe"):
            ssthresh = max(cwnd // 2, 2)
            cwnd, phase = 1, SLOW_START
            row["note"] = f"{'timeout' if event == 'timeout' else 'triple duplicate ACK'}: " \
                          f"ssthresh = cwnd/2 = {ssthresh}, cwnd = 1 MSS, back to slow start"
        elif event == "3dup" and algorithm == "reno":
            ssthresh = max(cwnd // 2, 2)
            cwnd, phase = ssthresh + 3, CONG_AVOID
            row["note"] = (f"triple duplicate ACK: ssthresh = cwnd/2 = {ssthresh}, "
                           f"fast retransmit, cwnd = ssthresh + 3 MSS = {cwnd}, then grows linearly")
        elif event == "3dup":                   # plain AIMD: multiplicative decrease
            ssthresh = max(cwnd // 2, 2)
            cwnd, phase = ssthresh, CONG_AVOID
            row["note"] = f"triple duplicate ACK: cwnd halved to {cwnd}, then grows linearly"
        elif phase == SLOW_START:
            new = min(cwnd * 2, ssthresh)
            if new >= ssthresh:
                phase = CONG_AVOID
            row["note"] = f"slow start: cwnd doubles ({cwnd} -> {new})"
            cwnd = new
        else:
            row["note"] = f"congestion avoidance: cwnd + 1 MSS ({cwnd} -> {cwnd + 1})"
            cwnd += 1
    return history


def ascii_chart(history):
    """A text picture of cwnd per round, so the saw-tooth is visible in the terminal."""
    top = max(r["cwnd"] for r in history)
    lines = []
    for level in range(top, 0, -1):
        lines.append(f"{level:>3} |" + "".join(" # " if r["cwnd"] >= level else "   " for r in history))
    lines.append("    +" + "---" * len(history))
    lines.append("     " + "".join(f"{r['round']:>2} " for r in history) + "  <- round")
    return "\n".join(lines)


def reno_average_throughput(w_bytes, rtt_s):
    """Book (macroscopic model): average throughput = 0.75 * W / RTT."""
    return 0.75 * w_bytes / rtt_s


def run(inputs):
    """Every module has this shape: inputs in, steps + result out."""
    hist = simulate(inputs["algorithm"], int(inputs["rounds"]), int(inputs["ssthresh"]),
                    inputs["loss_events"], inputs["capacity"], float(inputs["loss_prob"]),
                    int(inputs["seed"]))
    mss, rtt = int(inputs["mss_bytes"]), float(inputs["rtt_ms"]) / 1000
    steps = [{"title": f"Start: algorithm = {inputs['algorithm']}, cwnd = 1 MSS, "
                       f"ssthresh = {inputs['ssthresh']} MSS",
              "detail": f"The send rate is roughly cwnd / RTT. With MSS = {mss} bytes and RTT = "
                        f"{inputs['rtt_ms']} ms, 1 MSS per RTT is {mss * 8 / rtt / 1000:.0f} kbps."}]
    for r in hist:
        detail = f"phase: {r['phase']}, ssthresh = {r['ssthresh']}\n{r['note']}"
        steps.append({"title": f"Round {r['round']}: cwnd = {r['cwnd']} MSS", "detail": detail})
    steps.append({"title": "The saw-tooth", "detail": ascii_chart(hist)})

    losses = [r["cwnd"] for r in hist if r["event"]]
    avg_rate = sum(r["cwnd"] for r in hist) / len(hist) * mss * 8 / rtt
    result = {"max_cwnd": max(r["cwnd"] for r in hist), "loss_events": len(losses),
              "cwnd_at_each_loss": losses,
              "average_rate_kbps": round(avg_rate / 1000, 1)}
    if losses:
        w = max(losses) * mss
        result["book_model_0.75W_over_RTT_kbps"] = round(reno_average_throughput(w, rtt) * 8 / 1000, 1)
    return {"steps": steps, "history": hist, "result": result}


if __name__ == "__main__":
    base = {"rounds": 15, "ssthresh": 8, "loss_events": {8: "3dup"}, "capacity": None,
            "loss_prob": 0.0, "seed": 1, "mss_bytes": 1460, "rtt_ms": 100}
    for alg in ["reno", "tahoe"]:
        out = run(dict(base, algorithm=alg))
        print(f"===== {alg}: the book's Figure 3.52 case (ssthresh 8, triple duplicate ACK after round 8) =====")
        print("cwnd per round:", [r["cwnd"] for r in out["history"]])
        print(out["steps"][-1]["detail"])
        print()
    out = run(dict(base, algorithm="aimd", rounds=40, loss_events={}, capacity=16))
    print("===== aimd: loss whenever cwnd reaches 16 MSS =====")
    print(out["steps"][-1]["detail"])
    print(out["result"])
    out = run(dict(base, algorithm="reno", rounds=40, loss_events={}, loss_prob=0.1, seed=3))
    print("\n===== reno with random loss (10% per round) =====")
    print("cwnd per round:", [r["cwnd"] for r in out["history"]])
    print(out["result"])