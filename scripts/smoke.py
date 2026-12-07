import datetime
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request

base = os.getenv("BANK_URL", "http://localhost:8888")
oidc = os.getenv("OIDC_URL", "http://localhost:18080")
password = os.environ["BANK_DEMO_PASSWORD"]
checks = []

def request(url, body=None, token=None, method=None, expected=200, timeout=30):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        response = urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as error:
        response = error
    content = response.read().decode()
    assert response.status == expected, f"{url}: expected {expected}, got {response.status}: {content}"
    return json.loads(content) if content else None

def token(user):
    data = urllib.parse.urlencode({"grant_type": "password", "client_id": "bank-frontend", "username": user, "password": password}).encode()
    req = urllib.request.Request(oidc + "/realms/bank-exam/protocol/openid-connect/token", data=data)
    return json.load(urllib.request.urlopen(req, timeout=30))["access_token"]

def check(name):
    checks.append({"name": name, "passed": True})
    print("PASS", name, flush=True)

def eventually(path, bearer, predicate):
    last_error = None
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        try:
            value = request(base + path, token=bearer, timeout=5)
            if predicate(value):
                return value
        except (AssertionError, urllib.error.URLError, TimeoutError) as error:
            last_error = error
        time.sleep(1)
    raise AssertionError("Projection timeout: " + path) from last_error

def rpc(port, bearer, method, params=None, expected_error=None):
    response = request(f"http://localhost:{port}/mcp", {"jsonrpc": "2.0", "id": len(checks) + 1, "method": method, "params": params or {}}, bearer)
    if expected_error:
        assert response["error"]["code"] == expected_error
    else:
        assert "result" in response, response
    return response

def main():
    bearer = token("demo")
    other = token("other")
    eventually("/api/query/beneficiaries", bearer, lambda items: isinstance(items, list))
    eventually("/api/query/transfers", bearer, lambda items: isinstance(items, list))
    request(base + "/api/query/beneficiaries", expected=401)
    check("Anonymous requests rejected")
    rib = "123456789012345678901234"
    beneficiary = request(base + "/api/commands/beneficiaries", {"lastName": "Heddaya", "firstName": "Abderrahmane", "rib": rib, "type": "PHYSIQUE"}, bearer, expected=201)["id"]
    eventually("/api/query/beneficiaries", bearer, lambda items: any(item["id"] == beneficiary for item in items))
    check("Beneficiary command projected to H2")
    request(base + "/api/query/beneficiaries/" + beneficiary, token=other, expected=404)
    check("Other owner cannot read beneficiary")
    request(base + "/api/commands/beneficiaries", {"lastName": "Test", "firstName": "RIB", "rib": "123", "type": "PHYSIQUE"}, bearer, expected=400)
    check("Invalid RIB rejected")
    payload = {"beneficiaryId": beneficiary, "sourceRib": rib, "amount": 100, "description": "Test intégration", "date": datetime.datetime.now(datetime.timezone.utc).isoformat(), "type": "NORMAL"}
    request(base + "/api/commands/transfers", payload, bearer, expected=400)
    check("Amount equal to 100 DH rejected")
    payload["amount"] = 10001
    request(base + "/api/commands/transfers", payload, bearer, expected=400)
    check("Insufficient simulated balance rejected")
    payload["amount"] = 250
    request(base + "/api/commands/transfers", payload, other, expected=400)
    check("Other owner's beneficiary rejected on transfer creation")
    transfer = request(base + "/api/commands/transfers", payload, bearer, expected=201)["id"]
    eventually("/api/query/transfers", bearer, lambda items: any(item["id"] == transfer and item["status"] == "PENDING" for item in items))
    check("Transfer created as PENDING")
    request(base + "/api/commands/transfers/" + transfer + "/status", {"status": "EXECUTED"}, bearer, method="PUT")
    eventually("/api/query/transfers/" + transfer, bearer, lambda item: item["status"] == "EXECUTED")
    check("PENDING to EXECUTED projected")
    request(base + "/api/commands/transfers/" + transfer + "/status", {"status": "CANCELED"}, bearer, method="PUT", expected=409)
    check("Final-state transition rejected")
    events = request(base + "/api/query/transfers/" + transfer + "/events", token=bearer)
    assert len(events) == 2 and events[0]["type"] == "TransferCreatedEvent"
    check("Two immutable events read from Axon Server")
    for port in (8081, 8082):
        assert rpc(port, bearer, "initialize")["result"]["protocolVersion"] == "2025-03-26"
        tools = rpc(port, bearer, "tools/list")["result"]["tools"]
        assert len(tools) == 2 and all(tool["annotations"]["readOnlyHint"] for tool in tools)
        rpc(port, bearer, "tools/call", {"name": "execute_transfer"}, expected_error=-32602)
    check("Both MCP servers initialize, discover read tools and reject writes")
    result = rpc(8081, other, "tools/call", {"name": "get_beneficiary", "arguments": {"id": beneficiary}})
    assert result["result"]["isError"] is True
    check("MCP scopes data to authenticated owner")
    result = rpc(8082, bearer, "tools/call", {"name": "list_transfers", "arguments": {}})
    assert transfer in result["result"]["content"][0]["text"]
    check("MCP reads real transfer projection")
    if os.getenv("TEST_CHAT") == "1":
        answer = request(base + "/api/chat", {"message": "Utilise list_transfers pour lister mes virements. Donne les montants et les états."}, bearer, timeout=240)
        assert answer.get("answer"), answer
        print("CHAT", answer["answer"], flush=True)
        check("Ollama responds through chat endpoint; inspect response and logs for tool usage")
    output = Path(__file__).resolve().parents[1] / "docs" / "evidence"
    output.mkdir(parents=True, exist_ok=True)
    (output / "smoke.json").write_text(json.dumps({"date": datetime.datetime.now(datetime.timezone.utc).isoformat(), "checks": checks}, indent=2), encoding="utf-8")
    print(f"{len(checks)} checks passed", flush=True)

if __name__ == "__main__":
    main()
