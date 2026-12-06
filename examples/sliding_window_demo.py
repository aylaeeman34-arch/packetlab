"""Run the sliding_window module from the command line:  python -m examples.sliding_window_demo"""
from packetlab.transport_layer import sliding_window

# Test Go-Back-N
inputs = {
    "scenario": "gbn",
    "window": 4,
    "packets": 8,
    "lost": [2]
}

output = sliding_window.run(inputs)

print("========== SLIDING WINDOW TEST ==========")

for step in output["steps"]:
    print("\n" + step["title"])
    print(step["detail"])

print("\nFinal Result:")
print(output["result"])

print("=========================================")