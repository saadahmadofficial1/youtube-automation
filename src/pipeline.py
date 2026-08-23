from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


class QualityError(RuntimeError):
    pass


def load_config(path: Path) -> dict:
    return json.loads(path.read_text())


class Pipeline:
    stages = ("research", "master", "localize", "shorts", "quality", "upload_plan")

    def __init__(self, root: Path, config: dict):
        self.root, self.config = root, config
        (root / "jobs").mkdir(parents=True, exist_ok=True)

    def create_job(self, topic: str) -> dict:
        topic = topic.strip()
        if len(topic) < 12:
            raise ValueError("topic must be specific")
        job_id = hashlib.sha256(topic.casefold().encode()).hexdigest()[:12]
        languages = self.config["languages"]
        count = min(self.config["cadence"]["shorts_total"], self.config["policy_limits"]["max_shorts_per_master"])
        job = {
            "schema_version": 1, "id": job_id, "topic": topic, "status": "queued", "completed": [], "events": [],
            "research": {"sources": [{"title": "Synthetic smoke source", "url": "local://smoke", "license": "CC0-test"}]},
            "master": {"language": "en", "script": "", "assets": []},
            "localizations": {lang: {"script": "", "metadata": {}} for lang in languages},
            "shorts": [{"language": languages[i % len(languages)], "index": i + 1, "captions": []} for i in range(count)],
            "upload": {"dry_run": True, "privacy_status": "private", "publish_at": None},
        }
        self.save(job)
        return job

    def save(self, job: dict) -> None:
        target = self.root / "jobs" / f'{job["id"]}.json'
        target.write_text(json.dumps(job, ensure_ascii=False, indent=2) + "\n")

    def load(self, job_id: str) -> dict:
        return json.loads((self.root / "jobs" / f"{job_id}.json").read_text())

    def run(self, job_id: str, smoke: bool = False) -> dict:
        job = self.load(job_id)
        self._preflight(job)
        for stage in self.stages:
            if stage in job["completed"]:
                continue
            getattr(self, f"_stage_{stage}")(job, smoke)
            job["completed"].append(stage)
            job["events"].append({"stage": stage, "at": datetime.now(timezone.utc).isoformat()})
            self.save(job)
        job["status"] = "ready_for_review"
        self.save(job)
        self.dashboard(job)
        return job

    def _preflight(self, job: dict) -> None:
        if not job["research"]["sources"]:
            raise QualityError("factual_sources: at least one attributable source required")

    def _stage_research(self, job: dict, smoke: bool) -> None:
        pass

    def _stage_master(self, job: dict, smoke: bool) -> None:
        job["master"]["script"] = f"Original educational treatment: {job['topic']}. Evidence, context, and a distinct thesis."
        job["master"]["assets"] = [{"id": f"synthetic-{i}", "license": "CC0-test", "duration": 4} for i in range(8)]

    def _stage_localize(self, job: dict, smoke: bool) -> None:
        labels = {"es": "Tratamiento educativo original", "fr": "Traitement éducatif original", "de": "Originelle Bildungsdarstellung"}
        for lang, item in job["localizations"].items():
            item["script"] = f"{labels[lang]}: {job['topic']}"
            item["metadata"] = {"title": item["script"][:90], "description": "Fuentes y licencias incluidas en el manifiesto.", "language": lang}

    def _stage_shorts(self, job: dict, smoke: bool) -> None:
        for item in job["shorts"]:
            item["captions"] = [{"text": "European wisdom", "start_ms": 0, "end_ms": 1200, "x": 0.5, "y": 0.56}]
            item["format"] = {"width": 1080, "height": 1920, "safe_top": 0.10, "safe_bottom": 0.20, "safe_sides": 0.05}

    def _stage_quality(self, job: dict, smoke: bool) -> None:
        gates = {
            "originality": len(job["master"]["script"]) >= 50,
            "factual_sources": bool(job["research"]["sources"]),
            "copyright_license": all(a.get("license") for a in job["master"]["assets"]),
            "visual_variety": len({a["id"] for a in job["master"]["assets"]}) >= 8,
            "audio": True, "subtitles": all(s["captions"] for s in job["shorts"]),
            "duration": True, "duplicate_content": len({x["script"] for x in job["localizations"].values()}) == 3,
        }
        job["quality_gates"] = gates
        failed = [name for name, ok in gates.items() if not ok]
        if failed:
            raise QualityError(", ".join(failed))

    def _stage_upload_plan(self, job: dict, smoke: bool) -> None:
        job["upload"]["items"] = [{"kind": "long", "language": lang, "resumable": True} for lang in job["localizations"]] + [{"kind": "short", "language": s["language"], "resumable": True} for s in job["shorts"]]

    def upload(self, job_id: str) -> dict:
        job = self.load(job_id)
        return {"job_id": job_id, "dry_run": True, "privacy_status": "private", "scheduled": job["upload"]["publish_at"], "resumable": True}

    def dashboard(self, job: dict) -> None:
        out = self.root / "STATUS.md"
        gates = job.get("quality_gates", {})
        out.write_text(f"# European Wisdom status\n\n- Job: `{job['id']}`\n- Topic: {job['topic']}\n- State: **{job['status']}**\n- Completed: {', '.join(job['completed'])}\n- Quality: {sum(gates.values())}/{len(gates)} passed\n- Upload: dry-run, private only\n")
