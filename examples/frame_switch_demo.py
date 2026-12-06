
from packetlab.link_layer.frame import EthernetFrame
from packetlab.link_layer.switch import LearningSwitch
from packetlab.security.security_checks import NetworkSecurityChecks


# Create the learning switch
switch = LearningSwitch(
    ports=["Port 1", "Port 2", "Port 3"]
)

# Create the network security checker
security = NetworkSecurityChecks()


# Register trusted network devices
security.add_trusted_device(
    "192.168.1.10",
    "AA:AA:AA:AA:AA:AA"
)

security.add_trusted_device(
    "192.168.1.20",
    "BB:BB:BB:BB:BB:BB"
)


# Create an Ethernet frame from Computer A to Computer B
frame = EthernetFrame(
    destination_mac="BB:BB:BB:BB:BB:BB",
    source_mac="AA:AA:AA:AA:AA:AA",
    ethertype=EthernetFrame.IPV4,
    payload="Hello Computer B"
)


print("\n========== COMPUTER A TRANSMISSION ==========")

# Check whether the original frame is valid
if security.check_frame(frame):

    print("\nFrame passed security verification.")

    # Send the frame from Computer A through Port 1
    switch.forward_frame(
        source_mac=frame.source_mac,
        destination_mac=frame.destination_mac,
        incoming_port="Port 1"
    )

else:

    print("Frame rejected because it is corrupted.")


# Computer B creates a reply to Computer A
reply_frame = EthernetFrame(
    destination_mac="AA:AA:AA:AA:AA:AA",
    source_mac="BB:BB:BB:BB:BB:BB",
    ethertype=EthernetFrame.IPV4,
    payload="Hello Computer A"
)


print("\n========== COMPUTER B REPLY ==========")

# Check whether the reply frame is valid
if security.check_frame(reply_frame):

    print("\nReply frame passed security verification.")

    # Send the reply from Computer B through Port 2
    switch.forward_frame(
        source_mac=reply_frame.source_mac,
        destination_mac=reply_frame.destination_mac,
        incoming_port="Port 2"
    )

else:

    print("Reply frame rejected because it is corrupted.")


# Display the final MAC address table
switch.display_mac_table()


print("\n========== INTEGRATION TEST COMPLETE ==========")
