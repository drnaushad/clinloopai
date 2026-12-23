"""Read-only check of the designated public research origin before changing Pages."""
import json
from pathlib import Path
import requests

ORIGIN = "https://models.clinloopai.app"
SITE = "https://clinloopai.app"
ROOT = Path(__file__).resolve().parents[1]


def fetch(session, path):
    with session.get(ORIGIN + path, headers={"Origin": SITE}, allow_redirects=False,
                     stream=True, timeout=(5, 15)) as response:
        if (response.status_code != 200 or response.headers.get("Access-Control-Allow-Origin") != SITE
                or response.headers.get("Content-Type", "").split(";")[0] != "application/json"):
            raise ValueError("Unexpected gateway status or headers")
        raw = bytearray()
        for chunk in response.iter_content(8192):
            raw.extend(chunk)
            if len(raw) > 512000:
                raise ValueError("Oversized response")
        return json.loads(raw)


def verify(session):
    health = fetch(session, "/health")
    if health != {"status":"ok","scope":"fixed synthetic reports only"}:
        raise ValueError("Unexpected service")
    registry = fetch(session, "/api/v1/demo/models")
    expected = json.loads((ROOT / "public-models.json").read_text())["models"]
    if (registry.get("validated_for_clinical_use") is not False or
            registry.get("input") != "fixed synthetic report text only" or
            registry.get("prompt_version") != "catalogue-instances-v9.1" or
            [item["name"] for item in registry["models"]] != expected or
            any(item["installed"] is not True for item in registry["models"])):
        raise ValueError("Incomplete or unexpected model deployment")
    return {"verified_origin":ORIGIN,"models":len(expected),"clinical_use_authorized":False}


if __name__ == "__main__":
    try:
        with requests.Session() as client:
            client.trust_env = False
            print(json.dumps(verify(client)))
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
        raise SystemExit("Stable origin unverified. Keep existing routing unchanged.") from None
