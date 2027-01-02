# -*- coding: utf-8 -*-
"""Только чтение: кнопки приложения и дубли в output/ozon_cards.json. Ключи не печатает."""
import collections
import hashlib
import json
import os
import re

src = open("ozon_builder.py", encoding="utf-8").read()
print("BUILDER_BYTES:", len(src.encode("utf-8")),
      "SHA256:", hashlib.sha256(src.encode("utf-8")).hexdigest()[:12])
all_text = list(dict.fromkeys(re.findall(r'text=["\']([^"\']+)["\']', src)))
print("ALL_TEXTS:", len(all_text))
for t in all_text:
    if re.search(r"ozon|загруз|выгруз|публик|создать|отправ|карточ|сохран|фото", t, re.I):
        print("  TEXT:", t)
print("GEOMETRY:", re.findall(r'geometry\(["\']([^"\']+)["\']\)', src))

p = os.path.join("output", "ozon_cards.json")
if not os.path.isfile(p):
    print("NO_CARDS_FILE")
else:
    cs = json.load(open(p, encoding="utf-8"))
    cs = cs if isinstance(cs, list) else cs.get("items", [])
    print("CARDS:", len(cs))
    ids = [str(c.get("offer_id") or c.get("article") or "") for c in cs]
    print("DUP_KEYS:", {k: v for k, v in collections.Counter(ids).items() if v > 1})
    names = [str(c.get("name") or "") for c in cs]
    print("DUP_NAMES:", {k: v for k, v in collections.Counter(names).items() if v > 1 and k})
    for i, c in enumerate(cs):
        print(" ", i + 1, c.get("offer_id"), "|", str(c.get("name") or "")[:70])
