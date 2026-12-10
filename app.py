"""
Aula Virtual IO · Centro de Liderazgo Creativo
Ejecutar:  streamlit run app.py
"""
import streamlit as st
from PIL import Image

from core.ui import ASSETS

st.set_page_config(
    page_title="Aula Virtual IO · Centro de Liderazgo Creativo",
    page_icon=Image.open(ASSETS / "favicon.png"),
    layout="wide",
    initial_sidebar_state="expanded",
)

from core import auth, payments  # noqa: E402
from core.database import get_engine  # noqa: E402
from core.ui import brand, esc, load_css  # noqa: E402
from views import admin, public, student  # noqa: E402

load_css()
get_engine()  # crea tablas y datos iniciales la primera vez

# ---------------------------------------------------------------- retorno de la pasarela de pago
if "pago" in st.query_params:
    try:
        result = payments.handle_return(dict(st.query_params))
    except Exception as e:
        result = ("error", f"No se pudo verificar el pago: {e}")
    st.query_params.clear()
    if result:
        st.session_state.flash = result
        st.session_state.page = "mis_cursos" if auth.current_user() else "ingresar"

# ---------------------------------------------------------------- páginas
PUBLIC = {
    "inicio": ("🏠", "Inicio", public.home),
    "catalogo": ("📚", "Catálogo", public.catalog),
    "nosotros": ("💜", "Nosotros", public.about),
}
STUDENT = {
    "mis_cursos": ("🎓", "Mis cursos", student.my_courses),
    "en_vivo": ("📅", "Clases en vivo", student.live_sessions),
    "mis_pagos": ("🧾", "Mis pagos", student.my_payments),
    "perfil": ("👤", "Mi perfil", student.profile),
}
STAFF = {
    "panel_docente": ("📊", "Dashboard", admin.dashboard),
    "programas": ("🛠️", "Programas y clases", admin.courses_manager),
    "estudiantes": ("👥", "Estudiantes", admin.students),
    "pagos": ("💳", "Pagos", admin.payments_view),
}
ADMIN = {"usuarios": ("🔐", "Usuarios y roles", admin.users_admin)}
HIDDEN = {
    "detalle": public.course_detail,
    "ingresar": public.login_page,
    "aula": student.classroom,
}

user = auth.current_user()
allowed = {**PUBLIC}
if user:
    allowed |= STUDENT
if auth.is_staff():
    allowed |= STAFF
if auth.is_admin():
    allowed |= ADMIN

page = st.session_state.setdefault("page", "inicio")
if page not in allowed and page not in HIDDEN:
    page = st.session_state.page = "inicio"
if page == "aula" and not user:
    page = st.session_state.page = "ingresar"


def nav(section: dict, title: str | None = None):
    if title:
        st.markdown(f'<div class="side-section">{title}</div>', unsafe_allow_html=True)
    for key, (icon, label, _) in section.items():
        if st.button(f"{icon}  {label}", key=f"nav_{key}", width="stretch",
                     type="primary" if page == key else "secondary"):
            st.session_state.page = key
            st.rerun()


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown(f'<div class="side-logo">{brand(64, "dark", text_size=.95)}</div>', unsafe_allow_html=True)
    if user:
        role_label = {"admin": "Administrador", "docente": "Docente", "estudiante": "Estudiante"}[user["role"]]
        st.markdown(f'<div class="side-user"><div class="avatar">{esc(user["name"][:1].upper())}</div>'
                    f'<div><b>{esc(user["name"])}</b><small>{role_label}</small></div></div>', unsafe_allow_html=True)
    nav(PUBLIC, "Explorar")
    if user:
        nav(STUDENT, "Mi aprendizaje")
    if auth.is_staff():
        nav(STAFF, "Gestión docente")
    if auth.is_admin():
        nav(ADMIN, "Administración")
    st.write("")
    if user:
        if st.button("🚪  Cerrar sesión", width="stretch"):
            auth.logout()
            st.rerun()
    else:
        if st.button("🔑  Ingresar / Registrarme", type="primary", width="stretch"):
            st.session_state.page = "ingresar"
            st.rerun()

# ---------------------------------------------------------------- contenido
flash = st.session_state.pop("flash", None)
if flash:
    kind, msg = flash
    getattr(st, kind)(msg)
    if kind == "success":
        st.balloons()

render = allowed[page][2] if page in allowed else HIDDEN[page]
render()

st.markdown('<div class="footer">© ioCentro Liderazgo Creativo (ioCLC) · Aula Virtual · '
            'Liderazgo · Psicología · Tecnología</div>', unsafe_allow_html=True)
