"""Panel del estudiante: mis cursos, aula (reproductor), sesiones en vivo, pagos y perfil."""
from datetime import datetime

import streamlit as st

from core import auth, queries
from core.auth import check_password, hash_password
from core.database import db
from core.models import User
from core.ui import course_card, empty_state, esc, go, mes, money, page_header, stat_card


def my_courses():
    user = auth.current_user()
    page_header(f"Hola, {user['name'].split()[0]} 👋", "Continúa donde lo dejaste")
    courses = queries.my_courses(user["id"])
    done = queries.completed_lessons(user["id"])
    sessions = queries.upcoming_sessions(user_id=user["id"])

    total_lessons = sum(len(c.lessons) for c in courses)
    completed = sum(1 for c in courses for l in c.lessons if l.id in done)
    finished = sum(1 for c in courses if c.lessons and all(l.id in done for l in c.lessons))
    cols = st.columns(4)
    with cols[0]: stat_card("Programas inscritos", len(courses), "📚")
    with cols[1]: stat_card("Clases completadas", f"{completed}/{total_lessons}", "✅")
    with cols[2]: stat_card("Programas terminados", finished, "🏆")
    with cols[3]: stat_card("Sesiones próximas", len(sessions), "📅")
    st.write("")

    if not courses:
        empty_state("Todavía no tienes programas. Explora el catálogo y empieza hoy.", "🚀")
        if st.button("Explorar catálogo", type="primary"):
            go("catalogo")
        return

    for i in range(0, len(courses), 3):
        row = st.columns(3, gap="medium")
        for col, c in zip(row, courses[i:i + 3]):
            with col:
                prog = (sum(1 for l in c.lessons if l.id in done) / len(c.lessons)) if c.lessons else 0
                course_card(c, progress=prog)
                label = "▶️ Continuar" if prog else "▶️ Empezar"
                if st.button(label, key=f"go_{c.id}", type="primary", width="stretch"):
                    go("aula", course_id=c.id)


def classroom():
    """Reproductor de clases."""
    user = auth.current_user()
    from core.payments import is_enrolled

    c = queries.get_course(st.session_state.get("course_id") or 0)
    if not c or not (is_enrolled(user["id"], c.id) or auth.is_staff()):
        st.warning("No tienes acceso a este programa.")
        if st.button("Ir a mis cursos"):
            go("mis_cursos")
        return

    if st.button("← Mis cursos"):
        go("mis_cursos")
    page_header(c.title, c.subtitle or "", "🎓")
    if not c.lessons:
        empty_state("El docente aún está preparando las clases.", "🛠️")
        return

    done = queries.completed_lessons(user["id"])
    pct = sum(1 for l in c.lessons if l.id in done) / len(c.lessons)
    st.progress(pct, text=f"Tu avance: {int(pct * 100)}%")

    key = f"lesson_{c.id}"
    if key not in st.session_state:
        st.session_state[key] = next((l.id for l in c.lessons if l.id not in done), c.lessons[0].id)
    current = next((l for l in c.lessons if l.id == st.session_state[key]), c.lessons[0])

    player, side = st.columns([2.2, 1], gap="large")
    with player:
        if current.video_url:
            st.video(current.video_url)
        else:
            empty_state("Esta lección no tiene video.", "📄")
        st.markdown(f"### {current.position}. {esc(current.title)}")
        st.write(current.description or "")
        a, b, n = st.columns(3)
        if current.resource_url:
            a.link_button("📎 Material de clase", current.resource_url, width="stretch")
        is_done = current.id in done
        if b.button("↩️ Marcar pendiente" if is_done else "✅ Marcar completada",
                    width="stretch", type="secondary" if is_done else "primary"):
            queries.toggle_progress(user["id"], current.id, not is_done)
            st.rerun()
        idx = c.lessons.index(current)
        if idx + 1 < len(c.lessons) and n.button("Siguiente →", width="stretch"):
            if not is_done:
                queries.toggle_progress(user["id"], current.id, True)
            st.session_state[key] = c.lessons[idx + 1].id
            st.rerun()
        if pct == 1:
            st.success("🏆 ¡Felicitaciones! Completaste el programa. Tu certificado será emitido por el equipo IO.")

    with side:
        st.markdown("#### Contenido")
        for l in c.lessons:
            icon = "✅" if l.id in done else ("▶️" if l.id == current.id else "⚪")
            if st.button(f"{icon} {l.position}. {l.title}", key=f"l_{l.id}", width="stretch",
                         type="primary" if l.id == current.id else "secondary"):
                st.session_state[key] = l.id
                st.rerun()
        if c.sessions:
            st.markdown("#### En vivo")
            for s in c.sessions:
                _session_card(s)


def _session_card(s):
    st.markdown(f"""<div class="session-card"><div class="date-box"><b>{s.starts_at:%d}</b>{mes(s.starts_at)}</div>
        <div><b>{esc(s.title)}</b><br><small class="muted">{s.starts_at:%H:%M} · {s.duration_min} min ·
        {esc(s.course.title) if s.course else ''}</small></div></div>""", unsafe_allow_html=True)
    if s.recording_url:
        st.link_button("🎞️ Ver grabación", s.recording_url, width="stretch")
    elif s.meeting_url:
        st.link_button("🔴 Unirme a la sesión", s.meeting_url, width="stretch")


def live_sessions():
    user = auth.current_user()
    page_header("Clases en vivo y mentorías", "Tus próximas sesiones con docentes y mentores", "📅")
    sessions = queries.upcoming_sessions(user_id=user["id"])
    if not sessions:
        empty_state("No tienes sesiones programadas.", "📅")
        return
    cols = st.columns(2, gap="medium")
    for i, s in enumerate(sessions):
        with cols[i % 2]:
            _session_card(s)


def my_payments():
    user = auth.current_user()
    page_header("Mis pagos", "Historial de compras y comprobantes", "🧾")
    rows = queries.payments(user_id=user["id"])
    if not rows:
        empty_state("Aún no tienes pagos registrados.", "🧾")
        return
    st.dataframe(
        [{"Fecha": p.created_at.strftime("%d/%m/%Y %H:%M"), "Programa": p.course.title, "Monto": money(p.amount),
          "Medio": p.provider, "Estado": p.status.capitalize(), "Referencia": p.provider_ref or "-"} for p in rows],
        width="stretch", hide_index=True)


def profile():
    user = auth.current_user()
    page_header("Mi perfil", "Actualiza tus datos y tu contraseña", "👤")
    with db() as s:
        u = s.get(User, user["id"])
        name, phone, bio = u.name, u.phone or "", u.bio or ""
    a, b = st.columns(2, gap="large")
    with a, st.form("perfil"):
        st.markdown("##### Datos personales")
        name = st.text_input("Nombre", name)
        st.text_input("Correo", user["email"], disabled=True)
        phone = st.text_input("Celular", phone)
        bio = st.text_area("Sobre mí", bio)
        if st.form_submit_button("Guardar cambios", type="primary"):
            with db() as s:
                u = s.get(User, user["id"])
                u.name, u.phone, u.bio = name.strip(), phone.strip(), bio.strip()
            st.session_state.user["name"] = name.strip()
            st.success("Datos actualizados ✅")
    with b, st.form("pwd"):
        st.markdown("##### Cambiar contraseña")
        old = st.text_input("Contraseña actual", type="password")
        new = st.text_input("Nueva contraseña", type="password")
        if st.form_submit_button("Actualizar contraseña"):
            with db() as s:
                u = s.get(User, user["id"])
                if not check_password(old, u.password_hash):
                    st.error("La contraseña actual no es correcta.")
                elif len(new) < 8:
                    st.error("Mínimo 8 caracteres.")
                else:
                    u.password_hash = hash_password(new)
                    st.success("Contraseña actualizada 🔐")
