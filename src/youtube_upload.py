"""Explicit, approval-gated publishing; no network calls at import time."""
import json
import mimetypes
import os
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from .youtube_oauth import store_token, channel_matches

API = 'https://www.googleapis.com/youtube/v3/'


class PublishError(RuntimeError):
    pass


def http(method, url, headers, body=None):
    request = Request(url, data=body, headers=headers, method=method)
    try:
        with urlopen(request, timeout=60) as response:
            return response.status, dict(response.headers), response.read()
    except HTTPError as error:
        return error.code, dict(error.headers), error.read()
    except (OSError, URLError):
        raise PublishError('network_failure') from None


def decode(body):
    return json.loads(body or b'{}')


class Uploader:
    def __init__(self, root, transport=http, sleep=time.sleep):
        self.root, self.http, self.sleep = Path(root), transport, sleep
        self.token = None

    def refresh(self):
        token_path = self.root / 'config/youtube-token.json'
        token = json.loads(token_path.read_text())
        client = json.loads((self.root / 'config/credentials.json').read_text())['installed']
        values = dict(client_id=client['client_id'], client_secret=client['client_secret'],
                      refresh_token=token['refresh_token'], grant_type='refresh_token')
        code, _, body = self.http('POST', 'https://oauth2.googleapis.com/token',
                                 {'Content-Type': 'application/x-www-form-urlencoded'}, urlencode(values).encode())
        if code != 200:
            raise PublishError('token_refresh_failed')
        token.update(decode(body))
        store_token(token_path, token)
        self.token = token['access_token']

    def request(self, method, url, headers=None, body=None):
        if not self.token:
            self.refresh()
        for attempt in range(5):
            try:
                code, response_headers, data = self.http(method, url, dict(headers or {}, Authorization=f'Bearer {self.token}'), body)
            except PublishError:
                raise
            if code == 401 and attempt == 0:
                self.refresh()
                continue
            if code in (429, 500, 502, 503, 504):
                self.sleep(2 ** attempt)
                continue
            if code >= 400:
                reasons = [e.get('reason') for e in decode(data).get('error', {}).get('errors', [])]
                reason = next((r for r in reasons if r in ('quotaExceeded', 'uploadLimitExceeded')), 'youtube_request_failed')
                raise PublishError(reason)
            return code, response_headers, data
        raise PublishError('retry_exhausted')

    def upload(self, item, save):
        path = self.root / item['file']
        size = path.stat().st_size
        metadata = item['metadata']
        scheduled = item.get('publish_at')
        status = {'privacyStatus': 'private' if scheduled else 'public'}
        if scheduled:
            status['publishAt'] = scheduled
        if not item.get('session_url'):
            item['state'] = 'initiating'
            save()
            _, headers, _ = self.request('POST', 'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',
                {'Content-Type': 'application/json', 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(size)},
                json.dumps({'snippet': {k: metadata[k] for k in ('title', 'description', 'tags', 'defaultLanguage')}, 'status': status}).encode())
            session = next((v for k, v in headers.items() if k.lower() == 'location'), '')
            parsed = urlparse(session)
            if parsed.scheme != 'https' or parsed.hostname != 'www.googleapis.com':
                raise PublishError('invalid_upload_session')
            item['session_url'] = session
            save()
        session = item['session_url']
        # Probe before sending bytes: an interrupted final response may already contain a video ID.
        code, headers, body = self.request('PUT', session, {'Content-Length': '0', 'Content-Range': f'bytes */{size}'}, b'')
        failures = 0
        with path.open('rb') as stream:
            while code == 308:
                received = next((v for k, v in headers.items() if k.lower() == 'range'), None)
                offset = int(received.split('-')[-1]) + 1 if received else 0
                stream.seek(offset)
                chunk = stream.read(8 * 1024 * 1024)
                if not chunk:
                    raise PublishError('upload_offset_invalid')
                try:
                    code, headers, body = self.request('PUT', session, {'Content-Type': 'video/mp4', 'Content-Range': f'bytes {offset}-{offset + len(chunk) - 1}/{size}'}, chunk)
                except PublishError as error:
                    if str(error) not in ('network_failure', 'retry_exhausted'):
                        raise
                    failures += 1
                    if failures > 4:
                        raise PublishError('upload_requires_reconciliation')
                    self.sleep(2 ** failures)
                    code, headers, body = self.request('PUT', session, {'Content-Length': '0', 'Content-Range': f'bytes */{size}'}, b'')
        video_id = decode(body).get('id')
        if not video_id:
            raise PublishError('upload_requires_reconciliation')
        item.update(video_id=video_id, state='uploaded_status_pending')
        item.pop('session_url', None)
        save()

    def finish(self, item, save):
        video_id = item['video_id']
        _, _, body = self.request('GET', API + 'videos?' + urlencode({'part': 'status', 'id': video_id}))
        videos = decode(body).get('items', [])
        if len(videos) != 1:
            raise PublishError('status_unavailable')
        actual = videos[0]['status']
        item['actual_status'] = actual
        item['state'] = ('locked_private_unaudited' if actual.get('privacyStatus') == 'private' and
                         (not item.get('publish_at') or not same_time(actual.get('publishAt'), item['publish_at'])) else
                         'scheduled_private_audit_unconfirmed' if item.get('publish_at') else actual.get('privacyStatus', 'unknown'))
        save()
        if item.get('thumbnail') and not item.get('thumbnail_uploaded'):
            path = self.root / item['thumbnail']
            self.request('POST', 'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?' + urlencode({'videoId': video_id}),
                         {'Content-Type': mimetypes.guess_type(path)[0] or 'image/jpeg'}, path.read_bytes())
            item['thumbnail_uploaded'] = True
            save()


def validate(job, root):
    items = job.get('upload', {}).get('items', [])
    if not items:
        raise PublishError('no_upload_items')
    if not job.get('quality_gates') or not all(job['quality_gates'].values()):
        raise PublishError('quality_review_required')
    scenes = job.get('master', {}).get('scenes', [])
    if not scenes or any(s['asset'].get('reality') != 'real' or s['narration'].get('status') != 'ready' or s['narration'].get('provider') == 'synthetic-smoke' for s in scenes):
        raise PublishError('production_media_required')
    if any(a.get('license') == 'CC0-test' or a.get('relevance') == 'synthetic-smoke-only' for a in job.get('master', {}).get('assets', [])):
        raise PublishError('production_media_required')
    for item in items:
        if item.get('publish_at') and not item.get('video_id') and not item.get('session_url'):
            from datetime import datetime, timezone
            when = datetime.fromisoformat(item['publish_at'].replace('Z', '+00:00'))
            if when.tzinfo is None or when <= datetime.now(timezone.utc):
                raise PublishError('future_schedule_required')
        if not item.get('file') or not (root / item['file']).is_file():
            raise PublishError('rendered_file_required')
        meta = item.get('metadata', {})
        if not all(k in meta for k in ('title', 'description', 'tags', 'defaultLanguage')):
            raise PublishError('upload_metadata_required')
        if item.get('thumbnail') and not (root / item['thumbnail']).is_file():
            raise PublishError('thumbnail_missing')
    return items


PROGRESS_KEYS = ('video_id', 'state', 'session_url', 'actual_status', 'thumbnail_uploaded', 'notified')


def approval_digest(items):
    """Hash what Saad approved (files + metadata), ignoring upload progress fields."""
    import hashlib
    original = [{k: v for k, v in i.items() if k not in PROGRESS_KEYS} for i in items]
    return hashlib.sha256(json.dumps(original, sort_keys=True).encode()).hexdigest()


def same_time(a, b):
    from datetime import datetime
    parse = lambda v: datetime.fromisoformat(v.replace('Z', '+00:00'))
    return bool(a and b) and parse(a) == parse(b)


def approve(pipeline, job_id):
    job = pipeline.load(job_id)
    validate(job, pipeline.root)
    digest = approval_digest(job['upload']['items'])
    review = pipeline.root / 'review'
    review.mkdir(exist_ok=True)
    (review / f'{job_id}.approved').write_text(digest + '\n')
    return {'job_id': job_id, 'approved': True}


def notify(root, job_id, item, transport=http):
    text = f"https://studio.youtube.com/video/{item['video_id']}/edit — {item['state']}"
    settings = dict(os.environ)
    for path in (root / '.env', Path.home() / 'Projects/market-news/.env'):
        if path.is_file():
            for line in path.read_text().splitlines():
                key, sep, value = line.partition('=')
                if sep and not key.strip().startswith('#'):
                    settings.setdefault(key.strip(), value.strip().strip('\"\''))
    token = settings.get('TELEGRAM_BOT_TOKEN') or settings.get('TELEGRAM_TOKEN')
    chat = settings.get('TELEGRAM_CHAT_ID')
    if token and chat:
        try:
            code, _, body = transport('POST', f'https://api.telegram.org/bot{token}/sendMessage',
                {'Content-Type': 'application/json'}, json.dumps({'chat_id': chat, 'text': text}).encode())
            if code == 200 and decode(body).get('ok'):
                return
        except (PublishError, ValueError):
            pass
    review = root / 'review'
    review.mkdir(exist_ok=True)
    with (review / f'{job_id}-published.md').open('a') as stream:
        stream.write(text + '\n')


def publish(pipeline, job_id, uploader=None, notifier=notify):
    import fcntl
    root = pipeline.root
    with (root / 'jobs' / f'{job_id}.publish.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        job = pipeline.load(job_id)
        marker = root / 'review' / f'{job_id}.approved'
        if not marker.is_file():
            raise PublishError('approval_required')
        items = validate(job, root)
        if marker.read_text().strip() != approval_digest(items):
            raise PublishError('approval_stale')
        uploader = uploader or Uploader(root)
        save = lambda: pipeline.save(job)
        if any(not i.get('video_id') for i in items):
            _, _, body = uploader.request('GET', API + 'channels?part=snippet&mine=true')
            channels = decode(body).get('items', [])
            if len(channels) != 1 or not channel_matches(pipeline.config['youtube']['channel']['handle'], channels[0]):
                raise PublishError('channel_mismatch')
        for item in items:
            if not item.get('video_id'):
                if item.get('state') == 'initiating' and not item.get('session_url'):
                    raise PublishError('upload_requires_reconciliation')
                uploader.upload(item, save)
            if not item.get('notified'):
                uploader.finish(item, save)
                notifier(root, job_id, item)
                item['notified'] = True
                save()
        job['status'] = 'uploaded'
        save()
        pipeline.dashboard(job)
        return {'job_id': job_id, 'videos': [{'video_id': i['video_id'], 'state': i['state']} for i in items]}
