"""
Krakatoa — a 10-second film. Renderer + timeline.

HyperFrames render contract, honoured here:
  §1  every element shows over [start, start + duration)
  §2  the film's length is the root's data-duration (10.000 s)
  §3  one paused timeline per composition, seeked by absolute time
  §4  deterministic: no wall clock, no unseeded randomness, no network, no repeat:-1
  §5  an element's presence comes from the timeline, never from an animated display flag

Capture backend is Pillow (headless Chrome is unavailable in this sandbox);
encode is FFmpeg. The timing model is identical: frame N = seek(N / fps).
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------- constants
W, H, FPS, DUR = 1920, 1080, 30, 10.0
N = int(round(DUR * FPS))

INK = (11, 11, 12)
PAPER = (241, 235, 223)
PAPER_HI = (252, 248, 240)
PAPER_LO = (223, 212, 191)
ASH = (22, 22, 25)
ASH_HI = (45, 45, 51)
ASH_LO = (5, 5, 7)
EMBER = (255, 59, 31)
EMBER_DEEP = (176, 27, 9)
STEEL = (146, 139, 127)
STEEL_DIM = (104, 98, 89)
BONE = (232, 223, 206)
BONE_DIM = (170, 162, 147)

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "assets", "fonts")
RENDERS = os.path.join(HERE, "renders")
WORK = os.path.join(HERE, ".hyperframes", "artifacts", "frames")
os.makedirs(RENDERS, exist_ok=True)
os.makedirs(WORK, exist_ok=True)

# ---------------------------------------------------------------- easing


def c01(x):
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def seg(t, a, b):
    if b <= a:
        return 1.0 if t >= b else 0.0
    return c01((t - a) / (b - a))


def e4(p):
    return 1 - (1 - p) ** 4


def e3(p):
    return 1 - (1 - p) ** 3


def e2(p):
    return 1 - (1 - p) ** 2


def expo(p):
    return 1.0 if p >= 1.0 else 1 - 2 ** (-10 * p)


def expo_in(p):
    return 0.0 if p <= 0.0 else 2 ** (10 * (p - 1))


def back(p, s=2.0):
    p -= 1.0
    return p * p * ((s + 1) * p + s) + 1.0


def sinq(p):
    return 0.5 - 0.5 * math.cos(math.pi * p)


def L(a, b, p):
    return a + (b - a) * p


# ---------------------------------------------------------------- fonts
ANTON, INTER, INTER_B, INTER_K = "Anton-Regular.ttf", "Inter-Regular.ttf", "Inter-Bold.ttf", "Inter-Black.ttf"
MONO, MONO_B = "JetBrainsMono-Regular.ttf", "JetBrainsMono-Bold.ttf"

_fc = {}


def F(name, size):
    k = (name, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(os.path.join(FONTS, name), size)
    return _fc[k]


# ---------------------------------------------------------------- text layers
_tc = {}


def mask(text, fname, size, tracking=0.0, pad=48):
    """white-on-transparent mask + metrics, cached"""
    key = (text, fname, size, tracking)
    if key in _tc:
        return _tc[key]
    f = F(fname, size)
    if tracking:
        ws = [f.getlength(c) for c in text]
        tw = sum(ws) + tracking * max(0, len(text) - 1)
    else:
        ws = None
        tw = f.getlength(text)
    asc, desc = f.getmetrics()
    th = asc + desc
    im = Image.new("L", (int(math.ceil(tw)) + pad * 2, th + pad * 2), 0)
    d = ImageDraw.Draw(im)
    if ws:
        x = pad
        for c, w in zip(text, ws):
            d.text((x, pad), c, font=f, fill=255)
            x += w + tracking
        last_w = ws[-1] if ws else 0
    else:
        d.text((pad, pad), text, font=f, fill=255)
    rec = {"img": im, "w": int(math.ceil(tw)), "h": th, "pad": pad, "asc": asc}
    _tc[key] = rec
    return rec


def colored(rec, color, alpha=1.0):
    im = rec["img"]
    solid = Image.new("RGBA", im.size, color + (0,))
    solid.putalpha(im.point(lambda v: int(v * alpha)))
    return solid


def blend_into(canvas, layer, cx, cy, scale=1.0, alpha=1.0, blur=0.0, rot=0.0):
    im = layer
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if blur > 0.25:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    if alpha < 1.0:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    canvas.alpha_composite(im, (int(round(cx - im.width / 2)), int(round(cy - im.height / 2))))


def put(canvas, text, fname, size, color, x, y, anchor="ls", tracking=0.0, alpha=1.0, scale=1.0, blur=0.0):
    """anchor: h in {l,c,r}, v in {s (baseline), c (centre), t (top)}"""
    rec = mask(text, fname, size, tracking)
    if alpha <= 0.001:
        return 0.0
    lay = colored(rec, color, 1.0)
    if scale != 1.0:
        lay = lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.LANCZOS)
    if blur > 0.25:
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
    if alpha < 1.0:
        lay = lay.copy()
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    w, h = lay.width, lay.height
    ox = rec["pad"] * (w / rec["img"].width) if rec["img"].width else 0
    oy = rec["pad"] * (h / rec["img"].height) if rec["img"].height else 0
    if anchor[0] == "c":
        px = x - w / 2
    elif anchor[0] == "r":
        px = x - w + ox
    else:
        px = x - ox
    if anchor[1] == "s":
        py = y - (rec["asc"] + rec["pad"]) * (h / rec["img"].height) if rec["img"].height else y
    elif anchor[1] == "c":
        py = y - h / 2
    else:
        py = y - oy
    canvas.alpha_composite(lay, (int(round(px)), int(round(py))))
    return rec["w"] * scale


# ---------------------------------------------------------------- plates
def radial(top, mid, bot, cx, cy, r, e=0.55):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx / W - cx) / r
    dy = (yy / H - cy) / r
    d = np.clip(np.sqrt(dx * dx + dy * dy) / 1.2, 0, 1)[..., None]
    a, b, c = (np.array(v, np.float32) for v in (top, mid, bot))
    return Image.fromarray(np.where(d < e, a + (b - a) * (d / e), b + (c - b) * ((d - e) / (1 - e))).astype(np.uint8)).convert("RGBA")


PLATE_PAPER = radial(PAPER_HI, PAPER, PAPER_LO, 0.24, 0.14, 1.5)
PLATE_ASH = radial(ASH_HI, ASH, ASH_LO, 0.5, 0.38, 1.05)


def vig(strength):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W / 2) / (W / 2)
    dy = (yy - H / 2) / (H / 2)
    r = np.sqrt(dx * dx * 0.85 + dy * dy * 0.6)
    a = np.clip((r - 0.62) / 0.8, 0, 1) ** 1.6 * strength
    im = np.zeros((H, W, 4), np.uint8)
    im[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(im, "RGBA")


VIG_PAPER = vig(0.30)
VIG_ASH = vig(0.52)


def grain(seed=11, amp=0.5):
    rng = np.random.default_rng(seed)
    g = (rng.normal(0.5, 0.19, (H, W)).clip(0, 1) * 255).astype(np.uint8)
    g = Image.fromarray(g, "L").convert("RGBA")
    g.putalpha(Image.new("L", (W, H), int(255 * amp * 0.35)))
    return g


GRAIN = grain()


def finish(img, v):
    out = img.copy()
    out.alpha_composite(v)
    out.alpha_composite(GRAIN)
    return out.convert("RGB")


# ---------------------------------------------------------------- marks
def hline(cv, x, y, length, color, thick=3, p=1.0, alpha=1.0):
    if p <= 0.001 or length <= 0:
        return
    d = ImageDraw.Draw(cv)
    d.rectangle([x, y, x + length * p, y + thick], fill=color + (int(255 * c01(alpha)),))


def dot(cv, x, y, r, color, alpha=1.0):
    if alpha <= 0.001:
        return
    d = ImageDraw.Draw(cv)
    d.ellipse([x - r, y - r, x + r, y + r], fill=color + (int(255 * c01(alpha)),))


def circle(cv, x, y, r, color, width=2, alpha=1.0):
    if alpha <= 0.001 or r <= 0:
        return
    d = ImageDraw.Draw(cv)
    d.ellipse([x - r, y - r, x + r, y + r], outline=color + (int(255 * c01(alpha)),), width=width)


def aarc(cv, box, a0, a1, color, width=2, alpha=1.0):
    if alpha <= 0.001 or abs(a1 - a0) < 0.4:
        return
    d = ImageDraw.Draw(cv)
    d.arc(box, a0, a1, fill=color + (int(255 * c01(alpha)),), width=width)


def rect(cv, x0, y0, x1, y1, color, alpha=1.0):
    if alpha <= 0.001:
        return
    d = ImageDraw.Draw(cv)
    d.rectangle([x0, y0, x1, y1], fill=color + (int(255 * c01(alpha)),))


def shadow(cv, cx, cy, w, h, radius=8, blur=30, alpha=150, spread=40):
    sh = Image.new("RGBA", (w + spread * 2, h + spread * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.rounded_rectangle([spread, spread, spread + w, spread + h], radius, fill=(0, 0, 0, alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    cv.alpha_composite(sh, (int(cx - w / 2 - spread), int(cy - h / 2 - spread)))


# ================================================================ SCENES
# each scene gets local seconds (0 .. its data-duration)

# ---- 1. HOOK : 4,800 km away -------------------------------------------
S1_D = 1.15
X0, X1 = 132, W - 132


def s_hook(t):
    cv = PLATE_PAPER.copy()

    # eyebrow
    pe = e3(seg(t, 0.00, 0.28))
    hline(cv, X0, 148, 470, STEEL_DIM, 2, pe, 0.85 * pe)
    put(cv, "27 AUGUST 1883   ·   10:02 AM", MONO, 24, STEEL_DIM, X0, 130, "ls", 5.0, pe)

    # number counts up
    pc = expo(seg(t, 0.02, 0.52))
    val = int(round(4800 * pc))
    txt = f"{val:,}"

    ps = e4(seg(t, 0.00, 0.26))
    put(cv, txt, ANTON, 342, INK, X0 - 12, 520 + 26 * (1 - ps), "ls", -10, c01(seg(t, 0.0, 0.07)),
        L(1.24, 1.0, ps), 30 * (1 - ps))

    # KM badge
    pk = back(seg(t, 0.34, 0.56), 2.6)
    wk = mask(f"{val:,}", ANTON, 342, -10)["w"]
    if pk > 0:
        bx, by = X0 + wk + 34, 356
        put(cv, "KM", MONO_B, 58, EMBER, bx, by, "ls", 3.0, pk, L(0.72, 1.0, pk))

    # caption
    pa = e3(seg(t, 0.42, 0.70))
    put(cv, "away — and they still heard it.", INTER, 54, INK, X0 - 2, 640 + 16 * (1 - pa), "ls", 0, pa)

    # ---- distance beam (fills the right / lower frame)
    by = 812
    pb = e4(seg(t, 0.18, 0.78))
    # baseline
    hline(cv, X0, by, (X1 - X0), (186, 176, 158), 2, pb, 1.0)
    # ember progress segment from Krakatoa (right) leftwards
    pe2 = e4(seg(t, 0.30, 1.05))
    if pe2 > 0:
        seg_w = (X1 - X0) * 0.985 * pe2
        hline(cv, X1 - 2 - seg_w, by, seg_w, EMBER, 3, 1.0, 0.95)

    # fixed ticks
    for frac, lab in ((0.0, "RODRIGUES"), (0.648, "PERTH 3,110 KM")):
        x = X0 + (X1 - X0) * frac
        if frac <= pe2 + 0.02 or frac == 0.0:
            a = c01(seg(t, 0.34, 0.52))
            if frac:
                a *= c01(seg(t, 0.55, 0.75))
            if a > 0:
                hline(cv, x, by - 26, 1, STEEL_DIM, 26, 1.0, a)
                put(cv, lab, MONO, 19, STEEL_DIM, x, by + 44, "cs" if frac else "ls", 3.0, a)

    # Krakatoa end mark
    px_ = e4(seg(t, 0.26, 0.50))
    if px_ > 0:
        dot(cv, X1, by, 13 * px_, EMBER, 1.0)
        circle(cv, X1, by, 26 * px_, INK, 2, 0.5 * px_)
        put(cv, "KRAKATOA", MONO_B, 19, INK, X1, by + 44, "rs", 3.0, px_)
        # small "0 km" under
        put(cv, "ORIGIN", MONO, 15, STEEL, X1, by + 76, "rs", 3.4, px_ * 0.9)

    # ruler ticks along beam
    pr = e4(seg(t, 0.20, 0.60))
    if pr > 0:
        for i in range(1, 26):
            x = X0 + (X1 - X0) * (i / 25)
            if x > X1 - 60:
                continue
            h = 10 if i % 5 else 18
            hline(cv, x, by - h + 2, 1, (176, 166, 148), h, 0.9 * pr)

    return cv


# ---- 2. TENSION : the logbook -------------------------------------------
S2_D = 1.95

CW, CH, CPAD = 1120, 396, 70


def _card_shadow():
    im = Image.new("RGBA", (CW + CPAD * 2, CH + CPAD * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([CPAD, CPAD + 10, CPAD + CW, CPAD + CH + 10], 4, fill=(0, 0, 0, 175))
    return im.filter(ImageFilter.GaussianBlur(32))


CARD_SHADOW = _card_shadow()


def _card_face(draw_quote=(0, 0), attrib=0.0):
    """the whole sheet, text included, so it rotates as one physical object"""
    card = Image.new("RGBA", (CW + CPAD * 2, CH + CPAD * 2), (0, 0, 0, 0))
    card.alpha_composite(CARD_SHADOW)

    paper = Image.new("RGBA", (CW, CH), BONE + (255,))
    dp = ImageDraw.Draw(paper)
    for i in range(7):
        dp.line([(56, 122 + i * 40), (CW - 56, 122 + i * 40)], fill=(205, 194, 170, 185), width=1)
    dp.line([(104, 0), (104, CH)], fill=EMBER_DEEP + (44,), width=2)
    card.alpha_composite(paper, (CPAD, CPAD))

    # letterhead, inside the sheet so it tilts with it
    put(card, "RODRIGUES · LOG OF THE CHIEF OF POLICE", MONO, 16, (136, 128, 112), CPAD + 140, CPAD + 62, "ls", 3.6)
    hline(card, CPAD + 140, CPAD + 84, 268, EMBER, 2, 1.0, 0.9)

    q1, q2 = "“reports, coming from the eastward,", "like the distant roar of heavy guns.”"
    n1, n2 = draw_quote
    if n1:
        put(card, q1[:n1], MONO, 34, INK, CPAD + 140, CPAD + 172, "ls", 0.2)
    if n2:
        put(card, q2[:n2], MONO, 34, INK, CPAD + 140, CPAD + 226, "ls", 0.2)
    if attrib > 0:
        put(card, "— J. WALLIS · CHIEF OF POLICE · 27 AUG 1883", MONO, 17, (122, 114, 100),
            CPAD + 140, CPAD + 300, "ls", 2.4, attrib)
    return card


def s_cannon(t):
    cv = PLATE_ASH.copy()

    pg = e3(seg(t, 0.0, 0.7))
    if pg > 0:
        lg = mask("GUNS", ANTON, 660, -26)
        blend_into(cv, colored(lg, (33, 33, 38), 1.0), W / 2 + 30, H / 2 + 70, 1.0, 0.9 * pg)

    psw = seg(t, 0.02, 0.36)
    if 0 < psw < 1:
        y = L(-30, H + 30, psw)
        rect(cv, 0, y - 1, W, y + 2, EMBER, 0.15 * (1 - psw))

    pc = e3(seg(t, 0.06, 0.46))
    cy = L(H + 420, H / 2 + 6, pc)
    cx = W / 2
    tilt = L(-5.2, -1.6, pc)

    q1, q2 = "“reports, coming from the eastward,", "like the distant roar of heavy guns.”"
    n1 = int(len(q1) * seg(t, 0.28, 0.70))
    n2 = int(len(q2) * seg(t, 0.44, 0.96))
    pa = e3(seg(t, 0.96, 1.24))

    card = _card_face((n1, n2), pa)
    card = card.rotate(tilt, resample=Image.BICUBIC, expand=False)
    cv.alpha_composite(card, (int(cx - card.width / 2), int(cy - card.height / 2)))

    pst = back(seg(t, 1.20, 1.48), 2.4)
    if pst > 0:
        txt = "THEY THOUGHT IT WAS CANNON FIRE"
        rec = mask(txt, MONO_B, 27, 2.6)
        bw, bh = rec["w"] + 60, 86
        box = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        db = ImageDraw.Draw(box)
        db.rectangle([0, 0, bw - 1, bh - 1], outline=EMBER + (255,), width=4)
        box.alpha_composite(colored(rec, EMBER), (30 - rec["pad"], 44 - rec["asc"] - rec["pad"] + 8))
        blend_into(cv, box, cx + 250, cy + 250, L(0.84, 1.0, pst), c01(pst * 1.5), 0, -7.0)

    return cv


# ---- 3. REVEAL : the name ----------------------------------------------
S3_D = 1.35


def s_title(t):
    cv = PLATE_PAPER.copy()

    # ember field sweeps through, then is wiped out
    pin = e4(seg(t, 0.26, 0.56))
    pout = e3(seg(t, 0.94, 1.22))
    if pin > 0:
        rect(cv, 0, 292, W * pin, 292 + 424, EMBER, 1.0)
        if pout > 0:
            rect(cv, 0, 292, W * (0.001 + pout), 292 + 424, PAPER, 0.98)

    word = "KRAKATOA"
    f = F(ANTON, 372)
    tracking = -16
    total = sum(f.getlength(c) for c in word) + tracking * (len(word) - 1)
    x = W / 2 - total / 2
    base = 618

    for i, ch in enumerate(word):
        p = e4(c01((t - 0.00 - i * 0.042) / 0.26))
        wch = f.getlength(ch)
        if p > 0:
            rec = mask(ch, ANTON, 372, 0)
            lay = colored(rec, INK, 1.0)
            dy = 170 * (1 - p)
            blend_into(cv, lay, x + wch / 2, base - rec["asc"] + rec["h"] / 2 + dy, L(1.12, 1.0, p), c01(p * 1.7), 26 * (1 - p))
        x += wch + tracking

    # rule + sub
    ps = e3(seg(t, 0.50, 0.86))
    hline(cv, W / 2 - 430, base + 56, 860 * ps, INK, 3, ps, ps)
    put(cv, "SUNDA STRAIT   ·   26–27 AUGUST 1883   ·   10:02 AM", MONO, 25, INK, W / 2, base + 122 - 12 * (1 - ps), "cs", 5.2, ps)

    # top / bottom markers
    pm = e3(seg(t, 0.42, 0.80))
    put(cv, "CHAPTER 01", MONO, 19, STEEL, X0, 150, "ls", 4.6, pm)
    put(cv, "THE LOUDEST SOUND", MONO, 19, STEEL, X1, 150, "rs", 4.6, pm)
    hline(cv, X0, 168, (X1 - X0) * pm, STEEL_DIM, 1, 1.0, 0.55 * pm)

    return cv


# ---- 4. PROOF : 180 dB --------------------------------------------------
S4_D = 1.95


def s_decibels(t):
    cv = PLATE_ASH.copy()

    pe = e3(seg(t, 0.00, 0.30))
    put(cv, "MEASURED 160 KM FROM THE VOLCANO · BATAVIA GASWORKS", MONO, 21, STEEL, X0, 158, "ls", 4.2, pe)
    hline(cv, X0, 176, 620 * pe, STEEL_DIM, 2, pe, 0.9 * pe)

    # number, per-digit so the width never jumps
    pnum = expo(seg(t, 0.04, 0.62))
    val = 180 * pnum
    s = f"{int(round(val))}".rjust(3, "0")
    if int(round(val)) >= 100:
        s = f"{int(round(val))}"
        s = s.rjust(3, " ") if len(s) < 3 else s
    slot = F(ANTON, 430).getlength("0") + 6
    hot = seg(t, 0.56, 0.66)
    col = (
        int(L(BONE[0], EMBER[0], hot)),
        int(L(BONE[1], EMBER[1], hot)),
        int(L(BONE[2], EMBER[2], hot)),
    )
    for i, ch in enumerate(s):
        if ch == " ":
            continue
        rec = mask(ch, ANTON, 430, 0)
        blend_into(cv, colored(rec, col, 1.0), X0 + i * slot + rec["w"] / 2 - 6, 424)

    # dB unit
    pd = back(seg(t, 0.50, 0.74), 2.8)
    if pd > 0:
        put(cv, "dB", MONO_B, 74, BONE_DIM, X0 + 3 * slot + 34, 268, "ls", 2.0, pd, L(0.7, 1.0, pd))

    # caption
    pc = e3(seg(t, 0.58, 0.92))
    put(cv, "the loudest sound ever measured on Earth", INTER, 42, (196, 188, 173), X0 + 4, 632 - 14 * (1 - pc), "ls", 0, pc)

    # instrument scale
    sy = 812
    sx0, sx1 = X0, X1
    SM = 194.0
    ps = e4(seg(t, 0.16, 0.72))
    hline(cv, sx0, sy, sx1 - sx0, (78, 74, 68), 2, ps, 1.0)
    for v in range(0, 195, 10):
        x = sx0 + (sx1 - sx0) * (v / SM)
        if x > sx0 + (sx1 - sx0) * ps + 1:
            continue
        major = v % 40 == 0 or v == 194
        hh = 24 if major else 11
        hline(cv, x, sy - hh + 4, 1, (168, 160, 147) if major else (120, 114, 104), hh, 1.0, 1.0 if major else 0.7)
        if major and v in (0, 40, 80, 120, 160, 194):
            put(cv, str(v), MONO, 20, (206, 197, 181) if v != 194 else EMBER, x, sy + 44, "cs", 1.6, 1.0)

    # reference labels
    for v, lab, dy in ((130, "PAIN THRESHOLD", 100), (194, "LIMIT OF SOUND IN AIR", 128)):
        x = sx0 + (sx1 - sx0) * (v / SM)
        pa = c01(seg(t, 0.42, 0.66))
        put(cv, lab, MONO, 15, (150, 142, 130), x, sy + dy, "cs", 2.6, pa * 0.95)

    # magnitude fill: the axis becomes the instrument
    pf = e4(seg(t, 0.22, 0.82))
    if pf > 0:
        fx = sx0 + (sx1 - sx0) * (180 / SM) * pf
        rect(cv, sx0, sy - 5, fx, sy - 1, EMBER, 0.55)
        rect(cv, sx0, sy - 9, fx, sy - 5, EMBER, 0.22)

    # needle
    pn = e4(seg(t, 0.46, 0.86))
    if pn > 0:
        nx = sx0 + (sx1 - sx0) * (180 / SM) * pn
        hline(cv, nx - 2, sy - 58, 4, EMBER, 66, 1.0, 1.0)
        dot(cv, nx, sy - 66, 7, EMBER, pn)
        # glow
        gl = Image.new("RGBA", (60, 60), (0, 0, 0, 0))
        ImageDraw.Draw(gl).ellipse([16, 16, 44, 44], fill=EMBER + (120,))
        gl = gl.filter(ImageFilter.GaussianBlur(10))
        cv.alpha_composite(gl, (int(nx - 30), int(sy - 96)))

    return cv


# ---- 5. PROOF : the wave circles the Earth ------------------------------
S5_D = 1.80


def s_globe(t):
    cv = PLATE_ASH.copy()
    gx, gy, R = 1330, 570, 300

    p = e3(seg(t, 0.00, 0.50))
    if p > 0:
        circle(cv, gx, gy, R, (96, 91, 84), 2, 0.55 * p)
        for k in (0.34, 0.64, 0.87):
            aarc(cv, [gx - R * k, gy - R, gx + R * k, gy + R], -90, 270 * p, (84, 80, 74), 2, 0.5 * p)
        for kk in (-0.66, -0.33, 0.0, 0.33, 0.66):
            w = R * math.sqrt(max(0.0, 1 - kk * kk))
            y = gy + R * kk
            aarc(cv, [gx - w, y - R * 0.15, gx + w, y + R * 0.15], 180, 180 + 180 * p, (74, 70, 65), 1, 0.45 * p)

    ox, oy = gx - R * 0.70, gy + R * 0.26
    po = c01(seg(t, 0.0, 0.12))
    if po > 0:
        dot(cv, ox, oy, 10, EMBER, po)
        circle(cv, ox, oy, 24, EMBER, 2, po * 0.75)
        put(cv, "KRAKATOA", MONO_B, 16, EMBER, ox - 34, oy - 34, "rs", 3.0, po)

    # three rings, drawn on their own plate and faded out before the copy
    rings = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    any_ring = False
    for i in range(3):
        pp = c01((t - 0.12 - i * 0.20) / 1.10)
        if pp <= 0:
            continue
        any_ring = True
        rr = L(24, 600, expo(pp))
        a = (1 - pp) ** 1.5
        circle(rings, ox, oy, rr, EMBER, 2 + int(4 * (1 - pp)), 0.9 * a)
    psh = seg(t, 0.14, 0.60)
    if 0 < psh < 1:
        any_ring = True
        circle(rings, ox, oy, L(10, 190, e3(psh)), (255, 140, 96), 3, 0.55 * (1 - psh))

    if any_ring:
        gx0, gx1 = 830, 1010
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        ramp = np.clip((xx - gx0) / (gx1 - gx0), 0, 1)[..., None]
        al = rings.getchannel("A")
        mask_new = Image.fromarray((np.array(al, np.float32) * ramp[..., 0]).astype(np.uint8), "L")
        rings.putalpha(mask_new)
        cv.alpha_composite(rings)

    # left copy
    pe = e3(seg(t, 0.0, 0.22))
    hline(cv, X0, 300, 260 * pe, EMBER, 5, pe, pe)
    for i, line in enumerate(["THE PRESSURE", "WAVE CIRCLED", "THE EARTH"]):
        pp = e3(c01((t - 0.0 - i * 0.05) / 0.30))
        put(cv, line, ANTON, 92, BONE, X0 - 4, 392 + i * 92 + 24 * (1 - pp), "ls", -2.6, pp)

    pcnt = expo(seg(t, 0.62, 1.00))
    n = max(1, int(round(1 + 3 * pcnt)))
    put(cv, f"{min(n,4)}×", ANTON, 128, EMBER, X0 - 4, 742, "ls", -3.4, c01(pcnt * 1.4))
    put(cv, "RECORDED ON BAROGRAPHS WORLDWIDE", MONO, 19, STEEL, X0 - 2, 792, "ls", 3.4, c01(seg(t, 0.70, 0.95)))
    put(cv, "FOR FIVE DAYS AFTER THE BLAST", MONO, 19, STEEL_DIM, X0 - 2, 826, "ls", 3.4, c01(seg(t, 0.80, 1.02)))

    return cv


# ---- 6. CLAIM ------------------------------------------------------------
S6_D = 0.75


def s_claim(t):
    cv = PLATE_PAPER.copy()

    p = e4(seg(t, 0.00, 0.20))
    sc = L(1.10, 1.0, p)
    bl = L(22, 0, p)
    a = c01(seg(t, 0.0, 0.05))

    # ember slab behind the second line
    pblk = e4(seg(t, 0.06, 0.26))
    put(cv, "THE LOUDEST SOUND", ANTON, 146, INK, W / 2, 470, "cs", -6, a, sc, bl)
    put(cv, "IN RECORDED HISTORY", ANTON, 146, INK, W / 2, 618, "cs", -6, a, sc, bl)

    # ember bar
    pb = e4(seg(t, 0.10, 0.30))
    if pb > 0:
        w = 940 * pb
        rect(cv, W / 2 - w / 2, 700, W / 2 + w / 2, 709, EMBER, 1.0)

    # tiny footer
    pk = e3(seg(t, 0.16, 0.34))
    put(cv, "THE LARGEST ERUPTION IN MODERN HISTORY", MONO, 19, STEEL, W / 2, 790, "cs", 5.0, pk)

    return cv


# ---- 7. END CARD ---------------------------------------------------------
S7_D = 1.05


def s_end(t):
    cv = PLATE_ASH.copy()

    # ember wash rises from the bottom
    pw = e4(seg(t, 0.0, 0.42))
    if pw > 0:
        gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dg = ImageDraw.Draw(gl)
        dg.rectangle([0, L(H, 640, pw), W, H], fill=(120, 22, 8, 120))
        gl = gl.filter(ImageFilter.GaussianBlur(70))
        cv.alpha_composite(gl)

    pc = expo(seg(t, 0.02, 0.34))
    val = int(round(36417 * pc))
    put(cv, f"{val:,}", ANTON, 290, EMBER, X0 - 10, 384, "ls", -8, c01(seg(t, 0.0, 0.04)))

    pl = e3(seg(t, 0.16, 0.44))
    put(cv, "PEOPLE KILLED", MONO, 28, BONE, X0, 486, "ls", 7.0, pl)

    pr = e4(seg(t, 0.24, 0.56))
    hline(cv, X0, 556, 1080 * pr, (96, 90, 82), 2, pr, pr)

    pm = e3(seg(t, 0.30, 0.64))
    w1 = put(cv, "KRAKATOA", ANTON, 120, BONE, X0, 704 - 20 * (1 - pm), "ls", -5, pm)
    put(cv, "1883", ANTON, 120, EMBER, X0 + w1 + 28, 704 - 20 * (1 - pm), "ls", -5, pm)

    pz = e3(seg(t, 0.44, 0.86))
    put(cv, "SOURCE · ROYAL SOCIETY, REPORT ON KRAKATOA, 1888", MONO, 18, (118, 111, 101), X0, H - 92, "ls", 3.2, pz)
    put(cv, "MADE WITH HYPERFRAMES", MONO, 18, (118, 111, 101), X1, H - 92, "rs", 3.2, pz)

    return cv


# ---------------------------------------------------------------- timeline
SCENES = [
    (0.00, S1_D, s_hook, VIG_PAPER),
    (S1_D, S2_D, s_cannon, VIG_ASH),
    (S1_D + S2_D, S3_D, s_title, VIG_PAPER),
    (S1_D + S2_D + S3_D, S4_D, s_decibels, VIG_ASH),
    (S1_D + S2_D + S3_D + S4_D, S5_D, s_globe, VIG_ASH),
    (S1_D + S2_D + S3_D + S4_D + S5_D, S6_D, s_claim, VIG_PAPER),
    (S1_D + S2_D + S3_D + S4_D + S5_D + S6_D, S7_D, s_end, VIG_ASH),
]
assert abs(sum(s[1] for s in SCENES) - DUR) < 1e-9, sum(s[1] for s in SCENES)


def seek(t, raw=False):
    for start, dur, fn, v in SCENES:
        if start <= t < start + dur:
            img = fn(t - start)
            return img if raw else finish(img, v)
    start, dur, fn, v = SCENES[-1]
    img = fn(dur - 1e-4)
    return img if raw else finish(img, v)


def main():
    args = sys.argv[1:]
    for a in args:
        if a.startswith("--frame="):
            n = int(a.split("=")[1])
            seek(n / FPS).save(os.path.join(RENDERS, f"frame-{n:04d}.png"))
            print("wrote", n)
            return
        if a.startswith("--sheet="):
            # contact sheet of the requested times
            times = [float(x) for x in a.split("=", 1)[1].split(",")]
            cols = 2
            rows = (len(times) + cols - 1) // cols
            tw, th = 760, 428
            sheet = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
            for i, tt in enumerate(times):
                im = seek(tt).resize((tw, th), Image.LANCZOS)
                sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
            sheet.save(os.path.join(RENDERS, "contact-sheet.png"))
            print("sheet", times)
            return

    for n in range(N):
        seek(n / FPS).save(os.path.join(WORK, f"f{n:04d}.png"), compress_level=1)
        if n % 30 == 0:
            print(f"{n}/{N}", flush=True)
    print("done")


if __name__ == "__main__":
    main()
