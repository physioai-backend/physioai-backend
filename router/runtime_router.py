# router/runtime_router.py
# decision_router.json dosyasını okuyup,
# gelen Türkçe soruya göre intent + route + protocol seçen basit runtime router.

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

ROUTER_PATH = Path(__file__).resolve().parent / "decision_router.json"

_router_cache: Optional[Dict[str, Any]] = None


def _load_router() -> Dict[str, Any]:
    """decision_router.json dosyasını belleğe yükler (cache'li)."""
    global _router_cache

    if _router_cache is not None:
        return _router_cache

    if not ROUTER_PATH.exists():
        # Router yoksa None döndürmeyeceğiz, ama boş dict verelim.
        _router_cache = {}
        return _router_cache

    with open(ROUTER_PATH, "r", encoding="utf-8") as f:
        _router_cache = json.load(f) or {}

    return _router_cache


def _normalize(text: str) -> str:
    """Basit normalize: küçük harf, strip."""
    return (text or "").strip().lower()


def _score_route(text_norm: str, route: Dict[str, Any]) -> float:
    """
    Skor mantığını sıkılaştırılmış versiyon:

    - keywords_exclude geçerse: 0 (elenir)
    - keywords_must_any varsa ve hiçbiri yoksa: 0
    - keywords_any varsa ve hiçbiri yoksa: 0  ✅ (ESAS FİX)
    - Hem keywords_any hem keywords_must_any yoksa: 0 (bunlar fallback, ayrı handle ediyoruz)
    - Skor = keywords_any hit sayısı + priority*10
    """

    kw_excl = [k.lower() for k in route.get("keywords_exclude", [])]
    kw_must = [k.lower() for k in route.get("keywords_must_one", [])]
    kw_any = [k.lower() for k in route.get("keywords_any", [])]

    # 0) exclude → direkt elenir
    for kw in kw_excl:
        if kw and kw in text_norm:
            return 0.0

    # 1) must_any → en az bir tanesi geçmeli
    if kw_must:
        if not any((kw and kw in text_norm) for kw in kw_must):
            return 0.0

    # 2) any_keywords → varsa en az 1 hit şart
    hits_any = 0
    if kw_any:
        hits_any = sum(1 for kw in kw_any if kw and kw in text_norm)
        if hits_any == 0:
            return 0.0

    # 3) Hem must_any hem any yoksa → bu route'u normal matcher'da kullanma
    #    (örnek: generic fallback; bunu _fallback_route zaten ayrı ele alıyor)
    if not kw_any and not kw_must:
        return 0.0

    # 4) Skor = hits + priority*10
    score = float(hits_any)

    try:
        pr = float(route.get("priority") or 0)
    except Exception:
        pr = 0.0

    score += pr * 10.0

    return score



def _find_best_route(
    text: str, router_dict: Dict[str, Any]
) -> Optional[Tuple[str, Dict[str, Any]]]:
    """
    Tüm intent → route’lar içinde en yüksek skor alan rotayı bulur.
    Dönen:
      (intent_name, route_dict)  veya None
    """
    text_norm = _normalize(text)
    intents = router_dict.get("intents", {})

    best: Optional[Tuple[str, Dict[str, Any]]] = None
    best_score = 0.0

    for intent_name, intent_block in intents.items():
        for route in intent_block.get("routes", []):
            score = _score_route(text_norm, route)
            if score > best_score:
                best_score = score
                best = (intent_name, route)

    if best is None or best_score <= 0.0:
        return None

    return best


def _fallback_route(router_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Hiçbir route eşleşmezse:
    - Önce info.intent'in fallback'ına bakar (varsa)
    - Sonra program.intent'in fallback'ına bakar (varsa)
    - Hâlâ yoksa "llm_only" niyetli basit bir blok döner
    """

    intents = router_dict.get("intents", {})

    info_block = intents.get("info")
    if info_block and "fallback" in info_block:
        fb = info_block["fallback"]
        return {
            "intent": "info",
            "route_id": fb.get("id", "info_generic"),
            "protocol_id": fb.get("protocol_id"),
            "region": fb.get("region") or "unspecified",
            "phase": fb.get("phase") or "any",
            "action": fb.get("action") or "education_only",
        }

    prog_block = intents.get("program")
    if prog_block and "fallback" in prog_block:
        fb = prog_block["fallback"]
        return {
            "intent": "program",
            "route_id": fb.get("id", "program_generic"),
            "protocol_id": fb.get("protocol_id"),
            "region": fb.get("region") or "unspecified",
            "phase": fb.get("phase") or "any",
            "action": fb.get("action") or "program_only",
        }

    # Son çare: llm_only
    return {
        "intent": "llm_only",
        "route_id": None,
        "protocol_id": None,
        "region": None,
        "phase": None,
        "action": "llm_only",
    }


def route_query(user_query: str) -> Dict[str, Any]:
    """
    Dışarıdan kullanılan ana fonksiyon.

    Döndürdüğü sözlük her zaman şu key'leri içerir:
      - intent       : triage / info / self / program / llm_only
      - route_id     : (varsa) decision_router içindeki id
      - protocol_id  : (varsa) program protokol id'si
      - region       : lumbar / cervical / shoulder / ...
      - phase        : any / acute / chronic ...
      - action       : triage_only / education_only / program_only / ...
    """
    router_dict = _load_router()

    # Router yapılamamışsa → direkt llm_only
    if not router_dict:
        return {
            "intent": "llm_only",
            "route_id": None,
            "protocol_id": None,
            "region": None,
            "phase": None,
            "action": "llm_only",
        }

    best = _find_best_route(user_query, router_dict)
    if best is None:
        return _fallback_route(router_dict)

    intent_name, route = best

    return {
        "intent": intent_name,
        "route_id": route.get("id"),
        "protocol_id": route.get("protocol_id"),
        "region": route.get("region"),
        "phase": route.get("phase"),
        "action": route.get("action") or intent_name,
    }
