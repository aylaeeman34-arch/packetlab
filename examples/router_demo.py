"""Run the router module from the command line:  python -m examples.router_demo"""
from packetlab.network_layer import router

# Run the router using the README example
inputs = {
    "dest": "200.23.24.170",
    "ttl": 64
}

output = router.run(inputs)

# Display the routing steps
print("======================================")
print("ROUTER TEST")
print("======================================")

for step in output["steps"]:
    print("\n" + step["title"])
    print(step["detail"])

print("\nFinal Result:")
print(output["result"])

print("======================================")