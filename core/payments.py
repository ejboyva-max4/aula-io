"""Pasarela de pagos.

Proveedores soportados:
  * Mercado Pago (Checkout Pro)  -> tarjetas, Yape*, PagoEfectivo, etc. Ideal para Perú/LatAm.
  * Stripe Checkout              -> tarjetas internacionales.
  * Demo                         -> pago simulado para pruebas (se activa si no hay llaves).

Flujo: creamos un registro Payment "pendiente" -> mandamos al alumno a la pasarela ->
la pasarela lo devuelve a BASE_URL con parámetros -> verificamos con la API del proveedor ->
marcamos "aprobado" y matriculamos al alumno.
"""
from datetime import datetime

from sqlalchemy import select

from core.config import base_url, currency, get_secret
from core.database import db
from core.models import Course, Enrollment, Payment, User


def available_providers() -> list[str]:
    providers = []
    if get_secret("MP_ACCESS_TOKEN"):
        providers.append("mercadopago")
    if get_secret("STRIPE_SECRET_KEY"):
        providers.append("stripe")
    if not providers or str(get_secret("ALLOW_DEMO_PAYMENTS", "false")).lower() == "true":
        providers.append("demo")
    return providers


PROVIDER_LABELS = {
    "mercadopago": "💳 Mercado Pago (tarjeta, Yape, PagoEfectivo)",
    "stripe": "🌎 Stripe (tarjeta internacional)",
    "demo": "🧪 Pago de prueba (modo demo)",
}


# ---------------------------------------------------------------- matrícula
def enroll(user_id: int, course_id: int) -> None:
    with db() as s:
        exists = s.scalar(select(Enrollment).where(Enrollment.user_id == user_id,
                                                   Enrollment.course_id == course_id))
        if not exists:
            s.add(Enrollment(user_id=user_id, course_id=course_id))


def is_enrolled(user_id: int, course_id: int) -> bool:
    with db() as s:
        return bool(s.scalar(select(Enrollment.id).where(Enrollment.user_id == user_id,
                                                         Enrollment.course_id == course_id)))


def _approve(payment_id: int, provider_ref: str | None = None) -> Payment | None:
    with db() as s:
        p = s.get(Payment, payment_id)
        if not p:
            return None
        if p.status != "aprobado":
            p.status = "aprobado"
            p.paid_at = datetime.utcnow()
            if provider_ref:
                p.provider_ref = provider_ref
        uid, cid = p.user_id, p.course_id
    enroll(uid, cid)
    return p


def _mark(payment_id: int, status: str):
    with db() as s:
        p = s.get(Payment, payment_id)
        if p and p.status == "pendiente":
            p.status = status


# ---------------------------------------------------------------- checkout
def start_checkout(user_id: int, course_id: int, provider: str) -> dict:
    """Devuelve {'url': link_de_pago} o {'approved': True} en modo demo."""
    with db() as s:
        course = s.get(Course, course_id)
        user = s.get(User, user_id)
        pay = Payment(user_id=user_id, course_id=course_id, amount=course.price,
                      currency=currency(), provider=provider)
        s.add(pay)
        s.flush()
        pay_id, title, price, email = pay.id, course.title, float(course.price), user.email

    if provider == "demo":
        _approve(pay_id, f"DEMO-{pay_id}")
        return {"approved": True}
    if provider == "mercadopago":
        return {"url": _mercadopago_link(pay_id, title, price, email)}
    if provider == "stripe":
        return {"url": _stripe_link(pay_id, title, price, email)}
    raise ValueError("Proveedor no soportado")


def _mercadopago_link(pay_id: int, title: str, price: float, email: str) -> str:
    import mercadopago

    sdk = mercadopago.SDK(get_secret("MP_ACCESS_TOKEN"))
    url = base_url()
    pref = {
        "items": [{"title": title, "quantity": 1, "unit_price": round(price, 2), "currency_id": currency()}],
        "payer": {"email": email},
        "external_reference": str(pay_id),
        "back_urls": {
            "success": f"{url}/?pago=mercadopago",
            "pending": f"{url}/?pago=mercadopago",
            "failure": f"{url}/?pago=mercadopago",
        },
        "statement_descriptor": "LIDERAZGO IO",
    }
    if url.startswith("https://"):
        pref["auto_return"] = "approved"  # MP solo acepta auto_return con https
    res = sdk.preference().create(pref)
    data = res.get("response", {})
    if res.get("status") not in (200, 201):
        raise RuntimeError(f"Mercado Pago: {data}")
    # En modo prueba (token TEST-...) se usa sandbox_init_point
    if str(get_secret("MP_ACCESS_TOKEN")).startswith("TEST-"):
        return data.get("sandbox_init_point") or data["init_point"]
    return data["init_point"]


def _stripe_link(pay_id: int, title: str, price: float, email: str) -> str:
    import stripe

    stripe.api_key = get_secret("STRIPE_SECRET_KEY")
    url = base_url()
    session = stripe.checkout.Session.create(
        mode="payment",
        customer_email=email,
        client_reference_id=str(pay_id),
        line_items=[{
            "quantity": 1,
            "price_data": {
                "currency": currency().lower(),
                "unit_amount": int(round(price * 100)),
                "product_data": {"name": title},
            },
        }],
        success_url=f"{url}/?pago=stripe&session_id={{CHECKOUT_SESSION_ID}}",
        cancel_url=f"{url}/?pago=cancelado",
    )
    return session.url


# ---------------------------------------------------------------- retorno
def handle_return(params: dict) -> tuple[str, str] | None:
    """Procesa los parámetros con los que vuelve el alumno desde la pasarela.
    Devuelve (tipo, mensaje) para mostrar, o None si no hay nada que procesar."""
    source = params.get("pago")
    if not source:
        return None

    if source == "cancelado":
        return "warning", "Pago cancelado. Puedes intentarlo de nuevo cuando quieras."

    if source == "mercadopago":
        mp_payment_id = params.get("payment_id") or params.get("collection_id")
        if not mp_payment_id or mp_payment_id == "null":
            return "warning", "No se completó el pago."
        import mercadopago

        sdk = mercadopago.SDK(get_secret("MP_ACCESS_TOKEN"))
        info = sdk.payment().get(mp_payment_id).get("response", {})  # verificación con la API
        ref = info.get("external_reference")
        status = info.get("status")
        if not ref:
            return "error", "No pudimos verificar el pago. Escríbenos con tu comprobante."
        if status == "approved":
            _approve(int(ref), str(mp_payment_id))
            return "success", "¡Pago aprobado! Ya tienes acceso a tu programa. 🎉"
        if status in ("pending", "in_process"):
            return "info", "Tu pago está en proceso. Te daremos acceso apenas se confirme."
        _mark(int(ref), "rechazado")
        return "error", "El pago fue rechazado. Intenta con otro medio de pago."

    if source == "stripe":
        import stripe

        stripe.api_key = get_secret("STRIPE_SECRET_KEY")
        sid = params.get("session_id")
        if not sid:
            return "warning", "No se completó el pago."
        sess = stripe.checkout.Session.retrieve(sid)
        if sess.payment_status == "paid":
            _approve(int(sess.client_reference_id), sess.payment_intent or sid)
            return "success", "¡Pago aprobado! Ya tienes acceso a tu programa. 🎉"
        return "info", "Tu pago aún no se confirma."

    return None
