# tcp_reliable.py  -  Transport layer module (TCP reliable data transfer:
#                     RTT estimation, timeout, retransmission, fast retransmit)
# Follows Kurose & Ross, 8th ed., Section 3.5.3 (RTT estimation and timeout) and
# Section 3.5.4 (Reliable data transfer: simplified sender, scenarios,
# doubling the timeout interval, fast retransmit).

MODULE = {
    "name": "TCP Reliable Data Transfer",
    "layer": "Transport",
    "explanation": (
        "TCP recovers from lost segments with a timer. The timeout is set from an "
        "estimate of the round-trip time: TimeoutInterval = EstimatedRTT + 4 * DevRTT. "
        "When the timer expires the sender retransmits the oldest unacknowledged "
        "segment and doubles the interval. Three duplicate ACKs trigger a fast "
        "retransmit before the timer expires. ACKs are cumulative."
    ),
    "inputs": [
        {"name": "scenario", "label": "Scenario", "default": "fast_retransmit",
         "choices": ["rtt", "lost_ack", "segment_100_not_retransmitted",
                     "cumulative_ack", "timeout_doubling", "fast_retransmit"]},
        {"name": "samples", "label": "SampleRTT values in ms (scenario 'rtt')",
         "default": [120, 90, 150, 110]},
        {"name": "est0", "label": "Starting EstimatedRTT in ms (scenario 'rtt')", "default": 100},
        {"name": "dev0", "label": "Starting DevRTT in ms (scenario 'rtt')", "default": 0},
    ],
    "quiz": [
        {
            "q": "How is TCP's TimeoutInterval computed?",
            "options": ["EstimatedRTT + 4 * DevRTT", "EstimatedRTT only",
                        "2 * SampleRTT", "DevRTT + 4 * EstimatedRTT"],
            "answer": 0,
        },
        {
            "q": "How many duplicate ACKs make the sender do a fast retransmit?",
            "options": ["3", "1", "2", "4"],
            "answer": 0,
        },
        {
            "q": "After a timeout, what happens to the next timeout interval?",
            "options": ["It is doubled", "It is halved", "It stays the same", "It is set to 1 second"],
            "answer": 0,
        },
    ],
}

ALPHA = 0.125   # weight for EstimatedRTT (book: alpha = 1/8)
BETA = 0.25     # weight for DevRTT (book: beta = 0.25)


# ---------------------------------------------------------------- RTT and timeout
def rtt_update(estimated, dev, sample):
    """One update. The book gives:
        EstimatedRTT = (1 - alpha) * EstimatedRTT + alpha * SampleRTT
        DevRTT       = (1 - beta)  * DevRTT + beta * |SampleRTT - EstimatedRTT|
        TimeoutInterval = EstimatedRTT + 4 * DevRTT
    DevRTT here uses the EstimatedRTT from before this update."""
    new_dev = (1 - BETA) * dev + BETA * abs(sample - estimated)
    new_est = (1 - ALPHA) * estimated + ALPHA * sample
    return new_est, new_dev, new_est + 4 * new_dev


def run_rtt(samples, est0, dev0):
    steps = [{"title": "Start", "detail":
              f"EstimatedRTT = {est0} ms, DevRTT = {dev0} ms\n"
              f"(The book does not say how to pick the first values; these are the "
              f"starting points you chose. The book recommends an initial "
              f"TimeoutInterval of 1 second.)"}]
    est, dev = float(est0), float(dev0)
    timeout = est + 4 * dev
    for n, s in enumerate(samples, 1):
        old_est = est
        est, dev, timeout = rtt_update(est, dev, s)
        steps.append({"title": f"SampleRTT #{n} = {s} ms",
                      "detail": f"DevRTT = 0.75 * DevRTT + 0.25 * |{s} - {old_est:.2f}| = {dev:.2f} ms\n"
                                f"EstimatedRTT = 0.875 * {old_est:.2f} + 0.125 * {s} = {est:.2f} ms\n"
                                f"TimeoutInterval = {est:.2f} + 4 * {dev:.2f} = {timeout:.2f} ms"})
    return {"steps": steps, "result": {"estimated_rtt": round(est, 2), "dev_rtt": round(dev, 2),
                                       "timeout_interval": round(timeout, 2)}}


# ---------------------------------------------------------------- sender / receiver
class Receiver:
    """Host B. ACK = next byte it is waiting for (cumulative ACKs). It keeps
    out-of-order bytes, the approach the book says is taken in practice."""

    def __init__(self, first_seq, log):
        self.next_expected = first_seq
        self.buffer = {}          # out-of-order segments: seq -> length
        self.log = log

    def receive(self, seq, length):
        if seq == self.next_expected:
            self.next_expected += length
            while self.next_expected in self.buffer:
                self.next_expected += self.buffer.pop(self.next_expected)
            note = "in order"
        elif seq < self.next_expected:
            note = "duplicate, bytes already received: discarded"
        else:
            self.buffer[seq] = length
            note = f"gap, still waiting for byte {self.next_expected}; keeps the out-of-order bytes"
        self.log(f"B receives seq={seq}, {length} bytes ({note}); sends ACK={self.next_expected}")
        return self.next_expected


class Sender:
    """Host A. Variables from the book's simplified sender (Figure 3.33):
    SendBase, NextSeqNum, and a single timer for the oldest unacknowledged segment."""

    def __init__(self, first_seq, timeout, log):
        self.send_base = first_seq
        self.next_seq = first_seq
        self.unacked = []         # [(seq, length)] oldest first
        self.base_timeout = timeout
        self.timeout = timeout
        self.timer_running = False
        self.dup_acks = 0
        self.log = log

    def send(self, length):
        seq = self.next_seq
        self.unacked.append((seq, length))
        self.next_seq += length
        msg = f"A sends seq={seq}, {length} bytes"
        if not self.timer_running:
            self.timer_running = True
            msg += f"; timer started ({self.timeout:g} s)"
        self.log(msg)
        return seq, length

    def on_timeout(self):
        seq, length = self.unacked[0]
        self.timeout *= 2
        self.log(f"A: timeout. Retransmits the oldest unacknowledged segment seq={seq}; "
                 f"restarts the timer with the interval doubled to {self.timeout:g} s")
        return seq, length

    def on_ack(self, y):
        """Returns a segment to fast-retransmit, or None."""
        if y > self.send_base:
            self.send_base = y
            self.unacked = [(s, l) for s, l in self.unacked if s + l > y]
            self.dup_acks = 0
            self.timeout = self.base_timeout
            if self.unacked:
                self.log(f"A receives ACK={y}: SendBase = {y}; segments are still unacknowledged, timer restarted")
            else:
                self.timer_running = False
                self.log(f"A receives ACK={y}: SendBase = {y}; everything acknowledged, timer stopped")
            return None
        self.dup_acks += 1
        self.log(f"A receives duplicate ACK={y} (duplicate number {self.dup_acks})")
        if self.dup_acks == 3 and self.unacked:
            seq, length = self.unacked[0]
            self.log(f"A: 3 duplicate ACKs. Fast retransmit: resends seq={seq} before its timer expires")
            return seq, length
        return None


# ---------------------------------------------------------------- the book's scenarios
def scenario_lost_ack(a, b, log):                       # Figure 3.34
    seg = a.send(8)
    b.receive(*seg)
    log("The ACK=100 is lost on the way back (X)")
    seg = a.on_timeout()
    ack = b.receive(*seg)
    a.on_ack(ack)


def scenario_segment_100_not_retransmitted(a, b, log):  # Figure 3.35
    s1, s2 = a.send(8), a.send(20)
    b.receive(*s1)
    b.receive(*s2)
    log("Both ACKs (100 and 120) are lost before the timeout (X)")
    seg = a.on_timeout()
    ack = b.receive(*seg)
    a.on_ack(ack)
    log("Only seq=92 was retransmitted: the ACK for the second segment arrived "
        "before the new timeout, so seq=100 is not retransmitted")


def scenario_cumulative_ack(a, b, log):                 # Figure 3.36
    s1, s2 = a.send(8), a.send(20)
    b.receive(*s1)
    log("The ACK=100 is lost (X)")
    ack = b.receive(*s2)
    a.on_ack(ack)
    log("ACK=120 arrived just before the timeout: byte 119 and everything before it "
        "were received, so nothing is retransmitted")


def scenario_timeout_doubling(a, b, log):               # Section 3.5.4
    a.send(8)
    log("The segment is lost every time (X)")
    for _ in range(2):
        a.on_timeout()


def scenario_fast_retransmit(a, b, log):                # Figure 3.37
    s1 = a.send(8)
    s2 = a.send(20)
    s3, s4, s5 = a.send(15), a.send(6), a.send(16)
    acks = [b.receive(*s1)]
    log("seq=100 is lost in the network (X)")
    for s in (s3, s4, s5):
        acks.append(b.receive(*s))
    fast = None
    for y in acks:
        fast = a.on_ack(y) or fast
    if fast:
        ack = b.receive(*fast)
        a.on_ack(ack)


SCENARIOS = {
    "lost_ack": ("Retransmission due to a lost acknowledgment (Figure 3.34)",
                 8, 1.0, scenario_lost_ack),
    "segment_100_not_retransmitted": ("Segment 100 not retransmitted (Figure 3.35)",
                                      8, 1.0, scenario_segment_100_not_retransmitted),
    "cumulative_ack": ("A cumulative acknowledgment avoids retransmission (Figure 3.36)",
                       8, 1.0, scenario_cumulative_ack),
    "timeout_doubling": ("Doubling the timeout interval (starting at 0.75 s, as in the book)",
                         8, 0.75, scenario_timeout_doubling),
    "fast_retransmit": ("Fast retransmit (Figure 3.37)",
                        8, 1.0, scenario_fast_retransmit),
}
FIRST_SEQ = 92   # the book's examples start at sequence number 92


def run(inputs):
    """Every module has this shape: inputs in, steps + result out."""
    name = inputs["scenario"]
    if name == "rtt":
        return run_rtt(inputs["samples"], inputs["est0"], inputs["dev0"])

    title, _, timeout, script = SCENARIOS[name]
    steps = [{"title": f"Scenario: {title}", "detail": ""}]
    log = lambda text: steps.append({"title": text, "detail": ""})
    a = Sender(FIRST_SEQ, timeout, log)
    b = Receiver(FIRST_SEQ, log)
    script(a, b, log)
    return {"steps": steps,
            "result": {"send_base": a.send_base, "unacknowledged": list(a.unacked),
                       "receiver_next_expected": b.next_expected}}


if __name__ == "__main__":
    print("== RTT and timeout ==")
    out = run({"scenario": "rtt", "samples": [120, 90, 150, 110], "est0": 100, "dev0": 0})
    for s in out["steps"]:
        print(s["title"] + "\n  " + s["detail"].replace("\n", "\n  "))
    print(out["result"], "\n")
    for name in SCENARIOS:
        out = run({"scenario": name})
        print("==", out["steps"][0]["title"].replace("Scenario: ", ""), "==")
        for s in out["steps"][1:]:
            print("  " + s["title"])
        print("  result:", out["result"], "\n")