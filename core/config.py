"""Configuración central: lee primero de st.secrets y luego de variables de entorno."""
import os

import streamlit as st

BRAND = {
    "name": "ioCentro Liderazgo Creativo (ioCLC)",
    "short": "Aula Virtual IO",
    "yellow": "#FEC339",
    "purple": "#1D0D4B",
    "violet": "#371272",
}

CATEGORIES = ["Liderazgo", "Psicología", "Tecnología", "Creatividad", "Comunicación", "Emprendimiento"]
COURSE_TYPES = {"curso": "Curso", "mentoria": "Mentoría", "taller": "Taller en vivo", "clase": "Clase grabada"}
LEVELS = ["Inicial", "Intermedio", "Avanzado"]


def get_secret(key: str, default=None):
    """Busca la clave en .streamlit/secrets.toml y si no existe en el entorno."""
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:  # no hay secrets.toml
        pass
    return os.getenv(key, default)


def database_url() -> str:
    url = get_secret("DATABASE_URL", "sqlite:///aula_io.db")
    # Supabase / Heroku a veces entregan postgres:// y SQLAlchemy necesita postgresql://
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


def base_url() -> str:
    """URL pública de la app (para volver desde la pasarela de pago)."""
    return get_secret("BASE_URL", "http://localhost:8501").rstrip("/")


def currency() -> str:
    return get_secret("CURRENCY", "PEN")


# ------------------------------------------------------------------ FUNDADORA
# Escribe su nombre en secrets.toml:  FOUNDER_NAME = "Nombre Apellido"
def founder_name() -> str:
    return get_secret("FOUNDER_NAME", "")


FOUNDER = {
    "role": "Fundadora y Directora de ioCentro Liderazgo Creativo (ioCLC) · People & Culture Advisor",
    "headline": "Especialista en People & Culture y Gestión del Talento",
    "intro": (
        "Profesional de People & Culture y Gestión del Talento con experiencia liderando iniciativas de "
        "cultura organizacional, desarrollo de liderazgo, aprendizaje, gestión del desempeño y efectividad "
        "organizacional."
    ),
    "bio": [
        "A lo largo de su carrera ha trabajado de la mano con líderes y equipos multidisciplinarios para "
        "convertir la estrategia del negocio en estrategias de personas, prácticas de liderazgo, iniciativas "
        "culturales y sistemas de talento que fortalecen el desempeño organizacional y el crecimiento sostenible.",
        "Su experiencia abarca entornos industriales, multinacionales, multisede y altamente operativos, "
        "incluyendo organizaciones de más de 25 000 colaboradores con operaciones en varios países. Ha diseñado "
        "e implementado sistemas de gestión del desempeño, estrategias de talento y sucesión, programas de "
        "desarrollo de liderazgo, iniciativas de aprendizaje (L&D) y hojas de ruta de transformación cultural.",
        "Lideró la transformación cultural de una Empresa B y carbono neutral, junto a la alta dirección y los "
        "Centros de Expertise de Recursos Humanos, integrando sostenibilidad, cultura y liderazgo en la "
        "experiencia del colaborador. Con metodologías ágiles como Design Thinking, transformó hallazgos "
        "culturales en acciones concretas, como rituales culturales y prácticas de compromiso (engagement).",
        "Como fundadora de ioCentro Liderazgo Creativo y, posteriormente, como People & Culture Advisor, ha "
        "complementado su experiencia corporativa con consultoría organizacional, desarrollo de liderazgo y "
        "soluciones de aprendizaje para organizaciones de diversos sectores.",
        "Le apasionan los proyectos donde el talento, el liderazgo y la cultura organizacional son palancas "
        "estratégicas de transformación, efectividad organizacional y crecimiento sostenible.",
    ],
    "metrics": [
        ("+3 000", "líderes y organizaciones impactados"),
        ("97 %", "de satisfacción de clientes"),
        ("+25 000", "colaboradores en organizaciones donde lideró iniciativas"),
        ("Multipaís", "experiencia en operaciones internacionales"),
    ],
    "expertise": [
        ("🌱", "Cultura organizacional", "Hojas de ruta de transformación cultural, rituales y engagement."),
        ("🧭", "Desarrollo de liderazgo", "Programas para formar líderes que inspiran y movilizan equipos."),
        ("📈", "Gestión del desempeño", "Diseño e implementación de sistemas de desempeño."),
        ("🎯", "Talento y sucesión", "Estrategias para atraer, desarrollar y retener talento clave."),
        ("📚", "Aprendizaje (L&D)", "Soluciones de aprendizaje alineadas a la estrategia del negocio."),
        ("💡", "Design Thinking", "Metodologías ágiles para convertir hallazgos en acciones."),
    ],
    "education": [
        ("Maestría en Gestión de Recursos Humanos", "Con mención First Class Honours"),
        ("Programa de Educación Ejecutiva en Comunicación Interna", "Universidad del Pacífico"),
        ("Diplomado en Gestión del Potencial Humano", "Universidad ESAN · Primer puesto de su promoción"),
    ],
}
