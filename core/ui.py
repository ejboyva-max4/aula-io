"""Estilos, componentes visuales reutilizables y helpers de UI."""
import base64
import html
from functools import lru_cache
from pathlib import Path

import streamlit as st

from core.config import COURSE_TYPES, currency

ASSETS = Path(__file__).resolve().parent.parent / "assets"
CATEGORY_ICONS = {"Liderazgo": "🧭", "Psicología": "🧠", "Tecnología": "🤖", "Creatividad": "💡",
                  "Comunicación": "🎙️", "Emprendimiento": "🚀"}


@lru_cache
def img_b64(name: str) -> str:
    return base64.b64encode((ASSETS / name).read_bytes()).decode()


def brand(size: int = 56, theme: str = "dark", column: bool = False, text_size: float = 1.0) -> str:
    """Logo IO + nombre, en HTML. theme: 'dark' (texto blanco) o 'light' (texto morado)."""
    cls = f"brand {theme}" + (" col" if column else "")
    return (f'<div class="{cls}"><img src="data:image/png;base64,{img_b64("icon.png")}" '
            f'style="width:{size}px;height:{size}px"/>'
            f'<div class="brand-text" style="font-size:{text_size}rem">Centro<br>Liderazgo<br><b>Creativo</b></div></div>')


def load_css():
    css = (ASSETS / "style.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"]


def esc(text) -> str:
    return html.escape("" if text is None else str(text))


def mes(dt) -> str:
    return MESES[dt.month - 1]


def money(value, free_label: bool = True) -> str:
    v = float(value or 0)
    if v == 0 and free_label:
        return "Gratis"
    symbol = {"PEN": "S/", "USD": "US$", "EUR": "€"}.get(currency(), currency())
    return f"{symbol} {v:,.2f}"


def go(page: str, **state):
    st.session_state.page = page
    for k, v in state.items():
        st.session_state[k] = v
    st.rerun()


def hero(title: str, subtitle: str, kicker: str = "", logo: bool = True):
    logo_html = f'<div class="hero-brand">{brand(72, "dark", text_size=1.05)}</div>' if logo else ""
    st.markdown(f"""
    <section class="hero">
      <div class="hero-grid"></div>
      <div class="hero-orb orb1"></div><div class="hero-orb orb2"></div>
      <div class="hero-content">
        {logo_html}
        {f'<span class="kicker">{kicker}</span>' if kicker else ''}
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>
    </section>""", unsafe_allow_html=True)


def page_header(title: str, subtitle: str = "", icon: str = ""):
    st.markdown(f"""<div class="page-header"><h2>{icon} {esc(title)}</h2>
    {f'<p>{esc(subtitle)}</p>' if subtitle else ''}</div>""", unsafe_allow_html=True)


def stat_card(label: str, value, icon: str = "", note: str = ""):
    st.markdown(f"""<div class="stat-card"><div class="stat-icon">{icon}</div>
      <div><div class="stat-value">{esc(value)}</div><div class="stat-label">{esc(label)}</div>
      {f'<div class="stat-note">{esc(note)}</div>' if note else ''}</div></div>""", unsafe_allow_html=True)


def course_card(c, progress: float | None = None):
    cover = esc(c.cover_url) if c.cover_url else ""
    bg = f"background-image:url('{cover}')" if cover else ""
    teacher = esc(c.teacher.name) if getattr(c, "teacher", None) else "Equipo IO"
    prog = ""
    if progress is not None:
        pct = int(progress * 100)
        prog = f'<div class="progress"><div style="width:{pct}%"></div></div><small class="muted">{pct}% completado</small>'
    price = "" if progress is not None else f'<span class="price">{money(c.price)}</span>'
    st.markdown(f"""
    <div class="course-card">
      <div class="cover" style="{bg}">
        <span class="badge">{CATEGORY_ICONS.get(c.category, '✨')} {esc(c.category)}</span>
        <span class="badge type">{esc(COURSE_TYPES.get(c.kind, c.kind))}</span>
      </div>
      <div class="body">
        <h4>{esc(c.title)}</h4>
        <p>{esc(c.subtitle or '')}</p>
        <div class="meta"><span>👤 {teacher}</span><span>📶 {esc(c.level)}</span></div>
        {prog}
        <div class="foot">{price}<span class="lessons">🎬 {len(c.lessons)} lecciones</span></div>
      </div>
    </div>""", unsafe_allow_html=True)


def empty_state(text: str, icon: str = "🌱"):
    st.markdown(f'<div class="empty"><div>{icon}</div><p>{esc(text)}</p></div>', unsafe_allow_html=True)
