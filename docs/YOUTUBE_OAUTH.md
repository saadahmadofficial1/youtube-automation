# YouTube OAuth readiness

Local Desktop OAuth client: `config/credentials.json` (gitignored, mode `0600`). Token destination: `config/youtube-token.json` (gitignored, not created).

Requested permissions at future consent:

- `youtube.upload` — manage videos uploaded by this application.
- `youtube.readonly` — view authenticated YouTube account/channel so target identity can be reconciled before upload.

Broader `youtube` and `youtube.force-ssl` scopes are excluded. Flow uses system browser, loopback redirect, PKCE S256, state validation, and offline access only because scheduled/resumable uploads later require refresh capability. Consent, token exchange, account lookup, and uploads have not run.

Next authorized step requires Saad present: start consent, inspect both requested permissions, choose European Wisdom account, then approve. Even after consent, uploader remains dry-run/private-only until separate explicit publish enablement.
