"""Самостоятельный HTTP-сервис. Не имеет доступа к БД каталога."""
import os
import re
import time
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title='Analysis API')
DELAY = float(os.getenv('ANALYSIS_DELAY_SECONDS', '4'))

class AnalysisRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=10000)

def analyze_text(text):
    words = re.findall(r'\w+', text.lower(), flags=re.UNICODE)
    # Это прозрачный учебный алгоритм, без внешнего AI API и ключей.
    tags = sorted({word for word in words if len(word) >= 6})[:5]
    return {'char_count': len(text), 'word_count': len(words), 'tags': tags}

@app.get('/health')
def health():
    return {'status': 'ok'}

@app.post('/analyze')
def analyze(payload: AnalysisRequest):
    time.sleep(DELAY)  # Искусственная задержка; sync def выполняется в пуле потоков.
    return analyze_text(payload.text)
