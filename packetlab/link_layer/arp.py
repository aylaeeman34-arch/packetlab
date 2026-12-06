
class ARP:

    def __init__(self, sender_ip, sender_mac, target_ip, target_mac=None):

        self.sender_ip = sender_ip
        self.sender_mac = sender_mac
        self.target_ip = target_ip
        self.target_mac = target_mac

    def create_request(self):

        # Request the MAC address of the target IP
        return {
            "operation": "Request",
            "sender_ip": self.sender_ip,
            "sender_mac": self.sender_mac,
            "target_ip": self.target_ip,
            "target_mac": "00:00:00:00:00:00"
        }

    def create_reply(self, target_mac):

        # Reply with the requested MAC address
        return {
            "operation": "Reply",
            "sender_ip": self.target_ip,
            "sender_mac": target_mac,
            "target_ip": self.sender_ip,
            "target_mac": self.sender_mac
        }

    def display(self, message):

        print("\n========== ARP MESSAGE ==========")
        print("Operation:  ", message["operation"])
        print("Sender IP:  ", message["sender_ip"])
        print("Sender MAC: ", message["sender_mac"])
        print("Target IP:  ", message["target_ip"])
        print("Target MAC: ", message["target_mac"])
        print("=================================")


class ARPCache:

    def __init__(self):

        # Store IP addresses and their MAC addresses
        self.cache = {}

    def add_entry(self, ip_address, mac_address):

        self.cache[ip_address] = mac_address

    def lookup(self, ip_address):

        # Find the MAC address for a given IP
        return self.cache.get(ip_address)

    def display(self):

        print("\n========== ARP CACHE ==========")

        if not self.cache:
            print("Cache is empty")

        else:
            for ip, mac in self.cache.items():
                print("IP Address:", ip)
                print("MAC Address:", mac)
                print("------------------------------")

        print("================================")


# Testing ARP Request, Reply and Cache
if __name__ == "__main__":

    computer_a = ARP(
        sender_ip="192.168.1.10",
        sender_mac="AA:AA:AA:AA:AA:AA",
        target_ip="192.168.1.20"
    )

    request = computer_a.create_request()
    computer_a.display(request)

    reply = computer_a.create_reply(
        target_mac="BB:BB:BB:BB:BB:BB"
    )

    computer_a.display(reply)

    # Save the discovered MAC address in the cache
    arp_cache = ARPCache()

    arp_cache.add_entry(
        ip_address=reply["sender_ip"],
        mac_address=reply["sender_mac"]
    )

    arp_cache.display()

    # Search for Computer B in the cache
    print("\n========== CACHE LOOKUP ==========")

    result = arp_cache.lookup("192.168.1.20")

    if result:
        print("MAC Address Found:", result)
    else:
        print("MAC Address Not Found")

    print("==================================")
