#!/usr/bin/env python3
"""角色骰徽记重绘（24×24）

构图约束：对局中角色骰右下角会叠倍率角标（约占右下 40%×35%），
因此主体放在左上区域，右下角不放关键特征。

输出：
  assets/textures/face_char_<id>.png   —— 仅当 --apply 时写入（默认只出预览）
  preview_emblems/_sheet.png           —— 8× 放大
  preview_emblems/_sheet_battle.png    —— 3× + 倍率角标遮挡检查
"""
import math
import os
import sys
from PIL import Image, ImageDraw, ImageFont

FACE = 24
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PREVIEW = os.path.join(ROOT, "preview_emblems")
TEX = os.path.join(ROOT, "assets", "textures")
FONT = os.path.join(ROOT, "assets", "fonts", "fusion-pixel-12px-proportional-zh_hans.ttf")

# ---------- 调色板 ----------
OUT = (46, 30, 22)
STEEL = (176, 182, 192)
STEEL_D = (108, 116, 130)
STEEL_L = (228, 232, 238)
GOLD = (216, 170, 60)
GOLD_D = (162, 122, 34)
GOLD_L = (246, 214, 110)
RED = (192, 57, 43)
RED_D = (140, 35, 26)
RED_L = (231, 110, 92)
ORANGE = (232, 124, 48)
ORANGE_D = (184, 86, 28)
ORANGE_L = (248, 172, 84)
BLUE = (52, 110, 176)
BLUE_D = (36, 74, 122)
BLUE_L = (106, 165, 224)
BROWN = (140, 96, 50)
BROWN_D = (100, 66, 32)
BROWN_L = (182, 132, 76)
SKIN = (247, 202, 164)
SKIN_D = (222, 163, 126)
BLACK = (40, 34, 42)
WHITE = (252, 248, 240)
PINK = (240, 150, 160)
GREEN = (78, 150, 80)

FRAME = {
    "red": (192, 57, 43), "blue": (52, 110, 176), "yellow": (222, 168, 52),
    "purple": (122, 66, 158), "green": (78, 150, 80),
}


def tint(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


class Cv:
    """稀疏像素画布"""

    def __init__(self):
        self.p = {}

    def put(self, x, y, c):
        self.p[(x, y)] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.p[(x, y)] = c

    def erase(self, x0, y0, x1, y1):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.p.pop((x, y), None)

    def rrect(self, x0, y0, x1, y1, r, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                dx = min(x - x0, x1 - x)
                dy = min(y - y0, y1 - y)
                if dx < r and dy < r and (r - dx - 0.5) ** 2 + (r - dy - 0.5) ** 2 > r * r:
                    continue
                self.p[(x, y)] = c

    def ellipse(self, x0, y0, x1, y1, c):
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0 + 1) / 2.0, (y1 - y0 + 1) / 2.0
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    self.p[(x, y)] = c

    def ring(self, x0, y0, x1, y1, c, thick=2):
        """椭圆环：外椭圆减去内椭圆（中间镂空）"""
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0 + 1) / 2.0, (y1 - y0 + 1) / 2.0
        irx, iry = max(0.5, rx - thick), max(0.5, ry - thick)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0 and \
                        ((x - cx) / irx) ** 2 + ((y - cy) / iry) ** 2 > 1.0:
                    self.p[(x, y)] = c

    def poly(self, pts, c):
        """实心多边形（像素中心采样）"""
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        n = len(pts)
        for y in range(int(min(ys)), int(max(ys)) + 1):
            for x in range(int(min(xs)), int(max(xs)) + 1):
                px, py = x + 0.5, y + 0.5
                inside = False
                j = n - 1
                for i in range(n):
                    xi, yi = pts[i]
                    xj, yj = pts[j]
                    if (yi > py) != (yj > py) and \
                            px < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi:
                        inside = not inside
                    j = i
                if inside:
                    self.p[(x, y)] = c

    def line(self, x0, y0, x1, y1, c):
        steps = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(steps + 1):
            t = i / float(steps) if steps else 0.0
            self.put(int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t)), c)

    def sep(self, keys, c=OUT):
        """前后遮挡：把 keys 外扩 1px 处【已有】的像素改色成 c，形成暗缝"""
        ks = set(keys)
        for (x, y) in ks:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if n not in ks and n in self.p:
                    self.p[n] = c

    def outline(self, c=OUT):
        """向外描 1px 轮廓"""
        solid = set(self.p)
        add = []
        for (x, y) in solid:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if n not in solid:
                    add.append(n)
        for n in add:
            self.p[n] = c


# ---------- 骰面底板（与现有素材完全一致） ----------
def base_face(color):
    img = Image.new("RGBA", (FACE, FACE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    hi, lo = tint(color, 1.45), tint(color, 0.55)
    d.rectangle((1, 1, 22, 22), fill=(250, 247, 238))
    d.rectangle((0, 0, 23, 23), outline=color)
    for cx, cy in [(0, 0), (23, 0), (0, 23), (23, 23)]:
        for dx in range(4):
            for dy in range(4):
                if dx + dy <= 3:
                    d.point((cx + (dx if cx == 0 else -dx),
                             cy + (dy if cy == 0 else -dy)), fill=(0, 0, 0, 0))
    for x in range(3, 21):
        d.point((x, 1), fill=hi)
        d.point((x, 22), fill=lo)
    for y in range(3, 21):
        d.point((1, y), fill=hi)
        d.point((22, y), fill=lo)
    return img


def compose(color_key, cv):
    img = base_face(FRAME[color_key])
    for (x, y), c in cv.p.items():
        if 2 <= x <= 21 and 2 <= y <= 21:
            img.putpixel((x, y), c)
    return img


# ---------- 12 颗角色徽记 ----------
def e_drago():
    """小火龙：侧头 + 双角 + 张口喷火"""
    c = Cv()
    c.rrect(4, 7, 13, 16, 3, ORANGE)            # 头
    c.rect(12, 9, 17, 13, ORANGE)               # 上吻
    c.rect(12, 14, 16, 15, ORANGE_D)            # 下颚
    c.put(16, 13, WHITE)                        # 牙
    c.rect(5, 3, 6, 7, WHITE)                   # 双角
    c.rect(8, 4, 9, 7, WHITE)
    c.put(5, 3, GOLD_L)
    c.rect(8, 10, 10, 11, WHITE)                # 眼
    c.rect(9, 10, 10, 11, BLACK)
    c.put(16, 10, ORANGE_D)                     # 鼻孔
    c.rect(5, 13, 7, 15, ORANGE_L)              # 脸颊亮部
    # 火焰：外橙内黄
    c.rect(17, 10, 18, 14, ORANGE_L)
    c.rect(19, 11, 20, 13, GOLD_L)
    c.put(18, 9, ORANGE)
    c.put(19, 10, ORANGE)
    c.put(20, 12, ORANGE)
    c.put(17, 15, ORANGE)
    c.put(19, 14, ORANGE_D)
    c.outline()
    return c


def e_sword():
    """剑士：交叉双剑（前剑浅钢压住后剑深钢，交叠处留暗缝）"""
    c = Cv()
    # ---- 后剑（\\ 方向，深钢）----
    for x in range(5, 15):
        c.put(x, x - 1, STEEL)                    # 上缘
        c.put(x, x, STEEL_D)                      # 下缘
    c.put(4, 3, STEEL)                            # 剑尖
    for x, y in [(12, 15), (13, 14), (14, 13), (15, 12), (16, 11),     # 护手（2px 粗）
                 (12, 16), (13, 15), (14, 14), (15, 13), (16, 12)]:
        c.put(x, y, GOLD)
    c.put(12, 16, GOLD_D)
    c.put(16, 12, GOLD_D)
    for x, y in [(15, 14), (15, 15), (16, 15), (16, 16)]:              # 柄
        c.put(x, y, BROWN_D)
    c.put(17, 17, GOLD)                           # 配重球
    # ---- 前剑（/ 方向，浅钢）----
    front = set()
    for x in range(5, 16):
        c.put(x, 20 - x, STEEL_L)
        c.put(x, 21 - x, STEEL)
        front.add((x, 20 - x))
        front.add((x, 21 - x))
    c.put(16, 4, STEEL_L)                         # 剑尖
    c.put(17, 3, STEEL_L)
    front.update([(16, 4), (17, 3)])
    for x, y in [(3, 14), (4, 15), (5, 16), (6, 17), (7, 18),          # 护手（2px 粗）
                 (4, 14), (5, 15), (6, 16), (7, 17)]:
        c.put(x, y, GOLD)
        front.add((x, y))
    c.put(3, 14, GOLD_D)
    c.put(7, 18, GOLD_D)
    for x, y in [(3, 17), (3, 18), (4, 16), (4, 17)]:                  # 柄
        c.put(x, y, BROWN)
        front.add((x, y))
    c.put(2, 19, GOLD)                            # 配重球
    c.put(2, 18, GOLD_D)
    front.update([(2, 18), (2, 19)])
    c.sep(front)
    c.outline()
    return c


def e_knight():
    """骑士：面甲头盔 + 红顶羽"""
    c = Cv()
    c.rect(10, 2, 12, 7, RED)                   # 顶羽
    c.put(9, 3, RED)
    c.put(13, 3, RED_L)
    c.put(12, 6, RED_D)
    c.rrect(5, 7, 17, 18, 3, STEEL)             # 头盔
    c.rect(5, 16, 17, 18, STEEL_D)
    c.rect(6, 8, 8, 14, STEEL_L)
    c.rect(7, 11, 15, 12, BLACK)                # 眼缝
    c.rect(11, 12, 11, 16, BLACK)               # 鼻梁竖缝
    c.put(6, 18, STEEL_D)
    c.outline()
    return c


def e_sister():
    """修女：黑色头巾 + 白色领圈 + 胸前十字"""
    c = Cv()
    c.rrect(5, 3, 17, 19, 4, BLACK)             # 头巾
    c.rect(7, 6, 15, 8, WHITE)                  # 额带
    c.rect(8, 9, 14, 15, SKIN)                  # 脸
    c.rect(8, 14, 14, 15, SKIN_D)
    c.put(9, 11, BLACK)                         # 眼
    c.put(13, 11, BLACK)
    c.rect(10, 13, 12, 13, RED_D)               # 嘴
    c.rect(7, 16, 15, 18, WHITE)                # 领圈
    c.rect(7, 18, 15, 18, STEEL)
    c.rect(11, 17, 11, 20, GOLD)                # 十字
    c.rect(10, 18, 12, 18, GOLD)
    c.outline()
    return c


def e_gambler():
    """赌徒：一白一红两颗骰子（整体偏左上，避开倍率角标）"""
    c = Cv()
    c.rect(9, 3, 17, 11, RED)                   # 红骰（后）
    c.rect(9, 3, 17, 4, RED_L)
    c.rect(16, 4, 17, 11, RED_D)
    for x, y in [(11, 5), (13, 7), (15, 9)]:    # 3 点
        c.put(x, y, WHITE)
    c.rect(3, 8, 11, 16, WHITE)                 # 白骰（前）
    c.rect(3, 15, 11, 16, STEEL)
    c.rect(10, 9, 11, 16, STEEL)
    for x, y in [(5, 10), (9, 10), (7, 12), (5, 14), (9, 14)]:   # 5 点
        c.put(x, y, BLACK)
    c.outline()
    return c


def e_lucky():
    """幸运星：胖五角星 + 小脸"""
    c = Cv()
    pts = []
    for i in range(10):
        r = 8.8 if i % 2 == 0 else 4.8
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((11.5 + r * math.cos(a), 12.0 + r * math.sin(a)))
    c.poly(pts, GOLD)
    c.rect(9, 8, 13, 8, GOLD_L)                 # 高光
    c.put(10, 7, GOLD_L)
    c.put(9, 12, BLACK)                         # 眼
    c.put(13, 12, BLACK)
    c.put(8, 14, PINK)                          # 腮红
    c.put(14, 14, PINK)
    c.rect(11, 14, 11, 14, RED_D)               # 嘴
    c.outline()
    return c


def e_guard():
    """盾卫：鸢盾在前，长矛斜持于盾后（矛尖伸向右上）"""
    c = Cv()
    # ---- 矛杆（/ 方向，2px 粗；先画，随后被盾盖住）----
    for x in range(6, 17):                        # 矛杆（尾端藏在盾后，不外露）
        c.put(x, 22 - x, BROWN_L)
        c.put(x, 23 - x, BROWN)
    # ---- 矛尖：细长叶形 ----
    c.poly([(20, 3), (16, 5), (18, 8)], STEEL)
    for x, y in [(19, 3), (18, 4), (17, 5)]:              # 上缘高光
        c.put(x, y, STEEL_L)
    for x, y in [(19, 5), (18, 6), (18, 7)]:              # 下缘暗部
        c.put(x, y, STEEL_D)
    # ---- 盾（盖在矛上）----
    rows = [(11, 3, 11), (12, 3, 11), (13, 3, 11), (14, 3, 11), (15, 3, 11),
            (16, 4, 10), (17, 4, 10), (18, 5, 9), (19, 6, 8), (20, 7, 7)]
    shield = set()
    for y, a, b in rows:
        c.rect(a, y, b, y, BLUE)
        shield.update((x, y) for x in range(a, b + 1))
    for y, a, b in rows:                          # 金边
        c.put(a, y, GOLD)
        c.put(b, y, GOLD_D)
    c.rect(4, 11, 10, 11, GOLD)
    c.rect(4, 12, 4, 15, GOLD)
    c.rect(7, 12, 7, 15, BLUE_L)                   # 盾脊
    c.rect(6, 17, 8, 17, GOLD)                     # 盾心
    c.sep(shield)
    c.outline()
    return c


def e_greedy():
    """守财奴：扎口钱袋 + ¥ + 金币"""
    c = Cv()
    c.rrect(4, 9, 16, 19, 4, BROWN_L)           # 袋身
    c.rect(4, 16, 16, 19, BROWN)
    c.rect(14, 11, 16, 19, BROWN)
    c.rect(7, 5, 13, 7, BROWN_L)                # 袋口
    c.rect(7, 8, 13, 8, BROWN_D)                # 扎绳
    c.rect(8, 8, 12, 8, GOLD_D)
    # ¥
    c.line(8, 11, 10, 13, RED_D)
    c.line(12, 11, 10, 13, RED_D)
    c.rect(10, 13, 10, 17, RED_D)
    c.rect(8, 14, 12, 14, RED_D)
    c.rect(8, 16, 12, 16, RED_D)
    # 金币
    c.rect(16, 6, 19, 9, GOLD)
    c.rect(17, 7, 18, 8, GOLD_L)
    c.put(16, 9, GOLD_D)
    c.put(19, 6, GOLD_L)
    c.outline()
    return c


def e_chain():
    """锁链师：两节铁链 + 金挂锁"""
    c = Cv()
    c.ring(11, 2, 19, 10, STEEL, thick=2)       # 上节
    c.put(13, 3, STEEL_L)
    c.put(14, 3, STEEL_L)
    c.ring(6, 7, 14, 15, STEEL, thick=2)        # 中节
    c.put(8, 8, STEEL_L)
    c.put(9, 8, STEEL_L)
    c.rect(11, 9, 12, 10, STEEL)                # 两环交扣处
    c.put(11, 9, STEEL_D)
    # 挂锁
    c.rect(3, 13, 9, 19, GOLD)
    c.rect(3, 13, 9, 14, GOLD_L)
    c.rect(8, 14, 9, 19, GOLD_D)
    c.rect(4, 10, 5, 13, STEEL)                 # 锁梁（左右两柱 + 顶横）
    c.rect(7, 10, 8, 13, STEEL)
    c.rect(4, 10, 8, 10, STEEL)
    c.rect(6, 16, 6, 18, BLACK)                 # 钥匙孔
    c.outline()
    return c


def e_berserk():
    """狂战士：角盔 + 怒目 + 红须"""
    c = Cv()
    c.poly([(3, 2), (6, 8), (3, 8)], WHITE)     # 左角
    c.poly([(19, 2), (19, 8), (16, 8)], WHITE)  # 右角
    c.rrect(5, 6, 17, 12, 2, BROWN)             # 盔
    c.rect(5, 10, 17, 11, BROWN_D)
    c.rect(7, 7, 10, 7, BROWN_L)
    c.rect(11, 7, 11, 12, BROWN_D)              # 鼻梁
    c.rect(6, 12, 16, 15, SKIN)                 # 脸
    c.rect(7, 12, 9, 12, BLACK)                 # 怒眉
    c.put(8, 13, BLACK)
    c.rect(13, 12, 15, 12, BLACK)
    c.put(14, 13, BLACK)
    c.rrect(5, 14, 17, 20, 3, RED)              # 红须
    c.rect(8, 14, 14, 15, RED_L)                # 髭
    c.rect(10, 16, 12, 16, RED_D)               # 嘴
    c.rect(6, 19, 16, 20, RED_D)
    c.outline()
    return c


def e_aegis():
    """圣盾使：双翼 + 金盾白十字"""
    c = Cv()
    # 翼：自上而下向盾身收拢（左翼，右翼镜像）
    wing = [(5, 4, 7), (6, 3, 7), (7, 3, 8), (8, 4, 8), (9, 5, 8), (10, 6, 8), (11, 7, 8)]
    for y, a, b in wing:
        c.rect(a, y, b, y, WHITE)
        c.rect(23 - b, y, 23 - a, y, WHITE)
    for x, y in [(5, 7), (6, 7), (6, 9), (7, 9)]:          # 羽片分隔
        c.put(x, y, STEEL)
        c.put(23 - x, y, STEEL)
    # 金盾
    c.rect(8, 6, 15, 13, GOLD)
    c.rect(9, 14, 14, 15, GOLD)
    c.rect(10, 16, 13, 17, GOLD)
    c.rect(11, 18, 12, 18, GOLD)
    c.rect(8, 6, 15, 6, GOLD_L)
    c.rect(8, 6, 8, 13, GOLD_L)
    c.rect(14, 8, 15, 13, GOLD_D)
    c.rect(11, 8, 12, 15, WHITE)                # 白十字
    c.rect(9, 10, 14, 11, WHITE)
    c.outline()
    return c


def e_neko():
    """猫妖：黑猫脸 + 尖耳 + 金瞳 + 额间妖纹"""
    c = Cv()
    c.poly([(4, 3), (9, 8), (4, 9)], BLACK)     # 左耳
    c.poly([(18, 3), (18, 9), (13, 8)], BLACK)  # 右耳
    c.put(5, 5, PINK)
    c.put(17, 5, PINK)
    c.rrect(4, 8, 18, 18, 4, BLACK)             # 脸
    c.rect(8, 11, 9, 12, GOLD)                  # 金瞳
    c.put(8, 11, GOLD_L)
    c.put(9, 12, BLACK)
    c.rect(13, 11, 14, 12, GOLD)
    c.put(13, 11, GOLD_L)
    c.put(14, 12, BLACK)
    c.put(11, 14, PINK)                         # 鼻
    c.put(10, 15, WHITE)                        # 嘴
    c.put(12, 15, WHITE)
    c.rect(10, 9, 12, 9, RED)                   # 额间妖纹
    c.put(11, 8, RED_L)
    c.put(3, 14, WHITE)                         # 胡须
    c.put(2, 15, WHITE)
    c.put(19, 14, WHITE)
    c.put(20, 15, WHITE)
    c.outline()
    return c


EMBLEMS = [
    ("drago", "小火龙", "red", e_drago, "x2"),
    ("sword", "剑士", "red", e_sword, "x1"),
    ("knight", "骑士", "blue", e_knight, "x1"),
    ("sister", "修女", "yellow", e_sister, "x1"),
    ("gambler", "赌徒", "red", e_gambler, "x1.5"),
    ("lucky", "幸运星", "yellow", e_lucky, "x2"),
    ("guard", "盾卫", "blue", e_guard, "x1.5"),
    ("greedy", "守财奴", "purple", e_greedy, "x3"),
    ("chain", "锁链师", "green", e_chain, "x1"),
    ("berserk", "狂战士", "red", e_berserk, "x2.5"),
    ("aegis", "圣盾使", "blue", e_aegis, "x2"),
    ("neko", "猫妖", "yellow", e_neko, "x1.5"),
]


def sheet(items, path, scale, badge=False):
    font = ImageFont.truetype(FONT, 16)
    bfont = ImageFont.truetype(FONT, 9 * scale)
    pad = 14
    cw = FACE * scale
    ch = FACE * scale
    cols = 6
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
    sheet(EMBLEMS, os.path.join(PREVIEW, "_sheet.png"), 8)
    sheet(EMBLEMS, os.path.join(PREVIEW, "_sheet_battle.png"), 3, badge=True)
    print("done (%s)" % ("已写入 assets/textures" if apply else "仅预览"))


if __name__ == "__main__":
    main()
