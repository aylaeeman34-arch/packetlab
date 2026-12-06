
class Switch:

    def __init__(self, name, priority, mac_address):

        self.name = name
        self.priority = priority
        self.mac_address = mac_address

        self.bridge_id = (priority, mac_address)
        self.root_path_cost = float("inf")
        self.root_port = None


class RapidSpanningTree:

    def __init__(self, switches, links):

        self.switches = switches
        self.links = links
        self.root_bridge = None
        self.port_roles = {}
        self.link_status = {}

        for link in links:
            self.link_status[link] = True

    def elect_root_bridge(self):

        self.root_bridge = min(
            self.switches,
            key=lambda switch: switch.bridge_id
        )

        self.root_bridge.root_path_cost = 0

        print("\n========== RSTP ROOT BRIDGE ==========")
        print("Root Bridge:", self.root_bridge.name)
        print("Bridge ID:", self.root_bridge.bridge_id)
        print("======================================")

    def select_root_ports(self):

        for switch in self.switches:

            switch.root_path_cost = float("inf")
            switch.root_port = None

        self.root_bridge.root_path_cost = 0

        # Calculate the lowest-cost path to the Root Bridge
        for source in self.switches:

            if source == self.root_bridge:
                continue

            distances = {
                switch: float("inf")
                for switch in self.switches
            }

            first_ports = {
                switch: None
                for switch in self.switches
            }

            visited = set()
            distances[source] = 0

            while len(visited) < len(self.switches):

                current = min(
                    (s for s in self.switches if s not in visited),
                    key=lambda s: distances[s]
                )

                if distances[current] == float("inf"):
                    break

                visited.add(current)

                for link in self.links:

                    switch1, port1, switch2, port2, cost = link

                    if not self.link_status[link]:
                        continue

                    if switch1 == current:
                        neighbor = switch2
                        local_port = port1

                    elif switch2 == current:
                        neighbor = switch1
                        local_port = port2

                    else:
                        continue

                    if neighbor in visited:
                        continue

                    new_cost = distances[current] + cost

                    if new_cost < distances[neighbor]:

                        distances[neighbor] = new_cost

                        if current == source:
                            first_ports[neighbor] = local_port
                        else:
                            first_ports[neighbor] = first_ports[current]

            source.root_path_cost = distances[self.root_bridge]
            source.root_port = first_ports[self.root_bridge]

    def select_port_roles(self):

        self.port_roles = {}

        for link in self.links:

            switch1, port1, switch2, port2, cost = link

            if not self.link_status[link]:
                continue

            # Compare the root path costs
            priority1 = (
                switch1.root_path_cost,
                switch1.bridge_id
            )

            priority2 = (
                switch2.root_path_cost,
                switch2.bridge_id
            )

            if priority1 < priority2:

                designated_switch = switch1
                designated_port = port1
                other_switch = switch2
                other_port = port2

            else:

                designated_switch = switch2
                designated_port = port2
                other_switch = switch1
                other_port = port1

            self.port_roles[(designated_switch, designated_port)] = (
                "Designated Port"
            )

            if other_port == other_switch.root_port:

                self.port_roles[(other_switch, other_port)] = (
                    "Root Port"
                )

            else:

                self.port_roles[(other_switch, other_port)] = (
                    "Alternate Port"
                )

        print("\n========== RSTP PORT ROLES ==========")

        for (switch, port), role in self.port_roles.items():

            print(switch.name, "|", port, "|", role)

        print("=====================================")

    def fail_link(self, failed_link):

        if failed_link not in self.link_status:
            print("Error: Link does not exist")
            return

        self.link_status[failed_link] = False

        print("\n========== LINK FAILURE ==========")
        print("Failed connection:",
              failed_link[0].name, "<->", failed_link[2].name)

        # Recalculate the network after failure
        self.select_root_ports()
        self.select_port_roles()

        print("==================================")


# Testing Rapid Spanning Tree Protocol
if __name__ == "__main__":

    switch_a = Switch(
        "Switch A", 32768, "AA:AA:AA:AA:AA:AA"
    )

    switch_b = Switch(
        "Switch B", 32768, "BB:BB:BB:BB:BB:BB"
    )

    switch_c = Switch(
        "Switch C", 32768, "CC:CC:CC:CC:CC:CC"
    )

    switches = [switch_a, switch_b, switch_c]

    links = [
        (switch_a, "Port 1", switch_b, "Port 1", 4),
        (switch_a, "Port 2", switch_c, "Port 1", 19),
        (switch_b, "Port 2", switch_c, "Port 2", 4)
    ]

    rstp = RapidSpanningTree(switches, links)

    rstp.elect_root_bridge()
    rstp.select_root_ports()
    rstp.select_port_roles()

    # Simulate failure of the link between Switch A and Switch B
    rstp.fail_link(links[0])
