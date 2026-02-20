import requests
import json
import sys

BASE_URL = "http://localhost:8000/api/chat"

def print_step(step, data):
    print(f"\n--- Step {step} ---")
    print(json.dumps(data, indent=2))

try:
    # Step 1: Hi
    resp1 = requests.post(BASE_URL, json={"message": "hi"})
    data1 = resp1.json()
    print_step(1, data1)
    session_id = data1.get("sessionId")
    if not session_id:
        print("Error: No session ID")
        sys.exit(1)

    # Step 2: Topic
    resp2 = requests.post(BASE_URL, json={"message": "I want to build a video streaming app", "sessionId": session_id})
    data2 = resp2.json()
    print_step(2, data2)

    # Step 3: Details
    resp3 = requests.post(BASE_URL, json={"message": "It needs to handle 10k users, real-time streaming, and I have a low budget", "sessionId": session_id})
    data3 = resp3.json()
    print_step(3, data3)

except Exception as e:
    print(f"Error: {e}")
