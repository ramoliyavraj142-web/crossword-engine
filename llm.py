"""Small Gemini client shared by the creator and player agents."""
import json
import os
import time
from pathlib import Path

import certifi
import urllib3

for line in Path(".env").read_text().splitlines():
    if "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip("\"'"))

MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-latest")
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
http = urllib3.PoolManager(cert_reqs="CERT_REQUIRED", ca_certs=certifi.where())


def ask(prompt, as_json=False, temperature=0.7):
    config = {"temperature": temperature}
    if as_json:
        config["responseMimeType"] = "application/json"
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": config}

    error = ""
    for attempt in range(12):
        print(f"  asking {MODEL} (try {attempt + 1})...", flush=True)
        try:
            r = http.request(
                "POST", URL, body=json.dumps(body), timeout=300, retries=False,
                headers={"Content-Type": "application/json",
                         "x-goog-api-key": os.environ["GEMINI_API_KEY"]},
            )
            if r.status == 200:
                parts = r.json()["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts)
                return json.loads(text) if as_json else text
            error = f"{r.status}: {r.data.decode()[:500]}"
            if r.status not in (429, 500, 503, 504):
                break
        except (urllib3.exceptions.HTTPError, json.JSONDecodeError, KeyError) as e:
            error = repr(e)
        print(f"  failed: {error[:150]}")
        time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"Gemini error: {error}")


if __name__ == "__main__":
    print(ask("Reply with exactly: key works"))
