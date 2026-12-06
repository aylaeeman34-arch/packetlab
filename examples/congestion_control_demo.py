"""Run the congestion_control module from the command line:  python -m examples.congestion_control_demo"""
from packetlab.transport_layer import congestion_control

# Use the default inputs provided by the module
inputs = {
    item["name"]: item["default"]
    for item in congestion_control.MODULE["inputs"]
}

# Run the congestion control simulation
output = congestion_control.run(inputs)

print("======================================")
print("CONGESTION CONTROL TEST")
print("======================================")

print("\nAlgorithm:", inputs["algorithm"])

print("\nSimulation Steps:")
for step in output["steps"]:
    print("\n" + step["title"])
    print(step["detail"])

print("\nFinal Result:")
print(output["result"])

if "history" in output:
    print("\nCongestion Window History:")
    print(output["history"])

print("\n======================================")
print("CONGESTION CONTROL TEST COMPLETED")
print("======================================")
