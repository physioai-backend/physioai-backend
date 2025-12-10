# tests/router_edge_cases_block3.py
# Bölge-bölge “zor ayrıştırma” senaryoları için edge-case testleri (blok 3)
#
# Çalıştırmak için:
#   cd C:\physioai\rag_api
#   python -m tests.router_edge_cases_block3
# veya:
#   python tests/router_edge_cases_block3.py

import json
import sys
from typing import List, Dict, Any, Optional

import requests

BASE_URL = "http://127.0.0.1:8001/ask"


TESTS: List[Dict[str, Any]] = [
    # 1️⃣ Bel + Bacak: sinir, kanal daralması, kalça, hamstring, piriformis, SIJ
    # A. Radiküler ağrı vs periferik/hamstring/piriformis

    {
        "id": 1,
        "q": "Belimden kalçama, oradan da dizimin altına doğru elektrik çarpması gibi bir ağrı iniyor. Uzun süre oturunca bacağımda yanma ve ayak bileğimde karıncalanma başlıyor.",
        "expected_mode": "program",
        "expected_route": "lbp_radicular_noi_glider_route",
    },
    {
        # slump vs hamstring → önce slump yakalansın istiyoruz
        "id": 2,
        "q": "Sandalyede oturup başımı ve belimi öne eğince, bacağımın arkasında sinir gerilmesi gibi çekilme oluyor ama hamstring esnetirken de kas gerilmesi gibi bir his var; sinir mi yoksa kas mı emin değilim.",
        "expected_mode": "program",
        "expected_route": "lbp_neural_tension_slump_route",
    },
    {
        "id": 3,
        "q": "Sırtüstü yatınca bacağımı düz kaldırdığımda baldırımın arkasında hem sinir gerilmesi gibi çekilme hem de kas gerilmesi gibi bir his oluyor, sinir mi kas mı tam anlayamıyorum.",
        "expected_mode": "program",
        "expected_route": "lbp_neural_tension_slr_route",
    },
    {
        "id": 4,
        "q": "Uzun süre oturunca kalçamın arkasında ve bacak arkasında yanma oluyor, cüzdanın üstüne oturursam makat bölgesinden bacağa vuran bir ağrı başlıyor ama yürüyünce biraz rahatlıyorum.",
        "expected_mode": "program",
        "expected_route": "piriformis_gluteal_sciatic_entrapment_route",
    },

    # B. Proksimal hamstring vs yüksek hamstring vs piriformis

    {
        "id": 5,
        "q": "Uzun süre sert sandalyede oturunca kalçamın tam altındaki kemik üzerinde, uyluk arka üst bölgede batma ve yanma oluyor. Koşarken de kalça altına yakın uyluk arka kısmında çekme hissediyorum.",
        "expected_mode": "program",
        "expected_route": "lbp_proximal_hamstring_tendinopathy_route",
    },
    {
        "id": 6,
        "q": "Koşarken özellikle sprint atarken kalçaya yakın uyluk arka üst bölgede keskin bir ağrı oluyor, otururken kalça ile uyluk arasındaki yüksek hamstring bölgesinde de sızı hissediyorum.",
        "expected_mode": "program",
        "expected_route": "high_hamstring_region_diff_route",
    },

    # C. Glute med vs SIJ vs QL-glute med-SIJ diff

    {
        "id": 7,
        "q": "Geceleri yan yatınca kalçamın yan tarafı çok ağrıyor, bazen uzun süre oturduğumda bu ağrı kalçanın arkasına ve bacak arkasına da yayılıyor gibi oluyor.",
        "expected_mode": "program",
        "expected_route": "lbp_glute_med_tendinopathy_route",
    },
    {
        "id": 8,
        "q": "Belimin hemen altında, tek taraflı kalça arkasında ve kalçanın yan-arka bölgesinde nokta gibi bir ağrı var. Tek bacağa yüklenince bel altı ve kalça arkası daha da artıyor.",
        "expected_mode": "program",
        "expected_route": "sij_mdt_motorcontrol_hybrid_route",
    },
    {
        "id": 9,
        "q": "Belimin yan tarafında ve aynı tarafta kalçanın yan arka bölgesinde tek noktada bir ağrı hissediyorum, bacağıma inmiyor ama tek bacağımın üzerinde durunca belirginleşiyor.",
        "expected_mode": "program",
        "expected_route": "ql_glute_med_sij_diff_route",
    },

    # D. Kalça eklemi vs bel kaynaklı

    {
        "id": 10,
        "q": "Kasık bölgemde ve kalça ekleminin içinde ağrı var, ayakkabı bağlarken ve kalçamı döndürürken eklem içinde kilitlenme hissediyorum. Belimden çok kasık ve kalça eklemi içi ağrıyor.",
        "expected_mode": "program",
        "expected_route": "lbp_hip_differentiation_route",
    },

    # E. Spinal stenoz vs radiküler vs flexion/extension preference

    {
        # Aynı protokolü kullanan iki route da klinik olarak kabul edilebilir
        "id": 11,
        "q": "Kısa mesafe yürüdükten sonra iki bacağımda yanma ve ağırlık hissi başlıyor, ayakta bekleyince belim ve bacaklarım kötüleşiyor. Biraz oturup öne eğilince belirgin rahatlıyorum, bana ‘lomber dar kanal’ dediler.",
        "expected_mode": "program",
        "expected_routes_any": [
            "lbp_spinal_stenosis_neurogenic_claudication_route",
            "lbp_spinal_stenosis_flexion_route",
        ],
    },
    {
        "id": 12,
        "q": "Uzun süre oturunca belim ve kalça tarafım yanıyor, ayağa kalkıp geriye doğru esneyince ve yürüyünce rahatlıyorum. Ayakta durmak değil, uzun süre oturmak daha kötü.",
        "expected_mode": "program",
        "expected_route": "lbp_extension_preference",
    },
    {
        "id": 13,
        "q": "Ayakta durunca ve yürürken belim kötüleşiyor, özellikle dik durmak zor. Öne eğilince ve dizlerimi karnıma çekince belim rahatlıyor, oturunca da ağrım azalıyor.",
        "expected_mode": "program",
        "expected_route": "lbp_flexion_preference",
    },
    {
        "id": 14,
        "q": "Bir süre yürüyünce belim ve her iki bacağımda yanma oluyor, ayakta durmak zor, öne eğilince ve oturunca rahatlıyorum ama bazen sadece belim değil, uyluk arka kısımlarım da yanıyor.",
        "expected_mode": "program",
        "expected_route": "lbp_spinal_stenosis_neurogenic_claudication_route",
    },

    # F. MDT akut, kronik stabilizasyon, graded exposure

    {
        "id": 15,
        "q": "Dün sabah aniden belim tutuldu, oturup kalkarken kilitlenir gibi oluyor ama bacağıma inen bir ağrı yok, daha çok belimin ortasında kilitlenme hissi var.",
        "expected_mode": "program",
        "expected_route": "lbp_acute_mdt_extension_route",
    },
    {
        "id": 16,
        "q": "Yılda birkaç kez belim tutuluyor, ani bir hareketle belimde kilitlenme ve klik hissi oluyor. Hareket ederken belimde sanki boşluk hissi var, bazen de ilk harekete başlarken belim bir anda gidiyor gibi oluyor.",
        "expected_mode": "program",
        "expected_route": "lbp_chronic_stabilization_mdt_hybrid_route",
    },
    {
        "id": 17,
        "q": "2 yıldan fazladır süren kronik bel ağrım var, MR’da ciddi bir şey çıkmadı. Çok şey denedim, artık hareket etmekten bile korkuyorum, belimi kullanmaktan kaçınıyorum.",
        "expected_mode": "program",
        "expected_route": "lbp_chronic_graded_exposure",
    },
    {
        "id": 18,
        "q": "Gün içinde ofiste uzun süre masa başında oturunca akşama doğru belimde künt bir ağrı oluyor, pozisyon değiştirince rahatlıyor. Genel olarak duruş bozukluğum da var.",
        "expected_mode": "program",
        "expected_route": "lbp_postural_syndrome",
    },

    # 2️⃣ Boyun: radiküler, facet, mobilite, postür, WAD, baş ağrısı, vertigo, red flags
    # A. Radiküler vs ULNT1 vs facet

    {
        "id": 19,
        "q": "Boynumdan omzuma ve koluma vuran elektrik çarpması gibi bir ağrı var, bazen el parmaklarımda uyuşma oluyor. Başımı karşı tarafa eğip kolumu yana açınca sinir gerilmesi gibi daha da çekiyor.",
        "expected_mode": "program",
        "expected_route": "neck_radicular_route",
    },
    {
        "id": 20,
        "q": "Kolumu yana açıp bileğimi geriye doğru gerince, önkolda ve elde sinir gerilmesi gibi çekilme oluyor. Boynumu karşı tarafa eğince bu his artıyor.",
        "expected_mode": "program",
        "expected_routes_any": [
            "neck_neural_tension_route",
            "csp_neural_tension_ulnt1_median_route",
        ],
    },
    {
        "id": 21,
        "q": "Başımı arkaya ve sağ tarafa çevirince sağ boyun tarafında tek bir noktada batma oluyor ama koluma inen bir ağrı ya da uyuşma yok. Ters tarafa çevirince biraz rahatlıyor.",
        "expected_mode": "program",
        "expected_route": "csp_facet_joint_pattern_route",
    },

    # B. Mobilite defisiti vs MDT derangement vs postüral

    {
        "id": 22,
        "q": "Sabah boynum tutulmuş gibi uyanıyorum, boynumu sağa çevirince ağrım artıyor, sola çevirince biraz daha iyi. Gün içinde hareket ettikçe hafif açılıyor ama belirgin bir hareket kısıtlılığı da var.",
        "expected_mode": "program",
        "expected_route": "neck_mdt_derangement_route",
    },
    {
        "id": 23,
        "q": "Boynum çok kısıtlı, sağa sola tam çeviremediğimi hissediyorum. Özellikle hareketin sonunda sertlik ve takılma hissi oluyor, koluma inen bir şey yok; manuel terapi yaptırınca açılıyor gibi.",
        "expected_mode": "program",
        "expected_route": "neck_mobility_deficit_route",
    },
    {
        "id": 24,
        "q": "Masa başında uzun süre bilgisayara baktığım günlerin sonunda ense kökümde yanma ve ağrı oluyor. Başımı öne doğru uzun süre eğik tuttuğumda boynumda ağrı artıyor ama koluma vuran bir ağrı yok.",
        "expected_mode": "program",
        "expected_route": "neck_mdt_postural_route",
    },

    # C. Baş ağrısı, vertigo, whiplash, red flags

    {
        "id": 25,
        "q": "Ensemden yukarı doğru tek taraflı bir baş ağrım oluyor, boynum sertleşince baş ağrım artıyor. Görme bozukluğu ya da konuşma bozulması yok, daha çok boynumdan gelen bir ağrı gibi.",
        "expected_mode": "program",
        "expected_route": "neck_headache_cgh_route",
    },
    {
        "id": 26,
        "q": "Boynumu hızlı çevirince hafif baş dönmesi ve dengesizlik oluyor, durunca geçiyor. Kulak testlerim normal, ‘baş dönmen boyun pozisyonuna bağlı olabilir’ dediler.",
        "expected_mode": "program",
        "expected_route": "neck_upper_cervical_prop_route",
    },
    {
        "id": 27,
        "q": "Trafik kazasından sonra boyun ağrım ve hareket ederken güvensizlik hissim başladı. Ani fren sonrası özellikle boynumu oynatırken sanki kafamı tutamıyor gibi oluyorum, bazen de hafif baş dönmesi hissediyorum.",
        "expected_mode": "program",
        "expected_route": "neck_wad_movement_coord_route",
    },
    {
        "id": 28,
        "q": "Boynumda ağrı var ve son günlerde ellerimde beceriksizlik, düğme ilikleyememe başladı. Yürürken de sendeleme ve dengesizlik hissediyorum.",
        "expected_mode": "triage",
        "expected_route": "triage_red_flags_csp",
    },

    # 3️⃣ Omuz: RCRSP, AC, donuk omuz, instabilite, scapula, boyun kaynaklı, red flag

    # A. Omuz impingement (RCRSP) vs AC eklem

    {
        "id": 29,
        "q": "Kolumu yana ve yukarı kaldırınca omuzumun yan tarafında keskin bir ağrı oluyor, baş üstü raflardan bir şey alırken ve gece yan üstüne yatınca daha da artıyor.",
        "expected_mode": "program",
        "expected_route": "shoulder_impingement_rc_tendinopathy_route",
    },
    {
        "id": 30,
        "q": "Kolu göğüs önüme doğru çapraz getirdiğimde, köprücük kemiğinin hemen yanında omuzun üst tarafında lokal bir ağrı oluyor. Bench press yaparken de omuzumun tam üstünde parmakla gösterebildiğim bir ağrı hissediyorum.",
        "expected_mode": "program",
        "expected_route": "shoulder_ac_joint_pathology_route",
    },
    {
        # Çatışma testi: hangisini seçeceğini gözlemlemek için
        "id": 31,
        "q": "Kolumu yana kaldırınca ve baş üstü işler yapınca omuzumun yan ve biraz da üst tarafında ağrı oluyor, cross-body hareketle sanki omuzun üstüne daha çok biniyor ve acı artıyor.",
        "expected_mode": "program",
        "expected_routes_any": [
            "shoulder_ac_joint_pathology_route",
            "shoulder_impingement_rc_tendinopathy_route",
        ],
    },

    # B. Adhesive capsulitis vs impingement vs instabilite

    {
        "id": 32,
        "q": "Son aylarda omuz hareketlerim giderek kısıtlandı, kolumu yan tarafa ve arkaya neredeyse hiç kaldıramıyorum. Hem benim hareket ettirmem zor hem de biri itmeye çalışınca omuz hareketim çok kısıtlı. Gece omzumda ciddi ağrı ile uyanıyorum.",
        "expected_mode": "program",
        "expected_route": "shoulder_adhesive_capsulitis_route",
    },
    {
        "id": 33,
        "q": "Daha önce omzum birkaç kez çıktı, şimdi fırlatma hareketi yaparken veya üst raflardan bir şey alırken omzum sanki yerinden çıkacak gibi, omuzda gevşeklik ve güvensizlik hissediyorum.",
        "expected_mode": "program",
        "expected_route": "shoulder_instability_route",
    },
    {
        # Çatışma testi: klinik olarak instabiliteyi tercih ediyoruz
        "id": 34,
        "q": "Üstten bir şey alırken hem omuzumun yan tarafında ağrı oluyor hem de bazen sanki omzum boşalır gibi hissediyorum, özellikle baş üstü pozisyonlarda.",
        "expected_mode": "program",
        "expected_route": "shoulder_instability_route",
    },

    # C. Skapular disfonksiyon vs boyun/kol vs postür

    {
        "id": 35,
        "q": "Uzun süre masa başında oturduğumda kürek kemiği çevresinde yanma ve yorgunluk oluyor, omuzlarım öne düşüyor gibi. Kolumu kaldırınca da sanki kürek kemiğim tam stabil durmuyor.",
        "expected_mode": "program",
        "expected_route": "shoulder_scapular_dyskinesis_route",
    },
    {
        "id": 36,
        "q": "Boynumdan omzuma ve koluma vuran bir ağrı var, kolumu yana kaldırınca omuzumda da ağrı hissediyorum ama asıl his boynumdan kola doğru elektrik çarpması gibi yayılma şeklinde.",
        "expected_mode": "program",
        "expected_route": "neck_radicular_route",
    },

    # D. Omuz red flag

    {
        "id": 37,
        "q": "Dün sert bir şekilde omzumun üzerine düştüm, şimdi omzumda bariz şekil bozukluğu ve büyük bir şişlik var, kolumu hiç kaldıramıyorum.",
        "expected_mode": "triage",
        "expected_route": "triage_red_flags_shoulder",
    },

    # 4️⃣ “Self” ve “Info” intent çatışma testleri

    # A. Bel ergonomi (self) vs program

    {
        "id": 38,
        "q": "Ofiste uzun süre masa başında otururken belimin ve sırtımın ağrımaması için nasıl oturmam gerektiği hakkında öneri alabilir miyim? Şu an belirgin bir bel hastalığım yok.",
        "expected_mode": "self",
        "expected_route": "lbp_posture_ergonomics",
    },

    # B. Bilgi (info) vs program

    {
        "id": 39,
        "q": "Bel fıtığı tam olarak nedir, hangi mekanizma ile sinire bası yapar? Sadece bilgi almak istiyorum.",
        "expected_mode": "info",
        "expected_route": "info_lbp_definition",
    },
    {
        "id": 40,
        "q": "Omuz sıkışma sendromu nedir, neden olur ve bu durumda hangi egzersizler önerilir?",
        "expected_mode": "info",
        "expected_route": "info_shoulder_rcp_definition_route",
    },
    {
        "id": 41,
        "q": "Omuz ağrısı neden olur, ne zaman ciddiye almak gerekir ve fizik tedavi bu süreçte nasıl yardımcı olur?",
        "expected_mode": "info",
        "expected_route": "info_shoulder_pain_general_route",
    },

    # 5️⃣ Bel + Triyaj Red Flag Karışık

    {
        "id": 42,
        "q": "Belimden bacağıma inen elektrik çarpması gibi ağrım var ama son günlerde idrarımı da tutmakta zorlanıyorum, bazen bacaklarımda güçsüzlük hissediyorum.",
        "expected_mode": "triage",
        "expected_route": "triage_red_flags_lbp",
    },
]


def run_tests() -> None:
    total = len(TESTS)
    passed = 0
    failed = 0

    print("================================================================")
    print(f"Router Edge-Case Testleri Başlıyor (Blok 3) (Toplam: {total})")
    print("================================================================")

    for t in TESTS:
        q_id: int = t["id"]
        q: str = t["q"]
        expected_mode: Optional[str] = t.get("expected_mode")
        expected_route: Optional[str] = t.get("expected_route")
        expected_routes_any = t.get("expected_routes_any")

        print("----------------------------------------------------------------")
        print(f"[Soru {q_id}] {q}")
        if expected_mode is not None:
            print(f"Beklenen mode     : {expected_mode}")
        if expected_route is not None:
            print(f"Beklenen route_id : {expected_route}")
        if expected_routes_any:
            print(f"Beklenen route_id (any) : {expected_routes_any}")

        try:
            resp = requests.post(
                BASE_URL,
                json={"query": q},
                timeout=10,
            )
        except Exception as e:
            print(f"❌ HATA: İstek atılamadı -> {e}")
            failed += 1
            continue

        if resp.status_code != 200:
            body_preview = resp.text[:200].replace("\n", " ")
            print(f"❌ HATA: HTTP {resp.status_code} - {body_preview}")
            failed += 1
            continue

        try:
            data = resp.json()
        except json.JSONDecodeError as e:
            print(f"❌ HATA: JSON parse edilemedi -> {e}")
            failed += 1
            continue

        mode = data.get("mode")
        route_obj = data.get("route") or {}
        if isinstance(route_obj, dict):
            got_route = route_obj.get("route_id")
        else:
            got_route = None

        print(f"Gelen mode         : {mode}")
        print(f"Gelen route_id     : {got_route}")

        ok = True

        # mode kontrolü
        if expected_mode is not None and mode != expected_mode:
            print("❌ mode EŞLEŞMEDİ!")
            ok = False

        # route_id kontrolü
        if expected_routes_any:
            if got_route not in expected_routes_any:
                print("❌ route_id EŞLEŞMEDİ (listede yok)!")
                ok = False
        else:
            if expected_route is None:
                # Hiç route beklenmiyorsa, gerçekten de olmamasını bekleriz
                if got_route is not None:
                    print("❌ route_id beklenmiyordu ama bir değer döndü!")
                    ok = False
            else:
                if got_route != expected_route:
                    print("❌ route_id EŞLEŞMEDİ!")
                    ok = False

        if ok:
            print("✅ Tam isabet.")
            passed += 1
        else:
            failed += 1

    print("================================================================")
    print(f"Toplam: {total} | Passed: {passed} | Failed: {failed}")
    print("================================================================")

    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
