# quizzes.py - quiz bank for the whole lab (same shared module format)
QUESTIONS = [
    {"layer": "Network", "q": "How many bits are used for the host part in a /26 network?",
     "options": ["6", "26", "32", "10"], "answer": 0, "why": "32 - 26 = 6 host bits."},
    {"layer": "Network", "q": "How many usable hosts are in a /26 network?",
     "options": ["64", "62", "30", "126"], "answer": 1, "why": "2^6 - 2 = 62 (network and broadcast are not usable)."},
    {"layer": "Network", "q": "What does a router do to the TTL of every packet it forwards?",
     "options": ["Resets it to 64", "Lowers it by 1", "Doubles it", "Ignores it"], "answer": 1,
     "why": "TTL stops packets from looping forever; at 0 the packet is dropped."},
    {"layer": "Network", "q": "Two routes match a packet: 10.0.0.0/8 and 10.0.2.0/24. Which one is used?",
     "options": ["10.0.0.0/8", "10.0.2.0/24", "Whichever is listed first", "Neither"], "answer": 1,
     "why": "Longest-prefix match: the most specific route wins."},
    {"layer": "Link", "q": "What does ARP find out?",
     "options": ["The MAC address for an IP address", "The IP address for a name", "The route to a network",
                 "The port of a service"], "answer": 0, "why": "ARP maps IP -> MAC inside one subnet."},
    {"layer": "Link", "q": "What does a learning switch store in its table?",
     "options": ["IP address -> port", "MAC address -> port", "Name -> IP", "Port -> protocol"], "answer": 1,
     "why": "It learns the source MAC of each frame and the port it arrived on."},
    {"layer": "Link", "q": "What is the CRC in an Ethernet frame for?",
     "options": ["Encryption", "Detecting corrupted frames", "Choosing the route", "Counting hops"], "answer": 1,
     "why": "The receiver recomputes it; a mismatch means the frame was damaged."},
    {"layer": "Application", "q": "Which protocol turns www.example.lab into an IP address?",
     "options": ["ARP", "DHCP", "DNS", "HTTP"], "answer": 2, "why": "DNS, usually over UDP port 53."},
    {"layer": "Transport", "q": "In what order does the TCP three-way handshake go?",
     "options": ["SYN, SYN-ACK, ACK", "ACK, SYN, FIN", "SYN, ACK, SYN-ACK", "FIN, ACK, SYN"], "answer": 0,
     "why": "Client SYN, server SYN-ACK, client ACK."},
    {"layer": "Transport", "q": "A TCP sender does not get an ACK in time. What does it do?",
     "options": ["Gives up at once", "Retransmits the segment", "Changes its IP", "Sends a DNS query"], "answer": 1,
     "why": "Retransmission after a timeout is how TCP is reliable over a lossy network."},
    {"layer": "Security", "q": "One host sends SYN packets to 20 different ports on a server within a second. What is it?",
     "options": ["A DNS lookup", "A port scan", "A normal web visit", "A DHCP request"], "answer": 1,
     "why": "Many different destination ports in a short time is the port-scan pattern."},
    {"layer": "Security", "q": "A firewall rule says: deny 10.0.1.66 -> 10.0.2.80. What happens to the scan?",
     "options": ["The IDS is switched off", "The probes are dropped at the router", "The server answers faster",
                 "Nothing changes"], "answer": 1, "why": "The router checks the rule and drops matching packets."},
    {"layer": "Security", "q": "An IDS alert fires but the attack traffic keeps coming. Is the IDS broken?",
     "options": ["Yes", "No - an IDS detects, a firewall blocks", "Yes, it must block too", "No - alerts stop traffic"],
     "answer": 1, "why": "Detection and prevention are separate jobs."},
]

MODULE = {"name": "Quiz", "layer": "All layers",
          "explanation": "Check what you learned. Pick one answer per question.",
          "inputs": [{"name": "layer", "label": "Layer (or all)", "default": "all"}],
          "quiz": QUESTIONS}


def questions(layer="all"):
    return [q for q in QUESTIONS if layer in ("all", q["layer"])]


def run(inputs):
    """inputs: {"layer": "all", "answers": {question_index: chosen_option_index}}"""
    qs = questions(inputs.get("layer", "all"))
    answers = inputs.get("answers", {})
    steps, score = [], 0
    for i, q in enumerate(qs):
        chosen = answers.get(i, answers.get(str(i)))
        ok = chosen == q["answer"]
        score += ok
        steps.append({"title": q["q"], "detail": ("Correct. " if ok else "Not quite. ") + q["why"]})
    return {"steps": steps, "result": {"score": score, "total": len(qs)}}


if __name__ == "__main__":
    qs, answers = questions(), {}
    for i, q in enumerate(qs):
        print(f"\n{i + 1}. [{q['layer']}] {q['q']}")
        for j, o in enumerate(q["options"]):
            print(f"   {j + 1}) {o}")
        try:
            answers[i] = int(input("> ")) - 1
        except ValueError:
            answers[i] = -1
    out = run({"answers": answers})
    for s in out["steps"]:
        print("-", s["detail"])
    print("Score:", out["result"])
