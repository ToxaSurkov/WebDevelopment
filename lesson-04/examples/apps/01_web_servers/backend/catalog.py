from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, or_, func, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from database import engine, Publication, initialize

class PublicationCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    title: str = Field(min_length=3, max_length=160)
    year: int = Field(ge=1900, le=2100)
    topic: str = Field(min_length=2, max_length=70)

class PublicationOut(PublicationCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int

@asynccontextmanager
async def lifespan(app):
    initialize()
    yield
    engine.dispose()

app = FastAPI(title='Занятие 04 · Каталог публикаций', lifespan=lifespan)

@app.exception_handler(SQLAlchemyError)
async def database_error(request, error):
    return JSONResponse(status_code=503, content={'detail': 'База данных недоступна'})

@app.get('/health')
@app.get('/api/health')
def health():
    with engine.connect() as connection:
        connection.execute(text('SELECT 1'))
    return {'status': 'ok', 'database': engine.dialect.name}

@app.get('/api/publications', response_model=list[PublicationOut])
def list_publications(q: str = Query('', max_length=100)):
    statement = select(Publication).order_by(Publication.id.desc())
    if q:
        pattern = '%' + q.lower() + '%'
        statement = statement.where(or_(func.lower(Publication.title).like(pattern), func.lower(Publication.topic).like(pattern)))
    with Session(engine) as session:
        return [PublicationOut.model_validate(row) for row in session.scalars(statement)]

@app.post('/api/publications', response_model=PublicationOut, status_code=201)
def add_publication(payload: PublicationCreate):
    with Session(engine) as session, session.begin():
        item = Publication(**payload.model_dump())
        session.add(item)
        session.flush()
        return PublicationOut.model_validate(item)

@app.get('/api/publications/{publication_id}', response_model=PublicationOut)
def get_publication(publication_id: int):
    with Session(engine) as session:
        item = session.get(Publication, publication_id)
        if item is None:
            raise HTTPException(404, 'Публикация не найдена')
        return PublicationOut.model_validate(item)

@app.put('/api/publications/{publication_id}', response_model=PublicationOut)
def replace_publication(publication_id: int, payload: PublicationCreate):
    with Session(engine) as session, session.begin():
        item = session.get(Publication, publication_id)
        if item is None:
            raise HTTPException(404, 'Публикация не найдена')
        for name, value in payload.model_dump().items():
            setattr(item, name, value)
        session.flush()
        return PublicationOut.model_validate(item)

@app.delete('/api/publications/{publication_id}', status_code=204)
def delete_publication(publication_id: int):
    with Session(engine) as session, session.begin():
        item = session.get(Publication, publication_id)
        if item is None:
            raise HTTPException(404, 'Публикация не найдена')
        session.delete(item)
    return Response(status_code=204)
