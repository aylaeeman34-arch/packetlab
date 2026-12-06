"""Run the subnet_planner module from the command line:  python -m examples.subnet_planner_demo"""
from packetlab.network_layer import subnet_planner

# Run the subnet planner with the README example
inputs = {
    "ip": "200.23.18.5",
    "prefix": 23
}

output = subnet_planner.run(inputs)

# Display the results
print("======================================")
print("SUBNET PLANNER TEST")
print("======================================")

for step in output["steps"]:
    print("\n" + step["title"])
    print(step["detail"])

print("\nFinal Result:")
print(output["result"])

print("======================================")