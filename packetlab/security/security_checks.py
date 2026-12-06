
from packetlab.link_layer.arp import ARPCache
from packetlab.link_layer.frame import EthernetFrame


class NetworkSecurityChecks:

    def __init__(self):

        # Store trusted IP-to-MAC address mappings
        self.trusted_arp = {}

    def add_trusted_device(self, ip_address, mac_address):

        # Save a trusted device in the security table
        self.trusted_arp[ip_address] = mac_address

        print("Trusted device added:", ip_address, "->", mac_address)

    def check_arp(self, ip_address, mac_address):

        print("\n========== ARP SECURITY CHECK ==========")
        print("IP Address:", ip_address)
        print("MAC Address:", mac_address)

        # Check whether the IP address is already trusted
        if ip_address in self.trusted_arp:

            trusted_mac = self.trusted_arp[ip_address]

            if trusted_mac == mac_address:

                print("ARP Status: VALID")
                print("Device information matches.")

                result = True

            else:

                print("ARP Status: SUSPICIOUS")
                print("Possible ARP spoofing detected!")

                result = False

        else:

            print("ARP Status: UNKNOWN")
            print("Device is not in the trusted table.")

            result = False

        print("========================================")

        return result

    def check_frame(self, frame):

        print("\n========== FRAME SECURITY CHECK ==========")

        # Verify the Ethernet frame's CRC
        if frame.verify_fcs():

            print("Frame Status: VALID")
            print("CRC verification successful.")

            result = True

        else:

            print("Frame Status: CORRUPTED")
            print("CRC verification failed.")

            result = False

        print("==========================================")

        return result


# Testing Network Security Checks
if __name__ == "__main__":

    security = NetworkSecurityChecks()

    # Add trusted network devices
    security.add_trusted_device(
        "192.168.1.10",
        "AA:AA:AA:AA:AA:AA"
    )

    security.add_trusted_device(
        "192.168.1.20",
        "BB:BB:BB:BB:BB:BB"
    )

    # Test a correct ARP mapping
    security.check_arp(
        "192.168.1.10",
        "AA:AA:AA:AA:AA:AA"
    )

    # Test a suspicious ARP mapping
    security.check_arp(
        "192.168.1.10",
        "CC:CC:CC:CC:CC:CC"
    )

    # Create a valid Ethernet frame
    frame = EthernetFrame(
        destination_mac="BB:BB:BB:BB:BB:BB",
        source_mac="AA:AA:AA:AA:AA:AA",
        ethertype=EthernetFrame.IPV4,
        payload="Hello Computer B"
    )

    # Check the original frame
    security.check_frame(frame)

    # Simulate frame corruption
    frame.corrupt_payload()

    # Check the corrupted frame
    security.check_frame(frame)
