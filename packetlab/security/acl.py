
class AccessControlList:

    def __init__(self):

        # Store network access rules
        self.rules = []

    def add_rule(self, source_ip, destination_ip, protocol, action):

        # Check whether the action is valid
        if action not in ["ALLOW", "DENY"]:
            raise ValueError("Action must be ALLOW or DENY")

        rule = {
            "source_ip": source_ip,
            "destination_ip": destination_ip,
            "protocol": protocol.upper(),
            "action": action
        }

        self.rules.append(rule)

    def check_packet(self, source_ip, destination_ip, protocol):

        protocol = protocol.upper()

        print("\n========== ACL PACKET CHECK ==========")
        print("Source IP:", source_ip)
        print("Destination IP:", destination_ip)
        print("Protocol:", protocol)

        # Check rules in their configured order
        for rule in self.rules:

            source_match = (
                rule["source_ip"] == "ANY" or
                rule["source_ip"] == source_ip
            )

            destination_match = (
                rule["destination_ip"] == "ANY" or
                rule["destination_ip"] == destination_ip
            )

            protocol_match = (
                rule["protocol"] == "ANY" or
                rule["protocol"] == protocol
            )

            if source_match and destination_match and protocol_match:

                print("Matching Rule:", rule)
                print("Action:", rule["action"])
                print("======================================")

                return rule["action"]

        # Deny packets that do not match any rule
        print("No matching rule found.")
        print("Action: DENY")
        print("======================================")

        return "DENY"

    def display_rules(self):

        print("\n========== ACL RULES ==========")

        for number, rule in enumerate(self.rules, start=1):

            print(
                number,
                "| Source:", rule["source_ip"],
                "| Destination:", rule["destination_ip"],
                "| Protocol:", rule["protocol"],
                "| Action:", rule["action"]
            )

        print("================================")


# Testing Access Control List
if __name__ == "__main__":

    acl = AccessControlList()

    # Add network access rules
    acl.add_rule(
        source_ip="192.168.1.10",
        destination_ip="8.8.8.8",
        protocol="UDP",
        action="ALLOW"
    )

    acl.add_rule(
        source_ip="192.168.1.20",
        destination_ip="8.8.8.8",
        protocol="UDP",
        action="DENY"
    )

    acl.add_rule(
        source_ip="ANY",
        destination_ip="ANY",
        protocol="ANY",
        action="ALLOW"
    )

    acl.display_rules()

    # Test Computer A
    result_a = acl.check_packet(
        "192.168.1.10",
        "8.8.8.8",
        "UDP"
    )

    # Test Computer B
    result_b = acl.check_packet(
        "192.168.1.20",
        "8.8.8.8",
        "UDP"
    )

    # Test Computer C
    result_c = acl.check_packet(
        "192.168.1.30",
        "1.1.1.1",
        "TCP"
    )
