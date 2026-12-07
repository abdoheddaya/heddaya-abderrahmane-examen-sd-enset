import base64
import datetime
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

root = Path(__file__).resolve().parents[1]
output = root / "docs/evidence/audit"
output.mkdir(parents=True, exist_ok=True)
environment = {}
for line in (root / ".env").read_text(encoding="utf-8").splitlines():
    if line and not line.startswith("#") and "=" in line:
        key, value = line.split("=", 1)
        environment[key] = value
environment.update(os.environ)
gateway = "http://localhost:8888"
oidc = "http://localhost:18080"
records = []
report = {
    "startedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "sourceCommit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip(),
    "cases": [],
    "records": records
}

def save():
    (output / "execution.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

def call(identifier, method, url, body=None, token=None, accept="application/json", timeout=30):
    headers = {"Accept": accept}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=headers, method=method)
    started = time.monotonic()
    try:
        response = urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as exception:
        response = exception
    raw = response.read().decode("utf-8")
    try:
        content = json.loads(raw)
    except json.JSONDecodeError:
        content = raw
    record = {
        "id": identifier,
        "date": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "method": method, "url": url, "request": body,
        "authenticated": bool(token),
        "status": response.status, "response": content,
        "elapsedMs": round((time.monotonic() - started) * 1000)
    }
    records.append(record)
    save()
    return record

def login(user):
    data = urllib.parse.urlencode({
        "grant_type": "password", "client_id": "bank-frontend",
        "username": user, "password": environment["BANK_DEMO_PASSWORD"]
    }).encode()
    request = urllib.request.Request(oidc + "/realms/bank-exam/protocol/openid-connect/token", data=data)
    return json.load(urllib.request.urlopen(request, timeout=30))["access_token"]

def case(identifier, label, expected, record, valid):
    report["cases"].append({
        "id": identifier, "label": label, "expected": expected,
        "observed": f"HTTP {record['status']}",
        "record": record["id"], "passed": bool(valid)
    })
    save()
    print(("PASS " if valid else "FAIL ") + identifier + " " + label + f" — HTTP {record['status']}", flush=True)
    if not valid:
        raise AssertionError(identifier + ": " + json.dumps(record["response"], ensure_ascii=False))

def projection(identifier, url, token, predicate):
    last = None
    for attempt in range(30):
        last = call(identifier + "-" + str(attempt), "GET", url, token=token, timeout=10)
        if last["status"] == 200 and predicate(last["response"]):
            return last
        time.sleep(1)
    raise AssertionError("Projection non observée : " + identifier)

def github():
    result = subprocess.run(["git", "-c", "credential.interactive=never", "credential", "fill"],
                            input="protocol=https\nhost=github.com\n\n", capture_output=True, text=True, cwd=root, check=True)
    credentials = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    headers = {"Authorization": "Bearer " + credentials["password"], "Accept": "application/vnd.github+json"}
    base = "https://api.github.com/repos/abdoheddaya/heddaya-abderrahmane-examen-sd-enset"
    def get(path):
        return json.load(urllib.request.urlopen(urllib.request.Request(base + path, headers=headers), timeout=30))
    repository = get("")
    runs = get("/actions/runs?per_page=10")["workflow_runs"]
    candidates = [run for run in runs if run["head_sha"] == report["sourceCommit"]]
    if not candidates:
        candidates = runs
    run = candidates[0]
    jobs = get(f"/actions/runs/{run['id']}/jobs")["jobs"]
    value = {
        "collectedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "visibility": repository["visibility"], "id": run["id"],
        "headSha": run["head_sha"], "event": run["event"], "url": run["html_url"],
        "status": run["status"], "conclusion": run["conclusion"],
        "createdAt": run["created_at"],
        "jobs": [{"name": job["name"], "status": job["status"], "conclusion": job["conclusion"],
                  "url": job["html_url"], "steps": [{"name": step["name"], "status": step["status"], "conclusion": step["conclusion"]} for step in job.get("steps", [])]} for job in jobs]
    }
    (output / "github-actions.json").write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    report["githubActions"] = value
    save()
    print("GitHub Actions:", value["conclusion"], value["url"], flush=True)

def main():
    token = login("demo")
    other = login("other")
    payload = token.split(".")[1]
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    report["jwt"] = {"issuer": claims["iss"], "audience": claims.get("aud"), "roles": claims.get("realm_access", {}).get("roles", [])}
    rib = "123456789012345678901234"
    beneficiary_body = {"lastName": "Validation", "firstName": "Rapport", "rib": rib, "type": "PHYSIQUE"}
    created = call("rib-valid", "POST", gateway + "/api/commands/beneficiaries", beneficiary_body, token)
    case("T01", "RIB valide (24 chiffres)", "HTTP 201 ; bénéficiaire projeté", created, created["status"] == 201)
    beneficiary = created["response"]["id"]
    read = projection("beneficiary-projection", gateway + "/api/query/beneficiaries/" + beneficiary, token, lambda item: item["rib"] == rib)
    report["cases"][-1]["observed"] += " ; GET 200, RIB conservé"
    bad = call("rib-invalid", "POST", gateway + "/api/commands/beneficiaries", dict(beneficiary_body, rib="123"), token)
    case("T02", "RIB invalide (3 chiffres)", "HTTP 400 ; création refusée", bad, bad["status"] == 400)
    transfer_body = {
        "beneficiaryId": beneficiary, "sourceRib": rib, "amount": 100,
        "description": "Validation du rapport", "date": datetime.datetime.now(datetime.timezone.utc).isoformat(), "type": "NORMAL"
    }
    equal = call("amount-100", "POST", gateway + "/api/commands/transfers", transfer_body, token)
    case("T03", "Montant égal à 100 DH", "HTTP 400 ; montant non admis", equal, equal["status"] == 400)
    valid = call("amount-over-100", "POST", gateway + "/api/commands/transfers", dict(transfer_body, amount=100.01), token)
    case("T04", "Montant supérieur à 100 DH (100,01)", "HTTP 201 ; état PENDING", valid, valid["status"] == 201)
    transfer = valid["response"]["id"]
    pending = projection("transfer-pending", gateway + "/api/query/transfers/" + transfer, token, lambda item: item["status"] == "PENDING")
    report["cases"][-1]["observed"] += " ; GET 200, PENDING"
    insufficient = call("balance-insufficient", "POST", gateway + "/api/commands/transfers", dict(transfer_body, amount=10000.01), token)
    case("T05", "Solde simulé insuffisant (10 000,01 DH)", "HTTP 400 ; solde insuffisant", insufficient, insufficient["status"] == 400 and "insuffisant" in str(insufficient["response"]).lower())
    executed = call("pending-executed", "PUT", gateway + "/api/commands/transfers/" + transfer + "/status", {"status": "EXECUTED"}, token)
    case("T06", "Transition PENDING vers EXECUTED", "HTTP 200 ; état EXECUTED", executed, executed["status"] == 200)
    projection("transfer-executed", gateway + "/api/query/transfers/" + transfer, token, lambda item: item["status"] == "EXECUTED")
    report["cases"][-1]["observed"] += " ; GET 200, EXECUTED"
    rejected = call("executed-canceled", "PUT", gateway + "/api/commands/transfers/" + transfer + "/status", {"status": "CANCELED"}, token)
    case("T07", "Transition EXECUTED vers CANCELED", "HTTP 409 ; état final inchangé", rejected, rejected["status"] == 409)
    projection("transfer-unchanged", gateway + "/api/query/transfers/" + transfer, token, lambda item: item["status"] == "EXECUTED")
    report["cases"][-1]["observed"] += " ; GET 200, toujours EXECUTED"
    events = call("axon-events", "GET", gateway + "/api/query/transfers/" + transfer + "/events", token=token)
    assert events["status"] == 200 and [item["type"] for item in events["response"]] == ["TransferCreatedEvent", "TransferStatusChangedEvent"]
    anonymous = call("anonymous", "GET", gateway + "/api/query/beneficiaries/" + beneficiary)
    case("S01", "Absence de jeton", "HTTP 401", anonymous, anonymous["status"] == 401)
    foreign = call("foreign-owner", "GET", gateway + "/api/query/beneficiaries/" + beneficiary, token=other)
    case("S02", "Lecture par un autre propriétaire", "HTTP 404", foreign, foreign["status"] == 404)
    pieces = token.split(".")
    pieces[2] = ("A" if pieces[2][0] != "A" else "B") + pieces[2][1:]
    forged = call("invalid-signature", "GET", gateway + "/api/query/beneficiaries/" + beneficiary, token=".".join(pieces))
    case("S03", "Signature JWT altérée", "HTTP 401", forged, forged["status"] == 401)
    direct = call("backend-direct", "GET", "http://localhost:8081/query/beneficiaries/" + beneficiary, token=token)
    report["gatewayVerified"] = direct["status"] == 200 and read["response"] == direct["response"]
    assert report["gatewayVerified"]
    config_port = environment.get("CONFIG_PORT", "9999")
    config = call("config-server", "GET", f"http://localhost:{config_port}/beneficiary-service/default")
    assert config["status"] == 200 and config["response"]["name"] == "beneficiary-service"
    discovery_port = environment.get("DISCOVERY_PORT", "8761")
    eureka = call("eureka", "GET", f"http://localhost:{discovery_port}/eureka/apps")
    assert eureka["status"] == 200
    applications = eureka["response"]["applications"].get("application", [])
    if isinstance(applications, dict):
        applications = [applications]
    report["registeredApplications"] = [{"name": application["name"], "instances": [{"status": instance["status"], "port": instance["port"]["$"]} for instance in application["instance"]]} for application in applications]
    assert {"BENEFICIARY-SERVICE", "TRANSFER-SERVICE", "CHAT-BOT-SERVICE", "GATEWAY-SERVICE"}.issubset({item["name"] for item in report["registeredApplications"]})
    for port, name in [(8081, "list_beneficiaries"), (8082, "list_transfers")]:
        initialized = call(f"mcp-init-{port}", "POST", f"http://localhost:{port}/mcp", {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "report-audit", "version": "1.0"}}}, token)
        assert initialized["response"]["result"]["protocolVersion"] == "2025-03-26"
        call(f"mcp-notification-{port}", "POST", f"http://localhost:{port}/mcp", {"jsonrpc": "2.0", "method": "notifications/initialized"}, token)
        tools = call(f"mcp-tools-{port}", "POST", f"http://localhost:{port}/mcp", {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, token)
        assert all(tool["annotations"]["readOnlyHint"] for tool in tools["response"]["result"]["tools"])
        forbidden = call(f"mcp-write-{port}", "POST", f"http://localhost:{port}/mcp", {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "execute_transfer", "arguments": {}}}, token)
        assert forbidden["response"]["error"]["code"] == -32602
    report["mcpReadOnlyVerified"] = True
    command = subprocess.run(["docker", "compose", "ps", "-a"], cwd=root, capture_output=True, text=True, check=True)
    (output / "docker-ps.txt").write_text(command.stdout, encoding="utf-8")
    report["dockerCommand"] = "docker compose ps -a"
    report["dockerOutput"] = command.stdout
    try:
        github()
    except Exception as exception:
        report["githubActionsError"] = type(exception).__name__ + ": " + str(exception)
    save()
    answer = call("assistant-mcp", "POST", gateway + "/api/chat", {"message": "Utilise obligatoirement list_transfers pour lire mes virements, puis donne les montants et les états. Réponds en français et brièvement."}, token=login("demo"), timeout=240)
    report["assistantToolVerified"] = answer["status"] == 200 and "list_transfers" in answer["response"].get("tools", "")
    report["completedAt"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    save()
    print("Assistant tool verified:", report["assistantToolVerified"], flush=True)
    print("Evidence saved:", output / "execution.json", flush=True)

if __name__ == "__main__":
    try:
        main()
    except Exception as exception:
        report["error"] = type(exception).__name__ + ": " + str(exception)
        save()
        raise
