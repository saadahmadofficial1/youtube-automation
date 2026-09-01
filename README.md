# European Wisdom automation — phase 1

Policy-first orchestration around OpenMontage and existing Project-Masterpiece styling. Phase 1 is dry-run only; upload receipts are always private and no network upload occurs.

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
- YouTube: phase-1 adapter emits resumable upload plans only. Privacy cannot exceed `private`; scheduling field is retained for later OAuth-backed implementation.
- Target channel: `https://youtube.com/@changetheperspeciveoflife2297` (`@changetheperspeciveoflife2297`), user-confirmed but not web-verified due throttling. No channel ID or statistics recorded.
- Editorial niche: approved motivational, accurate history of Spain, France, and Germany. Each piece teaches a specific subject and ends with a modern-life takeaway; see `docs/EDITORIAL_POLICY.md`.
- Provisional schedule: long video 19:00 and Short 12:30 `Europe/Paris`; analytics overrides timing after OAuth access. Language rotation: Mon/Thu/Sun FR, Tue/Fri ES, Wed/Sat DE, with Sunday allowed to use best-performing theme.
- Multi-language audio: preferred with translated metadata if YouTube Studio confirms eligibility; otherwise language rotation. No eligibility is assumed.
- Shorts: semantic self-contained extraction with traceable master timestamps, sentence-safe cuts, shot-specific smart crop, subject-aware one-line captions, and sampled-frame review artifact.
- Recovery: durable scene manifest records timing, asset origin/reality/rights, narration readiness, claim sources, revision history, and Short parent-scene lineage. Scene repair preserves good scenes and invalidates downstream stages.
- Review boundary: separate editorial and publication approvals. Simulated/stale narration, unresolved claims/rights, or uncertain upload state fail closed; future account-backed uncertain uploads require channel reconciliation before retry.
- Analytics design: future local SQLite, separate long/Short baselines, simulated data excluded, and learnings require human approval. Disabled until OAuth and real channel data exist.
- OAuth: existing Desktop client stored locally at gitignored `config/credentials.json` with mode `0600`. Consent not started. Future least-privilege request is `youtube.upload` + `youtube.readonly`; see `docs/YOUTUBE_OAUTH.md`.

## Required before production

1. Connected external SSD if legacy media recovery is wanted.
2. Google OAuth approval and suitable YouTube Data API project.
3. Audience timing data after OAuth, to replace provisional schedule.
4. Manual YouTube Studio confirmation of multi-language audio eligibility.
5. Rotation of exposed Telegram bot credential found in existing Project-Masterpiece documentation.

No public upload, credential rotation, account mutation, or external media recovery is performed here.
