"""音效重做：贴合中世纪酒窖骰子对局场景

全部纯 Python 合成（不依赖 numpy），44.1kHz / 16bit / 单声道。
场景设定：地下酒窖、橡木赌桌、骨骰、皮质骰盅、铁剑与木盾、鲁特琴与号角。

默认输出到 preview_audio/（含频谱图与统计），加 --apply 才写 assets/audio/。

画法要点：
- 骰子撞桌 = 短噪声瞬态 + 木桌模态（310/520/870/1420/2350Hz 一带，随机抖动）
- 骰盅 = 扣桌闷响 + 杯壁内被闷住的骰子声（低通）+ 杯体共振
- 武器 = 挥砍风声（扫频带通）+ 金属非谐泛音 + 身体闷击
- 音乐 = Karplus-Strong 拨弦（鲁特琴 / 竖琴）+ 号角（谐波叠加）
- 空间 = Schroeder 混响（石砌酒窖的短混响），每个音效的湿度不同
"""

import math
import os
import random
import struct
import sys
import wave

SR = 44100
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "preview_audio")
AUD = os.path.join(ROOT, "assets", "audio")


# ---------------- 基础 DSP ----------------
def biquad(x, kind, fc, q=0.707):
    """RBJ 双二阶滤波：kind = lp / hp / bp"""
    w0 = 2.0 * math.pi * min(fc, SR * 0.45) / SR
    cw, sw = math.cos(w0), math.sin(w0)
    al = sw / (2.0 * q)
    if kind == "lp":
        b0, b1, b2 = (1 - cw) / 2, 1 - cw, (1 - cw) / 2
    elif kind == "hp":
        b0, b1, b2 = (1 + cw) / 2, -(1 + cw), (1 + cw) / 2
    else:
        b0, b1, b2 = al, 0.0, -al
    a0 = 1 + al
    b0, b1, b2 = b0 / a0, b1 / a0, b2 / a0
    a1, a2 = -2 * cw / a0, (1 - al) / a0
    y = [0.0] * len(x)
    x1 = x2 = y1 = y2 = 0.0
    for i, v in enumerate(x):
        yv = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1 = x1, v
        y2, y1 = y1, yv
        y[i] = yv
    return y


def svf_band(x, fc_fn, damp=0.35):
    """时变带通（Chamberlin 状态变量），fc_fn(t) 返回中心频率"""
    low = band = 0.0
    y = [0.0] * len(x)
    for i, v in enumerate(x):
        f = 2.0 * math.sin(math.pi * min(fc_fn(i / SR), SR * 0.22) / SR)
        low += f * band
        high = v - low - damp * band
        band += f * high
        y[i] = band
    return y


def noise(dur, rng):
    return [rng.uniform(-1.0, 1.0) for _ in range(int(dur * SR))]


def modal(dur, partials, rng=None):
    """模态合成：partials = [(频率, 幅度, 衰减秒), ...]"""
    n = int(dur * SR)
    out = [0.0] * n
    for f, a, d in partials:
        if f >= SR * 0.47:
            continue
        w = 2.0 * math.pi * f / SR
        ph = rng.uniform(0, 2 * math.pi) if rng else 0.0
        k = math.exp(-1.0 / (d * SR))
        amp = a
        for i in range(n):
            out[i] += amp * math.sin(w * i + ph)
            amp *= k
            if amp < 1e-4:
                break
    return out


def mix(dst, src, t0=0.0, gain=1.0):
    i0 = int(t0 * SR)
    n = len(dst)
    for i, v in enumerate(src):
        j = i0 + i
        if 0 <= j < n:
            dst[j] += v * gain


def shape(x, attack=0.01, release=0.1):
    """给一段声音加淡入淡出包络"""
    n = len(x)
    a = max(1, int(attack * SR))
    r = max(1, int(release * SR))
    for i in range(n):
        if i < a:
            x[i] *= i / a
        if i >= n - r:
            x[i] *= (n - 1 - i) / r
    return x


def pluck(freq, dur, rng, bright=0.5, decay=0.996):
    """Karplus-Strong 拨弦：鲁特琴 / 竖琴"""
    n = int(dur * SR)
    period = max(2, int(round(SR / freq)))
    buf = [rng.uniform(-1.0, 1.0) for _ in range(period)]
    for _ in range(max(1, int(period * (1.0 - bright) * 0.5))):   # 拨弦越软越闷
        buf = [0.5 * (buf[i] + buf[i - 1]) for i in range(period)]
    out = [0.0] * n
    idx = 0
    for i in range(n):
        v = buf[idx]
        out[i] = v
        buf[idx] = decay * 0.5 * (v + buf[(idx + 1) % period])
        idx += 1
        if idx >= period:
            idx = 0
    return biquad(out, "lp", 3600)


def horn(freq, dur, attack=0.05, release=0.12, vib=5.2, vib_depth=0.004, harm=8):
    """号角：谐波叠加 + 揉弦 + 低通"""
    n = int(dur * SR)
    out = [0.0] * n
    ph = 0.0
    for i in range(n):
        t = i / SR
        f = freq * (1.0 + vib_depth * math.sin(2 * math.pi * vib * t) * min(1.0, t / 0.2))
        ph += 2 * math.pi * f / SR
        s = 0.0
        for h in range(1, harm + 1):
            s += math.sin(h * ph) / h
        if t < attack:
            e = t / attack
        elif t > dur - release:
            e = max(0.0, (dur - t) / release)
        else:
            e = 1.0
        out[i] = s * e
    return biquad(out, "lp", 2200)


def reverb(x, wet=0.18, room=0.74, damp=0.42, tail=0.5):
    """Schroeder 混响：6 梳状 + 2 全通，模拟石砌酒窖的短混响"""
    n = len(x) + int(tail * SR)
    src = list(x) + [0.0] * (n - len(x))
    acc = [0.0] * n
    combs = (29.7, 37.1, 41.1, 43.7, 47.3, 53.9)
    for d_ms in combs:
        d = int(d_ms / 1000.0 * SR)
        buf = [0.0] * d
        idx = 0
        lp = 0.0
        for i in range(n):
            yv = buf[idx]
            lp = yv * (1.0 - damp) + lp * damp
            buf[idx] = src[i] + lp * room
            acc[i] += yv
            idx += 1
            if idx >= d:
                idx = 0
    for d_ms in (5.0, 1.7):
        d = max(1, int(d_ms / 1000.0 * SR))
        buf = [0.0] * d
        idx = 0
        for i in range(n):
            b = buf[idx]
            yv = -0.5 * acc[i] + b
            buf[idx] = acc[i] + 0.5 * yv
            acc[i] = yv
            idx += 1
            if idx >= d:
                idx = 0
    k = wet / len(combs)
    return [src[i] + acc[i] * k for i in range(n)]


def finalize(x, peak, fade=0.012):
    m = max(1e-9, max(abs(v) for v in x))
    g = peak / m
    n = len(x)
    f = max(1, int(fade * SR))
    out = [v * g for v in x]
    for i in range(min(f, n)):
        out[n - 1 - i] *= i / f
    return out


def write_wav(path, samples):
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(
            struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples))


# ---------------- 器物：骰子 / 木桌 / 骰盅 ----------------
WOOD = [(310, 1.00, 0.030), (520, 0.70, 0.022), (870, 0.50, 0.016),
        (1420, 0.35, 0.010), (2350, 0.22, 0.007)]


def die_hit(rng, amp=1.0, hardness=1.0):
    """一颗骨骰砸在橡木桌上：噪声瞬态 + 骨骰脆响 + 木桌模态"""
    dur = 0.09
    out = [0.0] * int(dur * SR)
    tr = biquad(noise(0.004, rng), "hp", 1500)
    mix(out, tr, 0.0, 0.6 * hardness)
    mix(out, modal(0.02, [(3800 * rng.uniform(0.9, 1.1), 0.30, 0.004),
                          (5200 * rng.uniform(0.9, 1.1), 0.20, 0.003)], rng),
        0.0, 0.5 * hardness)
    parts = [(f * rng.uniform(0.88, 1.12), a * rng.uniform(0.6, 1.0),
              d * rng.uniform(0.8, 1.25)) for f, a, d in WOOD]
    mix(out, modal(dur, parts, rng), 0.0, 0.8)
    out = biquad(out, "lp", 7000)            # 去掉会发"嘶"的超高频
    return [v * amp for v in out]


def snd_roll(rng):
    """摇骰：一把骰子撒在桌上，越落越稀、越轻"""
    out = [0.0] * int(0.34 * SR)
    t, amp = 0.0, 1.0
    for k in range(11):
        mix(out, die_hit(rng, amp), t)
        t += rng.uniform(0.014, 0.042) * (1.0 + k * 0.14)
        amp *= rng.uniform(0.72, 0.90)
        if t > 0.27:
            break
    return out


def snd_keep(rng):
    """把一颗骰子放进备战区：一声清脆的落桌 + 一次小回弹"""
    out = [0.0] * int(0.17 * SR)
    mix(out, die_hit(rng, 1.0, 1.15), 0.0)
    mix(out, die_hit(rng, 0.32, 0.8), 0.058)
    return out


def snd_click(rng):
    """按钮：敲一下木牌，短促不刺耳"""
    out = [0.0] * int(0.07 * SR)
    mix(out, modal(0.07, [(780, 1.0, 0.012), (1450, 0.6, 0.008),
                          (2600, 0.3, 0.005)], rng), 0.0, 0.8)
    mix(out, biquad(noise(0.003, rng), "hp", 2500), 0.0, 0.35)
    return out


def die_soft(rng, amp=1.0):
    """被杯壁闷住的骰子声：去掉瞬态与骨骰脆响，只留木桌模态并压掉高频，圆润不刺"""
    out = die_hit(rng, amp, hardness=0.15)
    return biquad(out, "lp", 2600)


def snd_cup_place(rng):
    """扣盅：皮木骰盅落在桌上，闷而缓的一声，杯里的骰子随后慢慢静下来"""
    out = [0.0] * int(0.50 * SR)
    body = modal(0.40, [(92, 1.0, 0.085), (146, 0.55, 0.065),
                        (236, 0.32, 0.045), (398, 0.16, 0.030),
                        (640, 0.10, 0.022)], rng)
    shape(body, 0.012, 0.20)                       # 起音放缓，不再"啪"地一下
    mix(out, body, 0.0, 1.0)
    thump = biquad(noise(0.030, rng), "lp", 1500)
    shape(thump, 0.008, 0.022)
    mix(out, thump, 0.0, 0.38)
    # 杯里的骰子被震得轻响：间隔拉开、越来越轻
    for dt, a in ((0.070, 0.20), (0.145, 0.14), (0.235, 0.09), (0.330, 0.05)):
        mix(out, die_soft(rng, a), dt)
    return out


def snd_cup_shake(rng):
    """摇盅：6 下，与画面里 0.13s 一次的左右摆动对齐；骰子闷在杯里，圆润不急促"""
    out = [0.0] * int(0.95 * SR)
    for b in range(6):
        t0 = 0.02 + b * 0.13
        fall = 1.0 - b * 0.07                        # 越摇越轻，收尾自然
        amp = (0.80 if b % 2 == 0 else 0.62) * fall  # 左右摆动轻重交替
        body = modal(0.14, [(410, 0.5, 0.045), (630, 0.28, 0.030)], rng)
        shape(body, 0.010, 0.06)
        mix(out, body, t0, 0.30)
        for _ in range(rng.randint(3, 4)):           # 每下 3~4 颗，比原来少一半
            mix(out, die_soft(rng, amp * rng.uniform(0.55, 1.0)),
                t0 + rng.uniform(0.0, 0.085))
        for _ in range(2):                           # 两下之间的细碎滑动声
            mix(out, die_soft(rng, amp * 0.14), t0 + rng.uniform(0.09, 0.125))
    out = biquad(out, "lp", 2400)
    return shape(out, 0.015, 0.10)


def snd_cup_reveal(rng):
    """掀盅：抬手的气流声放缓 → 骰子慢慢滚落桌面 → 落定的一声柔和清音"""
    out = [0.0] * int(1.05 * SR)
    w = svf_band(noise(0.30, rng), lambda t: 600.0 + 1500.0 * (t / 0.30), 0.40)
    shape(w, 0.14, 0.16)
    mix(out, w, 0.0, 0.26)
    t, amp = 0.20, 0.85
    for _ in range(6):
        mix(out, die_hit(rng, amp, 0.7), t)
        t += rng.uniform(0.045, 0.095)               # 滚落间隔从 0.02~0.055 拉开一倍
        amp *= 0.82
    ring = modal(0.55, [(1568, 0.5, 0.150), (2349, 0.3, 0.115),
                        (3136, 0.12, 0.080)], rng)
    shape(ring, 0.02, 0.25)
    mix(out, ring, 0.56, 0.34)
    return out


# ---------------- 战斗：剑 / 盾 / 治愈 ----------------
def snd_attack(rng):
    """攻击：挥剑风声 → 金属交击 + 身体闷击"""
    out = [0.0] * int(0.56 * SR)
    w = svf_band(noise(0.15, rng), lambda t: 700.0 + 2500.0 * (t / 0.15), 0.40)
    shape(w, 0.09, 0.03)
    mix(out, w, 0.0, 0.55)
    t0 = 0.14
    mix(out, biquad(noise(0.004, rng), "hp", 3000), t0, 0.7)
    mix(out, modal(0.42, [(1180, 1.0, 0.120), (1890, 0.7, 0.100),
                          (2740, 0.5, 0.080), (3540, 0.35, 0.060),
                          (4420, 0.25, 0.050), (5300, 0.15, 0.040)], rng),
        t0, 0.55)
    mix(out, modal(0.2, [(110, 0.9, 0.050), (70, 0.7, 0.070)], rng), t0, 0.8)
    return out


def snd_shield(rng):
    """护壁：木盾闷击 + 盾心金属回响（比剑更闷、更长）"""
    out = [0.0] * int(0.60 * SR)
    mix(out, modal(0.30, [(150, 1.0, 0.060), (260, 0.7, 0.050),
                          (420, 0.4, 0.035)], rng), 0.0, 1.0)
    mix(out, biquad(noise(0.008, rng), "lp", 2500), 0.0, 0.6)
    mix(out, modal(0.50, [(640, 0.6, 0.160), (1010, 0.45, 0.130),
                          (1580, 0.3, 0.100), (2240, 0.18, 0.070)], rng),
        0.005, 0.7)
    return out


def snd_heal(rng):
    """治愈：竖琴式拨弦上行（D 大调），带一点暖意"""
    out = [0.0] * int(0.95 * SR)
    for i, f in enumerate((587.33, 739.99, 880.0, 1174.66)):
        mix(out, pluck(f, 0.75, rng, bright=0.6), 0.02 + i * 0.085, 0.6)
    mix(out, modal(0.6, [(293.66, 0.5, 0.25), (440.0, 0.3, 0.20)], rng), 0.02, 0.25)
    return out


# ---------------- 结算：胜 / 负 ----------------
def snd_win(rng):
    """胜利：鲁特琴扫弦 + 号角号子 + 金币叮当"""
    out = [0.0] * int(2.3 * SR)
    for i, f in enumerate((146.83, 220.0, 293.66, 369.99, 440.0)):   # D 大三和弦
        mix(out, pluck(f, 1.3, rng, bright=0.55), 0.02 + i * 0.022, 0.5)
    for f, st, d in ((587.33, 0.20, 0.24), (659.25, 0.44, 0.24),
                     (739.99, 0.68, 0.28), (880.0, 0.96, 0.70)):
        mix(out, horn(f, d + 0.14), st, 0.40)
    for i, f in enumerate((293.66, 440.0, 587.33, 739.99)):           # 收束和弦
        mix(out, pluck(f, 1.2, rng, bright=0.6), 0.96 + i * 0.018, 0.45)
    for _ in range(9):                                                # 金币
        t = 0.98 + rng.uniform(0.0, 0.75)
        mix(out, modal(0.14, [(4200, 1.0, 0.030), (5600, 0.7, 0.025),
                              (7100, 0.5, 0.020)], rng), t, rng.uniform(0.10, 0.20))
    return out


def snd_lose(rng):
    """失败：低鼓一记 + 鲁特琴小调下行，末尾落在一个低音上"""
    out = [0.0] * int(2.0 * SR)
    mix(out, modal(0.45, [(62, 1.0, 0.120), (95, 0.5, 0.070)], rng), 0.0, 0.9)
    mix(out, biquad(noise(0.010, rng), "lp", 600), 0.0, 0.4)
    for f, st in ((440.0, 0.06), (349.23, 0.40), (293.66, 0.74), (220.0, 1.08)):
        mix(out, pluck(f, 0.95, rng, bright=0.35), st, 0.55)
    mix(out, modal(0.70, [(110, 0.8, 0.250), (147, 0.4, 0.200)], rng), 1.08, 0.4)
    return out


# 名称 -> (合成函数, 随机种子, 峰值, 混响湿度, 混响尾巴秒)
SOUNDS = [
    ("click", snd_click, 101, 0.34, 0.06, 0.25),
    ("keep", snd_keep, 102, 0.50, 0.10, 0.30),
    ("roll", snd_roll, 103, 0.60, 0.12, 0.30),
    ("cup_place", snd_cup_place, 104, 0.50, 0.20, 0.45),
    ("cup_shake", snd_cup_shake, 105, 0.44, 0.18, 0.40),
    ("cup_reveal", snd_cup_reveal, 106, 0.48, 0.22, 0.55),
    ("attack", snd_attack, 107, 0.76, 0.20, 0.45),
    ("shield", snd_shield, 108, 0.72, 0.20, 0.45),
    ("heal", snd_heal, 109, 0.46, 0.26, 0.60),
    ("win", snd_win, 110, 0.58, 0.28, 0.70),
    ("lose", snd_lose, 111, 0.56, 0.28, 0.70),
]


# ---------------- 校验：统计 + 频谱图 ----------------
def fft(re, im):
    n = len(re)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j |= bit
        if i < j:
            re[i], re[j] = re[j], re[i]
            im[i], im[j] = im[j], im[i]
    length = 2
    while length <= n:
        ang = -2 * math.pi / length
        wr, wi = math.cos(ang), math.sin(ang)
        half = length // 2
        for i in range(0, n, length):
            cr, ci = 1.0, 0.0
            for k in range(half):
                a, b = i + k, i + k + half
                vr = re[b] * cr - im[b] * ci
                vi = re[b] * ci + im[b] * cr
                re[b], im[b] = re[a] - vr, im[a] - vi
                re[a], im[a] = re[a] + vr, im[a] + vi
                cr, ci = cr * wr - ci * wi, cr * wi + ci * wr
        length <<= 1


def analyze(samples, size=1024, hop=256):
    """返回 (时长, 峰值, RMS, 频谱质心, 频谱帧)"""
    n = len(samples)
    peak = max(abs(v) for v in samples) if n else 0.0
    rms = math.sqrt(sum(v * v for v in samples) / max(1, n))
    win = [0.5 - 0.5 * math.cos(2 * math.pi * i / (size - 1)) for i in range(size)]
    frames = []
    num = den = 0.0
    for st in range(0, max(1, n - size), hop):
        re = [0.0] * size
        im = [0.0] * size
        for i in range(size):
            j = st + i
            if j < n:
                re[i] = samples[j] * win[i]
        fft(re, im)
        mags = [math.hypot(re[i], im[i]) for i in range(size // 2)]
        frames.append(mags)
        for i, m in enumerate(mags):
            num += m * (i * SR / size)
            den += m
    centroid = num / den if den > 0 else 0.0
    return n / SR, peak, rms, centroid, frames


def spectrogram_png(path, frames, size=1024, height=96):
    from PIL import Image
    if not frames:
        return
    width = min(640, len(frames))
    step = max(1, len(frames) // width)
    img = Image.new("RGB", (width, height), (0, 0, 0))
    px = img.load()
    half = size // 2
    for x in range(width):
        mags = frames[min(len(frames) - 1, x * step)]
        for y in range(height):
            # 只画 0~8kHz（低频在下）
            bin_ = int((1.0 - y / (height - 1.0)) * min(half - 1, int(8000 * size / SR)))
            v = math.log10(1.0 + mags[bin_] * 40.0) / math.log10(41.0)
            v = max(0.0, min(1.0, v))
            px[x, y] = (int(255 * v), int(200 * v * v), int(90 * v * v * v) + int(40 * v))
    img.save(path)


def main():
    os.makedirs(OUT, exist_ok=True)
    from PIL import Image, ImageDraw
    sheet = Image.new("RGB", (660, 30 + 110 * len(SOUNDS)), (18, 16, 20))
    d = ImageDraw.Draw(sheet)
    print("%-11s %6s %6s %6s %8s" % ("name", "dur/s", "peak", "rms", "centroid"))
    for i, (name, fn, seed, peak, wet, tail) in enumerate(SOUNDS):
        rng = random.Random(seed)
        raw = fn(rng)
        x = reverb(raw, wet=wet, tail=tail)
        x = finalize(x, peak)
        write_wav(os.path.join(OUT, name + ".wav"), x)
        dur, pk, rms, cen, frames = analyze(x)
        print("%-11s %6.2f %6.2f %6.3f %8.0f" % (name, dur, pk, rms, cen))
        spectrogram_png(os.path.join(OUT, "_spec_%s.png" % name), frames)
        sp = Image.open(os.path.join(OUT, "_spec_%s.png" % name))
        y = 20 + i * 110
        d.text((8, y), "%s  %.2fs  centroid %.0fHz" % (name, dur, cen), fill=(230, 220, 200))
        sheet.paste(sp, (8, y + 12))
        os.remove(os.path.join(OUT, "_spec_%s.png" % name))
    sheet.save(os.path.join(OUT, "_spectrograms.png"))
    print("预览已输出到", OUT)

    if "--apply" in sys.argv:
        os.makedirs(AUD, exist_ok=True)
        for name, _fn, _s, _p, _w, _t in SOUNDS:
            with open(os.path.join(OUT, name + ".wav"), "rb") as fsrc:
                data = fsrc.read()
            with open(os.path.join(AUD, name + ".wav"), "wb") as fdst:
                fdst.write(data)
        print("已同步到", AUD)


if __name__ == "__main__":
    main()
