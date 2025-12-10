# query.py
# PhysioAI – Router → Safety → RAG → Protocol → Mock → (optional LLM)

import os
import json
from pathlib import Path
from typing import Dict, Any, List, Optional

import unicodedata
import re
import httpx

from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer


from curation.protocol_manager import load_protocol
from utils.answer_formatter import format_mock_answer
from config import (
    QDRANT_URL,
    COLLECTION_NAME,
    EMBEDDING_MODEL_NAME,
    EMBEDDING_DIM,
)



from rapidfuzz import fuzz

def kw_match(kw: str, text: str) -> bool:
    """
    String contains + fuzzy eşleşme birlikte.
    """
    if not kw:
        return False

    # normal contains → en hızlı kontrol
    if kw in text:
        return True

    # fuzzy matching → yazım hatalarını tolere eder
    if fuzz.partial_ratio(kw, text) >= 80:
        return True

    return False

# --------------------------------------------------------------------
# vLLM & Model config
# --------------------------------------------------------------------
USE_VLLM = os.getenv("USE_VLLM", "0") == "1"
VLLM_URL = os.getenv("VLLM_URL", "http://127.0.0.1:8000/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-3B-Instruct-AWQ")

BASE_DIR = Path(__file__).resolve().parent

_router_cache: Optional[Dict[str, Any]] = None
_embedding_model: Optional[SentenceTransformer] = None
_qdrant_client: Optional[QdrantClient] = None


# --------------------------------------------------------------------
# NORMALIZATION
# --------------------------------------------------------------------
def normalize_text(text: str) -> str:
    """Router eşleşmesini iyileştirmek için normalize eder."""
    if not isinstance(text, str):
        return ""

    text = text.lower()
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")

    text = (
        text.replace("ç", "c")
        .replace("ğ", "g")
        .replace("ı", "i")
        .replace("ö", "o")
        .replace("ş", "s")
        .replace("ü", "u")
    )

    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_router_keywords(router: Dict[str, Any]):
    for intent_name, intent_obj in router.get("intents", {}).items():
        routes = intent_obj.get("routes", [])
        for route in routes:
            if "keywords_any" in route:
                route["keywords_any"] = [normalize_text(k) for k in route["keywords_any"]]
            if "keywords_must_one" in route:
                route["keywords_must_one"] = [normalize_text(k) for k in route["keywords_must_one"]]
            if "exclude_keywords" in route:
                route["exclude_keywords"] = [normalize_text(k) for k in route["exclude_keywords"]]
    return router



# --------------------------------------------------------------------
# LOAD ROUTER
# --------------------------------------------------------------------
def load_router() -> Dict[str, Any]:
    global _router_cache
    if _router_cache is None:
        path = BASE_DIR / "router" / "decision_router.json"
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        # 🚀 Ana düzeltme burada!
        _router_cache = normalize_router_keywords(raw)

    return _router_cache


# --------------------------------------------------------------------
# EMBEDDINGS / QDRANT
# --------------------------------------------------------------------
def get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _embedding_model


def get_qdrant_client():
    global _qdrant_client
    if _qdrant_client is None:
        _qdrant_client = QdrantClient(url=QDRANT_URL)
    return _qdrant_client


def retrieve_evidence(query: str, top_k: int = 4):
    """Qdrant → RAG sonuçları getirir."""
    try:
        emb_model = get_embedding_model()
        client = get_qdrant_client()
    except Exception as e:
        print("Embedding init error:", e)
        return []

    try:
        vector = emb_model.encode(query).tolist()
        res = client.search(
            collection_name=COLLECTION_NAME,
            query_vector=vector,
            limit=top_k,
            with_payload=True,
        )
    except Exception as e:
        print("Qdrant search error:", e)
        return []

    hits = []
    for p in res:
        hits.append(
            {
                "score": p.score,
                "text": p.payload.get("text", ""),
                "source_id": p.payload.get("kaynak_id"),
                "body_region": p.payload.get("vucut_bolgesi"),
                "year": p.payload.get("yayin_yili"),
            }
        )
    return hits


# --------------------------------------------------------------------
# ROUTING LOGIC (Triage → Program → Self → Info → Fallback)
# --------------------------------------------------------------------
def route_intent_and_protocol(text: str) -> Dict[str, Any]:
    router = load_router()
    intents = router.get("intents", {})
    normalized = normalize_text(text)

    # ------------------------------------------------------
    # 0) DERİN KIRMIZI BAYRAK OVERRIDE (idrar + güçsüzlük)
    # ------------------------------------------------------
    if (
        "idrar" in normalized
        and ("tutam" in normalized or "kacir" in normalized or "zorlan" in normalized)
        and (
            "gucsuzluk" in normalized
            or "guc kaybi" in normalized
            or "iki bacak" in normalized
            or "iki kol" in normalized
        )
    ):
        # Bel/bacak kelimeleri varsa LBP, yoksa C-SP myelopati tarafına at
        region = "lumbar" if ("bel" in normalized or "bacak" in normalized) else "cervical"
        route_id = "triage_red_flags_lbp" if region == "lumbar" else "triage_red_flags_csp"

        return {
            "intent": "triage",
            "route_id": route_id,
            "region": region,
            "phase": "any",
            "action": "halt",
        }

    # ------------------------------------------------------
    # 1) SAF "NEDİR / NE DEMEK / TANIMI" SORULARI → INFO
    #    (Önce burada yakalayıp program/triage karışmasını engelliyoruz)
    # ------------------------------------------------------
    if any(tok in normalized for tok in [" nedir", " ne demek", " tanimi", " tanımı"]):
        info_routes = intents.get("info", {}).get("routes", [])
        for route in info_routes:
            any_kws = [normalize_text(k) for k in route.get("keywords_any", [])]
            if any(k in normalized for k in any_kws):
                return {
                    "intent": "info",
                    "route_id": route["id"],
                    "region": route.get("region"),
                    "phase": route.get("phase"),
                    "action": route.get("action", "education_only"),
                }

        # Hiçbir spesifik info route yakalanmazsa generic info
        return {
            "intent": "info",
            "route_id": "info_generic",
            "region": None,
            "phase": None,
            "action": "education_only",
        }

    # ------------------------------------------------------
    # 2) TRIAGE (öncelik hâlâ en yüksek)
    # ------------------------------------------------------
    triage_routes = intents.get("triage", {}).get("routes", [])
    triage_routes = sorted(triage_routes, key=lambda r: r.get("priority", 50), reverse=True)

    for route in triage_routes:
        any_kws = [normalize_text(k) for k in route.get("keywords_any", [])]
        must_kws = [normalize_text(k) for k in route.get("keywords_must_one", [])]
        excl_kws = [normalize_text(k) for k in route.get("exclude_keywords", [])]

        # Triyaj için: önce direkt substring, yetmezse uzun kelimelerde biraz fuzzy
        def triage_match_kw(k: str) -> bool:
            if not k:
                return False
            if k in normalized:
                return True
            if len(k) >= 6 and fuzz.partial_ratio(k, normalized) >= 85:
                return True
            return False

        if any_kws and not any(triage_match_kw(k) for k in any_kws):
            continue
        if must_kws and not any(triage_match_kw(k) for k in must_kws):
            continue
        if excl_kws and any(triage_match_kw(k) for k in excl_kws):
            continue

        return {
            "intent": "triage",
            "route_id": route["id"],
            "region": route.get("region"),
            "phase": route.get("phase"),
            "action": route.get("action", "halt"),
        }

        # ------------------------------------------------------
    # 3) SELF – ergonomi / genel tavsiye
    #    (Dikkat: PROGRAM'dan ÖNCE çalışıyor)
    # ------------------------------------------------------
    self_routes = intents.get("self", {}).get("routes", [])
    for route in self_routes:
        any_kws  = route.get("keywords_any", [])
        must_kws = route.get("keywords_must_one", [])
        excl_kws = route.get("exclude_keywords", [])

        # Ana eşleşme: en az bir keywords_any tutmalı
        if any_kws and not any(kw_match(k, normalized) for k in any_kws):
            continue

        # Zorunlu kelimeler: varsa, bunlardan en az biri geçmeli
        if must_kws and not any(kw_match(k, normalized) for k in must_kws):
            continue

        # Dışlayıcı kelimeler: varsa, hiçbiri geçmemeli
        if excl_kws and any(kw_match(k, normalized) for k in excl_kws):
            continue

        return {
            "intent": "self",
            "route_id": route["id"],
            "region": route.get("region"),
            "phase": route.get("phase"),
        }


    # ------------------------------------------------------
        # ------------------------------------------------------
    # 4) PROGRAM – klinik senaryolar
    # ------------------------------------------------------
    prog_routes = intents.get("program", {}).get("routes", [])
    prog_routes = sorted(prog_routes, key=lambda r: r.get("priority", 50), reverse=True)

    for route in prog_routes:
        any_kws  = route.get("keywords_any", [])
        must_kws = route.get("keywords_must_one", [])
        excl_kws = route.get("exclude_keywords", [])

        # 1) Ana eşleşme: en az bir keywords_any tutmalı
        if any_kws and not any(kw_match(k, normalized) for k in any_kws):
            continue

        # 2) Çekirdek semptom: varsa, en az bir must_one geçmeli
        if must_kws and not any(kw_match(k, normalized) for k in must_kws):
            continue

        # 3) Dışlayıcı kelimeler: varsa, hiçbiri geçmemeli
        if excl_kws and any(kw_match(k, normalized) for k in excl_kws):
            continue

        return {
            "intent": "program",
            "route_id": route["id"],
            "protocol_id": route.get("protocol_id"),
            "region": route.get("region"),
            "phase": route.get("phase"),
        }


    # ------------------------------------------------------
    # 5) INFO – kalan her şey için normal info routes
    # ------------------------------------------------------
    info_routes = intents.get("info", {}).get("routes", [])
    for route in info_routes:
        any_kws = [normalize_text(k) for k in route.get("keywords_any", [])]
        if any(k in normalized for k in any_kws):
            return {
                "intent": "info",
                "route_id": route["id"],
                "region": route.get("region"),
                "phase": route.get("phase"),
                "action": route.get("action", "education_only"),
            }

    # Son çare fallback
    return {
        "intent": "info",
        "route_id": "fallback",
        "region": None,
        "phase": None,
        "action": "education_only",
    }


# --------------------------------------------------------------------
# OPTIONAL LLM CALL
# --------------------------------------------------------------------
async def call_llm(prompt: str) -> str:
    if not USE_VLLM:
        return ""

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Sen Türkçe konuşan bir fizyoterapi asistanısın. "
                    "Görevin, kullanıcının şikayetini ve seçilen protokolü, "
                    "tanı koymadan ve tedavi reçetesi yazmadan açıklamaktır. "
                    "En fazla 1 paragraf + en fazla 3 madde kullan. "
                    "KENDİNİ TEKRAR ETME, aynı cümleyi veya kelime grubunu birden fazla yazma. "
                    "Belirli egzersiz adı vermek yerine sadece genel prensip düzeyinde konuş. "
                    "İlaç, enjeksiyon, ameliyat, tanı koyma veya kesin egzersiz programı önermeyeceksin."
                ),
            },
            {
                "role": "user",
                "content": (
                    prompt
                    + "\n\nLütfen kısa, tekrar etmeyen ve sade bir açıklama yap."
                ),
            },
        ],
        "temperature": 0.1,      # Biraz daha düşür → daha az saçma tekrar
        "max_tokens": 220,      # Kısalttık → uzayıp saçmalamasın
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.post(f"{VLLM_URL}/chat/completions", json=payload)
        r.raise_for_status()
        data = r.json()

    return data["choices"][0]["message"]["content"]



# --------------------------------------------------------------------
# MAIN PIPELINE
# --------------------------------------------------------------------
# --------------------------------------------------------------------
# MAIN PIPELINE
# --------------------------------------------------------------------
async def run_query(user_text: str) -> Dict[str, Any]:
    # 1) Router → intent + route + protocol seçimi
    route_info = route_intent_and_protocol(user_text)
    route_id = route_info.get("route_id") or ""
    intent = route_info.get("intent") or "info"

    # 🔴 Güvenlik: route_id triage ise intent'i ne olursa olsun TRIAGE olarak zorla
    if route_id.startswith("triage_red_flags_"):
        intent = "triage"

    # --- TRIAGE (no protocol, no RAG, no LLM)
    if intent == "triage":
        answer = format_mock_answer(
            intent="triage",
            route_info=route_info,
            user_query=user_text,
            protocol_yaml=None,
            evidence=None,
        )
        return {
            "mode": "triage",
            "route": route_info,
            "answer": answer,
            "program_generated": False,
            "evidence_hits": [],
        }

    # 2) RAG (program / self / info/fallback için ortak)
    evidence = retrieve_evidence(user_text, top_k=4)

    # --- PROGRAM
    if intent == "program":
        protocol_id = route_info.get("protocol_id")
        protocol_yaml = load_protocol(protocol_id)

        mock_answer = format_mock_answer(
            intent="program",
            route_info=route_info,
            user_query=user_text,
            protocol_yaml=protocol_yaml,
            evidence=evidence,
        )

        llm_text = None
        if USE_VLLM:
            snippet = ""
            for ev in evidence[:3]:
                if ev.get("text"):
                    snippet += f"- {ev['text'][:350]}\n"

            proto_title = protocol_yaml.get("title", "")
            prompt = (
                f"Kullanıcı sorusu:\n{user_text}\n\n"
                f"Seçilen protokol: {protocol_id} – {proto_title}\n\n"
                f"Kanıt pasajları:\n{snippet}\n\n"
                "Görev: Tanı koymadan, tedavi vaat etmeden; "
                "bilgilendirici, güvenli ve anlaşılır bir açıklama yap. "
                "Egzersizleri genel prensip düzeyinde anlat, kesin reçete verme."
            )

            llm_text = await call_llm(prompt)

        return {
            "mode": "program",
            "route": route_info,
            "protocol_id": protocol_id,
            "answer": mock_answer,
            "llm_answer": llm_text,
            "program_generated": True,
            "evidence_hits": evidence,
        }

    # --- SELF
    if intent == "self":
        answer = format_mock_answer(
            intent="self",
            route_info=route_info,
            user_query=user_text,
            protocol_yaml=None,
            evidence=evidence,
        )
        return {
            "mode": "self",
            "route": route_info,
            "answer": answer,
            "program_generated": False,
            "evidence_hits": evidence,
        }

    # --- INFO / FALLBACK
    answer = format_mock_answer(
        intent="info",
        route_info=route_info,
        user_query=user_text,
        protocol_yaml=None,
        evidence=evidence,
    )

    return {
        "mode": "info",
        "route": route_info,
        "answer": answer,
        "program_generated": False,
        "evidence_hits": evidence,
    }
