# -*- coding: utf-8 -*-
"""Генератор инфографики для карточек Ozon (дополнительное фото 900x1200).

Использование в ozon-builder:
    python ozon_infographic.py --specs ozon_infographic_specs.json --list
    python ozon_infographic.py --specs ozon_infographic_specs.json --model kolrado \
        --photo "photos\\<offer_id>\\01-fabric-akcii.jpg" --out "photos\\<offer_id>\\09-infografika.jpg"

Характеристики берутся из JSON по ключу модели (префикс offer_id).
Никаких ключей/токенов не требует, цены/остатки/артикул не меняет.
"""
import argparse
import json
import os
import sys
from PIL import Image, ImageDraw, ImageFont

W, H, S = 900, 1200, 2          # итог 900x1200, рендер 2x для сглаживания
NAVY = (12, 56, 92, 255)
BLUE = (46, 134, 222, 255)
WHITE = (255, 255, 255, 255)
DARK = (10, 42, 70, 255)

FONT_CANDIDATES_BOLD = (
    r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
FONT_CANDIDATES_REG = (
    r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


def font(size, bold=True):
    for path in (FONT_CANDIDATES_BOLD if bold else FONT_CANDIDATES_REG):
        if os.path.isfile(path):
            return ImageFont.truetype(path, size * S)
    return ImageFont.load_default()


def cover(img, w=W * S, h=H * S):
    """Вписать фото с заполнением кадра (center crop), без искажения."""
    sw, sh = img.size
    scale = max(w / sw, h / sh)
    img = img.resize((round(sw * scale), round(sh * scale)), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h)).convert("RGBA")


def text_center(draw, box, lines, fnt, fill, spacing=6, stroke=0, stroke_fill=None):
    x0, y0, x1, y1 = box
    heights = []
    widths = []
    for ln in lines:
        b = draw.textbbox((0, 0), ln, font=fnt, stroke_width=stroke)
        widths.append(b[2] - b[0])
        heights.append(b[3] - b[1])
    total = sum(heights) + spacing * S * (len(lines) - 1)
    y = y0 + (y1 - y0 - total) // 2
    for ln, wd, ht in zip(lines, widths, heights):
        x = x0 + (x1 - x0 - wd) // 2
        draw.text((x, y), ln, font=fnt, fill=fill, stroke_width=stroke,
                  stroke_fill=stroke_fill)
        y += ht + spacing * S


def icon(draw, kind, cx, cy, r, color):
    """Простые контурные иконки в стиле скриншота."""
    lw = max(2, r // 14)
    box = [cx - r, cy - r, cx + r, cy + r]
    if kind == "sofa":
        draw.rounded_rectangle((cx - r, cy - r // 6, cx + r, cy + r * 2 // 3),
                               radius=r // 5, outline=color, width=lw)
        draw.rounded_rectangle((cx - r, cy - r // 2, cx - r // 2, cy + r // 2),
                               radius=r // 5, outline=color, width=lw)
        draw.rounded_rectangle((cx + r // 2, cy - r // 2, cx + r, cy + r // 2),
                               radius=r // 5, outline=color, width=lw)
    elif kind == "bed":
        draw.rounded_rectangle((cx - r, cy - r // 3, cx + r, cy + r // 2),
                               radius=r // 6, outline=color, width=lw)
        draw.line((cx - r, cy + r // 2, cx - r, cy + r * 3 // 4), fill=color, width=lw)
        draw.line((cx + r, cy + r // 2, cx + r, cy + r * 3 // 4), fill=color, width=lw)
        draw.arc((cx - r, cy - r, cx - r // 4, cy + r // 3), 180, 270, fill=color, width=lw)
    elif kind == "mattress":
        for k in range(3):
            dy = -r // 2 + k * r // 2
            draw.rounded_rectangle((cx - r, cy + dy, cx + r, cy + dy + r // 3),
                                   radius=r // 7, outline=color, width=lw)
    elif kind == "shield":
        draw.polygon([(cx, cy - r), (cx + r * 4 // 5, cy - r // 2),
                      (cx + r * 2 // 3, cy + r // 2), (cx, cy + r),
                      (cx - r * 2 // 3, cy + r // 2), (cx - r * 4 // 5, cy - r // 2)],
                     outline=color, width=lw)
        draw.line((cx - r // 3, cy, cx - r // 10, cy + r // 4, cx + r // 3, cy - r // 4),
                  fill=color, width=lw, joint="curve")
    elif kind == "moon":
        draw.arc((cx - r, cy - r, cx + r, cy + r), 40, 320, fill=color, width=lw)
        draw.arc((cx - r // 8, cy - r // 2, cx + r * 3 // 4, cy + r // 4), 100, 260,
                 fill=color, width=lw)
    elif kind == "spring":
        for k in range(4):
            y = cy - r // 2 + k * r // 3
            draw.arc((cx - r // 2, y, cx + r // 2, y + r // 3), 0, 180, fill=color, width=lw)
    return box


def circle_badge(layer, cx, cy, radius, title_lines, icon_kind):
    d = ImageDraw.Draw(layer)
    r = radius * S
    x, y = cx * S, cy * S
    d.ellipse((x - r, y - r, x + r, y + r), fill=WHITE, outline=NAVY, width=4 * S)
    text_center(d, (x - r + 10 * S, y - r + 8 * S, x + r - 10 * S, y + r // 2),
                title_lines, font(20 if len(title_lines) < 3 else 18, True), NAVY, spacing=2)
    icon(d, icon_kind, x, y + r // 2 + r // 6, r // 4, BLUE)


def rect_badge(layer, box, lines, icon_kind, big_last=True, dark=True):
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = [v * S for v in box]
    d.rounded_rectangle((x0, y0, x1, y1), radius=14 * S,
                        fill=NAVY if dark else WHITE)
    fg = WHITE if dark else NAVY
    padding = (y1 - y0) // 5
    icon(d, icon_kind, x0 + 52 * S, (y0 + y1) // 2, 22 * S, fg)
    tx0 = x0 + 90 * S
    f1 = font(19, True)
    f2 = font(27, True)
    d.text((tx0, y0 + padding), lines[0], font=f1, fill=fg)
    if len(lines) > 1 and lines[1]:
        b = d.textbbox((0, 0), lines[1], font=f2)
        d.text((tx0 + max(0, (x1 - tx0 - (b[2] - b[0])) // 3),
                y0 + padding + 28 * S), lines[1], font=f2, fill=fg)


def pill_badge(layer, box, label, icon_kind):
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = [v * S for v in box]
    d.rounded_rectangle((x0, y0, x1, y1), radius=(y1 - y0) // 2,
                        fill=WHITE, outline=NAVY, width=2 * S)
    icon(d, icon_kind, x0 + 36 * S, (y0 + y1) // 2, 17 * S, BLUE)
    text_center(d, (x0 + 62 * S, y0, x1 - 10 * S, y1), [label], font(17, True), NAVY)


def render(photo_path, spec, out_path):
    base = cover(Image.open(photo_path))
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # Лёгкое затемнение сверху и снизу для читаемости текста
    for y in range(0, 220 * S):
        a = int(35 * (1 - y / (220 * S)))
        d.line((0, y, W * S, y), fill=(6, 30, 50, a))
    for y in range(H * S - 200 * S, H * S):
        a = int(30 * (y - (H * S - 200 * S)) / (200 * S))
        d.line((0, y, W * S, y), fill=(6, 30, 50, a))

    # Заголовок
    line = spec.get("line", "ДИВАН-КРОВАТЬ").upper()
    model = spec.get("model", "").upper()
    f_line, f_model = font(48, True), font(80, True)
    bl = d.textbbox((0, 0), line, font=f_line)
    pw = bl[2] - bl[0] + 56 * S
    ph = bl[3] - bl[1] + 28 * S
    px = (W * S - pw) // 2
    d.rounded_rectangle((px, 44 * S, px + pw, 44 * S + ph), radius=18 * S, fill=NAVY)
    text_center(d, (px, 44 * S, px + pw, 44 * S + ph), [line], f_line, WHITE)
    if model:
        text_center(d, (0, 112 * S, W * S, 210 * S), [model], f_model, NAVY,
                    stroke=3, stroke_fill=WHITE)

    # Бейджи: круг слева (механизм), прямоугольник справа (спальное место),
    # круг справа ниже (матрас), два пилюля, блок преимуществ снизу.
    mech = spec.get("mechanism")
    if mech:
        circle_badge(layer, 138, 462, 112, ["МЕХАНИЗМ", mech.upper()], "sofa")
    sleep = spec.get("sleep")
    if sleep:
        rect_badge(layer, (470, 365, 870, 448), ["СПАЛЬНОЕ МЕСТО", sleep], "bed")
    mattress = spec.get("mattress")
    if mattress:
        parts = mattress.upper().split(" ", 1)
        lines = ["МАТРАС"] + ([parts[0], parts[1]] if len(parts) > 1 else [parts[0]])
        circle_badge(layer, 720, 700, 124, lines, "mattress")

    frame = spec.get("frame")
    badge = spec.get("badge")
    if frame and badge:
        pill_badge(layer, (80, 865, 430, 928), frame.upper(), "shield")
        pill_badge(layer, (448, 865, 870, 928), badge.upper(), "moon")
    elif frame:
        pill_badge(layer, (80, 865, 500, 928), frame.upper(), "shield")
    elif badge:
        pill_badge(layer, (80, 865, 600, 928), badge.upper(), "moon")

    bullets = spec.get("bullets") or []
    if bullets:
        x0, y0, x1, y1 = 80 * S, 955 * S, 570 * S, (955 + 34 * len(bullets) + 30) * S
        d.rounded_rectangle((x0, y0, x1, y1), radius=16 * S, fill=NAVY)
        f = font(22, False)
        for i, btxt in enumerate(bullets[:5]):
            d.text((x0 + 26 * S, y0 + (22 + i * 34) * S), btxt, font=f, fill=WHITE)

    out = Image.alpha_composite(base, layer).convert("RGB")
    out = out.resize((W, H), Image.LANCZOS)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    out.save(out_path, "JPEG", quality=93, subsampling=0)
    return out_path


def model_key(offer_id, specs):
    oid = (offer_id or "").lower()
    if oid in specs:
        return oid
    matches = [k for k in specs if oid.startswith(k.lower() + "-") or oid.startswith(k.lower())]
    return max(matches, key=len) if matches else None


def load_specs(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser(description="Инфографика для дополнительного фото Ozon")
    ap.add_argument("--specs", default="ozon_infographic_specs.json")
    ap.add_argument("--model", help="ключ модели в specs (по умолчанию: все)")
    ap.add_argument("--photo", help="исходное фото (для одного товара)")
    ap.add_argument("--out", help="куда сохранить JPG (для одного товара)")
    ap.add_argument("--list", action="store_true", help="показать загруженные модели")
    ap.add_argument("--sleep", help="переопределить размер спального места, напр. '159x207 см'")
    args = ap.parse_args()

    specs = load_specs(args.specs)
    if args.list:
        for k, v in specs.items():
            print(k, "->", v.get("model", ""), "|", v.get("mechanism", ""),
                  "|", v.get("sleep", ""))
        return
    if not args.photo or not args.out:
        ap.error("нужны --photo и --out (или --list)")
    spec = specs.get(args.model) if args.model else None
    if spec is None:
        key = model_key(os.path.basename(os.path.dirname(args.photo)), specs)
        spec = specs.get(key) if key else None
    if spec is None:
        sys.exit("Нет характеристик для модели: задайте --model или добавьте ключ в specs")
    spec = dict(spec)
    if args.sleep:
        spec["sleep"] = args.sleep
    print("OK:", render(args.photo, spec, args.out))


if __name__ == "__main__":
    main()
