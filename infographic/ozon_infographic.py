# -*- coding: utf-8 -*-
"""Генератор маркетинговой инфографики для дополнительного фото Ozon (900x1200).

Данные по модели берутся из ozon_infographic_specs.json (источник — rivalli.ru).
Оформление повторяет эталонную карточку: крупный заголовок, бейджи с тенями,
круглые иконки, блок фактических преимуществ. Цены/остатки/артикул не меняет.
"""
import argparse
import json
import os
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, S = 900, 1200, 2
NAVY = (10, 54, 88, 255)
NAVY_DARK = (7, 38, 64, 255)
BLUE = (38, 132, 214, 255)
BLUE_LIGHT = (224, 240, 252, 255)
WHITE = (255, 255, 255, 255)

FONTS_BOLD = (
    r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
FONTS_REG = (
    r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


def font(size, bold=True):
    for path in (FONTS_BOLD if bold else FONTS_REG):
        if os.path.isfile(path):
            return ImageFont.truetype(path, int(size * S))
    return ImageFont.load_default()


def cover(img, w=W * S, h=H * S):
    sw, sh = img.size
    k = max(w / sw, h / sh)
    img = img.resize((round(sw * k), round(sh * k)), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h)).convert("RGBA")


def shadow(layer, kind, bbox, blur=12, dy=7, alpha=85):
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    b = [v * S for v in bbox]
    b[1] += dy * S
    b[3] += dy * S
    col = (4, 24, 42, alpha)
    if kind == "ellipse":
        d.ellipse(b, fill=col)
    else:
        d.rounded_rectangle(b, radius=int(kind * S), fill=col)
    sh = sh.filter(ImageFilter.GaussianBlur(blur * S))
    layer.alpha_composite(sh)


def text_center(draw, box, lines, fnt, fill, spacing=4, stroke=0, stroke_fill=None):
    x0, y0, x1, y1 = box
    widths, heights = [], []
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


def icon(draw, kind, cx, cy, r, color, lw=None):
    lw = lw or max(2, int(r / 12))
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


def circle_badge(layer, cx, cy, radius, title_lines, icon_kind, fsize=22):
    shadow(layer, "ellipse", (cx - radius, cy - radius, cx + radius, cy + radius),
           blur=13, dy=8, alpha=95)
    d = ImageDraw.Draw(layer)
    x, y, r = cx * S, cy * S, radius * S
    d.ellipse((x - r, y - r, x + r, y + r), fill=WHITE, outline=NAVY, width=3 * S)
    # внутренняя тонкая голубая рамка
    d.ellipse((x - r + 8 * S, y - r + 8 * S, x + r - 8 * S, y + r - 8 * S),
              outline=BLUE_LIGHT, width=2 * S)
    text_center(d, (x - r + 14 * S, y - r + 16 * S, x + r - 14 * S, y + r // 2 + 10 * S),
                title_lines, font(fsize if len(title_lines) < 3 else fsize - 2, True),
                NAVY, spacing=3)
    icon(d, icon_kind, x, y + r // 2 + r // 7, r // 4, BLUE)


def rect_badge(layer, box, lines, icon_kind):
    shadow(layer, 16, box, blur=12, dy=7, alpha=95)
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = [v * S for v in box]
    d.rounded_rectangle((x0, y0, x1, y1), radius=16 * S, fill=NAVY)
    cy = (y0 + y1) // 2
    d.ellipse((x0 + 22 * S, cy - 26 * S, x0 + 74 * S, cy + 26 * S),
              outline=WHITE, width=2 * S)
    icon(d, icon_kind, x0 + 48 * S, cy, 17 * S, WHITE, lw=2 * S)
    tx = x0 + 92 * S
    d.text((tx, y0 + 16 * S), lines[0], font=font(18, True), fill=WHITE)
    if len(lines) > 1 and lines[1]:
        d.text((tx, y0 + 43 * S), lines[1], font=font(29, True), fill=WHITE)


def pill_badge(layer, box, label, icon_kind):
    shadow(layer, 34, box, blur=10, dy=5, alpha=75)
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = [v * S for v in box]
    d.rounded_rectangle((x0, y0, x1, y1), radius=(y1 - y0) // 2,
                        fill=WHITE, outline=(214, 230, 244, 255), width=2 * S)
    cy = (y0 + y1) // 2
    d.ellipse((x0 + 14 * S, cy - 22 * S, x0 + 58 * S, cy + 22 * S), fill=BLUE_LIGHT)
    icon(d, icon_kind, x0 + 36 * S, cy, 14 * S, BLUE, lw=2 * S)
    text_center(d, (x0 + 68 * S, y0, x1 - 12 * S, y1), [label], font(17, True), NAVY)


def studio_backdrop(base):
    """Мягкий световой градиент поверх студийного белого фона (без затемнения дивана)."""
    grad = Image.new("RGBA", (1, H * S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(H * S):
        t = y / (H * S)
        if t < 0.45:
            a = int(48 * (1 - t / 0.45))
            col = (212, 232, 248, a)
        else:
            a = int(42 * ((t - 0.45) / 0.55))
            col = (226, 236, 246, a)
        gd.point((0, y), fill=col)
    return Image.alpha_composite(base, grad.resize(base.size))


def cutout_sofa(img):
    """Вырезать студийный фон (почти белый, связанный с краями), оставить диван с тенью."""
    from collections import deque
    sw, sh = 450, 600
    small = img.convert("RGB").resize((sw, sh), Image.LANCZOS)
    px = small.load()
    seen = bytearray(sw * sh)
    q = deque()
    for x in range(sw):
        for y in (0, sh - 1):
            i = y * sw + x
            r, g, b = px[x, y]
            if not seen[i] and r > 228 and g > 228 and b > 228:
                seen[i] = 1; q.append(i)
    for y in range(sh):
        for x in (0, sw - 1):
            i = y * sw + x
            r, g, b = px[x, y]
            if not seen[i] and r > 228 and g > 228 and b > 228:
                seen[i] = 1; q.append(i)
    while q:
        i = q.popleft()
        x, y = i % sw, i // sw
        for j, nx, ny in ((i - 1 if x > 0 else -1, x - 1, y),
                          (i + 1 if x < sw - 1 else -1, x + 1, y),
                          (i - sw if y > 0 else -1, x, y - 1),
                          (i + sw if y < sh - 1 else -1, x, y + 1)):
            if j >= 0 and not seen[j]:
                r, g, b = px[nx, ny]
                if r > 228 and g > 228 and b > 228:
                    seen[j] = 1; q.append(j)
    mask = Image.new("L", (sw, sh), 255)
    mp = mask.load()
    for i, flag in enumerate(seen):
        if flag:
            mp[i % sw, i // sw] = 0
    mask = mask.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.5))
    mask = mask.resize(img.size, Image.BILINEAR)
    # Убрать светлый ореол студийной тени под ножками
    mp = mask.load()
    fade_top, fade_bot = int(img.height * 0.665), int(img.height * 0.69)
    for yy in range(fade_top, img.height):
        k = max(0.0, 1.0 - (yy - fade_top) / max(1, fade_bot - fade_top))
        for xx in range(img.width):
            mp[xx, yy] = int(mp[xx, yy] * k)
    out = img.convert("RGBA")
    out.putalpha(mask)
    return out


def interior_backdrop(size):
    """Синтетический интерьерный фон: светлая стена, тёплый пол с плавным переходом."""
    wall_top, wall_bot = (224, 231, 238), (242, 240, 236)
    floor_top, floor_bot = (232, 221, 205), (206, 189, 168)
    h0, h1 = size[1] * 0.62, size[1] * 0.74
    bg = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(bg)
    for yy in range(size[1]):
        if yy < h0:
            t = yy / h0
            c = [int(wall_top[i] + (wall_bot[i] - wall_top[i]) * t) for i in range(3)]
        elif yy < h1:
            t = (yy - h0) / (h1 - h0)
            t = t * t * (3 - 2 * t)
            c = [int(wall_bot[i] + (floor_top[i] - wall_bot[i]) * t) for i in range(3)]
        else:
            t = (yy - h1) / (size[1] - h1)
            c = [int(floor_top[i] + (floor_bot[i] - floor_top[i]) * t) for i in range(3)]
        d.line((0, yy, size[0], yy), fill=(*c, 255))
    # Лёгкие линии паркета
    for yy in range(int(h1), size[1], 58 * S):
        d.line((0, yy, size[0], yy), fill=(150, 128, 104, 28), width=S)
    glow = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((-size[0] // 3, -size[1] // 4,
                                  size[0], size[1] // 2), fill=(255, 252, 244, 60))
    return Image.alpha_composite(bg, glow.filter(ImageFilter.GaussianBlur(70 * S)))


def render(photo_path, spec, out_path, bg_mode="studio"):
    photo = cover(Image.open(photo_path))
    if bg_mode == "interior":
        base = interior_backdrop(photo.size)
        # Мягкая тень под диваном
        sh = Image.new("RGBA", photo.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((230 * S, 790 * S, 680 * S, 860 * S),
                                   fill=(38, 26, 20, 75))
        base = Image.alpha_composite(base, sh.filter(ImageFilter.GaussianBlur(22 * S)))
        base = Image.alpha_composite(base, cutout_sofa(photo))
    else:
        base = studio_backdrop(photo)
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # Заголовок с мягкой тенью
    line = spec.get("line", "ДИВАН-КРОВАТЬ").upper()
    model = spec.get("model", "").upper()
    f_line, f_model = font(46, True), font(84, True)
    bl = d.textbbox((0, 0), line, font=f_line)
    pw, ph = bl[2] - bl[0] + 60 * S, bl[3] - bl[1] + 28 * S
    px, py = (W * S - pw) // 2, 42 * S
    shadow(layer, 18, (px / S, py / S, (px + pw) / S, (py + ph) / S),
           blur=10, dy=5, alpha=70)
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((px, py, px + pw, py + ph), radius=18 * S, fill=NAVY)
    text_center(d, (px, py, px + pw, py + ph), [line], f_line, WHITE)
    if model:
        sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        text_center(ImageDraw.Draw(sh), (0, 116 * S, W * S, 220 * S), [model],
                    f_model, (4, 26, 46, 110), stroke=5, stroke_fill=(4, 26, 46, 110))
        layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5 * S)))
        d = ImageDraw.Draw(layer)
        text_center(d, (0, 112 * S, W * S, 216 * S), [model], f_model, NAVY,
                    stroke=5, stroke_fill=WHITE)

    mech = spec.get("mechanism")
    if mech:
        circle_badge(layer, 150, 455, 118, ["МЕХАНИЗМ", mech.upper()], "sofa", 23)
    sleep = spec.get("sleep")
    if sleep:
        rect_badge(layer, (465, 352, 868, 448), ["СПАЛЬНОЕ МЕСТО", sleep], "bed")
    mattress = spec.get("mattress")
    if mattress:
        parts = mattress.upper().split(" ", 1)
        lines = ["МАТРАС"] + ([parts[0], parts[1]] if len(parts) > 1 else [parts[0]])
        circle_badge(layer, 718, 695, 126, lines, "mattress", 22)

    frame = spec.get("frame")
    badge = spec.get("badge")
    if frame and badge:
        pill_badge(layer, (70, 852, 435, 922), frame.upper(), "shield")
        pill_badge(layer, (455, 852, 868, 922), badge.upper(), "moon")
    elif frame:
        pill_badge(layer, (70, 852, 520, 922), frame.upper(), "shield")
    elif badge:
        pill_badge(layer, (70, 852, 620, 922), badge.upper(), "moon")

    bullets = spec.get("bullets") or []
    if bullets:
        box = (70, 950, 620, 950 + 40 * len(bullets) + 26)
        shadow(layer, 18, box, blur=12, dy=7, alpha=90)
        d = ImageDraw.Draw(layer)
        x0, y0, x1, y1 = [v * S for v in box]
        d.rounded_rectangle((x0, y0, x1, y1), radius=18 * S, fill=NAVY)
        f = font(23, False)
        for i, btxt in enumerate(bullets[:5]):
            yy = y0 + (22 + i * 40) * S
            d.ellipse((x0 + 22 * S, yy + 9 * S, x0 + 30 * S, yy + 17 * S), fill=BLUE)
            d.text((x0 + 44 * S, yy), btxt, font=f, fill=WHITE)

    out = Image.alpha_composite(base, layer).convert("RGB")
    out = out.resize((W, H), Image.LANCZOS)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    out.save(out_path, "JPEG", quality=93, subsampling=0)
    return out_path


def model_key(offer_id, specs):
    oid = (offer_id or "").lower()
    if oid in specs:
        return oid
    matches = [k for k in specs if oid.startswith(k.lower())]
    return max(matches, key=len) if matches else None


def load_specs(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser(description="Инфографика для дополнительного фото Ozon")
    ap.add_argument("--specs", default="ozon_infographic_specs.json")
    ap.add_argument("--model", help="ключ модели в specs")
    ap.add_argument("--photo", help="исходное фото")
    ap.add_argument("--out", help="куда сохранить JPG")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--sleep", help="переопределить размер спального места")
    ap.add_argument("--bg", choices=("studio", "interior"), default="studio",
                    help="фон: светлый студийный или мягкий интерьерный")
    args = ap.parse_args()
    specs = load_specs(args.specs)
    if args.list:
        for k, v in specs.items():
            print(k, "->", v.get("model", ""), "|", v.get("mechanism", ""), "|", v.get("sleep", ""))
        return
    if not args.photo or not args.out:
        ap.error("нужны --photo и --out (или --list)")
    spec = specs.get(args.model) if args.model else None
    if spec is None:
        key = model_key(os.path.basename(os.path.dirname(args.photo)), specs)
        spec = specs.get(key) if key else None
    if spec is None:
        sys.exit("Нет характеристик: задайте --model или добавьте ключ в specs")
    spec = dict(spec)
    if args.sleep:
        spec["sleep"] = args.sleep
    print("OK:", render(args.photo, spec, args.out, args.bg))


if __name__ == "__main__":
    main()
