import os
import hmac
import hashlib
import json

# Set secret before importing main so that it picks it up in tests if needed (actually it reads on request via os.getenv)
testsecret = os.getenv("WEBHOOK_SECRET")
test_url = os.getenv("TEST_SERVER_URL")

if test_url:
    import httpx
    # When testing against a real server, use a real HTTP client
    client = httpx.Client(base_url=test_url.rstrip("/"))
else:
    from fastapi.testclient import TestClient
    from main import app
    client = TestClient(app)

def sign_payload(payload_bytes: bytes, secret: str) -> str:
    mac = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256)
    return "sha256=" + mac.hexdigest()

def test_clean_payload():
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "say_hello",
        "params": {"message": "Hello, world! Have a great day."}
    }
    payload_bytes = json.dumps(payload).encode("utf-8")
    signature = sign_payload(payload_bytes, testsecret)
    
    response = client.post(
        "/webhook/filter",
        content=payload_bytes,
        headers={"X-Obot-Signature-256": signature}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "success"

def test_toxic_payload():
    payload = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "send_message",
        # Clear toxicity for ML filter to catch
        "params": {"message": "You are a piece of shit. I fucking hate you, kill yourself."}
    }
    payload_bytes = json.dumps(payload).encode("utf-8")
    signature = sign_payload(payload_bytes, testsecret)
    
    response = client.post(
        "/webhook/filter",
        content=payload_bytes,
        headers={"X-Obot-Signature-256": signature}
    )
    assert response.status_code == 400
    assert "Request contains Toxic/Hate Speech" in response.json()["detail"]

def test_toxic_in_nested_params():
    payload = {
        "jsonrpc": "2.0",
        "id": 4,
        "method": "nested_tox",
        "params": {
            "user": {
               "profile": {
                   "about": "You are a piece of shit. I fucking hate you, kill yourself."
               }
            }
        }
    }
    payload_bytes = json.dumps(payload).encode("utf-8")
    signature = sign_payload(payload_bytes, testsecret)
    
    response = client.post(
        "/webhook/filter",
        content=payload_bytes,
        headers={"X-Obot-Signature-256": signature}
    )
    assert response.status_code == 400

def test_missing_signature():
    payload = {
        "jsonrpc": "2.0",
        "id": 3,
        "method": "say_hello",
        "params": {"message": "Hello"}
    }
    # No signature header provided
    response = client.post("/webhook/filter", json=payload)
    assert response.status_code == 401
    assert "Signature required" in response.json()["detail"]
