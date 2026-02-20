import urllib.request
import json
import sys

BASE_URL = "http://localhost:8000/api/chat"

def post_json(url, data):
    req = urllib.request.Request(url, method="POST")
    req.add_header('Content-Type', 'application/json')
    body = json.dumps(data).encode('utf-8')
    with urllib.request.urlopen(req, data=body) as f:
        return json.load(f)

print("--- Step 1: Initial Greeting ---")
resp1 = post_json(BASE_URL, {"message": "hi"})
print(json.dumps(resp1, indent=2))
session_id = resp1["sessionId"]

print("\n--- Step 2: Project Idea ---")
resp2 = post_json(BASE_URL, {"message": "I want to build a video streaming app", "sessionId": session_id})
print(json.dumps(resp2, indent=2))

print("\n--- Step 3: Details ---")
resp3 = post_json(BASE_URL, {"message": "It needs to handle 10k users, real-time streaming, and I have a low budget", "sessionId": session_id})
print(json.dumps(resp3, indent=2))
