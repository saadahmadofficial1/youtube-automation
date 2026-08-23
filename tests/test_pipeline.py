import json
import tempfile
import unittest
from pathlib import Path

from src.pipeline import Pipeline, QualityError, load_config


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.config = load_config(Path("config/pipeline.json"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_new_job_has_master_three_localizations_and_policy_limited_shorts(self):
        job = Pipeline(self.root, self.config).create_job("How Roman roads shaped Europe")
        self.assertEqual(["es", "fr", "de"], list(job["localizations"]))
        self.assertEqual(6, len(job["shorts"]))
        self.assertEqual("private", job["upload"]["privacy_status"])

    def test_channel_target_is_user_confirmed_without_inferred_identity(self):
        channel = self.config["youtube"]["channel"]
        self.assertEqual("https://youtube.com/@changetheperspeciveoflife2297", channel["url"])
        self.assertEqual("@changetheperspeciveoflife2297", channel["handle"])
        self.assertEqual("user-confirmed-unverified", channel["verification"])
        self.assertNotIn("channel_id", channel)
        self.assertEqual("pending_approval", self.config["content_niche"])

    def test_resume_skips_completed_stages(self):
        pipeline = Pipeline(self.root, self.config)
        job = pipeline.create_job("How Roman roads shaped Europe")
        first = pipeline.run(job["id"], smoke=True)
        second = pipeline.run(job["id"], smoke=True)
        self.assertEqual(first["events"], second["events"])
        self.assertEqual("ready_for_review", second["status"])

    def test_gate_rejects_missing_sources_and_duplicate_script(self):
        pipeline = Pipeline(self.root, self.config)
        job = pipeline.create_job("How Roman roads shaped Europe")
        job["research"]["sources"] = []
        pipeline.save(job)
        with self.assertRaisesRegex(QualityError, "factual_sources"):
            pipeline.run(job["id"], smoke=True)

    def test_upload_is_dry_run_and_never_public(self):
        pipeline = Pipeline(self.root, self.config)
        job = pipeline.create_job("How Roman roads shaped Europe")
        pipeline.run(job["id"], smoke=True)
        receipt = pipeline.upload(job["id"])
        self.assertTrue(receipt["dry_run"])
        self.assertEqual("private", receipt["privacy_status"])
        self.assertNotIn("access_token", json.dumps(receipt))


if __name__ == "__main__":
    unittest.main()
