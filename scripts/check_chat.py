import datetime
import json
import os
from pathlib import Path
import urllib.parse
import urllib.request

password = os.environ["BANK_DEMO_PASSWORD"]
endpoint = os.getenv("BANK_CHAT_URL", "http://localhost:8888/api/chat")
data = urllib.parse.urlencode({"grant_type": "password", "client_id": "bank-frontend", "username": "demo", "password": password}).encode()
request = urllib.request.Request("http://localhost:18080/realms/bank-exam/protocol/openid-connect/token", data=data)
token = json.load(urllib.request.urlopen(request, timeout=30))["access_token"]
question = "Utilise obligatoirement list_transfers pour lire mes virements, puis donne leurs montants et états. Ne devine rien."
request = urllib.request.Request(endpoint, data=json.dumps({"message": question}).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer " + token})
response = json.load(urllib.request.urlopen(request, timeout=240))
assert "list_transfers" in response.get("tools", ""), response
assert response.get("answer"), response
result = {"date": datetime.datetime.now(datetime.timezone.utc).isoformat(), "endpoint": endpoint, "model": os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b"), "question": question, "answer": response["answer"], "tools": response["tools"], "passed": True}
output = Path(__file__).resolve().parents[1] / "docs/evidence/chat.json"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print("PASS Ollama + real MCP:", response["tools"], flush=True)
print(response["answer"], flush=True)
