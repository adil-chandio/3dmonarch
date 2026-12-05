"""
Krakatoa — a 10-second film. Renderer + timeline.  (v3)

HyperFrames render contract, honoured here:
  §1  every element shows over [start, start + duration)
  §2  the film's length is the root's data-duration (10.000 s)
  §3  one paused timeline per composition, seeked by absolute time
  §4  deterministic: no wall clock, no unseeded randomness, no network, no repeat:-1
  §5  an element's presence comes from the timeline, never from an animated display flag
  §12 each scene is a self-contained file (see compositions/*.html)

Capture backend is Pillow (headless Chrome is unavailable in this sandbox);
encode is FFmpeg. The timing model is identical: frame N = seek(N / fps).

v3 fixes, from the fact-check pass:
  * 172 dB, not 180 — the Batavia gasworks gauge read 2.5 inHg at 160 km, which
    is ~172 dB; ~180 dB is the estimate at 100 miles. The scale now runs to
    the 194 dB limit of sound in air, so the bar has somewhere to stop.
  * the wave rounded the globe 3 1/2 times (seven barograph passages, four
    outward and three home), not 4.
  * the logbook quote is Wallis's own words, trimmed to the line that matters.
New craft: real azimuthal map, a camera that moves, macro/micro shots, a
gated pulse that starts on the title, and typographic details that survive a
frame-by-frame scrub.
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
MAPS = os.path.join(HERE, "assets", "map")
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


def eio(p):
    return 0.5 - 0.5 * math.cos(math.pi * p)


def eio3(p):
    return p ** 3 * (p * (p * 6 - 15) + 10)


def back(p, s=2.0):
    p -= 1.0
    return p * p * ((s + 1) * p + s) + 1.0


def sinq(p):
    return 0.5 - 0.5 * math.cos(math.pi * p)


def L(a, b, p):
    return a + (b - a) * p


def mixc(a, b, p):
    return (int(L(a[0], b[0], p)), int(L(a[1], b[1], p)), int(L(a[2], b[2], p)))


# ---------------------------------------------------------------- fonts
ANTON, INTER, INTER_B, INTER_K = "Anton-Regular.ttf", "Inter-Regular.ttf", "Inter-Bold.ttf", "Inter-Black.ttf"
MONO, MONO_B = "JetBrainsMono-Regular.ttf", "JetBrainsMono-Bold.ttf"
BEBAS = "BebasNeue-Regular.ttf"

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
    if alpha <= 0.001 or not text:
        return 0.0
    rec = mask(text, fname, size, tracking)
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


VIG_PAPER = vig(0.28)
VIG_ASH = vig(0.50)


def grain(seed=11, amp=0.5):
    """film grain with a little chroma break so flats never look like vectors"""
    rng = np.random.default_rng(seed)
    g = (rng.normal(0.5, 0.19, (H, W, 3)) * 255).clip(0, 255).astype(np.uint8)
    g[..., 0] = np.roll(g[..., 0], 1, axis=1)
    g[..., 2] = np.roll(g[..., 2], -1, axis=1)
    im = Image.fromarray(g, "RGB").convert("RGBA")
    im.putalpha(Image.new("L", (W, H), int(255 * amp * 0.30)))
    return im


GRAIN = grain()


def finish(img, v, cam=(1.0, 0.5, 0.5)):
    """camera (zoom, centre x, centre y) -> vignette -> grain"""
    out = img
    z, cx, cy = cam
    if z > 1.0015:
        w, h = W / z, H / z
        x0 = min(max(cx * W - w / 2, 0), W - w)
        y0 = min(max(cy * H - h / 2, 0), H - h)
        out = img.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.LANCZOS)
    out = out.copy()
    out.alpha_composite(v)
    out.alpha_composite(GRAIN)
    return out.convert("RGB")


# ---------------------------------------------------------------- marks
def hline(cv, x, y, length, color, thick=3, p=1.0, alpha=1.0):
    if p <= 0.001 or length <= 0:
        return
    d = ImageDraw.Draw(cv)
    d.rectangle([x, y, x + length * p, y + thick], fill=color + (int(255 * c01(alpha)),))


def vline(cv, x, y, length, color, thick=3, p=1.0, alpha=1.0):
    if p <= 0.001 or length <= 0:
        return
    d = ImageDraw.Draw(cv)
    d.rectangle([x, y, x + thick, y + length * p], fill=color + (int(255 * c01(alpha)),))


def dot(cv, x, y, r, color, alpha=1.0):
    if alpha <= 0.001 or r <= 0:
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


def _blur_mask(mask_l, color, blur):
    """Blur the ALPHA only, then paint a flat colour through it.

    PIL blurs RGBA channels independently, so blurring a transparent-black
    plate drags the colour toward black and any soft edge comes out as a dark
    halo. Blurring an L mask and colouring afterwards keeps the falloff clean.
    """
    a = mask_l.filter(ImageFilter.GaussianBlur(blur))
    im = Image.new("RGBA", mask_l.size, color + (0,))
    im.putalpha(a)
    return im


def shadow(cv, cx, cy, w, h, radius=8, blur=30, alpha=150, spread=40):
    m = Image.new("L", (w + spread * 2, h + spread * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle([spread, spread, spread + w, spread + h], radius, fill=alpha)
    cv.alpha_composite(_blur_mask(m, (0, 0, 0), blur),
                       (int(cx - w / 2 - spread), int(cy - h / 2 - spread)))


def glow(cv, cx, cy, r, color, alpha=0.45, blur=None):
    if alpha <= 0.001:
        return
    blur = r * 0.9 if blur is None else blur
    pad = int(r * 2 + blur * 3)
    m = Image.new("L", (pad, pad), 0)
    ImageDraw.Draw(m).ellipse([pad / 2 - r, pad / 2 - r, pad / 2 + r, pad / 2 + r],
                              fill=int(255 * c01(alpha)))
    cv.alpha_composite(_blur_mask(m, color, blur), (int(cx - pad / 2), int(cy - pad / 2)))


def pill(cv, x, y, w, h, color=ASH, alpha=0.62):
    """a soft dark plate so instrument labels stay legible over a busy map"""
    m = Image.new("L", (int(w + 24), int(h + 24)), 0)
    ImageDraw.Draw(m).rounded_rectangle([12, 12, 12 + w, 12 + h], h / 2, fill=int(255 * c01(alpha)))
    cv.alpha_composite(_blur_mask(m, color, 7), (int(x - w / 2 - 12), int(y - h / 2 - 12)))


# ---------------------------------------------------------------- the world
LAT0, LON0 = -6.102, 105.423


def aqed(lat, lon):
    """degree -> disc coords, radius 1.0 == 180 deg of arc."""
    p1, l1 = math.radians(LAT0), math.radians(LON0)
    p, l = math.radians(lat), math.radians(lon)
    c = math.acos(max(-1.0, min(1.0, math.sin(p1) * math.sin(p) + math.cos(p1) * math.cos(p) * math.cos(l - l1))))
    th = math.atan2(math.sin(l - l1) * math.cos(p), math.cos(p1) * math.sin(p) - math.sin(p1) * math.cos(p) * math.cos(l - l1))
    return c / math.pi * math.sin(th), -(c / math.pi) * math.cos(th)


def great_km(lat, lon):
    p1, l1 = math.radians(LAT0), math.radians(LON0)
    p, l = math.radians(lat), math.radians(lon)
    return math.acos(max(-1.0, min(1.0, math.sin(p1) * math.sin(p) + math.cos(p1) * math.cos(p) * math.cos(l - l1)))) * 6371.0


def _load(name):
    return Image.open(os.path.join(MAPS, name)).convert("L")


_MAP = {}


def map_layer():
    if "l" not in _MAP:
        _MAP["l"] = _load("aqed_land.png")
        _MAP["c"] = _load("aqed_coast.png")
        _MAP["g"] = _load("aqed_graticule.png")
    return _MAP["l"], _MAP["c"], _MAP["g"]


# ================================================================ SCENES
# each scene gets local seconds (0 .. its data-duration)

X0, X1 = 132, W - 132

# ---- 1. HOOK : 4,800 km away --------------------------------------------
S1_D = 1.20


def s_hook(t):
    cv = PLATE_PAPER.copy()

    # eyebrow
    pe = e3(seg(t, 0.00, 0.24))
    put(cv, "27 AUGUST 1883   ·   10:02 AM", MONO, 24, STEEL_DIM, X0, 130, "ls", 5.0, pe)
    hline(cv, X0, 148, 470 * pe, STEEL_DIM, 2, pe, 0.85 * pe)

    # number counts up; the badge parks where the number will land
    pc = expo(seg(t, 0.04, 0.56))
    val = int(round(4800 * pc))
    ps = e4(seg(t, 0.00, 0.22))
    put(cv, f"{val:,}", ANTON, 342, INK, X0 - 12, 520 + 24 * (1 - ps), "ls", -10,
        c01(seg(t, 0.0, 0.06)), L(1.22, 1.0, ps), 28 * (1 - ps))

    pk = back(seg(t, 0.52, 0.70), 2.6)
    if pk > 0:
        wk = mask("4,800", ANTON, 342, -10)["w"]  # widest state
        put(cv, "KM", MONO_B, 58, EMBER, X0 + wk + 34, 356, "ls", 3.0, pk, L(0.7, 1.0, pk))

    # caption
    pa = e3(seg(t, 0.30, 0.52))
    put(cv, "away — and they still heard it.", INTER, 54, INK, X0 - 2, 640 + 14 * (1 - pa), "ls", 0, pa)

    # ---- distance beam
    by = 812
    pb = e4(seg(t, 0.14, 0.56))
    hline(cv, X0, by, (X1 - X0), (188, 178, 160), 2, pb, 1.0)

    pe2 = e4(seg(t, 0.24, 0.86))
    if pe2 > 0:
        w_ = (X1 - X0) * 0.985 * pe2
        hline(cv, X1 - 2 - w_, by, w_, EMBER, 3, 1.0, 0.95)

    pr = e4(seg(t, 0.16, 0.62))
    if pr > 0:
        for i in range(1, 26):
            x = X0 + (X1 - X0) * (i / 25)
            if x > X1 - 60:
                continue
            hh = 10 if i % 5 else 18
            hline(cv, x, by - hh + 2, 1, (180, 170, 152), hh, 0.9 * pr)

    # ---- Rodrigues: the far end of the story
    pR = e4(seg(t, 0.46, 0.70))
    if pR > 0:
        hline(cv, X0, by - 34, 1, INK, 34, 1.0, pR)
        dot(cv, X0, by, 9 * pR, INK, pR)
        circle(cv, X0, by, 22 * pR, INK, 2, 0.45 * pR)
        put(cv, "RODRIGUES", MONO_B, 19, INK, X0, by + 62, "ls", 3.0, pR)

    # ---- Perth
    if pe2 > 0.648:
        pP = e3(seg(t, 0.56, 0.74))
        xp = X0 + (X1 - X0) * 0.648
        hline(cv, xp, by - 26, 1, STEEL_DIM, 26, 1.0, pP)
        put(cv, "PERTH · 3,072 KM", MONO, 17, STEEL_DIM, xp + 8, by + 44, "ls", 2.6, pP)

    # ---- origin
    px_ = e4(seg(t, 0.22, 0.44))
    if px_ > 0:
        dot(cv, X1, by, 13 * px_, EMBER, 1.0)
        circle(cv, X1, by, 26 * px_, INK, 2, 0.5 * px_)
        put(cv, "KRAKATOA", MONO_B, 19, INK, X1, by + 44, "rs", 3.0, px_)
        put(cv, "ORIGIN", MONO, 15, STEEL, X1, by + 76, "rs", 3.4, px_ * 0.9)

    # ---- the evidence, quoted on the same plate as the measurement
    pq = e3(seg(t, 0.72, 1.02))
    put(cv, "“like the distant roar of heavy guns”", INTER, 34, mixc(INK, STEEL, 0.15), X0, 924,
        "ls", 0, pq * 0.95)
    put(cv, "— J. WALLIS, CHIEF OF POLICE", MONO, 17, STEEL_DIM, X0, 962, "ls", 3.2, pq)

    return cv, (L(1.0, 1.035, eio(seg(t, 0.0, S1_D))), 0.32, 0.52)


# ---- 2. TENSION : the logbook -------------------------------------------
S2_D = 1.85

CW, CH, CPAD = 1120, 396, 70


def _card_shadow():
    m = Image.new("L", (CW + CPAD * 2, CH + CPAD * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle([CPAD, CPAD + 10, CPAD + CW, CPAD + CH + 10], 4, fill=175)
    return _blur_mask(m, (0, 0, 0), 30)


CARD_SHADOW = _card_shadow()

QUOTE1 = "“Several times during the night, reports were"
QUOTE2 = "heard coming from the eastward, like the distant"
QUOTE3 = "roar of heavy guns.”"


def _card_face(n1=0, n2=0, n3=0, attrib=0.0):
    """the whole sheet, text included, so it moves as one physical object"""
    card = Image.new("RGBA", (CW + CPAD * 2, CH + CPAD * 2), (0, 0, 0, 0))
    card.alpha_composite(CARD_SHADOW)

    paper = Image.new("RGBA", (CW, CH), BONE + (255,))
    dp = ImageDraw.Draw(paper)
    for i in range(6):
        dp.line([(56, 128 + i * 42), (CW - 56, 128 + i * 42)], fill=(205, 194, 170, 175), width=1)
    dp.line([(104, 0), (104, CH)], fill=EMBER_DEEP + (40,), width=2)
    card.alpha_composite(paper, (CPAD, CPAD))

    put(card, "RODRIGUES · LOG OF THE CHIEF OF POLICE", MONO, 16, (136, 128, 112),
        CPAD + 140, CPAD + 62, "ls", 3.6)
    hline(card, CPAD + 140, CPAD + 84, 268, EMBER, 2, 1.0, 0.9)

    if n1:
        put(card, QUOTE1[:n1], MONO, 28, INK, CPAD + 140, CPAD + 156, "ls", 0.2)
    if n2:
        put(card, QUOTE2[:n2], MONO, 28, INK, CPAD + 140, CPAD + 202, "ls", 0.2)
    if n3:
        put(card, QUOTE3[:n3], MONO, 28, INK, CPAD + 140, CPAD + 248, "ls", 0.2)
    if attrib > 0:
        put(card, "— J. WALLIS · 27 AUG 1883", MONO, 16, (122, 114, 100),
            CPAD + 140, CPAD + 318, "ls", 2.4, attrib)
    return card


def s_cannon(t):
    cv = PLATE_ASH.copy()


    psw = seg(t, 0.02, 0.34)
    if 0 < psw < 1:
        y = L(-30, H + 30, psw)
        rect(cv, 0, y - 1, W, y + 2, EMBER, 0.13 * (1 - psw))

    # the sheet drops in, over-rotates, settles
    pc = e3(seg(t, 0.04, 0.38))
    cy = L(H + 30, H / 2 + 10, pc)
    cx = W / 2 - 20
    tilt = L(-6.4, -1.7, pc)

    n1 = int(len(QUOTE1) * seg(t, 0.22, 0.62))
    n2 = int(len(QUOTE2) * seg(t, 0.38, 0.80))
    n3 = int(len(QUOTE3) * seg(t, 0.54, 0.92))
    pa = e3(seg(t, 0.82, 1.04))

    card = _card_face(n1, n2, n3, pa)
    card = card.rotate(tilt, resample=Image.BICUBIC, expand=False)
    cv.alpha_composite(card, (int(cx - card.width / 2), int(cy - card.height / 2)))

    # the correction lands as a stamp
    pst = back(seg(t, 1.04, 1.26), 2.4)
    if pst > 0:
        txt = "THEY THOUGHT IT WAS CANNON FIRE"
        rec = mask(txt, MONO_B, 27, 2.6)
        bw, bh = rec["w"] + 64, 88
        box = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        db = ImageDraw.Draw(box)
        db.rectangle([0, 0, bw - 1, bh - 1], outline=EMBER + (255,), width=4)
        db.rectangle([7, 7, bw - 8, bh - 8], outline=EMBER + (90,), width=1)
        box.alpha_composite(colored(rec, EMBER), (32 - rec["pad"], 44 - rec["asc"] - rec["pad"] + 8))
        blend_into(cv, box, cx + 262, cy + 258, L(1.16, 1.0, pst), c01(pst * 1.4), 0, -6.5)

    return cv, (L(1.045, 1.0, eio(seg(t, 0.0, S2_D))), 0.5, 0.5)


# ---- 3. REVEAL : the name ------------------------------------------------
S3_D = 1.40


def s_title(t):
    cv = PLATE_PAPER.copy()

    # ember slab paints in behind the word, then holds
    # frame one: the slab is already a full-width hairline sitting on the paper.
    # Nothing at a cut is ever empty — the eye is never handed a blank screen.
    SLAB_T, SLAB_B, SLAB_MID = 292, 292 + 424, 292 + 212
    pin = e4(seg(t, 0.16, 0.44))
    if pin > 0.002:
        rect(cv, 0, SLAB_T, W * pin, SLAB_B, EMBER, 1.0)
        if pin < 0.999:
            glow(cv, W * pin, SLAB_MID, 46, EMBER, 0.5, 30)
    if pin < 0.06:
        hline(cv, 0, SLAB_MID - 2, W, EMBER, 4, 1.0, 1.0)

    word = "KRAKATOA"
    f = F(ANTON, 366)
    tracking = -15
    total = sum(f.getlength(c) for c in word) + tracking * (len(word) - 1)
    x = W / 2 - total / 2
    base = 620

    for i, ch in enumerate(word):
        p = e4(c01((t + 0.06 - i * 0.040) / 0.24))
        wch = f.getlength(ch)
        if p > 0:
            rec = mask(ch, ANTON, 366, 0)
            lay = colored(rec, INK, 1.0)
            dy = 168 * (1 - p)
            blend_into(cv, lay, x + wch / 2, base - rec["asc"] + rec["h"] / 2 + dy,
                       L(1.10, 1.0, p), c01(p * 1.7), 24 * (1 - p))
        x += wch + tracking

    # rule + sub
    ps = e3(seg(t, 0.40, 0.72))
    hline(cv, W / 2 - 430, base + 58, 860 * ps, INK, 3, ps, ps)
    put(cv, "SUNDA STRAIT   ·   26–27 AUGUST 1883   ·   10:02 AM", MONO, 25, INK, W / 2,
        base + 124 - 10 * (1 - ps), "cs", 5.2, ps)

    # top / bottom markers
    pm = e3(seg(t, 0.36, 0.68))
    put(cv, "CHAPTER 01", MONO, 19, STEEL, X0, 150, "ls", 4.6, pm)
    put(cv, "THE LOUDEST SOUND", MONO, 19, STEEL, X1, 150, "rs", 4.6, pm)
    hline(cv, X0, 168, (X1 - X0) * pm, STEEL_DIM, 1, 1.0, 0.55 * pm)

    # the ember slab recedes behind the rule at the end of the beat
    return cv, (L(1.0, 1.03, eio(seg(t, 0.0, S3_D))), 0.5, 0.54)


# ---- 4. PROOF : 172 dB at Batavia ---------------------------------------
S4_D = 2.00
SM = 194.0


def s_decibels(t):
    cv = PLATE_ASH.copy()

    pe = e3(seg(t, 0.00, 0.26))
    put(cv, "160 KM FROM THE VOLCANO · BATAVIA GASWORKS", MONO, 21, STEEL, X0, 158, "ls", 4.2, pe)
    hline(cv, X0, 176, 640 * pe, STEEL_DIM, 2, pe, 0.9 * pe)

    # number, per-digit so the width never jumps
    pnum = expo(seg(t, 0.04, 0.54))
    v = int(round(172 * pnum))
    s = str(v) if v >= 100 else str(v).rjust(3, " ")
    slot = F(ANTON, 430).getlength("0") + 6
    hot = seg(t, 0.48, 0.58)
    col = mixc(BONE, EMBER, hot)
    for i, ch in enumerate(s):
        if ch == " ":
            continue
        rec = mask(ch, ANTON, 430, 0)
        blend_into(cv, colored(rec, col, 1.0), X0 + i * slot + rec["w"] / 2 - 6, 424)

    pd = back(seg(t, 0.42, 0.64), 2.8)
    if pd > 0:
        put(cv, "dB", MONO_B, 74, BONE_DIM, X0 + 3 * slot + 30, 268, "ls", 2.0, pd, L(0.7, 1.0, pd))

    pc = e3(seg(t, 0.50, 0.80))
    put(cv, "the pressure gauge at the gasworks went off its scale", INTER, 40,
        (196, 188, 173), X0 + 4, 632 - 12 * (1 - pc), "ls", 0, pc)

    # ---- instrument scale, 0 .. 194 (the limit of sound in air)
    sy = 812
    sx0, sx1 = X0, X1
    ps = e4(seg(t, 0.12, 0.62))
    hline(cv, sx0, sy, sx1 - sx0, (78, 74, 68), 2, ps, 1.0)
    for vv in range(0, 195, 10):
        x = sx0 + (sx1 - sx0) * (vv / SM)
        if x > sx0 + (sx1 - sx0) * ps + 1:
            continue
        major = vv % 40 == 0 or vv == 194
        hh = 24 if major else 11
        hline(cv, x, sy - hh + 4, 1, (168, 160, 147) if major else (120, 114, 104), hh, 1.0,
              1.0 if major else 0.7)
        if major and vv in (0, 40, 80, 120, 160, 194):
            put(cv, str(vv), MONO, 20, EMBER if vv == 194 else (206, 197, 181), x, sy + 44, "cs", 1.6, 1.0)

    # reference labels, anchored inward so nothing hangs off the frame
    pa = c01(seg(t, 0.34, 0.58))
    xp = sx0 + (sx1 - sx0) * (130 / SM)
    put(cv, "PAIN THRESHOLD 130 dB", MONO, 15, (150, 142, 130), xp, sy + 100, "cs", 2.4, pa * 0.95)
    put(cv, "LIMIT OF SOUND IN AIR", MONO, 15, (150, 142, 130), sx1, sy + 100, "rs", 2.4, pa * 0.95)
    if ps > 0.98:
        p194 = c01(seg(t, 0.40, 0.64))
        hline(cv, sx1, sy - 74, 1, EMBER, 74, 1.0, p194 * 0.75)
        put(cv, "194", MONO_B, 17, EMBER, sx1 + 8, sy - 84, "ls", 1.0, p194)

    # magnitude fill
    pf = e4(seg(t, 0.18, 0.74))
    if pf > 0:
        fx = sx0 + (sx1 - sx0) * (172 / SM) * pf
        rect(cv, sx0, sy - 5, fx, sy - 1, EMBER, 0.55)
        rect(cv, sx0, sy - 9, fx, sy - 5, EMBER, 0.20)

    # needle pins at 172
    pn = e4(seg(t, 0.40, 0.78))
    if pn > 0:
        nx = sx0 + (sx1 - sx0) * (172 / SM) * pn
        hline(cv, nx - 2, sy - 58, 4, EMBER, 66, 1.0, 1.0)
        dot(cv, nx, sy - 66, 7, EMBER, pn)
        glow(cv, nx, sy - 66, 16, EMBER, 0.55 * pn, 14)
        if pn > 0.985:
            # it hit the stop
            k = c01((pn - 0.985) / 0.015)
            circle(cv, nx, sy - 66, 20 + 26 * k, EMBER, 2, 0.5 * (1 - k))
        put(cv, "8.5 kPa  ·  2.5 inHg", MONO, 17, (150, 142, 130), nx - 18, sy - 104, "rs", 2.4,
            0.9 * c01(seg(t, 0.66, 0.90)))

    return cv, (L(1.0, 1.025, eio(seg(t, 0.0, S4_D))), 0.46, 0.5)


# ---- 5. PROOF : the wave circles the Earth ------------------------------
S5_D = 1.75

# stations recorded in the 1888 report, for the quiet dots on the map
STATIONS = [
    (-31.95, 115.86),   # Perth
    (-19.72, 63.42),    # Rodrigues
    (-6.21, 106.85),    # Batavia
    (22.57, 88.36),     # Calcutta
    (40.71, -74.01),    # New York
    (48.21, 16.37),     # Vienna
    (35.68, 139.69),    # Tokyo
]


def s_globe(t):
    cv = PLATE_ASH.copy()
    gx, gy, R = 1382, 596, 402

    # ---- the world, azimuthal equidistant on Krakatoa
    pl = e3(seg(t, 0.00, 0.34))
    if pl > 0:
        land, coast, grat = map_layer()
        D = int(R * 2)
        disc = Image.new("RGBA", (D, D), (0, 0, 0, 0))

        for src, col, a in ((land, (126, 121, 111), 0.16), (grat, (96, 92, 84), 0.22)):
            lay = Image.new("RGBA", (D, D), col + (0,))
            lay.putalpha(src.resize((D, D), Image.LANCZOS).point(lambda v, a=a: int(v * a)))
            disc.alpha_composite(lay)

        lay = Image.new("RGBA", (D, D), BONE + (0,))
        lay.putalpha(coast.resize((D, D), Image.LANCZOS).point(lambda v: int(v * 0.70)))
        disc.alpha_composite(lay)

        # the limb: a hairline, plus a whisper of inside falloff so the disc
        # sits in the plate instead of on top of it
        rim = Image.new("RGBA", (D, D), (0, 0, 0, 0))
        circle(rim, D / 2, D / 2, D / 2 - 2, (126, 120, 110), 2, 0.55)
        circle(rim, D / 2, D / 2, D / 2 - 6, (96, 91, 84), 1, 0.30)
        disc.alpha_composite(rim)
        if pl < 1.0:
            disc.putalpha(disc.getchannel("A").point(lambda v: int(v * pl)))
        cv.alpha_composite(disc, (int(gx - D / 2), int(gy - D / 2)))

    # ---- stations
    pst = e3(seg(t, 0.20, 0.48))
    if pst > 0:
        for la, lo in STATIONS:
            nx, ny = aqed(la, lo)
            dot(cv, gx + nx * R, gy + ny * R, 2.6, BONE, 0.55 * pst)

    # ---- Krakatoa
    ox, oy = aqed(-6.102, 105.423)
    ox, oy = gx + ox * R, gy + oy * R
    po = c01(seg(t, 0.0, 0.08))
    if po > 0:
        glow(cv, ox, oy, 9, EMBER, 0.55 * po, 12)
        dot(cv, ox, oy, 4.5, EMBER, po)
        circle(cv, ox, oy, 15, EMBER, 2, po * 0.7)
        pill(cv, ox + 96, oy - 21, 104, 26, ASH, 0.55 * po)
        put(cv, "KRAKATOA", MONO_B, 14, EMBER, ox + 24, oy - 9, "ls", 2.6, po)

    # ---- Rodrigues, called out
    rx, ry = aqed(-19.72, 63.42)
    rx, ry = gx + rx * R, gy + ry * R
    pR = e3(seg(t, 0.26, 0.50))
    if pR > 0:
        dot(cv, rx, ry, 3.6, BONE, pR)
        circle(cv, rx, ry, 12, BONE, 1, 0.55 * pR)
        # callout: a short lead-out into the empty Indian Ocean, then a stack
        hline(cv, rx - 16, ry + 1, 28, (150, 144, 132), 1, pR, 0.9 * pR)
        pill(cv, rx - 84, ry - 30, 128, 42, ASH, 0.66 * pR)
        put(cv, "RODRIGUES", MONO_B, 15, BONE, rx - 40, ry - 32, "rs", 2.6, pR)
        put(cv, "4,781 KM", MONO, 14, STEEL, rx - 40, ry - 13, "rs", 2.4, 0.9 * pR)

    # ---- the wave: three fronts, wrapped at the antipode so they leave the
    #      map at the limb and come back in on the far side. three and a half
    #      laps, which is exactly what the barographs recorded.
    # The wave leaves the volcano, expands to the antipode, and re-enters from
    # the far side — on an azimuthal equidistant disc that is geometrically
    # correct: radius r and 360-r are the same great-circle distance. So a
    # front that has gone `d` degrees is drawn at radius d, and once d > 180 it
    # is drawn coming back in. Three lapsed rings plus the incoming third is
    # the 3.5 circuits the barographs recorded.
    rings = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SS = 3
    big = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    any_ring = False
    LAPS = 3.5
    for i in range(3):
        p = c01((t - 0.10 - i * 0.15) / (S5_D - 0.10))
        if p <= 0:
            continue
        any_ring = True
        ang = LAPS * 360.0 * eio(p) + i * 34.0
        ph = ang % 360.0
        # 0..180 out, 180..360 back in: the wave's radius on the disc, exactly
        rad = ph if ph <= 180.0 else 360.0 - ph
        rr = max(1.0, R * rad / 180.0) * SS
        a = (1 - p) ** 0.45
        circle(big, ox * SS, oy * SS, rr, EMBER, int(3 + 5 * (1 - p)) * SS, 0.80 * a)

    if any_ring:
        rings = big.resize((W, H), Image.LANCZOS)
        # fade the fronts out before they reach the copy on the left
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        ramp = np.clip((xx - 700) / 260.0, 0, 1)
        al = rings.getchannel("A")
        rings.putalpha(Image.fromarray((np.array(al, np.float32) * ramp).astype(np.uint8), "L"))
        # keep them under the world so the map still reads
        cv.alpha_composite(rings)

    # ---- the antipode, near Medellin: why the fronts come back in
    ax_, ay_ = aqed(6.102, 105.423 - 180.0)
    ax_, ay_ = gx + ax_ * R, gy + ay_ * R
    pA = c01(seg(t, 0.62, 0.84))
    if pA > 0:
        circle(cv, ax_, ay_, 7, BONE, 1, 0.55 * pA)
        dot(cv, ax_, ay_, 1.8, BONE, 0.8 * pA)
        pill(cv, ax_ + 13, ay_ + 28, 96, 24, ASH, 0.55 * pA)
        put(cv, "ANTIPODE", MONO, 12, (168, 161, 148), ax_ - 32, ay_ + 34, "ls", 2.2, pA * 0.95)

    # ---- copy
    pe = e3(seg(t, 0.0, 0.20))
    hline(cv, X0, 270, 190 * pe, EMBER, 5, pe, pe)
    put(cv, "THE PRESSURE WAVE", MONO, 21, STEEL, X0, 304, "ls", 4.2, pe)

    for i, line in enumerate(["CIRCLED", "THE EARTH"]):
        pp = e3(c01((t - 0.02 - i * 0.05) / 0.26))
        put(cv, line, ANTON, 104, BONE, X0 - 4, 418 + i * 104 + 22 * (1 - pp), "ls", -2.4, pp)

    # the number lands with the count, then stops
    pcnt = expo(seg(t, 0.50, 0.84))
    if pcnt > 0:
        pn = c01(pcnt * 1.35)
        dy = 12 * (1 - pn)
        # advance widths, not mask widths: tight type needs typographic metrics
        f5 = F(ANTON, 150)
        adv = f5.getlength("3") + f5.getlength(".") - 8
        put(cv, "3.5", ANTON, 150, BONE, X0 - 4, 742 + dy, "ls", -4.0, pn)
        put(cv, "×", ANTON, 150, EMBER, X0 - 4 + adv, 742 + dy, "ls", -4.0, pn)

    put(cv, "RECORDED ON 50+ BAROGRAPHS", MONO, 18, STEEL, X0 - 2, 800, "ls", 3.4,
        c01(seg(t, 0.58, 0.84)))
    put(cv, "OVER FIVE DAYS", MONO, 18, STEEL_DIM, X0 - 2, 832, "ls", 3.4,
        c01(seg(t, 0.68, 0.92)))

    return cv, (L(1.0, 1.03, eio(seg(t, 0.0, S5_D))), 0.62, 0.52)


# ---- 6. CLAIM -----------------------------------------------------------
S6_D = 0.80


def s_claim(t):
    cv = PLATE_PAPER.copy()

    p = e4(seg(t, 0.00, 0.18))
    sc = L(1.12, 1.0, p)
    bl = L(20, 0, p)
    a = c01(seg(t, 0.0, 0.04))

    # 142 pt Anton: cap height ~102 px, so a line on baseline B occupies
    # [B - 102, B]. Anything painted behind it has to clear that box.
    L1, L2 = 452, 640
    put(cv, "THE LOUDEST SOUND", ANTON, 142, INK, W / 2, L1, "cs", -6, a, sc, bl)

    # second line inverts into a full-bleed ember slab
    pblk = e4(seg(t, 0.06, 0.24))
    if pblk > 0:
        top, bot = L2 - 102 - 30, L2 + 30
        h2 = (bot - top) * pblk
        mid = (top + bot) / 2
        rect(cv, 0, mid - h2 / 2, W, mid + h2 / 2, EMBER, 1.0)
    put(cv, "IN RECORDED HISTORY", ANTON, 142, PAPER, W / 2, L2, "cs", -6,
        c01(seg(t, 0.10, 0.20)), 1.0, 0.0)

    pb = e4(seg(t, 0.16, 0.34))
    if pb > 0:
        w = 660 * pb
        hline(cv, W / 2 - w / 2, 786, w, INK, 3, pb, 0.85 * pb)

    pk = e3(seg(t, 0.22, 0.42))
    put(cv, "THE LARGEST ERUPTION IN MODERN HISTORY", MONO, 19, STEEL, W / 2, 844, "cs", 5.0, pk)

    return cv, (L(1.05, 1.0, eio(seg(t, 0.0, S6_D))), 0.5, 0.5)


# ---- 7. END CARD --------------------------------------------------------
S7_D = 1.00


def s_end(t):
    cv = PLATE_ASH.copy()

    pw = 0.12 + 0.88 * e4(seg(t, 0.0, 0.40))
    if pw > 0:
        gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dg = ImageDraw.Draw(gl)
        dg.rectangle([0, L(H, 760, pw), W, H], fill=(124, 24, 9, 92))
        gl = gl.filter(ImageFilter.GaussianBlur(104))
        cv.alpha_composite(gl)

    pc = expo(seg(t, 0.02, 0.30))
    val = int(round(36417 * pc))
    put(cv, f"{val:,}", ANTON, 290, EMBER, X0 - 10, 384, "ls", -8, 1.0)

    pl = e3(seg(t, 0.12, 0.36))
    put(cv, "PEOPLE KILLED", MONO, 28, BONE, X0, 486, "ls", 7.0, pl)

    pr = e4(seg(t, 0.18, 0.46))
    hline(cv, X0, 556, 1080 * pr, (96, 90, 82), 2, pr, pr)

    pm = e3(seg(t, 0.24, 0.54))
    w1 = put(cv, "KRAKATOA", ANTON, 120, BONE, X0, 704 - 18 * (1 - pm), "ls", -5, pm)
    put(cv, "1883", ANTON, 120, EMBER, X0 + w1 + 28, 704 - 18 * (1 - pm), "ls", -5, pm)

    pz = e3(seg(t, 0.34, 0.70))
    put(cv, "SOURCE · ROYAL SOCIETY, REPORT ON KRAKATOA, 1888", MONO, 18, (118, 111, 101), X0,
        H - 92, "ls", 3.2, pz)
    put(cv, "MADE WITH HYPERFRAMES", MONO, 18, (118, 111, 101), X1, H - 92, "rs", 3.2, pz)

    # the end card holds still: a moving camera here would crop the toll
    return cv, (1.0, 0.5, 0.5)


# ---------------------------------------------------------------- timeline
SCENES = [
    (0.00, S1_D, s_hook, VIG_PAPER),
    (1.20, S2_D, s_cannon, VIG_ASH),
    (3.05, S3_D, s_title, VIG_PAPER),
    (4.45, S4_D, s_decibels, VIG_ASH),
    (6.45, S5_D, s_globe, VIG_ASH),
    (8.20, S6_D, s_claim, VIG_PAPER),
    (9.00, S7_D, s_end, VIG_ASH),
]
assert abs(sum(s[1] for s in SCENES) - DUR) < 1e-9, sum(s[1] for s in SCENES)
for _a, _b in zip(SCENES, SCENES[1:]):
    assert abs((_a[0] + _a[1]) - _b[0]) < 1e-9, (_a, _b)


def seek(t, raw=False):
    for start, dur, fn, v in SCENES:
        if start <= t < start + dur:
            img, cam = fn(t - start)
            return img if raw else finish(img, v, cam)
    start, dur, fn, v = SCENES[-1]
    img, cam = fn(dur - 1e-4)
    return img if raw else finish(img, v, cam)


def main():
    args = sys.argv[1:]
    for a in args:
        if a.startswith("--frame="):
            n = int(a.split("=")[1])
            seek(n / FPS).save(os.path.join(RENDERS, f"frame-{n:04d}.png"))
            print("wrote", n)
            return
        if a.startswith("--sheet="):
            times = [float(x) for x in a.split("=", 1)[1].split(",")]
            cols = 3
            rows = (len(times) + cols - 1) // cols
            tw, th = 640, 360
            sheet = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
            for i, tt in enumerate(times):
                im = seek(tt).resize((tw, th), Image.LANCZOS)
                sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
            out = os.path.join(RENDERS, "contact-sheet.png")
            sheet.save(out)
            print("sheet", out, times)
            return

    for n in range(N):
        seek(n / FPS).save(os.path.join(WORK, f"f{n:04d}.png"), compress_level=1)
        if n % 30 == 0:
            print(f"{n}/{N}", flush=True)
    print("done")


if __name__ == "__main__":
    main()
