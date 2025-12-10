FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Ana çalışma klasörü
WORKDIR /app

# 1) requirements.txt'i kopyala ve bağımlılıkları kur
COPY requirements.txt /app/requirements.txt

RUN python -m pip install --upgrade pip \
 && pip install -r /app/requirements.txt

# 2) Tüm rag_api kodunu image içine kopyala
COPY . /app/rag_api

# 3) API projesi klasörüne geç
WORKDIR /app/rag_api

EXPOSE 9000

# 4) Uvicorn ile FastAPI'yi başlat
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","9000","--proxy-headers"]
