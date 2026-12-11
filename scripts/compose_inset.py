#!/usr/bin/env python3
"""把原始照片原样贴进线稿图的角落，保证照片零改动。

用法：
  python3 compose_inset.py --line 线稿.png --photo 原图.jpg --out 成品.png \
      --corner lt --width-pct 26 --clear

要点：照片只做裁切与圆角遮罩，不缩放内容以外的任何处理（不改色、不加滤镜、
不重绘）。--clear 先把角落涂抹成白色，用来盖掉模型自己画进去的嵌图。
"""
import argparse
import sys

from PIL import Image, ImageDraw


def rounded_mask(size, radius, scale=4):
    """带抗锯齿的圆角矩形遮罩。"""
    w, h = size
    m = Image.new("L", (w * scale, h * scale), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle(
        (0, 0, w * scale - 1, h * scale - 1), radius=radius * scale, fill=255
    )
    return m.resize((w, h), Image.LANCZOS)


def paper_color(img):
    """取纸面主色：缩小后取出现次数最多的颜色，避免涂白块与纸底有色差。"""
    small = img.resize((48, 48), Image.LANCZOS)
    counts = small.getcolors(48 * 48)
    return max(counts, key=lambda c: c[0])[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--line", required=True, help="线稿底图（角落最好留白）")
    ap.add_argument("--photo", required=True, help="要贴进去的原始照片")
    ap.add_argument("--out", required=True)
    ap.add_argument("--corner", default="lt", choices=["lt", "lb", "rt", "rb"])
    ap.add_argument("--width-pct", type=float, default=26.0, help="照片占画幅宽度百分比")
    ap.add_argument("--radius-pct", type=float, default=13.0, help="圆角半径占照片短边百分比")
    ap.add_argument("--margin-pct", type=float, default=4.0, help="距画幅边距百分比")
    ap.add_argument("--clear", action="store_true", help="先把角落涂白，盖掉原有嵌图")
    ap.add_argument(
        "--clear-pct",
        type=float,
        default=0.0,
        help="涂抹区域宽度占画幅百分比；0 表示自动取 width-pct+14（要盖旧嵌图时调大，如 42）",
    )
    args = ap.parse_args()

    base = Image.open(args.line).convert("RGB")
    photo = Image.open(args.photo).convert("RGB")
    W, H = base.size

    pw = max(1, round(W * args.width_pct / 100))
    ph = max(1, round(pw * photo.height / photo.width))
    # 只做等比裁切，保证不拉伸
    if ph > H * 0.6:
        ph = round(H * 0.6)
        pw = max(1, round(ph * photo.width / photo.height))
    margin = round(W * args.margin_pct / 100)

    left = margin if args.corner in ("lt", "lb") else W - margin - pw
    top = margin if args.corner in ("lt", "rt") else H - margin - ph

    paper = paper_color(base) if args.clear else None
    if args.clear:
        cw = round(W * (args.clear_pct or (args.width_pct + 14)) / 100)
        ch = round(cw * photo.height / photo.width)
        cx = 0 if args.corner in ("lt", "lb") else W - cw
        cy = 0 if args.corner in ("lt", "rt") else H - ch
        ImageDraw.Draw(base).rectangle((cx, cy, cx + cw, cy + ch), fill=paper)

    radius = max(1, round(min(pw, ph) * args.radius_pct / 100))
    thumb = photo.resize((pw, ph), Image.LANCZOS)
    base.paste(thumb, (left, top), rounded_mask((pw, ph), radius))
    base.save(args.out)
    print(f"ok -> {args.out}  photo {pw}x{ph} @ ({left},{top})  radius={radius}  corner={args.corner}")


if __name__ == "__main__":
    sys.exit(main())