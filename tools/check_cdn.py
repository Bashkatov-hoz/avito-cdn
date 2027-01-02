#!/usr/bin/env python3
"""Проверка CDN-репозитория фото (avito-cdn).

Только стандартная библиотека, без зависимостей. Запуск из корня репозитория:

    python tools/check_cdn.py

Проверяет:
  - каждое фото — JPEG, размер 900x1200;
  - нумерация файлов в папке товара непрерывна (01, 02, ...);
  - первое фото — ткань акции (01-fabric / 01_fabric);
  - дубли по SHA-256 (информационно: рендеры модели общие для всех тканей);
  - смесь имён с "_" и "-" (старые имена не переименовывать массово!);
  - наличие *.xlsx в корне (устаревшие выгрузки Авито — предупреждение);
  - свежесть manifest.json (если есть).

Код возврата: 0 — ошибок нет, 1 — есть ошибки (предупреждения не влияют).
"""
import hashlib
import json
import pathlib
import struct
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
PHOTOS = ROOT / "photos"
EXPECTED = (900, 1200)


def jpeg_size(path: pathlib.Path):
    data = path.read_bytes()[:100_000]
    i = 2
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h = struct.unpack(">H", data[i + 5:i + 7])[0]
            w = struct.unpack(">H", data[i + 7:i + 9])[0]
            return w, h
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD9:
            i += 2
            continue
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        i += 2 + length
    return None


def main() -> int:
    errors, warnings = [], []
    if not PHOTOS.is_dir():
        print("ERROR: нет папки photos/")
        return 1

    by_hash = defaultdict(list)
    total = 0
    underscore = hyphen = 0

    for offer in sorted(p for p in PHOTOS.iterdir() if p.is_dir()):
        files = sorted(f for f in offer.iterdir() if f.suffix.lower() == ".jpg")
        total += len(files)
        if not files:
            errors.append(f"{offer.name}: папка пуста")
            continue
        # нумерация
        nums = []
        for f in files:
            try:
                nums.append(int(f.name.split("_")[0].split("-")[0]))
            except ValueError:
                errors.append(f"{offer.name}/{f.name}: не начинается с номера")
        if nums != list(range(1, len(nums) + 1)):
            errors.append(f"{offer.name}: разрыв нумерации {nums}")
        # первое фото — ткань
        if "fabric" not in files[0].name:
            warnings.append(f"{offer.name}: первое фото не ткань: {files[0].name}")
        for f in files:
            data = f.read_bytes()
            if data[:3] != b"\xff\xd8\xff":
                errors.append(f"{offer.name}/{f.name}: не JPEG")
                continue
            size = jpeg_size(f)
            if size != EXPECTED:
                errors.append(f"{offer.name}/{f.name}: размер {size}, нужен {EXPECTED}")
            by_hash[hashlib.sha256(data).hexdigest()].append(f"{offer.name}/{f.name}")
            if "_" in f.name:
                underscore += 1
            else:
                hyphen += 1

    dup_groups = {h: v for h, v in by_hash.items() if len(v) > 1}
    dup_extra = sum(len(v) - 1 for v in dup_groups.values())

    # *.xlsx в корне — устаревшие выгрузки, не должны лежать в публичном CDN
    for x in sorted(ROOT.glob("*.xlsx")):
        warnings.append(f"{x.name}: XLSX в публичном репозитории — проверить и убрать")

    # свежесть манифеста
    manifest = ROOT / "manifest.json"
    if manifest.exists():
        try:
            m = json.loads(manifest.read_text(encoding="utf-8"))
            if m.get("totals", {}).get("files") != total:
                warnings.append(
                    f"manifest.json устарел: файлов {m.get('totals', {}).get('files')}, "
                    f"на диске {total} — пересоздать"
                )
        except Exception as e:  # noqa: BLE001
            errors.append(f"manifest.json не читается: {e}")
    else:
        warnings.append("manifest.json отсутствует")

    offers = sum(1 for p in PHOTOS.iterdir() if p.is_dir())
    print(f"Товаров (папок): {offers}")
    print(f"Файлов: {total} (уникальных по SHA-256: {len(by_hash)})")
    print(f"Дубли: групп {len(dup_groups)}, лишних копий {dup_extra} "
          f"(рендеры модели общие для тканей одной модели — ожидаемо)")
    print(f"Имена: с '_' — {underscore}, только с '-' — {hyphen} "
          f"(старые с '_' массово не переименовывать!)")
    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    print("OK" if not errors else f"Ошибок: {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
