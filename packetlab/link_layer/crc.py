
def calculate_crc32(data):
    # Start with the initial CRC value
    crc = 0xFFFFFFFF

    # Process each byte of the data
    for byte in data:
        crc = crc ^ byte

        # Process the 8 bits of the current byte
        for bit in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xEDB88320
            else:
                crc = crc >> 1

    # Apply the final XOR
    crc = crc ^ 0xFFFFFFFF

    return crc


# Testing the CRC-32 function
if __name__ == "__main__":

    test_data = b"123456789"

    result = calculate_crc32(test_data)

    print("========== CRC-32 TEST ==========")
    print("Input Data:", test_data)
    print("CRC Value: ", f"0x{result:08X}")
    print("=================================")
