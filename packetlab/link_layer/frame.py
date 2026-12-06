
from packetlab.link_layer.crc import calculate_crc32


class EthernetFrame:

    IPV4 = 0x0800
    ARP = 0x0806
    IPV6 = 0x86DD

    def __init__(self, destination_mac, source_mac, ethertype, payload):

        self.destination_mac = destination_mac
        self.source_mac = source_mac
        self.ethertype = ethertype
        self.payload = payload

        self.validate_mac(destination_mac)
        self.validate_mac(source_mac)

        if not isinstance(ethertype, int) or not 0 <= ethertype <= 0xFFFF:
            raise ValueError("Invalid EtherType value")

        if not isinstance(payload, str):
            raise ValueError("Payload must be a string")

        # Calculate and store the frame's CRC value
        self.fcs = self.get_fcs()

    def validate_mac(self, mac):

        parts = mac.split(":")

        if len(parts) != 6:
            raise ValueError("Invalid MAC address")

        for part in parts:

            if len(part) != 2:
                raise ValueError("Invalid MAC address")

            try:
                int(part, 16)
            except ValueError:
                raise ValueError("Invalid MAC address")

    def get_protocol(self):

        if self.ethertype == self.IPV4:
            return "IPv4"

        elif self.ethertype == self.ARP:
            return "ARP"

        elif self.ethertype == self.IPV6:
            return "IPv6"

        else:
            return "Unknown Protocol"

    def get_frame_data(self):

        destination = bytes.fromhex(
            self.destination_mac.replace(":", "")
        )

        source = bytes.fromhex(
            self.source_mac.replace(":", "")
        )

        protocol = self.ethertype.to_bytes(2, byteorder="big")

        payload = self.payload.encode("utf-8")

        # Add padding to meet Ethernet's minimum payload size
        if len(payload) < 46:
            payload += b"\x00" * (46 - len(payload))

        return destination + source + protocol + payload

    def get_fcs(self):

        frame_data = self.get_frame_data()

        return calculate_crc32(frame_data)

    def verify_fcs(self):

        calculated_fcs = self.get_fcs()

        return calculated_fcs == self.fcs

    def corrupt_payload(self):

        # Change the payload to simulate transmission damage
        self.payload += "X"

    def display(self):

        print("\n========== ETHERNET FRAME ==========")
        print("Destination MAC:", self.destination_mac)
        print("Source MAC:     ", self.source_mac)
        print("EtherType:      ", f"0x{self.ethertype:04X}")
        print("Protocol:       ", self.get_protocol())
        print("Payload:        ", self.payload)
        print("FCS (CRC-32):   ", f"0x{self.fcs:08X}")
        print("====================================")


# Testing Ethernet Frame and CRC Verification
if __name__ == "__main__":

    frame1 = EthernetFrame(
        destination_mac="BB:BB:BB:BB:BB:BB",
        source_mac="AA:AA:AA:AA:AA:AA",
        ethertype=EthernetFrame.IPV4,
        payload="Hello Computer B"
    )

    frame1.display()

    print("\n========== CRC VERIFICATION ==========")

    if frame1.verify_fcs():
        print("Frame Status: VALID")
    else:
        print("Frame Status: CORRUPTED")

    # Simulate a change during transmission
    frame1.corrupt_payload()

    print("\nAfter transmission damage:")

    if frame1.verify_fcs():
        print("Frame Status: VALID")
    else:
        print("Frame Status: CORRUPTED")

    print("======================================")
