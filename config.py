# -*- coding: utf-8 -*-

import os

# ---------------- Qdrant ----------------

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")

# Yeni isim (query.py, ingest_pdf_multi.py bunu kullanıyor)
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "physioai_docs")

# Eski isim (bazı eski scriptler COLLECTION kullanıyor olabilir)
COLLECTION = COLLECTION_NAME


# ---------------- Embedding Model ----------------

# Yeni isim (daha net)
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "BAAI/bge-m3")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "1024"))

# Eski isimle uyum (eski kodlar bozulsun istemiyoruz)
EMB_MODEL = EMBEDDING_MODEL_NAME


# ---------------- LLM / vLLM Ayarları ----------------

# vLLM / OpenAI-uyumlu endpoint (senin yerel sunucun)
OPENAI_BASE  = os.getenv("OPENAI_BASE", "http://localhost:8000/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "Qwen/Qwen2.5-3B-Instruct-AWQ")

# ---------------- Parçalama hedefleri (referans) ----------------

CHUNK_TOKENS_TARGET = 350
CHUNK_TOKENS_MIN    = 200
OVERLAP_TOKENS      = 60
