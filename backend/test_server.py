# -*- coding: utf-8 -*-
import requests
import json

# Define the URL and the Data
# NOTE: app.py runs on port 5001
url = "http://127.0.0.1:5001/query"
payload = {
    "query": "What is the CEO salary?",
    "role": "manager",
    "username": "TestUser",
    "history": []
}
headers = {"Content-Type": "application/json"}

print(f"[TEST] Sending request to {url}...")
print(f"[TEST] Role: {payload['role']}")
print(f"[TEST] Question: {payload['query']}")

try:
    # Send POST request with stream=True since the server streams text
    response = requests.post(url, json=payload, headers=headers, stream=True, timeout=60)

    # Check if successful
    if response.status_code == 200:
        print("\n[OK] SERVER RESPONSE:")
        print("------------------------------------------------")
        full_response = ""
        for chunk in response.iter_content(chunk_size=None, decode_unicode=True):
            full_response += chunk
            print(chunk, end="", flush=True)
        print("\n------------------------------------------------")
        sources_header = response.headers.get("X-Sources", "[]")
        sources = json.loads(sources_header)
        print(f"[OK] Sources: {sources}")
    elif response.status_code == 503:
        print(f"\n[WARN] AI Engine offline: {response.json().get('error')}")
    else:
        print(f"\n[FAIL] Error {response.status_code}: {response.text}")

except Exception as e:
    print(f"\n[FAIL] Connection Failed: {e}")
    print("[HINT] Make sure 'python app.py' is running in a separate terminal!")