# tests/debug_router_dump.py

from query import load_router, route_intent_and_protocol, normalize_text, BASE_DIR


def main():
    print("=== BASE_DIR ===")
    print(BASE_DIR)
    print()

    router = load_router()
    print("=== Router top-level keys ===")
    print(router.keys(), "\n")

    intents = router.get("intents", {})
    print("=== Intent keys ===")
    print(intents.keys(), "\n")

    # TRIAGE
    triage_cfg = intents.get("triage", {})
    print("=== TRIAGE routes raw ===")
    print(triage_cfg.get("routes"), "\n")

    # PROGRAM
    program_cfg = intents.get("program", {})
    print("=== PROGRAM routes count ===")
    print(len(program_cfg.get("routes", [])), "\n")

    # INFO
    info_cfg = intents.get("info", {})
    print("=== INFO routes raw ===")
    print(info_cfg.get("routes"), "\n")

    # Örnek triage cümlesi
    text = "Son günlerde idrarımı tutamıyorum, iki bacağımda da güçsüzlük var, belim de ağrıyor."
    norm = normalize_text(text)
    print("=== Örnek triage cümlesi ===")
    print("orijinal :", text)
    print("normalize:", norm)

    if triage_cfg.get("routes"):
        first_route = triage_cfg["routes"][0]
        kws_any = [normalize_text(kw) for kw in first_route.get("keywords_any", [])]
        print("\nİlk triage route id:", first_route.get("id"))
        print("keywords_any (normalize):", kws_any)

        hit = any(kw in norm for kw in kws_any)
        print("Bu cümle triage keywords_any ile eşleşiyor mu? ->", hit)

    # route_intent_and_protocol çıktısı
    print("\n=== route_intent_and_protocol çıktısı ===")
    print(route_intent_and_protocol(text))


if __name__ == "__main__":
    main()
