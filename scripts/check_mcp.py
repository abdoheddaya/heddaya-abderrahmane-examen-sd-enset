import asyncio
import datetime
import json
import os
from pathlib import Path
import urllib.parse
import urllib.request
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    password = os.environ["BANK_DEMO_PASSWORD"]
    data = urllib.parse.urlencode({"grant_type": "password", "client_id": "bank-frontend", "username": "demo", "password": password}).encode()
    endpoint = "http://localhost:18080/realms/bank-exam/protocol/openid-connect/token"
    token = json.load(urllib.request.urlopen(urllib.request.Request(endpoint, data=data), timeout=30))["access_token"]
    results = []
    for port, tool in ((8081, "list_beneficiaries"), (8082, "list_transfers")):
        async with streamablehttp_client(f"http://localhost:{port}/mcp", headers={"Authorization": "Bearer " + token}) as (read, write, _):
            async with ClientSession(read, write) as session:
                initialized = await session.initialize()
                listed = await session.list_tools()
                names = [item.name for item in listed.tools]
                assert tool in names
                assert all(item.annotations.readOnlyHint for item in listed.tools)
                response = await session.call_tool(tool, {})
                assert not response.isError
                results.append({"port": port, "protocol": initialized.protocolVersion, "tools": names, "called": tool, "passed": True})
                print("PASS official MCP SDK", port, initialized.protocolVersion, names, flush=True)
    output = Path(__file__).resolve().parents[1] / "docs/evidence/mcp-sdk.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"date": datetime.datetime.now(datetime.timezone.utc).isoformat(), "results": results}, indent=2), encoding="utf-8")

if __name__ == "__main__":
    asyncio.run(main())
