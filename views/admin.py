"""Panel de administración para docentes y administradores."""
from datetime import datetime, time, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import select

from core import auth, payments, queries
from core.auth import hash_password
from core.config import CATEGORIES, COURSE_TYPES, LEVELS
from core.database import db
from core.models import Course, Lesson, LiveSession, Payment, User
from core.ui import empty_state, esc, money, page_header, stat_card

YELLOW, GRAY = "#FEC339", "#371272"


def _scope_teacher():
    """El admin ve todo; el docente solo lo suyo."""
    u = auth.current_user()
    return None if u["role"] == "admin" else u["id"]


# ------------------------------------------------------------------ DASHBOARD
def dashboard():
    u = auth.current_user()
    page_header("Panel del docente" if u["role"] == "docente" else "Panel de administración",
                "Resumen de tu academia en tiempo real", "📊")
    tid = _scope_teacher()
    courses = queries.list_courses(published_only=False, teacher_id=tid)
    pays = [p for p in queries.payments(teacher_id=tid) if p.status == "aprobado"]
    enrolls = queries.students_of(teacher_id=tid)
    income = sum(float(p.amount) for p in pays)
    month = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    income_month = sum(float(p.amount) for p in pays if p.paid_at and p.paid_at >= month)

    cols = st.columns(4)
    with cols[0]: stat_card("Ingresos totales", money(income, False), "💰")
    with cols[1]: stat_card("Ingresos del mes", money(income_month, False), "📈")
    with cols[2]: stat_card("Matrículas", len(enrolls), "🎓", f"{len({e.user_id for e in enrolls})} alumnos únicos")
    with cols[3]: stat_card("Programas", len(courses), "📚", f"{sum(c.published for c in courses)} publicados")
    st.write("")

    a, b = st.columns([1.6, 1], gap="large")
    with a:
        st.markdown("##### Ingresos por día (últimos 60 días)")
        if pays:
            df = pd.DataFrame([{"fecha": (p.paid_at or p.created_at).date(), "monto": float(p.amount)} for p in pays])
            df = df[df.fecha >= (datetime.utcnow() - timedelta(days=60)).date()].groupby("fecha").sum().reset_index()
            df["fecha"] = pd.to_datetime(df["fecha"]).dt.strftime("%d/%m")
            fig = px.bar(df, x="fecha", y="monto", color_discrete_sequence=[YELLOW], text_auto=".0f")
            fig.update_traces(marker_line_color=GRAY, marker_line_width=1.5)
            fig.update_xaxes(type="category")
            fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), xaxis_title=None, yaxis_title=None,
                              plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, width="stretch")
        else:
            empty_state("Aún no hay ventas. ¡Comparte tus programas!", "📈")
    with b:
        st.markdown("##### Matrículas por programa")
        if enrolls:
            df = pd.DataFrame([{"programa": e.course.title} for e in enrolls]).value_counts().reset_index()
            df.columns = ["programa", "alumnos"]
            fig = px.bar(df.head(8), x="alumnos", y="programa", orientation="h", color_discrete_sequence=[YELLOW])
            fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), xaxis_title=None, yaxis_title=None,
                              plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            fig.update_yaxes(categoryorder="total ascending")
            st.plotly_chart(fig, width="stretch")
        else:
            empty_state("Sin matrículas todavía.", "🎓")

    st.markdown("##### Próximas sesiones en vivo")
    sessions = queries.upcoming_sessions(teacher_id=tid)[:5]
    if sessions:
        st.dataframe([{"Fecha": s.starts_at.strftime("%d/%m/%Y %H:%M"), "Sesión": s.title,
                       "Programa": s.course.title, "Enlace": s.meeting_url} for s in sessions],
                     width="stretch", hide_index=True,
                     column_config={"Enlace": st.column_config.LinkColumn("Enlace")})
    else:
        st.caption("No hay sesiones programadas.")


# ------------------------------------------------------------------ PROGRAMAS
def courses_manager():
    page_header("Mis programas", "Crea y edita cursos, clases, talleres y mentorías", "🛠️")
    tid = _scope_teacher()
    courses = queries.list_courses(published_only=False, teacher_id=tid)

    options = {0: "➕ Crear nuevo programa"} | {c.id: f"{'🟢' if c.published else '⚪'} {c.title}" for c in courses}
    sel = st.selectbox("Selecciona un programa", list(options), format_func=options.get,
                       index=list(options).index(st.session_state.get("edit_course", 0))
                       if st.session_state.get("edit_course", 0) in options else 0)
    st.session_state.edit_course = sel
    course = next((c for c in courses if c.id == sel), None)

    tabs = st.tabs(["📝 Datos del programa", "🎬 Lecciones", "📅 Sesiones en vivo"] if course else ["📝 Datos del programa"])
    with tabs[0]:
        _course_form(course)
    if course:
        with tabs[1]:
            _lessons(course)
        with tabs[2]:
            _sessions(course)


def _course_form(c):
    teachers = queries.users("docente") + queries.users("admin")
    with st.form(f"course_{c.id if c else 'new'}"):
        a, b = st.columns(2)
        title = a.text_input("Título *", c.title if c else "")
        subtitle = b.text_input("Subtítulo", c.subtitle if c else "")
        description = st.text_area("Descripción", c.description if c else "", height=140)
        x, y, z, w = st.columns(4)
        category = x.selectbox("Área", CATEGORIES, index=CATEGORIES.index(c.category) if c and c.category in CATEGORIES else 0)
        kinds = list(COURSE_TYPES)
        kind = y.selectbox("Tipo", kinds, format_func=COURSE_TYPES.get, index=kinds.index(c.kind) if c else 0)
        level = z.selectbox("Nivel", LEVELS, index=LEVELS.index(c.level) if c and c.level in LEVELS else 0)
        price = w.number_input("Precio (0 = gratis)", min_value=0.0, step=10.0, value=float(c.price) if c else 0.0)
        cover = st.text_input("URL de la imagen de portada", c.cover_url if c else "",
                              help="Sube la imagen a Supabase Storage, Cloudinary o Imgur y pega el enlace.")
        teacher_id = auth.current_user()["id"]
        if auth.is_admin() and teachers:
            ids = [t.id for t in teachers]
            current = c.teacher_id if c and c.teacher_id in ids else teacher_id
            teacher_id = st.selectbox("Docente a cargo", ids, index=ids.index(current) if current in ids else 0,
                                      format_func=lambda i: next(t.name for t in teachers if t.id == i))
        published = st.toggle("Publicado (visible en el catálogo)", c.published if c else False)
        save = st.form_submit_button("💾 Guardar programa", type="primary")

    if save:
        if not title.strip():
            st.error("El título es obligatorio.")
            return
        with db() as s:
            obj = s.get(Course, c.id) if c else Course()
            obj.title, obj.subtitle, obj.description = title.strip(), subtitle.strip(), description.strip()
            obj.category, obj.kind, obj.level, obj.price = category, kind, level, price
            obj.cover_url, obj.published, obj.teacher_id = cover.strip() or None, published, teacher_id
            if not c:
                s.add(obj)
            s.flush()
            st.session_state.edit_course = obj.id
        st.toast("Programa guardado ✅")
        st.rerun()

    if c:
        with st.expander("🗑️ Eliminar programa"):
            st.warning("Se eliminarán sus lecciones, sesiones y matrículas. Los pagos se conservan.")
            if st.checkbox("Sí, quiero eliminarlo", key=f"del_ok_{c.id}") and st.button("Eliminar definitivamente"):
                with db() as s:
                    if s.scalar(select(Payment.id).where(Payment.course_id == c.id).limit(1)):
                        obj = s.get(Course, c.id)
                        obj.published = False
                        st.info("Tiene pagos registrados: se despublicó en lugar de eliminarse.")
                    else:
                        s.delete(s.get(Course, c.id))
                st.session_state.edit_course = 0
                st.rerun()


def _lessons(c):
    for l in c.lessons:
        with st.expander(f"{l.position}. {l.title}  ·  {l.duration_min} min {'· 🔓 preview' if l.is_preview else ''}"):
            _lesson_form(c, l)
    st.markdown("##### ➕ Nueva lección")
    _lesson_form(c, None)


def _lesson_form(c, l):
    with st.form(f"lesson_{c.id}_{l.id if l else 'new'}", clear_on_submit=not l):
        a, b, d = st.columns([3, 1, 1])
        title = a.text_input("Título", l.title if l else "")
        position = b.number_input("Orden", 1, 500, l.position if l else len(c.lessons) + 1)
        duration = d.number_input("Minutos", 1, 600, l.duration_min if l else 15)
        video = st.text_input("URL del video (YouTube, Vimeo, Bunny, .mp4)", l.video_url if l else "")
        resource = st.text_input("URL de material (PDF, Drive, diapositivas)", l.resource_url if l else "")
        desc = st.text_area("Descripción", l.description if l else "")
        preview = st.checkbox("Clase de muestra gratuita", l.is_preview if l else False)
        x, y = st.columns([1, 1])
        save = x.form_submit_button("Guardar lección", type="primary")
        delete = y.form_submit_button("Eliminar") if l else False
    if save and title.strip():
        with db() as s:
            obj = s.get(Lesson, l.id) if l else Lesson(course_id=c.id)
            obj.title, obj.position, obj.duration_min = title.strip(), position, duration
            obj.video_url, obj.resource_url = video.strip() or None, resource.strip() or None
            obj.description, obj.is_preview = desc.strip(), preview
            if not l:
                s.add(obj)
        st.toast("Lección guardada ✅")
        st.rerun()
    if delete:
        with db() as s:
            s.delete(s.get(Lesson, l.id))
        st.rerun()


def _sessions(c):
    st.caption("Programa clases en vivo o mentorías y pega el enlace de Zoom / Google Meet / Teams.")
    for s_ in c.sessions:
        a, b = st.columns([5, 1])
        a.markdown(f"📅 **{s_.starts_at:%d/%m/%Y %H:%M}** — {esc(s_.title)} · [enlace]({s_.meeting_url or '#'})")
        if b.button("Eliminar", key=f"dels_{s_.id}"):
            with db() as s:
                s.delete(s.get(LiveSession, s_.id))
            st.rerun()
    with st.form(f"new_session_{c.id}", clear_on_submit=True):
        title = st.text_input("Título de la sesión", "Clase en vivo")
        a, b, d = st.columns(3)
        day = a.date_input("Fecha", datetime.now().date() + timedelta(days=1))
        hour = b.time_input("Hora", time(19, 0))
        dur = d.number_input("Duración (min)", 15, 480, 60)
        link = st.text_input("Enlace de la reunión")
        rec = st.text_input("Enlace de la grabación (opcional, después de la clase)")
        if st.form_submit_button("Programar sesión", type="primary"):
            with db() as s:
                s.add(LiveSession(course_id=c.id, title=title, starts_at=datetime.combine(day, hour),
                                  duration_min=dur, meeting_url=link or None, recording_url=rec or None))
            st.toast("Sesión programada 📅")
            st.rerun()


# ------------------------------------------------------------------ ESTUDIANTES
def students():
    page_header("Estudiantes", "Alumnos inscritos en tus programas", "🎓")
    tid = _scope_teacher()
    rows = queries.students_of(teacher_id=tid)
    if not rows:
        empty_state("Aún no hay alumnos inscritos.", "🎓")
    else:
        df = pd.DataFrame([{"Alumno": e.user.name, "Correo": e.user.email, "Celular": e.user.phone or "",
                            "Programa": e.course.title, "Inscrito": e.created_at.strftime("%d/%m/%Y")} for e in rows])
        q = st.text_input("🔎 Buscar alumno o programa")
        if q:
            df = df[df.apply(lambda r: q.lower() in " ".join(map(str, r)).lower(), axis=1)]
        st.dataframe(df, width="stretch", hide_index=True)
        st.download_button("⬇️ Descargar Excel/CSV", df.to_csv(index=False).encode("utf-8-sig"),
                           "estudiantes_io.csv", "text/csv")

    st.markdown("##### ➕ Matricular manualmente (pago por transferencia, Yape, beca...)")
    courses = queries.list_courses(published_only=False, teacher_id=tid)
    studs = queries.users("estudiante")
    if courses and studs:
        with st.form("manual_enroll"):
            a, b = st.columns(2)
            uid = a.selectbox("Alumno", [u.id for u in studs],
                              format_func=lambda i: next(f"{u.name} ({u.email})" for u in studs if u.id == i))
            cid = b.selectbox("Programa", [c.id for c in courses],
                              format_func=lambda i: next(c.title for c in courses if c.id == i))
            register_payment = st.checkbox("Registrar también el pago (manual)")
            if st.form_submit_button("Matricular", type="primary"):
                payments.enroll(uid, cid)
                if register_payment:
                    course = next(c for c in courses if c.id == cid)
                    with db() as s:
                        s.add(Payment(user_id=uid, course_id=cid, amount=course.price, provider="manual",
                                      status="aprobado", paid_at=datetime.utcnow(), provider_ref="MANUAL"))
                st.success("Alumno matriculado ✅")


# ------------------------------------------------------------------ PAGOS
def payments_view():
    page_header("Pagos", "Transacciones de la pasarela", "💳")
    rows = queries.payments(teacher_id=_scope_teacher())
    if not rows:
        empty_state("No hay pagos registrados.", "💳")
        return
    status = st.segmented_control("Estado", ["todos", "aprobado", "pendiente", "rechazado"], default="todos")
    rows = [p for p in rows if status in (None, "todos") or p.status == status]
    df = pd.DataFrame([{"ID": p.id, "Fecha": p.created_at.strftime("%d/%m/%Y %H:%M"), "Alumno": p.user.name,
                        "Correo": p.user.email, "Programa": p.course.title, "Monto": float(p.amount),
                        "Moneda": p.currency, "Medio": p.provider, "Estado": p.status,
                        "Referencia": p.provider_ref or ""} for p in rows])
    st.dataframe(df, width="stretch", hide_index=True,
                 column_config={"Monto": st.column_config.NumberColumn(format="%.2f")})
    st.download_button("⬇️ Exportar CSV", df.to_csv(index=False).encode("utf-8-sig"), "pagos_io.csv", "text/csv")

    pending = [p for p in rows if p.status == "pendiente"]
    if pending and auth.is_admin():
        st.markdown("##### Aprobar pago pendiente manualmente")
        pid = st.selectbox("Pago", [p.id for p in pending],
                           format_func=lambda i: next(f"#{p.id} · {p.user.name} · {p.course.title}" for p in pending if p.id == i))
        if st.button("✅ Aprobar y dar acceso", type="primary"):
            payments._approve(pid, "MANUAL")
            st.rerun()


# ------------------------------------------------------------------ USUARIOS (solo admin)
def users_admin():
    page_header("Usuarios y roles", "Gestiona docentes, administradores y estudiantes", "👥")
    all_users = queries.users()
    df = pd.DataFrame([{"ID": u.id, "Nombre": u.name, "Correo": u.email, "Rol": u.role,
                        "Activo": u.active, "Registro": u.created_at.strftime("%d/%m/%Y")} for u in all_users])
    st.dataframe(df, width="stretch", hide_index=True)

    a, b = st.columns(2, gap="large")
    with a, st.form("role"):
        st.markdown("##### Cambiar rol / estado")
        uid = st.selectbox("Usuario", [u.id for u in all_users],
                           format_func=lambda i: next(f"{u.name} ({u.email})" for u in all_users if u.id == i))
        role = st.selectbox("Rol", ["estudiante", "docente", "admin"])
        active = st.toggle("Cuenta activa", True)
        if st.form_submit_button("Actualizar", type="primary"):
            if uid == auth.current_user()["id"] and role != "admin":
                st.error("No puedes quitarte tu propio rol de administrador.")
            else:
                with db() as s:
                    u = s.get(User, uid)
                    u.role, u.active = role, active
                st.success("Usuario actualizado ✅")
                st.rerun()
    with b, st.form("new_teacher", clear_on_submit=True):
        st.markdown("##### Crear docente")
        name = st.text_input("Nombre completo")
        email = st.text_input("Correo")
        pwd = st.text_input("Contraseña temporal", type="password")
        if st.form_submit_button("Crear docente", type="primary"):
            with db() as s:
                if s.scalar(select(User).where(User.email == email.strip().lower())):
                    st.error("Ese correo ya existe.")
                elif len(pwd) < 8 or not name.strip():
                    st.error("Completa nombre y una contraseña de 8+ caracteres.")
                else:
                    s.add(User(name=name.strip(), email=email.strip().lower(),
                               password_hash=hash_password(pwd), role="docente"))
                    st.success("Docente creado ✅")
