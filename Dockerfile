# Imagen para desplegar en cualquier hosting (Render, Railway, Fly.io, VPS, etc.)
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8501
# Los secretos se pasan como variables de entorno (DATABASE_URL, BASE_URL, MP_ACCESS_TOKEN, ...)
CMD ["sh", "-c", "streamlit run app.py --server.port=${PORT:-8501} --server.address=0.0.0.0"]
