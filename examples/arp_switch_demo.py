
from packetlab.link_layer.arp import ARP, ARPCache
from packetlab.link_layer.frame import EthernetFrame
from packetlab.link_layer.switch import LearningSwitch


# Computer A and Computer B network information
computer_a_ip = "192.168.1.10"
computer_a_mac = "AA:AA:AA:AA:AA:AA"

computer_b_ip = "192.168.1.20"
computer_b_mac = "BB:BB:BB:BB:BB:BB"


# Create an ARP cache
arp_cache = ARPCache()


# Create an ARP object for Computer A
arp = ARP(
    sender_ip=computer_a_ip,
    sender_mac=computer_a_mac,
    target_ip=computer_b_ip
)


# Step 1: Computer A sends an ARP request
print("\n========== ARP REQUEST ==========")

request = arp.create_request()
arp.display(request)


# Step 2: Computer B sends an ARP reply
print("\n========== ARP REPLY ==========")

reply = arp.create_reply(
    target_mac=computer_b_mac
)

arp.display(reply)


# Step 3: Computer A saves Computer B's MAC address
arp_cache.add_entry(
    ip_address=reply["sender_ip"],
    mac_address=reply["sender_mac"]
)

print("\n========== ARP CACHE ==========")

arp_cache.display()


# Step 4: Computer A looks up Computer B's MAC address
print("\n========== ARP CACHE LOOKUP ==========")

destination_mac = arp_cache.lookup(computer_b_ip)

if destination_mac:

    print("Destination IP:", computer_b_ip)
    print("Destination MAC:", destination_mac)

else:

    print("MAC address not found.")
    exit()


# Step 5: Create an Ethernet frame using the discovered MAC
frame = EthernetFrame(
    destination_mac=destination_mac,
    source_mac=computer_a_mac,
    ethertype=EthernetFrame.IPV4,
    payload="Hello Computer B"
)


# Step 6: Send the frame through the learning switch
switch = LearningSwitch(
    ports=["Port 1", "Port 2", "Port 3"]
)

print("\n========== ETHERNET TRANSMISSION ==========")

frame.display()

if frame.verify_fcs():

    print("\nFrame verification: VALID")

    switch.forward_frame(
        source_mac=frame.source_mac,
        destination_mac=frame.destination_mac,
        incoming_port="Port 1"
    )

else:

    print("Frame verification failed.")


# Display the switch MAC address table
switch.display_mac_table()


print("\n========== ARP INTEGRATION TEST COMPLETE ==========")
