"""Run the tcp_connection module from the command line:  python -m examples.tcp_connection_demo"""
from packetlab.transport_layer import tcp_connection

# Run TCP using the README example
inputs = {
    "client_isn": 42,
    "server_isn": 79,
    "message": "Hello TCP!",
    "mss": 4,
    "port_open": True
}

output = tcp_connection.run(inputs)

# Display the TCP connection steps
print("======================================")
print("TCP CONNECTION TEST")
print("======================================")

for step in output["steps"]:
    print("\n" + step["title"])
    print(step["detail"])

print("\nFinal Result:")
print(output["result"])

# Display TCP segments if provided
if "segments" in output:
    print("\nTCP Segments:")
    for segment in output["segments"]:
        print(segment)

print("======================================")