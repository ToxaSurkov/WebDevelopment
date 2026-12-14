"""Проверить статическую сборку, маршруты SPA и API за Caddy."""
import argparse
import json
import re
from urllib.error import HTTPError
from urllib.request import urlopen

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--url', default='http://127.0.0.1:5174')
args = parser.parse_args()

def get(path, expected=200):
    try:
        response = urlopen(args.url.rstrip('/') + path, timeout=15)
    except HTTPError as error:
        response = error
    with response:
        body = response.read()
        assert response.status == expected, (path, response.status, body[:200])
        return body, response.headers

html, headers = get('/')
assert 'text/html' in headers['Content-Type']
assert b'/@vite/client' not in html and b'/src/main.jsx' not in html
assets = re.findall(rb'(?:src|href)="(/assets/[^" ]+)"', html)
assert assets, 'No built assets in index.html'
for raw in assets:
    path = raw.decode()
    content, headers = get(path)
    assert content
    if path.endswith('.js'): assert 'javascript' in headers['Content-Type']
    if path.endswith('.css'): assert 'text/css' in headers['Content-Type']
assert get('/about')[0] == html
get('/assets/missing.js', 404)
get('/api/not-found', 404)
get('/api', 404)
assert b'SwaggerUIBundle' in get('/docs')[0]
assert b'ReDoc' in get('/redoc')[0] or b'redoc' in get('/redoc')[0]
schema = json.loads(get('/openapi.json')[0])
assert '/api/jobs' in schema['paths']
assert json.loads(get('/api/health')[0])['status'] == 'ok'
assert isinstance(json.loads(get('/api/publications')[0]), list)
print('PASS Caddy: built JS/CSS, SPA refresh, static/API 404, Swagger, OpenAPI, health and catalog')
