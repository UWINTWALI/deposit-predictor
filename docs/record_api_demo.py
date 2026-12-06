"""Send the demo requests to a RUNNING server and write docs/api_demo.md.

    uvicorn app.main:app --port 8000        (in one terminal)
    python docs/record_api_demo.py           (in another)
"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.samples import SAMPLE_CLIENTS  # noqa: E402

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parent / "api_demo.md"

CASES = [
    ("GET", "/health", None, "Health check"),
    ("POST", "/predict", SAMPLE_CLIENTS[0], "Valid client 1: low score (test row 11933, did not subscribe)"),
    ("POST", "/predict", SAMPLE_CLIENTS[1], "Valid client 2: medium score (test row 43744, did not subscribe)"),
    ("POST", "/predict", SAMPLE_CLIENTS[2], "Valid client 3: high score (test row 44674, subscribed)"),
    ("POST", "/predict", dict(SAMPLE_CLIENTS[0], age=-5, month="May", duration=300),
     "Invalid client: negative age, wrong month spelling, and the forbidden `duration`"),
    ("POST", "/predict_batch", {"clients": list(SAMPLE_CLIENTS)}, "Batch of the 3 valid clients"),
]


def wait_for_server(client, tries=60):
    for _ in range(tries):
        try:
            if client.get(f"{BASE}/health").status_code == 200:
                return
        except httpx.TransportError:
            pass
        time.sleep(1)
    sys.exit(f"Server not reachable at {BASE}")


def main():
    lines = ["# API demonstration (recorded requests and real responses)", "",
             f"Recorded {datetime.now():%d %B %Y %H:%M} against `{BASE}` "
             "(uvicorn, model v1.0.0). Regenerate with `python docs/record_api_demo.py`.", ""]
    with httpx.Client(timeout=30) as client:
        wait_for_server(client)
        for number, (method, path, body, title) in enumerate(CASES, 1):
            response = client.request(method, f"{BASE}{path}", json=body)
            lines += [f"## {number}. {title}", "", "Request:", "", "```bash"]
            if body is None:
                lines.append(f"curl {BASE}{path}")
            else:
                lines.append(f"curl -X {method} {BASE}{path} -H \"Content-Type: application/json\" \\")
                lines.append(f"     -d '{json.dumps(body)}'")
            lines += ["```", "", f"Response: **HTTP {response.status_code}**", "", "```json",
                      json.dumps(response.json(), indent=2), "```", ""]
            print(f"{number}. {method} {path} -> {response.status_code}")
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("Written", OUT)


if __name__ == "__main__":
    main()
