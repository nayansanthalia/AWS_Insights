import urllib.request
import json
import sys

BASE_URL = "http://localhost:8000/api/chat"

def post_json(url, data):
    req = urllib.request.Request(url, method="POST")
    req.add_header('Content-Type', 'application/json')
    body = json.dumps(data).encode('utf-8')
    try:
        with urllib.request.urlopen(req, data=body) as f:
            return json.load(f)
    except Exception as e:
        print(f"Request failed: {e}")
        return None

print("\n--- Step 1: Initial Greeting ---")
resp1 = post_json(BASE_URL, {"message": "hi"})
if resp1:
    print(f"AI: {resp1['message']}")
    print(f"Debug: Confidence={resp1.get('debug_info', {}).get('confidence_score')}")
    session_id = resp1["sessionId"]
else:
    sys.exit(1)

print("\n--- Step 2: Domain Specific ---")
resp2 = post_json(BASE_URL, {"message": "I need a healthcare app for patients", "sessionId": session_id})
if resp2:
    print(f"AI: {resp2['message']}")
    print(f"Debug: Confidence={resp2.get('debug_info', {}).get('confidence_score')}")
    print(f"Debug: Missing={resp2.get('debug_info', {}).get('missing_fields')}")

print("\n--- Step 3: Full Details ---")
resp3 = post_json(BASE_URL, {"message": "It will have 10k users, needs to be HIPAA compliant, and I have a low budget.", "sessionId": session_id})
if resp3:
    if resp3.get("ready"):
        print(f"AI: {resp3['message']}")
        print(f"Analysis Mode: {resp3.get('analysis', {}).get('analysisMode')}")
    else:
        print(f"AI: {resp3['message']}")
        print(f"Debug: Confidence={resp3.get('debug_info', {}).get('confidence_score')}")
