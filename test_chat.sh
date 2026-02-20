#!/bin/bash
# 1. Initial Greeting
echo "--- Step 1: Sending 'hi' ---"
curl -s -X POST http://localhost:8000/api/chat -H "Content-Type: application/json" -d '{"message": "hi"}' > step1.json
cat step1.json
echo ""

# Extract Session ID
SESSION_ID=$(python3 -c "import sys, json; print(json.load(open('step1.json'))['sessionId'])")
echo "Session ID: $SESSION_ID"

# 2. Provide Project Idea
echo "--- Step 2: Sending 'I want to build a video streaming app' ---"
curl -s -X POST http://localhost:8000/api/chat -H "Content-Type: application/json" -d "{\"message\": \"I want to build a video streaming app\", \"sessionId\": \"$SESSION_ID\"}" > step2.json
cat step2.json
echo ""

# 3. Provide Details
echo "--- Step 3: Sending 'It needs to handle 10k users, real-time streaming, and I have a low budget' ---"
curl -s -X POST http://localhost:8000/api/chat -H "Content-Type: application/json" -d "{\"message\": \"It needs to handle 10k users, real-time streaming, and I have a low budget\", \"sessionId\": \"$SESSION_ID\"}" > step3.json
cat step3.json
echo ""
