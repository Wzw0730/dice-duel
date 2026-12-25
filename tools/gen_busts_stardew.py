#!/usr/bin/env python3
"""星露谷风格半身像重绘（正式版）

单张输出到 assets/textures/bust_*.png（游戏实际读取位置），
对比拼图输出到 preview_busts/（_sheet.png 6× / _sheet_game_size.png 2×）。

画布 32×40（4:5，与游戏内 64×80 / 36×45 显示位兼容）。

风格要点：
  1. 头大身小（头高约占 55%）
  2. 1px 深棕黑描边（整体轮廓，向外描，不吃内部颜色）
  3. 眼睛 = 2×3 黑块 + 左上白高光，眉毛单独一条
  4. 平涂 + 少量阴影色块，无渐变
  5. 无底座，纯半身像，底部直接出画
"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 32, 40
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "preview_busts")          # 对比拼图
TEX = os.path.join(HERE, "..", "assets", "textures")     # 游戏实际素材

# ---------- 调色板 ----------
OUTLINE = (46, 30, 22)
SKIN = (247, 202, 164)
SKIN_D = (222, 163, 126)
BLUSH = (242, 152, 134)
WHITE = (252, 248, 240)
EYE = (38, 28, 26)
MOUTH = (150, 62, 54)
TONGUE = (226, 110, 100)

STONE = (135, 135, 128)
STONE_D = (98, 98, 94)
STONE_L = (176, 176, 168)

HAIR_B = (122, 78, 44)      # 玩家棕发
HAIR_BD = (88, 54, 30)
HAIR_BL = (158, 108, 64)

BRONZE = (140, 96, 50)      # 薇拉发色 / 皮甲
BRONZE_D = (100, 66, 32)
BRONZE_L = (182, 132, 76)

GOLD = (216, 170, 60)
GOLD_D = (162, 122, 34)
GOLD_L = (246, 214, 110)

RED = (192, 57, 43)
RED_D = (140, 35, 26)
RED_L = (231, 110, 92)

BLUE = (52, 110, 176)
BLUE_D = (36, 74, 122)

PURPLE = (122, 66, 158)
PURPLE_D = (86, 44, 116)
PURPLE_L = (158, 100, 196)
DEEP = (60, 34, 92)
BLACK = (24, 18, 22)

CREAM = (246, 236, 213)
CREAM_D = (214, 196, 158)


class Cv:
    """稀疏像素画布：坐标 -> RGBA"""

    def __init__(self):
        self.p = {}

    def put(self, x, y, c):
        self.p[(x, y)] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.p[(x, y)] = c

    def rrect(self, x0, y0, x1, y1, r, c):
        """圆角矩形（四角按半径 r 削圆）"""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                dx = min(x - x0, x1 - x)
                dy = min(y - y0, y1 - y)
                if dx < r and dy < r and (r - dx - 0.5) ** 2 + (r - dy - 0.5) ** 2 > r * r:
                    continue
                self.p[(x, y)] = c

    def ellipse(self, x0, y0, x1, y1, c):
        """实心椭圆"""
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0 + 1) / 2.0, (y1 - y0 + 1) / 2.0
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    self.p[(x, y)] = c

    def outline(self, c=OUTLINE):
        """向外描 1px 轮廓：在贴着剪影的透明像素上落色，不改动内部颜色"""
        solid = set(self.p)
        add = []
        for (x, y) in solid:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if n not in solid:
                    add.append(n)
        for n in add:
            self.p[n] = c

    def img(self):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for (x, y), c in self.p.items():
            if 0 <= x < W and 0 <= y < H:
                im.putpixel((x, y), c)
        return im


# ---------- 通用部件 ----------
def head(c, x0=9, y0=8, x1=22, y1=24, r=4, skin=SKIN, shade=SKIN_D, ears=True):
    c.rrect(x0, y0, x1, y1, r, skin)
    if ears:
        c.rect(x0 - 1, y0 + 7, x0 - 1, y0 + 10, skin)
        c.rect(x1 + 1, y0 + 7, x1 + 1, y0 + 10, skin)
        c.put(x0 - 1, y0 + 8, shade)
        c.put(x1 + 1, y0 + 8, shade)
    for x in range(x0 + r, x1 - r + 1):      # 下颌暗边
        c.put(x, y1, shade)
    c.rect(14, y1, 17, y1 + 3, shade)        # 脖子


def eyes(c, y, xl=12, xr=18, h=3, brow=None, lash=False):
    for x in (xl, xr):
        c.rect(x, y, x + 1, y + h - 1, EYE)
        c.put(x, y, WHITE)
    if lash:
        c.put(xl - 1, y, EYE)
        c.put(xr + 2, y, EYE)
    if brow:
        c.rect(xl, y - 2, xl + 1, y - 2, brow)
        c.rect(xr, y - 2, xr + 1, y - 2, brow)


def blush(c, y, xl=10, xr=20, w=2):
    c.rect(xl, y, xl + w - 1, y, BLUSH)
    c.rect(xr, y, xr + w - 1, y, BLUSH)


def smile(c, y, x0=14, x1=17, col=MOUTH):
    c.rect(x0, y, x1, y, col)
    c.put(x0 - 1, y - 1, col)
    c.put(x1 + 1, y - 1, col)


def torso(c, col, y0=28, half=12, grow=3, top_half=7):
    """肩部梯形：顶部窄，向下 3 行内展开；画到画布外，底部不出描边"""
    for y in range(y0, H + 2):
        t = min(1.0, (y - y0) / float(grow))
        h = int(round(top_half + t * (half - top_half)))
        c.rect(16 - h, y, 15 + h, y, col)


def paint_where(c, rows, col):
    """只给已存在的像素换色（用于条纹/腰带等不越界的叠加）"""
    for y in rows:
        for x in range(W):
            if (x, y) in c.p:
                c.put(x, y, col)


# ---------- 1. 新手 · 阿布 ----------
def bust_abu():
    c = Cv()
    torso(c, BLUE, y0=28, half=12, top_half=7)
    paint_where(c, (31, 32), WHITE)          # 蓝白条纹
    paint_where(c, (33,), CREAM_D)
    paint_where(c, (37, 38), WHITE)
    paint_where(c, (39,), CREAM_D)
    # 圆领
    c.rect(12, 28, 19, 28, WHITE)
    c.rect(13, 29, 18, 29, WHITE)
    c.rect(13, 30, 18, 30, BLUE_D)
    head(c, x0=9, y0=9, x1=22, y1=24, r=5)
    # 歪戴灰帽
    c.rrect(8, 4, 23, 11, 4, STONE)
    c.rect(8, 10, 23, 11, STONE_D)
    c.rect(11, 5, 17, 5, STONE_L)
    c.rect(4, 11, 12, 12, STONE_D)           # 帽檐向左探（歪）
    c.put(4, 11, STONE)
    # 帽檐下露出的鬓发
    c.rect(9, 12, 10, 14, HAIR_B)
    c.rect(21, 12, 22, 14, HAIR_B)
    c.rect(13, 12, 14, 12, HAIR_B)
    c.rect(19, 12, 20, 12, HAIR_B)
    eyes(c, 16, xl=12, xr=18)
    blush(c, 19, 10, 20)
    # 张嘴笑
    c.rect(14, 21, 17, 21, MOUTH)
    c.put(13, 20, MOUTH)
    c.put(18, 20, MOUTH)
    c.rect(15, 22, 16, 22, TONGUE)
    c.outline()
    return c.img()


# ---------- 2. 老手 · 薇拉 ----------
def bust_vera():
    c = Cv()
    # 贴头短发底（不再向两侧堆体积）
    c.rrect(9, 5, 22, 16, 5, BRONZE)
    # 头顶发髻
    c.ellipse(13, 1, 19, 6, BRONZE)
    c.rect(15, 5, 19, 6, BRONZE_D)           # 发髻下缘暗部
    c.rect(14, 2, 16, 2, BRONZE_L)           # 发髻高光
    c.rect(14, 6, 18, 6, RED)                # 发绳
    head(c, x0=10, y0=9, x1=21, y1=24, r=4, ears=False)
    # 斜分刘海
    c.rect(10, 8, 21, 11, BRONZE)
    c.rect(15, 12, 21, 12, BRONZE)
    c.rect(10, 12, 12, 12, BRONZE)
    c.rect(13, 12, 14, 12, SKIN_D)           # 刘海下的额头阴影
    c.rect(11, 9, 18, 9, BRONZE_L)           # 发丝高光
    c.put(12, 10, BRONZE_L)
    c.put(13, 10, BRONZE_L)
    # 鬓发：上宽下窄，收成 1px
    c.rect(9, 12, 10, 15, BRONZE)
    c.rect(9, 16, 9, 19, BRONZE)
    c.rect(21, 13, 22, 15, BRONZE)
    c.rect(22, 16, 22, 19, BRONZE)
    c.put(9, 19, BRONZE_D)
    c.put(22, 19, BRONZE_D)
    eyes(c, 16, xl=12, xr=17, brow=BRONZE_D, lash=True)
    blush(c, 19, 11, 18)
    # 自信浅笑（单侧上扬）
    c.rect(14, 21, 16, 21, MOUTH)
    c.put(17, 20, MOUTH)
    c.put(22, 21, GOLD)                      # 耳环
    # 皮甲 + V 领 + 斜挎带 + 金扣
    torso(c, BRONZE_D, y0=27, half=13, top_half=8)
    c.rect(14, 27, 17, 28, SKIN_D)
    c.rect(15, 29, 16, 29, SKIN_D)
    for i in range(10):
        c.put(7 + i, 29 + i // 2, BRONZE)
        c.put(8 + i, 29 + i // 2, BRONZE)
    c.put(15, 32, GOLD)
    c.put(17, 35, GOLD)
    c.outline()
    return c.img()


# ---------- 3. 赌王 · 福尔摩沙 ----------
def bust_formosa():
    c = Cv()
    # 红羽毛（略向外弯）
    c.put(24, 0, RED_L)
    c.rect(23, 1, 24, 2, RED)
    c.rect(23, 3, 25, 6, RED)
    c.rect(23, 7, 24, 8, RED)
    c.rect(23, 2, 23, 7, RED_L)
    c.rect(25, 4, 25, 6, RED_D)
    # 礼帽
    c.rect(10, 2, 21, 9, GOLD)
    c.rect(10, 7, 21, 8, RED_D)              # 帽带
    c.rect(11, 3, 12, 6, GOLD_L)
    c.rect(5, 9, 26, 11, GOLD_D)             # 宽帽檐
    c.rect(6, 9, 25, 9, GOLD)
    head(c, x0=9, y0=11, x1=22, y1=25, r=4)
    c.rect(10, 12, 21, 12, SKIN_D)           # 帽檐投影
    # 金发侧缕
    c.rect(8, 12, 9, 18, GOLD)
    c.rect(22, 12, 23, 18, GOLD)
    # 眼罩（右眼）+ 系带
    c.rect(17, 15, 19, 17, EYE)
    c.rect(10, 14, 16, 14, EYE)
    c.put(20, 15, EYE)
    c.put(21, 16, EYE)
    c.put(22, 16, EYE)
    # 左眼 + 挑眉
    c.rect(12, 15, 13, 17, EYE)
    c.put(12, 15, WHITE)
    c.rect(11, 13, 13, 13, GOLD_D)
    # 小胡子
    c.rect(13, 20, 18, 20, HAIR_BD)
    c.put(12, 19, HAIR_BD)
    c.put(19, 19, HAIR_BD)
    # 咧嘴笑（露齿）
    c.rect(13, 21, 18, 22, EYE)
    c.rect(14, 21, 17, 21, WHITE)
    # 紫金外套 + 白衬衫 + 红领结（肩线上移一格，脖子收短）
    torso(c, PURPLE, y0=28, half=12, top_half=7)
    c.rect(13, 28, 18, 30, WHITE)
    c.rect(14, 28, 17, 28, CREAM_D)
    c.rect(14, 29, 17, 30, RED)
    c.put(15, 30, RED_D)
    c.put(16, 30, RED_D)
    c.rect(12, 29, 13, 32, GOLD)             # 左翻领
    c.rect(18, 29, 19, 32, GOLD)
    c.rect(12, 32, 13, 32, GOLD_D)
    c.rect(18, 32, 19, 32, GOLD_D)
    c.put(15, 34, GOLD)
    c.put(16, 36, GOLD)
    c.outline()
    return c.img()


# ---------- 4. 无尽 · 影主 ----------
def bust_shadow():
    c = Cv()
    # 长袍（深紫）+ 中缝 + 金肩饰
    torso(c, DEEP, y0=26, half=14, top_half=9)
    c.rect(15, 26, 16, 39, PURPLE)
    c.rect(14, 26, 14, 39, PURPLE_D)
    c.rect(17, 26, 17, 39, PURPLE_D)
    c.rect(3, 29, 8, 30, GOLD)
    c.rect(23, 29, 28, 30, GOLD)
    c.rect(3, 30, 8, 30, GOLD_D)
    c.rect(23, 30, 28, 30, GOLD_D)
    c.put(15, 32, GOLD)
    c.put(16, 35, GOLD)
    # 兜帽外层：尖顶 + 底部向两肩垂开
    for y, a, b in [(1, 14, 17), (2, 12, 19), (3, 11, 20), (4, 10, 21), (5, 9, 22),
                    (6, 8, 23), (7, 8, 23)]:
        c.rect(a, y, b, y, PURPLE_D)
    c.rect(7, 8, 24, 21, PURPLE_D)
    c.rect(6, 22, 25, 24, PURPLE_D)
    c.rect(5, 24, 26, 25, PURPLE_D)
    c.rect(7, 26, 24, 26, PURPLE_D)
    # 兜帽内层
    c.rect(11, 5, 20, 5, PURPLE)
    c.rect(10, 6, 21, 6, PURPLE)
    c.rect(9, 7, 22, 21, PURPLE)
    c.rect(10, 22, 21, 22, PURPLE)
    c.rect(10, 8, 10, 20, PURPLE_L)          # 内缘左侧受光
    c.rect(11, 6, 13, 6, PURPLE_L)
    # 脸：纯黑阴影 + 一圈金边
    c.rrect(10, 9, 21, 22, 5, GOLD_D)
    c.rrect(11, 10, 20, 21, 4, BLACK)
    # 金瞳
    for ex in (13, 17):
        c.rect(ex, 14, ex + 1, 16, GOLD)
        c.put(ex, 14, GOLD_L)
    c.outline()
    return c.img()


# ---------- 5. 玩家 ----------
def bust_player():
    c = Cv()
    # 头发后层 + 刺猬头发梢
    c.rrect(8, 4, 23, 19, 5, HAIR_B)
    for x in (10, 13, 16, 19):
        c.put(x, 2, HAIR_B)
        c.put(x, 3, HAIR_B)
        c.put(x + 1, 3, HAIR_BD)
    head(c, x0=9, y0=9, x1=22, y1=24, r=4)
    # 刘海
    c.rect(9, 8, 22, 10, HAIR_B)
    c.rect(9, 11, 11, 12, HAIR_B)
    c.rect(20, 11, 22, 12, HAIR_B)
    c.rect(11, 8, 18, 8, HAIR_BL)
    # 红头带 + 飘带
    c.rect(8, 11, 23, 12, RED)
    c.rect(8, 12, 23, 12, RED_D)
    c.rect(24, 12, 26, 16, RED_D)
    c.put(24, 12, RED)
    c.put(25, 17, RED_D)
    c.put(26, 17, RED)
    eyes(c, 16, xl=12, xr=18, brow=HAIR_BD)
    blush(c, 19, 10, 20)
    smile(c, 21)
    # 红围巾
    c.rect(8, 26, 23, 28, RED)
    c.rect(8, 28, 23, 28, RED_D)
    c.rect(18, 29, 21, 34, RED_D)
    c.rect(18, 29, 19, 34, RED)
    # 短衣 + 腰带
    torso(c, HAIR_B, y0=29, half=12, top_half=7)
    c.rect(8, 29, 17, 29, RED_D)
    c.rect(18, 29, 21, 29, RED)
    c.rect(14, 30, 14, 39, HAIR_BD)          # 衣襟
    paint_where(c, (35, 36), HAIR_BD)
    c.rect(15, 35, 16, 36, GOLD)             # 带扣
    c.outline()
    return c.img()


# ---------- 预览拼图 ----------
def sheet(items, path, scale=6, bg=(74, 48, 28)):
    font = ImageFont.truetype(
        os.path.join(HERE, "..", "assets", "fonts",
                     "fusion-pixel-12px-proportional-zh_hans.ttf"),
        16 if scale >= 4 else 10)
    pad = 14
    cw, ch = W * scale, H * scale
    img = Image.new("RGBA", (len(items) * (cw + pad) + pad, ch + 60), bg + (255,))
    d = ImageDraw.Draw(img)
    for i, (name, _, im, card_bg) in enumerate(items):
        x = pad + i * (cw + pad)
        d.rounded_rectangle((x - 6, 8, x + cw + 6, ch + 18), 6, fill=card_bg + (255,))
        big = im.resize((cw, ch), Image.NEAREST)
        img.paste(big, (x, 14), big)
        tw = d.textlength(name, font=font)
        d.text((x + (cw - tw) / 2, ch + 26), name, font=font, fill=(246, 236, 213))
    img.save(path)


def main():
    os.makedirs(OUT, exist_ok=True)
    items = [
        ("新手 · 阿布", "bust_stone", bust_abu(), (109, 72, 40)),
        ("老手 · 薇拉", "bust_bronze", bust_vera(), (109, 72, 40)),
        ("赌王 · 福尔摩沙", "bust_gold", bust_formosa(), (109, 72, 40)),
        ("无尽 · 影主", "bust_endless", bust_shadow(), (81, 55, 110)),
        ("玩家", "bust_wood", bust_player(), (109, 72, 40)),
    ]
    for _, fn, im, _ in items:
        im.save(os.path.join(TEX, fn + ".png"))
        print("  +", fn + ".png")
    sheet(items, os.path.join(OUT, "_sheet.png"))
    sheet(items, os.path.join(OUT, "_sheet_game_size.png"), scale=2)
    print("  + _sheet.png / _sheet_game_size.png")


if __name__ == "__main__":
    main()
