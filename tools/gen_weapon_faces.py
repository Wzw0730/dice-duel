#!/usr/bin/env python3
"""武器骰面重绘（24×24）—— 彩色底 + 黑色描边版

与角色骰（米白底 + 彩色细框）做明显区分：武器面整面涂成武器色，
外圈 1px 黑色描边；徽记保持 1px 黑描边 + 平涂 + 少量阴影，主体偏左上，
避开对局右下角的数值角标。

输出：
  assets/textures/face_weapon_<type>.png   —— 仅当 --apply 时写入（默认只出预览）
  preview_emblems/_weapon_sheet.png         —— 8× 放大
  preview_emblems/_weapon_battle.png        —— 3× + 数值角标遮挡检查
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFont

from gen_dice_emblems import (Cv, FACE, FONT, PREVIEW, TEX, tint,
                              BLUE, BLUE_D, BROWN_D, GOLD, GOLD_D, RED, RED_D,
                              RED_L, STEEL, STEEL_D, STEEL_L, WHITE)

# 底色 / 描边
BG = {
    "attack": RED,                      # (192, 57, 43)
    "shield": BLUE,                     # (52, 110, 176)
    "heal": (222, 168, 52),             # 与旧版黄框同色
}
BORDER = (20, 18, 20)                   # 黑色描边

# 右下角数值角标配色：[描边色, 文字色]（与底色强对比）
BADGE = {
    "attack": [(20, 18, 20), (255, 255, 255)],   # 红底 → 白字黑边
    "shield": [(20, 18, 20), (255, 255, 255)],   # 蓝底 → 白字黑边
    "heal": [(255, 255, 255), (42, 28, 18)],     # 黄底 → 深字白边
}

WEAPONS = [
    ("attack", "攻击", lambda: w_attack(), "6"),
    ("shield", "防御", lambda: w_shield(), "6"),
    ("heal", "治疗", lambda: w_heal(), "4"),
]


def colored_face(bg, cv):
    """整面涂色 + 1px 黑描边 + 内侧高光/暗边，再叠加徽记"""
    img = Image.new("RGBA", (FACE, FACE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((1, 1, 22, 22), fill=bg)
    d.rectangle((0, 0, 23, 23), outline=BORDER)
    for cx, cy in [(0, 0), (23, 0), (0, 23), (23, 23)]:   # 4px 圆角
        for dx in range(4):
            for dy in range(4):
                if dx + dy <= 3:
                    d.point((cx + (dx if cx == 0 else -dx),
                             cy + (dy if cy == 0 else -dy)), fill=(0, 0, 0, 0))
    hi, lo = tint(bg, 1.28), tint(bg, 0.72)
    for x in range(3, 21):
        d.point((x, 1), fill=hi)
        d.point((x, 22), fill=lo)
    for y in range(3, 21):
        d.point((1, y), fill=hi)
        d.point((22, y), fill=lo)
    for (x, y), c in cv.p.items():
        if 2 <= x <= 21 and 2 <= y <= 21:
            img.putpixel((x, y), c)
    return img


def w_attack():
    """攻击：单手阔剑（斜置，刃宽 3px；与角色骰剑士的交叉双剑区分）"""
    c = Cv()
    for x in range(7, 17):                       # 剑刃：上缘高光 / 中段 / 下缘暗部
        c.put(x, 19 - x, STEEL_L)
        c.put(x, 20 - x, STEEL)
        c.put(x, 21 - x, STEEL_D)
    c.put(17, 2, STEEL_L)                        # 剑尖
    for x, y in [(4, 10), (5, 11), (6, 12), (7, 13), (8, 14),      # 护手（2px 粗）
                 (4, 11), (5, 12), (6, 13), (7, 14), (8, 15)]:
        c.put(x, y, GOLD)
    c.put(4, 11, GOLD_D)
    c.put(8, 15, GOLD_D)
    for x, y in [(6, 14), (6, 15), (5, 15), (5, 16), (4, 16), (4, 17)]:   # 柄（深棕，红底上更清楚）
        c.put(x, y, BROWN_D)
    for x, y in [(3, 18), (2, 19), (3, 19), (2, 20)]:              # 配重球
        c.put(x, y, GOLD)
    c.put(3, 19, GOLD_D)
    c.outline(BORDER)
    return c


def w_shield():
    """防御：钢边鸢盾 + 蓝十字（白底盾面，蓝底上才立得住；与盾卫的金边蓝盾区分）"""
    c = Cv()
    rows = [(3, 5, 14), (4, 4, 15), (5, 4, 15), (6, 4, 15), (7, 4, 15),
            (8, 4, 15), (9, 4, 15), (10, 4, 15), (11, 4, 15),
            (12, 5, 14), (13, 5, 14), (14, 6, 13), (15, 6, 13),
            (16, 7, 12), (17, 8, 11), (18, 9, 10), (19, 9, 10)]
    shape = set()
    for y, a, b in rows:
        c.rect(a, y, b, y, WHITE)
        shape.update((x, y) for x in range(a, b + 1))
    for (x, y) in shape:                         # 钢边：左上亮、右下暗
        if any((x + dx, y + dy) not in shape
               for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            if (x - 1, y) not in shape or (x, y - 1) not in shape:
                c.put(x, y, STEEL_L)
            elif (x + 1, y) not in shape or (x, y + 1) not in shape:
                c.put(x, y, STEEL_D)
            else:
                c.put(x, y, STEEL)
    for (x, y) in shape:                         # 盾面右下淡淡一层暗部
        if (x + 1, y) in shape and (x, y + 1) in shape and \
                ((x + 2, y) not in shape or (x, y + 2) not in shape):
            c.put(x, y, (226, 222, 212))
    c.rect(9, 5, 10, 15, BLUE_D)                 # 蓝十字
    c.rect(6, 8, 13, 9, BLUE_D)
    c.outline(BORDER)
    return c


def w_heal():
    """治疗：红心 + 白十字（黄底上红心对比足够）"""
    c = Cv()
    rows = [(4, 5, 8), (4, 12, 15),
            (5, 4, 9), (5, 11, 16),
            (6, 4, 16), (7, 4, 16), (8, 4, 16), (9, 4, 16),
            (10, 5, 15), (11, 5, 15),
            (12, 6, 14), (13, 6, 14),
            (14, 7, 13), (15, 7, 13),
            (16, 8, 12), (17, 9, 11), (18, 10, 10)]
    for y, a, b in rows:
        c.rect(a, y, b, y, RED)
    for x, y in [(5, 6), (6, 5), (6, 6), (7, 5)]:                # 左上高光
        c.put(x, y, RED_L)
    for y, a, b in rows:                                        # 右下暗部
        if y >= 9:
            c.put(b, y, RED_D)
        if y >= 14:
            c.put(b - 1, y, RED_D)
    c.rect(9, 7, 11, 13, WHITE)                  # 白十字（3px 粗，7px 长）
    c.rect(7, 9, 13, 11, WHITE)
    c.outline(BORDER)
    return c


def sheet(items, path, scale, badge=False):
    font = ImageFont.truetype(FONT, 16)
    bfont = ImageFont.truetype(FONT, 9 * scale)
    pad = 14
    cw = ch = FACE * scale
    img = Image.new("RGBA", (len(items) * (cw + pad) + pad, ch + 50 + pad),
                    (74, 48, 28, 255))
    d = ImageDraw.Draw(img)
    for i, (wid, name, fn, val) in enumerate(items):
        x = pad + i * (cw + pad)
        y = pad
        im = colored_face(BG[wid], fn()).resize((cw, ch), Image.NEAREST)
        img.paste(im, (x, y), im)
        if badge:   # 模拟对局右下角数值角标（新配色）
            stroke, fg = BADGE[wid]
            tw = d.textlength(val, font=bfont)
            d.text((x + cw - 1 - tw, y + ch - 1 - 9 * scale), val, font=bfont,
                   fill=fg, stroke_width=max(2, scale), stroke_fill=stroke)
        tw = d.textlength(name, font=font)
        d.text((x + (cw - tw) / 2, y + ch + 8), name, font=font, fill=(246, 236, 213))
    img.save(path)


def main():
    apply = "--apply" in sys.argv
    os.makedirs(PREVIEW, exist_ok=True)
    for wid, _name, fn, _val in WEAPONS:
        im = colored_face(BG[wid], fn())
        if apply:
            im.save(os.path.join(TEX, "face_weapon_%s.png" % wid))
        else:
            im.save(os.path.join(PREVIEW, "face_weapon_%s.png" % wid))
    sheet(WEAPONS, os.path.join(PREVIEW, "_weapon_sheet.png"), 8)
    sheet(WEAPONS, os.path.join(PREVIEW, "_weapon_battle.png"), 3, badge=True)
    print("done (%s)" % ("已写入 assets/textures" if apply else "仅预览"))


if __name__ == "__main__":
    main()
