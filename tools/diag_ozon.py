# -*- coding: utf-8 -*-
"""Диагностика Ozon Builder только на чтение: словарь «Тип» и наличие фото.

Запуск из папки ozon-builder: python diag_ozon.py
Ничего не меняет, ключи и токены не читает.
"""
import json
import os
import sys

KEYS = ("тип", "форма дивана", "ориентация")


def show_attrs(path="ozon_attrs_cache.json"):
    if not os.path.isfile(path):
        print("НЕТ ФАЙЛА:", path)
        return
    data = json.load(open(path, encoding="utf-8"))
    print("=== АТРИБУТЫ:", path, "| корень:", type(data).__name__,
          list(data)[:12] if isinstance(data, dict) else len(data))

    found = []
    def walk(obj, trail=""):
        if isinstance(obj, dict):
            nm = str(obj.get("name") or obj.get("title") or "").lower()
            for k in obj:
                if isinstance(k, str) and any(w in k.lower() for w in KEYS):
                    found.append((trail + "/" + k, obj[k]))
            if any(w in nm for w in KEYS):
                found.append((trail + "/" + nm, obj))
            for k, v in obj.items():
                walk(v, trail + "/" + str(k))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                walk(v, trail + f"[{i}]")
    walk(data)
    seen = set()
    for label, val in found:
        s = json.dumps(val, ensure_ascii=False)
        if s in seen:
            continue
        seen.add(s)
        print("---", label)
        print(s[:2500])


def show_photos():
    cards_file = os.path.join("output", "ozon_cards.json")
    print("=== КАРТОЧКИ И ФОТО")
    if not os.path.isfile(cards_file):
        print("НЕТ ФАЙЛА:", cards_file)
        return
    cards = json.load(open(cards_file, encoding="utf-8"))
    if isinstance(cards, dict):
        cards = cards.get("items") or cards.get("cards") or list(cards.values())
    print("Карточек:", len(cards))
    with_photo, without = 0, []
    for c in cards:
        if not isinstance(c, dict):
            continue
        oid = c.get("offer_id", "?")
        lp = c.get("_local_photos") or []
        pdir = os.path.join("photos", str(oid))
        jpgs = [f for f in os.listdir(pdir) if f.lower().endswith(".jpg")] if os.path.isdir(pdir) else []
        ok = bool(lp or jpgs)
        with_photo += ok
        if not ok:
            without.append(oid)
        print(f"{oid:45} | _local_photos={len(lp):2} | photos/папка={len(jpgs):2} | "
              f"{'OK' if ok else 'НЕТ ФОТО'}")
    print(f"ИТОГО: с фото {with_photo}, без фото {len(without)}")


if __name__ == "__main__":
    show_attrs()
    show_photos()
