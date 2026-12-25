"""其它页面背景重绘（预览版）

标题页 bg_title.png、选对手/选骰页 bg_setup.png，风格与对局背景统一：
中世纪酒窖 + 火把暖光 + 暗色人影 + 木地板。调色板与器物函数全部复用
gen_battle_bg.py，本文件只负责新页面的构图。

只输出到 preview_other/；加 --apply 才写 assets/textures/。
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw

import gen_battle_bg as G

W, H = 640, 360
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "preview_other")
TEX = os.path.join(ROOT, "assets", "textures")


# ---------------- 基础设施（适配任意高度）----------------
def layer(h=H):
    im = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def light_layer(ly, fn, lo, hi, levels=16, warm=0.08):
    a = ly.load()
    for y in range(ly.size[1]):
        for x in range(ly.size[0]):
            r, g, b, al = a[x, y]
            if al == 0:
                continue
            lv = G.quant(fn(x, y), levels, x, y) / float(levels - 1)
            f = lo + (hi - lo) * lv
            a[x, y] = (min(255, int(r * f + G.WARM[0] * warm * lv)),
                       min(255, int(g * f + G.WARM[1] * warm * lv)),
                       min(255, int(b * f + G.WARM[2] * warm * lv)), al)


def commit(base, ly, fn, lo=0.50, hi=1.04, outline=G.OUTLINE, shade=True,
           levels=16, warm=0.08):
    """打光 → 描边 → 合成（与 gen_battle_bg.commit 同逻辑，光场换成 fn）"""
    if shade:
        G.auto_shade(ly)
    light_layer(ly, fn, lo, hi, levels, warm)
    if outline is not None:
        a = ly.load()
        w, h = ly.size
        solid = {(x, y) for y in range(h) for x in range(w) if a[x, y][3] > 0}
        o = Image.new("RGBA", ly.size, (0, 0, 0, 0))
        oa = o.load()
        for (x, y) in solid:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if n not in solid and 0 <= n[0] < w and 0 <= n[1] < h:
                    oa[n[0], n[1]] = outline + (255,)
        o.alpha_composite(ly)
        ly = o
    base.paste(ly, (0, 0), ly)


def light_field(torches, base=0.11, gain=0.78, edge=0.0, dark=None, bottom=0.0):
    """火把光场。dark=(cx, cy, rx, ry, amt) 在椭圆内压暗（给标题/卡片留暗底）"""
    def fn(x, y):
        v = base
        for tx, ty in torches:
            dx = (x - tx) / 118.0
            dy = (y - ty) / 74.0
            d2 = dx * dx + dy * dy
            if d2 < 1.0:
                v += gain * (1.0 - d2) ** 1.6
        if edge > 0:
            e = abs(x - 320) / 320.0
            v *= 1.0 - edge * max(0.0, min(1.0, (e - 0.5) / 0.5))
        if dark is not None:
            cx, cy, rx, ry, amt = dark
            dx = (x - cx) / float(rx)
            dy = (y - cy) / float(ry)
            d2 = dx * dx + dy * dy
            if d2 < 1.0:
                v *= 1.0 - amt * (1.0 - d2)
        if bottom > 0 and y > 300:
            v *= 1.0 - bottom * min(1.0, (y - 300) / 60.0)
        return v
    return fn


# ---------------- 墙与地板 ----------------
def stone_wall(h, seed=7, pillars=True):
    """石砌墙 + 木梁天花 + 两侧石柱（未打光），高度 h"""
    img = Image.new("RGB", (W, h), G.MORTAR)
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)

    for row, y in enumerate(range(12, h, 10)):
        x = -rnd.randint(0, 20)
        while x < W:
            bw = rnd.choice([22, 26, 30, 34])
            tone = rnd.choice([G.STONE, G.STONE, G.STONE, G.STONE_D])
            d.rectangle((x, y, x + bw - 2, y + 8), fill=tone)
            d.rectangle((x, y, x + bw - 2, y), fill=G.STONE_L)
            d.rectangle((x + bw - 2, y, x + bw - 2, y + 8), fill=G.STONE_D)
            if rnd.random() < 0.10:
                cx = x + rnd.randint(4, max(5, bw - 8))
                d.rectangle((cx, y + 2, cx, y + 6), fill=G.MORTAR)
                d.point((cx + 1, y + 5), fill=G.MORTAR)
            x += bw

    d.rectangle((0, 0, W - 1, 7), fill=G.BEAM)
    for gx in range(0, W, 37):
        gy = rnd.randint(1, 5)
        d.rectangle((gx, gy, gx + rnd.randint(8, 20), gy), fill=G.BEAM_D)
    d.rectangle((0, 8, W - 1, 8), fill=G.BEAM_L)
    d.rectangle((0, 9, W - 1, 11), fill=G.BEAM_D)
    for x in range(52, W, 96):
        d.rectangle((x, 0, x + 4, 11), fill=G.BEAM_D)
        d.rectangle((x - 1, 3, x + 5, 5), fill=G.IRON_D)
        d.point((x, 4), fill=G.IRON_L)
        d.point((x + 4, 4), fill=G.IRON_L)

    if pillars:
        for x0 in (0, W - 18):
            d.rectangle((x0, 0, x0 + 17, h - 1), fill=G.STONE_D)
            d.rectangle((x0, 0, x0 + 2, h - 1), fill=G.STONE)
            d.rectangle((x0 + 15, 0, x0 + 17, h - 1), fill=G.MORTAR)
            for y in range(14, h, 16):
                d.rectangle((x0, y, x0 + 17, y), fill=G.MORTAR)
                d.rectangle((x0, y + 1, x0 + 17, y + 1), fill=G.STONE)
    return img


def wood_floor(img, y0, seed=31):
    """墙脚线 + 横向木地板（越近板越宽，带一点透视）"""
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    d.rectangle((0, y0, W - 1, y0), fill=G.GOLD)
    d.rectangle((0, y0 + 1, W - 1, y0 + 1), fill=G.GOLD_D)
    d.rectangle((0, y0 + 2, W - 1, y0 + 3), fill=G.RAIL_L)
    d.rectangle((0, y0 + 4, W - 1, y0 + 6), fill=G.RAIL)
    d.rectangle((0, y0 + 7, W - 1, y0 + 7), fill=G.RAIL_D)

    y = y0 + 8
    row = 0
    while y < H:
        hgt = 8 + row * 3
        y1 = min(y + hgt, H)
        base = [G.PLANK, G.PLANK_B, G.PLANK_C][(row * 2 + rnd.randint(0, 1)) % 3]
        d.rectangle((0, y, W - 1, y1 - 1), fill=base)
        d.rectangle((0, y, W - 1, y), fill=G.PLANK_HI)
        d.rectangle((0, y1 - 1, W - 1, y1 - 1), fill=G.PLANK_SEAM)

        for _ in range(max(3, 12 - row * 2)):          # 木纹
            gx = rnd.randint(-30, W - 10)
            gy = rnd.randint(y + 2, max(y + 2, y1 - 3))
            glen = rnd.randint(20, 70)
            col = G.PLANK_GRAIN if rnd.random() < 0.7 else G.PLANK_GRAIN_L
            for i in range(glen):
                if rnd.random() < 0.16:
                    continue
                xx = gx + i
                if 0 <= xx < W and y + 1 < gy < y1 - 2:
                    d.point((xx, gy), fill=col)

        off = rnd.randint(0, 60)
        for sx in range(off, W, 96):                    # 竖板缝 + 钉子
            if sx <= 0 or sx >= W - 1 or y1 - y < 6:
                continue
            d.rectangle((sx, y, sx, y1 - 1), fill=G.PLANK_SEAM)
            d.rectangle((sx + 1, y + 1, sx + 1, y1 - 2), fill=G.PLANK_HI)
            if y1 - y >= 10 and rnd.random() < 0.45:   # 钉子只打在部分板缝上，避免太花
                for ny in (y + 3, y1 - 4):
                    d.rectangle((sx - 5, ny, sx - 4, ny + 1), fill=G.NAIL)
                    d.rectangle((sx + 5, ny, sx + 6, ny + 1), fill=G.NAIL)
        y = y1
        row += 1


# ---------------- 小物件 ----------------
def scale_rows(rows, f):
    """把剪影行宽表按比例放大（人物比酒桶高一档）"""
    n = int(round(len(rows) * f))
    out = []
    for i in range(n):
        src = rows[min(len(rows) - 1, int(i / f))]
        out.append(max(1, int(round(src * f))))
    return out


def patron(base, fn, cx, yb, rows, sides, f=1.0, eye=False, fold=True):
    """暗色人影剪影（复用 gen_battle_bg 的轮廓光画法）"""
    rows = scale_rows(rows, f) if f != 1.0 else rows
    ly, ld = layer()
    top, _ = G.fig_shape(ld, cx, yb, rows)
    k = f
    if eye:                                             # 兜帽内侧 + 两点微光
        hw = int(round(3 * k))
        ld.rectangle((cx - hw, top + int(4 * k), cx + hw - 1, top + int(9 * k)),
                     fill=G.FIG_DARK)
        ld.point((cx - hw + 1, top + int(6 * k)), fill=G.FIG_EYE)
        ld.point((cx + hw - 2, top + int(6 * k)), fill=G.FIG_EYE)
    if fold:
        ld.rectangle((cx, top + int(16 * k), cx, yb), fill=G.FIG_DARK)
    G.fig_rim(ly, sides)
    base.paste(ly, (0, 0), ly)


_FACES = None


def load_faces():
    """读取游戏内 24×24 骰面（不含空白面）"""
    global _FACES
    if _FACES is None:
        names = sorted(n for n in os.listdir(TEX)
                       if n.startswith("face_") and n.endswith(".png")
                       and "blank" not in n)
        _FACES = [Image.open(os.path.join(TEX, n)).convert("RGBA") for n in names]
    return _FACES


def paste_die(ly, face, cx, cy, size, ang):
    """把游戏内骰面缩放 + 旋转后贴到图层上，带 1px 投影"""
    f = face.resize((size, size), Image.NEAREST)
    f = f.rotate(ang, resample=Image.NEAREST, expand=True)
    w, h = f.size
    x, y = cx - w // 2, cy - h // 2
    if x < 0 or y < 0 or x + w + 1 > ly.size[0] or y + h + 2 > ly.size[1]:
        return
    sh = Image.new("RGBA", f.size, (0, 0, 0, 0))
    sh.paste((14, 9, 12, 170), (0, 0), f.split()[3])
    ly.alpha_composite(sh, (x + 1, y + 2))
    ly.alpha_composite(f, (x, y))


def torch(base, fn, tx, ty):
    """铁托 + 木柄 + 火焰"""
    ly, ld = layer()
    ld.rectangle((tx - 3, ty + 1, tx + 2, ty + 3), fill=G.IRON)
    ld.rectangle((tx - 1, ty + 4, tx, ty + 13), fill=G.WOOD_D)
    ld.rectangle((tx - 2, ty + 12, tx + 1, ty + 13), fill=G.IRON_D)
    commit(base, ly, fn)
    ly, ld = layer()
    G.flame(ld, tx, ty, big=True)
    commit(base, ly, fn, outline=(92, 34, 20), lo=1.0, hi=1.0, shade=False)


def shelf(base, fn, x0, x1, yb, seed=5):
    """靠墙酒柜：柜体 + 台面 + 一排酒瓶"""
    ly, ld = layer()
    ld.rectangle((x0, yb, x1, yb + 2), fill=G.WOOD)
    ld.rectangle((x0, yb, x1, yb), fill=G.WOOD_L)
    ld.rectangle((x0 + 2, yb + 3, x1 - 2, yb + 32), fill=G.WOOD)
    ld.rectangle((x0 + 2, yb + 3, x1 - 2, yb + 3), fill=G.WOOD_D)
    for sx in range(x0 + 12, x1 - 4, 16):
        ld.rectangle((sx, yb + 6, sx, yb + 30), fill=G.WOOD_D)
    commit(base, ly, fn, lo=0.62, hi=1.08)

    ly, ld = layer()
    rnd = random.Random(seed)
    x = x0 + 4
    kinds = ["tall", "round", "decanter", "jug", "short", "tall", "tankard",
             "round", "decanter", "short", "jug"]
    ci = 0
    for k in kinds:
        col = G.BOTTLE_SEQ[ci % len(G.BOTTLE_SEQ)]
        if k == "tall":
            x += G.bottle_tall(ld, x, yb - 1, col) + 3
        elif k == "round":
            x += G.bottle_round(ld, x, yb - 1, col) + 3
        elif k == "decanter":
            x += G.decanter(ld, x, yb - 1, col) + 3
        elif k == "jug":
            x += G.jug(ld, x, yb - 1, col) + 3
        elif k == "short":
            x += G.flask_short(ld, x, yb - 1, col) + 3
        elif k == "tankard":
            x += G.tankard(ld, x, yb - 1) + 3
        if k != "tankard":
            ci += 1
        if x > x1 - 10:
            break
    commit(base, ly, fn, lo=0.74, hi=1.16)


# ---------------- 标题页背景 ----------------
TITLE_TORCHES = [(112, 96), (528, 96)]
TITLE_WALL_H = 250
TABLE_X0, TABLE_X1 = 16, W - 17
TABLE_Y0, TABLE_Y1 = 286, 342          # 桌面远端 / 近端


def table_field(torches, y_mid, base=0.30, gain=0.46):
    """桌面光场：两支火把从上方斜照下来，中间偏暗"""
    def fn(x, y):
        v = base
        for tx, _ty in torches:
            dx = (x - tx) / 250.0
            dy = (y - y_mid) / 120.0
            d2 = dx * dx + dy * dy
            if d2 < 1.0:
                v += gain * (1.0 - d2) ** 1.3
        return v
    return fn


def long_table(base, fn, seed=57):
    """长条木桌：桌面（木板顺着桌长方向）+ 两端包边 + 前沿立板 + 桌腿"""
    ly, ld = layer()
    rnd = random.Random(seed)
    x0, x1, y0, y1 = TABLE_X0, TABLE_X1, TABLE_Y0, TABLE_Y1
    G.rect(ld, x0, y0, x1, y1, G.PLANK)
    G.rect(ld, x0, y0, x1, y0, G.RAIL_L)                  # 远端边沿
    G.rect(ld, x0, y0 + 1, x1, y0 + 2, G.PLANK_HI)

    y = y0 + 3
    row = 0
    while y < y1:
        hgt = 11 + row * 3
        yy = min(y + hgt, y1)
        b = [G.PLANK, G.PLANK_B, G.PLANK_C][(row * 2 + rnd.randint(0, 1)) % 3]
        G.rect(ld, x0, y, x1, yy - 1, b)
        G.rect(ld, x0, y, x1, y, G.PLANK_HI)
        G.rect(ld, x0, yy - 1, x1, yy - 1, G.PLANK_SEAM)
        for _ in range(10):                                # 木纹
            gx = rnd.randint(x0 - 10, x1 - 20)
            gy = rnd.randint(y + 2, max(y + 2, yy - 3))
            glen = rnd.randint(20, 70)
            col = G.PLANK_GRAIN if rnd.random() < 0.7 else G.PLANK_GRAIN_L
            for i in range(glen):
                if rnd.random() < 0.15:
                    continue
                xx = gx + i
                if x0 + 3 < xx < x1 - 3 and y + 1 < gy < yy - 2:
                    G.px(ld, xx, gy, col)
        if yy - y >= 9:                                    # 板缝 + 钉子
            for sx in sorted(rnd.sample(range(x0 + 40, x1 - 40, 74),
                                         rnd.choice([1, 2]))):
                G.rect(ld, sx, y, sx, yy - 1, G.PLANK_SEAM)
                G.rect(ld, sx + 1, y + 1, sx + 1, yy - 2, G.PLANK_HI)
        y = yy
        row += 1

    for a, b in ((x0, x0 + 2), (x1 - 2, x1)):             # 两端包边
        G.rect(ld, a, y0, b, y1, G.RAIL)
    G.rect(ld, x0, y0, x0, y1, G.RAIL_L)
    G.rect(ld, x1, y0, x1, y1, G.RAIL_D)

    G.rect(ld, x0 - 2, y1, x1 + 2, y1, G.WOOD_L)           # 前沿立板
    G.rect(ld, x0 - 2, y1 + 1, x1 + 2, y1 + 8, G.WOOD)
    G.rect(ld, x0 - 2, y1 + 8, x1 + 2, y1 + 8, G.WOOD_D)
    for lx in (x0 + 10, x1 - 17):                          # 桌腿
        G.rect(ld, lx, y1 + 9, lx + 6, H - 1, G.WOOD_D)
    commit(base, ly, fn, lo=0.58, hi=1.02, shade=False)


def dice_rows(base, fn, rows, seed=77, keep=0.30, max_skip=2):
    """桌面上成排的骰子：rows = [(边长, 中心 y, 间距), ...]，由远到近逐行变大并压住前一行

    keep = 每个位置留空的概率，最多连续空 max_skip 个位置，避免出现大洞。
    """
    faces = load_faces()
    ly, _ = layer()
    rnd = random.Random(seed)
    for size, cy, gap in rows:
        x = TABLE_X0 + 10 + size // 2
        run = max_skip                                    # 开头不留空
        while x + size // 2 <= TABLE_X1 - 10:
            if run >= max_skip or rnd.random() >= keep:
                ang = rnd.choice([-1, 1]) * rnd.randint(6, 20)
                paste_die(ly, rnd.choice(faces), x, cy + rnd.randint(-1, 1), size, ang)
                run = 0
            else:
                run += 1
            x += size + gap + rnd.randint(0, 3)
    commit(base, ly, fn, lo=0.60, hi=1.00, outline=None, shade=False)


def build_title():
    fn = light_field(TITLE_TORCHES, base=0.13, gain=0.80,
                     dark=(320, 165, 215, 170, 0.62))
    img = Image.new("RGB", (W, H), G.MORTAR)
    wall = stone_wall(TITLE_WALL_H, seed=7)
    G.apply_light(wall, fn, 0.40, 1.00, levels=16, warm_amt=0.10)
    G.glow(wall, [(112, 92, 78, 56, (255, 170, 90), 0.22),
                  (528, 92, 78, 56, (255, 170, 90), 0.22)])
    img.paste(wall, (0, 0))
    wood_floor(img, TITLE_WALL_H, seed=31)
    fl = light_field(TITLE_TORCHES, base=0.18, gain=0.45, bottom=0.30)
    light_layer_rgb(img, fl, TITLE_WALL_H + 8, H, 0.46, 0.86)

    # 墙上挂盾
    ly, ld = layer()
    G.wall_shield(ld, 56, 132)
    G.wall_shield(ld, 584, 132)
    commit(img, ly, fn, shade=False)

    # 左：两只橡木桶
    ly, ld = layer()
    G.barrel(ld, 30, 284)
    G.barrel(ld, 62, 284)
    commit(img, ly, fn, lo=0.62, hi=1.08)

    # 右：靠墙酒柜 + 酒瓶
    shelf(img, fn, 566, 636, 268, seed=5)

    # 暗色人影：站在长桌后面，下半身被桌面挡住（中央留给标题和按钮）
    patron(img, fn, 116, 300, G.HOOD_TALL, "LR", f=1.70, eye=True)
    patron(img, fn, 180, 300, G.HOOD_MID, "R", f=1.45)
    patron(img, fn, 452, 300, G.PLAIN, "L", f=1.60)
    patron(img, fn, 504, 300, G.HAT_MAN, "R", f=1.75)
    patron(img, fn, 546, 300, G.HOOD_MID, "L", f=1.40)

    # 火把
    for tx, ty in TITLE_TORCHES:
        torch(img, fn, tx, ty)

    # 长条木桌 + 桌上成排的骰子
    tf = table_field(TITLE_TORCHES, (TABLE_Y0 + TABLE_Y1) // 2)
    long_table(img, tf)
    dice_rows(img, tf, [(20, 299, 5), (24, 326, 6)])
    return img


def light_layer_rgb(img, fn, y0, y1, lo, hi, levels=12, warm=0.05):
    """给已画好的 RGB 区域按光场重打光（地板用）"""
    p = img.load()
    for y in range(y0, y1):
        for x in range(W):
            lv = G.quant(fn(x, y), levels, x, y) / float(levels - 1)
            f = lo + (hi - lo) * lv
            r, g, b = p[x, y]
            p[x, y] = (min(255, int(r * f + G.WARM[0] * warm * lv)),
                       min(255, int(g * f + G.WARM[1] * warm * lv)),
                       min(255, int(b * f + G.WARM[2] * warm * lv)))


# ---------------- 选对手 / 选骰页背景 ----------------
SETUP_TORCHES = [(96, 46), (544, 46)]
SETUP_WALL_H = 300


def build_setup():
    fn = light_field(SETUP_TORCHES, base=0.09, gain=0.60,
                     dark=(320, 180, 300, 190, 0.55))
    img = Image.new("RGB", (W, H), G.MORTAR)
    wall = stone_wall(SETUP_WALL_H, seed=19)
    G.apply_light(wall, fn, 0.36, 0.94, levels=16, warm_amt=0.09)
    G.glow(wall, [(96, 42, 70, 50, (255, 170, 90), 0.16),
                  (544, 42, 70, 50, (255, 170, 90), 0.16)])
    img.paste(wall, (0, 0))
    wood_floor(img, SETUP_WALL_H, seed=47)
    fl = light_field(SETUP_TORCHES, base=0.16, gain=0.40, bottom=0.35)
    light_layer_rgb(img, fl, SETUP_WALL_H + 8, H, 0.48, 0.88)

    ly, ld = layer()
    G.wall_shield(ld, 36, 104)
    G.wall_shield(ld, 604, 104)
    commit(img, ly, fn, shade=False)

    # 两侧窄条里各站一个很淡的人影
    patron(img, fn, 34, 300, G.PLAIN, "R", f=1.15, fold=False)
    patron(img, fn, 606, 300, G.PLAIN, "L", f=1.15, fold=False)

    for tx, ty in SETUP_TORCHES:
        torch(img, fn, tx, ty)
    return img


# ---------------- UI 叠放模拟 ----------------
def _text(d, xy, txt, size, fill, stroke=(51, 25, 20), sw=2, anchor="mm"):
    d.text(xy, txt, font=G.font(size), fill=fill, anchor=anchor,
           stroke_width=sw, stroke_fill=stroke)


def _btn(d, box, txt, size=12, fill=(109, 72, 40), edge=(58, 37, 21)):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, 8, fill=fill, outline=edge, width=2)
    _text(d, ((x0 + x1) // 2, (y0 + y1) // 2), txt, size, (250, 247, 238))


def _paste(im, name, box):
    x0, y0, x1, y1 = box
    t = Image.open(os.path.join(TEX, name)).convert("RGBA")
    t = t.resize((x1 - x0, y1 - y0), Image.NEAREST)
    im.paste(t, (x0, y0), t)


def mock_title(bg):
    im = bg.convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    _text(d, (320, 85), "孤注一掷", 36, (250, 240, 219), stroke=(89, 41, 26), sw=6)
    _text(d, (320, 129), "摇骰 · 成组合 · 赢下赌坊！", 14, (242, 193, 78),
          stroke=(77, 36, 20), sw=4)
    _btn(d, (230, 192, 410, 236), "开 始 游 戏")
    _btn(d, (230, 248, 410, 284), "查 看 规 则")
    for cx in (40, 600):
        d.ellipse((cx - 16, 316, cx + 16, 348), fill=(109, 72, 40, 255),
                  outline=(58, 37, 21, 255), width=2)
    return im.convert("RGB")


def mock_setup_opponent(bg):
    im = bg.convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    _text(d, (320, 19), "—— 孤注一掷 ——", 18, (245, 235, 209), sw=4)
    _text(d, (320, 49), "第一步 · 选择你的对手（决定 AI 骰组强度）", 11,
          (245, 235, 209), sw=3)
    slots = [(67, 62), (323, 62), (67, 186), (323, 186)]
    names = ["老手·薇拉", "赌徒·老K", "石像鬼", "无尽模式"]
    busts = ["bust_bronze", "bust_wood", "bust_stone", "bust_endless"]
    for i, (x, y) in enumerate(slots):
        fill = (81, 55, 110, 255) if i == 3 else (109, 72, 40, 255)
        edge = (44, 29, 64, 255) if i == 3 else (58, 37, 21, 255)
        d.rectangle((x, y, x + 249, y + 117), fill=fill, outline=edge, width=2)
        _paste(im, busts[i] + ".png", (x + 8, y + 10, x + 72, y + 90))
        _text(d, (x + 160, y + 20), names[i], 12, (242, 193, 78), anchor="mm")
        _text(d, (x + 160, y + 42), "血量 50", 9, (232, 106, 90), anchor="mm")
        _text(d, (x + 160, y + 68), "描述文字占位", 8, (245, 235, 209), anchor="mm")
    _btn(d, (55, 310, 215, 346), "返 回")
    _btn(d, (425, 310, 585, 346), "下一步 · 选骰子")
    return im.convert("RGB")


def mock_setup_dice(bg):
    im = bg.convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    _text(d, (320, 19), "—— 孤注一掷 ——", 18, (245, 235, 209), sw=4)
    _text(d, (320, 49), "第二步 · 选择骰子（12 选 3，决定你的骰组）", 10,
          (245, 235, 209), sw=3)
    _paste(im, "panel_parchment_380x300.png", (110, 126, 530, 356))
    _paste(im, "panel_picked.png", (4, 126, 104, 356))
    _text(d, (320, 135), "选择骰子（12 选 3，点击加入/移除）", 10, (140, 46, 33), sw=0)
    for r in range(3):
        for c in range(4):
            x = 130 + c * 96
            y = 150 + r * 68
            d.rectangle((x, y, x + 91, y + 63), fill=(109, 72, 40, 255),
                        outline=(58, 37, 21, 255), width=2)
    _btn(d, (10, 4, 90, 36), "返 回")
    _btn(d, (578, 264, 634, 290), "随机骰子", size=8)
    _btn(d, (578, 296, 634, 352), "开始对局")
    _paste(im, "btn_rule.png", (600, 4, 636, 40))
    return im.convert("RGB")


def main():
    os.makedirs(OUT, exist_ok=True)
    title = build_title()
    setup = build_setup()
    title.save(os.path.join(OUT, "bg_title.png"))
    setup.save(os.path.join(OUT, "bg_setup.png"))
    shots = [("bg_title_2x.png", title), ("bg_setup_2x.png", setup),
             ("bg_title_mock_2x.png", mock_title(title)),
             ("bg_setup_opponent_mock_2x.png", mock_setup_opponent(setup)),
             ("bg_setup_dice_mock_2x.png", mock_setup_dice(setup))]
    for name, im in shots:
        im.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, name))
    print("预览已输出到", OUT)

    if "--apply" in sys.argv:
        title.save(os.path.join(TEX, "bg_title.png"))
        setup.save(os.path.join(TEX, "bg_setup.png"))
        print("已同步到", TEX)


if __name__ == "__main__":
    main()
