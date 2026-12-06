# Interactive Networking Lab: transport and network layer modules

These seven Python files cover the **network layer** and the **transport layer** of the
course outline. Every file follows the textbook (Kurose & Ross, *Computer Networking: A
Top-Down Approach*, 8th edition) and replays the book's own examples when you run it.

No extra packages are needed, only Python 3. Keep all files in the same folder, because
`router.py` imports from `subnet_planner.py` (both in `packetlab/network_layer/`). Transport modules are in `packetlab/transport_layer/`.

## The module format (the one agreement the whole lab depends on)

Every module is one `.py` file with two things:

1. **`MODULE`**, a dictionary describing the module:

   | Key | Meaning |
   |---|---|
   | `name` | Title shown in the app |
   | `layer` | `"Network"`, `"Transport"`, ... |
   | `explanation` | Plain-language explanation shown above the controls |
   | `inputs` | List of controls: `name`, `label`, `default` (and an optional `choices` list) |
   | `quiz` | List of questions: `q`, `options`, `answer` (index of the correct option) |

2. **`run(inputs)`**, a function. `inputs` is a dictionary whose keys are the `name`s from
   `MODULE["inputs"]`. It returns a dictionary:

   | Key | Meaning |
   |---|---|
   | `steps` | List of `{"title": ..., "detail": ...}`. The app shows them one at a time (this is the animation). `detail` can be empty and can contain line breaks. |
   | `result` | Dictionary with the final answer |

A few modules return one extra key for the app to use: `tcp_connection.py` returns
`segments` (every segment sent, with sender, receiver, flags, seq, ack), and
`congestion_control.py` returns `history` (cwnd, ssthresh and phase for every round, which
is the data for the saw-tooth graph).

Some inputs are lists or dictionaries (`samples`, `lost`, `loss_events`), so the app's
controls need to handle those, not only numbers and text.

### Using a module from the app

```python
import router

out = router.run({"dest": "200.23.24.170", "ttl": 64})
for step in out["steps"]:
    print(step["title"])
    print(step["detail"])
print(out["result"])
```

Each module has a runnable demo in `examples/` (`python -m examples.router_demo`), which prints a demo.

## The files

| File | Layer | Book section | What it does |
|---|---|---|---|
| `subnet_planner.py` | Network | 4.3.2 | Writes an address in binary, splits it at the prefix length `/x`, finds the subnet address and counts the addresses in the block. Also has `in_prefix()` (do two addresses share the first x bits?). |
| `router.py` | Network | 4.2.1, 4.3.1 | Forwarding table with longest prefix matching (the book's example table), TTL decrement and drop at 0, and a routing-loop demo. Uses `subnet_planner.py`. |
| `udp.py` | Transport | 3.3 | UDP header (4 fields of 2 bytes), the checksum (16-bit words, wrap-around, 1s complement), and the receiver's check. Can flip a bit in transit to show error detection. |
| `tcp_connection.py` | Transport | 3.5.2, 3.5.6 | Three-way handshake, byte-numbered data with sequence and acknowledgment numbers, teardown with the client and server states, and the reset (RST) for a closed port. |
| `tcp_reliable.py` | Transport | 3.5.3, 3.5.4 | RTT estimation and TimeoutInterval, and the book's retransmission scenarios: lost ACK, cumulative ACK, doubling the timeout, fast retransmit. |
| `sliding_window.py` | Transport | 3.4.2, 3.4.3, 3.5.5 | Why pipelining helps (sender utilization), Go-Back-N with the sliding window, and TCP flow control with `rwnd`. |
| `congestion_control.py` | Transport | 3.7.1 | Slow start, congestion avoidance, fast recovery. Reno, Tahoe and plain AIMD, losses set by hand, at a capacity, or at random. Draws the saw-tooth and compares the average rate with the book's 0.75 W / RTT. |

## Inputs of each module

| File | Inputs (`name`: default) |
|---|---|
| `subnet_planner.py` | `ip`: "200.23.18.5", `prefix`: 23 |
| `router.py` | `dest`: "200.23.24.170", `ttl`: 64 |
| `udp.py` | `src_port`: 5000, `dst_port`: 53, `message`: "hello", `flip_bit`: -1 (none) |
| `tcp_connection.py` | `client_isn`: 42, `server_isn`: 79, `message`: "Hello TCP!", `mss`: 4, `port_open`: True |
| `tcp_reliable.py` | `scenario` (one of `rtt`, `lost_ack`, `segment_100_not_retransmitted`, `cumulative_ack`, `timeout_doubling`, `fast_retransmit`), `samples`, `est0`, `dev0` (the last three only for `rtt`) |
| `sliding_window.py` | `scenario` (`utilization`, `gbn`, `flow_control`), `window`, `packets`, `lost`, `rcv_buffer`, `total_bytes`, `read_rate` |
| `congestion_control.py` | `algorithm` (`reno`, `tahoe`, `aimd`), `rounds`, `ssthresh`, `loss_events`, `capacity`, `loss_prob`, `seed`, `mss_bytes`, `rtt_ms` |

## Where the code makes a choice the book does not

These are noted in the code too, so they can be checked against the course material.

- **UDP:** the book does not say what to do with data of odd length. The last byte is padded with a zero.
- **RTT estimation:** the book gives no starting values for EstimatedRTT and DevRTT, so they are inputs. DevRTT is updated with the EstimatedRTT from before the current update.
- **Reno:** the text around Figure 3.52 sets cwnd to ssthresh + 3 and grows linearly; the state diagram in Figure 3.51 deflates cwnd to ssthresh when the new ACK arrives. The module follows the Figure 3.52 text.
- **Congestion control:** ssthresh is never set below 2 MSS.
- **Go-Back-N and flow control:** the simulation is round-based (one round is about one RTT). The Go-Back-N timeout fires when a whole round brings no new ACK.
- **Router:** the book says the header checksum is checked and rewritten at every hop. That is not in this module yet.
- **TCP teardown:** the book gives no sequence numbers for the FIN segments, so none are shown.

## Optional hardware helper (not built yet)

A board with a knob, a button and three LEDs, connected over USB. The knob would set the
packet loss (`loss_prob`) or the bandwidth, the button would send a packet, and the LEDs
would show success, in progress and dropped. On-screen controls do the same job, so
nothing depends on the hardware.
