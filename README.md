# European Wisdom automation — phase 1

Policy-first orchestration around OpenMontage and existing Project-Masterpiece styling. Phase 1 is dry-run only; upload receipts are always private and no network upload occurs.

## Simple commands

```bash
python3 -m src.cli new "How Roman roads shaped Europe"
python3 -m src.cli run JOB_ID --smoke
python3 -m src.cli upload JOB_ID
python3 -m unittest discover -s tests -v
```

One manifest under `jobs/` is canonical and checkpointed after every stage. Re-running skips completed stages. Daily default: one original topic, ES/FR/DE long versions, six total Shorts. Quality gates must pass and human review remains required.

## Architecture

- OpenMontage: isolated AGPL-3.0 vendor checkout; production interaction only across manifests/subprocesses. No upstream code copied. Installer refuses unpinned checkout.
- Project-Masterpiece: read-only style source. `config/style.json` adapts palette, Inter typography, motion, centered captions, and 9:16 safe zones.
- Free defaults: Archive.org, Wikimedia, NASA, optional free Pexels key; Piper TTS; Remotion/HyperFrames/FFmpeg. No local diffusion/video models.
- YouTube: phase-1 adapter emits resumable upload plans only. Privacy cannot exceed `private`; scheduling field is retained for later OAuth-backed implementation.
- Target channel: `https://youtube.com/@changetheperspeciveoflife2297` (`@changetheperspeciveoflife2297`), user-confirmed but not web-verified due throttling. No channel ID or statistics recorded.
- Content niche: pending approval; channel handle is not used to infer editorial direction.

## Required before production

1. Connected external SSD if legacy media recovery is wanted.
2. Google OAuth approval and suitable YouTube Data API project.
3. Preferred publishing times and timezone confirmation.
4. Approved content niche/editorial boundaries.
5. Rotation of exposed Telegram bot credential found in existing Project-Masterpiece documentation.

No public upload, credential rotation, account mutation, or external media recovery is performed here.
