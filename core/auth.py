"""Registro, inicio de sesión y control de roles."""
import re

import bcrypt
import streamlit as st
from sqlalchemy import select

from core.database import db
from core.models import User

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def check_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


def register(name: str, email: str, password: str, phone: str = "") -> tuple[bool, str]:
    email = email.strip().lower()
    if len(name.strip()) < 3:
        return False, "Escribe tu nombre completo."
    if not EMAIL_RE.match(email):
        return False, "Correo no válido."
    if len(password) < 8:
        return False, "La contraseña debe tener al menos 8 caracteres."
    with db() as s:
        if s.scalar(select(User).where(User.email == email)):
            return False, "Ese correo ya está registrado."
        s.add(User(name=name.strip(), email=email, phone=phone.strip() or None,
                   password_hash=hash_password(password), role="estudiante"))
    return True, "Cuenta creada. ¡Bienvenido(a) al Aula Virtual IO!"


def login(email: str, password: str) -> tuple[bool, str]:
    with db() as s:
        user = s.scalar(select(User).where(User.email == email.strip().lower()))
        if not user or not check_password(password, user.password_hash):
            return False, "Correo o contraseña incorrectos."
        if not user.active:
            return False, "Tu cuenta está desactivada. Escríbenos para ayudarte."
        st.session_state.user = {"id": user.id, "name": user.name, "email": user.email, "role": user.role}
    return True, f"Hola, {user.name.split()[0]} 👋"


def logout():
    st.session_state.pop("user", None)
    st.session_state.page = "inicio"


def current_user() -> dict | None:
    return st.session_state.get("user")


def is_staff() -> bool:
    u = current_user()
    return bool(u and u["role"] in ("admin", "docente"))


def is_admin() -> bool:
    u = current_user()
    return bool(u and u["role"] == "admin")
