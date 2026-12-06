# sliding_window.py  -  Transport layer module (pipelining, Go-Back-N sliding window,
#                       TCP flow control with the receive window)
# Follows Kurose & Ross, 8th ed.:
#   Section 3.4.2 (pipelined protocols, sender utilization)
#   Section 3.4.3 (Go-Back-N, Figures 3.19 to 3.22)
#   Section 3.5.5 (flow control, rwnd)

MODULE = {
    "name": "Sliding Window and Flow Control",
    "layer": "Transport",
    "explanation": (
        "Stop-and-wait wastes the link: the sender is idle while it waits for each "
        "ACK. Pipelining lets the sender have up to N unacknowledged packets in "
        "flight. In Go-Back-N the window [base, base+N-1] slides forward as ACKs "
        "arrive, and a timeout makes the sender resend everything from base. "
        "TCP flow control adds a different limit: the receiver advertises its free "
        "buffer space (rwnd) and the sender keeps LastByteSent - LastByteAcked <= rwnd."
    ),
    "inputs": [
        {"name": "scenario", "label": "Scenario", "default": "gbn",
         "choices": ["utilization", "gbn", "flow_control"]},
        {"name": "window", "label": "Window size N (gbn, utilization)", "default": 4},
        {"name": "packets", "label": "Number of packets (gbn)", "default": 8},
        {"name": "lost", "label": "Packets lost the first time they are sent (gbn)", "default": [2]},
        {"name": "rcv_buffer", "label": "RcvBuffer in bytes (flow_control)", "default": 8},
        {"name": "total_bytes", "label": "Bytes to send (flow_control)", "default": 24},
        {"name": "read_rate", "label": "Bytes the receiving app reads per round (flow_control)", "default": 2},
    ],
    "quiz": [
        {
            "q": "In Go-Back-N with window size N, what is the highest sequence number the sender may use right now?",
            "options": ["base + N - 1", "base + N", "nextseqnum + N", "base - 1"],
            "answer": 0,
        },
        {
            "q": "In Go-Back-N, what does the receiver do with an out-of-order packet?",
            "options": ["Discards it and re-sends the ACK for the last in-order packet",
                        "Buffers it and ACKs it", "Sends a NAK", "Delivers it anyway"],
            "answer": 0,
        },
        {
            "q": "How does TCP compute rwnd?",
            "options": ["RcvBuffer - [LastByteRcvd - LastByteRead]",
                        "LastByteSent - LastByteAcked", "RcvBuffer + LastByteRead",
                        "LastByteRcvd - LastByteRead"],
            "answer": 0,
        },
    ],
}


# ------------------------------------------------------------- pipelining (3.4.2)
def utilization(n_packets, length_bits, rate_bps, rtt_s):
    """Sender utilization = fraction of time the sender is busy sending bits.
    Stop-and-wait (n = 1):  U = (L/R) / (RTT + L/R).
    Sending n packets before waiting multiplies it by n (book: 'essentially tripled'
    for n = 3)."""
    d_trans = length_bits / rate_bps
    return n_packets * d_trans / (rtt_s + d_trans)


def run_utilization(window):
    L, R, RTT = 8000, 1e9, 0.030          # the book's cross-country example
    d = L / R
    steps = [
        {"title": "The book's example: 1 Gbps link, RTT = 30 ms, packet = 1,000 bytes",
         "detail": f"dtrans = L/R = {L} bits / {R:.0e} bits/s = {d * 1e6:g} microseconds"},
        {"title": "Stop-and-wait: send one packet, then wait for its ACK",
         "detail": f"Usender = (L/R) / (RTT + L/R) = {d * 1000:g} ms / {(RTT + d) * 1000:.3f} ms "
                   f"= {utilization(1, L, R, RTT):.5f}\n"
                   f"Throughput = 1,000 bytes per {(RTT + d) * 1000:.3f} ms = "
                   f"{L / (RTT + d) / 1000:.0f} kbps on a 1 Gbps link"},
        {"title": f"Pipelined: send {window} packets before waiting",
         "detail": f"Usender = {window} * (L/R) / (RTT + L/R) = {utilization(window, L, R, RTT):.5f}\n"
                   f"That is {window} times the stop-and-wait utilization."},
    ]
    return {"steps": steps,
            "result": {"stop_and_wait": round(utilization(1, L, R, RTT), 5),
                       "pipelined": round(utilization(window, L, R, RTT), 5)}}


# ------------------------------------------------------------- Go-Back-N (3.4.3)
def window_view(base, nextseq, n, total):
    """One character per sequence number, like Figure 3.19:
       A = already ACKed, S = sent but not yet ACKed,
       U = usable (can be sent now), _ = not usable yet."""
    out = []
    for seq in range(total):
        if seq < base:
            out.append("A")
        elif seq < nextseq:
            out.append("S")
        elif seq < base + n:
            out.append("U")
        else:
            out.append("_")
    return " ".join(out)


def run_gbn(n, total, lost):
    """Sender (Figure 3.20) and receiver (Figure 3.21), played round by round.
    Packets in `lost` are lost the first time they are sent (and only then)."""
    lost = set(lost)
    base = nextseq = 0
    expected = 0                     # receiver: expectedseqnum
    steps = []
    delivered = []
    rnd = 0
    while base < total and rnd < 50:
        rnd += 1
        sent = []
        while nextseq < base + n and nextseq < total:      # window not full
            sent.append(nextseq)
            nextseq += 1
        steps.append({"title": f"Round {rnd}: sender transmits {sent if sent else 'nothing new'}",
                      "detail": f"base={base}, nextseqnum={nextseq}, N={n}\n"
                                f"{window_view(base, nextseq, n, total)}"})
        acks = []
        for p in sent:
            if p in lost:
                lost.discard(p)
                steps.append({"title": f"pkt{p} is lost (X)", "detail": ""})
                continue
            if p == expected:
                delivered.append(p)
                expected += 1
                acks.append(p)
                steps.append({"title": f"Receiver gets pkt{p} in order: delivers it, sends ACK{p}",
                              "detail": ""})
            else:
                acks.append(expected - 1)
                steps.append({"title": f"Receiver gets pkt{p} out of order (expects {expected}): "
                                       f"discards it, re-sends ACK{expected - 1}", "detail": ""})
        progressed = False
        for a in acks:
            if a + 1 > base:                      # cumulative ACK
                base = a + 1
                progressed = True
                steps.append({"title": f"Sender gets ACK{a}: base = {base}, window slides",
                              "detail": f"{window_view(base, nextseq, n, total)}"})
            else:
                steps.append({"title": f"Sender gets duplicate ACK{a}: no change", "detail": ""})
        if base < nextseq and not progressed:
            steps.append({"title": f"Timeout: go back N. Resend pkt{base} to pkt{nextseq - 1}",
                          "detail": "The timer belongs to the oldest unacknowledged packet."})
            nextseq = base
    return {"steps": steps,
            "result": {"delivered_in_order": delivered, "rounds": rnd, "final_base": base}}


# ------------------------------------------------------------- flow control (3.5.5)
def run_flow_control(rcv_buffer, total, read_rate):
    last_byte_sent = last_byte_acked = 0     # at the sender (A)
    last_byte_rcvd = last_byte_read = 0      # at the receiver (B), bytes counted from 0
    rwnd = rcv_buffer                        # B starts by advertising RcvBuffer
    steps = [{"title": "Start", "detail": f"RcvBuffer = {rcv_buffer}, rwnd = {rwnd} (initially rwnd = RcvBuffer)"}]
    rnd = 0
    max_in_buffer = 0
    while last_byte_acked < total and rnd < 200:
        rnd += 1
        remaining = total - last_byte_sent
        if rwnd > 0:
            n = min(rwnd, remaining)
            kind = f"sends {n} bytes (LastByteSent - LastByteAcked must stay <= rwnd = {rwnd})"
        else:
            n = min(1, remaining)
            kind = "rwnd = 0, so it sends a 1-byte segment to keep the connection alive"
        last_byte_sent += n
        free = rcv_buffer - (last_byte_rcvd - last_byte_read)
        accepted = min(n, free)
        last_byte_rcvd += accepted
        last_byte_acked += accepted
        last_byte_sent = last_byte_acked      # bytes B had no room for will be sent again later
        rwnd = rcv_buffer - (last_byte_rcvd - last_byte_read)
        in_buf = last_byte_rcvd - last_byte_read
        max_in_buffer = max(max_in_buffer, in_buf)
        steps.append({"title": f"Round {rnd}: A {kind}",
                      "detail": f"B accepts {accepted} bytes. LastByteRcvd = {last_byte_rcvd}, "
                                f"LastByteRead = {last_byte_read}\n"
                                f"B's ACK carries rwnd = {rcv_buffer} - [{last_byte_rcvd} - {last_byte_read}] = {rwnd}"})
        read = min(read_rate, last_byte_rcvd - last_byte_read)
        last_byte_read += read
        steps.append({"title": f"B's application reads {read} bytes", "detail": f"LastByteRead = {last_byte_read}"})
    return {"steps": steps,
            "result": {"rounds": rnd, "bytes_acked": last_byte_acked,
                       "max_bytes_in_buffer": max_in_buffer, "buffer_ever_overflowed": max_in_buffer > rcv_buffer}}


def run(inputs):
    """Every module has this shape: inputs in, steps + result out."""
    sc = inputs["scenario"]
    if sc == "utilization":
        return run_utilization(int(inputs["window"]))
    if sc == "gbn":
        return run_gbn(int(inputs["window"]), int(inputs["packets"]), inputs["lost"])
    return run_flow_control(int(inputs["rcv_buffer"]), int(inputs["total_bytes"]), int(inputs["read_rate"]))


if __name__ == "__main__":
    for sc in ["utilization", "gbn", "flow_control"]:
        inp = {"scenario": sc, "window": 4 if sc == "gbn" else 3, "packets": 8, "lost": [2],
               "rcv_buffer": 8, "total_bytes": 24, "read_rate": 2}
        out = run(inp)
        print("=====", sc, "=====")
        for s in out["steps"]:
            print(s["title"])
            if s["detail"]:
                print("   " + s["detail"].replace("\n", "\n   "))
        print(out["result"], "\n")