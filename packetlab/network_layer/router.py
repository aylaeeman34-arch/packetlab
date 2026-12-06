# router.py  -  Network layer module (forwarding table, longest prefix matching, TTL)
# Follows Kurose & Ross, 8th ed., Section 4.2.1 (Input Port Processing and
# Destination-Based Forwarding) and the TTL field in Section 4.3.1.

from packetlab.network_layer.subnet_planner import ip_to_int, to_bytes_binary

MODULE = {
    "name": "Router: Longest Prefix Match",
    "layer": "Network",
    "explanation": (
        "A router does not keep one entry per address. Its forwarding table holds "
        "prefixes. The router matches the first bits of the packet's destination "
        "address against each prefix. If more than one entry matches, it uses the "
        "longest matching prefix. If none match, the packet goes to the default "
        "link. Each router also decrements the TTL, and drops the datagram if it "
        "reaches 0."
    ),
    "inputs": [
        {"name": "dest", "label": "Destination IP address", "default": "200.23.24.170"},
        {"name": "ttl", "label": "TTL", "default": 64},
    ],
    "quiz": [
        {
            "q": "A destination matches a 21-bit prefix and a 24-bit prefix. Which link does the router use?",
            "options": ["The 24-bit entry", "The 21-bit entry", "The default link", "It drops the packet"],
            "answer": 0,
        },
        {
            "q": "What does a router do when the TTL reaches 0?",
            "options": ["Drops the datagram", "Forwards it anyway", "Resets TTL to 64", "Sends it back"],
            "answer": 0,
        },
    ],
}

# The book's example table (Section 4.2.1), written as prefix/length.
#   11001000 00010111 00010     -> link 0   (21 bits)
#   11001000 00010111 00011000  -> link 1   (24 bits)
#   11001000 00010111 00011     -> link 2   (21 bits)
#   otherwise                   -> link 3
BOOK_TABLE = [
    ("200.23.16.0", 21, 0),
    ("200.23.24.0", 24, 1),
    ("200.23.24.0", 21, 2),
]
DEFAULT_LINK = 3


def prefix_bits(ip, length):
    """The first `length` bits of an address as a string of 0s and 1s."""
    return format(ip_to_int(ip), "032b")[:length]


def lookup(dest, table=BOOK_TABLE, default=DEFAULT_LINK):
    """Longest prefix match. Returns (link, matching entries, all checks)."""
    dest_bits = format(ip_to_int(dest), "032b")
    checks = []
    matches = []
    for ip, length, link in table:
        entry_bits = prefix_bits(ip, length)
        matched = dest_bits[:length] == entry_bits
        checks.append({"prefix": f"{ip}/{length}", "link": link,
                       "bits": entry_bits, "matched": matched})
        if matched:
            matches.append((length, link, f"{ip}/{length}"))
    if matches:
        length, link, name = max(matches)
        return link, name, checks
    return default, None, checks


def run(inputs, table=BOOK_TABLE, default=DEFAULT_LINK):
    """Every module has this shape: inputs in, steps + result out."""
    dest = inputs["dest"]
    ttl = int(inputs["ttl"])
    steps = []

    steps.append({"title": "Read the destination address and the TTL",
                  "detail": f"{dest} = {to_bytes_binary(ip_to_int(dest))}\nTTL = {ttl}"})

    ttl -= 1
    if ttl <= 0:
        steps.append({"title": "Decrement the TTL",
                      "detail": f"TTL is now {max(ttl, 0)}. It reached 0, so the router must drop the datagram."})
        return {"steps": steps,
                "result": {"action": "dropped (TTL reached 0)", "link": None, "ttl": 0}}
    steps.append({"title": "Decrement the TTL",
                  "detail": f"TTL is now {ttl}"})

    link, best, checks = lookup(dest, table, default)
    for c in checks:
        verdict = "MATCH" if c["matched"] else "no match"
        steps.append({"title": f"Compare with {c['prefix']} (link {c['link']})",
                      "detail": f"first {len(c['bits'])} bits of the entry = {c['bits']}\n"
                                f"first {len(c['bits'])} bits of the destination = "
                                f"{format(ip_to_int(dest), '032b')[:len(c['bits'])]}\n{verdict}"})

    if best:
        steps.append({"title": "Several entries may match: pick the longest prefix",
                      "detail": f"Longest match is {best}, so forward to link {link}"})
    else:
        steps.append({"title": "No prefix matched",
                      "detail": f"Use the default entry: forward to link {link}"})

    return {"steps": steps,
            "result": {"action": "forwarded", "link": link, "matched_prefix": best, "ttl": ttl}}


def loop_demo(ttl):
    """Two routers send a datagram back and forth. TTL stops it circulating forever."""
    lines = []
    router = 1
    while True:
        ttl -= 1
        if ttl <= 0:
            lines.append(f"Router {router}: TTL reached 0, datagram dropped")
            return lines
        lines.append(f"Router {router}: TTL is now {ttl}, forwards to the other router")
        router = 2 if router == 1 else 1


if __name__ == "__main__":
    # The two addresses used in the book's discussion
    for dest in ["200.23.22.161", "200.23.24.170", "199.31.0.1"]:
        out = run({"dest": dest, "ttl": 64})
        print(f"--- {dest} ---")
        for i, s in enumerate(out["steps"], 1):
            print(f"Step {i}: {s['title']}\n{s['detail']}")
        print("Result:", out["result"], "\n")
    print("--- TTL expiry ---")
    print(run({"dest": "200.23.24.170", "ttl": 1})["result"])
    print("--- Routing loop, TTL 4 ---")
    print("\n".join(loop_demo(4)))