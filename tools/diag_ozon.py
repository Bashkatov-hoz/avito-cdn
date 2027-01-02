# -*- coding: utf-8 -*-
"""Диагностика Ozon Builder только на чтение: словарь «Тип» и совпадение имён фото.

Запуск из папки ozon-builder: python diag_ozon.py
Ничего не меняет, ключи и токены не читает.
"""
import json
import os

NEED = ("тип", "форма дивана", "ориентация")
FILTER = ("диван", "прям", "расклад", "углов", "универсал", "кушетк")


def show_attrs(path="ozon_attrs_cache.json"):
    print("=== СЛОВАРИ АТРИБУТОВ (только по диванам)")
    if not os.path.isfile(path):
        print("НЕТ ФАЙЛА:", path)
        return
    data = json.load(open(path, encoding="utf-8"))

    def emit(label, obj):
        vals = obj.get("values") if isinstance(obj, dict) else None
        if isinstance(vals, dict):
            items = list(vals.items())
        elif isinstance(vals, list):
            items = [(v.get("id", "?"), v.get("value", v)) if isinstance(v, dict)
                     else ("?", v) for v in vals]
        else:
            items = []
        hits = [(i, v) for i, v in items
                if any(w in str(v).lower() for w in FILTER)]
        if hits:
            aid = obj.get("id", "?") if isinstance(obj, dict) else "?"
            print(f"--- {label} | id={aid} | всего {len(items)}, по диванам {len(hits)}")
            for i, v in hits[:25]:
                print(f"    {i}: {v}")

    def walk(obj, trail=""):
        if isinstance(obj, dict):
            nm = str(obj.get("name") or obj.get("title") or "").strip()
            low = nm.lower()
            if any(low == w or low.startswith(w + " ") for w in NEED) or (
                    isinstance(trail, str) and any(trail.lower().endswith("/" + w) for w in NEED)):
                emit(trail + (" (" + nm + ")" if nm else ""), obj)
            for k, v in obj.items():
                walk(v, trail + "/" + str(k))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                walk(v, trail + f"[{i}]")
    walk(data)


def show_photos():
    cards_file = os.path.join("output", "ozon_cards.json")
    print("=== СОВПАДЕНИЕ ИМЁН ФОТО")
    if not os.path.isfile(cards_file):
        print("НЕТ ФАЙЛА:", cards_file)
        return
    cards = json.load(open(cards_file, encoding="utf-8"))
    if isinstance(cards, dict):
        cards = cards.get("items") or cards.get("cards") or list(cards.values())
    print("Карточек:", len(cards))
    for c in cards:
        if not isinstance(c, dict):
            continue
        oid = str(c.get("offer_id", "?"))
        lp = c.get("_local_photos") or []
        pdir = os.path.join("photos", oid)
        files = set(f for f in os.listdir(pdir) if f.lower().endswith(".jpg")) if os.path.isdir(pdir) else set()
        base_of = lambda x: os.path.basename(str(x).split("?")[0])
        missing = [base_of(x) for x in lp if base_of(x) not in files]
        extra = sorted(files - set(base_of(x) for x in lp))
        print(f"{oid:42} | _local={len(lp):2} файлов={len(files):2} совпало={len(lp)-len(missing):2}"
              f" | primary={'есть' if c.get('primary_image') else 'НЕТ'}")
        if missing:
            print("    НЕТ В ПАПКЕ:", ", ".join(missing[:3]))
        if extra:
            print("    НЕ В СПИСКЕ:", ", ".join(extra[:3]))


if __name__ == "__main__":
    show_attrs()
    show_photos()
