# subnet_planner.py  -  Network layer module (IPv4 addressing, subnets, CIDR)
# Follows Kurose & Ross, 8th ed., Section 4.3.2 (IPv4 Addressing).

MODULE = {
    "name": "Subnet Planner",
    "layer": "Network",
    "explanation": (
        "An IPv4 address is 32 bits long, written as four bytes in dotted-decimal "
        "notation. In CIDR notation a.b.c.d/x, the x most significant bits are the "
        "network portion (the prefix). The remaining 32 - x bits distinguish the "
        "devices that share that prefix."
    ),
    "inputs": [
        {"name": "ip", "label": "IP address", "default": "200.23.18.5"},
        {"name": "prefix", "label": "Prefix length x (a.b.c.d/x)", "default": 23},
    ],
    "quiz": [
        {
            "q": "In 200.23.16.0/20, how many bits identify the devices inside the block?",
            "options": ["12", "20", "32", "8"],
            "answer": 0,
        },
        {
            "q": "A class C (/24) subnet can hold at most how many hosts?",
            "options": ["254", "256", "255", "65,534"],
            "answer": 0,
        },
    ],
}


def ip_to_int(ip):
    a, b, c, d = (int(x) for x in ip.split("."))
    return (a << 24) | (b << 16) | (c << 8) | d


def int_to_ip(n):
    return ".".join(str((n >> shift) & 255) for shift in (24, 16, 8, 0))


def to_bytes_binary(n):
    """32-bit number as four 8-bit groups separated by spaces, like the book."""
    bits = format(n, "032b")
    return " ".join(bits[i:i + 8] for i in range(0, 32, 8))


def split_bits(n, prefix):
    """Binary in 4 bytes with a '|' between the prefix part and the host part."""
    bits = format(n, "032b")
    out = ""
    for i, bit in enumerate(bits):
        if i == prefix:
            out += "|"
        elif i % 8 == 0 and i > 0:
            out += " "
        out += bit
    if prefix == 32:
        out += "|"
    return out


def network_address(ip_n, prefix):
    """Keep the first `prefix` bits, set the other bits to 0."""
    host_bits = 32 - prefix
    return (ip_n >> host_bits) << host_bits if host_bits < 32 else 0


def in_prefix(ip, block_ip, prefix):
    """True if the first `prefix` bits of ip match the block's prefix."""
    return network_address(ip_to_int(ip), prefix) == network_address(ip_to_int(block_ip), prefix)


def run(inputs):
    """Every module has this shape: inputs in, steps + result out."""
    ip = inputs["ip"]
    prefix = int(inputs["prefix"])
    ip_n = ip_to_int(ip)
    host_bits = 32 - prefix
    steps = []

    steps.append({"title": "Write the address in binary (4 bytes)",
                  "detail": f"{ip} = {to_bytes_binary(ip_n)}"})

    steps.append({"title": f"Split at the prefix length /{prefix}",
                  "detail": f"{split_bits(ip_n, prefix)}\n"
                            f"first {prefix} bits = network prefix, "
                            f"remaining {host_bits} bits = identify the device"})

    net_n = network_address(ip_n, prefix)
    steps.append({"title": "Subnet address: keep the prefix, set the remaining bits to 0",
                  "detail": f"{to_bytes_binary(net_n)} = {int_to_ip(net_n)}/{prefix}"})

    total = 2 ** host_bits
    usable = max(total - 2, 0)
    steps.append({"title": "Count the addresses in the block",
                  "detail": f"2^{host_bits} = {total} addresses; two are reserved for "
                            f"special use, leaving {usable} for interfaces"})

    result = {
        "subnet": f"{int_to_ip(net_n)}/{prefix}",
        "prefix_bits": prefix,
        "host_bits": host_bits,
        "total_addresses": total,
        "usable_interfaces": usable,
    }
    return {"steps": steps, "result": result}


if __name__ == "__main__":
    out = run({"ip": "200.23.18.5", "prefix": 23})
    for i, s in enumerate(out["steps"], 1):
        print(f"Step {i}: {s['title']}\n{s['detail']}\n")
    print(out["result"])
    print()
    # The book's address aggregation example (Figure 4.21 / 4.22)
    print("200.23.18.5 inside 200.23.16.0/20 ?", in_prefix("200.23.18.5", "200.23.16.0", 20))
    print("200.23.18.5 inside 200.23.18.0/23 ?", in_prefix("200.23.18.5", "200.23.18.0", 23))
    print("200.23.18.5 inside 199.31.0.0/16  ?", in_prefix("200.23.18.5", "199.31.0.0", 16))