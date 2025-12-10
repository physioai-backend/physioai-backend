# tests/test_run_query_basic.py
# FastAPI'nin kullandığı run_query akışını test eder.

import asyncio
from query import run_query

CASES = [
    "Son günlerde idrarımı tutamıyorum, iki bacağımda da güçsüzlük var, belim de ağrıyor.",
    "Belim birkaç gündür ağrıyor, öne eğilince artıyor, yürüyünce rahatlıyor, bacağıma vurmuyor.",
    "Belimden başlayıp bacağıma inen ağrı var, bazen ayağımda uyuşma ve karıncalanma oluyor.",
    "Öne eğilince belim artıyor, geriye yaslanınca rahatlıyorum.",
    "Ofiste uzun süre otururken belimin ağrımaması için neler yapabilirim?",
    "Bel fıtığı nedir, tam olarak ne olur?",
]


async def run_all():
    for q in CASES:
        print("\n========================================")
        print("Soru:", q)
        res = await run_query(q)
        print("mode :", res.get("mode"))
        print("route:", res.get("route"))
        print("answer:\n", res.get("answer")[:400], "...")


if __name__ == "__main__":
    asyncio.run(run_all())
