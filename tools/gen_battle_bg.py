"""对局背景重绘（预览版）

上部（y 0..84，与 battle_screen.tscn 的 Banner 等高）：地下赌场场景
下部（y 84..360）：木质桌面 + 底部操作条木栏

只输出到 preview_bg/，不覆盖 assets/textures/ 里的现有素材。
原生 640×360，与项目 viewport 一致；所有图形 1:1 像素绘制，明暗用 Bayer 抖动量化。
"""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

W, H = 640, 360
WALL_H = 84            # 上部头像区高度（Banner 节点高 84）
RAIL_Y = 316           # 底部操作条上沿（Bottom 节点 offset_top）

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "preview_bg")
FONT_PATH = os.path.join(ROOT, "assets", "fonts",
                         "fusion-pixel-12px-proportional-zh_hans.ttf")

# ---------------- 抖动 ----------------
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def quant(v, levels, x, y):
    """把 0..1 的亮度抖动量化到 levels 级（像素画式色阶，不出平滑渐变）"""
    v = 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)
    t = v * (levels - 1)
    b = int(t)
    f = t - b
    thr = (BAYER[y & 3][x & 3] + 0.5) / 16.0
    return min(levels - 1, b + (1 if f > thr else 0))


# ---------------- 调色板 ----------------
CEIL = (18, 16, 24)
CEIL_L = (32, 29, 42)
PILLAR = (56, 52, 64)
PILLAR_L = (78, 74, 88)
PILLAR_D = (34, 31, 42)

MORTAR = (19, 32, 31)
BRICK = (31, 53, 49)
BRICK_L = (42, 69, 61)
BRICK_D = (25, 43, 41)

RAIL = (70, 46, 27)
RAIL_L = (104, 70, 40)
RAIL_D = (38, 25, 15)
BAR = (52, 34, 20)          # 底部操作条木栏（比桌面暗一档）
BAR_L = (72, 47, 28)
BAR_GRAIN = (42, 27, 16)
GOLD = (216, 170, 60)
GOLD_L = (245, 212, 120)
GOLD_D = (146, 104, 34)

PLANK = (80, 52, 30)
PLANK_B = (74, 48, 28)
PLANK_C = (86, 56, 32)
PLANK_HI = (98, 65, 38)
PLANK_SEAM = (44, 28, 16)
PLANK_GRAIN = (66, 42, 24)
PLANK_GRAIN_L = (92, 61, 35)
NAIL = (32, 21, 13)

WARM = (255, 190, 110)
NEON_CORE = (255, 196, 228)
NEON_RIM = (232, 62, 144)
CYAN_CORE = (200, 255, 250)
CYAN_RIM = (58, 206, 220)

BOTTLE_COLS = [(196, 132, 48), (62, 142, 82), (72, 112, 182), (172, 62, 54),
               (198, 204, 210), (150, 92, 164)]

LAMPS = [(205, 22, 128, 96, 0.78), (435, 22, 128, 96, 0.78)]


def font(size=12):
    return ImageFont.truetype(FONT_PATH, size)


def px(d, x, y, c):
    d.point((x, y), fill=c)


def rect(d, x0, y0, x1, y1, c):
    d.rectangle((x0, y0, x1, y1), fill=c)


# ---------------- 上部：中世纪地下酒窖 ----------------
STONE = (68, 63, 64)
STONE_L = (88, 82, 82)
STONE_D = (50, 46, 52)
MORTAR = (27, 24, 30)
BEAM = (46, 30, 19)
BEAM_L = (72, 47, 28)
BEAM_D = (27, 18, 12)
IRON = (74, 74, 82)
IRON_L = (118, 118, 128)
IRON_D = (38, 38, 46)
WOOD = (98, 63, 35)
WOOD_L = (126, 84, 48)
WOOD_D = (60, 38, 22)
DOOR = (90, 58, 33)
DOOR_D = (64, 41, 23)
DOOR_L = (112, 74, 43)
STEEL = (146, 146, 156)
STEEL_L = (196, 196, 206)
OUTLINE = (16, 13, 18)
FLAME_OUT = (226, 96, 40)
FLAME_MID = (250, 162, 52)
FLAME_CORE = (255, 238, 156)

BOTTLE_COLS = [(186, 124, 46), (58, 134, 78), (68, 104, 172), (166, 58, 52),
               (190, 196, 202), (140, 86, 154), (198, 158, 70)]
# 新增两色：青釉、玫粉
B_TEAL = (56, 168, 164)
B_PINK = (212, 112, 150)
# 酒瓶配色顺序（固定不随机）：一排 13 个有色瓶子，黄（琥珀）与红各只留 1 个，
# 其余靠新增的青釉、玫粉和绿/蓝/紫/银拉开变化，相邻两瓶不同色
BOTTLE_SEQ = [B_TEAL, (58, 134, 78), B_PINK, (68, 104, 172), (190, 196, 202),
              (140, 86, 154), (186, 124, 46), B_TEAL, B_PINK, (68, 104, 172),
              (166, 58, 52), (190, 196, 202), (140, 86, 154)]

TORCHES = [(278, 30), (362, 30)]        # 火把火焰底部中心
CANDLES = [(151, 50), (561, 50)]        # 蜡烛火焰底部中心


def draw_wall():
    """石砌墙 + 木梁天花 + 两侧石柱（未打光）"""
    img = Image.new("RGB", (W, WALL_H), MORTAR)
    d = ImageDraw.Draw(img)
    rnd = random.Random(7)

    # 石块砌体：每行 10px，块宽随机
    for row, y in enumerate(range(12, WALL_H, 10)):
        x = -rnd.randint(0, 20)
        while x < W:
            bw = rnd.choice([22, 26, 30, 34])
            tone = rnd.choice([STONE, STONE, STONE, STONE_D])
            rect(d, x, y, x + bw - 2, y + 8, tone)
            rect(d, x, y, x + bw - 2, y, STONE_L)
            rect(d, x + bw - 2, y, x + bw - 2, y + 8, STONE_D)
            if rnd.random() < 0.10:                # 裂纹
                cx = x + rnd.randint(4, max(5, bw - 8))
                rect(d, cx, y + 2, cx, y + 6, MORTAR)
                px(d, cx + 1, y + 5, MORTAR)
            x += bw

    # 木梁天花
    rect(d, 0, 0, W - 1, 7, BEAM)
    for gx in range(0, W, 37):
        gy = rnd.randint(1, 5)
        rect(d, gx, gy, gx + rnd.randint(8, 20), gy, BEAM_D)
    rect(d, 0, 8, W - 1, 8, BEAM_L)
    rect(d, 0, 9, W - 1, 11, BEAM_D)
    for x in range(52, W, 96):                    # 梁托 + 铁箍
        rect(d, x, 0, x + 4, 11, BEAM_D)
        rect(d, x - 1, 3, x + 5, 5, IRON_D)
        px(d, x, 4, IRON_L)
        px(d, x + 4, 4, IRON_L)

    # 两侧石柱（头像背后保持暗色块）
    for x0 in (0, W - 18):
        rect(d, x0, 0, x0 + 17, WALL_H - 1, STONE_D)
        rect(d, x0, 0, x0 + 2, WALL_H - 1, STONE)
        rect(d, x0 + 15, 0, x0 + 17, WALL_H - 1, MORTAR)
        for y in range(14, WALL_H, 16):
            rect(d, x0, y, x0 + 17, y, MORTAR)
            rect(d, x0, y + 1, x0 + 17, y + 1, STONE)
    return img


def wall_light(x, y):
    v = 0.11
    for tx, ty in TORCHES:
        dx = (x - tx) / 118.0
        dy = (y - ty) / 74.0
        d2 = dx * dx + dy * dy
        if d2 < 1.0:
            v += 0.78 * (1.0 - d2) ** 1.6
    for cx, cy in CANDLES:
        dx = (x - cx) / 48.0
        dy = (y - cy) / 40.0
        d2 = dx * dx + dy * dy
        if d2 < 1.0:
            v += 0.26 * (1.0 - d2)
    e = abs(x - 320) / 320.0                     # 越靠边越暗，让两侧头像跳出来
    v *= 1.0 - 0.50 * max(0.0, min(1.0, (e - 0.50) / 0.50))
    return v


def apply_light(img, lightfn, lo, hi, levels=9, warm_amt=0.10, y_off=0):
    """按光场给整张 RGB 图打光（Bayer 抖动量化成像素画色阶）"""
    p = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            lv = quant(lightfn(x, y + y_off), levels, x, y + y_off) / float(levels - 1)
            f = lo + (hi - lo) * lv
            r, g, b = p[x, y]
            p[x, y] = (
                min(255, int(r * f + WARM[0] * warm_amt * lv)),
                min(255, int(g * f + WARM[1] * warm_amt * lv)),
                min(255, int(b * f + WARM[2] * warm_amt * lv)),
            )


def glow(img, sources, levels=9):
    """抖动光晕：sources = [(cx, cy, rx, ry, color, strength)]"""
    p = img.load()
    w, h = img.size
    for cx, cy, rx, ry, col, s in sources:
        for y in range(max(0, int(cy - ry)), min(h, int(cy + ry) + 1)):
            for x in range(max(0, int(cx - rx)), min(w, int(cx + rx) + 1)):
                dx = (x - cx) / float(rx)
                dy = (y - cy) / float(ry)
                d2 = dx * dx + dy * dy
                if d2 >= 1.0:
                    continue
                a = s * (1.0 - d2) ** 1.4
                lv = quant(a, levels, x, y) / float(levels - 1)
                if lv <= 0:
                    continue
                r, g, b = p[x, y]
                p[x, y] = (int(r + (col[0] - r) * lv), int(g + (col[1] - g) * lv),
                           int(b + (col[2] - b) * lv))


def new_layer():
    im = Image.new("RGBA", (W, WALL_H), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def auto_shade(layer):
    """给图层里每个物体自动加体积：左缘提亮、右缘/底缘压暗"""
    a = layer.load()
    w, h = layer.size
    solid = {(x, y) for y in range(h) for x in range(w) if a[x, y][3] > 0}
    for (x, y) in solid:
        r, g, b, al = a[x, y]
        if (x - 1, y) not in solid:
            r, g, b = min(255, r + 44), min(255, g + 44), min(255, b + 44)
        elif (x + 1, y) not in solid or (x, y + 1) not in solid:
            r, g, b = max(0, r - 46), max(0, g - 46), max(0, b - 46)
        a[x, y] = (r, g, b, al)


def light_layer(layer, lo, hi, levels=16, warm_amt=0.08):
    a = layer.load()
    for y in range(layer.size[1]):
        for x in range(layer.size[0]):
            r, g, b, al = a[x, y]
            if al == 0:
                continue
            lv = quant(wall_light(x, y), levels, x, y) / float(levels - 1)
            f = lo + (hi - lo) * lv
            a[x, y] = (min(255, int(r * f + WARM[0] * warm_amt * lv)),
                       min(255, int(g * f + WARM[1] * warm_amt * lv)),
                       min(255, int(b * f + WARM[2] * warm_amt * lv)), al)


def commit(base, layer, outline=OUTLINE, lo=0.50, hi=1.04, shade=True):
    """打光 → 描边 → 合成到 base"""
    if shade:
        auto_shade(layer)
    light_layer(layer, lo, hi)
    if outline is not None:
        a = layer.load()
        w, h = layer.size
        solid = {(x, y) for y in range(h) for x in range(w) if a[x, y][3] > 0}
        o = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        oa = o.load()
        for (x, y) in solid:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if n not in solid and 0 <= n[0] < w and 0 <= n[1] < h:
                    oa[n[0], n[1]] = outline + (255,)
        o.alpha_composite(layer)
        layer = o
    base.paste(layer, (0, 0), layer)


# ---- 器物：酒瓶 / 酒壶 / 木酒杯（返回宽度，便于排布）----
def bottle_tall(d, x, yb, col):
    """细长葡萄酒瓶"""
    rect(d, x, yb - 10, x + 5, yb - 1, col)
    rect(d, x + 1, yb - 12, x + 4, yb - 11, col)
    rect(d, x + 2, yb - 16, x + 3, yb - 13, col)
    rect(d, x + 2, yb - 17, x + 3, yb - 17, (206, 182, 132))
    rect(d, x + 1, yb - 7, x + 4, yb - 5, (232, 222, 192))
    return 6


def bottle_round(d, x, yb, col):
    """圆肚烧瓶"""
    d.ellipse((x, yb - 11, x + 10, yb - 1), fill=col)
    rect(d, x + 4, yb - 15, x + 6, yb - 12, col)
    rect(d, x + 4, yb - 16, x + 6, yb - 16, (206, 182, 132))
    return 11


def decanter(d, x, yb, col):
    """方肩醒酒器"""
    rect(d, x, yb - 9, x + 8, yb - 1, col)
    rect(d, x + 1, yb - 10, x + 7, yb - 10, col)
    rect(d, x + 3, yb - 12, x + 5, yb - 11, col)
    rect(d, x + 3, yb - 13, x + 5, yb - 13, (226, 206, 150))
    return 9


def jug(d, x, yb, col):
    """带把手陶壶"""
    rect(d, x, yb - 9, x + 7, yb - 1, col)
    rect(d, x + 1, yb - 12, x + 6, yb - 10, col)
    px(d, x + 8, yb - 9, col)
    rect(d, x + 9, yb - 8, x + 9, yb - 5, col)
    px(d, x + 8, yb - 4, col)
    return 10


def tankard(d, x, yb):
    """木酒杯：铁箍 + 泡沫 + 把手"""
    rect(d, x, yb - 9, x + 7, yb - 1, WOOD)
    rect(d, x, yb - 8, x + 7, yb - 8, IRON)
    rect(d, x, yb - 3, x + 7, yb - 3, IRON)
    rect(d, x, yb - 11, x + 7, yb - 10, (240, 232, 210))
    rect(d, x + 1, yb - 12, x + 2, yb - 12, (240, 232, 210))
    rect(d, x + 4, yb - 12, x + 6, yb - 12, (240, 232, 210))
    px(d, x + 8, yb - 8, WOOD)
    rect(d, x + 9, yb - 7, x + 9, yb - 5, WOOD)
    px(d, x + 8, yb - 4, WOOD)
    return 10


def flask_short(d, x, yb, col):
    """矮胖药瓶"""
    rect(d, x, yb - 7, x + 7, yb - 1, col)
    rect(d, x + 1, yb - 8, x + 6, yb - 8, col)
    rect(d, x + 3, yb - 10, x + 4, yb - 9, col)
    rect(d, x + 3, yb - 11, x + 4, yb - 11, (206, 182, 132))
    return 8


def candle(d, x, yb):
    """蜡烛：烛身 + 烛台"""
    rect(d, x, yb - 6, x + 2, yb - 1, (232, 222, 190))
    px(d, x + 1, yb - 7, (40, 30, 26))
    rect(d, x - 1, yb - 1, x + 3, yb - 1, IRON)
    return 5


def barrel(d, x, yb, w=28, h=33):
    """橡木桶：鼓形桶身 + 竖板缝 + 两道铁箍"""
    for i in range(h):
        t = i / float(h - 1)
        inset = 2 - int(round(2 * math.sin(math.pi * t)))
        rect(d, x + inset, yb - h + 1 + i, x + w - 1 - inset, yb - h + 1 + i, WOOD)
        if (i % 6) == 3:
            rect(d, x + inset, yb - h + 1 + i, x + w - 1 - inset, yb - h + 1 + i, WOOD_D)
    for sx in range(x + 6, x + w - 4, 6):                       # 竖板缝
        for i in range(2, h - 2):
            t = i / float(h - 1)
            inset = 2 - int(round(2 * math.sin(math.pi * t)))
            px(d, sx + inset // 2, yb - h + 1 + i, WOOD_D)
    for hy in (yb - h + 8, yb - 7):                              # 铁箍
        for i in range(2):
            t = (hy - (yb - h + 1) + i) / float(h - 1)
            inset = 2 - int(round(2 * math.sin(math.pi * t)))
            rect(d, x + inset, hy + i, x + w - 1 - inset, hy + i, IRON)
    rect(d, x + 3, yb - h + 1, x + w - 4, yb - h + 2, WOOD_L)    # 桶盖
    rect(d, x + 4, yb - h + 2, x + w - 5, yb - h + 2, WOOD_D)


def door(d, cx, yb, w=40, h=48):
    """石拱 + 双开木门（铁箍 + 门环）"""
    R = w // 2
    cy = yb - (h - R)
    for y in range(cy - R - 7, yb + 1):
        for x in range(cx - R - 7, cx + R + 8):
            dx, dy = x - cx, y - cy
            r = math.hypot(dx, dy)
            in_arch = (y <= cy and r < R) or (y > cy and abs(dx) < R)
            ring = (y <= cy and R <= r <= R + 6) or (y > cy and R <= abs(dx) <= R + 6)
            if in_arch:
                k = (x - (cx - R)) // 5
                c = DOOR if k % 2 == 0 else DOOR_D
                if y in (cy - 2, cy + 14):                        # 铁箍
                    c = IRON
                if abs(dx) == 0:
                    c = DOOR_D
                px(d, x, y, c)
            elif ring:
                seg = int(((math.atan2(dy, dx) + math.pi) / (2 * math.pi)) * 16) % 2
                px(d, x, y, STONE_L if seg == 0 else STONE)
    # 门环
    for hx in (cx - 7, cx + 6):
        rect(d, hx, cy + 5, hx + 1, cy + 6, IRON_L)
        rect(d, hx - 1, cy + 7, hx + 2, cy + 9, IRON_D)
        px(d, hx, cy + 7, IRON_L)
    # 拱顶石
    rect(d, cx - 3, cy - R - 8, cx + 3, cy - R - 1, STONE_L)


def wall_shield(d, cx, cy, R=12):
    """墙上挂的圆盾 + 交叉双剑"""
    for i in range(-R - 9, R + 10):                               # 剑身（2px 粗）
        for j in range(0, 2):
            px(d, cx + i, cy + i + j, STEEL_L if j == 0 else STEEL)
            px(d, cx + i, cy - i + j, STEEL_L if j == 0 else STEEL)
    for sx, sy in ((-1, 1), (1, 1)):                              # 剑柄 + 护手
        hx, hy = cx + sx * (R + 6), cy + (R + 6)
        for k in range(4):
            px(d, hx + sx * k, hy + k, WOOD_D)
            px(d, hx + sx * k, hy + k + 1, WOOD)
        for k in range(-2, 3):
            px(d, hx - sx * 1 + k, hy - 1 - k * sx, IRON_L)
    for y in range(cy - R, cy + R + 1):
        for x in range(cx - R, cx + R + 1):
            r = math.hypot(x - cx, y - cy)
            if r > R:
                continue
            if r > R - 2.4:
                c = IRON
            elif r < 3.2:
                c = IRON_L
            elif ((x - cx) > 0) == ((y - cy) > 0):
                c = (164, 48, 40)
            else:
                c = (212, 202, 176)
            px(d, x, y, c)


def crate(d, x, yb, w=34, h=20):
    rect(d, x, yb - h + 1, x + w - 1, yb, WOOD)
    for sx in range(x + 6, x + w - 3, 7):
        rect(d, sx, yb - h + 2, sx, yb - 1, WOOD_D)
    rect(d, x, yb - h + 1, x + w - 1, yb - h + 2, WOOD_L)
    for i in range(w - 4):                                        # 斜撑
        px(d, x + 2 + i, yb - 1 - int(i * (h - 4) / float(w - 4)), WOOD_D)


def flame(d, cx, yb, big=True):
    if big:
        outer = [7, 9, 10, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1]
        mid = [5, 7, 8, 8, 7, 6, 5, 4, 3, 2, 1]
        core = [3, 4, 5, 4, 3, 2, 1]
    else:
        outer = [3, 4, 4, 3, 2, 1]
        mid = [2, 3, 3, 2, 1]
        core = [1, 2, 2, 1]
    for i, wd in enumerate(outer):
        rect(d, cx - wd // 2, yb - i, cx - wd // 2 + wd - 1, yb - i, FLAME_OUT)
    for i, wd in enumerate(mid):
        rect(d, cx - wd // 2, yb - 1 - i, cx - wd // 2 + wd - 1, yb - 1 - i, FLAME_MID)
    for i, wd in enumerate(core):
        rect(d, cx - wd // 2, yb - 2 - i, cx - wd // 2 + wd - 1, yb - 2 - i, FLAME_CORE)


# ---------------- 暗色人影（酒窖里的酒客，剪影不抢头像）----------------
FIG_BASE = (20, 16, 22)      # 剪影主色：比最暗的墙面还暗
FIG_MID = (42, 31, 33)       # 受光侧的内带（给剪影一点体积）
FIG_DARK = (11, 8, 13)       # 兜帽内侧 / 衣褶
FIG_RIM = (152, 100, 58)     # 朝光一侧的暖色轮廓光
FIG_RIM_D = (74, 51, 40)     # 顶缘的弱轮廓光
FIG_EYE = (176, 122, 68)     # 兜帽深处的一点微光

# 每行宽度（自上而下），中心对齐
HOOD_TALL = ([4, 6, 8, 10, 10, 10, 10, 10, 10, 10, 8, 12, 16, 18, 20]
             + [20] * 14 + [22] * 13)
HOOD_MID = ([4, 6, 8, 8, 8, 8, 8, 8, 6, 10, 12, 14, 14]
            + [14] * 13 + [16] * 8)
HAT_MAN = ([6, 8, 8, 8, 8, 8, 16, 16, 8, 8, 8, 8, 8, 8, 6, 10, 14, 16, 16]
           + [16] * 11 + [18] * 8)
PLAIN = ([6, 8, 8, 8, 8, 8, 6, 10, 12, 14, 14]
         + [14] * 11 + [16] * 6)


def fig_shape(d, cx, yb, rows, col=FIG_BASE):
    """按行宽画一个居中的剪影，返回 (顶 y, 底 y)"""
    h = len(rows)
    top = yb - h + 1
    for i, w in enumerate(rows):
        x0 = cx - w // 2
        rect(d, x0, top + i, x0 + w - 1, top + i, col)
    return top, yb


def fig_rim(layer, sides, rim=FIG_RIM, mid=FIG_MID, top_rim=FIG_RIM_D):
    """剪影打轮廓光：朝光侧 1px 亮边 + 1px 内带，顶缘弱亮边"""
    a = layer.load()
    w, h = layer.size
    solid = {(x, y) for y in range(h) for x in range(w) if a[x, y][3] > 0}

    def out(x, y, sgn, step):
        """朝光方向（sgn=-1 左 / +1 右）走 step 步是否已出剪影"""
        return (x + sgn * step, y) not in solid

    for (x, y) in solid:
        r, g, b, al = a[x, y]
        lv = 0
        for sgn, tag in ((-1, "L"), (1, "R")):
            if tag not in sides:
                continue
            if out(x, y, sgn, 1):
                lv = max(lv, 3)
            elif out(x, y, sgn, 2):
                lv = max(lv, 2)
        if lv == 0 and (x, y - 1) not in solid:
            lv = 1
        if lv == 3:
            a[x, y] = rim + (al,)
        elif lv == 2:
            a[x, y] = mid + (al,)
        elif lv == 1:
            a[x, y] = top_rim + (al,)


def draw_patrons(img):
    """在拱门、桶与挂盾之间、两侧墙角放几个暗色酒客剪影"""
    # 门洞里的兜帽人：正对两支火把，两侧都有轮廓光
    ly, ld = new_layer()
    top, _ = fig_shape(ld, 320, 75, HOOD_TALL)
    rect(ld, 317, top + 4, 322, top + 9, FIG_DARK)           # 兜帽内侧
    px(ld, 318, top + 6, FIG_EYE)
    px(ld, 321, top + 6, FIG_EYE)
    rect(ld, 320, top + 16, 320, 75, FIG_DARK)               # 斗篷中缝
    rect(ld, 314, top + 24, 314, 75, FIG_DARK)               # 衣褶
    rect(ld, 326, top + 24, 326, 75, FIG_DARK)
    fig_rim(ly, "LR")
    img.paste(ly, (0, 0), ly)

    # 桶与挂盾之间：戴宽檐帽、举着木酒杯的酒客
    ly, ld = new_layer()
    top, _ = fig_shape(ld, 462, 75, HAT_MAN)
    rect(ld, 459, top + 5, 465, top + 5, FIG_MID)            # 帽带
    rect(ld, 469, top + 23, 474, top + 25, FIG_BASE)         # 抬起的胳膊
    rect(ld, 472, top + 17, 476, top + 24, FIG_BASE)         # 木酒杯
    rect(ld, 472, top + 16, 476, top + 16, FIG_RIM_D)        # 泡沫
    rect(ld, 462, top + 22, 462, 75, FIG_DARK)               # 衣褶
    fig_rim(ly, "L")
    img.paste(ly, (0, 0), ly)

    # 挂盾与木箱之间：披斗篷的矮个酒客
    ly, ld = new_layer()
    top, _ = fig_shape(ld, 534, 75, HOOD_MID)
    rect(ld, 531, top + 3, 536, top + 7, FIG_DARK)
    px(ld, 532, top + 5, FIG_EYE)
    px(ld, 535, top + 5, FIG_EYE)
    rect(ld, 534, top + 14, 534, 75, FIG_DARK)
    fig_rim(ly, "R")
    img.paste(ly, (0, 0), ly)

    # 右墙角：拄着手杖的看客
    ly, ld = new_layer()
    top, _ = fig_shape(ld, 630, 75, PLAIN)
    rect(ld, 620, top + 11, 620, 75, FIG_BASE)               # 手杖
    rect(ld, 619, top + 11, 621, top + 11, FIG_BASE)
    fig_rim(ly, "L")
    img.paste(ly, (0, 0), ly)

    # 左墙角：靠墙站着的酒客
    ly, ld = new_layer()
    top, _ = fig_shape(ld, 11, 75, PLAIN)
    rect(ld, 11, top + 12, 11, 75, FIG_DARK)
    fig_rim(ly, "R")
    img.paste(ly, (0, 0), ly)


def build_wall():
    img = draw_wall()
    apply_light(img, wall_light, 0.40, 1.00, levels=16, warm_amt=0.10)

    # 火光在墙上的光晕（在器物之前画，器物另按同一光场打光）
    glow(img, [
        (278, 26, 74, 52, (255, 170, 90), 0.22),
        (362, 26, 74, 52, (255, 170, 90), 0.22),
        (151, 47, 40, 30, (255, 186, 100), 0.14),
        (561, 47, 40, 30, (255, 186, 100), 0.14),
    ])

    # ---- 墙面固定物：拱门、挂盾 ----
    ly, ld = new_layer()
    door(ld, 320, 75)
    wall_shield(ld, 500, 56)
    commit(img, ly, shade=False)

    # ---- 暗色人影（画在家具之前：身体下半截被吧台/木桶挡住）----
    draw_patrons(img)

    # ---- 家具：酒架、吧台、木桶、木箱 ----
    ly, ld = new_layer()
    shelf_y = 59
    rect(ld, 60, shelf_y, 268, shelf_y + 2, WOOD)
    rect(ld, 60, shelf_y, 268, shelf_y, WOOD_L)
    rect(ld, 56, 63, 274, 75, WOOD)
    rect(ld, 56, 63, 274, 63, WOOD_L)
    rect(ld, 56, 64, 274, 64, WOOD_D)
    for px_ in range(70, 270, 34):
        rect(ld, px_, 67, px_, 74, WOOD_D)
    barrel(ld, 384, 75)
    barrel(ld, 418, 75)
    crate(ld, 546, 75)
    commit(img, ly, lo=0.62, hi=1.08)

    # ---- 酒瓶 / 酒壶 / 酒杯 / 蜡烛 ----
    ly, ld = new_layer()
    x = 66
    ci = 0                                   # 配色按固定顺序走，相邻两瓶不同色
    kinds = ["tall", "round", "tankard", "decanter", "jug", "short", "tall", "tankard",
             "round", "short", "decanter", "jug", "tall", "candle", "round", "tankard",
             "decanter", "short", "jug"]
    for k in kinds:
        col = BOTTLE_SEQ[ci % len(BOTTLE_SEQ)]
        if k in ("tall", "round", "decanter", "jug", "short"):
            ci += 1
        if k == "tall":
            x += bottle_tall(ld, x, 58, col) + 3
        elif k == "round":
            x += bottle_round(ld, x, 58, col) + 3
        elif k == "decanter":
            x += decanter(ld, x, 58, col) + 3
        elif k == "jug":
            x += jug(ld, x, 58, col) + 3
        elif k == "short":
            x += flask_short(ld, x, 58, col) + 3
        elif k == "tankard":
            x += tankard(ld, x, 58) + 3
        elif k == "candle":
            x += candle(ld, x, 58) + 4
        if x > 262:
            break
    candle(ld, 559, 55)
    commit(img, ly, lo=0.74, hi=1.16)

    # ---- 火把（铁托 + 木柄）----
    ly, ld = new_layer()
    for tx, ty in TORCHES:
        rect(ld, tx - 3, ty + 1, tx + 2, ty + 3, IRON)
        rect(ld, tx - 1, ty + 4, tx, ty + 13, WOOD_D)
        rect(ld, tx - 2, ty + 12, tx + 1, ty + 13, IRON_D)
    commit(img, ly)

    # ---- 自发光：火焰 ----
    ly, ld = new_layer()
    for tx, ty in TORCHES:
        flame(ld, tx, ty, big=True)
    for cx, cy in CANDLES:
        flame(ld, cx, cy, big=False)
    commit(img, ly, outline=(92, 34, 20), lo=1.0, hi=1.0, shade=False)

    # ---- 墙脚木栏（桌面远端）----
    d = ImageDraw.Draw(img)
    rect(d, 0, 76, W - 1, 76, GOLD)
    rect(d, 0, 77, W - 1, 77, GOLD_D)
    rect(d, 0, 78, W - 1, 78, RAIL_L)
    rect(d, 0, 79, W - 1, 82, RAIL)
    rect(d, 0, 83, W - 1, 83, RAIL_D)
    return img


# ---------------- 下部：木质桌面 ----------------
def table_light(x, y):
    """桌面：靠近上沿中央最亮（正上方是吊灯），向两侧和下方衰减"""
    dx = (x - 320) / 430.0
    dy = (y - 110) / 300.0
    return max(0.0, 1.0 - 0.92 * math.sqrt(dx * dx + dy * dy))


def build_table():
    img = Image.new("RGB", (W, H), PLANK)
    d = ImageDraw.Draw(img)
    rnd = random.Random(23)

    # 桌面远端边沿
    rect(d, 0, WALL_H, W - 1, WALL_H, RAIL_L)
    rect(d, 0, WALL_H + 1, W - 1, WALL_H + 2, PLANK_HI)

    y = WALL_H + 3
    row = 0
    while y < RAIL_Y:
        y1 = min(y + 46, RAIL_Y)
        base = [PLANK, PLANK_B, PLANK_C][(row * 2 + rnd.randint(0, 1)) % 3]
        rect(d, 0, y, W - 1, y1 - 1, base)
        rect(d, 0, y, W - 1, y, PLANK_HI)
        rect(d, 0, y1 - 1, W - 1, y1 - 1, PLANK_SEAM)

        # 木纹：长而稀疏的流线
        for _ in range(16):
            gx = rnd.randint(-30, W - 10)
            gy = rnd.randint(y + 4, max(y + 4, y1 - 6))
            glen = rnd.randint(24, 78)
            col = PLANK_GRAIN if rnd.random() < 0.7 else PLANK_GRAIN_L
            for i in range(glen):
                if rnd.random() < 0.14:
                    continue
                xx = gx + i
                if 0 <= xx < W and y + 2 < gy < y1 - 3:
                    px(d, xx, gy, col)
            if rnd.random() < 0.4:                    # 顺着纹路再拖一条细线
                gy2 = gy + rnd.choice([1, 2])
                for i in range(glen // 2, glen):
                    xx = gx + i
                    if 0 <= xx < W and y + 2 < gy2 < y1 - 3:
                        px(d, xx, gy2, col)

        # 木节
        if rnd.random() < 0.5 and y1 - y > 24:
            kx = rnd.randint(40, W - 60)
            ky = y + rnd.randint(12, y1 - y - 14)
            rect(d, kx - 2, ky - 1, kx + 2, ky + 1, PLANK_GRAIN)
            rect(d, kx - 1, ky, kx + 1, ky, PLANK_SEAM)
            rect(d, kx - 4, ky, kx - 3, ky, PLANK_GRAIN)
            rect(d, kx + 3, ky, kx + 4, ky, PLANK_GRAIN)
            rect(d, kx - 2, ky - 2, kx + 2, ky - 2, PLANK_GRAIN_L)

        # 板缝 + 钉子（每行 1~2 道）
        seams = sorted(rnd.sample(range(80, W - 80, 60), rnd.choice([1, 2])))
        for sx in seams:
            rect(d, sx, y, sx, y1 - 1, PLANK_SEAM)
            rect(d, sx + 1, y + 1, sx + 1, y1 - 2, PLANK_HI)
            for ny in (y + 8, y1 - 10):
                rect(d, sx - 5, ny, sx - 4, ny + 1, NAIL)
                px(d, sx - 5, ny, PLANK_HI)
                rect(d, sx + 5, ny, sx + 6, ny + 1, NAIL)
                px(d, sx + 5, ny, PLANK_HI)
        y = y1
        row += 1

    apply_light(img, table_light, 0.84, 1.08, levels=12, warm_amt=0.05)

    # 墙脚投在桌面上的阴影
    p = img.load()
    for yy in range(WALL_H + 1, WALL_H + 8):
        a = (yy - WALL_H) / 8.0
        for x in range(W):
            lv = quant(a, 4, x, yy) / 3.0
            r, g, b = p[x, yy]
            f = 1.0 - 0.36 * (1.0 - lv)
            p[x, yy] = (int(r * f), int(g * f), int(b * f))

    # 桌面左右包边（让这块读作"桌面"而不是地板）
    for x0, x1 in ((0, 5), (W - 6, W - 1)):
        rect(d, x0, WALL_H + 3, x1, RAIL_Y - 1, RAIL)
        rect(d, x0, WALL_H + 3, x1, WALL_H + 3, RAIL_L)
    rect(d, 5, WALL_H + 3, 5, RAIL_Y - 1, PLANK_SEAM)
    rect(d, W - 6, WALL_H + 3, W - 6, RAIL_Y - 1, PLANK_SEAM)
    rect(d, 0, WALL_H + 3, 1, RAIL_Y - 1, RAIL_L)
    rect(d, W - 2, WALL_H + 3, W - 1, RAIL_Y - 1, RAIL_D)

    # 底部操作条木栏（明显比桌面暗一档，按钮才立得住）
    rect(d, 0, RAIL_Y, W - 1, RAIL_Y, GOLD)
    rect(d, 0, RAIL_Y + 1, W - 1, RAIL_Y + 1, GOLD_D)
    rect(d, 0, RAIL_Y + 2, W - 1, RAIL_Y + 3, BAR_L)
    rect(d, 0, RAIL_Y + 4, W - 1, H - 3, BAR)
    rect(d, 0, H - 2, W - 1, H - 1, RAIL_D)
    for _ in range(34):
        gx = rnd.randint(0, W - 40)
        gy = rnd.randint(RAIL_Y + 7, H - 5)
        glen = rnd.randint(14, 44)
        for i in range(glen):
            if rnd.random() < 0.2:
                continue
            px(d, gx + i, gy, BAR_GRAIN)
    return img


def build_full():
    img = build_table()
    img.paste(build_wall(), (0, 0))
    return img


# ---------------- UI 叠放模拟（检查对比度用）----------------
def mock_ui(bg):
    im = bg.convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    root = os.path.join(ROOT, "assets", "textures")

    def face(name, x, y, size=44):
        f = Image.open(os.path.join(root, name)).convert("RGBA").resize((size, size), Image.NEAREST)
        im.paste(f, (x, y), f)

    def bust(name, x, y):
        b = Image.open(os.path.join(root, name)).convert("RGBA")
        im.paste(b, (x, y), b)

    bust("bust_bronze.png", 24, 6)
    bust("bust_wood.png", 584, 6)
    f12, f10, f8 = font(12), font(10), font(8)

    def label(xy, text, f, anchor="la", fill=(250, 240, 219, 255)):
        d.text(xy, text, font=f, fill=fill, anchor=anchor,
               stroke_width=1, stroke_fill=(51, 25, 20, 255))

    label((68, 4), "老手·薇拉", f12)
    label((570, 4), "你", f12, anchor="ra")
    for x0 in (68, 368):
        rect(d, x0, 24, x0 + 201, 37, (32, 26, 22, 255))
        rect(d, x0 + 1, 25, x0 + 200, 36, (95, 91, 86, 255))
        rect(d, x0 + 2, 26, x0 + 199, 35, (60, 30, 24, 255))
        rect(d, x0 + 2, 26, x0 + 140, 35, (192, 57, 43, 255))
        rect(d, x0 + 2, 26, x0 + 140, 27, (231, 110, 92, 255))
        label((x0 + 100, 31), "70/100", f8, anchor="mm", fill=(255, 255, 255, 255))

    label((16, 86), "备战区（点击手牌骰子放入，不会被重投影响）", f8, fill=(242, 230, 199, 255))
    d.rectangle((502, 86, 628, 190), fill=(20, 15, 13, 191))
    for i, t in enumerate(["回合 1 开始", "你掷出 4 5 6", "顺子！伤害 18",
                           "对手行动中…", "对手造成 9 伤害"]):
        label((506, 90 + i * 13), t, f8, fill=(235, 226, 205, 255))

    for i, n in enumerate(["face_num_6", "face_num_3", "face_num_1",
                           "face_char_guard", "face_weapon_attack"]):
        face(n + ".png", 118 + i * 78, 142)
    for i, n in enumerate(["face_num_5", "face_char_drago", "face_weapon_heal",
                           "face_char_neko", "face_num_2"]):
        face(n + ".png", 118 + i * 78, 238)
    for i, n in enumerate(["face_num_4", "face_char_knight", "face_num_6"]):
        face(n + ".png", 22 + i * 50, 104)

    label((140, 328), "剩余次数：3", f10, fill=(242, 230, 199, 255))
    d.rounded_rectangle((250, 318, 379, 359), 20, fill=(109, 72, 40, 255),
                        outline=(58, 37, 21, 255), width=2)
    label((315, 338), "重摇骰子", f12, anchor="mm", fill=(250, 247, 238, 255))
    d.rounded_rectangle((500, 320, 603, 355), 10, fill=(52, 110, 176, 255),
                        outline=(36, 74, 122, 255), width=2)
    label((552, 338), "结束回合", f12, anchor="mm", fill=(250, 247, 238, 255))
    d.ellipse((8, 320, 43, 355), fill=(109, 72, 40, 255), outline=(58, 37, 21, 255), width=2)
    label((26, 338), "?", f12, anchor="mm", fill=(250, 247, 238, 255))
    d.rounded_rectangle((52, 324, 111, 351), 6, fill=(109, 72, 40, 255),
                        outline=(58, 37, 21, 255), width=2)
    label((82, 338), "暂停", f10, anchor="mm", fill=(250, 247, 238, 255))
    return im.convert("RGB")


def main():
    import sys

    os.makedirs(OUT, exist_ok=True)
    full = build_full()
    full.save(os.path.join(OUT, "battle_bg_full.png"))
    build_wall().save(os.path.join(OUT, "banner_casino.png"))
    build_table().crop((0, WALL_H, W, H)).save(os.path.join(OUT, "table_wood.png"))
    full.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, "_full_2x.png"))
    mock_ui(full).resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, "_mock_ui_2x.png"))
    print("预览已输出到", OUT)

    if "--apply" in sys.argv:
        # 按 battle_screen.tscn 的三块节点切分，1:1 像素对齐：
        #   Banner  0..84   → battle_bg_banner.png
        #   Table   84..316 → battle_bg_table.png
        #   Bottom  316..360→ battle_bg_bar.png
        tex = os.path.join(ROOT, "assets", "textures")
        full.crop((0, 0, W, WALL_H)).save(os.path.join(tex, "battle_bg_banner.png"))
        full.crop((0, WALL_H, W, RAIL_Y)).save(os.path.join(tex, "battle_bg_table.png"))
        full.crop((0, RAIL_Y, W, H)).save(os.path.join(tex, "battle_bg_bar.png"))
        print("已同步到", tex)


if __name__ == "__main__":
    main()
