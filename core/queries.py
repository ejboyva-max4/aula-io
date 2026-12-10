"""Consultas reutilizables. Cargan relaciones por adelantado (selectinload) para usarlas fuera de la sesión."""
from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from core.database import db
from core.models import Course, Enrollment, Lesson, LiveSession, Payment, Progress, User

_COURSE_OPTS = (selectinload(Course.lessons), selectinload(Course.teacher),
                selectinload(Course.sessions).selectinload(LiveSession.course))


def list_courses(published_only=True, teacher_id=None, category=None, kind=None, search=None):
    q = select(Course).options(*_COURSE_OPTS).order_by(Course.created_at.desc())
    if published_only:
        q = q.where(Course.published.is_(True))
    if teacher_id:
        q = q.where(Course.teacher_id == teacher_id)
    if category and category != "Todas":
        q = q.where(Course.category == category)
    if kind and kind != "todos":
        q = q.where(Course.kind == kind)
    if search:
        like = f"%{search.strip()}%"
        q = q.where(or_(Course.title.ilike(like), Course.subtitle.ilike(like), Course.description.ilike(like)))
    with db() as s:
        return list(s.scalars(q).unique())


def get_course(course_id: int):
    with db() as s:
        return s.scalar(select(Course).options(*_COURSE_OPTS).where(Course.id == course_id))


def my_courses(user_id: int):
    q = (select(Course).options(*_COURSE_OPTS).join(Enrollment)
         .where(Enrollment.user_id == user_id).order_by(Enrollment.created_at.desc()))
    with db() as s:
        return list(s.scalars(q).unique())


def completed_lessons(user_id: int) -> set[int]:
    with db() as s:
        return set(s.scalars(select(Progress.lesson_id).where(Progress.user_id == user_id)))


def toggle_progress(user_id: int, lesson_id: int, done: bool):
    with db() as s:
        row = s.scalar(select(Progress).where(Progress.user_id == user_id, Progress.lesson_id == lesson_id))
        if done and not row:
            s.add(Progress(user_id=user_id, lesson_id=lesson_id))
        elif not done and row:
            s.delete(row)


def upcoming_sessions(user_id: int | None = None, teacher_id: int | None = None):
    from datetime import datetime, timedelta

    q = (select(LiveSession).options(selectinload(LiveSession.course))
         .where(LiveSession.starts_at >= datetime.utcnow() - timedelta(hours=3))
         .order_by(LiveSession.starts_at))
    if user_id:
        q = q.join(Course).join(Enrollment).where(Enrollment.user_id == user_id)
    if teacher_id:
        q = q.join(Course, LiveSession.course_id == Course.id).where(Course.teacher_id == teacher_id)
    with db() as s:
        return list(s.scalars(q).unique())


def payments(user_id=None, teacher_id=None):
    q = (select(Payment).options(selectinload(Payment.user), selectinload(Payment.course))
         .order_by(Payment.created_at.desc()))
    if user_id:
        q = q.where(Payment.user_id == user_id)
    if teacher_id:
        q = q.join(Course, Payment.course_id == Course.id).where(Course.teacher_id == teacher_id)
    with db() as s:
        return list(s.scalars(q))


def students_of(teacher_id=None):
    """Lista de matrículas (alumno + programa)."""
    q = (select(Enrollment).options(selectinload(Enrollment.user), selectinload(Enrollment.course))
         .order_by(Enrollment.created_at.desc()))
    if teacher_id:
        q = q.join(Course, Enrollment.course_id == Course.id).where(Course.teacher_id == teacher_id)
    with db() as s:
        return list(s.scalars(q))


def users(role=None):
    q = select(User).order_by(User.created_at.desc())
    if role:
        q = q.where(User.role == role)
    with db() as s:
        return list(s.scalars(q))


def counts():
    with db() as s:
        return {
            "students": s.scalar(select(func.count(User.id)).where(User.role == "estudiante")) or 0,
            "courses": s.scalar(select(func.count(Course.id)).where(Course.published.is_(True))) or 0,
            "lessons": s.scalar(select(func.count(Lesson.id))) or 0,
        }
