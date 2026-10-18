import json
import base64
import hashlib
import os
import secrets
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen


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


def store_token(path: Path, token: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        json.dump(token, stream)
    os.chmod(path, 0o600)


def channel_matches(configured_handle: str, channel: dict) -> bool:
    actual = channel.get("snippet", {}).get("customUrl", "")
    return actual.casefold().lstrip("@") == configured_handle.casefold().lstrip("@")


def _post_form(url: str, values: dict) -> dict:
    request = Request(url, data=urlencode(values).encode(), headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def _get_channel(access_token: str) -> dict:
    request = Request("https://www.googleapis.com/youtube/v3/channels?part=id,snippet&mine=true", headers={"Authorization": f"Bearer {access_token}"})
    with urlopen(request, timeout=30) as response:
        items = json.load(response).get("items", [])
    return items[0] if len(items) == 1 else {}


def authorize(client_path: Path, token_path: Path, configured_handle: str, timeout_seconds: int = 600, handoff_path: Path | None = None, launch_browser: bool = True) -> str:
    client = json.loads(client_path.read_text())["installed"]
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    expected_state = secrets.token_urlsafe(32)
    result = {}

    class Callback(BaseHTTPRequestHandler):
        def do_GET(self):
            query = parse_qs(urlparse(self.path).query)
            result["code"] = query.get("code", [None])[0]
            result["state"] = query.get("state", [None])[0]
            result["error"] = query.get("error", [None])[0]
            body = b"Authorization received. Return to Codex."
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), Callback)
    server.timeout = timeout_seconds
    redirect_uri = f"http://127.0.0.1:{server.server_port}"
    authorization_url = build_authorization_url(client["client_id"], redirect_uri, challenge, expected_state)
    print("consent_window_open=true", flush=True)
    if handoff_path:
        store_token(handoff_path, {"url": authorization_url})
    if launch_browser:
        webbrowser.open(authorization_url, new=1)
    try:
        # Browsers can send stray requests (favicon, preconnect) first; wait for the real OAuth reply.
        deadline = time.monotonic() + timeout_seconds
        while not (result.get("code") or result.get("error")) and time.monotonic() < deadline:
            server.handle_request()
    finally:
        server.server_close()
        if handoff_path:
            handoff_path.unlink(missing_ok=True)
    if result.get("error") or not result.get("code") or not secrets.compare_digest(result.get("state", ""), expected_state):
        return "consent_not_completed"
    token = _post_form(client["token_uri"], {"client_id": client["client_id"], "client_secret": client["client_secret"], "code": result["code"], "code_verifier": verifier, "grant_type": "authorization_code", "redirect_uri": redirect_uri})
    store_token(token_path, token)
    channel = _get_channel(token["access_token"])
    return "configured_target_confirmed" if channel_matches(configured_handle, channel) else "authenticated_channel_mismatch"


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    try:
        outcome = authorize(root / "config/credentials.json", root / "config/youtube-token.json", "@changetheperspeciveoflife2297", handoff_path=root / "config/.oauth-consent-url", launch_browser=os.environ.get("OAUTH_SKIP_BROWSER_OPEN") != "1")
        print(f"channel_identity={outcome}", flush=True)
    except (OSError, ValueError, KeyError, HTTPError):
        print("oauth_result=failed_without_secret_output", flush=True)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
