import json
from pathlib import Path
from urllib.parse import urlencode


SCOPES = (
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
)


def validate_client_file(path: Path) -> dict:
    document = json.loads(path.read_text())
    installed = document.get("installed")
    required = {"client_id", "client_secret", "auth_uri", "token_uri", "redirect_uris"}
    valid = isinstance(installed, dict) and required.issubset(installed)
    redirects = installed.get("redirect_uris", []) if valid else []
    return {"valid": valid, "client_type": "installed" if valid else "invalid", "redirect_ready": any(uri.startswith(("http://localhost", "http://127.0.0.1")) for uri in redirects)}


def build_authorization_url(client_id: str, redirect_uri: str, challenge: str, state: str) -> str:
    query = urlencode({
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state,
    })
    return f"https://accounts.google.com/o/oauth2/v2/auth?{query}"
