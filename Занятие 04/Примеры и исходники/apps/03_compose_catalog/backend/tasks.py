"""API публикует сообщение; эту же функцию выполняет отдельный Celery worker."""
import os
import httpx
from celery import Celery

ANALYSIS_URL = os.getenv('ANALYSIS_URL', 'http://127.0.0.1:8010')
app = Celery('tasks', broker=os.getenv('CELERY_BROKER_URL', 'redis://127.0.0.1:6379/0'),
             backend=os.getenv('CELERY_RESULT_BACKEND', 'redis://127.0.0.1:6379/1'))
app.conf.update(task_track_started=True, result_expires=3600,
                task_serializer='json', result_serializer='json', accept_content=['json'],
                broker_connection_timeout=3, broker_connection_retry_on_startup=True,
                task_publish_retry=False, broker_transport_options={'socket_connect_timeout': 3, 'socket_timeout': 3},
                redis_socket_connect_timeout=3, redis_socket_timeout=3,
                result_backend_always_retry=False)

def call_analysis(text):
    response = httpx.post(ANALYSIS_URL + '/analyze', json={'text': text}, timeout=60)
    response.raise_for_status()
    return response.json()

@app.task(name='tasks.analyze')
def analyze(text):
    return call_analysis(text)
