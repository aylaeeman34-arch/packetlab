"""Run the udp module from the command line:  python -m examples.udp_demo"""
from packetlab.transport_layer import udp

# Run UDP using the README example
inputs = {
    "src_port": 5000,
    "dst_port": 53,
    "message": "hello",
    "flip_bit": -1
}

output = udp.run(inputs)

# Display the UDP processing steps
print("======================================")
print("UDP TEST")
print("======================================")

for step in output["steps"]:
    print("\n" + step["title"])
    print(step["detail"])

print("\nFinal Result:")
print(output["result"])

print("======================================")