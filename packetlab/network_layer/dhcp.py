
class DHCPServer:

    def __init__(self, start_ip, end_ip, subnet_mask, gateway, dns_server):

        self.start_ip = start_ip
        self.end_ip = end_ip
        self.subnet_mask = subnet_mask
        self.gateway = gateway
        self.dns_server = dns_server

        # Store available and assigned IP addresses
        self.available_ips = self.generate_ip_pool()
        self.leases = {}

    def generate_ip_pool(self):

        # Generate IP addresses between the starting and ending addresses
        start = list(map(int, self.start_ip.split(".")))
        end = list(map(int, self.end_ip.split(".")))

        start_number = (
            start[0] * 256 ** 3 +
            start[1] * 256 ** 2 +
            start[2] * 256 +
            start[3]
        )

        end_number = (
            end[0] * 256 ** 3 +
            end[1] * 256 ** 2 +
            end[2] * 256 +
            end[3]
        )

        ip_pool = []

        for number in range(start_number, end_number + 1):

            ip = (
                f"{(number >> 24) & 255}."
                f"{(number >> 16) & 255}."
                f"{(number >> 8) & 255}."
                f"{number & 255}"
            )

            ip_pool.append(ip)

        return ip_pool

    def discover(self, client_mac):

        print("\n========== DHCP DISCOVER ==========")
        print("Client MAC:", client_mac)
        print("Client is searching for a DHCP server.")
        print("===================================")

        return self.offer(client_mac)

    def offer(self, client_mac):

        # Find an available IP address
        if not self.available_ips:

            print("No available IP addresses.")
            return None

        offered_ip = self.available_ips[0]

        print("\n========== DHCP OFFER ==========")
        print("Offered IP:", offered_ip)
        print("Subnet Mask:", self.subnet_mask)
        print("Gateway:", self.gateway)
        print("DNS Server:", self.dns_server)
        print("================================")

        return self.request(client_mac, offered_ip)

    def request(self, client_mac, requested_ip):

        print("\n========== DHCP REQUEST ==========")
        print("Client MAC:", client_mac)
        print("Requested IP:", requested_ip)
        print("=================================")

        return self.acknowledge(client_mac, requested_ip)

    def acknowledge(self, client_mac, requested_ip):

        # Check whether the requested IP is available
        if requested_ip not in self.available_ips:

            print("\nDHCP Request Denied.")
            print("Requested IP is not available.")

            return None

        # Assign the IP address to the client
        self.available_ips.remove(requested_ip)
        self.leases[client_mac] = requested_ip

        print("\n========== DHCP ACKNOWLEDGE ==========")
        print("Client MAC:", client_mac)
        print("Assigned IP:", requested_ip)
        print("Subnet Mask:", self.subnet_mask)
        print("Default Gateway:", self.gateway)
        print("DNS Server:", self.dns_server)
        print("======================================")

        return requested_ip

    def display_leases(self):

        print("\n========== DHCP LEASE TABLE ==========")

        if not self.leases:
            print("No IP addresses assigned.")

        else:
            for mac, ip in self.leases.items():

                print("Client MAC:", mac)
                print("Assigned IP:", ip)
                print("------------------------------------")

        print("======================================")


# Testing DHCP Server
if __name__ == "__main__":

    dhcp = DHCPServer(
        start_ip="192.168.1.100",
        end_ip="192.168.1.105",
        subnet_mask="255.255.255.0",
        gateway="192.168.1.1",
        dns_server="8.8.8.8"
    )

    # Connect Computer A to the network
    dhcp.discover("AA:AA:AA:AA:AA:AA")

    # Connect Computer B to the network
    dhcp.discover("BB:BB:BB:BB:BB:BB")

    # Display assigned IP addresses
    dhcp.display_leases()
