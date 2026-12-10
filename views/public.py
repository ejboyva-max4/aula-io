"""Páginas públicas: inicio, catálogo, detalle de programa, ingreso/registro."""
import streamlit as st

from core import auth, payments, queries
from core.config import CATEGORIES, COURSE_TYPES
from core.ui import (CATEGORY_ICONS, course_card, empty_state, esc, go, hero, money, page_header)


def _grid(courses, cols=3, key="g"):
    if not courses:
        empty_state("Aún no hay programas aquí. ¡Muy pronto!")
        return
    for i in range(0, len(courses), cols):
        row = st.columns(cols, gap="medium")
        for col, c in zip(row, courses[i:i + cols]):
            with col:
                course_card(c)
                if st.button("Ver programa →", key=f"{key}_{c.id}", width="stretch"):
                    go("detalle", course_id=c.id)


# ------------------------------------------------------------------ INICIO
def home():
    hero(
        "Aprende a <span>liderar</span> con creatividad, mente y tecnología",
        "Cursos, clases en vivo y mentorías de liderazgo, psicología e innovación. "
        "Aprende a tu ritmo, desde cualquier lugar.",
        kicker="AULA VIRTUAL · CENTRO DE LIDERAZGO CREATIVO IO",
    )
    c1, c2, _ = st.columns([1, 1, 3])
    with c1:
        if st.button("🚀 Explorar programas", type="primary", width="stretch"):
            go("catalogo")
    with c2:
        if not auth.current_user() and st.button("Crear mi cuenta", width="stretch"):
            go("ingresar", auth_tab="registro")

    n = queries.counts()
    st.write("")
    cols = st.columns(4)
    stats = [("🎓", f"{n['students']}+", "Estudiantes"), ("📚", n["courses"], "Programas activos"),
             ("🎬", n["lessons"], "Clases en video"), ("🤝", "1 a 1", "Mentorías personalizadas")]
    for col, (ico, val, lab) in zip(cols, stats):
        with col:
            st.markdown(f'<div class="stat-card"><div class="stat-icon">{ico}</div><div>'
                        f'<div class="stat-value">{val}</div><div class="stat-label">{lab}</div></div></div>',
                        unsafe_allow_html=True)

    st.write("")
    page_header("Explora por área", "Liderazgo humano potenciado por la psicología y la tecnología")
    cats = st.columns(len(CATEGORIES))
    for col, cat in zip(cats, CATEGORIES):
        with col:
            st.markdown(f'<div class="cat-chip"><span>{CATEGORY_ICONS[cat]}</span>{cat}</div>', unsafe_allow_html=True)
            if st.button("Ver", key=f"cat_{cat}", width="stretch"):
                go("catalogo", filter_cat=cat)

    st.write("")
    page_header("Programas destacados", "Lo más elegido por nuestra comunidad")
    _grid(queries.list_courses()[:6], key="home")

    st.write("")
    page_header("¿Por qué el Aula Virtual IO?")
    feats = [("🧠", "Psicología aplicada", "Herramientas basadas en evidencia para gestionar emociones, equipos y cambio."),
             ("🤖", "Tecnología e IA", "Aprende a usar IA y herramientas digitales para liderar equipos modernos."),
             ("🎥", "Clases en vivo y grabadas", "Mira las clases cuando quieras y únete a sesiones en vivo con docentes."),
             ("🏅", "Mentorías 1 a 1", "Acompañamiento personalizado para acelerar tu crecimiento profesional.")]
    cols = st.columns(4, gap="medium")
    for col, (ico, t, d) in zip(cols, feats):
        with col:
            st.markdown(f'<div class="feature"><div class="ico">{ico}</div><h4>{t}</h4><p>{d}</p></div>',
                        unsafe_allow_html=True)

    st.write("")
    founder_block(full=False)
    if st.button("Conocer su trayectoria →", key="to_about"):
        go("nosotros")

    st.write("")
    st.markdown('<div class="cta"><h3>Tu siguiente nivel de liderazgo empieza hoy</h3>'
                '<p>Matricúlate en minutos y accede de inmediato a tus clases.</p></div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ CATÁLOGO
def catalog():
    page_header("Catálogo de programas", "Cursos, talleres, clases y mentorías", "📚")
    f1, f2, f3 = st.columns([2, 1, 1])
    search = f1.text_input("Buscar", placeholder="🔎  Ej. liderazgo, emociones, IA...", label_visibility="collapsed")
    cat_opts = ["Todas"] + CATEGORIES
    default_cat = st.session_state.pop("filter_cat", "Todas")
    cat = f2.selectbox("Área", cat_opts, index=cat_opts.index(default_cat), label_visibility="collapsed")
    kind_opts = ["todos"] + list(COURSE_TYPES)
    default_kind = st.session_state.pop("filter_kind", "todos")
    kind = f3.selectbox("Tipo", kind_opts, index=kind_opts.index(default_kind), label_visibility="collapsed",
                        format_func=lambda k: "Todos los tipos" if k == "todos" else COURSE_TYPES[k])
    st.write("")
    _grid(queries.list_courses(category=cat, kind=kind, search=search), key="cat")


# ------------------------------------------------------------------ DETALLE
def course_detail():
    cid = st.session_state.get("course_id")
    c = queries.get_course(cid) if cid else None
    if not c:
        go("catalogo")
        return
    user = auth.current_user()
    enrolled = bool(user and payments.is_enrolled(user["id"], c.id))

    if st.button("← Volver al catálogo"):
        go("catalogo")

    left, right = st.columns([2, 1], gap="large")
    with left:
        cover = f"background-image:url('{esc(c.cover_url)}');" if c.cover_url else ""
        st.markdown(f"""<div class="hero" style="padding:44px 40px;{cover}background-size:cover;background-position:center;">
            <div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(18,18,21,.95),rgba(18,18,21,.55));"></div>
            <div class="hero-content"><span class="kicker">{CATEGORY_ICONS.get(c.category, '✨')} {esc(c.category)} ·
            {esc(COURSE_TYPES.get(c.kind, c.kind))}</span><h1 style="font-size:2.3rem">{esc(c.title)}</h1>
            <p>{esc(c.subtitle or '')}</p></div></div>""", unsafe_allow_html=True)
        st.markdown("#### Sobre este programa")
        st.write(c.description or "")
        st.markdown("#### Contenido")
        for l in c.lessons:
            lock = "🔓 Vista previa" if l.is_preview else ("▶️" if enrolled else "🔒")
            st.markdown(f'<div class="lesson-row"><span><b>{l.position}.</b> {esc(l.title)}</span>'
                        f'<span class="muted">{l.duration_min} min · {lock}</span></div>', unsafe_allow_html=True)
        preview = next((l for l in c.lessons if l.is_preview and l.video_url), None)
        if preview and not enrolled:
            with st.expander("🎬 Ver clase de muestra gratis"):
                st.video(preview.video_url)
        if c.sessions:
            st.markdown("#### Sesiones en vivo")
            for s in c.sessions:
                st.markdown(f"- 📅 **{s.starts_at:%d/%m/%Y %H:%M}** — {esc(s.title)} ({s.duration_min} min)")

    with right:
        teacher = c.teacher.name if c.teacher else "Equipo IO"
        total = sum(l.duration_min for l in c.lessons)
        st.markdown(f"""<div class="panel"><div class="price" style="font-size:2rem">{money(c.price)}</div>
            <p class="muted" style="margin:.6rem 0 1rem">Acceso inmediato tras el pago</p>
            <div class="meta" style="flex-direction:column;gap:.45rem">
            <span>👤 Docente: <b>{esc(teacher)}</b></span><span>📶 Nivel: {esc(c.level)}</span>
            <span>🎬 {len(c.lessons)} lecciones · {total} min</span><span>📜 Certificado de participación</span>
            <span>♾️ Acceso de por vida</span></div></div>""", unsafe_allow_html=True)
        st.write("")
        if enrolled:
            st.success("Ya estás inscrito(a) ✅")
            if st.button("Ir a mis clases →", type="primary", width="stretch"):
                go("aula", course_id=c.id)
        elif not user:
            st.info("Inicia sesión o crea tu cuenta para inscribirte.")
            if st.button("Ingresar / Registrarme", type="primary", width="stretch"):
                st.session_state.after_login = ("detalle", c.id)
                go("ingresar")
        else:
            _checkout_box(user, c)


def _checkout_box(user, c):
    if float(c.price or 0) == 0:
        if st.button("Inscribirme gratis", type="primary", width="stretch"):
            payments.enroll(user["id"], c.id)
            st.toast("¡Inscripción completada!", icon="🎉")
            go("aula", course_id=c.id)
        return

    providers = payments.available_providers()
    provider = st.radio("Medio de pago", providers, format_func=lambda p: payments.PROVIDER_LABELS[p])
    if provider == "demo":
        st.caption("⚠️ Modo demo: no se cobra dinero. Configura Mercado Pago o Stripe en los *secrets* para cobrar.")
    if st.button(f"Pagar {money(c.price)}", type="primary", width="stretch"):
        try:
            res = payments.start_checkout(user["id"], c.id, provider)
        except Exception as e:  # muestra el error de la pasarela
            st.error(f"No se pudo iniciar el pago: {e}")
            return
        if res.get("approved"):
            st.balloons()
            go("aula", course_id=c.id)
        else:
            st.session_state[f"checkout_url_{c.id}"] = res["url"]
    if st.session_state.get(f"checkout_url_{c.id}"):
        st.link_button("🔐 Continuar al pago seguro", st.session_state[f"checkout_url_{c.id}"], type="primary",
                       width="stretch")
        st.caption("Al terminar volverás automáticamente al aula. Si se cierra tu sesión, vuelve a ingresar: "
                   "tu curso ya estará activo.")


# ------------------------------------------------------------------ INGRESO
def login_page():
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        from core.ui import brand
        st.markdown(f'<div style="display:flex;justify-content:center;margin:1rem 0 1.4rem">'
                    f'{brand(96, "light", column=True, text_size=1.15)}</div>', unsafe_allow_html=True)
        tab_names = ["Ingresar", "Crear cuenta"]
        if st.session_state.pop("auth_tab", "") == "registro":
            tab_names.reverse()
        tabs = dict(zip(tab_names, st.tabs(tab_names)))

        with tabs["Ingresar"]:
            with st.form("login"):
                email = st.text_input("Correo electrónico")
                pwd = st.text_input("Contraseña", type="password")
                ok = st.form_submit_button("Ingresar al aula", type="primary", width="stretch")
            if ok:
                success, msg = auth.login(email, pwd)
                if success:
                    st.toast(msg)
                    _after_login()
                else:
                    st.error(msg)

        with tabs["Crear cuenta"]:
            with st.form("register"):
                name = st.text_input("Nombre completo")
                email = st.text_input("Correo electrónico ")
                phone = st.text_input("Celular (opcional)")
                pwd = st.text_input("Contraseña (mín. 8 caracteres)", type="password")
                pwd2 = st.text_input("Repite la contraseña", type="password")
                terms = st.checkbox("Acepto los términos y la política de privacidad")
                ok = st.form_submit_button("Crear mi cuenta", type="primary", width="stretch")
            if ok:
                if pwd != pwd2:
                    st.error("Las contraseñas no coinciden.")
                elif not terms:
                    st.error("Debes aceptar los términos.")
                else:
                    success, msg = auth.register(name, email, pwd, phone)
                    if success:
                        auth.login(email, pwd)
                        st.toast(msg, icon="🎉")
                        _after_login()
                    else:
                        st.error(msg)


def _after_login():
    target = st.session_state.pop("after_login", None)
    if target:
        go(target[0], course_id=target[1])
    go("panel_docente" if auth.is_staff() else "mis_cursos")


# ------------------------------------------------------------------ FUNDADORA / NOSOTROS
def founder_block(full: bool = False):
    from core.config import FOUNDER, founder_name
    from core.ui import img_b64

    name = founder_name()
    title = esc(name) if name else "Conoce a nuestra fundadora"
    paragraphs = FOUNDER["bio"] if full else FOUNDER["bio"][:1]
    metrics = "".join(f'<div class="metric"><b>{esc(v)}</b><span>{esc(l)}</span></div>' for v, l in FOUNDER["metrics"])
    body = "".join(f"<p>{esc(p)}</p>" for p in paragraphs)
    st.markdown(f"""
    <section class="founder">
      <div class="founder-photo"><img src="data:image/jpeg;base64,{img_b64('fundadora.jpg')}" alt="Fundadora ioCLC"/>
        <span class="tag">Fundadora ioCLC</span></div>
      <div>
        <span class="kicker">{esc(FOUNDER['headline'])}</span>
        <h2>{title}</h2>
        <div class="role">{esc(FOUNDER['role'])}</div>
        <p>{esc(FOUNDER['intro'])}</p>
        {body}
        <div class="metrics">{metrics}</div>
      </div>
    </section>""", unsafe_allow_html=True)


def about():
    from core.config import FOUNDER

    page_header("Nosotros", "ioCentro Liderazgo Creativo (ioCLC): liderazgo, cultura y talento para transformar", "💜")
    founder_block(full=True)
    st.write("")

    st.markdown('<div class="quote">“El talento, el liderazgo y la cultura organizacional son palancas estratégicas '
                'de transformación y crecimiento sostenible.”</div>', unsafe_allow_html=True)

    page_header("Áreas de especialidad")
    items = FOUNDER["expertise"]
    for i in range(0, len(items), 3):
        cols = st.columns(3, gap="medium")
        for col, (ico, t, d) in zip(cols, items[i:i + 3]):
            with col:
                st.markdown(f'<div class="feature"><div class="ico">{ico}</div><h4>{esc(t)}</h4><p>{esc(d)}</p></div>',
                            unsafe_allow_html=True)
        st.write("")

    page_header("Formación académica")
    icons = ["🎓", "🏛️", "🏆"]
    for ico, (t, s) in zip(icons, FOUNDER["education"]):
        st.markdown(f'<div class="edu"><div class="ico">{ico}</div><div><b>{esc(t)}</b><small>{esc(s)}</small></div></div>',
                    unsafe_allow_html=True)

    st.write("")
    st.markdown('<div class="cta"><h3>Lleva tu liderazgo al siguiente nivel</h3>'
                '<p>Programas, mentorías y consultoría organizacional diseñados por ioCLC.</p></div>',
                unsafe_allow_html=True)
    st.write("")
    a, b, _ = st.columns([1, 1, 2])
    if a.button("📚 Ver programas", type="primary", width="stretch"):
        go("catalogo")
    if b.button("🤝 Mentorías 1 a 1", width="stretch"):
        go("catalogo", filter_kind="mentoria")
