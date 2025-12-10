# postprocess.py
# Basit postprocess pipeline — şimdilik sadece temel temizlik yapıyor.
# İleride seninle birlikte gelişmiş formatlama / güvenlik filtreleri ekleriz.

def postprocess_output(raw_text: str, protocol_yaml: dict) -> str:
    """
    LLM çıktısını temizlemek için basit postprocess.
    - Baştaki ve sondaki boşlukları alır
    - Gereksiz tekrarları azaltır
    - Çok uzun cevapları kısaltmaz (şimdilik manuel format)
    """
    if not isinstance(raw_text, str):
        return ""

    cleaned = raw_text.strip()

    # Çift boşlukları temizle
    while "  " in cleaned:
        cleaned = cleaned.replace("  ", " ")

    # Protokol id'sini ek bilgide göster (debug amaçlı)
    proto_id = protocol_yaml.get("id", "unknown_protocol")
    cleaned += f"\n\n[postprocess-info: protocol={proto_id}]"

    return cleaned

