import json
import sys
from collections import defaultdict
from pathlib import Path

# ----------------------------
# Yardımcı fonksiyonlar
# ----------------------------

def normalize_kw(s: str) -> str:
    """Anahtar kelimeyi normalize et: boşlukları kırp, küçük harfe çevir."""
    return s.strip().lower()


def iter_routes(router_dict):
    """decision_router.json içindeki TÜM route'ları yield eder."""
    intents = router_dict.get("intents", {})
    for intent_name, intent_block in intents.items():
        routes = intent_block.get("routes", [])
        for route in routes:
            yield intent_name, route


# ----------------------------
# 1) Kısa kelime dedektörü
# ----------------------------

def find_short_keywords(all_keywords, max_len=3):
    """
    max_len karakterden kısa/eşit tüm anahtar kelimeleri bulur.
    Özellikle exclude_keywords için 1–3 harf çok riskli.
    """
    short_ones = [kw for kw in all_keywords if len(kw) <= max_len]
    return sorted(short_ones, key=len)


# ----------------------------
# 2) MUST vs EXCLUDE çarpışma dedektörü
# ----------------------------

def find_must_exclude_collisions(routes_info):
    """
    Aynı route içinde, MUST kelimesi EXCLUDE kelimesinin içinde geçiyor mu?
    Örn:
      MUST: "bacak"
      EXCLUDE: "bacagim ustunde"
    """
    collisions = []
    for info in routes_info:
        must_list = info["keywords_must_one"]
        excl_list = info["exclude_keywords"]
        for must_kw in must_list:
            for excl_kw in excl_list:
                if must_kw and must_kw in excl_kw and must_kw != excl_kw:
                    collisions.append(
                        (info["intent"], info["id"], must_kw, excl_kw)
                    )
    return collisions


# ----------------------------
# 3) Genel substring çarpışma dedektörü
# ----------------------------

def find_global_substring_collisions(all_keywords, min_len=3):
    """
    Bir anahtar kelimenin başka bir anahtar kelimenin içinde geçtiği durumları bulur.
    Örn:
      "el" -> "bel", "ameliyat", "geceleri" (bunu zaten yaşadık 🙂)
      "bacak" -> "bacaklarimda"
    """
    collisions = defaultdict(list)
    kws = list(sorted(all_keywords, key=len))
    for i, kw in enumerate(kws):
        if len(kw) < min_len:
            continue
        for j, other in enumerate(kws):
            if kw == other:
                continue
            if kw in other:
                collisions[kw].append(other)
    return collisions


# ----------------------------
# 4) Route bazlı keyword toplama
# ----------------------------

def collect_keywords_per_route(router_dict):
    """
    Her route için:
      - keywords_any
      - keywords_must_one
      - exclude_keywords
    listelerini toplar ve hem route bazında hem global set olarak döner.
    """
    routes_info = []
    global_keywords_any = set()
    global_keywords_must = set()
    global_keywords_excl = set()

    for intent_name, route in iter_routes(router_dict):
        route_id = route.get("id", "UNKNOWN_ID")

        any_list = [normalize_kw(x) for x in route.get("keywords_any", []) if isinstance(x, str)]
        must_list = [normalize_kw(x) for x in route.get("keywords_must_one", []) if isinstance(x, str)]
        excl_list = [normalize_kw(x) for x in route.get("exclude_keywords", []) if isinstance(x, str)]

        global_keywords_any.update(any_list)
        global_keywords_must.update(must_list)
        global_keywords_excl.update(excl_list)

        routes_info.append({
            "intent": intent_name,
            "id": route_id,
            "keywords_any": any_list,
            "keywords_must_one": must_list,
            "exclude_keywords": excl_list,
        })

    return routes_info, global_keywords_any, global_keywords_must, global_keywords_excl


# ----------------------------
# Ana çalışma fonksiyonu
# ----------------------------

def run_bug_scan(router_path: Path):
    print(f"🔍 decision_router.json analiz ediliyor: {router_path}\n")

    with router_path.open("r", encoding="utf-8") as f:
        router_dict = json.load(f)

    routes_info, g_any, g_must, g_excl = collect_keywords_per_route(router_dict)

    all_keywords = set()
    all_keywords.update(g_any)
    all_keywords.update(g_must)
    all_keywords.update(g_excl)

    # 1) Kısa kelimeler
    print("1️⃣ KISA ANAHTAR KELİMELER (≤ 3 karakter) – ÖZELLİKLE EXCLUDE İÇİN RİSKLİ:")
    short_kws = find_short_keywords(all_keywords, max_len=3)
    if not short_kws:
        print("  ✅ Kısa anahtar kelime bulunmadı.\n")
    else:
        for kw in short_kws:
            print(f"  ⚠ '{kw}'")
        print()

    # 2) MUST vs EXCLUDE çarpışmaları
    print("2️⃣ MUST ↔ EXCLUDE ÇARPIŞMALARI (AYNI ROUTE İÇİNDE):")
    me_collisions = find_must_exclude_collisions(routes_info)
    if not me_collisions:
        print("  ✅ MUST ve EXCLUDE arasında çarpışma tespit edilmedi.\n")
    else:
        for intent, route_id, must_kw, excl_kw in me_collisions:
            print(f"  ⚠ intent='{intent}', route='{route_id}': MUST='{must_kw}' EXCLUDE='{excl_kw}' içinde geçiyor.")
        print()

    # 3) Global substring çarpışmaları
    print("3️⃣ GLOBAL SUBSTRING ÇARPIŞMALARI (BİR KEYWORD BAŞKA BİR KEYWORD'ÜN İÇİNDE):")
    global_collisions = find_global_substring_collisions(all_keywords, min_len=3)
    if not global_collisions:
        print("  ✅ Anahtar kelimeler arasında substring çarpışması tespit edilmedi.\n")
    else:
        # Çok kalabalık olmasın diye, her kök için ilk 10 eşleşmeyi yazdıralım
        for base_kw, others in sorted(global_collisions.items(), key=lambda x: len(x[1]), reverse=True):
            print(f"  ⚠ '{base_kw}' kelimesi şu anahtar kelimelerin içinde geçiyor (ilk 10 gösteriliyor):")
            for o in others[:10]:
                print(f"     → {o}")
            if len(others) > 10:
                print(f"     ... +{len(others) - 10} tane daha")
            print()

    print("✅ Tarama tamamlandı.\n")
    print("Not:")
    print(" - Özellikle 1–3 harfli kelimeleri (örneğin 'el', 'kol') EXCLUDE listesinden çıkarmayı düşün.")
    print(" - MUST ↔ EXCLUDE çarpışmaları, route'un hiç tetiklenmemesine yol açabilir.")
    print(" - Global substring çarpışmalarını, klinik mantığı bozup bozmadığı açısından elle değerlendir.")


# ----------------------------
# Komut satırı girişi
# ----------------------------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Kullanım: python bug_scanner.py decision_router.json")
        sys.exit(1)

    router_path = Path(sys.argv[1])
    if not router_path.exists():
        print(f"HATA: Dosya bulunamadı: {router_path}")
        sys.exit(1)

    run_bug_scan(router_path)
