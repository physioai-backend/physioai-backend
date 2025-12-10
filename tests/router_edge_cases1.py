# tests/router_edge_cases_block2.py
# Edge-case ve negatif testler için router test dosyası (blok 2)
#
# Çalıştırmak için:
#   cd C:\physioai\rag_api
#   python -m tests.router_edge_cases_block2
# veya
#   python tests/router_edge_cases_block2.py

import json
import sys
from typing import List, Dict, Any

import requests

# Yeni API portu ve endpoint'i
BASE_URL = "http://127.0.0.1:8001/ask"


TESTS: List[Dict[str, Any]] = [
    # 12) Radiküler bel – yüksek irritabilite / NOI glider / stenoz ayrımı
    {
        "q": "Bel fitigim var, bacagima vuran cok siddetli bir agri var, gece uykudan uyandiriyor ve dinlenince de gecmiyor.",
        "expected": "lbp_radicular_high_irritability",
        "expected_mode": "program",
    },
    {
        "q": "Kalcadan dizimin altina dogru elektrik carpmasi gibi agri yayiliyor, bazen ayagimda uyusma ve karincalanma oluyor.",
        "expected": "lbp_radicular_noi_glider_route",
        "expected_mode": "program",
    },
    {
        "q": "Kanal darligi tanimim var, yururken belimde ve iki bacagimda yanma oluyor, biraz oturup one egilince rahatliyorum.",
        "expected": "lbp_spinal_stenosis_flexion_route",
        "expected_mode": "program",
    },
    {
        "q": "Yokus cikarken ve biraz yuruyunce bacaklarimda yanma basliyor, durup oturunca geciyor.",
        "expected": "lbp_spinal_stenosis_neurogenic_claudication_route",
        "expected_mode": "program",
    },

    # 13) Lumbopelvik – glute med / hip abductor / QL-SIJ karma alan
    {
        "q": "Geceleri yan yatinca kalcamın yan tarafı cok agriyor, sirtustu yatinca azalıyor, bacagima inmiyor.",
        "expected": "lbp_glute_med_tendinopathy_route",
        "expected_mode": "program",
    },
    {
        "q": "Tek bacagimin uzerinde durunca kalca yan tarafim ve bel yanimda agri oluyor, yururken kalcam saga sola sallaniyor.",
        "expected": "lbp_hip_abductor_motor_control_route",
        "expected_mode": "program",
    },
    {
        "q": "Belimin yan tarafinda ve ayni tarafta kalcanin yan arka bolgesinde nokta gibi tek tarafli bir agri var, bacagima inmiyor.",
        "expected": "ql_glute_med_sij_diff_route",
        "expected_mode": "program",
    },

    # 14) SIJ – gebelikle iliskili vs klasik SIJ
    {
        "q": "Hamilelikte belimin alt tarafinda ve kasigimda agri basladi, dogumdan sonra da devam ediyor, yatakta donerken ve tek bacaga yuklenince artiyor.",
        "expected": "sij_pregnancy_related_motorcontrol_route",
        "expected_mode": "program",
    },
    {
        "q": "Belimin hemen altinda ve kalca arkasinda tek tarafli agri var, tek bacaga yuklenince ve yatakta donerken belirgin artiyor.",
        "expected": "sij_mdt_motorcontrol_hybrid_route",
        "expected_mode": "program",
    },

    # 15) Kalça eklemi / yüksek hamstring / hip diff
    {
        "q": "Kasik bolgesinde ve kalca ekleminin icinde agri var, ayakkabi baglarken ve kalcami dondururken eklem icinde kilitlenme hissediyorum.",
        "expected": "lbp_hip_differentiation_route",
        "expected_mode": "program",
    },

    # 16) Lordoz / kalça fleksör – iki benzer paterni ayırma
    {
        "q": "Lordozum fazla, bel cukurum cok derin, kalcam geri cikik gobegim onde duruyorum ve ayakta durunca belimin alt tarafinda yanma oluyor.",
        "expected": "lbp_chronic_lordosis_hip_flexor_inhibition_route",
        "expected_mode": "program",
    },
    {
        "q": "Uzun sure ayakta durunca belimde cukur artmis gibi hissediyorum ve kalca on tarafinda gerginlik, cekilme oluyor.",
        "expected": "hip_flexor_vs_lumbar_extension_pattern_route",
        "expected_mode": "program",
    },

    # 17) Boyun – mobilite defisiti / neural tension
    {
        "q": "Boyun hareketlerim kisitli, boynumu sag ve sola tam cevirince sertlik ve takilma hissi oluyor ama koluma vurmuyor.",
        "expected": "neck_mobility_deficit_route",
        "expected_mode": "program",
    },
    {
        "q": "Kolumu yana acip bilegimi gerince onkol ic tarafinda sinir gerilmesi gibi cekilme oluyor, boynumu karsi tarafa egince artiyor.",
        "expected": "neck_neural_tension_route",
        "expected_mode": "program",
    },

    # 18) Boyun – facet / CGH ince ayrımını stres test etme
    {
        "q": "Basimi arkaya ve sag tarafa cevirince sag boyun tarafinda tek noktada batma oluyor, koluma inmiyor.",
        "expected": "csp_facet_joint_pattern_route",
        "expected_mode": "program",
    },
    {
        "q": "Ensemden yukari dogru vuran tek tarafli bas agrim var, boynum sertlesince bas agrim artiyor.",
        "expected": "neck_headache_cgh_route",
        "expected_mode": "program",
    },

    # 19) Triage – kirmizi bayraklar
    {
        "q": "Bel agrimla birlikte iki bacagimda gucsuzluk basladi, idrarimi de tutamiyorum.",
        "expected": "triage_red_flags_lbp",
        "expected_mode": "triage",
    },
    {
        "q": "Boynum agrıyor ama asil sorun iki kolumda gucsuzluk ve yururken dengesizlik, bazen idrarimi de tutamiyorum.",
        "expected": "triage_red_flags_csp",
        "expected_mode": "triage",
    },

    # 20) Self & Info intent – ergonomi ve tanım merakı
    {
        "q": "Ofiste uzun sure oturmak zorundayim, ergonomi ve bel yastigi secimi icin hangi onerileriniz var?",
        "expected": "lbp_posture_ergonomics",  # router'da self intentte bu route varsayımıyla
        "expected_mode": "self",
    },
    {
        # DİKKAT: Yeni sistemde 'nedir' → router bypass + INFO modu
        "q": "Bel fitigi nedir, tam olarak ne olur?",
        "expected": None,          # route_id artık yok / None
        "expected_mode": "info",   # mode = info
    },
]


def run_tests() -> None:
    total = len(TESTS)
    passed = 0
    failed = 0

    print("============================================================")
    print(f"Router Edge-Case Testleri Başlıyor (Blok 2) (Toplam: {total})")
    print("============================================================")

    for idx, t in enumerate(TESTS, start=1):
        q = t["q"]
        expected_route = t["expected"]
        expected_mode = t.get("expected_mode")

        print("----------------------------------------")
        print(f"Soru {idx}: {q}")
        print(f"Beklenen route_id : {expected_route}")
        if expected_mode is not None:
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
        got_route = route.get("route_id") if isinstance(route, dict) else None

        print(f"Gelen mode         : {mode}")
        print(f"Gelen route_id     : {got_route}")

        ok = True

        # route_id kontrolü
        if expected_route is not None:
            if got_route != expected_route:
                print("❌ route_id EŞLEŞMEDİ!")
                ok = False
        else:
            # expected_route None ise, özellikle 'Bel fıtığı nedir?' gibi info modunda
            # route'un olmamasını onaylıyoruz
            if got_route is not None:
                print("❌ route_id beklenmiyordu ama bir değer döndü!")
                ok = False

        # mode kontrolü
        if expected_mode is not None and mode != expected_mode:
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

    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
