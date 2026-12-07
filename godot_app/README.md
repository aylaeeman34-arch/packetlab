# PacketLab replay viewer (Godot 4.2+)

Animates the event log written by the Python core (`out/events.jsonl`).

## Run

1. `python demo.py` (from the project root) to produce `out/events.jsonl`. A copy is already in `godot_app/data/`.
2. Open the `godot_app/` folder in Godot 4.2 or newer and press F5.
   Another log: `godot --path godot_app -- --events=/path/to/events.jsonl`, the **Open...** button, or drag a `.jsonl` file onto the window.

## Controls

Space play/pause, Right arrow step one event, R reset, speed slider 0.25x to 4x. Idle gaps in the log are squeezed so the replay never stalls.

## What you see

| Event                                  | Animation                                                                                                           |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| `tx` / `hop`                           | an envelope appears at the sender and slides along the links (blue TCP, green UDP, yellow ARP, orange SYN, red RST) |
| `rx`                                   | the host bounces and sparkles                                                                                       |
| `drop`                                 | grey "poof" cloud and the reason (lost, bad checksum, TTL expired, ...)                                             |
| `firewall_block`                       | red block sign at the router                                                                                        |
| `refused`                              | "no! port N closed" bubble                                                                                          |
| `arp_request` / `arp_reply`            | ripple from the sender, yellow reply packet back (red for forged ARP)                                               |
| `alert`                                | red glow and bubble on source and target, banner with the IDS message                                               |
| `marker`, `fault`, `attack_start`      | banner at the top                                                                                                   |
| DNS, HTTP, sensor, retry, MAC learning | small speech bubbles above the device                                                                               |

The bottom panel lists every event as it plays. Device positions are in `DEVICES` at the top of `scripts/main.gd`; unknown devices in a log are added automatically.

## Files

`scripts/event_replay.gd` (playback clock, signals), `main.gd` (scene, UI, event to animation mapping), `net_node.gd`, `packet.gd`, `effect.gd` (drawn in code, no art assets).
