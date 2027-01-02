# -*- coding: utf-8 -*-
"""Исправление атрибута «Тип» на значение справочника Ozon «Диван раскладной».

Запуск из папки ozon-builder: python fix_tip.py
Создаёт .bak_tip резервные копии, ничего не выгружает в Ozon, ключи не читает.
"""
import json
import os
import shutil

Q = chr(34)
EDITS = [
    ("ozon_builder.py",
     "{" + Q + "name" + Q + ": " + Q + "Тип" + Q + ", " + Q + "value" + Q + ": info[" + Q + "sofa_type" + Q + "]},",
     "{" + Q + "name" + Q + ": " + Q + "Тип" + Q + ", " + Q + "value" + Q + ": " + Q + "Диван раскладной" + Q + "},"),
    ("ozon_manual_import.py",
     "dict_raw(" + Q + "Тип" + Q + ") or " + Q + "Прямой диван" + Q,
     "dict_raw(" + Q + "Тип" + Q + ") or " + Q + "Диван раскладной" + Q),
    ("ozon_manual_import.py",
     "return {" + Q + "Тип" + Q + ": " + Q + "Прямой диван" + Q + "}",
     "return {" + Q + "Тип" + Q + ": " + Q + "Диван раскладной" + Q + "}"),
]

for fn, old, new in EDITS:
    if not os.path.isfile(fn):
        print("НЕТ ФАЙЛА:", fn)
        continue
    bak = fn + ".bak_tip"
    if not os.path.exists(bak):
        shutil.copyfile(fn, bak)
    txt = open(fn, encoding="utf-8").read()
    if old not in txt:
        print("НЕ НАЙДЕНО в", fn, ":", old[:80])
        continue
    open(fn, "w", encoding="utf-8", newline="\n").write(txt.replace(old, new))
    print("ИСПРАВЛЕНО:", fn)

p = os.path.join("output", "ozon_cards.json")
if os.path.isfile(p):
    bak = p + ".bak_tip"
    if not os.path.exists(bak):
        shutil.copyfile(p, bak)
    cards = json.load(open(p, encoding="utf-8"))
    is_list = isinstance(cards, list)
    items = cards if is_list else cards.get("items", [])
    n = 0
    for c in items:
        for a in c.get("attributes") or []:
            if isinstance(a, dict) and a.get("name") == "Тип":
                if a.get("value") != "Диван раскладной":
                    a["value"] = "Диван раскладной"
                    n += 1
    json.dump(cards, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("КАРТОЧКИ: исправлено атрибутов «Тип» =", n, "из", len(items))
