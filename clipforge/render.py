"""
Clipforge — "one word". A 12-second product film, rendered frame by frame.

We watch a finished cut full-frame. The editor slides in around it; clips land
on the beat; the playhead starts and the viewer is playing *the same clock we
are* — outer time and inner time are one timeline, which is what makes the
film feel operated rather than played back. Then a cursor selects a word, asks,
and the cut changes underneath it. The export fills, the film takes the frame,
and the claim lands on paper.

Nothing is a screenshot and nothing is invented: the surface is the product's
own editor, drawn from the same spec the HTML composition uses, and every
feature on screen is one the pipeline really has.

HyperFrames contract:
  §1  every element shows over [start, start + duration)
  §2  the film is the root's data-duration (12.000 s = 360 frames)
  §3  one paused timeline, seeked by absolute time
  §4  deterministic: no clock, no unseeded random, no network, no repeat:-1
  §5  presence comes from time, never from an animated display flag

Backend is Pillow (no headless Chrome here) with the same seek model:
frame N = seek(N / 30).
"""

import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------- constants
W, H, FPS, DUR = 1920, 1080, 30, 14.0
N = int(round(DUR * FPS))

PAPER = (245, 246, 247)
PANEL = (255, 255, 255)
INK = (17, 19, 23)
MUTED = (108, 113, 121)
HAIR = (224, 225, 221)
HAIR2 = (237, 237, 233)
EMBER = (255, 74, 28)
SURF = (14, 15, 18)
BONE = (243, 242, 238)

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


def eio(p):
    return 0.5 - 0.5 * math.cos(math.pi * p)


def eio3(p):
    return p ** 3 * (p * (p * 6 - 15) + 10)


def back(p, s=1.5):
    p -= 1.0
    return p * p * ((s + 1) * p + s) + 1.0


def L(a, b, p):
    return a + (b - a) * p


def mixc(a, b, p):
    return (int(L(a[0], b[0], p)), int(L(a[1], b[1], p)), int(L(a[2], b[2], p)))


# ---------------------------------------------------------------- fonts
_fc = {}


def _face(name, size):
    key = (name, size)
    if key in _fc:
        return _fc[key]
    src = os.path.join(FONTS, name)
    ttf = os.path.join(WORK, os.path.splitext(name)[0] + ".ttf")
    if not os.path.exists(ttf):
        from fontTools.ttLib import TTFont

        f = TTFont(src)
        f.flavor = None
        f.save(ttf)
    _fc[key] = ImageFont.truetype(ttf, size)
    return _fc[key]


def DISP(size, weight=900):
    return _face(f"archivo-latin-{weight}-normal.woff2", size)


def MONO(size, weight=400):
    return _face(f"jetbrains-mono-latin-{weight}-normal.woff2", size)


def tw(s, f, tracking=0.0):
    """advance width of a string under this renderer, exactly"""
    if not s:
        return 0.0
    if tracking == 0.0:
        return f.getlength(s)
    return sum(f.getlength(c) for c in s) + tracking * (len(s) - 1)


# ---------------------------------------------------------------- primitives
# Every translucent mark is composited, never written: ImageDraw on an RGBA
# canvas replaces pixels (including their alpha) instead of blending them, and
# a replaced pixel over the cut reads as a hole. One tile per mark.
def rra(cv, box, r, fill, alpha=1.0):
    a = c01(alpha)
    if a <= 0.002:
        return
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], max(0, int(r)), fill=int(255 * a))
    lay = Image.new("RGBA", (w, h), fill + (0,))
    lay.putalpha(m)
    cv.alpha_composite(lay, (x0, y0))


def rr_out(cv, box, r, color, width=1, alpha=1.0):
    a = c01(alpha)
    if a <= 0.002:
        return
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], max(0, int(r)), outline=int(255 * a),
                                        width=width)
    lay = Image.new("RGBA", (w, h), color + (0,))
    lay.putalpha(m)
    cv.alpha_composite(lay, (x0, y0))


def line(cv, x0, y0, x1, y1, color, width=1, alpha=1.0):
    a = c01(alpha)
    if a <= 0.002:
        return
    x0, y0, x1, y1 = [int(round(v)) for v in (x0, y0, x1, y1)]
    bx0, by0 = min(x0, x1) - width - 1, min(y0, y1) - width - 1
    bx1, by1 = max(x0, x1) + width + 2, max(y0, y1) + width + 2
    w, h = bx1 - bx0, by1 - by0
    if w <= 0 or h <= 0:
        return
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).line([(x0 - bx0, y0 - by0), (x1 - bx0, y1 - by0)],
                           fill=int(255 * a), width=width)
    lay = Image.new("RGBA", (w, h), color + (0,))
    lay.putalpha(m)
    cv.alpha_composite(lay, (bx0, by0))


def text(cv, s, font, color, x, y, anchor="ls", alpha=1.0, tracking=0.0):
    """baseline-left by default; 'cs' is centre on the string, 'rs' right"""
    a = c01(alpha)
    if not s or a <= 0.002:
        return 0.0
    total = tw(s, font, tracking)
    if anchor[0] == "c":
        px = x - total / 2
    elif anchor[0] == "r":
        px = x - total
    else:
        px = x
    if a >= 0.998:
        d = ImageDraw.Draw(cv)
        if not tracking:
            d.text((px, y), s, font=font, fill=color + (255,), anchor="ls")
        else:
            cx = px
            for c in s:
                d.text((cx, y), c, font=font, fill=color + (255,), anchor="ls")
                cx += font.getlength(c) + tracking
        return total
    asc, desc = font.getmetrics()
    hh = asc + desc
    mw = int(total) + 4
    m = Image.new("L", (max(1, mw), hh + 2), 0)
    dm = ImageDraw.Draw(m)
    if not tracking:
        dm.text((2, asc), s, font=font, fill=int(255 * a), anchor="ls")
    else:
        cx = 2
        for c in s:
            dm.text((cx, asc), c, font=font, fill=int(255 * a), anchor="ls")
            cx += font.getlength(c) + tracking
    lay = Image.new("RGBA", m.size, color + (0,))
    lay.putalpha(m)
    cv.alpha_composite(lay, (int(px) - 2, int(y) - asc))
    return total


def soft_shadow(cv, box, blur, alpha, offset=(0, 6), radius=20, color=(0, 0, 0)):
    a = c01(alpha)
    if a <= 0.002:
        return
    bw, bh = box[2] - box[0], box[3] - box[1]
    m = Image.new("L", (int(bw + blur * 4), int(bh + blur * 4)), 0)
    ImageDraw.Draw(m).rounded_rectangle([blur * 2, blur * 2, blur * 2 + bw, blur * 2 + bh],
                                        int(radius), fill=int(255 * a))
    m = m.filter(ImageFilter.GaussianBlur(blur))
    lay = Image.new("RGBA", m.size, color + (0,))
    lay.putalpha(m)
    cv.alpha_composite(lay, (int(box[0] - blur * 2 + offset[0]), int(box[1] - blur * 2 + offset[1])))


def panel(cv, box, radius=18, shadow=True, fill=PANEL, outline=HAIR, alpha=1.0):
    if alpha <= 0.002:
        return
    if shadow:
        soft_shadow(cv, box, 24, 0.10 * alpha, (0, 12), radius)
    rra(cv, box, radius, fill, alpha)
    if outline is not None:
        rr_out(cv, box, radius, outline, 1, alpha)


# ---------------------------------------------------------------- ground + cursor
def ground():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = (xx / W - 0.18), (yy / H - 0.06)
    d = np.clip(np.sqrt(dx * dx + dy * dy) / 1.30, 0, 1)[..., None]
    arr = (np.array(PAPER, np.float32) + np.array((5, 5, 6), np.float32) * (1 - d) ** 2)
    arr = np.repeat(arr, 3, axis=2) if arr.shape[2] == 1 else arr
    return Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")


GROUND = None
GRAIN = None


def paint_ground():
    global GROUND
    if GROUND is None:
        GROUND = ground()
    return GROUND.copy()


CURSOR = None


def cursor_layer():
    global CURSOR
    if CURSOR is None:
        im = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        pts = [(7, 5), (7, 63), (21, 49), (31, 75), (43, 70), (33, 44), (53, 44)]
        d.polygon(pts, fill=INK + (255,))
        d.line(pts + [pts[0]], fill=(255, 255, 255, 240), width=3, joint="curve")
        CURSOR = im
    return CURSOR


def draw_cursor(cv, x, y, alpha=1.0, press=0.0):
    if alpha <= 0.002:
        return
    im = cursor_layer()
    im = im.resize((int(im.width * 1.12), int(im.height * 1.12)), Image.LANCZOS)
    k = 1 - 0.09 * press
    if k < 0.999:
        im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.putalpha(im.getchannel("A").point(lambda v: int(v * 0.22)))
    sh = sh.filter(ImageFilter.GaussianBlur(5))
    cv.alpha_composite(sh, (int(x + 6), int(y + 10)))
    cv.alpha_composite(im, (int(x), int(y)))


def click_ring(cv, x, y, p, color=EMBER, r0=9, r1=36):
    if 0 < p < 1:
        rad = L(r0, r1, e2(p))
        a = (1 - p) ** 1.7
        w = int(rad * 2) + 4
        lay = Image.new("RGBA", (w, w), color + (0,))
        m = Image.new("L", (w, w), 0)
        ImageDraw.Draw(m).ellipse([2, 2, w - 2, w - 2], outline=int(190 * a), width=2)
        lay.putalpha(m)
        cv.alpha_composite(lay, (int(x - rad) - 2, int(y - rad) - 2))


# ================================================================ timing
BPM = 120.0
BEAT = 60.0 / BPM            # 0.500 s, from the index, never accumulated

# 24 beats, six bars of 2 s. every cut lands on a bar line.
S = dict(
    hook=(0.00, 2.00),       # the cut, full frame: its first shot, live
    arrive=(2.00, 3.00),     # the editor slides in around it
    build=(3.00, 5.00),      # clips land, one per eighth
    play=(5.00, 6.50),       # the playhead starts; the viewer is the same clock
    select=(6.50, 7.00),     # the word is selected by drag
    ask=(7.00, 8.00),        # the agent answers; the cut changes
    export=(8.00, 9.50),     # the render fills
    flood=(9.50, 10.00),     # the export button becomes the film
    film=(10.00, 11.00),     # the film's last card, full frame
    claim=(11.00, 12.75),    # change a word. the cut follows.
    end=(12.75, 14.00),      # the mark
)

# -- geometry ---------------------------------------------------------------
APP = (44, 36, 1876, 1044)
VIEW_BIG = (196, 104, 1732, 976)
VIEW_EDIT = (128, 122, 1258, 790)
INSP = (1282, 122, 1832, 790)
DOCK = (96, 812, 1832, 1012)
PAD_L, PAD_R = 300, 1800
T_SPAN = 14.0

ROW_Y, ROW_H, CLIP_H = 884, 42, 32
PLAY_BTN = (100, 806)
RET = (1712, 452)          # the return key inside the prompt field
EXPORT_BTN = (1616, 20, 1848, 52)

# the cut inside the viewer
CUT = [("MAKE", 0.0, 2.0), ("ONE LINE", 2.0, 4.0), ("THE CUT", 4.0, 9.86),
       ("THAT SELLS", 9.86, 14.0)]


def t2x(sec):
    return PAD_L + (sec / T_SPAN) * (PAD_R - PAD_L)


def app_rect(t):
    p = e3(seg(t, 2.04, 2.46))
    dy = (1 - p) * 86
    return (APP[0], APP[1] + dy, APP[2], APP[3] + dy)


def viewer_rect(t):
    # the export floods the frame in ember (9.42 -> 9.86); underneath it, the
    # viewer swaps to full frame on the same frame the cut reaches its ember
    # card. both sides of the swap are ember, so it reads as one move.
    if t >= 9.86:
        return [0, 0, W, H]
    a = eio(seg(t, 2.04, 2.54))
    b = eio3(seg(t, 2.54, 2.96))
    r = [L((0, 0, W, H)[i], VIEW_BIG[i], a) for i in range(4)]
    return [L(r[i], VIEW_EDIT[i], b) for i in range(4)]


def punch(t):
    """scale about a point. in on the selection, out before the flood."""
    s_in = eio3(seg(t, 6.56, 6.94))
    s_out = eio3(seg(t, 8.86, 9.20))
    return 1.0 + 0.30 * s_in * (1 - s_out)


def flood(t):
    """the export button becomes the film: an ember rect grows to the frame."""
    p = e4(seg(t, 9.44, 9.86))
    if p <= 0:
        return None
    b = (EXPORT_BTN[0], EXPORT_BTN[1] + 86, EXPORT_BTN[2], EXPORT_BTN[3] + 86)
    r = [L(b[i], (0, 0, W, H)[i], p) for i in range(4)]
    # overshoot by 2 px while moving so the band has no seam against the app
    r[0] -= 2
    r[1] -= 2
    return r


def playhead_at(t):
    """where the playhead stands. before the click it sits at the play-in point."""
    return t


def inner_time(t):
    """ONE clock. The cut is 12 s long and the film is 12 s long: the playhead,
    the viewer and the frame you are looking at are all the same number. The
    first two seconds are the cut full-frame, so what opens the film is the
    film's own opening shot, not a still."""
    return t


# ---------------------------------------------------------------- the cut
def cut_font(h):
    return DISP(max(22, int(h * 0.215)))


def word_box(word, box, which=1):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    f = cut_font(h)
    lx = x0 + w * 0.085
    baseline = y0 + h * 0.43 + which * h * 0.255
    return (lx, baseline - f.size * 0.76, lx + f.getlength(word), baseline + f.size * 0.07)


def cut_frame(u, box, edited=False):
    """the finished film. four shots, hard cuts, type set at full ink and then
    still — the viewer is meant to read as a cut that is already finished."""
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = max(2, x1 - x0), max(2, y1 - y0)
    cv = Image.new("RGBA", (w, h), SURF + (255,))
    u = max(0.0, u)
    f = cut_font(h)
    lx = w * 0.085

    def grid(a=1.0):
        for i in range(1, 8):
            xx = w * 0.62 + i * (w * 0.30 / 8)
            line(cv, xx, h * 0.16, xx, h * 0.84, (44, 47, 54), 1, a)

    # ---- 1. MAKE  (0.0 - 2.0)
    if u < 2.0:
        grid()
        for i, ch in enumerate("MAKE"):
            text(cv, ch, f, BONE, lx + i * (tw("M", f) + h * 0.012), h * 0.43, "ls", 1.0,
                 -h * 0.012)
        pr = e4(seg(u, 0.06, 0.40))
        line(cv, lx, h * 0.53, lx + w * 0.30 * pr, h * 0.53, EMBER, max(2, int(h * 0.007)), 1.0)
        text(cv, "LAUNCH FILM / 01", MONO(max(11, int(h * 0.023)), 600), (128, 132, 140),
             lx, h * 0.145, "ls", 1.0, 3)
        text(cv, "14.0 s · four shots · one line", MONO(max(10, int(h * 0.020)), 500),
             (146, 150, 158), lx, h * 0.90, "ls", 0.9, 1.4)

    # ---- 2. ONE LINE  (2.0 - 4.0): the film cuts, smaller type, the line rule
    elif u < 4.0:
        v = u - 2.0
        grid()
        f2 = DISP(max(20, int(h * 0.125)))
        yb = h * 0.50
        text(cv, "ONE", f2, (176, 180, 188), lx, yb, "ls", 1.0, -h * 0.005)
        text(cv, "LINE", f2, BONE, lx, yb + h * 0.145, "ls", 1.0, -h * 0.005)
        pr = e3(seg(v, 0.0, 0.25))
        line(cv, lx, yb + h * 0.205, lx + (w * 0.52) * pr, yb + h * 0.205, EMBER,
             max(2, int(h * 0.005)), 1.0)
        text(cv, "02 / 04", MONO(max(10, int(h * 0.020)), 600), (120, 124, 132),
             w * 0.915, h * 0.90, "rs", 0.9, 2)

    # ---- 3. THE CUT  (4.0 - 9.86): the shot the agent is asked to change
    elif u < 9.86:
        grid()
        text(cv, "THE", f, BONE, lx, h * 0.43, "ls", 1.0, -h * 0.012)
        w2 = "FILM" if edited else "CUT"
        text(cv, w2, f, BONE, lx, h * 0.43 + h * 0.255, "ls", 1.0, -h * 0.012)
        if edited:
            line(cv, lx, h * 0.43 + h * 0.255 + h * 0.07, lx + f.getlength(w2),
                 h * 0.43 + h * 0.255 + h * 0.07, EMBER, max(2, int(h * 0.006)), 1.0)
        text(cv, "03 / 04", MONO(max(11, int(h * 0.023)), 600), (126, 130, 138),
             w * 0.915, h * 0.90, "rs", 0.75, 2)

    # ---- 4. THAT SELLS  (9.86 - 14.0)
    else:
        rra(cv, (0, 0, w, h), 0, EMBER, 1.0)
        text(cv, "THAT", f, INK, lx, h * 0.36, "ls", 1.0, -h * 0.012)
        text(cv, "SELLS", f, INK, lx, h * 0.36 + h * 0.255, "ls", 1.0, -h * 0.012)
        v = u - 9.86
        ps = seg(v, 0.10, 0.70)
        if 0 < ps < 1:
            yy = L(-h * 0.06, h * 1.06, e3(ps))
            line(cv, 0, yy, w, yy, (255, 255, 255), max(2, int(h * 0.005)),
                 0.42 * (1 - abs(ps - 0.5) * 1.7))
        if edited:
            text(cv, "AGENT PASS · WORD 4", MONO(max(10, int(h * 0.020)), 600), INK,
                 lx, h * 0.885, "ls", 0.55, 2.2)
        text(cv, "04 / 04", MONO(max(11, int(h * 0.023)), 600), INK, w * 0.915, h * 0.90,
             "rs", 0.55, 2)
    return cv


# ================================================================ pointer
POINTER = None


def pointer_layer():
    global POINTER
    if POINTER is None:
        im = Image.new("RGBA", (26, 26), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([2, 2, 24, 24], fill=EMBER + (255,))
        d.ellipse([7, 7, 19, 19], fill=(255, 255, 255, 255))
        POINTER = im
    return POINTER


def draw_pointer(cv, x, y, alpha=1.0):
    if alpha <= 0.002:
        return
    im = pointer_layer()
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    cv.alpha_composite(im, (int(x) - 13, int(y) - 13))


# ================================================================ app chrome
def draw_app(cv, t, a):
    if a <= 0.002:
        return
    ax0, ay0, ax1, ay1 = [int(v) for v in app_rect(t)]
    panel(cv, (ax0, ay0, ax1, ay1), 20, True, PANEL, HAIR, a)
    bar_a = a * seg(t, 2.26, 2.46)      # the window's top bar fades in last
    for i, c in enumerate(((226, 106, 94), (231, 184, 92), (138, 192, 120))):
        rra(cv, (ax0 + 26 + i * 20, ay0 + 20, ax0 + 36 + i * 20, ay0 + 30), 5, c, bar_a)
    text(cv, "launch-film-v3", MONO(15, 600), (118, 122, 128), ax0 + 112, ay0 + 32, "ls", bar_a, 1.2)
    text(cv, "12.0 s · 30 fps · 1920 × 1080", MONO(14, 400), (156, 160, 166),
         ax1 - 244, ay0 + 32, "rs", bar_a * 0.9, 1.2)
    line(cv, ax0, ay0 + 50, ax1, ay0 + 50, HAIR, 1, bar_a)
    rail_a = a * seg(t, 2.30, 2.50)
    if rail_a > 0.002:
        for i in range(5):
            gy = ay0 + 96 + i * 44
            gx = ax0 + 28
            live = i == 1
            if live:
                rra(cv, (gx - 10, gy - 12, gx + 26, gy + 24), 8, (255, 236, 230), rail_a)
            c = EMBER if live else (158, 162, 168)
            if i == 0:      # film
                rr_out(cv, (gx, gy - 6, gx + 16, gy + 12), 3, c, 2, rail_a)
                rra(cv, (gx + 5, gy - 2, gx + 7, gy + 8), 1, c, rail_a)
            elif i == 1:    # timeline
                for j in range(3):
                    rra(cv, (gx, gy - 6 + j * 7, gx + (10 if j != 1 else 16), gy - 3 + j * 7), 1,
                        c, rail_a)
            elif i == 2:    # type
                rra(cv, (gx + 4, gy - 8, gx + 11, gy + 12), 1, c, rail_a)
            elif i == 3:    # audio
                for j, hh in enumerate((5, 11, 8, 13, 6)):
                    rra(cv, (gx + j * 3, gy - hh / 2, gx + j * 3 + 2, gy + hh / 2), 1, c, rail_a)
            else:           # export
                rr_out(cv, (gx, gy - 7, gx + 16, gy + 13), 3, c, 2, rail_a)
    draw_export(cv, t, a, ay0 - APP[1])
    draw_dock(cv, t, a, ay0 - APP[1])
    draw_inspector(cv, t, a)
    draw_transport(cv, t, a)


def draw_export(cv, t, a, dy):
    a2 = a * seg(t, 2.32, 2.52)
    if a2 <= 0.002:
        return
    bx = (EXPORT_BTN[0], EXPORT_BTN[1] + dy, EXPORT_BTN[2], EXPORT_BTN[3] + dy)
    prog = e3(seg(t, 8.06, 9.44))
    running = t >= 8.02
    if not running:
        rra(cv, bx, 7, PANEL, a2)
        rr_out(cv, bx, 7, HAIR, 1, a2)
        text(cv, "EXPORT", MONO(13, 600), INK, (bx[0] + bx[2]) / 2, bx[3] - 11, "cs", a2, 1.4)
        return
    # while it renders the button is the meter: ember fills left -> right,
    # the label inverts as the fill passes under it
    rra(cv, bx, 7, PANEL, a2)
    rra(cv, bx, 7, EMBER, a2 * prog)
    rr_out(cv, bx, 7, EMBER, 1, a2)
    lab = "RENDERING" if prog < 0.999 else "DONE"
    lw = tw(lab, MONO(13, 600), 1.4)
    side = PANEL if t < 8.9 else INK
    text(cv, lab, MONO(13, 600), side, (bx[0] + bx[2]) / 2, bx[3] - 11, "cs", a2, 1.4)
    if prog < 1:
        line(cv, bx[0], bx[3] + 4, bx[0] + (bx[2] - bx[0]) * prog, bx[3] + 4, EMBER, 2, a2)


def draw_transport(cv, t, a):
    a2 = a * seg(t, 2.30, 2.50)
    if a2 <= 0.002:
        return
    x, y = PLAY_BTN
    d = ImageDraw.Draw(cv)
    d.polygon([(x, y - 7), (x, y + 7), (x + 13, y)], fill=INK + (int(255 * a2),))
    ph = playhead_at(t)
    sec = int(ph)
    ff = int(round((ph % 1.0) * 30))
    f = MONO(15, 600)
    tc = f"00:00:{sec:02d}:{ff:02d}"
    # tabular timecode: draw each digit in a fixed cell so it does not jitter
    cw = f.getlength("0")
    cx = 132
    for i, ch in enumerate(tc):
        w_ = cw if ch.isdigit() else cw * 0.62
        text(cv, ch, f, (124, 128, 134), cx, 812, "ls", a2, 0)
        cx += w_


def draw_dock(cv, t, a, dy):
    k = a * seg(t, 2.28, 2.50)
    if k <= 0.002:
        return
    dk = (DOCK[0], DOCK[1] + dy, DOCK[2], DOCK[3] + dy)
    panel(cv, dk, 16, True, PANEL, HAIR, k)
    ry = dk[1] + 40
    line(cv, PAD_L, ry, PAD_R, ry, HAIR, 1, k)
    for i in range(int(T_SPAN * 2) + 1):
        sec = i * 0.5
        x = t2x(sec)
        major = abs(sec - round(sec)) < 1e-6
        line(cv, x, ry, x, ry + (9 if major else 4), (198, 200, 196) if major else (219, 220, 216),
             1, k)
        if major:
            text(cv, f"0:{int(sec):02d}", MONO(11, 400), (156, 160, 166), x, ry + 26, "cs",
                 0.9 * k, 0.4)

    for name, row in (("TYPE", 0), ("B-ROLL", 1), ("MUSIC", 2)):
        y = ROW_Y + dy + row * ROW_H
        text(cv, name, MONO(11, 600), (152, 156, 162), 108, y + 20, "ls", k * 0.95, 1.8)
        line(cv, 96, y + 30, 1832, y + 30, HAIR2, 1, k * 0.9)

    for i, (label, a0, a1) in enumerate(CUT):
        land = 3.00 + i * 0.25
        p = seg(t, land, land + 0.20)
        if p <= 0:
            continue
        y = ROW_Y + dy
        b = (t2x(a0), y, t2x(a1), y + CLIP_H)
        sc = back(p, 1.4)
        cx_, cy_ = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        w2, h2 = (b[2] - b[0]) * sc, (b[3] - b[1]) * sc
        bb = (cx_ - w2 / 2, cy_ - h2 / 2, cx_ + w2 / 2, cy_ + h2 / 2)
        selected = (i == 1 and t >= 6.92)
        rra(cv, bb, 5, (238, 238, 234), p)
        rr_out(cv, bb, 5, EMBER if selected else (212, 213, 208), 2 if selected else 1, p)
        if selected:
            for hx in (bb[0], bb[2]):
                rra(cv, (hx - 3, cy_ - 6, hx + 3, cy_ + 6), 2, PANEL, p)
                rr_out(cv, (hx - 3, cy_ - 6, hx + 3, cy_ + 6), 2, EMBER, 1, p)
        lab = "THE FILM" if (i == 1 and t >= 7.46) else label
        inset = 14 if selected else 9
        text(cv, lab, MONO(11, 600), (48, 51, 56), bb[0] + inset, bb[3] - 10, "ls", p, 0.5)

    # the two lanes the cut sits over, so the programme reads as a real edit
    for label, a0, a1, row in (("city_02", 0.2, 2.2, 1), ("hands_04", 2.5, 4.4, 1),
                               ("sweep_01", 5.0, 7.4, 1)):
        p = seg(t, 3.62 + (a0 * 0.18), 3.82 + (a0 * 0.18))
        if p <= 0:
            continue
        y = ROW_Y + dy + row * ROW_H
        bb = (t2x(a0), y, t2x(a1), y + CLIP_H)
        rra(cv, bb, 5, (234, 235, 231), p)
        n = max(2, int((bb[2] - bb[0]) / 24))
        for j in range(n):
            xx = bb[0] + 4 + j * ((bb[2] - bb[0] - 8) / n)
            rra(cv, (xx, bb[1] + 6, xx + 13, bb[3] - 6), 2, (207, 209, 204), p * 0.9)
        text(cv, label, MONO(10, 600), (128, 132, 136), bb[0] + 1, bb[1] - 4, "ls", p * 0.85, 0.4)
    p = seg(t, 3.40, 3.62)
    if p > 0:
        y = ROW_Y + dy + 2 * ROW_H
        bb = (t2x(0.0), y, t2x(8.0), y + CLIP_H)
        rra(cv, bb, 5, (248, 221, 210), p)
        mid = (bb[1] + bb[3]) / 2
        n = max(10, int((bb[2] - bb[0]) / 4))
        rng = np.random.default_rng(11)
        for j in range(n):
            xx = bb[0] + 2 + j * ((bb[2] - bb[0] - 4) / n)
            hh = float(rng.uniform(2, 10))
            line(cv, xx, mid - hh, xx, mid + hh, (226, 108, 72), 1, p * 0.8)
        text(cv, "neon_rise", MONO(10, 600), (198, 96, 62), bb[0] + 4, bb[3] + 12, "ls", p, 0.4)

    ph = playhead_at(t)
    pd = 1 - seg(t, 9.54, 9.70)
    if t >= 5.0 and pd > 0:
        x = t2x(ph)
        line(cv, x, dk[1] + 22, x, dk[3] - 10, EMBER, 2, pd)
        ImageDraw.Draw(cv).polygon([(x - 6, dk[1] + 14), (x + 6, dk[1] + 14), (x, dk[1] + 26)],
                                   fill=EMBER + (int(255 * pd),))
        text(cv, f"{ph:0.1f}", MONO(11, 600), EMBER, x, dk[1] + 10, "cs", pd, 0.3)


def draw_inspector(cv, t, a):
    a2 = a * seg(t, 2.30, 2.52)
    if a2 <= 0.002:
        return
    x0, y0, x1, y1 = INSP
    panel(cv, INSP, 14, False, PANEL, HAIR, a2)
    changed = t >= 7.46
    sel = t >= 6.92
    label = ("INSPECTOR" if not sel else ("CLIP · THE CUT" if not changed else "CLIP · THE FILM"))
    text(cv, label, MONO(12, 600), (136, 140, 146), x0 + 20, y0 + 34, "ls", a2, 2.0)

    rows = [("START", "4.00 s"), ("END", "9.86 s"), ("DURATION", "5.86 s"),
            ("TRACK", "TYPE 01"), ("EASE", "power4.out"),
            ("TEXT", "THE CUT" if not changed else "THE FILM")]
    for i, (k, v) in enumerate(rows):
        if not sel:
            line(cv, x0 + 20, y0 + 76 + i * 36 + 12, x1 - 20, y0 + 76 + i * 36 + 12, HAIR2, 1,
                 a2 * 0.55)
            continue
        y = y0 + 76 + i * 36
        text(cv, k, MONO(11, 600), (170, 174, 180), x0 + 20, y, "ls", a2 * 0.95, 1.6)
        col = INK if k != "TEXT" else ((198, 74, 36) if changed else INK)
        text(cv, v, MONO(14, 600), col, x1 - 20, y, "rs", a2, 0.3)
        line(cv, x0 + 20, y + 12, x1 - 20, y + 12, HAIR2, 1, a2 * 0.9)

    # EDIT BY PROMPT. the field is there from the moment the editor arrives;
    # the cursor fills it, the return key submits it.
    fy = y0 + 268
    pf = e3(seg(t, 2.52, 2.72))
    if pf <= 0:
        return
    typed = e4(seg(t, 7.02, 7.26))
    rra(cv, (x0 + 16, fy, x1 - 16, fy + 88), 9, (251, 251, 249), pf)
    rr_out(cv, (x0 + 16, fy, x1 - 16, fy + 88), 9, HAIR if typed < 1 else (250, 214, 201), 1, pf)
    text(cv, "EDIT BY PROMPT", MONO(10, 600), EMBER, x0 + 30, fy + 22, "ls", pf, 2.0)
    # the instruction types in, then sits still
    full = "just that word"
    nchars = int(round(len(full) * typed))
    text(cv, full[:nchars], DISP(20, 500), INK, x0 + 30, fy + 60, "ls", pf, -0.4)

    # return key
    kx, ky = x0 + 16 + (x1 - x0 - 32) - 44, fy + 48
    hot = 7.28 <= t <= 7.44
    rra(cv, (kx, ky, kx + 32, ky + 28), 6, EMBER if (hot or changed) else PANEL, pf)
    rr_out(cv, (kx, ky, kx + 32, ky + 28), 6, EMBER if (hot or changed) else HAIR, 1, pf)
    d = ImageDraw.Draw(cv)
    ac = PANEL if (hot or changed) else INK
    ax_, ay_ = kx + 11, ky + 18
    d.line([(ax_, ay_), (ax_ + 10, ay_)], fill=ac + (int(255 * pf),), width=2)
    d.line([(ax_ + 6, ay_ - 5), (ax_ + 11, ay_), (ax_ + 6, ay_ + 5)], fill=ac + (int(255 * pf),), width=2)

    # the agent's answer, directly under the field it came from
    if changed:
        q = e3(seg(t, 7.46, 7.64))
        if q > 0:
            ry = fy + 104
            rra(cv, (x0 + 16, ry, x1 - 16, ry + 62), 9, (255, 246, 242), q)
            rr_out(cv, (x0 + 16, ry, x1 - 16, ry + 62), 9, (252, 216, 203), 1, q)
            pl = e3(seg(t, 7.50, 7.62))
            if pl > 0:
                d = ImageDraw.Draw(cv)
                cx, cy = x0 + 38, ry + 30
                d.line([(cx - 6, cy), (cx - 1, cy + 5)], fill=(206, 76, 38, int(255 * pl)), width=3)
                d.line([(cx - 1, cy + 5), (cx + 8, cy - 7)], fill=(206, 76, 38, int(255 * pl)), width=3)
            text(cv, "CUT -> FILM", MONO(12, 600), (196, 72, 34), x0 + 54, ry + 24, "ls", q, 0.4)
            text(cv, "1 clip · 0.3 s", MONO(10, 500), (178, 132, 114), x0 + 54, ry + 44, "ls", q * 0.9, 0.3)


# ================================================================ cursor
PT = [
    (0.00, 1288, 1216),
    (2.02, 1288, 1216),
    (2.30, 1180, 806),
    (3.70, 640, 812),
    (4.92, 112, 812),
    (5.06, 112, 812),
    (6.28, 420, 706),
    (6.44, 246, 652),          # grab the word's left edge
    (6.52, 246, 652),
    (6.86, 520, 652),          # drag to its right edge
    (7.02, 520, 652),
    (7.28, RET[0] + 2, RET[1] + 2),   # the return key
    (7.46, RET[0] + 2, RET[1] + 2),
    (8.10, 1560, 240),
    (9.16, 1732, 36),          # export
    (9.44, 1732, 36),
]
CLICKS = [5.06, 7.30, 9.18]


def pointer_at(t):
    x, y = PT[0][1], PT[0][2]
    for i in range(len(PT) - 1):
        t0, x0, y0 = PT[i]
        t1, x1, y1 = PT[i + 1]
        if t0 <= t <= t1:
            p = eio3(seg(t, t0, t1))
            return L(x0, x1, p), L(y0, y1, p)
    if t >= PT[-1][0]:
        return PT[-1][1], PT[-1][2]
    return x, y


def draw_cursor_all(cv, t):
    if t < 2.00 or t > 9.46:
        return
    a = seg(t, 2.00, 2.16) * (1 - seg(t, 9.30, 9.46))
    x, y = pointer_at(t)
    press = 0.0
    for c in CLICKS:
        if c - 0.02 <= t <= c + 0.10:
            press = max(press, 1 - seg(t, c + 0.02, c + 0.10))
    if 6.52 <= t <= 6.86:
        press = 1.0
    draw_cursor(cv, x, y, a, press=press)
    for c in (5.06, 7.30, 9.30):
        pr = seg(t, c, c + 0.40)
        if 0 < pr < 1:
            click_ring(cv, x + 8, y + 10, pr)


# ================================================================ claim / end
def text_rise(cv, s, font, color, x, y, p, tracking=0.0, rise=1.0):
    """reveal by motion behind the line below, not by opacity: the glyphs slide
    up into place and are always at full ink."""
    if p <= 0.002 or not s:
        return
    fh = font.size
    layer = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    text(layer, s, font, color, x, y + (1 - p) * fh * rise, "ls", 1.0, tracking)
    band = Image.new("L", cv.size, 0)
    ImageDraw.Draw(band).rectangle([0, 0, W, int(y + fh * 0.26)], fill=255)
    a = np.minimum(np.asarray(layer.getchannel("A"), np.uint16),
                   np.asarray(band, np.uint16)).astype(np.uint8)
    layer.putalpha(Image.fromarray(a))
    cv.alpha_composite(layer)


def draw_claim(cv, t):
    """the claim is set, not animated: three hard sets on the 8th grid, each in
    place before it is read. only the wipe that brought the paper in moves."""
    f = DISP(118)
    if t >= 11.00:
        text(cv, "change a word.", f, INK, 196, 512, "ls", 1.0, -4)
    if t >= 11.25:
        text(cv, "the cut ", f, INK, 196, 662, "ls", 1.0, -4)
        text(cv, "follows.", f, EMBER, 196 + tw("the cut ", f, -4), 662, "ls", 1.0, -4)
    if t >= 11.50:
        line(cv, 196, 736, 196 + 118, 736, EMBER, 4, 1.0)
        text(cv, "one prompt. one word. no re-edit.", MONO(22, 500), (120, 124, 130),
             196, 788, "ls", 1.0, 1.0)


def draw_end(cv, t):
    # a hard cut at 12.75: the claim is gone, the mark is already moving
    if t < 12.75:
        return
    wx, cy = 196, 588
    # the mark is the playhead: a rule that has stopped, with its head at the top
    line(cv, wx, cy - 132, wx, cy + 32, EMBER, 4, 1.0)
    ImageDraw.Draw(cv).polygon([(wx - 9, cy - 132), (wx + 9, cy - 132), (wx, cy - 114)],
                              fill=EMBER + (255,))
    text(cv, "CLIPFORGE", DISP(100), INK, wx + 48, cy, "ls", 1.0, -3)
    if t >= 13.00:
        text(cv, "launch films, cut from html", MONO(20, 500), (122, 126, 132),
             wx + 50, cy + 56, "ls", 1.0, 0.8)
    if t >= 13.25:
        text(cv, "hyperframes-compatible  ·  1920 × 1080  ·  30 fps", MONO(13, 500),
             (168, 172, 178), wx + 50, cy + 92, "ls", 1.0, 1.2)


# ================================================================ frame
def claim_ground(cv, p):
    """the paper ground arrives as a wipe from the left edge, over whatever
    the cut left behind. below it the frame is already the claim's paper."""
    w = int(W * p)
    if w <= 0:
        return cv
    band = Image.new("RGBA", (w, H), PAPER + (255,))
    cv.alpha_composite(band, (0, 0))
    line(cv, w, 0, w, H, EMBER, 3, 1 if p < 0.999 else 0)
    return cv


def frame(t):
    cv = paint_ground()

    # 1. the editor: arrives at 2.0, gone by 9.9 (the flood eats it)
    app_a = eio3(seg(t, 2.04, 2.48)) * (1 - e4(seg(t, 9.44, 9.62)))
    if app_a > 0:
        draw_app(cv, t, app_a)

    # 2. the cut, inside its box (or full frame after the flood)
    vx = viewer_rect(t)
    box = (int(vx[0]), int(vx[1]), int(vx[2]), int(vx[3]))
    if box[2] - box[0] > 4 and box[3] - box[1] > 4:
        inner = cut_frame(inner_time(t), box, edited=t >= 7.30)
        rad = 0 if t >= 9.4 else int(L(22, 8, eio3(seg(t, 2.54, 2.96))))
        if rad > 0:
            m = Image.new("L", inner.size, 0)
            ImageDraw.Draw(m).rounded_rectangle([0, 0, inner.size[0] - 1, inner.size[1] - 1],
                                               rad, fill=255)
            inner.putalpha(Image.fromarray((np.asarray(inner.getchannel("A"), np.uint16)
                                           * np.asarray(m, np.uint16) // 255).astype(np.uint8)))
            soft_shadow(cv, box, 16 if t > 2.4 else 30, 0.10 if t > 2.4 else 0.16,
                        (0, 8) if t > 2.4 else (0, 18), rad)
        cv.alpha_composite(inner, (box[0], box[1]))

        # the drag-selection, following the pointer across the word
        if 6.44 < t < 7.30:
            g = word_box("CUT", vx, 1)
            x_a = g[0] - 8
            x_b = L(g[0] + 14, g[2] + 8, e3(seg(t, 6.46, 6.86)))
            rra(cv, (x_a, g[1] - 6, x_b, g[3] + 10), 3, EMBER, 0.16)
            line(cv, x_a, g[3] + 13, x_b, g[3] + 13, EMBER, 2, 0.9)

    # 3. the flood: the export button becomes the film, 9.46 -> 10.00
    fl = flood(t)
    if fl is not None and t < 9.86:
        rra(cv, fl, 0, EMBER, 1)

    # 4. the claim wipes the film away from the left, 11.02 -> 11.30
    # the paper wipe: a hard band, left to right, from 10.70. the first word of
    # the claim is set at 11.00, so no word is ever printed over the ember card
    # (that would be black on orange, a different voice).
    wp = eio3(seg(t, 10.62, 11.00))
    if wp > 0:
        wpx = int(W * wp)
        band = Image.new("RGBA", (max(1, wpx), H), PAPER + (255,))
        cv.alpha_composite(band, (0, 0))
        if wp < 0.999:
            line(cv, wpx, 0, wpx, H, EMBER, 3, 1)

    # 5. words. the claim owns 11.00-12.75, then a hard cut to the mark.
    if 11.00 <= t < 12.75:
        draw_claim(cv, t)
    if t >= 12.75:
        draw_end(cv, t)

    # 6. pointer, never over the claim or the mark
    if t < 9.46:
        draw_cursor_all(cv, t)
    return cv


def render_frame(t):
    cv = frame(t)
    s = punch(t)
    if s > 1.001:
        cx, cy = 470.0, 566.0
        big = cv.resize((int(W * s), int(H * s)), Image.LANCZOS)
        cv = big.crop((int(cx * (s - 1)), int(cy * (s - 1)),
                       int(cx * (s - 1)) + W, int(cy * (s - 1)) + H))
    a = np.asarray(cv.convert("RGB"), np.float32)
    global GRAIN
    if GRAIN is None:
        rng = np.random.default_rng(7)
        GRAIN = (rng.normal(0.5, 0.20, (H, W, 1)) * 255).clip(0, 255).astype(np.float32)
    g = np.repeat(GRAIN, 3, axis=2)
    out = (a * 0.955 + g * 0.045).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGB")


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", type=int, default=None)
    ap.add_argument("--sheet", type=str, default=None)
    a = ap.parse_args()
    if a.frame is not None:
        p = os.path.join(RENDERS, f"frame-{a.frame:03d}.png")
        render_frame(a.frame / FPS).save(p)
        print(p)
    elif a.sheet:
        times = [float(x) for x in a.sheet.split(",")]
        tw_, th, cols = 620, 349, 3
        rows = (len(times) + cols - 1) // cols
        sheet = Image.new("RGB", (tw_ * cols, th * rows), (255, 255, 255))
        for i, x in enumerate(times):
            im = render_frame(x).resize((tw_, th), Image.LANCZOS)
            sheet.paste(im, ((i % cols) * tw_, (i // cols) * th))
        p = os.path.join(RENDERS, "sheet.png")
        sheet.save(p)
        print(p)
    else:
        for i in range(N):
            render_frame(i / FPS).save(os.path.join(WORK, f"f{i:04d}.png"))
            if i % 60 == 0:
                print(f"  {i}/{N}", flush=True)
        print("frames done")
