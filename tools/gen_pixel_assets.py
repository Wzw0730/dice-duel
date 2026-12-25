#!/usr/bin/env python3
"""dice-duel 像素素材生成器：生成全部 PNG 贴图 + WAV 音效。
用法: python3 tools/gen_pixel_assets.py
输出: assets/textures/*.png, assets/audio/*.wav
"""
import math
import os
import random
import struct
import wave

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "assets", "textures")
AUD = os.path.join(ROOT, "assets", "audio")
os.makedirs(TEX, exist_ok=True)
os.makedirs(AUD, exist_ok=True)

# ---------- 调色板 ----------
PAL = {
    "wood_dark": (74, 48, 28), "wood": (109, 72, 40), "wood_light": (139, 96, 55),
    "wood_edge": (58, 37, 21),
    "parchment": (246, 236, 213), "parchment_dark": (222, 205, 168), "parchment_edge": (185, 138, 74),
    "brick_dark": (74, 34, 30), "brick": (106, 48, 40), "brick_light": (128, 62, 50),
    "red": (192, 57, 43), "red_dark": (140, 35, 26), "red_light": (231, 110, 92),
    "blue": (52, 110, 176), "blue_dark": (36, 74, 122), "blue_light": (106, 165, 224),
    "yellow": (222, 168, 52), "yellow_dark": (166, 120, 30), "yellow_light": (245, 210, 120),
    "purple": (122, 66, 158), "purple_dark": (86, 44, 116),
    "deep": (60, 34, 92), "deeper": (40, 22, 64),
    "white": (250, 247, 238), "black": (32, 26, 22), "gray": (150, 145, 138),
    "gray_dark": (95, 91, 86), "gray_light": (208, 204, 196),
    "stone": (135, 135, 128), "stone_dark": (98, 98, 94),
    "bronze": (140, 96, 50), "bronze_dark": (100, 66, 32),
    "gold": (216, 170, 60), "gold_dark": (162, 122, 34),
    "green": (78, 150, 80), "green_dark": (52, 106, 56),
    "pink": (222, 130, 130),
    "skin": (238, 190, 150),
}

SKIN = PAL["skin"]
OUT = PAL["black"]

def px(d, x, y, c):
    d.point((x, y), fill=c)

def rect(d, x0, y0, x1, y1, c):
    d.rectangle((x0, y0, x1, y1), fill=c)

def outline(d, x0, y0, x1, y1, c):
    d.rectangle((x0, y0, x1, y1), outline=c)

def save(img, name):
    img.save(os.path.join(TEX, name))
    print("  +", name)

def font8():
    try:
        return ImageFont.truetype(os.path.join(ROOT, "assets", "fonts",
            "fusion-pixel-12px-proportional-zh_hans.ttf"), 8)
    except Exception:
        return ImageFont.load_default()

def font12():
    try:
        return ImageFont.truetype(os.path.join(ROOT, "assets", "fonts",
            "fusion-pixel-12px-proportional-zh_hans.ttf"), 12)
    except Exception:
        return ImageFont.load_default()

# ---------- 骰面 24×24 ----------
FACE = 24
PIP = {  # 数字面 pip 坐标（3×3 网格，中心 12,12）
    1: [(12, 12)],
    2: [(7, 7), (17, 17)],
    3: [(7, 7), (12, 12), (17, 17)],
    4: [(7, 7), (17, 7), (7, 17), (17, 17)],
    5: [(7, 7), (17, 7), (12, 12), (7, 17), (17, 17)],
    6: [(7, 7), (17, 7), (7, 12), (17, 12), (7, 17), (17, 17)],
}

def _tint(c, f):
    """按系数缩放 RGB 生成亮/暗变体（f>1 提亮，f<1 压暗）"""
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])

SKIN_D = _tint(SKIN, 0.82)

def base_face(color):
    """骰面底板：立方体的一个面——4px 圆角 + 左上高光边 + 右下暗边"""
    img = Image.new("RGBA", (FACE, FACE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    hi, lo = _tint(color, 1.45), _tint(color, 0.55)
    rect(d, 1, 1, 22, 22, PAL["white"])
    outline(d, 0, 0, 23, 23, color)
    # 4px 圆角：四角挖空 dx+dy<=3 的像素（约 3px 半径的阶梯圆弧）
    for cx, cy in [(0, 0), (23, 0), (0, 23), (23, 23)]:
        for dx in range(4):
            for dy in range(4):
                if dx + dy <= 3:
                    px(d, cx + (dx if cx == 0 else -dx),
                       cy + (dy if cy == 0 else -dy), (0, 0, 0, 0))
    # 左上高光 / 右下暗边（顶光立体感）
    for x in range(3, 21):
        px(d, x, 1, hi)
        px(d, x, 22, lo)
    for y in range(3, 21):
        px(d, 1, y, hi)
        px(d, 22, y, lo)
    return img, d

def face_blank():
    img, d = base_face(PAL["gray_dark"])
    for i in range(6, 18):
        px(d, i, i + 1, PAL["gray"])
        px(d, 23 - i, i + 1, PAL["gray"])
    save(img, "face_blank.png")

def face_weapon(weapon_type):
    """武器面三种类型可辨识：攻=红底剑、盾=蓝底盾牌、疗=黄底红心"""
    if weapon_type == "attack":
        img, d = base_face(PAL["red"])
        # 剑：白刃从左下到右上
        for t in range(12):
            rect(d, 6 + t, 16 - t, 7 + t, 17 - t, PAL["white"])
            px(d, 6 + t, 17 - t, PAL["parchment_dark"])   # 刃下侧阴影
        rect(d, 17, 4, 18, 6, PAL["parchment"])           # 剑尖
        rect(d, 3, 17, 9, 18, PAL["yellow"])              # 护手
        rect(d, 4, 19, 6, 21, PAL["wood_dark"])           # 剑柄
        px(d, 3, 22, PAL["yellow"])                       # 柄尾
    elif weapon_type == "shield":
        img, d = base_face(PAL["blue"])
        # 盾牌：上宽下尖
        rect(d, 6, 4, 17, 12, PAL["blue_light"])
        rect(d, 7, 13, 16, 14, PAL["blue_light"])
        rect(d, 9, 15, 14, 16, PAL["blue_light"])
        rect(d, 11, 17, 12, 18, PAL["blue_light"])
        rect(d, 11, 6, 12, 14, PAL["white"])              # 白十字
        rect(d, 8, 8, 15, 9, PAL["white"])
        outline(d, 6, 4, 17, 12, PAL["blue_dark"])
    else:  # heal
        img, d = base_face(PAL["yellow"])
        # 红心：两瓣 + 渐收三角
        rect(d, 5, 5, 10, 8, PAL["red"])
        rect(d, 13, 5, 18, 8, PAL["red"])
        rect(d, 5, 8, 18, 11, PAL["red"])
        for t in range(1, 6):
            rect(d, 5 + t, 11 + t, 18 - t, 11 + t, PAL["red"])
        rect(d, 11, 16, 12, 17, PAL["red"])
        rect(d, 7, 6, 8, 7, PAL["red_light"])             # 高光
        rect(d, 6, 11, 17, 11, PAL["red_dark"])           # 分界线
    save(img, "face_weapon_%s.png" % weapon_type)

def face_number(n):
    img, d = base_face(PAL["black"])
    for (x, y) in PIP[n]:
        rect(d, x - 1, y - 1, x, y, PAL["black"])
    save(img, f"face_num_{n}.png")

# ---------- 角色骰专属徽记（按角色 id 出图，24×24） ----------
def emblem(color_key, cid, fn):
    """底板用角色颜色的 base_face，徽记按角色绘制"""
    img, d = base_face(PAL[color_key])
    fn(img, d)
    save(img, f"face_char_{cid}.png")

def f_drago(img, d):        # 小火龙：龙头+喷火
    rect(d, 5, 7, 14, 16, PAL["red_light"])       # 头
    rect(d, 6, 4, 8, 7, PAL["white"])             # 角
    rect(d, 14, 10, 17, 14, PAL["red_light"])     # 吻部
    rect(d, 13, 14, 17, 15, PAL["red_dark"])      # 张开的下颚
    rect(d, 9, 10, 10, 11, PAL["white"])          # 眼
    px(d, 10, 10, PAL["black"])
    px(d, 15, 12, PAL["red_dark"])                # 鼻孔
    rect(d, 17, 12, 20, 13, PAL["yellow"])        # 火焰
    px(d, 19, 11, PAL["yellow_light"]); px(d, 20, 14, PAL["yellow"])
    px(d, 21, 12, PAL["yellow_light"]); px(d, 18, 10, PAL["yellow_light"])

def f_sword(img, d):        # 剑士：交叉双剑
    for t in range(10):
        rect(d, 5 + t, 15 - t, 6 + t, 15 - t, PAL["gray"])
        px(d, 5 + t, 16 - t, PAL["gray_dark"])
        px(d, 6 + t, 14 - t, PAL["white"])
        rect(d, 17 - t, 15 - t, 18 - t, 15 - t, PAL["gray"])
        px(d, 18 - t, 16 - t, PAL["gray_dark"])
        px(d, 17 - t, 14 - t, PAL["white"])
    rect(d, 4, 16, 6, 18, PAL["yellow"])
    rect(d, 17, 16, 19, 18, PAL["yellow"])
    px(d, 4, 19, PAL["yellow_dark"]); px(d, 19, 19, PAL["yellow_dark"])

def f_knight(img, d):       # 骑士：面甲头盔+顶羽
    rect(d, 10, 4, 13, 7, PAL["red_light"])       # 羽饰
    rect(d, 7, 8, 16, 17, PAL["gray_light"])      # 盔体
    rect(d, 7, 8, 16, 9, PAL["white"])
    rect(d, 8, 12, 15, 13, PAL["black"])          # 面甲缝
    for x in range(9, 15, 2):
        px(d, x, 12, PAL["gray_light"])           # 缝隙透孔
    rect(d, 7, 17, 16, 17, PAL["gray"])

def f_sister(img, d):       # 修女：白头巾
    rect(d, 8, 7, 15, 8, PAL["white"])            # 巾顶
    rect(d, 8, 7, 8, 15, PAL["white"]); rect(d, 15, 7, 15, 15, PAL["white"])
    rect(d, 9, 9, 14, 14, PAL["skin"])            # 脸
    px(d, 10, 11, PAL["black"]); px(d, 13, 11, PAL["black"])
    rect(d, 11, 13, 12, 13, PAL["red_light"])     # 嘴
    rect(d, 8, 16, 15, 16, PAL["white"])          # 巾底

def f_gambler(img, d):      # 赌徒：两颗骰子
    outline(d, 5, 6, 11, 12, PAL["black"]); rect(d, 6, 7, 10, 11, PAL["white"])
    px(d, 8, 9, PAL["black"])                     # 1 点
    outline(d, 12, 11, 18, 17, PAL["black"]); rect(d, 13, 12, 17, 16, PAL["white"])
    px(d, 14, 13, PAL["black"]); px(d, 16, 15, PAL["black"]); px(d, 14, 15, PAL["black"])

def f_lucky(img, d):        # 幸运星：四芒星
    rect(d, 11, 6, 12, 17, PAL["yellow_dark"])
    rect(d, 6, 11, 17, 12, PAL["yellow_dark"])
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        px(d, 11 + dx, 10 + dy, PAL["yellow"])
        px(d, 11 + dx * 3, 11 + dy * 3, PAL["yellow_light"])
    rect(d, 11, 11, 12, 12, PAL["white"])
    px(d, 7, 7, PAL["yellow_light"]); px(d, 16, 7, PAL["yellow_light"])
    px(d, 7, 16, PAL["yellow_light"]); px(d, 16, 16, PAL["yellow_light"])

def f_guard(img, d):        # 盾卫：鸢盾+人字纹
    rect(d, 6, 5, 17, 12, PAL["blue_light"])
    rect(d, 7, 13, 16, 14, PAL["blue_light"])
    rect(d, 9, 15, 14, 16, PAL["blue_light"])
    rect(d, 11, 17, 12, 18, PAL["blue_light"])
    for t in range(5):                            # 白色人字纹
        px(d, 8 + t, 10 - t, PAL["white"]); px(d, 15 - t, 10 - t, PAL["white"])
    outline(d, 6, 5, 17, 12, PAL["blue_dark"])

def f_greedy(img, d):       # 守财奴：钱袋+金币
    rect(d, 10, 7, 13, 9, PAL["purple_dark"])     # 袋口
    rect(d, 9, 9, 14, 9, PAL["white"])            # 束绳
    rect(d, 7, 10, 16, 18, PAL["purple_dark"])    # 袋身
    rect(d, 8, 10, 15, 10, PAL["white"])
    rect(d, 11, 13, 14, 16, PAL["gold"])          # 露出的金币
    px(d, 12, 14, PAL["gold_dark"])

def f_chain(img, d):        # 锁链师：双连环扣
    outline(d, 5, 6, 13, 14, PAL["gray_light"])
    outline(d, 7, 8, 11, 12, PAL["gray_light"])
    for x, y in ((5, 6), (13, 6), (5, 14), (13, 14)):
        px(d, x, y, (0, 0, 0, 0))                 # 环1圆角
    outline(d, 10, 9, 18, 17, PAL["yellow_light"])
    outline(d, 12, 11, 16, 15, PAL["yellow_light"])
    for x, y in ((10, 9), (18, 9), (10, 17), (18, 17)):
        px(d, x, y, (0, 0, 0, 0))                 # 环2圆角
    outline(d, 5, 6, 13, 8, PAL["gray_light"])    # 环1压在环2上
    outline(d, 5, 8, 7, 14, PAL["gray_light"])

def f_bird(img, d):         # 呆呆鸟：圆头大嘴
    rect(d, 6, 6, 17, 17, PAL["red_light"])       # 圆头
    rect(d, 8, 9, 10, 11, PAL["white"]); px(d, 9, 10, PAL["black"])
    rect(d, 13, 9, 15, 11, PAL["white"]); px(d, 14, 10, PAL["black"])
    rect(d, 9, 13, 14, 16, PAL["yellow_light"])   # 大嘴
    rect(d, 9, 16, 14, 16, PAL["yellow_dark"])

def f_shield_s(img, d):     # 小盾牌：圆盾+盾脐
    rect(d, 6, 6, 17, 17, PAL["blue_light"])
    rect(d, 7, 7, 16, 16, PAL["white"])
    rect(d, 8, 8, 15, 15, PAL["blue_light"])
    rect(d, 10, 10, 13, 13, PAL["gold"])          # 盾脐
    outline(d, 6, 6, 17, 17, PAL["blue_dark"])

def f_sprout(img, d):       # 奶苗：双叶新芽
    rect(d, 11, 11, 12, 17, PAL["green_dark"])    # 茎
    rect(d, 7, 9, 11, 11, PAL["green"])           # 左叶
    rect(d, 6, 10, 7, 12, PAL["green"])
    rect(d, 12, 8, 16, 10, _tint(PAL["green"], 1.3))   # 右叶
    rect(d, 16, 9, 17, 11, _tint(PAL["green"], 1.3))
    rect(d, 7, 18, 16, 18, PAL["bronze"])         # 土面

def f_mane(img, d):         # 红鬃：马头+飘鬃
    rect(d, 6, 8, 14, 13, PAL["bronze"])          # 头
    rect(d, 10, 13, 16, 17, PAL["bronze"])        # 颈
    rect(d, 3, 10, 6, 13, _tint(PAL["bronze"], 1.3))   # 吻部
    rect(d, 11, 5, 12, 8, PAL["bronze"])          # 耳
    outline(d, 6, 8, 14, 13, PAL["bronze_dark"])
    outline(d, 10, 13, 16, 17, PAL["bronze_dark"])
    px(d, 10, 10, PAL["black"])                   # 眼
    px(d, 4, 12, PAL["bronze_dark"])              # 鼻孔
    px(d, 14, 6, PAL["red_light"]); px(d, 15, 7, PAL["red_light"])
    px(d, 15, 9, PAL["red_light"]); px(d, 16, 10, PAL["red_light"])
    px(d, 16, 12, PAL["red_light"]); px(d, 16, 14, PAL["red_light"])
    px(d, 15, 15, PAL["red_light"]); px(d, 15, 16, PAL["red_light"])

def f_wall(img, d):         # 铁壁：砖墙
    rect(d, 5, 6, 18, 17, PAL["blue_dark"])
    for y in (8, 11, 14):
        rect(d, 5, y, 18, y, PAL["blue_light"])   # 灰缝
    rect(d, 11, 6, 11, 7, PAL["blue_light"])
    rect(d, 8, 9, 8, 10, PAL["blue_light"]); rect(d, 15, 9, 15, 10, PAL["blue_light"])
    rect(d, 11, 12, 11, 13, PAL["blue_light"])
    rect(d, 8, 15, 8, 16, PAL["blue_light"]); rect(d, 15, 15, 15, 16, PAL["blue_light"])

def f_dove(img, d):         # 白鸽：衔枝剪影
    rect(d, 6, 10, 15, 14, PAL["white"])          # 身
    outline(d, 6, 10, 15, 14, PAL["gray_dark"])
    rect(d, 13, 7, 17, 10, PAL["white"])          # 头
    outline(d, 13, 7, 17, 10, PAL["gray_dark"])
    rect(d, 8, 7, 12, 9, PAL["parchment"])        # 翅
    outline(d, 8, 7, 12, 9, PAL["gray_dark"])
    rect(d, 3, 10, 6, 14, PAL["parchment"])       # 尾
    outline(d, 3, 10, 6, 14, PAL["gray_dark"])
    px(d, 18, 8, PAL["yellow_dark"])              # 喙
    px(d, 15, 8, PAL["black"])                    # 眼
    px(d, 18, 11, PAL["green"])                   # 衔枝
    px(d, 19, 12, PAL["green"]); px(d, 20, 12, _tint(PAL["green"], 1.3))

def f_burst(img, d):        # 爆炎：爆炸星芒
    rect(d, 11, 5, 12, 9, PAL["yellow"]); rect(d, 11, 14, 12, 18, PAL["yellow"])
    rect(d, 5, 11, 9, 12, PAL["yellow"]); rect(d, 14, 11, 18, 12, PAL["yellow"])
    px(d, 8, 8, PAL["yellow_light"]); px(d, 7, 7, PAL["yellow_light"])
    px(d, 15, 8, PAL["yellow_light"]); px(d, 16, 7, PAL["yellow_light"])
    px(d, 8, 15, PAL["yellow_light"]); px(d, 7, 16, PAL["yellow_light"])
    px(d, 15, 15, PAL["yellow_light"]); px(d, 16, 16, PAL["yellow_light"])
    rect(d, 10, 10, 13, 13, PAL["white"])         # 爆心

def f_scales(img, d):       # 龙鳞：鳞片叠弧
    rect(d, 5, 6, 18, 17, PAL["blue_dark"])
    for row, y in enumerate((7, 10, 13, 16)):
        xs = (5, 11, 17) if row % 2 == 0 else (8, 14)
        for x in xs:
            rect(d, x, y, x + 4, y, PAL["blue_light"])
            px(d, x + 1, y + 1, PAL["blue_light"]); px(d, x + 3, y + 1, PAL["blue_light"])
            px(d, x + 2, y + 1, PAL["blue_light"])

def f_fortune(img, d):      # 福运：方孔铜钱
    rect(d, 6, 6, 17, 17, _tint(PAL["gold"], 1.35))
    outline(d, 6, 6, 17, 17, PAL["gold_dark"])
    for x, y in ((7, 7), (16, 7), (7, 16), (16, 16)):
        px(d, x, y, _tint(PAL["gold"], 1.35))     # 抹圆角
    rect(d, 10, 10, 13, 13, PAL["gold"])          # 方孔
    outline(d, 10, 10, 13, 13, PAL["gold_dark"])

def f_berserk(img, d):      # 狂战士：双刃战斧
    rect(d, 11, 3, 12, 20, PAL["bronze"])              # 柄
    outline(d, 11, 3, 12, 20, PAL["bronze_dark"])
    rect(d, 11, 2, 12, 2, PAL["gold"])                 # 金柄头
    # 左刃：上宽下窄梯形（外缘收尖）
    for i, w in enumerate([7, 7, 6, 6, 5, 4, 3]):
        y = 5 + i
        rect(d, 11 - w, y, 10, y, PAL["gray_light"])
        px(d, 11 - w, y, PAL["white"])                 # 外缘白刃
        px(d, 10, y, PAL["gray"])
    rect(d, 4, 8, 10, 10, PAL["gray_light"])
    # 右刃镜像
    for i, w in enumerate([7, 7, 6, 6, 5, 4, 3]):
        y = 5 + i
        rect(d, 13, y, 12 + w, y, PAL["gray_light"])
        px(d, 12 + w, y, PAL["white"])
        px(d, 13, y, PAL["gray"])
    rect(d, 13, 8, 19, 10, PAL["gray_light"])
    px(d, 6, 11, PAL["red_dark"]); px(d, 17, 11, PAL["red_dark"])  # 血渍

def f_aegis(img, d):        # 圣盾使：圣十字鸢盾
    rect(d, 6, 5, 17, 14, PAL["blue"])                 # 盾身
    rect(d, 8, 15, 15, 17, PAL["blue"])
    rect(d, 10, 18, 13, 19, PAL["blue"])
    outline(d, 6, 5, 17, 14, PAL["gold"])              # 金边
    outline(d, 8, 15, 15, 17, PAL["gold"])
    outline(d, 10, 18, 13, 19, PAL["gold"])
    rect(d, 11, 6, 12, 16, PAL["white"])               # 十字竖
    rect(d, 7, 9, 16, 10, PAL["white"])                # 十字横
    px(d, 11, 2, PAL["gold"]); px(d, 12, 2, PAL["gold"])
    px(d, 11, 3, PAL["yellow_light"]); px(d, 12, 3, PAL["yellow_light"])  # 顶星

def _cat_face(d, body, dark, lite, eye_c, eye_core):
    """通用猫脸：三角耳 + 圆头 + 大杏眼 + ω 嘴 + 三对胡须（用户选定 C 版画法）"""
    # 三角耳（外深内粉）
    for ex, flip in [(5, 1), (18, -1)]:
        px(d, ex + 1, 3, dark)
        rect(d, ex, 4, ex + 2, 4, dark)
        rect(d, ex - 1 if flip > 0 else ex, 5, ex + 3 if flip > 0 else ex + 2, 5, dark)
        px(d, ex + 1, 4, PAL["pink"])          # 内耳粉
    # 圆润头：两侧微收腰
    rect(d, 4, 6, 19, 17, body)
    rect(d, 3, 8, 20, 15, body)
    outline(d, 4, 6, 19, 17, dark)
    outline(d, 3, 8, 20, 15, dark)
    # 补 outline 交叠处的空隙
    for x in range(5, 19):
        px(d, x, 6, dark); px(d, x, 17, dark)
    for y in range(9, 15):
        px(d, 3, y, dark); px(d, 20, y, dark)
    px(d, 4, 7, dark); px(d, 19, 7, dark); px(d, 4, 16, dark); px(d, 19, 16, dark)
    # 额头条纹（M 纹）
    px(d, 9, 7, dark); px(d, 10, 7, dark)
    px(d, 13, 7, dark); px(d, 14, 7, dark)
    px(d, 11, 8, dark); px(d, 12, 8, dark)
    # 大杏眼（3×4 圆角竖椭圆 + 竖瞳 + 高光）
    for ex in (6, 15):                          # 左眼 x6-8 / 右眼 x15-17
        rect(d, ex, 10, ex + 2, 13, eye_c)
        px(d, ex, 10, lite); px(d, ex + 2, 10, lite)       # 圆上角
        px(d, ex, 13, lite); px(d, ex + 2, 13, lite)       # 圆下角
        rect(d, ex + 1, 10, ex + 1, 13, eye_core)          # 竖瞳
        px(d, ex + 1, 10, _tint(eye_c, 1.5))               # 顶部高光
        px(d, ex, 11, _tint(eye_c, 1.35))
    # 鼻 + ω 嘴
    px(d, 11, 15, PAL["pink"]); px(d, 12, 15, PAL["pink"])
    px(d, 11, 14, PAL["pink"])
    px(d, 10, 16, dark); px(d, 13, 16, dark)   # 两撇嘴
    px(d, 11, 17, dark); px(d, 12, 17, dark)   # 下巴
    # 三对胡须（白，伸出脸外）
    for y in (11, 13, 15):
        px(d, 1, y, PAL["white"]); px(d, 2, y, PAL["white"])
        px(d, 21, y, PAL["white"]); px(d, 22, y, PAL["white"])

def f_neko(img, d):         # 猫妖：黑猫·金瞳（用户选定 C 版）
    _cat_face(d, PAL["black"], _tint(PAL["black"], 2.6), _tint(PAL["black"], 1.8),
              PAL["gold"], _tint(PAL["gold"], 0.6))

# 角色骰定义表：id → (底色, 徽记函数)
CHAR_EMBLEMS = [
    ("drago", "red", f_drago), ("sword", "red", f_sword),
    ("knight", "blue", f_knight), ("sister", "yellow", f_sister),
    ("gambler", "red", f_gambler), ("lucky", "yellow", f_lucky),
    ("guard", "blue", f_guard), ("greedy", "purple", f_greedy),
    ("chain", "green", f_chain), ("bird", "red", f_bird),
    ("shield_s", "blue", f_shield_s), ("sprout", "yellow", f_sprout),
    ("mane", "red", f_mane), ("wall", "blue", f_wall),
    ("dove", "yellow", f_dove), ("burst", "red", f_burst),
    ("scales", "blue", f_scales), ("fortune", "yellow", f_fortune),
    ("berserk", "red", f_berserk), ("aegis", "blue", f_aegis),
    ("neko", "yellow", f_neko),
]

# ---------- 半身像 32×40（每人专属画法） ----------
def _pedestal(d, base, dark):
    rect(d, 2, 34, 29, 39, dark)
    rect(d, 3, 34, 28, 35, base)


def bust_wood():
    """玩家「你」：棕发冒险者，红头带+围巾"""
    img = Image.new("RGBA", (32, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    hw, hwl, hd = PAL["wood"], PAL["wood_light"], PAL["wood_dark"]
    rect(d, 8, 4, 23, 12, hw)                     # 头发后层
    px(d, 8, 4, (0, 0, 0, 0)); px(d, 23, 4, (0, 0, 0, 0))
    px(d, 8, 5, hwl); px(d, 23, 5, hwl)           # 切圆角+发丝高光
    rect(d, 9, 10, 22, 19, SKIN)                  # 脸
    rect(d, 8, 10, 9, 15, hw)                     # 侧发
    rect(d, 22, 10, 23, 15, hw)
    for x, y in [(8, 4), (23, 4), (8, 9), (23, 9)]:
        px(d, x, y, hwl)
    rect(d, 8, 11, 23, 13, PAL["red"])            # 红头带
    rect(d, 8, 13, 23, 13, PAL["red_dark"])
    rect(d, 24, 12, 26, 16, PAL["red_dark"])      # 飘带
    px(d, 26, 17, PAL["red"])
    rect(d, 11, 15, 12, 16, OUT)                  # 眼（带高光）
    px(d, 11, 15, PAL["white"])
    rect(d, 19, 15, 20, 16, OUT)
    px(d, 19, 15, PAL["white"])
    px(d, 13, 18, SKIN_D); px(d, 18, 18, SKIN_D)  # 微笑
    px(d, 14, 18, PAL["red_dark"]); px(d, 15, 18, PAL["red_dark"])
    px(d, 16, 18, PAL["red_dark"]); px(d, 17, 18, PAL["red_dark"])
    rect(d, 6, 20, 25, 23, PAL["red"])            # 围巾
    rect(d, 6, 23, 25, 23, PAL["red_dark"])
    rect(d, 9, 24, 12, 30, PAL["red_dark"])       # 围巾垂尾
    rect(d, 6, 24, 25, 33, hwl)                   # 短衣
    rect(d, 6, 24, 6, 33, hw); rect(d, 25, 24, 25, 33, hd)
    rect(d, 6, 30, 25, 31, hd)                    # 腰带
    _pedestal(d, hw, hd)
    save(img, "bust_wood.png")


def bust_stone():
    """新手·阿布：圆脸胖新手，歪帽腮红"""
    img = Image.new("RGBA", (32, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    st, std, stl = PAL["stone"], PAL["stone_dark"], PAL["gray_light"]
    rect(d, 6, 3, 23, 8, st)                      # 歪戴小帽
    rect(d, 6, 7, 24, 9, std)
    px(d, 6, 3, stl); px(d, 7, 3, stl); px(d, 8, 4, stl)
    px(d, 24, 6, std)                             # 帽梢下垂
    rect(d, 4, 6, 6, 9, std)                      # 帽檐左探（歪）
    rect(d, 9, 9, 22, 19, SKIN)                   # 圆脸（宽）
    rect(d, 8, 11, 8, 17, SKIN)
    rect(d, 23, 11, 23, 17, SKIN)
    rect(d, 11, 13, 12, 13, OUT)                  # 眯眯眼
    rect(d, 19, 13, 20, 13, OUT)
    px(d, 11, 12, OUT); px(d, 20, 12, OUT)
    rect(d, 9, 15, 10, 16, PAL["red_light"])      # 腮红
    rect(d, 21, 15, 22, 16, PAL["red_light"])
    rect(d, 14, 16, 17, 17, OUT)                  # 张嘴笑
    px(d, 15, 17, PAL["red_light"]); px(d, 16, 17, PAL["red_light"])
    rect(d, 6, 20, 25, 33, PAL["blue"])           # 新手蓝袍
    rect(d, 6, 20, 25, 20, PAL["blue_dark"])
    rect(d, 11, 20, 20, 22, PAL["white"])         # 白领
    rect(d, 11, 22, 20, 22, PAL["gray_light"])
    rect(d, 6, 28, 25, 29, PAL["parchment_dark"]) # 麻绳腰带
    _pedestal(d, st, std)
    save(img, "bust_stone.png")


def bust_bronze():
    """老手·薇拉：铜发马尾，耳环微笑"""
    img = Image.new("RGBA", (32, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    br, brd, brl = PAL["bronze"], PAL["bronze_dark"], _tint(PAL["bronze"], 1.3)
    rect(d, 8, 4, 23, 10, br)                     # 头发
    rect(d, 9, 8, 22, 17, SKIN)                   # 脸
    rect(d, 8, 10, 9, 15, br)                     # 侧发
    rect(d, 22, 10, 23, 13, br)
    rect(d, 24, 6, 27, 18, br)                    # 马尾（右侧垂下）
    rect(d, 24, 6, 27, 6, brd)
    rect(d, 26, 8, 27, 18, brd)
    px(d, 25, 18, brd); px(d, 25, 17, brl)
    rect(d, 8, 4, 23, 5, brl)                     # 刘海高光
    rect(d, 12, 13, 13, 14, OUT)                  # 睫毛眼
    px(d, 12, 12, OUT)
    rect(d, 18, 13, 19, 14, OUT)
    px(d, 19, 12, OUT)
    px(d, 12, 13, PAL["white"])
    px(d, 23, 16, PAL["gold"])                    # 耳环
    px(d, 14, 16, SKIN_D); px(d, 18, 16, SKIN_D)  # 自信浅笑
    px(d, 15, 16, PAL["red_dark"]); px(d, 16, 16, PAL["red_dark"])
    px(d, 17, 16, PAL["red_dark"])
    rect(d, 6, 20, 25, 33, brd)                   # 皮甲
    rect(d, 13, 18, 18, 20, SKIN_D)               # 脖子（带阴影）
    rect(d, 14, 20, 17, 21, SKIN)                 # 小 V 领
    for i in range(10):
        px(d, 8 + i, 22 + i, _tint(br, 0.7))      # 2px 宽斜挎带
        px(d, 9 + i, 22 + i, _tint(br, 0.7))
    px(d, 15, 26, PAL["gold"])                    # 扣子
    px(d, 17, 28, PAL["gold"])
    _pedestal(d, br, brd)
    save(img, "bust_bronze.png")


def bust_gold():
    """赌王·福尔摩沙：金发眼罩，赌徒帽羽毛"""
    img = Image.new("RGBA", (32, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    gd, gl = PAL["gold_dark"], _tint(PAL["gold"], 1.3)
    rect(d, 25, 0, 26, 7, PAL["red"])             # 羽毛
    px(d, 25, 0, PAL["red_light"]); px(d, 26, 2, PAL["red_light"])
    rect(d, 9, 2, 22, 8, PAL["gold"])             # 宽檐帽
    rect(d, 3, 8, 28, 11, gd)
    rect(d, 9, 7, 22, 8, gd)
    px(d, 10, 3, gl); px(d, 11, 2, gl)
    rect(d, 8, 11, 9, 16, PAL["gold"])            # 金发侧缕
    rect(d, 22, 11, 23, 16, PAL["gold"])
    rect(d, 10, 11, 21, 19, SKIN)                 # 脸
    rect(d, 17, 13, 19, 15, OUT)                  # 眼罩（右眼）
    px(d, 15, 13, OUT); px(d, 16, 13, OUT)        # 系带
    px(d, 20, 14, OUT); px(d, 21, 15, OUT)
    rect(d, 12, 14, 13, 15, OUT)                  # 左眼
    px(d, 12, 14, PAL["white"])
    rect(d, 13, 17, 18, 18, OUT)                  # 咧嘴笑（露齿）
    rect(d, 14, 17, 17, 17, PAL["white"])
    px(d, 14, 18, SKIN_D); px(d, 17, 18, SKIN_D)
    rect(d, 6, 20, 25, 33, PAL["purple"])         # 紫金外套
    rect(d, 6, 20, 25, 21, gd)
    rect(d, 13, 21, 18, 26, gl)                   # 金襟
    rect(d, 13, 21, 18, 21, gd)
    px(d, 15, 28, PAL["gold"]); px(d, 15, 31, PAL["gold"])
    _pedestal(d, PAL["gold"], gd)
    save(img, "bust_gold.png")

def bust_endless():
    """无尽 · 影主：全兜帽·阴影脸·金瞳，紫金配色（用户选定版本一）"""
    img = Image.new("RGBA", (32, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # 兜帽：尖顶 + 外深内紫双层
    rect(d, 12, 1, 19, 2, PAL["deep"])
    rect(d, 9, 3, 22, 6, PAL["deep"])
    rect(d, 7, 6, 24, 14, PAL["purple_dark"])
    rect(d, 8, 5, 23, 13, PAL["purple"])
    px(d, 8, 5, _tint(PAL["purple"], 1.25)); px(d, 9, 4, _tint(PAL["purple"], 1.25))
    # 脸部纯黑阴影，只露金色发光双眼
    rect(d, 11, 8, 20, 15, PAL["black"])
    rect(d, 10, 10, 21, 14, PAL["black"])
    for ex in (13, 17):
        rect(d, ex, 11, ex + 1, 12, PAL["gold"])
        px(d, ex, 11, _tint(PAL["gold"], 1.5))
    # 兜帽垂边金线
    rect(d, 7, 14, 24, 14, PAL["gold_dark"])
    # 长袍 + 金肩饰 + 金襟 + 金腰带
    rect(d, 5, 15, 26, 33, PAL["purple"])
    rect(d, 5, 15, 26, 16, PAL["purple_dark"])
    rect(d, 5, 20, 8, 33, PAL["deep"]); rect(d, 23, 20, 26, 33, PAL["deep"])
    rect(d, 6, 19, 9, 20, PAL["gold"]); rect(d, 22, 19, 25, 20, PAL["gold"])
    rect(d, 14, 17, 17, 30, _tint(PAL["purple"], 1.3))
    rect(d, 14, 17, 17, 17, PAL["gold_dark"])
    rect(d, 5, 30, 26, 31, PAL["gold_dark"])
    px(d, 15, 25, PAL["gold"]); px(d, 16, 27, PAL["gold"])
    _pedestal(d, PAL["deep"], PAL["deeper"])
    save(img, "bust_endless.png")

# ---------- UI ----------
def wood_tile():
    img = Image.new("RGBA", (64, 64), PAL["wood"])
    d = ImageDraw.Draw(img)
    for y in range(0, 64, 16):                    # 横板
        rect(d, 0, y, 63, y + 15, PAL["wood"])
        rect(d, 0, y, 63, y, PAL["wood_light"])
        rect(d, 0, y + 15, 63, y + 15, PAL["wood_edge"])
        for x in range(8, 64, 21):                # 木纹
            for i in range(3):
                px(d, x + i, y + 6, PAL["wood_dark"])
                px(d, x + i + 4, y + 10, PAL["wood_dark"])
    save(img, "tile_wood.png")

def wood_table_tile():
    img = Image.new("RGBA", (64, 64), PAL["wood"])
    d = ImageDraw.Draw(img)
    for y in range(0, 64, 12):
        shade = PAL["wood"] if (y // 12) % 2 == 0 else PAL["wood_light"]
        rect(d, 0, y, 63, y + 11, shade)
        rect(d, 0, y, 63, y, PAL["wood_light"])
        rect(d, 0, y + 11, 63, y + 11, PAL["wood_edge"])
    save(img, "tile_table.png")

def brick_banner():
    """酒馆横幅 640×110：暗红砖墙 + 顶部暖光"""
    img = Image.new("RGBA", (640, 110), PAL["brick_dark"])
    d = ImageDraw.Draw(img)
    for row, y in enumerate(range(0, 110, 10)):
        off = 0 if row % 2 == 0 else 16
        for x in range(-16, 640, 32):
            rect(d, x + off, y, x + off + 30, y + 9, PAL["brick"])
            rect(d, x + off, y, x + off + 30, y + 1, PAL["brick_light"])
    # 顶部暖光
    for i in range(30):
        c = (255, 190, 90, max(0, 40 - i))
        d.line((0, i, 640, i), fill=c)
    # 底部台面
    rect(d, 0, 96, 639, 109, PAL["wood"])
    rect(d, 0, 96, 639, 96, PAL["wood_light"])
    rect(d, 0, 109, 639, 109, PAL["wood_edge"])
    save(img, "banner_tavern.png")

def parchment(w=380, h=300):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rect(d, 2, 2, w - 3, h - 3, PAL["parchment"])
    outline(d, 0, 0, w - 1, h - 1, PAL["parchment_edge"])
    outline(d, 3, 3, w - 4, h - 4, PAL["parchment_edge"])
    for cx, cy in [(2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)]:
        px(d, cx, cy, (0, 0, 0, 0))
    save(img, f"panel_parchment_{w}x{h}.png")

def wood_panel(w, h, name):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rect(d, 2, 2, w - 3, h - 3, PAL["wood"])
    outline(d, 0, 0, w - 1, h - 1, PAL["wood_edge"])
    outline(d, 3, 3, w - 4, h - 4, PAL["wood_light"])
    for cx, cy in [(2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)]:
        px(d, cx, cy, (0, 0, 0, 0))
    save(img, f"panel_{name}.png")

def hp_frame():
    img = Image.new("RGBA", (202, 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rect(d, 0, 0, 201, 13, PAL["black"])
    rect(d, 1, 1, 200, 12, PAL["gray_dark"])
    rect(d, 2, 2, 199, 11, (60, 30, 24))
    save(img, "hp_frame.png")

def hp_fill():
    img = Image.new("RGBA", (198, 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rect(d, 0, 0, 197, 9, PAL["red"])
    rect(d, 0, 0, 197, 1, PAL["red_light"])
    save(img, "hp_fill.png")

def btn_roll():
    img = Image.new("RGBA", (130, 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 129, 43), 20, fill=PAL["wood"], outline=PAL["wood_edge"], width=2)
    d.rounded_rectangle((3, 3, 126, 36), 18, outline=PAL["wood_light"])
    d.text((41, 12), "重摇骰子", fill=PAL["white"], font=font12())
    save(img, "btn_roll.png")

def btn_end():
    img = Image.new("RGBA", (104, 36), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 103, 35), 10, fill=PAL["blue"], outline=PAL["blue_dark"], width=2)
    d.text((24, 9), "结束回合", fill=PAL["white"], font=font12())
    save(img, "btn_end.png")

def btn_rule():
    img = Image.new("RGBA", (36, 36), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((0, 0, 35, 35), fill=PAL["wood"], outline=PAL["wood_edge"], width=2)
    d.ellipse((3, 3, 32, 32), outline=PAL["wood_light"])
    d.text((14, 10), "?", fill=PAL["white"], font=font12())
    save(img, "btn_rule.png")

def banner_combo(color_key):
    c, cd = PAL[color_key], PAL[color_key + "_dark"]
    img = Image.new("RGBA", (280, 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 279, 43), 6, fill=c, outline=cd, width=2)
    d.rounded_rectangle((3, 3, 276, 40), 4, outline=(255, 255, 255, 120))
    save(img, f"banner_{color_key}.png")

def setup_background():
    """选骰界面背景 640×360：木箱底纹"""
    img = Image.new("RGBA", (640, 360), PAL["wood_dark"])
    d = ImageDraw.Draw(img)
    for y in range(0, 360, 24):
        for x in range(0, 640, 32):
            c = PAL["wood"] if (x + y) % 64 == 0 else PAL["wood_dark"]
            rect(d, x + 1, y + 1, x + 30, y + 22, c)
            outline(d, x, y, x + 31, y + 23, PAL["wood_edge"])
    save(img, "bg_setup.png")

def icon_star():
    img = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(5, 0), (6, 3), (9, 3), (7, 6), (8, 9), (5, 7), (2, 9), (3, 6), (1, 3), (4, 3)],
              fill=PAL["gold"])
    save(img, "icon_star.png")

def edge_darken(img, dark_c):
    """把贴着透明像素的实心像素统一压成描边色，得到干净的像素描边"""
    w, h = img.size
    src = img.copy()
    p = src.load()
    out = img.load()
    for y in range(h):
        for x in range(w):
            if p[x, y][3] == 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if nx < 0 or ny < 0 or nx >= w or ny >= h or p[nx, ny][3] == 0:
                    out[x, y] = dark_c
                    break

def icon_trophy():
    """奖杯图标 24×24：杯体 + 双耳 + 颈座，金色系"""
    img = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    G, GD, GL = PAL["gold"], PAL["gold_dark"], PAL["yellow_light"]
    # 双耳（画在杯体下层）
    d.ellipse((1, 4, 9, 11), outline=GD, width=2)
    d.ellipse((14, 4, 22, 11), outline=GD, width=2)
    # 杯口沿
    d.rectangle((5, 2, 18, 3), fill=GD)
    # 杯体（梯形）
    d.polygon([(6, 3), (17, 3), (14, 11), (9, 11)], fill=G)
    d.line([(6, 3), (9, 11)], fill=GD)
    d.line([(17, 3), (14, 11)], fill=GD)
    d.line([(9, 11), (14, 11)], fill=GD)
    # 高光
    d.line([(8, 5), (8, 8)], fill=GL)
    # 杯颈
    d.rectangle((11, 11, 12, 12), fill=G)
    d.rectangle((11, 13, 12, 13), fill=GD)
    # 底座
    d.rectangle((8, 14, 15, 15), fill=G)
    d.rectangle((7, 16, 16, 17), fill=G)
    d.rectangle((7, 17, 16, 17), fill=GD)
    edge_darken(img, PAL["bronze_dark"])
    save(img, "icon_trophy.png")

def icon_gear():
    """齿轮图标 24×24：8 齿 + 中孔，石灰色金属系（数学掩模逐像素生成）"""
    import math
    img = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    body_r, hole_r, tooth_r = 8.6, 3.4, 11.2
    LIGHT, MID, DARK = PAL["gray_light"], PAL["stone"], PAL["gray_dark"]
    for y in range(24):
        for x in range(24):
            dx, dy = x - 11.5, y - 11.5
            r = math.hypot(dx, dy)
            if r <= hole_r:
                continue
            a = math.degrees(math.atan2(dy, dx)) % 45.0
            in_tooth = a <= 12.0 or a >= 33.0   # 齿中心对齐 0°/45°/90°…
            if r <= body_r:
                c = LIGHT if r <= body_r - 2.0 else MID
            elif in_tooth and r <= tooth_r:
                c = MID
            else:
                continue
            img.putpixel((x, y), c)
    edge_darken(img, DARK)
    save(img, "icon_gear.png")

def icon_shield():
    img = Image.new("RGBA", (14, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(1, 1), (12, 1), (12, 9), (7, 14), (1, 9)], fill=PAL["blue"], outline=PAL["blue_dark"])
    rect(d, 6, 3, 7, 9, PAL["blue_light"])
    save(img, "icon_shield.png")

def icon_heart():
    img = Image.new("RGBA", (14, 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((1, 2, 7, 8), fill=PAL["green"])
    d.ellipse((6, 2, 12, 8), fill=PAL["green"])
    d.polygon([(2, 6), (11, 6), (7, 12)], fill=PAL["green"])
    save(img, "icon_heart.png")

# ---------- 骰盅 ----------
def dice_cup():
    """骰盅 5 帧：倒扣圆台（顶部金钮 + 木身 + 金箍线 + 骰点纹）"""
    def cup_base():
        img = Image.new("RGBA", (40, 44), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # 顶部圆钮
        d.ellipse((16, 1, 24, 9), fill=PAL["gold"], outline=PAL["gold_dark"])
        d.ellipse((17, 2, 20, 5), fill=PAL["yellow_light"])          # 钮高光
        # 盅身：上窄下宽梯形
        d.polygon([(12, 9), (28, 9), (36, 38), (4, 38)],
                  fill=PAL["wood"], outline=PAL["wood_edge"])
        # 左高光 / 右暗面（与骰面同款立体语言）
        d.polygon([(14, 10), (17, 10), (10, 37), (7, 37)], fill=PAL["wood_light"])
        d.polygon([(25, 10), (28, 10), (33, 37), (30, 37)], fill=PAL["wood_dark"])
        # 金箍线
        d.polygon([(10, 21), (30, 21), (31, 24), (9, 24)], fill=PAL["gold_dark"])
        d.line((10, 21, 30, 21), fill=PAL["gold"])
        # 盅面骰点纹（5 点）
        for cx, cy in [(19, 29), (23, 29), (21, 31), (19, 33), (23, 33)]:
            px(d, cx, cy, PAL["white"])
        # 底沿
        d.rectangle((3, 38, 36, 42), fill=PAL["wood_dark"], outline=PAL["wood_edge"])
        d.line((5, 39, 34, 39), fill=PAL["wood"])
        return img

    base = cup_base()
    save(base, "cup_closed.png")

    # 摇晃帧 A：左倾 8° + 右侧抖动线
    a = base.rotate(8, resample=Image.NEAREST)
    d = ImageDraw.Draw(a)
    for x0, y0 in [(35, 14), (35, 24)]:
        d.line((x0, y0, x0 + 4, y0 + 2), fill=(*PAL["white"], 200))
    save(a, "cup_shake_a.png")

    # 摇晃帧 B：右倾 8° + 左侧抖动线
    b = base.rotate(-8, resample=Image.NEAREST)
    d = ImageDraw.Draw(b)
    for x0, y0 in [(1, 14), (1, 24)]:
        d.line((x0, y0, x0 + 4, y0 + 2), fill=(*PAL["white"], 200))
    save(b, "cup_shake_b.png")

    # 掀开帧：斜抬 40°
    tilted = Image.new("RGBA", (48, 44), (0, 0, 0, 0))
    tilted.alpha_composite(base.rotate(-40, expand=True, resample=Image.NEAREST), (2, 0))
    save(tilted, "cup_tilted.png")

    # 桌面阴影
    img = Image.new("RGBA", (44, 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((0, 1, 43, 9), fill=(20, 12, 8, 110))
    save(img, "cup_shadow.png")

# ---------- 音效合成 ----------
SR = 22050

def write_wav(name, samples):
    with wave.open(os.path.join(AUD, name), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        frames = b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 32767)) for s in samples)
        w.writeframes(frames)
    print("  +", name)

def env(i, n, a=0.01, r=0.6):
    t = i / n
    at = max(1, int(n * a))
    if i < at:
        return i / at
    return max(0.0, 1.0 - (t - a) / r) ** 2

def snd_roll():
    rng = random.Random(42)
    n = int(SR * 0.35)
    out = []
    for burst_start in (0.0, 0.10, 0.22):
        for i in range(n):
            t = i / SR
            b = t - burst_start
            if 0 <= b < 0.08:
                out.append(rng.uniform(-1, 1) * 0.7 * (1 - b / 0.08))
            else:
                out.append(0.0)
    write_wav("roll.wav", out)

def snd_attack():
    n = int(SR * 0.22)
    out = []
    rng = random.Random(7)
    for i in range(n):
        t = i / SR
        f = 160 * math.exp(-t * 9) + 55
        s = math.sin(2 * math.pi * f * t) * 0.9 + rng.uniform(-0.25, 0.25)
        out.append(s * env(i, n, 0.005, 0.85))
    write_wav("attack.wav", out)

def snd_shield():
    n = int(SR * 0.3)
    out = []
    for i in range(n):
        t = i / SR
        s = math.sin(2 * math.pi * 880 * t) * 0.5 + math.sin(2 * math.pi * 1320 * t) * 0.3
        out.append(s * env(i, n, 0.003, 0.9))
    write_wav("shield.wav", out)

def snd_heal():
    notes = [(523.25, 0.0), (659.25, 0.09), (783.99, 0.18)]
    n = int(SR * 0.45)
    out = [0.0] * n
    for f, st in notes:
        start = int(st * SR)
        dur = int(0.22 * SR)
        for i in range(dur):
            if start + i < n:
                out[start + i] += math.sin(2 * math.pi * f * i / SR) * 0.5 * env(i, dur, 0.01, 0.8)
    write_wav("heal.wav", out)

def snd_win():
    seq = [(523.25, 0.0), (523.25, 0.15), (523.25, 0.3), (659.25, 0.45), (783.99, 0.75), (1046.5, 0.9)]
    n = int(SR * 1.5)
    out = [0.0] * n
    for f, st in seq:
        start = int(st * SR)
        dur = int(0.18 * SR)
        for i in range(dur):
            if start + i < n:
                out[start + i] += math.sin(2 * math.pi * f * i / SR) * 0.5 * env(i, dur, 0.01, 0.7)
    write_wav("win.wav", out)

def snd_lose():
    seq = [(392.0, 0.0), (329.63, 0.22), (261.63, 0.44)]
    n = int(SR * 1.0)
    out = [0.0] * n
    for f, st in seq:
        start = int(st * SR)
        dur = int(0.25 * SR)
        for i in range(dur):
            if start + i < n:
                out[start + i] += math.sin(2 * math.pi * f * i / SR) * 0.5 * env(i, dur, 0.01, 0.8)
    write_wav("lose.wav", out)

def snd_click():
    n = int(SR * 0.08)
    out = []
    for i in range(n):
        out.append(math.sin(2 * math.pi * 1000 * i / SR) * 0.4 * env(i, n, 0.005, 0.9))
    write_wav("click.wav", out)

def snd_keep():
    """放骰子进备战区"""
    n = int(SR * 0.1)
    out = []
    for i in range(n):
        out.append(math.sin(2 * math.pi * 600 * i / SR) * 0.35 * env(i, n, 0.005, 0.8))
    write_wav("keep.wav", out)

# ---------- 骰盅音效（每效 3 个候选版本） ----------
def _cup_place(freq, click_amp, click_ms, decay, name):
    """扣盅闷响：正弦低频快衰减 + 噪声 click 头"""
    n = int(SR * 0.18)
    rng = random.Random(11)
    c = max(1, int(click_ms / 1000 * SR))
    out = []
    for i in range(n):
        t = i / SR
        s = math.sin(2 * math.pi * freq * t) * math.exp(-t * decay)
        if i < c:
            s += rng.uniform(-1, 1) * click_amp * (1 - i / c)
        out.append(s * env(i, n, 0.002, 0.9))
    write_wav(name, out)

def snd_cup_place_v1():
    _cup_place(90, 0.6, 5, 25, "cup_place_v1.wav")     # 木质拍桌：厚实
def snd_cup_place_v2():
    _cup_place(220, 0.8, 4, 40, "cup_place_v2.wav")    # 陶瓷脆响：轻快
def snd_cup_place_v3():
    _cup_place(60, 0.15, 2, 18, "cup_place_v3.wav")    # 毡布闷拍：沉稳

def _shake_burst(out, rng, start, dur_s, amp):
    """一段骰粒碰撞 burst：白噪 × 快衰减 + click 瞬态"""
    n = int(dur_s * SR)
    for i in range(n):
        j = start + i
        if j >= len(out):
            break
        s = rng.uniform(-1, 1) * amp * (1 - i / n) ** 2
        if i < 0.003 * SR:
            s += rng.uniform(-1, 1) * amp * 1.1
        out[j] += s

def snd_cup_shake_v1(name="cup_shake_v1.wav"):
    """自然滚碰：6 段不规则 burst + 尾部余韵"""
    rng = random.Random(21)
    out = [0.0] * int(SR * 0.8)
    for st in (0.02, 0.15, 0.28, 0.42, 0.55, 0.66):
        _shake_burst(out, rng, int(st * SR), 0.032, 0.75)
    for i in range(int(0.12 * SR)):                    # 渐弱余韵
        out[int(0.68 * SR) + i] += rng.uniform(-1, 1) * 0.22 * (1 - i / (0.12 * SR)) ** 2
    write_wav(name, out)

def snd_cup_shake_v2():
    """密集快摇：8 段紧排 burst，紧张感"""
    rng = random.Random(22)
    out = [0.0] * int(SR * 0.8)
    for st in (0.02, 0.09, 0.17, 0.24, 0.33, 0.40, 0.49, 0.56):
        _shake_burst(out, rng, int(st * SR), 0.028, 0.65)
    write_wav("cup_shake_v2.wav", out)

def snd_cup_shake_v3():
    """大力三甩：3 记重响，能量递减，戏剧感"""
    rng = random.Random(23)
    out = [0.0] * int(SR * 0.8)
    for st, amp, dur in ((0.05, 0.9, 0.09), (0.30, 0.75, 0.08), (0.55, 0.6, 0.07)):
        _shake_burst(out, rng, int(st * SR), dur, amp)
        for i in range(int(0.05 * SR)):                # 每甩后小余韵
            j = int(st * SR) + int(dur * SR) + i
            if j < len(out):
                out[j] += rng.uniform(-1, 1) * amp * 0.3 * (1 - i / (0.05 * SR)) ** 2
    write_wav("cup_shake_v3.wav", out)

def snd_cup_reveal_v1(name="cup_reveal_v1.wav"):
    """双响 + 明亮叮（1250/1875Hz）"""
    rng = random.Random(31)
    n = int(SR * 0.4)
    out = [0.0] * n
    for st in (0.0, 0.06):
        for i in range(int(0.03 * SR)):
            out[int(st * SR) + i] += rng.uniform(-1, 1) * 0.5 * (1 - i / (0.03 * SR))
    for i in range(int(0.25 * SR)):
        j = int(0.12 * SR) + i
        if j < n:
            t = i / SR
            out[j] += (math.sin(2 * math.pi * 1250 * t) * 0.4
                       + math.sin(2 * math.pi * 1875 * t) * 0.25) * math.exp(-t * 14)
    write_wav(name, out)

def snd_cup_reveal_v2():
    """短促单叮（1568Hz），干净利落"""
    rng = random.Random(32)
    n = int(SR * 0.4)
    out = [0.0] * n
    for i in range(int(0.03 * SR)):
        out[i] += rng.uniform(-1, 1) * 0.45 * (1 - i / (0.03 * SR))
    for i in range(int(0.2 * SR)):
        j = int(0.05 * SR) + i
        t = i / SR
        out[j] += math.sin(2 * math.pi * 1568 * t) * 0.45 * math.exp(-t * 16)
    write_wav("cup_reveal_v2.wav", out)

def snd_cup_reveal_v3():
    """赌桌落定：3 记递减 burst + 低频短 ding，摊牌感"""
    rng = random.Random(33)
    n = int(SR * 0.4)
    out = [0.0] * n
    for st, amp in ((0.0, 0.7), (0.08, 0.5), (0.17, 0.35)):
        for i in range(int(0.035 * SR)):
            j = int(st * SR) + i
            if j < n:
                out[j] += rng.uniform(-1, 1) * amp * (1 - i / (0.035 * SR))
    for i in range(int(0.18 * SR)):
        j = int(0.22 * SR) + i
        if j < n:
            t = i / SR
            out[j] += math.sin(2 * math.pi * 500 * t) * 0.4 * math.exp(-t * 12)
    write_wav("cup_reveal_v3.wav", out)

# ---------- 主流程 ----------
def main():
    print("== 骰面 ==")
    face_blank()
    # 武器骰面已改由 tools/gen_weapon_faces.py（带描边新版）生成，
    # 这里不再输出，避免重跑本脚本时把新图标覆盖回旧版。
    # face_weapon("attack"); face_weapon("shield"); face_weapon("heal")
    # 数字骰面已改由 tools/gen_number_faces.py（4×4 大点 + 1 号大圆点）生成，
    # 这里不再输出，避免重跑本脚本时把新图标覆盖回旧版。
    # for n in range(1, 7):
    #     face_number(n)
    # 玩家 12 颗角色骰徽记已改由 tools/gen_dice_emblems.py（带描边新版）生成，
    # 这里跳过，避免重跑本脚本时把新图标覆盖回旧版。
    NEW_EMBLEMS = {"drago", "sword", "knight", "sister", "gambler", "lucky",
                   "guard", "greedy", "chain", "berserk", "aegis", "neko",
                   # 对手 9 颗也已由 tools/gen_rival_emblems.py 重绘
                   "bird", "shield_s", "sprout", "mane", "wall", "dove",
                   "burst", "scales", "fortune"}
    for cid, color_key, fn in CHAR_EMBLEMS:
        if cid in NEW_EMBLEMS:
            continue
        emblem(color_key, cid, fn)   # 对手 9 颗徽记（仍是旧无描边风格）
    print("== 半身像 ==")
    # 半身像已改由 tools/gen_busts_stardew.py（星露谷风格）生成，
    # 这里不再输出，避免重跑本脚本时把新头像覆盖回旧版棋子风。
    # bust_stone(); bust_bronze(); bust_gold(); bust_wood(); bust_endless()
    print("== UI ==")
    wood_tile(); wood_table_tile(); brick_banner()
    parchment(); parchment(240, 200)
    wood_panel(150, 130, "picked"); wood_panel(280, 180, "rules")
    hp_frame(); hp_fill()
    btn_roll(); btn_end(); btn_rule()
    banner_combo("red"); banner_combo("blue"); banner_combo("green"); banner_combo("purple")
    # setup_background()  # 已由 tools/gen_other_bgs.py --apply 生成 bg_setup.png，勿覆盖
    icon_star(); icon_shield(); icon_heart()
    icon_trophy(); icon_gear()
    print("== 骰盅 ==")
    dice_cup()
    # 音效已改由 tools/gen_audio.py --apply 重新合成（酒窖骰子场景版），
    # 这里不再输出，避免重跑本脚本时把新音效覆盖回旧版。
    # snd_roll(); snd_attack(); snd_shield(); snd_heal()
    # snd_win(); snd_lose(); snd_click(); snd_keep()
    # _cup_place(220, 0.8, 4, 40, "cup_place.wav")
    # snd_cup_shake_v1("cup_shake.wav")
    # snd_cup_reveal_v1("cup_reveal.wav")
    print("完成。")

if __name__ == "__main__":
    main()
