# tcp_connection.py  -  Transport layer module (TCP connection management,
#                       sequence numbers and acknowledgment numbers)
# Follows Kurose & Ross, 8th ed., Section 3.5.2 (sequence and ack numbers,
# Telnet example) and Section 3.5.6 (TCP connection management).

MODULE = {
    "name": "TCP Connection: Handshake, Data, Teardown",
    "layer": "Transport",
    "explanation": (
        "TCP opens a connection with a three-way handshake: SYN, then SYNACK, then "
        "ACK. Data is numbered byte by byte: a segment's sequence number is the "
        "number of its first byte, and the acknowledgment number is the next byte "
        "the receiver is waiting for (cumulative acknowledgments). Either side can "
        "close the connection with a FIN, which the other side acknowledges."
    ),
    "inputs": [
        {"name": "client_isn", "label": "Client initial sequence number", "default": 42},
        {"name": "server_isn", "label": "Server initial sequence number", "default": 79},
        {"name": "message", "label": "Data the client sends", "default": "Hello TCP!"},
        {"name": "mss", "label": "MSS (max data bytes per segment)", "default": 4},
        {"name": "port_open", "label": "Is the server listening? (True/False)", "default": True},
    ],
    "quiz": [
        {
            "q": "What does the server put in the acknowledgment field of the SYNACK?",
            "options": ["client_isn + 1", "server_isn + 1", "client_isn", "0"],
            "answer": 0,
        },
        {
            "q": "A host has received bytes 0 to 535 and bytes 900 to 1,000. What ACK number does it send?",
            "options": ["536", "1001", "900", "535"],
            "answer": 0,
        },
        {
            "q": "A SYN arrives for a port where nothing is listening. What does the host send back?",
            "options": ["A segment with the RST bit set", "A SYNACK", "Nothing", "A FIN"],
            "answer": 0,
        },
    ],
}


def seg(sender, receiver, label, seq=None, ack=None, data=b""):
    """One TCP segment, described the way the book writes it."""
    return {"from": sender, "to": receiver, "label": label,
            "seq": seq, "ack": ack, "data": data}


def describe(s):
    parts = [s["label"]]
    if s["seq"] is not None:
        parts.append(f"seq={s['seq']}")
    if s["ack"] is not None:
        parts.append(f"ack={s['ack']}")
    if s["data"]:
        parts.append(f"data={s['data'].decode(errors='replace')!r} ({len(s['data'])} bytes)")
    return f"{s['from']} -> {s['to']}:  " + ", ".join(parts)


def split_into_segments(first_seq, data, mss):
    """Number every byte; each segment's seq is the number of its first byte."""
    out = []
    for i in range(0, len(data), mss):
        chunk = data[i:i + mss]
        out.append((first_seq + i, chunk))
    return out


def run(inputs):
    """Every module has this shape: inputs in, steps + result out."""
    client_isn = int(inputs["client_isn"])
    server_isn = int(inputs["server_isn"])
    data = str(inputs["message"]).encode()
    mss = int(inputs["mss"])
    port_open = inputs.get("port_open", True)
    steps, segments = [], []

    def add(title, s=None, detail="", client=None, server=None):
        if s:
            segments.append(s)
            detail = describe(s) + ("\n" + detail if detail else "")
        states = []
        if client:
            states.append(f"client state: {client}")
        if server:
            states.append(f"server state: {server}")
        if states:
            detail += ("\n" if detail else "") + "   ".join(states)
        steps.append({"title": title, "detail": detail})

    # ---- Three-way handshake (Section 3.5.6, Figure 3.39) ----
    add("Step 1: client sends a SYN",
        seg("client", "server", "SYN=1", seq=client_isn),
        "No application data. The client chose client_isn.",
        client="CLOSED -> SYN_SENT", server="LISTEN" if port_open else "(no socket)")

    if not port_open:
        add("The server has no socket for this port: it replies with a reset",
            seg("server", "client", "RST=1"),
            "'I don't have a socket for that segment. Please do not resend the segment.'")
        return {"steps": steps, "segments": segments,
                "result": {"connected": False, "reason": "RST: nothing listening on that port"}}

    add("Step 2: server sends a SYNACK (connection granted)",
        seg("server", "client", "SYN=1", seq=server_isn, ack=client_isn + 1),
        "ack = client_isn + 1. The server chose its own initial number, server_isn.",
        server="LISTEN -> SYN_RCVD")

    c_next = client_isn + 1      # next byte number the client will send
    s_next = server_isn + 1      # next byte number the server will send
    add("Step 3: client sends an ACK",
        seg("client", "server", "SYN=0", seq=c_next, ack=s_next),
        "ack = server_isn + 1. SYN is 0 because the connection is established.",
        client="SYN_SENT -> ESTABLISHED", server="SYN_RCVD -> ESTABLISHED")

    # ---- Data with sequence and acknowledgment numbers (Section 3.5.2) ----
    for seq, chunk in split_into_segments(c_next, data, mss):
        add(f"Client sends bytes {seq} to {seq + len(chunk) - 1}",
            seg("client", "server", "data", seq=seq, ack=s_next, data=chunk))
        c_next = seq + len(chunk)
        add("Server acknowledges: the ACK number is the next byte it is waiting for",
            seg("server", "client", "ACK", seq=s_next, ack=c_next),
            f"cumulative ACK: everything before byte {c_next} has arrived")

    # ---- Teardown (Section 3.5.6, Figure 3.40) ----
    add("Client application closes: client sends a FIN",
        seg("client", "server", "FIN=1"), client="ESTABLISHED -> FIN_WAIT_1")
    add("Server acknowledges the FIN",
        seg("server", "client", "ACK"),
        client="FIN_WAIT_1 -> FIN_WAIT_2", server="ESTABLISHED -> CLOSE_WAIT")
    add("Server sends its own FIN",
        seg("server", "client", "FIN=1"), server="CLOSE_WAIT -> LAST_ACK")
    add("Client acknowledges the server's FIN",
        seg("client", "server", "ACK"),
        "TIME_WAIT lets the client resend this last ACK if it is lost.",
        client="FIN_WAIT_2 -> TIME_WAIT", server="LAST_ACK -> CLOSED")
    add("After the wait, the client closes",
        None, "The time in TIME_WAIT is implementation-dependent (typically 30 s, 1 min or 2 min).",
        client="TIME_WAIT -> CLOSED")

    return {"steps": steps, "segments": segments,
            "result": {"connected": True, "bytes_sent": len(data),
                       "data_segments": len(split_into_segments(client_isn + 1, data, mss)),
                       "final_client_seq": c_next}}


def book_file_example():
    """Section 3.5.2: a 500,000-byte file, MSS 1,000, first byte numbered 0."""
    segs = split_into_segments(0, bytes(500_000), 1000)
    return len(segs), [s for s, _ in segs[:3]]


def book_telnet_example():
    """Figure 3.31: client starts at 42, server at 79, user types 'C'."""
    return [
        seg("client", "server", "data", seq=42, ack=79, data=b"C"),
        seg("server", "client", "data (ACK piggybacked)", seq=79, ack=43, data=b"C"),
        seg("client", "server", "ACK", seq=43, ack=80),
    ]


if __name__ == "__main__":
    n, first = book_file_example()
    print(f"Book file example: {n} segments, first seq numbers {first}  (book: 500, 0, 1000, 2000)\n")
    print("Book Telnet example (Figure 3.31):")
    for s in book_telnet_example():
        print("  ", describe(s))
    print()
    out = run({"client_isn": 42, "server_isn": 79, "message": "Hello TCP!", "mss": 4, "port_open": True})
    for i, s in enumerate(out["steps"], 1):
        print(f"{i}. {s['title']}\n   " + s["detail"].replace("\n", "\n   "))
    print("\n", out["result"], "\n")
    closed = run({"client_isn": 42, "server_isn": 79, "message": "x", "mss": 4, "port_open": False})
    print("Closed port:", closed["result"])