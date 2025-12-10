# tests/router_smoke.py
import sys
import json
import textwrap

import requests  # yoksa: pip install requests

API_URL = "http://127.0.0.1:8000/ask"

TESTS = [
    {
        "q": "Bel agrim var ve son gunlerde idrarimi tutamiyorum, iki bacagimda da gucsuzluk basladi.",
        "expected": "triage_red_flags_lbp",
    },
    {
        "q": "Boynum agriyor ama asil sorun iki kolumda gucsuzluk ve yururken dengesizlik var.",
        "expected": "triage_red_flags_csp",
    },
    {
        "q": "Bel fitigim var, bacagima vuran cok siddetli bir agri var, gece uykudan uyandiriyor ve dinlenince de gecmiyor.",
        "expected": "lbp_radicular_high_irritability",
    },
    {
        "q": "Belimden kalcama ve bacagima inen agri var, bazen ayagimda uyusma oluyor, yuruyunce biraz aciliyorum.",
        "expected": "lbp_radicular_noi_glider_route",
    },
    {
        "q": "Spinal stenozum var, yururken belimde ve iki bacagimda yanma oluyor, oturunca ve one egilince rahatliyorum.",
        "expected": "lbp_spinal_stenosis_flexion_route",
    },
    {
        "q": "Uzun sure sert sandalyede oturunca kalca altinda, kemik uzerinde agri oluyor, kalkinca hafifliyor.",
        "expected": "lbp_proximal_hamstring_tendinopathy_route",
    },
    {
        "q": "Geceleri yan yatinca kalcamın yan tarafı cok agriyor, trokanterik bursit olabilir dediler.",
        "expected": "lbp_glute_med_tendinopathy_route",
    },
    {
        "q": "Tek bacagimin uzerinde durunca kalca yan tarafim agriyor ve kalcam dusuyor gibi oluyor, trendelenburg gibi.",
        "expected": "lbp_hip_abductor_motor_control_route",
    },
    {
        "q": "Gebelikten beri belimin alt tarafinda ve kasigimda agri var, tek bacaga yuklenince ve yatakta donerken artiyor.",
        "expected": "sij_pregnancy_related_motorcontrol_route",
    },
    {
        "q": "Uzun sure oturunca kalcamın arkasinda ve bacak arkasinda agri oluyor, cuzdanin uzerine oturunca daha da artiyor.",
        "expected": "piriformis_gluteal_sciatic_entrapment_route",
    },
    {
        "q": "Uzun sure ayakta durunca belimde cukur artmis gibi hissediyorum, kalca on tarafinda gerginlik oluyor.",
        "expected": "hip_flexor_vs_lumbar_extension_pattern_route",
    },
    {
        "q": "Belimin yan tarafinda ve kalcanin yan arka bolgesinde tek tarafli agri var, bacagima inmiyor.",
        "expected": "ql_glute_med_sij_diff_route",
    },
    {
        "q": "Belimi ne zaman tam arkaya dogru esnetsem hareketin en sonunda hep ayni noktada agri oluyor, yillardir boyle.",
        "expected": "lbp_mdt_dysfunction_syndrome_route",
    },
    {
        "q": "Yanlara egilince belimin bir tarafinda batma oluyor, one egilince daha rahat, bacagima inmiyor.",
        "expected": "lbp_facet_pattern_mdt_hybrid_route",
    },
    {
        "q": "Squat ve deadlift yaparken belimi kontrol edemiyorum gibi, core kaslarim zayif ve tekrar eden bel tutulmalarim var.",
        "expected": "lbp_subacute_dns_core_route",
    },
    {
        "q": "Yilda birkac kez belim tutuluyor, belimde instabilite hissi ve ani kilitlenmeler oluyor.",
        "expected": "lbp_chronic_stabilization_mdt_hybrid_route",
    },
    {
        "q": "Bel cukurum cok fazla, lordozum artmis gibi, uzun sure ayakta durunca belimin alt tarafinda yanma oluyor.",
        "expected": "lbp_chronic_lordosis_hip_flexor_inhibition_route",
    },
    {
        "q": "Kasik bolgesinde ve kalca ekleminin icinde agri var, ayakkabi baglarken ve kalcami dondururken eklem icinde kilitlenme hissediyorum.",
        "expected": "lbp_hip_differentiation_route",
    },
    {
        "q": "Hamstring esnetirken bacak arkasinda kas gerilmesi gibi bir cekme hissediyorum, sinir gibi degil.",
        "expected": "hamstring_vs_neural_tension_diff_route",
    },
    {
        "q": "Kosarken kalcaya yakin uyluk arka ust bolgede agri hissediyorum, otururken kalca ile uyluk arasinda da agri oluyor.",
        "expected": "high_hamstring_region_diff_route",
    },
    {
        "q": "Belimin hemen altinda ve kalca arkasinda tek tarafli agri var, tek bacaga yuklenince artiyor, sakroiliak eklem dediler.",
        "expected": "sij_mdt_motorcontrol_hybrid_route",
    },
    {
        "q": "Birkac gundur aniden baslayan bel agrim var, bacagima inmiyor ama oturup kalkarken kilitlenir gibi oluyor.",
        "expected": "lbp_acute_mdt_extension_route",
    },
    {
        "q": "Sirtustu yatinca bacagimi duz kaldirdigimda bacak arkasinda sinir gerilmesi gibi cekilme oluyor, dizimi bukunce azalıyor.",
        "expected": "lbp_neural_tension_slr_route",
    },
    {
        "q": "Oturup one egilince bacak arkasinda sinir gerilmesi gibi cekilme oluyor, ayakta iken o kadar degil.",
        "expected": "lbp_neural_tension_slump_route",
    },
    {
        "q": "Yuzustuyken dizimi buktugumde uyluk on yuzunde sinir gerilmesi gibi cekilme ve yanma oluyor.",
        "expected": "lbp_neural_tension_femoral_route",
    },
    {
        "q": "Uzun sure oturursam belim cok agriyor, ayaga kalkip geriye dogru esneyince ve yuruyunce rahatliyorum, one egilince agrim artiyor.",
        "expected": "lbp_extension_preference",
    },
    {
        "q": "Ayakta durunca ve yururken bel agrim artiyor, one egilince ve dizlerimi karnima cekince rahatliyorum.",
        "expected": "lbp_flexion_preference",
    },
    {
        "q": "Hareket ederken belimde ani takilma ve klik hissi oluyor, belimde gevseklik ve kontrolsuzluk hissediyorum.",
        "expected": "lbp_neutral_motorcontrol",
    },
    {
        "q": "Uzun sure masa basinda oturunca aksama dogru belimde kunt bir agri oluyor, kalkinca ve pozisyon degistirince geciyor.",
        "expected": "lbp_postural_syndrome",
    },
    {
        "q": "1 yildan fazladir kronik bel agrim var, hareket etmekten korkuyorum ve pek cok sey denedim.",
        "expected": "lbp_chronic_graded_exposure",
    },
    {
        "q": "Boynumdan omuzuma ve koluma vuran bir agri var, bazen el parmaklarim uyusuyor.",
        "expected": "neck_radicular_route",
    },
    {
        "q": "Trafik kazasindan sonra boyun agrim ve dengesizligim basladi, ani fren sonrasi boynumda guvensizlik hissediyorum.",
        "expected": "neck_wad_movement_coord_route",
    },
    {
        "q": "Ensemden yukari dogru vuran tek tarafli bas agrim var, boynum sertlesince bas agrim artiyor.",
        "expected": "neck_headache_cgh_route",
    },
    {
        "q": "Boynumu saga cevirirken agrim artiyor, sola cevirince daha iyi, sadece boyun bolgem agriyor kola inmiyor.",
        "expected": "neck_mdt_derangement_route",
    },
    {
        "q": "Masa basinda uzun sure calisinca boynum ve ensem agriliyor, postur bozulunca daha cok oluyor ama koluma inmiyor.",
        "expected": "neck_mdt_postural_route",
    },
    {
        "q": "Kolumu yana acip bilegimi gerince onkol ic tarafinda sinir gerilmesi gibi cekilme oluyor, boynumu karsi tarafa egince artiyor.",
        "expected": "neck_neural_tension_route",
    },
    {
        "q": "Basimi arkaya ve sag tarafa cevirince sag boyun tarafinda batma oluyor, koluma inmiyor.",
        "expected": "csp_facet_joint_pattern_route",
    },
    {
        "q": "Boynum kisitli, sag ve sola tam cevirirken sertlik ve takilma hissi oluyor, manuel terapi yapilinca rahatliyorum.",
        "expected": "neck_mobility_deficit_route",
    },
    {
        "q": "Boynumu cevirince hafif bas donmesi oluyor, durunca geciyor, kulak testlerim normal dediler.",
        "expected": "neck_upper_cervical_prop_route",
    },
    {
        "q": "Ofiste uzun sure otururken belimin agrimamasI icin ergonomi ve oturma pozisyonu hakkinda oneriler istiyorum.",
        "expected": "lbp_posture_ergonomics",
    },
    {
        "q": "Bel fitigi nedir, tam olarak ne olur ve mckenzie yontemi nedir?",
        "expected": "info_lbp_definition",
    },
]


def main() -> int:
    print("Router smoke test basladi. Toplam test:", len(TESTS))
    print("-" * 60)

    passed = 0
    failed = 0

    for i, t in enumerate(TESTS, start=1):
        q = t["q"]
        exp = t["expected"]

        print("\n----------------------------------------")
        print(f"#{i} Soru: {q}")

        try:
            resp = requests.post(API_URL, json={"query": q}, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            got = data["route"]["route_id"]
        except Exception as e:
            failed += 1
            print(f"⚠️  HATA: {e}")
            continue

        print("Beklenen :", exp)
        print("Gelen     :", got)

        if got == exp:
            passed += 1
            print("✅ Tam isabet.")
        else:
            failed += 1
            print("❌ EŞLEŞMEDI!")

    print("\n" + "=" * 60)
    print(f"Toplam: {len(TESTS)} | Passed: {passed} | Failed: {failed}")
    print("=" * 60)

    # CI/CD için: hata varsa exit code 1
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
