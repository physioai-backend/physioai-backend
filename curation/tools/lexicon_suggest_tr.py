#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
lexicon_suggest_tr.py

Amaç:
  - lexicon_tr.yaml içindeki kategorileri okuyup
  - Seçtiğin kategorileri birleştirerek
    router.json için hazır "keywords_any" / "exclude_keywords" listesi üretmek.

Kullanım örnekleri (PowerShell / CMD):

  # 1) Sadece bel lokasyonu + ekstansiyonla rahatlayan ifadeler
  python lexicon_suggest_tr.py ^
    --lexicon "..\\lexicon\\lexicon_tr.yaml" ^
    --cats "locations.lumbar" "behavior_patterns.better_extension"

  # 2) Kanal darlığı paterni: nörojenik kladikasyo + bacak + zaman
  python lexicon_suggest_tr.py ^
    --lexicon "..\\lexicon\\lexicon_tr.yaml" ^
    --cats "locations.lumbar" "locations.leg" "behavior_patterns.neurogenic_claudication"

Çıktı:
  - JSON formatında:
    {
      "keywords_any": [...],
      "keywords_must_one": [...],
      "exclude_keywords": [...]
    }

Sen hangisini istiyorsan onu alıp router JSON’a yapıştıracaksın.
"""

import argparse
import json
from pathlib import Path

import yaml


def load_lexicon(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_by_path(d: dict, path: str):
    """
    "locations.lumbar" -> d["locations"]["lumbar"]
    "behavior_patterns.worse_flexion" -> d["behavior_patterns"]["worse_flexion"]
    """
    cur = d
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            raise KeyError(f"Path not found in lexicon: {path} (stuck at '{part}')")
        cur = cur[part]
    return cur


def flatten_list(value):
    """
    value:
      - liste ise: düzleştir
      - dict ise: içindeki tüm listeleri toplayıp düzleştir
    """
    collected = []

    if isinstance(value, list):
        for v in value:
            if isinstance(v, list):
                collected.extend(v)
            else:
                collected.append(v)

    elif isinstance(value, dict):
        for v in value.values():
            if isinstance(v, list):
                collected.extend(v)
            elif isinstance(v, dict):
                collected.extend(flatten_list(v))

    else:
        # tek string vs ise
        collected.append(value)

    # tekrarları kaldır, sırayı koru
    seen = set()
    unique = []
    for item in collected:
        if isinstance(item, str):
            item = item.strip()
        if not item:
            continue
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return unique


def build_keywords_any(lexicon: dict, category_paths):
    merged = []
    for path in category_paths:
        value = get_by_path(lexicon, path)
        merged.extend(flatten_list(value))
    # tekrarları temizle
    seen = set()
    result = []
    for item in merged:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def main():
    parser = argparse.ArgumentParser(description="Lexicon tabanlı keyword önerici (TR).")
    parser.add_argument(
        "--lexicon",
        type=str,
        required=True,
        help="lexicon_tr.yaml dosya yolu",
    )
    parser.add_argument(
        "--cats",
        type=str,
        nargs="+",
        required=True,
        help=(
            "Kullanılacak kategori path'leri. "
            "Örnek: locations.lumbar behavior_patterns.better_extension"
        ),
    )
    parser.add_argument(
        "--as",
        dest="field_type",
        choices=["any", "must", "exclude"],
        default="any",
        help="Bu çıktı hangi alan için kullanılacak? any / must / exclude (sadece etiket bilgi için).",
    )

    args = parser.parse_args()

    lexicon_path = Path(args.lexicon)
    if not lexicon_path.exists():
        raise SystemExit(f"Lexicon dosyası bulunamadı: {lexicon_path}")

    lexicon = load_lexicon(lexicon_path)

    keywords = build_keywords_any(lexicon, args.cats)

    # Çıktıyı JSON snippet olarak verelim:
    if args.field_type == "any":
        out = {"keywords_any": keywords}
    elif args.field_type == "must":
        out = {"keywords_must_one": keywords}
    else:
        out = {"exclude_keywords": keywords}

    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
