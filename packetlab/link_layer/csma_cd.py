
import random
import time


class CSMA_CD:

    def __init__(self, devices):

        self.devices = devices
        self.max_attempts = 5
        self.slot_time = 0.01

    def transmit(self, device_name, frame_data):

        print("\n========== CSMA/CD TRANSMISSION ==========")
        print("Device:", device_name)
        print("Frame:", frame_data)

        attempt = 0

        while attempt < self.max_attempts:

            attempt += 1

            print("\nAttempt:", attempt)

            # Check whether the communication medium is busy
            print(device_name, "is checking the medium...")

            time.sleep(0.5)

            # Simulate whether another device is transmitting
            medium_busy = random.choice([False, False, True])

            if medium_busy:

                print("Medium is busy.")
                print("Waiting before transmission...")

                time.sleep(random.uniform(0.1, 0.5))
                continue

            print("Medium is free.")
            print(device_name, "starts transmitting.")

            # Simulate collision detection
            collision = random.choice([False, False, True])

            if collision:

                print("\nCOLLISION DETECTED!")
                print("Sending jam signal...")

                # Stop transmission after collision
                print(device_name, "stops transmitting.")

                # Calculate Binary Exponential Backoff
                backoff_limit = 2 ** min(attempt, 10)
                wait_slots = random.randint(0, backoff_limit - 1)

                wait_time = wait_slots * self.slot_time

                print("Backoff slots:", wait_slots)
                print("Waiting time:", round(wait_time, 4), "seconds")

                time.sleep(wait_time)

            else:

                print("No collision detected.")
                print("Frame transmitted successfully.")

                print("==========================================")
                return True

        print("\nTransmission failed after maximum attempts.")
        print("==========================================")

        return False


# Testing CSMA/CD
if __name__ == "__main__":

    devices = ["Computer A", "Computer B", "Computer C"]

    network = CSMA_CD(devices)

    # Simulate frame transmission from Computer A
    result = network.transmit(
        device_name="Computer A",
        frame_data="Hello Computer B"
    )

    print("\n========== FINAL RESULT ==========")

    if result:
        print("Transmission Status: SUCCESS")
    else:
        print("Transmission Status: FAILED")

    print("==================================")
