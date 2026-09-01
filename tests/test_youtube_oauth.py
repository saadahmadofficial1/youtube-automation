import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from src.youtube_oauth import SCOPES, build_authorization_url, validate_client_file


class YouTubeOAuthTests(unittest.TestCase):
    def test_scopes_are_upload_and_readonly_only(self):
        self.assertEqual((
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.readonly",
        ), SCOPES)

    def test_client_validation_accepts_desktop_schema_without_returning_secrets(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "credentials.json"
            path.write_text(json.dumps({"installed": {"client_id": "id", "client_secret": "secret", "auth_uri": "https://accounts.example/auth", "token_uri": "https://accounts.example/token", "redirect_uris": ["http://localhost"]}}))
            self.assertEqual({"valid": True, "client_type": "installed", "redirect_ready": True}, validate_client_file(path))

    def test_authorization_url_uses_pkce_and_never_broad_scope(self):
        url = build_authorization_url("client", "http://127.0.0.1:43123", "challenge", "state")
        query = parse_qs(urlparse(url).query)
        self.assertEqual(["S256"], query["code_challenge_method"])
        self.assertEqual(["consent"], query["prompt"])
        self.assertEqual(["offline"], query["access_type"])
        self.assertEqual(set(SCOPES), set(query["scope"][0].split()))
        self.assertNotIn("https://www.googleapis.com/auth/youtube.force-ssl", query["scope"][0])


if __name__ == "__main__":
    unittest.main()
