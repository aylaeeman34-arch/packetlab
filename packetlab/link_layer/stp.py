
class Switch:

    def __init__(self, name, priority, mac_address):

        self.name = name
        self.priority = priority
        self.mac_address = mac_address

        # Bridge ID contains priority and MAC address
        self.bridge_id = (priority, mac_address)

        # Store the selected Root Port and path cost
        self.root_port = None
        self.root_path_cost = float("inf")


class SpanningTree:

    def __init__(self, switches, links):

        self.switches = switches
        self.links = links
        self.root_bridge = None
        self.port_roles = {}

    def elect_root_bridge(self):

        # Select the switch with the lowest Bridge ID
        self.root_bridge = min(
            self.switches,
            key=lambda switch: switch.bridge_id
        )

        # The Root Bridge has a path cost of zero
        self.root_bridge.root_path_cost = 0

        print("\n========== ROOT BRIDGE ELECTION ==========")

        for switch in self.switches:

            print(
                switch.name,
                "| Priority:", switch.priority,
                "| MAC:", switch.mac_address
            )

        print("\nRoot Bridge:", self.root_bridge.name)
        print("Bridge ID:", self.root_bridge.bridge_id)

        print("==========================================")

    def select_root_ports(self):

        # Calculate the lowest-cost path to the Root Bridge
        for source in self.switches:

            if source == self.root_bridge:
                source.root_path_cost = 0
                source.root_port = None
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

                # Find the unvisited switch with the lowest cost
                current = min(
                    (s for s in self.switches if s not in visited),
                    key=lambda s: distances[s]
                )

                if distances[current] == float("inf"):
                    break

                visited.add(current)

                # Examine all links connected to the current switch
                for switch1, port1, switch2, port2, cost in self.links:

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

        print("\n========== ROOT PORT SELECTION ==========")

        for switch in self.switches:

            if switch == self.root_bridge:
                print(switch.name, ": Root Bridge (No Root Port)")

            else:
                print(
                    switch.name,
                    "| Root Port:", switch.root_port,
                    "| Root Path Cost:", switch.root_path_cost
                )

        print("==========================================")

    def select_port_roles(self):

        # Store the role of every connected port
        self.port_roles = {}

        # Examine every connection between switches
        for switch1, port1, switch2, port2, cost in self.links:

            # Compare the path costs of both switches
            switch1_priority = (
                switch1.root_path_cost,
                switch1.bridge_id
            )

            switch2_priority = (
                switch2.root_path_cost,
                switch2.bridge_id
            )

            # The switch with the lower priority tuple wins
            if switch1_priority < switch2_priority:

                designated_switch = switch1
                designated_port = port1

                other_switch = switch2
                other_port = port2

            else:

                designated_switch = switch2
                designated_port = port2

                other_switch = switch1
                other_port = port1

            # Assign the Designated Port role
            self.port_roles[(designated_switch, designated_port)] = (
                "Designated Port"
            )

            # Assign Root Port or Blocked Port
            if other_port == other_switch.root_port:

                self.port_roles[(other_switch, other_port)] = (
                    "Root Port"
                )

            else:

                self.port_roles[(other_switch, other_port)] = (
                    "Blocked Port"
                )

        # Display the selected port roles
        print("\n========== STP PORT ROLES ==========")

        for (switch, port), role in self.port_roles.items():

            print(
                switch.name,
                "|", port,
                "|", role
            )

        print("====================================")


# Testing Spanning Tree Protocol
if __name__ == "__main__":

    switch_a = Switch(
        name="Switch A",
        priority=32768,
        mac_address="AA:AA:AA:AA:AA:AA"
    )

    switch_b = Switch(
        name="Switch B",
        priority=32768,
        mac_address="BB:BB:BB:BB:BB:BB"
    )

    switch_c = Switch(
        name="Switch C",
        priority=32768,
        mac_address="CC:CC:CC:CC:CC:CC"
    )

    switches = [switch_a, switch_b, switch_c]

    # Define connections between switches
    # (Switch 1, Its Port, Switch 2, Its Port, Link Cost)

    links = [
        (switch_a, "Port 1", switch_b, "Port 1", 4),
        (switch_a, "Port 2", switch_c, "Port 1", 19),
        (switch_b, "Port 2", switch_c, "Port 2", 4)
    ]

    spanning_tree = SpanningTree(switches, links)

    # Perform STP operations
    spanning_tree.elect_root_bridge()

    spanning_tree.select_root_ports()

    spanning_tree.select_port_roles()
