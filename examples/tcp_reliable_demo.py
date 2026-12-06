"""Run the tcp_reliable module from the command line:  python -m examples.tcp_reliable_demo"""
from packetlab.transport_layer import tcp_reliable

# Test the lost ACK scenario
inputs = {
    "scenario": "lost_ack"
}

output = tcp_reliable.run(inputs)

print("========== RELIABLE TCP TEST ==========")

for step in output["steps"]:
    print("\n" + step["title"])
    print(step["detail"])

print("\nFinal Result:")
print(output["result"])

print("=======================================")