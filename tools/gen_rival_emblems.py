#!/usr/bin/env python3
"""对手骰徽记重绘（24×24）—— 与玩家 12 颗同一套画法

1px 深棕黑描边 + 平涂 + 少量明暗；主体偏左上，避开对局右下角的倍率角标。
保留各骰原有辨识特征：呆呆鸟圆头大嘴 / 小盾牌圆盾盾脐 / 奶苗双叶新芽 /
红鬃马头飘鬃 / 铁壁砖墙 / 白鸽衔枝 / 爆炎八芒爆星 / 龙鳞叠弧 / 福运方孔铜钱。

输出：
  assets/textures/face_char_<id>.png   —— 仅当 --apply 时写入（默认只出预览）
  preview_emblems/_rival_sheet.png      —— 8× 放大
  preview_emblems/_rival_battle.png     —— 3× + 倍率角标遮挡检查
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFont

from gen_dice_emblems import (Cv, compose, FACE, FONT, PREVIEW, TEX, tint,
                              BLACK, BLUE, BLUE_D, BLUE_L, BROWN, BROWN_D, BROWN_L,
                              GOLD, GOLD_D, GOLD_L, GREEN, ORANGE, ORANGE_D, ORANGE_L,
                              RED, RED_D, RED_L, STEEL, STEEL_D, STEEL_L, WHITE)

GREEN_L = tint(GREEN, 1.3)
GREEN_D = tint(GREEN, 0.7)
CREAM = (250, 247, 238)          # 骰面底色（铜钱方孔透出它）


def r_bird():
    """呆呆鸟：圆头 + 大嘴"""
    c = Cv()
    c.rect(8, 2, 9, 4, RED_D)                 # 头顶冠羽
    c.put(10, 3, RED_D)
    c.rrect(4, 4, 15, 16, 4, RED)             # 圆头
    c.rect(6, 5, 10, 5, RED_L)                # 头顶高光
    c.rect(6, 7, 8, 9, WHITE)                 # 左眼
    c.rect(7, 8, 8, 9, BLACK)
    c.rect(11, 7, 13, 9, WHITE)               # 右眼
    c.rect(12, 8, 13, 9, BLACK)
    c.rect(7, 11, 13, 13, GOLD)               # 大嘴（上喙）
    c.rect(8, 14, 12, 15, GOLD_D)             # 下喙
    c.put(8, 11, GOLD_L)                      # 喙高光
    c.put(7, 13, ORANGE_D)                    # 嘴角
    c.put(13, 13, ORANGE_D)
    c.outline()
    return c


def r_shield_s():
    """小盾牌：圆盾 + 金盾脐（蓝色外圈，与鸢盾类区分）"""
    c = Cv()
    c.ellipse(3, 3, 17, 17, BLUE)              # 蓝色外圈
    c.ellipse(5, 5, 15, 15, WHITE)             # 白色盾面
    c.ellipse(7, 7, 13, 13, GOLD)              # 金盾脐
    for (x, y) in list(c.p):                   # 外圈：左上亮、右下暗
        if c.p[(x, y)] != BLUE:
            continue
        d = (x - 10) + (y - 10)
        if d < -4:
            c.put(x, y, BLUE_L)
        elif d > 4:
            c.put(x, y, BLUE_D)
    for (x, y) in list(c.p):                   # 盾面右下淡暗，增加体积
        if c.p[(x, y)] != WHITE:
            continue
        if (x + 1, y) not in c.p or (x, y + 1) not in c.p:
            continue
        if (x + 2, y) not in c.p or (x, y + 2) not in c.p:
            c.put(x, y, STEEL_L)
    c.rect(8, 8, 10, 8, GOLD_L)                # 盾脐高光
    c.rect(8, 8, 8, 10, GOLD_L)
    c.rect(11, 12, 12, 12, GOLD_D)             # 盾脐暗部
    c.rect(12, 11, 12, 12, GOLD_D)
    c.outline()
    return c


def r_sprout():
    """奶苗：双叶新芽 + 土面"""
    c = Cv()
    c.rect(9, 9, 10, 16, GREEN)               # 茎
    c.rect(9, 13, 10, 16, GREEN_D)            # 茎下段暗部
    c.ellipse(3, 5, 10, 10, GREEN)            # 左叶
    c.rect(5, 6, 8, 6, GREEN_L)               # 左叶高光
    c.ellipse(10, 4, 17, 9, GREEN_L)          # 右叶（更亮）
    c.rect(12, 5, 15, 5, tint(GREEN_L, 1.15))
    c.rect(5, 16, 14, 18, BROWN)              # 土面
    c.rect(5, 18, 14, 18, BROWN_D)
    c.put(7, 16, BROWN_L)
    c.put(11, 16, BROWN_L)
    c.outline()
    return c


def r_mane():
    """红鬃：马头 + 飘鬃（面朝左下）"""
    c = Cv()
    c.rect(11, 3, 12, 6, BROWN)                # 耳
    c.put(11, 4, BROWN_L)
    c.rect(8, 6, 13, 9, BROWN)                 # 额头
    c.rect(9, 7, 11, 7, BROWN_L)               # 额头高光
    c.rect(6, 9, 13, 12, BROWN)                # 脸颊
    c.rect(3, 12, 9, 15, BROWN)                # 吻部
    c.rect(3, 15, 7, 15, BROWN_D)              # 吻部底缘
    c.rect(12, 9, 16, 17, BROWN)               # 颈
    c.rect(16, 10, 16, 17, BROWN_D)            # 颈后缘暗部
    c.rect(13, 4, 15, 6, RED)                  # 鬃毛（耳后 → 沿颈后缘飘）
    c.rect(14, 6, 17, 9, RED)
    c.rect(17, 9, 18, 14, RED)
    c.rect(17, 13, 19, 17, RED_D)
    c.put(14, 5, RED_L)
    c.put(15, 7, RED_L)
    c.put(17, 10, RED_L)
    c.rect(8, 9, 9, 10, BLACK)                 # 眼
    c.put(8, 9, WHITE)
    c.rect(4, 13, 5, 13, BROWN_D)              # 鼻孔
    c.outline()
    return c


def r_wall():
    """铁壁：砖墙（三行错缝）"""
    c = Cv()
    c.rect(3, 3, 16, 16, STEEL)               # 墙体
    for y in (3, 8, 13):                      # 每行砖上缘高光
        c.rect(3, y, 16, y, STEEL_L)
    c.rect(3, 7, 16, 7, STEEL_D)              # 横灰缝
    c.rect(3, 12, 16, 12, STEEL_D)
    c.rect(9, 4, 9, 6, STEEL_D)               # 竖灰缝（错缝）
    c.rect(6, 9, 6, 11, STEEL_D)
    c.rect(12, 9, 12, 11, STEEL_D)
    c.rect(9, 14, 9, 16, STEEL_D)
    c.rect(16, 4, 16, 6, STEEL_D)             # 右缘暗边
    c.rect(16, 9, 16, 11, STEEL_D)
    c.rect(16, 14, 16, 16, STEEL_D)
    c.rect(3, 16, 16, 16, STEEL_D)            # 底缘暗边
    c.outline()
    return c


def r_dove():
    """白鸽：衔枝（面朝右）"""
    c = Cv()
    c.rrect(4, 8, 13, 14, 3, WHITE)            # 身
    c.rect(5, 14, 12, 14, STEEL_L)             # 腹下暗部
    c.rrect(11, 4, 16, 9, 2, WHITE)            # 头
    c.rect(6, 8, 11, 12, STEEL_L)              # 翅
    c.rect(7, 9, 10, 9, WHITE)                 # 翅上缘高光
    c.rect(7, 11, 10, 11, STEEL)               # 羽片分隔
    c.rect(2, 9, 4, 12, WHITE)                 # 尾
    c.put(17, 6, GOLD)                         # 喙
    c.put(17, 7, GOLD_D)
    c.rect(13, 6, 13, 7, BLACK)                # 眼
    c.rect(17, 9, 20, 9, GREEN)                # 衔枝（从喙下伸出）
    c.put(18, 8, GREEN)
    c.put(19, 10, GREEN)
    c.put(16, 10, GREEN_L)
    c.outline()
    return c


def r_burst():
    """爆炎：八芒爆星 + 白热爆心"""
    c = Cv()

    def star(cx, cy, r_out, r_in, n, col):
        pts = []
        for i in range(n * 2):
            r = r_out if i % 2 == 0 else r_in
            a = math.pi * i / n - math.pi / 2
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        c.poly(pts, col)

    star(10, 10, 8.5, 4.2, 8, ORANGE)         # 外层橙
    star(10, 10, 6.0, 3.0, 8, GOLD_L)         # 中层黄
    c.ellipse(8, 8, 12, 12, WHITE)            # 白热爆心
    c.outline()
    return c


def r_scales():
    """龙鳞：鳞片叠弧（上排压住下排）"""
    c = Cv()
    RIM = tint(BLUE_D, 0.55)                   # 深色鳞缘，保证每片分得开

    def scale(x0, y0, w=6, h=6):
        t = Cv()
        t.ellipse(x0, y0, x0 + w - 1, y0 + h - 1, BLUE)
        body = set(t.p)
        for (x, y) in body:
            if (x, y + 1) not in body:        # 下缘暗弧
                t.put(x, y, RIM)
            elif (x - 1, y - 1) not in body:  # 左上高光
                t.put(x, y, BLUE_L)
        c.p.update(t.p)

    for y0, xs in ((11, (3, 9, 15)), (7, (6, 12)), (3, (3, 9, 15))):
        for x0 in xs:
            scale(x0, y0)
    for (x, y) in list(c.p):                  # 裁成一块鳞片补丁
        if x < 3 or x > 16 or y < 3 or y > 16:
            c.p.pop((x, y))
    c.outline()
    return c


def r_fortune():
    """福运：方孔铜钱"""
    c = Cv()
    c.ellipse(3, 3, 16, 16, GOLD)             # 外圆
    for (x, y) in list(c.p):                  # 左上亮、右下暗
        d = (x - 9.5) + (y - 9.5)
        if d < -7:
            c.put(x, y, GOLD_L)
        elif d > 7:
            c.put(x, y, GOLD_D)
    c.rect(7, 7, 12, 12, GOLD_D)              # 方孔边
    c.rect(8, 8, 11, 11, CREAM)               # 方孔（透出骰面底色）
    c.outline()
    return c


EMBLEMS = [
    ("bird", "呆呆鸟", "red", r_bird, "x1"),
    ("shield_s", "小盾牌", "blue", r_shield_s, "x1"),
    ("sprout", "奶苗", "yellow", r_sprout, "x1"),
    ("mane", "红鬃", "red", r_mane, "x1.5"),
    ("wall", "铁壁", "blue", r_wall, "x1"),
    ("dove", "白鸽", "yellow", r_dove, "x1"),
    ("burst", "爆炎", "red", r_burst, "x2"),
    ("scales", "龙鳞", "blue", r_scales, "x1.5"),
    ("fortune", "福运", "yellow", r_fortune, "x2"),
]


def sheet(items, path, scale, badge=False):
    font = ImageFont.truetype(FONT, 16)
    bfont = ImageFont.truetype(FONT, 9 * scale)
    pad = 14
    cw = ch = FACE * scale
    cols = 5
    rows = (len(items) + cols - 1) // cols
    img = Image.new("RGBA", (cols * (cw + pad) + pad, rows * (ch + 50) + pad),
                    (74, 48, 28, 255))
    d = ImageDraw.Draw(img)
    for i, (cid, name, ck, fn, mult) in enumerate(items):
        x = pad + (i % cols) * (cw + pad)
        y = pad + (i // cols) * (ch + 50)
        im = compose(ck, fn()).resize((cw, ch), Image.NEAREST)
        img.paste(im, (x, y), im)
        if badge:   # 模拟对局右下角倍率角标
            tw = d.textlength(mult, font=bfont)
            d.text((x + cw - 1 - tw, y + ch - 1 - 9 * scale), mult, font=bfont,
                   fill=(38, 24, 14), stroke_width=max(2, scale), stroke_fill=(255, 236, 190))
        tw = d.textlength(name, font=font)
        d.text((x + (cw - tw) / 2, y + ch + 8), name, font=font, fill=(246, 236, 213))
    img.save(path)


def main():
    apply = "--apply" in sys.argv
    os.makedirs(PREVIEW, exist_ok=True)
    for cid, name, ck, fn, mult in EMBLEMS:
        im = compose(ck, fn())
        if apply:
            im.save(os.path.join(TEX, "face_char_%s.png" % cid))
        else:
            im.save(os.path.join(PREVIEW, "face_char_%s.png" % cid))
    sheet(EMBLEMS, os.path.join(PREVIEW, "_rival_sheet.png"), 8)
    sheet(EMBLEMS, os.path.join(PREVIEW, "_rival_battle.png"), 3, badge=True)
    print("done (%s)" % ("已写入 assets/textures" if apply else "仅预览"))


if __name__ == "__main__":
    main()
