"""Проверка живого Compose-проекта. Требует только Python 3.11+."""
import argparse
import json
import subprocess
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--url', default='http://127.0.0.1:8008')
parser.add_argument('--worker-cycle', action='store_true')
args = parser.parse_args()

def request(path, method='GET', body=None, expected=200):
    data = None if body is None else json.dumps(body).encode('utf-8')
    req = Request(args.url + path, data=data, method=method,
                  headers={'Content-Type': 'application/json'})
    try:
        response = urlopen(req, timeout=70)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read()
        assert response.code == expected, (path, response.code, raw.decode('utf-8'))
        return json.loads(raw) if raw else None

def wait(path):
    deadline = time.monotonic() + 90
    states = []
    while time.monotonic() < deadline:
        status = request(path)
        states.append(status['state'])
        if status['state'] == 'FAILURE':
            raise AssertionError(status)
        if status['state'] == 'SUCCESS':
            assert status['result']['word_count'] == 4, status
            print('PASS', path, '->', ' / '.join(dict.fromkeys(states)))
            return status['result']
        time.sleep(0.5)
    raise AssertionError(('Timed out', path, states))

def compose(*arguments):
    subprocess.run(['docker', 'compose', *arguments], check=True)

payload = {'text': 'Analysis of scientific publications'}
request('/health')
request('/api/publications', 'POST', {'title': 'x', 'year': 1800, 'topic': 'x'}, 422)
item = request('/api/publications', 'POST', {'title': 'Smoke test publication', 'year': 2026, 'topic': 'Tests'}, 201)
item_path = '/api/publications/' + str(item['id'])
try:
    assert request(item_path)['title'] == item['title']
    assert any(row['id'] == item['id'] for row in request('/api/publications?q=Smoke'))
    updated = request(item_path, 'PUT', {'title': 'Updated test publication', 'year': 2025, 'topic': 'Tests'})
    assert updated['year'] == 2025
    print('PASS CRUD and validation')
    if args.worker_cycle:
        try:
            compose('stop', 'worker')
            job = request('/api/jobs', 'POST', payload, 202)
            path = '/api/jobs/' + job['task_id']
            time.sleep(2)
            assert request(path)['state'] == 'PENDING'
            request('/api/publications')
            print('PASS stopped worker: job PENDING, catalog available')
        finally:
            compose('start', 'worker')
        wait(path)
    else:
        direct = request('/api/analyze', 'POST', payload)
        assert direct['word_count'] == 4
        for prefix in ['/api/background-jobs', '/api/jobs']:
            job = request(prefix, 'POST', payload, 202)
            result = wait(prefix + '/' + job['task_id'])
            assert result == direct, (prefix, result, direct)
        print('PASS same result for HTTP, BackgroundTasks and Celery')
finally:
    request(item_path, 'DELETE', expected=204)
    request(item_path, expected=404)
print('All checks passed')
