# Daily production

`./scripts/daily.sh` targets today + 4 days in Europe/Paris (`BUILD_AHEAD_DAYS`), so a 3–4 day buffer is always built. `./scripts/daily.sh --date 2026-10-19 --prepare-only` resumes the first production job without approving or uploading.

The unloaded LaunchAgent runs at 08:00 in the Mac's local time, matching the trading agent. Logs are `logs/daily.out` and `logs/daily.err`. Do not load until production checks and final publication approval are complete.

Current blocker: system speech returned an empty audio file. Six CC0 source photographs were downloaded. No master, Short, rendered-frame contact sheet or passing production QA exists. The available contact sheet shows source images only.

Topic selection uses curated JSON briefs in `jobs/daily-topics/`. Only one French brief exists. There is no autonomous research or language review service. Tomorrow's Spanish run will stop until a new Spanish brief exists. An exhausted queue fails closed; scripts never fabricate a topic or reuse a reserved one.

After a successful build, inspect the rendered contact sheet and listen to all four complete videos. Verify facts, rights, crops, subtitle timing and completeness, sound and durations. A reviewer supplies `review/JOB_ID-qa.json` with `media_sha256` from `src.daily.media_digest(items, root)` and `quality_gates` containing precisely these eight boolean values: originality, factual_sources, copyright_license, visual_variety, audio, subtitles, duration, duplicate_content. All must be `true`. Unreviewed gates must stay `false`; producing files is not evidence of passing review. Narration uses system TTS. Captions use estimated timing and need manual timing review; crops begin centred and need subject review.

Once final upload approval is given, `./scripts/daily.sh --date YYYY-MM-DD` checks media hashes, all eight gates, schedules and daily caps, then invokes existing approve/publish functions. It does not bypass missing review. All items must have future scheduled timestamps; no immediate-public fallback exists. Existing uploader checkpoints partial success and uncertain sessions. Never clear those checkpoints to force a retry.

Any failure writes `review/JOB_ID-FAILED.md`. Telegram uses existing process environment only; no credential files are opened. The first attempt had no Telegram settings in its environment, so no notice was sent. Provisioning credentials and enabling automatic publishing remain separate review steps.

Each new topic builds one long video and three captioned 1080×1920 Shorts. Short 1 preserves the brief selection; Shorts 2 and 3 use distinct whole-segment pairs or triples, with their first sentence as the title hook. Each Short must last 20–45 seconds or the build stops for editorial adjustment. Review all three for standalone meaning, hook and payoff; automatic selection does not certify editorial quality. Paris slots are 09:00, 12:30 and 17:00 for Shorts, then 19:00 for the long video. A passed slot moves to the next day using the existing rule. Caps count all reservations: one long and three Shorts per Paris day. QA digest covers all four files; all eight boolean gates still require review. Existing saved jobs are left unchanged.
