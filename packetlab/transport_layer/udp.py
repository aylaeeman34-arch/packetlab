# udp.py  -  Transport layer module (UDP segment and checksum)
# Follows Kurose & Ross, 8th ed., Section 3.3 (UDP Segment Structure, UDP Checksum).

MODULE = {
    "name": "UDP Segment and Checksum",
    "layer": "Transport",
    "explanation": (
        "A UDP segment has a header of four 2-byte fields (source port, destination "
        "port, length, checksum) followed by the application data. The sender adds "
        "up all the 16-bit words, wrapping any overflow around, and takes the 1s "
        "complement of the sum. That is the checksum. The receiver adds all the "
        "words including the checksum: if no errors were introduced, the sum is "
        "1111111111111111. UDP only detects errors, it does not recover from them."
    ),
    "inputs": [
        {"name": "src_port", "label": "Source port", "default": 5000},
        {"name": "dst_port", "label": "Destination port", "default": 53},
        {"name": "message", "label": "Application data", "default": "hello"},
        {"name": "flip_bit", "label": "Flip this bit in transit (-1 = none)", "default": -1},
    ],
    "quiz": [
        {
            "q": "How many fields does the UDP header have, and how big is each?",
            "options": ["4 fields, 2 bytes each", "4 fields, 4 bytes each",
                        "6 fields, 2 bytes each", "2 fields, 8 bytes each"],
            "answer": 0,
        },
        {
            "q": "The receiver adds all 16-bit words including the checksum. What sum means 'no errors detected'?",
            "options": ["1111111111111111", "0000000000000000",
                        "1010101010101010", "The same as the checksum"],
            "answer": 0,
        },
        {
            "q": "What does UDP do when it detects an error?",
            "options": ["Nothing to recover: it may discard the segment or warn the application",
                        "Asks the sender to resend", "Fixes the bits", "Closes the connection"],
            "answer": 0,
        },
    ],
}


def add_wrap(a, b):
    """Add two 16-bit words. Any overflow (a 17th bit) is wrapped around."""
    total = a + b
    if total > 0xFFFF:
        total = (total & 0xFFFF) + 1
    return total


def ones_complement(x):
    """Turn every 0 into 1 and every 1 into 0 (16 bits)."""
    return x ^ 0xFFFF


def bits16(x):
    return format(x, "016b")


def to_words(data):
    """Bytes -> list of 16-bit words. (The book does not discuss odd lengths;
    here an odd last byte is padded with a zero byte.)"""
    if len(data) % 2:
        data += b"\x00"
    return [(data[i] << 8) | data[i + 1] for i in range(0, len(data), 2)]


def checksum_of(words):
    total = 0
    for w in words:
        total = add_wrap(total, w)
    return ones_complement(total)


def build_segment(src_port, dst_port, payload):
    """Header: source port, dest port, length (header + data, in bytes), checksum."""
    length = 8 + len(payload)
    header_without_checksum = [src_port, dst_port, length, 0]
    words = header_without_checksum + to_words(payload)
    checksum = checksum_of(words)
    return {"src_port": src_port, "dst_port": dst_port, "length": length,
            "checksum": checksum, "payload": payload,
            "words": [src_port, dst_port, length, checksum] + to_words(payload)}


def receiver_check(words):
    """Add ALL words including the checksum. All ones means no error detected."""
    total = 0
    for w in words:
        total = add_wrap(total, w)
    return total, total == 0xFFFF


def run(inputs):
    """Every module has this shape: inputs in, steps + result out."""
    src, dst = int(inputs["src_port"]), int(inputs["dst_port"])
    payload = str(inputs["message"]).encode()
    flip = int(inputs.get("flip_bit", -1))
    steps = []

    seg = build_segment(src, dst, payload)
    steps.append({"title": "Build the header (4 fields, 2 bytes each)",
                  "detail": f"source port = {src}\ndestination port = {dst}\n"
                            f"length = 8 header bytes + {len(payload)} data bytes = {seg['length']}\n"
                            f"checksum = 0 for now"})

    words = [src, dst, seg["length"], 0] + to_words(payload)
    steps.append({"title": "Split the segment into 16-bit words",
                  "detail": "\n".join(bits16(w) for w in words)})

    total = 0
    for w in words:
        new_total = add_wrap(total, w)
        note = " (overflow wrapped around)" if total + w > 0xFFFF else ""
        steps.append({"title": "Add the next word",
                      "detail": f"{bits16(total)}\n{bits16(w)}\n= {bits16(new_total)}{note}"})
        total = new_total

    steps.append({"title": "Take the 1s complement of the sum: this is the checksum",
                  "detail": f"sum        = {bits16(total)}\n"
                            f"checksum   = {bits16(seg['checksum'])}"})

    received = list(seg["words"])
    if flip >= 0:
        word_index, bit_index = divmod(flip, 16)
        word_index %= len(received)
        received[word_index] ^= 1 << (15 - bit_index)
        steps.append({"title": "A bit is flipped in transit",
                      "detail": f"word {word_index}, bit {bit_index} changed "
                                f"({bits16(seg['words'][word_index])} -> {bits16(received[word_index])})"})

    total_rx, ok = receiver_check(received)
    steps.append({"title": "Receiver adds all words including the checksum",
                  "detail": f"sum = {bits16(total_rx)}\n"
                            + ("All ones: no error detected." if ok
                               else "Not all ones: error detected. UDP does not recover; "
                                    "it may discard the segment or pass it up with a warning.")})

    return {"steps": steps,
            "result": {"checksum": bits16(seg["checksum"]),
                       "length": seg["length"],
                       "receiver_sum": bits16(total_rx),
                       "error_detected": not ok}}


def book_example():
    """The three 16-bit words from the book's checksum example."""
    words = [0b0110011001100000, 0b0101010101010101, 0b1000111100001100]
    return bits16(checksum_of(words))


if __name__ == "__main__":
    print("Book example checksum:", book_example(), "(book: 1011010100111101)")
    print()
    out = run({"src_port": 5000, "dst_port": 53, "message": "hello", "flip_bit": -1})
    for i, s in enumerate(out["steps"], 1):
        print(f"Step {i}: {s['title']}\n{s['detail']}\n")
    print(out["result"])
    print()
    bad = run({"src_port": 5000, "dst_port": 53, "message": "hello", "flip_bit": 70})
    print("With one bit flipped:", bad["result"])