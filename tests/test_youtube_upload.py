import json
import tempfile
import unittest
from pathlib import Path
from src.pipeline import Pipeline, load_config
from src.youtube_upload import Uploader, PublishError, approve, publish, notify


class UploadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pipeline = Pipeline(self.root, load_config(Path('config/pipeline.json')))
        self.job = self.pipeline.create_job('How Roman roads shaped Europe')
        self.job['quality_gates'] = {'verified': True}
        self.job['master']['scenes'] = [{'asset': {'reality': 'real'}, 'narration': {'status': 'ready', 'provider': 'piper'}}]
        (self.root / 'video.mp4').write_bytes(b'video')
        metadata = {'title': 'Roads', 'description': 'Sources', 'tags': ['history'], 'defaultLanguage': 'es'}
        self.job['upload']['items'] = [{'file': 'video.mp4', 'metadata': metadata}, {'kind': 'short', 'file': 'video.mp4', 'metadata': metadata}]
        self.pipeline.save(self.job)
        (self.root / 'config').mkdir()
        (self.root / 'config/credentials.json').write_text(json.dumps({'installed': {'client_id': 'fake', 'client_secret': 'fake'}}))
        (self.root / 'config/youtube-token.json').write_text(json.dumps({'refresh_token': 'fake'}))
        self.calls = []
        self.inserts = 0

    def transport(self, method, url, headers, body=None):
        self.calls.append((method, url, headers, body))
        if url.endswith('/token'):
            return 200, {}, b'{"access_token":"fake-access"}'
        if '/channels?' in url:
            return 200, {}, json.dumps({'items': [{'snippet': {'customUrl': self.pipeline.config['youtube']['channel']['handle']}}]}).encode()
        if 'uploadType=resumable' in url:
            self.inserts += 1
            return 200, {'Location': 'https://www.googleapis.com/session'}, b''
        if url.endswith('/session'):
            if headers.get('Content-Range', '').startswith('bytes */'):
                return 308, {}, b''
            return 200, {}, json.dumps({'id': f'video{self.inserts}'}).encode()
        if '/videos?' in url:
            return 200, {}, b'{"items":[{"status":{"privacyStatus":"private"}}]}'
        self.fail('unexpected fake request')

    def uploader(self):
        return Uploader(self.root, self.transport, lambda seconds: None)

    def test_gate_has_no_http(self):
        with self.assertRaisesRegex(PublishError, 'approval_required'):
            publish(self.pipeline, self.job['id'], self.uploader())
        self.assertEqual([], self.calls)

    def test_shape_refresh_short_locked_private_and_idempotency(self):
        approve(self.pipeline, self.job['id'])
        notes = []
        result = publish(self.pipeline, self.job['id'], self.uploader(), lambda *args: notes.append(args))
        self.assertEqual(2, self.inserts)
        self.assertEqual(2, len(notes))
        self.assertTrue(all(i['state'] == 'locked_private_unaudited' for i in result['videos']))
        insert = next(c for c in self.calls if 'uploadType=resumable' in c[1])
        payload = json.loads(insert[3])
        self.assertEqual('public', payload['status']['privacyStatus'])
        self.assertEqual(self.job['upload']['items'][0]['metadata'], payload['snippet'])
        self.assertIn('grant_type=refresh_token', self.calls[0][3].decode())
        publish(self.pipeline, self.job['id'], self.uploader(), lambda *args: None)
        self.assertEqual(2, self.inserts)

    def test_stale_approval_and_simulated_media(self):
        approve(self.pipeline, self.job['id'])
        self.job['upload']['items'][0]['metadata']['title'] = 'Changed'
        self.pipeline.save(self.job)
        with self.assertRaisesRegex(PublishError, 'approval_stale'):
            publish(self.pipeline, self.job['id'], self.uploader())
        self.job['master']['scenes'][0]['asset']['reality'] = 'simulated'
        self.pipeline.save(self.job)
        with self.assertRaisesRegex(PublishError, 'production_media_required'):
            approve(self.pipeline, self.job['id'])

    def test_schedule_and_thumbnail(self):
        uploader = self.uploader()
        item = self.job['upload']['items'][0]
        item['publish_at'] = '2027-01-01T12:00:00Z'
        uploader.upload(item, lambda: None)
        payload = json.loads(next(c for c in self.calls if 'uploadType=resumable' in c[1])[3])
        self.assertEqual({'privacyStatus': 'private', 'publishAt': item['publish_at']}, payload['status'])

    def test_401_refresh_and_quota(self):
        responses = iter([(401, {}, b''), (200, {}, b'{"access_token":"fake"}'), (403, {}, b'{"error":{"errors":[{"reason":"quotaExceeded"}]}}')])
        uploader = Uploader(self.root, lambda *args: next(responses), lambda _: None)
        uploader.token = 'expired'
        with self.assertRaisesRegex(PublishError, 'quotaExceeded'):
            uploader.request('GET', 'https://www.googleapis.com/test')

    def test_interrupted_final_response_recovers_from_session_probe(self):
        item = self.job['upload']['items'][0]
        item.update(session_url='https://www.googleapis.com/session', state='initiating')
        uploader = self.uploader()
        original = uploader.http
        uploader.http = lambda m, u, h, b=None: (200, {}, b'{"id":"recovered"}') if u.endswith('/session') else original(m, u, h, b)
        uploader.upload(item, lambda: None)
        self.assertEqual('recovered', item['video_id'])
        self.assertEqual(0, self.inserts)

    def test_thumbnail_after_id_saved(self):
        item = self.job['upload']['items'][0]
        item.update(video_id='existing', thumbnail='thumb.jpg')
        (self.root / 'thumb.jpg').write_bytes(b'image')
        uploader = self.uploader()
        original = uploader.http
        uploader.http = lambda m, u, h, b=None: (200, {}, b'{}') if '/thumbnails/set?' in u else original(m, u, h, b)
        uploader.finish(item, lambda: None)
        self.assertTrue(item['thumbnail_uploaded'])
        self.assertEqual('locked_private_unaudited', item['state'])

    def test_retry_backoff_and_upload_limit(self):
        replies = iter([(503, {}, b''), (403, {}, b'{"error":{"errors":[{"reason":"uploadLimitExceeded"}]}}')])
        delays = []
        uploader = Uploader(self.root, lambda *args: next(replies), delays.append)
        uploader.token = 'fake'
        with self.assertRaisesRegex(PublishError, 'uploadLimitExceeded'):
            uploader.request('GET', 'https://www.googleapis.com/test')
        self.assertEqual([1], delays)

    def test_missing_telegram_settings_write_fallback_without_network(self):
        from unittest.mock import patch
        with patch('src.youtube_upload.os.environ', {}), patch('src.youtube_upload.Path.home', return_value=self.root):
            notify(self.root, self.job['id'], {'video_id': 'existing', 'state': 'private'},
                   lambda *args: self.fail('unexpected network'))
        self.assertIn('studio.youtube.com/video/existing/edit',
                      (self.root / 'review' / f"{self.job['id']}-published.md").read_text())
