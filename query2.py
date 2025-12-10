# query.py
# PhysioAI — Router → Safety → RAG → Protokol → Mock Cevap → (ileride LLM)

from curation.protocol_manager import load_protocol

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
import os
import httpx

from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

from config import QDRANT_URL, COLLECTION_NAME, EMBEDDING_MODEL_NAME, EMBEDDING_DIM
from postproc.postprocess import postprocess_output  # Şimdilik kullanılmıyor, ileride lazım olacak
from utils.answer_formatter import format_mock_answer  # 👈 mock şablonlar buradan

# LLM config
USE_VLLM = os.getenv("USE_VLLM", "0") == "1"
VLLM_URL = os.getenv("VLLM_URL", "http://vllm:8000/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-3B-Instruct-AWQ")

# ---- Globaller / cache'ler -------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

_router_cache: Optional[Dict[str, Any]] = None
_red_flag_rules_cache: Optional[Dict[str, Any]] = None
_embedding_model: Optional[SentenceTransformer] = None
_qdrant_client: Optional[QdrantClient] = None


# ---- Metin normalizasyonu --------------------------------------------------

def normalize_text(text: str) -> str:
    """
    Metni router icin normalize eder:
    - kucuk harfe cevirir
    - Turkce karakterleri ASCII'ye yaklastirir
      (ş->s, ğ->g, ı->i, ö->o, ü->u, ç->c)
    - fazla bosluklari temizler
    """
    if not isinstance(text, str):
        return ""

    text = text.lower()

    # Unicode normalizasyonu
    import unicodedata
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")

    # Türkçe özel karakter → ASCII
    text = (
        text
        .replace("ç", "c")
        .replace("ğ", "g")
        .replace("ı", "i")
        .replace("ö", "o")
        .replace("ş", "s")
        .replace("ü", "u")
    )

    # Fazla boşlukları tek boşluğa indir
    import re
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# ---- Router JSON yükleyici -------------------------------------------------

def load_router() -> Dict[str, Any]:
    global _router_cache
    if _router_cache is None:
        router_path = BASE_DIR / "router" / "decision_router.json"
        with open(router_path, "r", encoding="utf-8") as f:
            _router_cache = json.load(f)
    return _router_cache


def load_red_flag_rules() -> Dict[str, Any]:
    """
    Şu an kullanılmıyor; ilerde safety/red_flag_rules.json'e bağlanmak için duruyor.
    """
    global _red_flag_rules_cache
    if _red_flag_rules_cache is None:
        rules_path = BASE_DIR / "safety" / "red_flag_rules.json"
        with open(rules_path, "r", encoding="utf-8") as f:
            _red_flag_rules_cache = json.load(f)
    return _red_flag_rules_cache


# ---- Embedding & Qdrant client ---------------------------------------------

def get_embedding_model() -> SentenceTransformer:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _embedding_model


def get_qdrant_client() -> QdrantClient:
    global _qdrant_client
    if _qdrant_client is None:
        _qdrant_client = QdrantClient(url=QDRANT_URL)
    return _qdrant_client


# ---- Intent + Protokol routing --------------------------------------------

def route_intent_and_protocol(text: str) -> Dict[str, Any]:
    """
    Med-PaLM tarzı routing:
    - triage
    - program
    - self
    - info
    - fallback
    """
    router = load_router()
    intents = router.get("intents", {})

    normalized_text = normalize_text(text)

    # 1) TRIAGE – daima en oncelikli
    triage_cfg = intents.get("triage", {})
    triage_routes = triage_cfg.get("routes", [])

    triage_routes_sorted = sorted(
        triage_routes,
        key=lambda r: r.get("priority", 50),
        reverse=True,
    )

    for route in triage_routes_sorted:
        kws_any_raw = route.get("keywords_any", [])
        must_one_raw = route.get("keywords_must_one", [])
        exclude_raw = route.get("exclude_keywords", [])

        kws_any = [normalize_text(kw) for kw in kws_any_raw]
        must_one = [normalize_text(kw) for kw in must_one_raw]
        exclude = [normalize_text(kw) for kw in exclude_raw]

        if kws_any and not any(kw in normalized_text for kw in kws_any):
            continue
        if must_one and not any(kw in normalized_text for kw in must_one):
            continue
        if exclude and any(ex_kw in normalized_text for ex_kw in exclude):
            continue

        return {
            "intent": "triage",
            "route_id": route["id"],
            "region": route.get("region"),
            "phase": route.get("phase"),
            "action": route.get("action"),
        }

    # 2) PROGRAM intent
    prog_cfg = intents.get("program", {})
    prog_routes = prog_cfg.get("routes", [])
    prog_routes_sorted = sorted(
        prog_routes,
        key=lambda r: r.get("priority", 50),
        reverse=True,
    )

    for route in prog_routes_sorted:
        kws_any_raw = route.get("keywords_any", [])
        must_one_raw = route.get("keywords_must_one", [])
        exclude_raw = route.get("exclude_keywords", [])

        kws_any = [normalize_text(kw) for kw in kws_any_raw]
        must_one = [normalize_text(kw) for kw in must_one_raw]
        exclude = [normalize_text(kw) for kw in exclude_raw]

        if kws_any and not any(kw in normalized_text for kw in kws_any):
            continue
        if must_one and not any(kw in normalized_text for kw in must_one):
            continue
        if exclude and any(ex_kw in normalized_text for ex_kw in exclude):
            continue

        return {
            "intent": "program",
            "route_id": route["id"],
            "protocol_id": route.get("protocol_id"),
            "region": route.get("region"),
            "phase": route.get("phase"),
        }

    # 3) SELF intent
    self_cfg = intents.get("self", {})
    for route in self_cfg.get("routes", []):
        kws_any = [normalize_text(kw) for kw in route.get("keywords_any", [])]
        exclude = [normalize_text(kw) for kw in route.get("exclude_keywords", [])]

        if not any(kw in normalized_text for kw in kws_any):
            continue
        if any(ex_kw in normalized_text for ex_kw in exclude):
            continue

        return {
            "intent": "self",
            "route_id": route["id"],
            "region": route.get("region"),
            "phase": route.get("phase"),
        }

    # 4) INFO intent
    info_cfg = intents.get("info", {})
    for route in info_cfg.get("routes", []):
        kws_any = [normalize_text(kw) for kw in route.get("keywords_any", [])]
        if any(kw in normalized_text for kw in kws_any):
            return {
                "intent": "info",
                "route_id": route["id"],
                "region": route.get("region"),
                "phase": route.get("phase"),
                "action": route.get("action", "education_only"),
            }

    # 5) Fallback
    return {
        "intent": "info",
        "route_id": "fallback",
        "region": None,
        "phase": None,
        "action": "education_only",
    }


# ---- RAG: Qdrant + embedding ----------------------------------------------

def retrieve_evidence(query: str, top_k: int = 4) -> List[Dict[str, Any]]:
    try:
        model = get_embedding_model()
        client = get_qdrant_client()
    except Exception as e:
        print("Embedding/Qdrant init error:", e)
        return []

    try:
        emb = model.encode(query).tolist()
        res = client.search(
            collection_name=COLLECTION_NAME,
            query_vector=emb,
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
                "evidence_level": p.payload.get("kanit_duzeyi"),
            }
        )
    return hits


# ---- LLM çağırıcı ---------------------------------------------------------

async def call_llm(
    prompt: str, max_tokens: int = 512, temperature: float = 0.2
) -> str:
    """
    USE_VLLM=0 ise mock; USE_VLLM=1 ise vLLM/Qwen2.5-3B'i çağırır.
    """
    if not USE_VLLM:
        return f"[MOCK LLM YANITI]\n\nPrompt alındı:\n{prompt[:300]}..."

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Sen Türkçe konuşan, fizyoterapi odaklı bir asistansın. "
                    "Tanı koymadan, tedavi vaat etmeden; kullanıcıyı bilgilendirici, "
                    "güvenli ve anlaşılır cevaplar ver."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.post(f"{VLLM_URL}/chat/completions", json=payload)
        r.raise_for_status()
        data = r.json()

    return data["choices"][0]["message"]["content"]


# ---- Ana akış: run_query --------------------------------------------------

async def run_query(user_text: str) -> Dict[str, Any]:
    """
    FastAPI'deki POST /ask endpoint'i burayı çağırır.
    Burada:
    - Router ile intent + protokol seçilir
    - Gerekirse Qdrant'tan kanıt çekilir
    - intent'e göre mock cevap şablonu üretilir
    """

    # 1) Router — intent + protokol
    route_info = route_intent_and_protocol(user_text)
    intent = route_info["intent"]

    # TRIAGE için program çalıştırmıyoruz, RAG bile yapmıyoruz.
    if intent == "triage":
        answer_text = format_mock_answer(
            intent="triage",
            route_info=route_info,
            user_query=user_text,
            protocol_yaml=None,
            evidence=None,
        )
        return {
            "mode": "triage",
            "route": route_info,
            "answer": answer_text,
            "program_generated": False,
            "evidence_hits": [],
        }

    # Diğer intent'lerde hafif RAG kullanabiliriz
    evidence = retrieve_evidence(user_text, top_k=4)

    # PROGRAM intent → Protokol + RAG + Mock + (opsiyonel) LLM cevabı
    if intent == "program":
        protocol_id = route_info.get("protocol_id")
        protocol_yaml = load_protocol(protocol_id)

        answer_text = format_mock_answer(
            intent="program",
            route_info=route_info,
            user_query=user_text,
            protocol_yaml=protocol_yaml,
            evidence=evidence,
        )

        llm_answer = None
        if USE_VLLM:
            ev_snippets = ""
            for ev in (evidence or [])[:3]:
                txt = ev.get("text", "")
                if txt:
                    ev_snippets += f"- {txt[:400]}\n"

            proto_title = protocol_yaml.get("title") if protocol_yaml else ""
            prompt = (
                "Kullanıcı bel/boyun/ekstremite ile ilgili şikayetlerini anlatıyor.\n\n"
                f"Kullanıcı sorusu:\n{user_text}\n\n"
                f"Seçilen protokol: {protocol_id} | {proto_title}\n\n"
                "İlgili kanıt pasajları:\n"
                f"{ev_snippets}\n"
                "Görevin:\n"
                "- Tanı koymadan, tedavi vaat etmeden,\n"
                "- Genel bilgilendirici ve güvenli bir açıklama yapmak,\n"
                "- Egzersiz ve fizyoterapi yaklaşımlarını genel hatlarıyla anlatmak,\n"
                "- Gerektiğinde hekime başvuru gerekliliğini kibarca hatırlatmaktır.\n"
            )

            try:
                llm_answer = await call_llm(
                    prompt, max_tokens=450, temperature=0.15
                )
            except Exception as e:
                print("LLM error in program intent:", e)
                llm_answer = None

        return {
            "mode": "program",
            "route": route_info,
            "protocol_id": protocol_id,
            "answer": answer_text,
            "llm_answer": llm_answer,
            "program_generated": True,
            "evidence_hits": evidence,
        }

    # SELF intent → ergonomi / yaşam tarzı
    if intent == "self":
        answer_text = format_mock_answer(
            intent="self",
            route_info=route_info,
            user_query=user_text,
            protocol_yaml=None,
            evidence=evidence,
        )
        return {
            "mode": "self",
            "route": route_info,
            "answer": answer_text,
            "program_generated": False,
            "evidence_hits": evidence,
        }

    # INFO intent
    if intent == "info":
        # USE_VLLM=1 ise önce LLM'e sor
        if USE_VLLM:
            try:
                ev_snippets = ""
                for ev in (evidence or [])[:3]:
                    txt = ev.get("text", "")
                    if txt:
                        ev_snippets += f"- {txt[:450]}\n"

                prompt = (
                    "Sen Türkçe konuşan bir fizyoterapi asistanısın. "
                    "Kullanıcının sorusuna kanıta dayalı, öğretici ve nötr bir açıklama yap.\n\n"
                    f"Kullanıcı sorusu:\n{user_text}\n\n"
                    "Bilimsel kanıt pasajları:\n"
                    f"{ev_snippets}\n\n"
                    "Görev:\n"
                    "- Tanı koyma.\n"
                    "- Tedavi reçetesi verme.\n"
                    "- Kullanıcıyı bilgilendirici, anlaşılır, CPG ve literatüre dayalı bir açıklama sun.\n"
                    "- Gerekirse 2025 Rotator Cuff CPG, Kibler, Cools, AC joint, torakal mobilizasyon gibi kaynaklara referans ver.\n"
                    "- Kısa değil; detaylı ve açıklayıcı yaz.\n"
                )

                llm_answer = await call_llm(
                    prompt, max_tokens=600, temperature=0.2
                )
                return {
                    "mode": "info",
                    "route": route_info,
                    "answer": llm_answer,
                    "program_generated": False,
                    "evidence_hits": evidence,
                }
            except Exception as e:
                print("LLM error in info intent:", e)

        # vLLM kapalıysa veya hata aldıysa → mock formata düş
        answer_text = format_mock_answer(
            intent="info",
            route_info=route_info,
            user_query=user_text,
            protocol_yaml=None,
            evidence=evidence,
        )
        return {
            "mode": "info",
            "route": route_info,
            "answer": answer_text,
            "program_generated": False,
            "evidence_hits": evidence,
        }

    # Genel fallback
    answer_text = format_mock_answer(
        intent="fallback",
        route_info=route_info,
        user_query=user_text,
        protocol_yaml=None,
        evidence=evidence,
    )
    return {
        "mode": "fallback",
        "route": route_info,
        "answer": answer_text,
        "program_generated": False,
        "evidence_hits": evidence,
    }
