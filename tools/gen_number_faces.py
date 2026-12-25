#!/usr/bin/env python3
"""数字骰面重绘（24×24）

与角色骰/武器骰同一套画法。旧版 pip 只有 2×2，在对局 44px 显示下不够明显；
新版普通点 4×4 实心方点（面积 4 倍），数字 1 用一个 10×10 红色大圆点。

输出：
  assets/textures/face_num_<n>.png   —— 仅当 --apply 时写入（默认只出预览）
  preview_emblems/_num_sheet.png      —— 8× 放大
  preview_emblems/_num_battle.png     —— 3×（对局显示尺寸）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFont

import gen_dice_emblems as G
from gen_dice_emblems import Cv, compose, FACE, FONT, PREVIEW, TEX, RED

# 数字面沿用黑框（与现有素材一致）
G.FRAME["black"] = (32, 26, 22)
PIP = (32, 26, 22)

# 3×3 网格：点占 4×4（cx-2..cx+1），取 6/12/18 使点间距 2px、四周留白各 2px
GRID = {
    1: [(12, 12)],
    2: [(6, 6), (18, 18)],
    3: [(6, 6), (12, 12), (18, 18)],
    4: [(6, 6), (18, 6), (6, 18), (18, 18)],
    5: [(6, 6), (18, 6), (12, 12), (6, 18), (18, 18)],
    6: [(6, 6), (18, 6), (6, 12), (18, 12), (6, 18), (18, 18)],
}


def pip(c, cx, cy):
    """普通点：4×4 实心方点（旧版 2×2，面积 4 倍）"""
    c.rect(cx - 2, cy - 2, cx + 1, cy + 1, PIP)


def big_pip(c):
    """数字 1：10×10 大圆点（红色，与攻击色一致）"""
    c.ellipse(7, 7, 16, 16, RED)


def num_face(n):
    c = Cv()
    if n == 1:
        big_pip(c)
    else:
        for (cx, cy) in GRID[n]:
            pip(c, cx, cy)
    return c


def sheet(path, scale):
    font = ImageFont.truetype(FONT, 16)
    pad = 14
    cw = ch = FACE * scale
    img = Image.new("RGBA", (6 * (cw + pad) + pad, ch + 50 + pad), (74, 48, 28, 255))
    d = ImageDraw.Draw(img)
    for i in range(6):
        n = i + 1
        x = pad + i * (cw + pad)
        y = pad
        im = compose("black", num_face(n)).resize((cw, ch), Image.NEAREST)
        img.paste(im, (x, y), im)
        tw = d.textlength(str(n), font=font)
        d.text((x + (cw - tw) / 2, y + ch + 8), str(n), font=font, fill=(246, 236, 213))
    img.save(path)


def main():
    apply = "--apply" in sys.argv
    os.makedirs(PREVIEW, exist_ok=True)
    for n in range(1, 7):
        im = compose("black", num_face(n))
        if apply:
            im.save(os.path.join(TEX, "face_num_%d.png" % n))
        else:
            im.save(os.path.join(PREVIEW, "face_num_%d.png" % n))
    sheet(os.path.join(PREVIEW, "_num_sheet.png"), 8)
    sheet(os.path.join(PREVIEW, "_num_battle.png"), 3)
    print("done (%s)" % ("已写入 assets/textures" if apply else "仅预览"))


if __name__ == "__main__":
    main()
