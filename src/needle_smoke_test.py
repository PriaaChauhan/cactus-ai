
import json
import urllib.request
import urllib.error
import time
import cactus

SWITCH_API = "http://192.168.2.1:8443/api/ports"


# ---------- Shared API helper ----------

def fetch_switch_data():
    request = urllib.request.Request(
        SWITCH_API,
        headers={"Accept": "application/json"}
    )

    with urllib.request.urlopen(request, timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))


def get_port_data(port):
    if not 1 <= port <= 10:
        return None

    ports = fetch_switch_data()
    return ports.get(str(port))


# ---------- Tool 1: Port status ----------

@cactus.tool
def get_port_status(port: int):
    """Get the link status, operating speed and traffic counters of a switch port."""

    try:
        data = get_port_data(port)

        if data is None:
            return {"kind": "error", "message": f"Port {port} not found. Valid ports are 1 to 10."}

        print(f"\n[TOOL] Fetching status of port {port}")

        return {
            "kind": "port_status",
            "port": port,
            "link": data["link"],
            "speed_mbps": int(data["speed"]),
            "rx_bytes": data["rx_bytes"],
            "tx_bytes": data["tx_bytes"]
        }

    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError) as e:
        return {"kind": "error", "message": f"Switch API error: {e}"}


# ---------- Tool 2: PoE status ----------

@cactus.tool
def get_poe_status(port: int):
    """Get PoE configuration, enabled state, connection state, voltage, current and power for a switch port."""

    try:
        data = get_port_data(port)

        if data is None:
            return {"kind": "error", "message": f"Port {port} not found. Valid ports are 1 to 10."}

        print(f"\n[TOOL] Fetching PoE information of port {port}")

        poe = data["poe"]

        return {
            "kind": "poe_status",
            "port": port,
            "mode": poe["mode"],
            "enabled": poe["enabled"],
            "connected": poe["connected"],
            "voltage": poe["voltage"],
            "current": poe["current"],
            "power": poe["power"]
        }

    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError) as e:
        return {"kind": "error", "message": f"Switch API error: {e}"}


# ---------- Tool 3: All ports ----------

@cactus.tool
def get_all_ports():
    """Get the current link status and speed of all 10 switch ports."""

    try:
        ports = fetch_switch_data()

        print("\n[TOOL] Fetching all switch ports")

        summary = []

        for port_number, data in ports.items():
            summary.append({
                "port": int(port_number),
                "link": data["link"],
                "speed_mbps": int(data["speed"])
            })

        summary.sort(key=lambda item: item["port"])

        return {
            "kind": "all_ports",
            "total_ports": len(summary),
            "ports": summary
        }

    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError) as e:
        return {"kind": "error", "message": f"Switch API error: {e}"}


# ---------- Human-readable response layer ----------

def format_response(results):

    if not results:
        return "I couldn't retrieve switch information for that request. Please try asking about a port or all ports."

    messages = []

    for item in results:

        kind = item.get("kind")

        if kind == "error":
            messages.append(item["message"])

        elif kind == "port_status":
            state = "online" if item["link"] == "online" else "offline"

            message = (
                f"Port {item['port']} is currently {state}."
            )

            if state == "online":
                message += f" It is operating at {item['speed_mbps']} Mbps."

            message += (
                f"\nReceived traffic: {item['rx_bytes']} bytes."
                f"\nTransmitted traffic: {item['tx_bytes']} bytes."
            )

            messages.append(message)

        elif kind == "poe_status":
            state = "enabled" if item["enabled"] else "disabled"

            message = (
                f"PoE on port {item['port']} is {state}."
                f"\nMode: {item['mode']}."
                f"\nPoE connection reported by the switch: "
                f"{'connected' if item['connected'] else 'not connected'}."
                f"\nPower consumption: {item['power']} W."
                f"\nVoltage: {item['voltage']} V."
                f"\nCurrent: {item['current']}."
            )

            messages.append(message)

        elif kind == "all_ports":
            online = [p for p in item["ports"] if p["link"] == "online"]
            offline = [p for p in item["ports"] if p["link"] == "offline"]

            message = (
                f"The switch has {item['total_ports']} ports."
                f"\nOnline: {len(online)}"
                f"\nOffline: {len(offline)}"
            )

            for port in item["ports"]:
                speed = f"{port['speed_mbps']} Mbps" if port["link"] == "online" else "—"
                message += (
                    f"\nPort {port['port']}: "
                    f"{port['link']} | {speed}"
                )

            messages.append(message)

    return "\n\n".join(messages)


# ---------- Interactive terminal ----------

def main():

    print("Starting Network AI Assistant...")

    start = time.perf_counter()

    with cactus.Cactus(
        tools=[
            get_port_status,
            get_poe_status,
            get_all_ports
        ]
    ) as agent:

        print(f"Assistant initialized in {time.perf_counter() - start:.2f} seconds")

        print("\n===================================")
        print("       NETWORK AI ASSISTANT")
        print("===================================")
        print("Ask questions about your switch.")
        print("Type 'exit' to quit.")

        while True:

            query = input("\nYou: ").strip()

            if query.lower() in {"exit", "quit"}:
                print("\nAssistant: Goodbye!")
                break

            if not query:
                continue

            try:
                result = agent.run(query)
                answer = format_response(result.get("results", []))

                print(f"\nAssistant: {answer}")

            except Exception as e:
                print(f"\nAssistant: Something went wrong: {e}")


if __name__ == "__main__":
    main()
