
class LinkAggregation:

    def __init__(self, links):

        # Store all physical links in the group
        self.links = links

        # Track the active status of each physical link
        self.link_status = {}

        for link in links:
            self.link_status[link] = True

    def display_links(self):

        print("\n========== LINK AGGREGATION ==========")

        for link, status in self.link_status.items():

            if status:
                print(link, ": ACTIVE")
            else:
                print(link, ": FAILED")

        print("======================================")

    def get_active_links(self):

        # Return only links that are working
        active_links = []

        for link, status in self.link_status.items():

            if status:
                active_links.append(link)

        return active_links

    def get_total_bandwidth(self, bandwidth_per_link):

        # Calculate bandwidth using active physical links
        active_links = self.get_active_links()

        return len(active_links) * bandwidth_per_link

    def fail_link(self, link):

        # Simulate physical link failure
        if link in self.link_status:

            self.link_status[link] = False

            print("\nLink Failure:", link)

        else:
            print("\nError: Link does not exist")

    def restore_link(self, link):

        # Restore a failed physical link
        if link in self.link_status:

            self.link_status[link] = True

            print("\nLink Restored:", link)

        else:
            print("\nError: Link does not exist")


# Testing Link Aggregation
if __name__ == "__main__":

    # Create a group of four physical links
    aggregation = LinkAggregation(
        links=["Link 1", "Link 2", "Link 3", "Link 4"]
    )

    # Display all links
    aggregation.display_links()

    # Calculate total bandwidth
    bandwidth = aggregation.get_total_bandwidth(1000)

    print("\nTotal Bandwidth:", bandwidth, "Mbps")

    # Simulate failure of one link
    aggregation.fail_link("Link 2")

    aggregation.display_links()

    # Calculate bandwidth after failure
    bandwidth = aggregation.get_total_bandwidth(1000)

    print("\nBandwidth After Failure:", bandwidth, "Mbps")

    # Restore the failed link
    aggregation.restore_link("Link 2")

    aggregation.display_links()

    print("\n======================================")
