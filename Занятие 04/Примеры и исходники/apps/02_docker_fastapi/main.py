import os
from socket import gethostname
from fastapi import FastAPI

app = FastAPI(title='Первый собственный Docker-образ')

@app.get('/health')
def health():
    return {'status': 'ok', 'hostname': gethostname(), 'pid': os.getpid()}
