"""Один контракт каталога для SQLite (локально) и PostgreSQL (Compose)."""
import os
from pathlib import Path
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

default_db = 'sqlite:///' + (Path(__file__).parent / 'catalog.db').as_posix()
DATABASE_URL = os.getenv('DATABASE_URL', default_db)
engine = create_engine(DATABASE_URL, pool_pre_ping=True,
                       connect_args={'connect_timeout': 3} if DATABASE_URL.startswith('postgresql') else {})

class Base(DeclarativeBase):
    pass

class Publication(Base):
    __tablename__ = 'publications'
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    year: Mapped[int]
    topic: Mapped[str]

def initialize():
    Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        if not session.scalar(select(func.count()).select_from(Publication)):
            session.add_all([
                Publication(title='Визуализация научных данных', year=2025, topic='Визуализация'),
                Publication(title='Модели машинного обучения', year=2024, topic='Машинное обучение'),
                Publication(title='Веб-интерфейсы для исследований', year=2026, topic='Разработка'),
            ])
