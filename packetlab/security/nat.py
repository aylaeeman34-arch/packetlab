
class NAT:

    def __init__(self, public_ip):

        self.public_ip = public_ip

        # Store private and public address translations
        self.translation_table = {}

        # Start assigning public port numbers
        self.next_port = 10000

    def translate_outgoing(self, private_ip, private_port, destination_ip):

        # Create a key for the internal connection
        connection = (private_ip, private_port, destination_ip)

        # Check whether this connection already exists
        if connection in self.translation_table:

            public_port = self.translation_table[connection]

        else:

            # Assign a new public port
            public_port = self.next_port
            self.next_port += 1

            self.translation_table[connection] = public_port

        print("\n========== NAT TRANSLATION ==========")
        print("Private IP:       ", private_ip)
        print("Private Port:     ", private_port)
        print("Destination IP:   ", destination_ip)
        print("Public IP:        ", self.public_ip)
        print("Translated Port:  ", public_port)
        print("====================================")

        return self.public_ip, public_port

    def display_table(self):

        print("\n========== NAT TRANSLATION TABLE ==========")

        if not self.translation_table:
            print("Translation table is empty.")

        else:

            for connection, public_port in self.translation_table.items():

                private_ip, private_port, destination_ip = connection

                print(
                    private_ip, ":", private_port,
                    "->",
                    self.public_ip, ":", public_port,
                    "| Destination:", destination_ip
                )

        print("===========================================")


# Testing NAT
if __name__ == "__main__":

    nat = NAT(public_ip="203.0.113.1")

    # Computer A sends data to an external server
    nat.translate_outgoing(
        private_ip="192.168.1.10",
        private_port=5000,
        destination_ip="8.8.8.8"
    )

    # Computer B sends data to the same external server
    nat.translate_outgoing(
        private_ip="192.168.1.20",
        private_port=5000,
        destination_ip="8.8.8.8"
    )

    # Display the translation table
    nat.display_table()
