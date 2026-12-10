"""
Webhook de Mercado Pago (OPCIONAL, para la etapa de hosting).

¿Para qué sirve? Si el alumno paga pero cierra el navegador antes de volver al aula,
Mercado Pago avisa a este servidor y el alumno queda matriculado igual.

Ejecutar:   uvicorn webhook.main:app --host 0.0.0.0 --port 8000
Configurar en Mercado Pago > Tus integraciones > Webhooks:
            https://TU-DOMINIO/webhook/mercadopago   (evento: Pagos)
Requiere:   pip install fastapi uvicorn
Variables:  DATABASE_URL, MP_ACCESS_TOKEN  (las mismas que la app)
"""
import os
from datetime import datetime

import mercadopago
from fastapi import FastAPI, Request
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from core.models import Enrollment, Payment

DATABASE_URL = os.environ["DATABASE_URL"].replace("postgres://", "postgresql://", 1)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
sdk = mercadopago.SDK(os.environ["MP_ACCESS_TOKEN"])
app = FastAPI(title="Aula IO · Webhooks")


@app.post("/webhook/mercadopago")
async def mercadopago_webhook(request: Request):
    body = await request.json() if await request.body() else {}
    payment_id = (body.get("data") or {}).get("id") or request.query_params.get("data.id")
    if not payment_id:
        return {"ok": True}

    info = sdk.payment().get(payment_id).get("response", {})  # siempre verificar con la API
    ref = info.get("external_reference")
    if not ref or info.get("status") != "approved":
        return {"ok": True}

    with Session(engine) as s:
        pay = s.get(Payment, int(ref))
        if pay and pay.status != "aprobado":
            pay.status, pay.paid_at, pay.provider_ref = "aprobado", datetime.utcnow(), str(payment_id)
            exists = s.scalar(select(Enrollment).where(Enrollment.user_id == pay.user_id,
                                                       Enrollment.course_id == pay.course_id))
            if not exists:
                s.add(Enrollment(user_id=pay.user_id, course_id=pay.course_id))
            s.commit()
    return {"ok": True}


@app.get("/health")
def health():
    return {"status": "ok"}
