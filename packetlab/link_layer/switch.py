
import time


class LearningSwitch:

    def __init__(self, ports, port_vlans=None):

        self.ports = ports

        # Assign VLAN 1 to every port by default
        if port_vlans is None:
            self.port_vlans = {port: 1 for port in ports}
        else:
            self.port_vlans = port_vlans

        # Store MAC addresses, ports, and last-seen times
        self.mac_table = {}

        # Remove inactive MAC addresses after 5 minutes
        self.aging_time = 300

    def learn_mac(self, source_mac, incoming_port, vlan_id):

        # Store the MAC address separately for each VLAN
        self.mac_table[(vlan_id, source_mac)] = (
            incoming_port,
            time.time()
        )

    def age_mac_table(self):

        # Get the current time
        current_time = time.time()

        # Find MAC addresses that have been inactive too long
        expired_macs = []

        for key, (port, last_seen) in self.mac_table.items():

            if current_time - last_seen > self.aging_time:
                expired_macs.append(key)

        # Remove expired MAC addresses
        for key in expired_macs:
            del self.mac_table[key]
            print("Aged out MAC address:", key[1])

    def forward_frame(self, source_mac, destination_mac, incoming_port):

        # Check whether the incoming port exists
        if incoming_port not in self.ports:
            raise ValueError("Invalid incoming port")

        # Remove expired entries before forwarding
        self.age_mac_table()

        # Identify the VLAN of the incoming port
        vlan_id = self.port_vlans[incoming_port]

        # Learn the source MAC address
        self.learn_mac(source_mac, incoming_port, vlan_id)

        print("\n========== SWITCH OPERATION ==========")
        print("Incoming Port:", incoming_port)
        print("VLAN ID:      ", vlan_id)
        print("Source MAC:   ", source_mac)
        print("Destination:  ", destination_mac)

        # Search for the destination in the same VLAN
        destination_key = (vlan_id, destination_mac)

        if destination_key in self.mac_table:

            outgoing_port = self.mac_table[destination_key][0]

            if outgoing_port == incoming_port:
                print("Action: Filter frame")
                print("Reason: Destination is on the incoming port")

            else:
                print("Action: Forward frame")
                print("Outgoing Port:", outgoing_port)

        else:

            # Flood only to ports belonging to the same VLAN
            print("Action: Flood frame")

            for port in self.ports:

                if port != incoming_port:
                    if self.port_vlans[port] == vlan_id:
                        print("Flooding to Port:", port)

        print("=======================================")

    def display_mac_table(self):

        print("\n========== MAC ADDRESS TABLE ==========")

        if not self.mac_table:
            print("Table is empty")

        else:
            for (vlan_id, mac), (port, last_seen) in self.mac_table.items():

                print(
                    "VLAN:", vlan_id,
                    "| MAC Address:", mac,
                    "| Port:", port
                )

        print("=======================================")


# Testing the Learning Switch and VLANs
if __name__ == "__main__":

    ports = ["Port 1", "Port 2", "Port 3"]

    # Assign ports to VLANs
    port_vlans = {
        "Port 1": 10,
        "Port 2": 10,
        "Port 3": 20
    }

    switch = LearningSwitch(
        ports=ports,
        port_vlans=port_vlans
    )

    # PC A sends a frame to PC B
    switch.forward_frame(
        source_mac="AA:AA:AA:AA:AA:AA",
        destination_mac="BB:BB:BB:BB:BB:BB",
        incoming_port="Port 1"
    )

    switch.display_mac_table()

    # PC B replies to PC A
    switch.forward_frame(
        source_mac="BB:BB:BB:BB:BB:BB",
        destination_mac="AA:AA:AA:AA:AA:AA",
        incoming_port="Port 2"
    )

    switch.display_mac_table()

    # PC A sends a frame to PC C in another VLAN
    print("\n========== VLAN ISOLATION TEST ==========")

    switch.forward_frame(
        source_mac="AA:AA:AA:AA:AA:AA",
        destination_mac="CC:CC:CC:CC:CC:CC",
        incoming_port="Port 1"
    )

    # PC C sends a frame in VLAN 20
    switch.forward_frame(
        source_mac="CC:CC:CC:CC:CC:CC",
        destination_mac="AA:AA:AA:AA:AA:AA",
        incoming_port="Port 3"
    )

    switch.display_mac_table()

    # Test MAC address aging
    print("\n========== MAC AGING TEST ==========")

    print("Waiting for MAC entries to expire...")

    time.sleep(4)

    switch.age_mac_table()

    switch.display_mac_table()

    print("====================================")
