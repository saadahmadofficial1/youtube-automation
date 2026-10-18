# European Wisdom automation — phase 1

Policy-first orchestration around OpenMontage and existing Project-Masterpiece styling. Publishing is available through an explicit approval gate. The legacy upload command still makes dry-run receipts.

## Simple commands

```bash
python3 -m src.cli new "How Roman roads shaped Europe"
python3 -m src.cli run JOB_ID --smoke
python3 -m src.cli upload JOB_ID
python3 -m unittest discover -s tests -v
```

First real local pilot: `pilots/balmis-es/`. Rebuild with `python3 scripts/build_balmis_pilot.py`; generated media stays gitignored. Review `manifest.json`, `qa.json`, contact sheets, 69.9-second Spanish master, and 37.3-second semantic Short before any private upload approval.

One manifest under `jobs/` is canonical and checkpointed after every stage. Re-running skips completed stages. Daily default: one original 60–120 second topic, ES/FR/DE backlog variants, and up to six total Shorts. Only distinct, policy-approved content may publish; human review remains required.

## Architecture

- OpenMontage: isolated AGPL-3.0 vendor checkout; production interaction only across manifests/subprocesses. No upstream code copied. Installer refuses unpinned checkout.
- Project-Masterpiece: read-only style source. `config/style.json` adapts palette, Inter typography, motion, centered captions, and 9:16 safe zones.
- Free defaults: Archive.org, Wikimedia, NASA, optional free Pexels key; Piper TTS; Remotion/HyperFrames/FFmpeg. No local diffusion/video models.
- YouTube: explicit approve/publish commands support resumable uploads, status checks and optional thumbnails. Unapproved jobs cannot upload.
- Target channel: `https://youtube.com/@changetheperspeciveoflife2297` (`@changetheperspeciveoflife2297`), user-confirmed but not web-verified due throttling. No channel ID or statistics recorded.
- Editorial niche: approved motivational, accurate history of Spain, France, and Germany. Each piece teaches a specific subject and ends with a modern-life takeaway; see `docs/EDITORIAL_POLICY.md`.
- Provisional schedule: long video 19:00 and Short 12:30 `Europe/Paris`; analytics overrides timing after OAuth access. Language rotation: Mon/Thu/Sun FR, Tue/Fri ES, Wed/Sat DE, with Sunday allowed to use best-performing theme.
- Multi-language audio: preferred with translated metadata if YouTube Studio confirms eligibility; otherwise language rotation. No eligibility is assumed.
- Shorts: semantic self-contained extraction with traceable master timestamps, sentence-safe cuts, shot-specific smart crop, subject-aware one-line captions, and sampled-frame review artifact.
- Recovery: durable scene manifest records timing, asset origin/reality/rights, narration readiness, claim sources, revision history, and Short parent-scene lineage. Scene repair preserves good scenes and invalidates downstream stages.
- Review boundary: separate editorial and publication approvals. Simulated/stale narration, unresolved claims/rights, or uncertain upload state fail closed; future account-backed uncertain uploads require channel reconciliation before retry.
- Analytics design: future local SQLite, separate long/Short baselines, simulated data excluded, and learnings require human approval. Disabled until OAuth and real channel data exist.
- OAuth: existing Desktop client stored locally at gitignored `config/credentials.json` with mode `0600`. Consent completed. Granted scopes are `youtube.upload` + `youtube.readonly`; see `docs/YOUTUBE_OAUTH.md`.

## Required before production

1. Connected external SSD if legacy media recovery is wanted.
2. Google OAuth approval and suitable YouTube Data API project.
3. Audience timing data after OAuth, to replace provisional schedule.
4. Manual YouTube Studio confirmation of multi-language audio eligibility.
5. Rotation of exposed Telegram bot credential found in existing Project-Masterpiece documentation.

No public upload, credential rotation, account mutation, or external media recovery is performed here.

## Publishing

No real upload was made while implementing this feature. Saad must review the actual media before approval; Claude should perform the first real upload only after that approval.

Prepare a canonical `jobs/JOB_ID.json` with passing quality gates and real, ready scene provenance. In `upload.items`, include only distinct videos approved for publication; translated variants stay in backlog. Each item needs `file` (rendered video path relative to this repo), `metadata` containing `title`, `description`, `tags` (list), and `defaultLanguage` (for example `es`). Optional fields: `thumbnail` (image path) and `publish_at` (future RFC3339 timestamp with timezone). Each Short is a separate item and receives its own video ID. Generated smoke plans lack real media and are rejected.

After Saad approves, run `python3 -m src.cli approve JOB_ID`. This writes `review/JOB_ID.approved` bound to the upload manifest. Then `python3 -m src.cli publish JOB_ID` makes real network requests. Do not run publish for a rehearsal; `python3 -m src.cli upload JOB_ID` remains a local dry run. Changes to upload metadata require fresh approval. Existing OAuth configuration flags describe the old dry-run adapter; the explicit publish command uses the approval marker.

The uploader refreshes OAuth locally, verifies the configured channel, requests public visibility (or private with `publishAt` for a schedule), and reads back actual visibility. IDs are checkpointed in the job before thumbnails or notifications. Retrying skips videos with IDs and resumes saved upload sessions. An uncertain initiation without a session stops with reconciliation required: inspect the channel before any manual recovery; never clear upload state blindly. Quota and upload-limit errors stop safely. Other transient HTTP errors use bounded backoff. Completed notifications are skipped on retry; a crash immediately after sending may repeat a notification.

Unaudited API projects can have uploads locked to private. `locked_private_unaudited` means public was requested but private was returned; this is an inferred audit restriction, not a confirmed API diagnosis. Scheduled private uploads are recorded as `scheduled_private_audit_unconfirmed` when the schedule is retained; this does not promise future public visibility.

Open the reported Studio edit link, select **Visibility → Public → Publish** if Studio permits it. A true API audit lock may prevent this change; do not assume Studio can override it. Apply using Google's [YouTube API Services audit form](https://support.google.com/youtube/contact/yt_api_form), providing the Cloud project number, purpose, upload workflow and requested evidence. OAuth consent verification and a YouTube API compliance audit are separate. See [Google's audit guidance](https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits).

After upload, the existing Telegram settings (`TELEGRAM_BOT_TOKEN` or `TELEGRAM_TOKEN`, plus `TELEGRAM_CHAT_ID`) are read from the environment, this repo's `.env`, or read-only `~/Projects/market-news/.env`. Credentials are never printed. Missing settings or a failed send produce `review/JOB_ID-published.md` with the Studio link and status. Rotate previously exposed credentials before configuring them.
