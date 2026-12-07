from uuid import UUID, uuid4
from fastapi import BackgroundTasks, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from kombu.exceptions import KombuError
from redis.exceptions import RedisError
import httpx
from catalog import app
from tasks import app as celery_app, analyze, call_analysis

class JobRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=10000)

# Намеренно в памяти процесса API: при его перезапуске эти статусы пропадут.
local_jobs = {}

@app.post('/api/analyze')
def analyze_http(payload: JobRequest):
    try:
        return call_analysis(payload.text)
    except httpx.HTTPError:
        raise HTTPException(502, 'Analysis API недоступен или вернул ошибку')

def run_local(task_id, text):
    local_jobs[task_id] = {'state': 'STARTED', 'result': None}
    try:
        local_jobs[task_id] = {'state': 'SUCCESS', 'result': call_analysis(text)}
    except httpx.HTTPError:
        local_jobs[task_id] = {'state': 'FAILURE', 'result': None, 'error': 'Ошибка Analysis API'}

@app.post('/api/background-jobs', status_code=202)
def create_local(payload: JobRequest, tasks: BackgroundTasks, response: Response):
    task_id = str(uuid4())
    local_jobs[task_id] = {'state': 'PENDING', 'result': None}
    tasks.add_task(run_local, task_id, payload.text)
    response.headers['Location'] = '/api/background-jobs/' + task_id
    return {'task_id': task_id}

@app.get('/api/background-jobs/{task_id}')
def local_status(task_id: UUID):
    if str(task_id) not in local_jobs:
        raise HTTPException(404, 'Задача не найдена в этом процессе API')
    return {'task_id': str(task_id), **local_jobs[str(task_id)]}

@app.post('/api/jobs', status_code=202)
def create_job(payload: JobRequest, response: Response):
    try:
        task = analyze.delay(payload.text)
    except (KombuError, RedisError, OSError):
        raise HTTPException(503, 'Не удалось передать задание в Redis')
    response.headers['Location'] = '/api/jobs/' + task.id
    return {'task_id': task.id}

@app.get('/api/jobs/{task_id}')
def job_status(task_id: UUID):
    try:
        task = celery_app.AsyncResult(str(task_id))
        state = task.state
        result = task.result if state == 'SUCCESS' else None
        return {'task_id': str(task_id), 'state': state, 'result': result,
                'error': 'Ошибка выполнения; смотрите логи worker' if state == 'FAILURE' else None}
    except (RedisError, KombuError, OSError):
        raise HTTPException(503, 'Хранилище статусов Redis недоступно')
