# tests/router_edge_cases.py
# Router edge-case ve negatif testler
#
# Çalıştırmak için:
#   cd C:\physioai\rag_api
#   python -m tests.router_edge_cases
# veya
#   python tests/router_edge_cases.py

import json
import sys
from typing import List, Dict, Any

import requests

# Yeni API portu ve endpoint'i
BASE_URL = "http://127.0.0.1:8001/ask"


TESTS: List[Dict[str, Any]] = [
    # 0) Lomber red flag – triage test (örnek olarak ekledim)
    {
        "q": "idrarımı tutamıyorum, iki bacağımda da güçsüzlük var.",
        "expected": "triage_red_flags_lbp",  # route_id
        "expected_mode": "triage",
    },

    # 1) Bel – Lateral vs Facet vs Derangement karışık
    {
        "q": "Belim sola eğilince ağrıyor ama sağa eğilince iyi geliyor, öne eğilmek hem iyi hem kötü olabiliyor.",
        "expected": "lbp_facet_pattern_mdt_hybrid_route",
    },
    {
        "q": "Bazen belim yana doğru kayık gibi oluyor, ama hep değil, bazı günler oluyor.",
        "expected": "lbp_lateral_mdt_preference_route",
    },
    {
        "q": "Belimin bir bölgesinde hep aynı yerde batma var, ama bazen hareketle değişiyor.",
        "expected": "lbp_mdt_dysfunction_syndrome_route",
    },

    # 2) Bel – Radiküler mi, proksimal hamstring mi?
    {
        "q": "Oturunca kalçamın altında uyuşma gibi oluyor ama kalkınca geçiyor, bacağıma pek yayılmıyor.",
        "expected": "lbp_proximal_hamstring_tendinopathy_route",
    },
    {
        "q": "Bacağımda gerilme oluyor ama sinir mi kas mı anlamıyorum.",
        "expected": "hamstring_vs_neural_tension_diff_route",
    },
    {
        "q": "SLR çok kötü değil ama oturup eğilince bacağım daha çok çekiyor.",
        "expected": "lbp_neural_tension_slump_route",
    },

    # 3) Bel – Spinal stenoz mu, flexion preference mı?
    {
        "q": "Yürüyünce bacaklarımda yanma oluyor, biraz öne eğilince hafifliyor ama bazen de direkt oturunca geçiyor.",
        "expected": "lbp_spinal_stenosis_neurogenic_claudication_route",
    },
    {
        "q": "Ayakta durmak zor, öne eğilince iyi geliyor ama yürürken çok kötü değil.",
        "expected": "lbp_flexion_preference",
    },

    # 4) Bel – Motor kontrol vs stabilizasyon
    {
        "q": "Bazen belimden klik geliyor ama bazen de squat yaparken kontrolü tamamen kaybediyorum.",
        "expected": "lbp_chronic_stabilization_mdt_hybrid_route",
    },
    {
        "q": "Ayakta dururken belim çukurlaşıyor ve kontrol edemiyorum.",
        "expected": "lbp_chronic_lordosis_hip_flexor_inhibition_route",
    },
    {
        "q": "Harekete başlarken belim bir anda gidiyor gibi oluyor ama tekrar toparlıyorum.",
        "expected": "lbp_neutral_motorcontrol",
    },

    # 5) Boyun – Radiküler mi facet mi?
    {
        "q": "Boynumu sağa çevirince kolumda hafif çekilme oluyor ama tam uyuşma değil.",
        "expected": "csp_facet_joint_pattern_route",
    },
    {
        "q": "Koluma hafif inen bir ağrı var ama tam uyuşma değil, boynum kilitlenmiş gibi.",
        "expected": "fallback",
    },

    # 6) Boyun – Postural mı derangement mı?
    {
        "q": "Masa başında uzun süre oturunca boynum ağrıyor ama bazen başımı çevirince hızlı rahatlıyor.",
        "expected": "neck_mdt_postural_route",
    },
    {
        "q": "Boynumu sağa çevirince sertlik oluyor ama ertesi gün tamamen değişiyor.",
        "expected": "neck_mdt_derangement_route",
    },

    # 7) Boyun – Upper cervical mi headache mi?
    {
        "q": "Başımın arkasında zonklama oluyor, boynumdan etkileniyor gibi ama tam emin değilim.",
        "expected": "neck_headache_cgh_route",
    },
    {
        "q": "Boynumu hızlı çevirince hafif başım dönüyor ama kulakta sorun yok dediler.",
        "expected": "neck_upper_cervical_prop_route",
    },

    # 8) Boyun – WAD mı radikülopati mi?
    {
        "q": "Ani fren sonrası ensede gerginlik ve hafif kollarda güç kaybı gibi his var.",
        "expected": "neck_wad_movement_coord_route",
    },
    {
        "q": "Boyundan kola doğru yayılan bir ağrı var ama bazen hareket edince azalıyor.",
        "expected": "neck_radicular_route",
    },

    # 9) NEGATİF / Fallback testler
    {
        "q": "Sırtım, dizim ve boynum aynı anda ağrıyor, genel bir şey olabilir mi?",
        "expected": "fallback",
    },
    {
        "q": "Karnımda ağrı var ama belimle ilişkili mi bilmiyorum.",
        "expected": "fallback",
    },
    {
        "q": "Başım ve belim aynı anda ağrıyor, özel bir hareketle değişmiyor.",
        "expected": "fallback",
    },
    {
        "q": "Belim bazen iyi bazen kötü, tam tarif edemiyorum.",
        "expected": "fallback",
    },

    # 10) High-stress / provoke eden sınır vakalar
    {
        "q": "Hem öne eğilince hem arkaya eğilince ağrıyor ama en çok yana kaçırınca geçiyor.",
        "expected": "lbp_lateral_mdt_preference_route",
    },
    {
        "q": "Bacağımda hem sinir gibi hem kas gibi çekilme oluyor, duruma göre değişiyor.",
        "expected": "hamstring_vs_neural_tension_diff_route",
    },
    {
        "q": "Boynumdan omzuma inen bir ağrı var ama bazen sadece boynum sert oluyor.",
        "expected": "neck_radicular_route",
    },
    {
        "q": "Kalçamın yan tarafı ağrıyor ama bazen de oturunca uyluğumun arkasına vuruyor.",
        "expected": "piriformis_gluteal_sciatic_entrapment_route",
    },

    # 11) Kronik bel – graded exposure edge-case
    {
        "q": "10 yildan beri bel agrim var, MR temiz, pek çok tedavi denedim, hareket etmekten korkuyorum.",
        "expected": "lbp_chronic_graded_exposure",
    },
]


def run_tests() -> None:
    total = len(TESTS)
    passed = 0
    failed = 0

    print("============================================================")
    print(f"Router Edge-Case Testleri Başlıyor (Toplam: {total})")
    print("============================================================")

    for idx, t in enumerate(TESTS, start=1):
        q = t["q"]
        expected_route = t["expected"]
        expected_mode = t.get("expected_mode")  # opsiyonel

        print("----------------------------------------")
        print(f"Soru {idx}: {q}")
        print(f"Beklenen route_id : {expected_route}")
        if expected_mode:
            print(f"Beklenen mode     : {expected_mode}")

        try:
            resp = requests.post(
                BASE_URL,
                json={"query": q},
                timeout=10,
            )
        except Exception as e:
            print(f"HATA: İstek atılamadı -> {e}")
            failed += 1
            continue

        if resp.status_code != 200:
            body_preview = resp.text[:200].replace("\n", " ")
            print(f"HATA: HTTP {resp.status_code} - {body_preview}")
            failed += 1
            continue

        try:
            data = resp.json()
        except json.JSONDecodeError as e:
            print(f"HATA: JSON parse edilemedi -> {e}")
            failed += 1
            continue

        mode = data.get("mode")
        route = data.get("route") or {}
        got_route = route.get("route_id") or "<none>"

        print(f"Gelen mode         : {mode}")
        print(f"Gelen route_id     : {got_route}")

        ok = True

        if got_route != expected_route:
            print("❌ route_id EŞLEŞMEDİ!")
            ok = False

        if expected_mode and mode != expected_mode:
            print("❌ mode EŞLEŞMEDİ!")
            ok = False

        if ok:
            print("✅ Tam isabet.")
            passed += 1
        else:
            failed += 1

    print("============================================================")
    print(f"Toplam: {total} | Passed: {passed} | Failed: {failed}")
    print("============================================================")

    # CI entegrasyonu istersen:
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
