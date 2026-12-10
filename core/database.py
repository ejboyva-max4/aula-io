"""Conexión a la base de datos.

- Local: SQLite (archivo aula_io.db) sin configurar nada.
- Producción: PostgreSQL (Supabase, Neon, Railway...) poniendo DATABASE_URL en secrets.
"""
from contextlib import contextmanager

import streamlit as st
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from core.config import database_url, get_secret
from core.models import Base, Course, Lesson, LiveSession, User


@st.cache_resource(show_spinner=False)
def get_engine():
    url = database_url()
    kwargs = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs.update(pool_size=5, max_overflow=5, pool_recycle=1800)
    engine = create_engine(url, **kwargs)
    Base.metadata.create_all(engine)  # crea las tablas si no existen
    _seed(engine)
    return engine


def _session_factory():
    return sessionmaker(bind=get_engine(), expire_on_commit=False)


@contextmanager
def db():
    """Uso:  with db() as s:  s.add(obj)  -> hace commit automático."""
    session = _session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def _seed(engine):
    """Crea el administrador inicial y cursos de ejemplo si la base está vacía."""
    from core.auth import hash_password  # import local para evitar ciclos
    from datetime import datetime, timedelta

    Session = sessionmaker(bind=engine)
    with Session() as s:
        if s.scalar(select(User).limit(1)):
            return
        admin = User(
            name=get_secret("ADMIN_NAME", "Administrador IO"),
            email=get_secret("ADMIN_EMAIL", "admin@liderazgocreativo.pe").lower(),
            password_hash=hash_password(get_secret("ADMIN_PASSWORD", "CambiaEsto123!")),
            role="admin",
        )
        teacher = User(name="Docente Demo", email="docente@liderazgocreativo.pe",
                       password_hash=hash_password("Docente123!"), role="docente",
                       bio="Psicóloga organizacional y coach de liderazgo.")
        student = User(name="Estudiante Demo", email="estudiante@liderazgocreativo.pe",
                       password_hash=hash_password("Estudiante123!"), role="estudiante")
        s.add_all([admin, teacher, student])
        s.flush()

        if get_secret("SEED_DEMO", "true").lower() != "true":
            s.commit()
            return

        demo = [
            ("Liderazgo Creativo 360°", "Desarrolla un liderazgo consciente, ágil e innovador", "Liderazgo", "curso", 149,
             "https://images.unsplash.com/photo-1552664730-d307ca884978?w=900"),
            ("Psicología del Alto Rendimiento", "Mentalidad, hábitos y bienestar emocional", "Psicología", "curso", 129,
             "https://images.unsplash.com/photo-1506126613408-eca07ce68773?w=900"),
            ("IA para Líderes", "Herramientas de inteligencia artificial para equipos", "Tecnología", "taller", 99,
             "https://images.unsplash.com/photo-1677442136019-21780ecad995?w=900"),
            ("Mentoría 1 a 1: Tu Plan de Carrera", "Sesiones personalizadas con un mentor IO", "Liderazgo", "mentoria", 250,
             "https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?w=900"),
            ("Inteligencia Emocional en Equipos", "Clase grabada gratuita", "Psicología", "clase", 0,
             "https://images.unsplash.com/photo-1522202176988-66273c2fd55f?w=900"),
            ("Design Thinking y Creatividad", "Resuelve problemas con creatividad aplicada", "Creatividad", "curso", 119,
             "https://images.unsplash.com/photo-1531403009284-440f080d1e12?w=900"),
        ]
        demo_video = "https://www.youtube.com/watch?v=ZXsQAXx_ao0"
        for i, (t, sub, cat, kind, price, cover) in enumerate(demo):
            c = Course(title=t, subtitle=sub, category=cat, kind=kind, price=price, cover_url=cover,
                       level=["Inicial", "Intermedio", "Avanzado"][i % 3], published=True, teacher_id=teacher.id,
                       description=f"{sub}. Programa práctico del Centro de Liderazgo Creativo IO con "
                                   "videos, recursos descargables y sesiones en vivo.")
            s.add(c)
            s.flush()
            for n in range(1, 5):
                s.add(Lesson(course_id=c.id, title=f"Módulo {n}: {['Fundamentos', 'Herramientas', 'Práctica guiada', 'Proyecto final'][n - 1]}",
                             description="Contenido de la lección.", video_url=demo_video,
                             duration_min=12 + n * 3, position=n, is_preview=(n == 1)))
            s.add(LiveSession(course_id=c.id, title="Sesión en vivo de preguntas",
                              starts_at=datetime.utcnow() + timedelta(days=3 + i, hours=2),
                              meeting_url="https://meet.google.com/"))
        s.commit()
