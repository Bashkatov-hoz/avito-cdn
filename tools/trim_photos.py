# -*- coding: utf-8 -*-
"""Оставить в карточке только каталожные фото (до блока «Характеристики»).

Запуск из папки ozon-builder:
    python trim_photos.py                 # первая карточка с лишними фото
    python trim_photos.py <offer_id>      # конкретная карточка

Каталожные фото: 01-fabric-akcii.jpg, 02-model-01.jpg ... 07-model-06.jpg
(имена с числовым префиксом 01-09 и -fabric-akcii / -model-NN).
Остальные (интерьерные / доп. фото) убираются из images и _local_photos.
Делает резерв output/ozon_cards.json -> output/ozon_cards.json.bak_photos.
Не трогает цены, остатки, артикулы и файлы на диске/CDN.
"""
import json
import os
import re
import sys

CARDS = os.path.join("output", "ozon_cards.json")
CATALOG = re.compile(r"^(?:0[1-9])-(?:fabric-akcii|model-\d\d)\.jpg$", re.I)


def is_catalog(value):
    if not value:
        return False
    return bool(CATALOG.match(os.path.basename(str(value).split("?")[0].split("/")[-1])))


def main():
    cards = json.load(open(CARDS, encoding="utf-8"))
    is_list = isinstance(cards, list)
    items = cards if is_list else cards.get("items", [])
    oid = sys.argv[1] if len(sys.argv) > 1 else (items[0]["offer_id"] if items else "")
    match = [c for c in items if c.get("offer_id") == oid]
    if not match:
        sys.exit("Нет карточки с offer_id=" + oid)
    card = match[0]
    for key in ("images", "_local_photos"):
        vals = card.get(key) or []
        keep = [v for v in vals if is_catalog(v)]
        removed = [v for v in vals if not is_catalog(v)]
        if key == "images":
            print("ОСТАВЛЕНО:", len(keep), "/", len(vals))
            for v in keep:
                print("  +", os.path.basename(str(v)))
            for v in removed:
                print("  -", os.path.basename(str(v)))
        card[key] = keep
    imgs = card.get("images") or []
    if imgs and isinstance(imgs[0], str) and imgs[0].startswith("http"):
        card["primary_image"] = imgs[0]
    bak = CARDS + ".bak_photos"
    if not os.path.exists(bak):
        with open(bak, "w", encoding="utf-8") as f:
            json.dump(cards, f, ensure_ascii=False, indent=2)
    with open(CARDS, "w", encoding="utf-8") as f:
        json.dump(cards, f, ensure_ascii=False, indent=2)
    print("OFFER:", oid)
    print("PRIMARY:", card.get("primary_image"))
    print("IMAGES:", len(imgs))
    print("BACKUP:", bak)


if __name__ == "__main__":
    main()
