
from packetlab.security.acl import AccessControlList


class Firewall:

    def __init__(self, acl):

        # Use the existing ACL rules for traffic filtering
        self.acl = acl

        # Store the history of inspected packets
        self.traffic_log = []

    def inspect_packet(self, source_ip, destination_ip, protocol):

        print("\n========== FIREWALL INSPECTION ==========")

        print("Checking incoming network traffic...")

        # Check the packet against the ACL rules
        action = self.acl.check_packet(
            source_ip,
            destination_ip,
            protocol
        )

        # Allow or block the packet
        if action == "ALLOW":

            print("Firewall Decision: ALLOWED")
            print("Packet can pass through the firewall.")

            status = True

        else:

            print("Firewall Decision: BLOCKED")
            print("Packet cannot pass through the firewall.")

            status = False

        # Record the inspection result
        self.traffic_log.append({
            "source_ip": source_ip,
            "destination_ip": destination_ip,
            "protocol": protocol,
            "action": action
        })

        print("=========================================")

        return status

    def display_log(self):

        print("\n========== FIREWALL TRAFFIC LOG ==========")

        if not self.traffic_log:

            print("No traffic has been inspected.")

        else:

            for packet in self.traffic_log:

                print(
                    packet["source_ip"],
                    "->",
                    packet["destination_ip"],
                    "| Protocol:", packet["protocol"],
                    "| Action:", packet["action"]
                )

        print("==========================================")


# Testing Firewall
if __name__ == "__main__":

    # Create ACL rules
    acl = AccessControlList()

    acl.add_rule(
        source_ip="192.168.1.10",
        destination_ip="8.8.8.8",
        protocol="UDP",
        action="ALLOW"
    )

    # Deny all traffic that does not match the first rule
    acl.add_rule(
        source_ip="ANY",
        destination_ip="ANY",
        protocol="ANY",
        action="DENY"
    )

    # Create the firewall using the ACL
    firewall = Firewall(acl)

    # Test allowed traffic
    firewall.inspect_packet(
        source_ip="192.168.1.10",
        destination_ip="8.8.8.8",
        protocol="UDP"
    )

    # Test blocked traffic
    firewall.inspect_packet(
        source_ip="192.168.1.20",
        destination_ip="8.8.8.8",
        protocol="UDP"
    )

    # Display firewall traffic history
    firewall.display_log()
