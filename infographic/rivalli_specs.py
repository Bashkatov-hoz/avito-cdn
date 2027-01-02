# -*- coding: utf-8 -*-
"""Парсер характеристик моделей с сайта производителя Rivalli.

Работает на ПК с установленными requests, BeautifulSoup и (при 500 от requests)
Playwright + Chromium. Никаких ключей и токенов не требует.

Примеры:
    python rivalli_specs.py --all --out ozon_infographic_specs.json
    python rivalli_specs.py --url "https://rivalli.ru/catalog/divany/pryamye-divany/atletiko/" \
        --key atletiko --out ozon_infographic_specs.json
"""
import argparse
import json
import os
import re
import sys

MODELS = {
    "atletiko": "https://rivalli.ru/catalog/divany/pryamye-divany/atletiko/",
    "elvis": "https://rivalli.ru/catalog/divany/pryamye-divany/elvis/",
    "mayya": "https://rivalli.ru/catalog/divany/kushetki/mayya/",
    "kolrado": "https://www.rivalli.ru/catalog/divany/kolorado/",
}

LABELS = (
    "Тип", "Механизм", "Каркас", "Спальное место ШхД", "Спальное место ШхД, см",
    "Матрас", "Высота матраса, см", "Съемный чехол", "Ширина спального места, см",
)


def fetch_html(url):
    try:
        import requests
        r = requests.get(url, timeout=25, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        if r.status_code == 200 and len(r.text) > 2000:
            r.encoding = r.apparent_encoding or "utf-8"
            return r.text
        print("requests:", r.status_code, "— пробуем Playwright", file=sys.stderr)
    except ImportError:
        print("requests не найден — пробуем Playwright", file=sys.stderr)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=45000)
        html = page.content()
        browser.close()
        return html


def clean(text):
    return re.sub(r"\s+", " ", (text or "").replace("\xa0", " ")).strip()


def parse_html(html, url, key):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    lines = [clean(x) for x in soup.get_text("\n").splitlines()]
    lines = [x for x in lines if x]
    h1 = soup.find("h1")
    model = clean(h1.get_text(" ")) if h1 else key.title()
    start = next((i for i, x in enumerate(lines) if x.lower() == "характеристики"), 0)
    tail = lines[start:start + 140]

    props = {}
    for i, line in enumerate(tail):
        if line in LABELS and i + 1 < len(tail):
            val = tail[i + 1]
            if val not in LABELS and len(val) < 120:
                props.setdefault(line, val)

    mech = props.get("Механизм", "")
    sleep = (props.get("Спальное место ШхД") or props.get("Спальное место ШхД, см") or "")
    mattress_raw = props.get("Матрас", "")
    mattress_h = props.get("Высота матраса, см", "")
    frame = props.get("Каркас", "")
    mh = re.search(r"(\d+)", mattress_h)
    mattress = re.sub(r"\s*\(.*?\)", "", mattress_raw).strip() or mattress_raw
    if "SF 2.0" not in mattress and "TS" not in mattress and mh:
        mattress += " " + mh.group(1) + " см"

    # Короткие фактические преимущества для блока снизу (без длинных предложений)
    load = ""
    m_load = re.search(r"нагрузка[^\d]{0,30}(\d{2,3})\s*кг", " ".join(lines[:start]), re.I)
    if m_load:
        load = m_load.group(1) + " кг"
    bullets = []
    if sleep:
        bullets.append("Спальное место " + sleep.replace(" ", "") + " см")
    if mattress:
        bullets.append("Матрас " + mattress)
    if any("независим" in ln.lower() for ln in lines[:start]):
        bullets.append("Независимые пружины")
    if frame and load:
        bullets.append("Прочный каркас, до " + load)
    elif frame:
        bullets.append("Прочный каркас: " + frame.title())
    if props.get("Съемный чехол", "").lower().startswith("да"):
        bullets.append("Съемный чехол")
    bullets = bullets[:4]
    sleep_disp = re.sub(r"[хxX×]", " x ", sleep).strip()
    if sleep_disp and "см" not in sleep_disp:
        sleep_disp += " см"

    badge = "ДЛЯ ЕЖЕДНЕВНОГО СНА" if any(
        "ежеднев" in ln.lower() or "каждоднев" in ln.lower()
        for ln in lines[:start]) else "ПРОЧНЫЙ КАРКАС"
    spec = {
        "line": ("КУШЕТКА" if "Кушетка" in props.get("Тип", "") else "ДИВАН-КРОВАТЬ"),
        "model": model.upper(),
        "mechanism": mech.upper(),
        "sleep": sleep_disp,
        "mattress": mattress.upper(),
        "frame": frame.upper(),
        "badge": badge,
        "bullets": bullets,
        "source": url,
    }
    return {k: v for k, v in spec.items() if v}


def main():
    ap = argparse.ArgumentParser(description="Характеристики моделей Rivalli для инфографики")
    ap.add_argument("--url", help="URL страницы модели")
    ap.add_argument("--key", help="ключ модели (по умолчанию из имени URL)")
    ap.add_argument("--out", default="ozon_infographic_specs.json")
    ap.add_argument("--all", action="store_true", help="обновить все известные модели")
    args = ap.parse_args()
    if not args.all and not args.url:
        ap.error("нужен --url или --all")

    specs = {}
    if os.path.isfile(args.out):
        with open(args.out, encoding="utf-8") as f:
            specs = json.load(f)

    todo = MODELS.items() if args.all else [(args.key or args.url.rstrip("/").split("/")[-1], args.url)]
    for key, url in todo:
        html = fetch_html(url)
        spec = parse_html(html, url, key)
        specs[key] = spec
        print(key, "->", spec.get("model"), "|", spec.get("mechanism"),
              "|", spec.get("sleep"), "|", spec.get("mattress"))

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(specs, f, ensure_ascii=False, indent=2)
    print("OK:", args.out)


if __name__ == "__main__":
    main()
