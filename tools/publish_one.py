# -*- coding: utf-8 -*-
"""Публикация фото ОДНОГО товара из output/ozon_cards.json через cdn_sync.

Запуск из папки ozon-builder:
    python publish_one.py                 # первая карточка
    python publish_one.py <offer_id>      # конкретная карточка

Если целевая папка в C:\AvitoBot\cdn неотслеженная (??), переносит ТОЛЬКО её
в C:\AvitoBot\backup-<offer_id> вне Git, затем вызывает cdn_sync.prepare([card]).
Не использует git add photos, массовый restore или force push. Ключи не печатает.
"""
import json
import os
import shutil
import subprocess
import sys

CDN = r"C:\AvitoBot\cdn"
CARDS = os.path.join("output", "ozon_cards.json")


def status(rel):
    return subprocess.run(
        ["git", "-C", CDN, "status", "--porcelain", "--untracked-files=all", "--", rel],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    ).stdout.strip()


def main():
    cards = json.load(open(CARDS, encoding="utf-8"))
    is_list = isinstance(cards, list)
    items = cards if is_list else cards.get("items", [])
    oid = sys.argv[1] if len(sys.argv) > 1 else (items[0]["offer_id"] if items else "")
    match = [c for c in items if c.get("offer_id") == oid]
    if not match:
        sys.exit("Нет карточки с offer_id=" + oid)
    card = match[0]
    rel = "photos/" + oid
    target = os.path.join(CDN, "photos", oid)
    st = status(rel)
    if st:
        bak = r"C:\AvitoBot\backup-" + oid
        if os.path.isdir(bak):
            shutil.rmtree(bak)
        if os.path.isdir(target):
            shutil.move(target, bak)
            print("РЕЗЕРВ:", bak)
        st2 = status(rel)
        if st2:
            sys.exit("В CDN остались изменения в " + rel + ":\n" + st2[:1500])
    else:
        print("Целевая папка чистая:", rel)
    cdn_sync = __import__("cdn_sync")
    cdn_sync.prepare([card])
    with open(CARDS, "w", encoding="utf-8") as f:
        json.dump(cards, f, ensure_ascii=False, indent=2)
    print("OFFER:", oid)
    print("PRIMARY:", card.get("primary_image"))
    print("IMAGES:", len(card.get("images") or []))


if __name__ == "__main__":
    main()
