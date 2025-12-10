# -*- coding: utf-8 -*-
"""
Physio AI — RAG API (FastAPI) with Prometheus metrics
- Exposes /metrics
- Tracks request count, latency histogram, and error count
"""
import os, time
from typing import List, Dict, Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
import requests

from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response

QDRANT_URL = os.environ.get("QDRANT_URL", "http://qdrant:6333")
QDRANT_COLLECTION = os.environ.get("QDRANT_COLLECTION", "physioai")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "BAAI/bge-m3")
VLLM_URL = os.environ.get("VLLM_URL", "http://vllm:8000/v1/chat/completions")
MODEL_NAME = os.environ.get("MODEL_NAME", "Qwen/Qwen2.5-7B-Instruct")
MAX_CONTEXT_CHARS = int(os.environ.get("MAX_CONTEXT_CHARS", "6000"))

SYSTEM_PROMPT = (
    "Rolün: Türkçe konuşan, fizyoterapi odaklı bilgilendirici asistansın.\n"
    "Tanı koymazsın, tedavi önermezsin; riskli bulgularda hekime yönlendirirsin.\n"
    "Kaynak paragraflarını kısaca özetleyip sade, anlaşılır bir yanıt ver.\n"
    "Cevabın sonuna kısa bir uyarı ekle: 'Bilgilendiricidir; tanı/tedavi önermez.'"
)

app = FastAPI(title="Physio AI — RAG API (metrics)")

client = QdrantClient(url=QDRANT_URL)
embed = SentenceTransformer(EMBED_MODEL)

class Ask(BaseModel):
    query: str
    top_k: int = 4
    temperature: float = 0.2
    max_tokens: int = 512

# Prometheus metrics
REQS = Counter("rag_requests_total", "Total RAG API /ask requests")
ERRS = Counter("rag_errors_total", "Total RAG API errors")
LAT = Histogram("rag_request_latency_seconds", "RAG API request latency", buckets=[0.1,0.25,0.5,1,2,4,8,16])

def retrieve(query: str, k: int) -> List[Dict[str, Any]]:
    vec = embed.encode(query, normalize_embeddings=True).tolist()
    hits = client.search(collection_name=QDRANT_COLLECTION, query_vector=vec, limit=max(1, k))
    docs = []
    for h in hits:
        payload = h.payload or {}
        docs.append({
            "title": payload.get("title"),
            "url": payload.get("url"),
            "text": payload.get("text"),
            "score": float(h.score)
        })
    return docs

def build_prompt(query: str, contexts: List[Dict[str, Any]]):
    joined = ""
    for i, c in enumerate(contexts):
        if not c.get("text"):
            continue
        block = f"[{i+1}] {c.get('title','Kaynak')}\n{c['text']}\n\n"
        if len(joined) + len(block) > MAX_CONTEXT_CHARS:
            break
        joined += block
    user_prompt = f"Soru: {query}\n\nBağlam:\n{joined}\nYanıtla:"
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt}
    ]

def chat_completion(messages, temperature, max_tokens) -> str:
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "temperature": max(0.0, min(temperature, 1.0)),
        "max_tokens": max_tokens,
        "stream": False
    }
    r = requests.post(VLLM_URL, json=payload, timeout=120)
    r.raise_for_status()
    data = r.json()
    return data["choices"][0]["message"]["content"]

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.post("/ask")
def ask(a: Ask):
    REQS.inc()
    t0 = time.time()
    try:
        ctx = retrieve(a.query, a.top_k)
        msgs = build_prompt(a.query, ctx)
        answer = chat_completion(msgs, a.temperature, a.max_tokens)
        LAT.observe(time.time() - t0)
        return {
            "answer": answer,
            "sources": [{"title": c["title"], "url": c["url"], "score": c["score"]} for c in ctx]
        }
    except Exception as e:
        ERRS.inc()
        LAT.observe(time.time() - t0)
        raise HTTPException(status_code=502, detail=str(e))

@app.get("/healthz")
def healthz():
    try:
        client.get_collection(QDRANT_COLLECTION)
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}
