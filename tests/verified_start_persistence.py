"""Check that rerunning the public entry preserves a throwaway user's PDF and configuration."""
import argparse
import hashlib
import json
import secrets
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from tests.e2e_real_upload import ROOT, make_pdf


def check(mode, url):
    if urlsplit(url).hostname not in {"localhost", "127.0.0.1"}:
        raise ValueError("Expected the local acceptance deployment")
    statefile = ROOT / "tmp/startup/persistence.json"
    config_digest = hashlib.sha256((ROOT / ".env").read_bytes()).hexdigest()
    with httpx.Client(base_url=url, timeout=15) as client:
        if mode == "seed":
            account = {"username": "verify-" + secrets.token_hex(5), "password": secrets.token_urlsafe(20)}
            client.post("/api/v1/users", json=account).raise_for_status()
        else:
            state = json.loads(statefile.read_bytes())
            assert state["config_digest"] == config_digest
            account = state["account"]
        login = client.post("/api/v1/sessions", json=account).raise_for_status()
        headers = {"Authorization": "Bearer " + login.json()["data"]["token"]}
        if mode == "seed":
            pdf = make_pdf(["Verified startup persistence"])
            upload = client.post("/api/v1/papers", headers=headers,
                                 files={"file": ("verification.pdf", pdf, "application/pdf")}).raise_for_status()
            state = {"account": account, "file": upload.json()["data"]["task_id"],
                     "digest": hashlib.sha256(pdf).hexdigest(), "config_digest": config_digest}
            statefile.write_text(json.dumps(state), encoding="utf-8")
        files = client.get("/api/v1/paper-files", headers=headers).raise_for_status().json()["data"]
        assert any(f["id"] == state["file"] and f["filename"] == "verification.pdf" for f in files)
        content = client.get(f"/api/v1/paper-files/{state['file']}/content", headers=headers).raise_for_status()
        assert hashlib.sha256(content.content).hexdigest() == state["digest"]
    print(f"{mode} passed: account, owner library, original PDF and .env verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["seed", "check"])
    parser.add_argument("url")
    args = parser.parse_args()
    check(args.mode, args.url)
