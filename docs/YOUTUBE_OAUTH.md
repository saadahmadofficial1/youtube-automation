# YouTube OAuth readiness

Local Desktop OAuth client: `config/credentials.json` (gitignored, mode `0600`). Token: `config/youtube-token.json` (gitignored, mode `0600`).

Requested permissions at future consent:

- `youtube.upload` — manage videos uploaded by this application.
- `youtube.readonly` — view authenticated YouTube account/channel so target identity can be reconciled before upload.

Broader `youtube` and `youtube.force-ssl` scopes are excluded. Flow uses system browser, loopback redirect, PKCE S256, state validation, and offline access only because scheduled/resumable uploads later require refresh capability. Consent and read-only target-channel verification completed on 2026-09-01. No upload ran.

Authenticated account semantically matched configured European Wisdom handle. Channel ID and account statistics are not stored in documentation. Explicit approve/publish commands now enable per-job publishing; no real upload has been attempted. API audit restrictions may force private visibility.
