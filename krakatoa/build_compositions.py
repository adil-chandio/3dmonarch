#!/usr/bin/env python3
"""
build_compositions.py — writes the HyperFrames version of the film.

`render.py` is the capture backend used in this sandbox (Pillow, because there
is no headless Chrome here). This script builds the *authoring* version of the
same film: seven self-contained composition files plus the root, in the format
`npx hyperframes render` expects.

Both must resolve to the same edit. The numbers below are the single source:
scene windows, the copy, and the hit times. If you change a beat here, change it
in render.py too — `check_sync()` at the bottom fails the build if they drift.
"""

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
COMP = os.path.join(HERE, "compositions")

INK = "#0b0b0c"
PAPER = "#f1ebdf"
ASH = "#161619"
EMBER = "#ff3b1f"
BONE = "#e8dfce"
STEEL = "#928b7f"
STEEL_DIM = "#686259"

SANS = "Inter"
DISPLAY = "Anton"
MONO = "'JetBrains Mono'"

# --- the edit. window = (start, duration); hits land on window starts.
SCENES = [
    dict(id="s-hook", start=0.00, dur=1.20, plate="paper"),
    dict(id="s-cannon", start=1.20, dur=1.85, plate="ash"),
    dict(id="s-title", start=3.05, dur=1.40, plate="paper"),
    dict(id="s-decibels", start=4.45, dur=2.00, plate="ash"),
    dict(id="s-globe", start=6.45, dur=1.75, plate="ash"),
    dict(id="s-claim", start=8.20, dur=0.80, plate="paper"),
    dict(id="s-end", start=9.00, dur=1.00, plate="ash"),
]

# hit times, exactly as audio.py/encode.py place them
HITS = [
    ("boom.wav", 0.00, 0.46, 1.7),
    ("paper.wav", 1.20, 0.45, 0.9),
    ("whoosh.wav", 3.02, 0.22, 0.55),
    ("hit.wav", 3.05, 0.52, 0.9),
    ("swell.wav", 5.72, 0.50, 0.9),
    ("blast.wav", 6.50, 0.78, 2.1),
    ("toll.wav", 9.00, 0.62, 1.6),
]

HEAD = """<template>
  <style>
    /* {cid} — {note} — {start:.2f}–{end:.2f} s
       Scene root: sized by the canvas, styled by id (contract §12). */
    #root {{ position: absolute; inset: 0; width: 1920px; height: 1080px; overflow: hidden; }}
    .stage {{ position: absolute; inset: 0; }}
    .frame {{ position: absolute; inset: 34px; border: 1px solid {steel}; opacity: .35; }}
{extra}
  </style>

  <div id="root" data-composition-id="{cid}" data-width="1920" data-height="1080">
    <div class="stage plate-{plate}"></div>
    <div class="stage grain"></div>
    <div class="frame"></div>
{body}
  </div>

  <script>
    var tl = gsap.timeline({{ paused: true }});
{tweens}
    // register: one paused timeline per composition, seeked by absolute time
    (window.__timelines = window.__timelines || {{}})["{cid}"] = tl;
  </script>
</template>
"""


def scene(cid, note, start, dur, plate, extra, body, tweens):
    return HEAD.format(
        cid=cid, note=note, start=start, end=start + dur, plate=plate,
        steel=STEEL, extra=extra.strip("\n"), body=body.strip("\n"),
        tweens="\n".join("    " + t for t in tweens),
    )


# ---------------------------------------------------------------- 1. hook
HOOK = scene(
    "s-hook", "HOOK · the number, then the distance", 0.0, 1.20, "paper",
    f"""
    .eyebrow {{ position:absolute; left:132px; top:106px; font-family:{MONO}; font-size:24px;
                letter-spacing:5px; color:{STEEL_DIM}; }}
    .rule    {{ position:absolute; left:132px; top:146px; width:470px; height:2px; background:{STEEL_DIM};
                transform-origin:left center; }}
    .num     {{ position:absolute; left:120px; top:214px; font-family:{DISPLAY}; font-size:342px;
                line-height:.9; letter-spacing:-10px; color:{INK}; }}
    .badge   {{ position:absolute; left:1076px; top:236px; font-family:{MONO}; font-weight:700;
                font-size:58px; letter-spacing:3px; color:{EMBER}; }}
    .cap     {{ position:absolute; left:130px; top:590px; font-family:{SANS}; font-size:54px; color:{INK}; }}
    .beam    {{ position:absolute; left:132px; top:812px; height:2px; width:1656px; background:#bcb29e;
                transform-origin:left center; }}
    .fill    {{ position:absolute; left:132px; top:811px; height:3px; background:{EMBER};
                transform-origin:left center; }}
    .origin  {{ position:absolute; right:130px; top:800px; width:24px; height:24px; border-radius:50%;
                background:{EMBER}; }}
    .olbl    {{ position:absolute; right:130px; top:838px; text-align:right; font-family:{MONO};
                font-size:19px; letter-spacing:3px; color:{INK}; }}
    .osub    {{ position:absolute; right:130px; top:866px; text-align:right; font-family:{MONO};
                font-size:15px; letter-spacing:3.4px; color:{STEEL}; }}
    .rlbl    {{ position:absolute; left:132px; top:838px; font-family:{MONO}; font-size:19px;
                letter-spacing:3px; color:{INK}; }}
    .quote   {{ position:absolute; left:130px; top:892px; font-family:{SANS}; font-size:34px; color:#2a2620; }}
    .attr    {{ position:absolute; left:132px; top:946px; font-family:{MONO}; font-size:17px;
                letter-spacing:3.2px; color:{STEEL_DIM}; }}
    """,
    f"""
    <div class="eyebrow">27 AUGUST 1883   ·   10:02 AM</div>
    <div class="rule"></div>
    <div class="num" data-count="4800" data-decimals="0">4,800</div>
    <div class="badge">KM</div>
    <div class="cap">away — and they still heard it.</div>
    <div class="beam"></div>
    <div class="fill"></div>
    <div class="origin"></div>
    <div class="olbl">KRAKATOA</div>
    <div class="osub">ORIGIN</div>
    <div class="rlbl">RODRIGUES</div>
    <div class="quote">“like the distant roar of heavy guns”</div>
    <div class="attr">— J. WALLIS, CHIEF OF POLICE</div>
    """,
    [
        'tl.from(".eyebrow", { autoAlpha: 0, duration: 0.22, ease: "power3.out" }, 0.00);',
        'tl.from(".rule", { scaleX: 0, duration: 0.30, ease: "power3.out" }, 0.00);',
        'tl.from(".num", { autoAlpha: 0, scale: 1.22, filter: "blur(28px)", duration: 0.24, ease: "power4.out" }, 0.00);',
        'tl.fromTo(".num", { "--n": 0 }, { "--n": 4800, duration: 0.52, ease: "expo.out" }, 0.04);',
        'tl.from(".badge", { autoAlpha: 0, scale: 0.7, duration: 0.18, ease: "back.out(2.6)" }, 0.52);',
        'tl.from(".cap", { autoAlpha: 0, y: 14, duration: 0.22, ease: "power3.out" }, 0.30);',
        'tl.from(".beam", { scaleX: 0, duration: 0.42, ease: "power4.out" }, 0.14);',
        'tl.from(".fill", { scaleX: 0, duration: 0.62, ease: "power4.out" }, 0.24);',
        'tl.from(".origin", { scale: 0, duration: 0.22, ease: "power4.out" }, 0.22);',
        'tl.from(".olbl, .osub", { autoAlpha: 0, x: 12, duration: 0.20 }, 0.26);',
        'tl.from(".rlbl", { autoAlpha: 0, x: -12, duration: 0.24 }, 0.46);',
        'tl.from(".quote", { autoAlpha: 0, y: 12, duration: 0.30 }, 0.72);',
        'tl.from(".attr", { autoAlpha: 0, duration: 0.22 }, 0.82);',
        'tl.to("#root", { scale: 1.035, duration: 1.20, ease: "sine.inOut" }, 0.00);',
    ],
)

# ---------------------------------------------------------------- 2. logbook
CANNON = scene(
    "s-cannon", "TENSION · the wrong explanation", 1.20, 1.85, "ash",
    f"""
    .card  {{ position:absolute; left:400px; top:300px; width:1120px; height:396px; background:{BONE};
              box-shadow:0 30px 70px rgba(0,0,0,.55); padding:56px 70px 0 140px; box-sizing:border-box;
              transform-origin:50% 50%; }}
    .lhead {{ font-family:{MONO}; font-size:16px; letter-spacing:3.6px; color:#88806f; }}
    .lrule {{ width:268px; height:2px; background:{EMBER}; margin-top:16px; opacity:.9; }}
    .q     {{ font-family:{MONO}; font-size:28px; line-height:46px; color:{INK}; margin-top:26px; }}
    .att   {{ font-family:{MONO}; font-size:16px; letter-spacing:2.4px; color:#7a7264; margin-top:22px; }}
    .stamp {{ position:absolute; left:1090px; top:568px; padding:26px 34px; border:4px solid {EMBER};
              transform:rotate(-6.5deg); }}
    .stamp span {{ font-family:{MONO}; font-weight:700; font-size:27px; letter-spacing:2.6px; color:{EMBER}; }}
    .swipe {{ position:absolute; left:0; top:-30px; width:100%; height:3px; background:{EMBER}; opacity:0; }}
    """,
    f"""
    <div class="swipe"></div>
    <div class="card">
      <div class="lhead">RODRIGUES · LOG OF THE CHIEF OF POLICE</div>
      <div class="lrule"></div>
      <div class="q" data-type="Several times during the night, reports were heard coming from the eastward, like the distant roar of heavy guns.">“Several times during the night, reports were heard coming from the eastward, like the distant roar of heavy guns.”</div>
      <div class="att">— J. WALLIS · 27 AUG 1883</div>
    </div>
    <div class="stamp"><span>THEY THOUGHT IT WAS CANNON FIRE</span></div>
    """,
    [
        'tl.from(".swipe", { autoAlpha: 0.13, duration: 0.32 }, 0.02);',
        'tl.to(".swipe", { autoAlpha: 0, duration: 0.30 }, 0.34);',
        'tl.from(".card", { y: 620, rotate: -6.4, duration: 0.34, ease: "power3.out" }, 0.04);',
        'tl.fromTo(".q", { "--chars": 0 }, { "--chars": 120, duration: 0.70, ease: "none" }, 0.22);',
        'tl.from(".att", { autoAlpha: 0, duration: 0.22 }, 0.82);',
        'tl.from(".stamp", { autoAlpha: 0, scale: 1.16, rotate: -6.5, duration: 0.22, ease: "back.out(2.4)" }, 1.04);',
        'tl.from("#root", { scale: 1.045, duration: 1.85, ease: "sine.inOut" }, 0.00);',
    ],
)

# ---------------------------------------------------------------- 3. title
TITLE = scene(
    "s-title", "REVEAL · the word", 3.05, 1.40, "paper",
    f"""
    .slab  {{ position:absolute; left:0; top:292px; width:100%; height:424px; background:{EMBER};
              transform-origin:left center; }}
    .word  {{ position:absolute; left:0; right:0; top:318px; text-align:center; font-family:{DISPLAY};
              font-size:366px; line-height:1; letter-spacing:-15px; color:{INK}; }}
    .word span {{ display:inline-block; }}
    .sub   {{ position:absolute; left:0; right:0; top:744px; text-align:center; font-family:{MONO};
              font-size:25px; letter-spacing:5.2px; color:{INK}; }}
    .subr  {{ position:absolute; left:calc(50% - 430px); top:722px; width:860px; height:3px; background:{INK};
              transform-origin:center; }}
    .meta  {{ position:absolute; left:132px; top:132px; font-family:{MONO}; font-size:19px;
              letter-spacing:4.6px; color:{STEEL}; }}
    .meta2 {{ position:absolute; right:132px; top:132px; font-family:{MONO}; font-size:19px;
              letter-spacing:4.6px; color:{STEEL}; }}
    .metar {{ position:absolute; left:132px; top:166px; width:1656px; height:1px; background:{STEEL_DIM}; }}
    """,
    f"""
    <div class="slab"></div>
    <div class="word">{"".join(f"<span>{c}</span>" for c in "KRAKATOA")}</div>
    <div class="subr"></div>
    <div class="sub">SUNDA STRAIT   ·   26–27 AUGUST 1883   ·   10:02 AM</div>
    <div class="meta">CHAPTER 01</div>
    <div class="meta2">THE LOUDEST SOUND</div>
    <div class="metar"></div>
    """,
    [
        'tl.from(".slab", { scaleX: 0.0, duration: 0.28, ease: "power4.out" }, 0.16);',
        'tl.from(".slab", { scaleY: 0.02, duration: 0.10, ease: "power2.out" }, 0.00);',
        'tl.from(".word span", { y: 168, scale: 1.10, autoAlpha: 0, filter: "blur(24px)", '
        'duration: 0.24, stagger: 0.040, ease: "power4.out" }, 0.00);',
        'tl.from(".subr", { scaleX: 0, duration: 0.32, ease: "power3.out" }, 0.40);',
        'tl.from(".sub", { autoAlpha: 0, y: 10, duration: 0.30 }, 0.42);',
        'tl.from(".meta, .meta2", { autoAlpha: 0, duration: 0.28 }, 0.36);',
        'tl.from(".metar", { scaleX: 0, duration: 0.34, ease: "power3.out" }, 0.36);',
        'tl.from("#root", { scale: 1.03, duration: 1.40, ease: "sine.inOut" }, 0.00);',
    ],
)

# ---------------------------------------------------------------- 4. dB
DECIBELS = scene(
    "s-decibels", "PROOF 1 · 172 dB at Batavia, on a scale that ends at 194", 4.45, 2.00, "ash",
    f"""
    .eyebrow {{ position:absolute; left:132px; top:132px; font-family:{MONO}; font-size:21px;
                letter-spacing:4.2px; color:{STEEL}; }}
    .erule   {{ position:absolute; left:132px; top:174px; width:640px; height:2px; background:{STEEL_DIM};
                transform-origin:left center; }}
    .num     {{ position:absolute; left:120px; top:158px; font-family:{DISPLAY}; font-size:430px;
                line-height:.9; letter-spacing:-8px; color:{EMBER}; }}
    .unit    {{ position:absolute; left:900px; top:236px; font-family:{MONO}; font-weight:700;
                font-size:74px; letter-spacing:2px; color:#aaa29a; }}
    .cap     {{ position:absolute; left:134px; top:590px; font-family:{SANS}; font-size:40px; color:#c4bcaD; }}
    .axis    {{ position:absolute; left:132px; top:812px; width:1656px; height:2px; background:#4e4a44;
                transform-origin:left center; }}
    .mfill   {{ position:absolute; left:132px; top:807px; height:4px; background:{EMBER}; opacity:.55;
                transform-origin:left center; }}
    .needle  {{ position:absolute; left:1599px; top:745px; width:4px; height:68px; background:{EMBER};
                transform-origin:bottom center; }}
    .ndot    {{ position:absolute; left:1591px; top:737px; width:16px; height:16px; border-radius:50%;
                background:{EMBER}; }}
    .stop    {{ position:absolute; left:1782px; top:738px; width:1px; height:74px; background:{EMBER}; opacity:.75; }}
    .stopv   {{ position:absolute; left:1794px; top:728px; font-family:{MONO}; font-weight:700;
                font-size:17px; color:{EMBER}; }}
    .ref     {{ position:absolute; top:912px; font-family:{MONO}; font-size:15px; letter-spacing:2.4px;
                color:#968e82; }}
    .kpa     {{ position:absolute; left:1460px; top:700px; font-family:{MONO}; font-size:17px;
                letter-spacing:2.4px; color:#968e82; }}
    """,
    f"""
    <div class="eyebrow">160 KM FROM THE VOLCANO · BATAVIA GASWORKS</div>
    <div class="erule"></div>
    <div class="num" data-count="172" data-decimals="0">172</div>
    <div class="unit">dB</div>
    <div class="cap">the pressure gauge at the gasworks went off its scale</div>
    <div class="axis"></div>
    <div class="mfill"></div>
    <div class="needle"></div>
    <div class="ndot"></div>
    <div class="stop"></div>
    <div class="stopv">194</div>
    <div class="ref" style="left:1010px;">PAIN THRESHOLD 130 dB</div>
    <div class="ref" style="left:1782px; transform:translateX(-100%);">LIMIT OF SOUND IN AIR</div>
    <div class="kpa">8.5 kPa · 2.5 inHg</div>
    """,
    [
        'tl.from(".eyebrow", { autoAlpha: 0, duration: 0.24 }, 0.00);',
        'tl.from(".erule", { scaleX: 0, duration: 0.28, ease: "power3.out" }, 0.00);',
        'tl.fromTo(".num", { "--n": 0 }, { "--n": 172, duration: 0.50, ease: "expo.out" }, 0.04);',
        'tl.from(".unit", { autoAlpha: 0, scale: 0.7, duration: 0.22, ease: "back.out(2.8)" }, 0.42);',
        'tl.from(".cap", { autoAlpha: 0, y: 12, duration: 0.30 }, 0.50);',
        'tl.from(".axis", { scaleX: 0, duration: 0.50, ease: "power4.out" }, 0.12);',
        'tl.from(".mfill", { scaleX: 0, duration: 0.56, ease: "power4.out" }, 0.18);',
        'tl.from(".needle", { scaleY: 0, duration: 0.38, ease: "power4.out" }, 0.40);',
        'tl.from(".ndot", { scale: 0, duration: 0.20, ease: "power4.out" }, 0.44);',
        'tl.from(".stop, .stopv", { autoAlpha: 0, duration: 0.24 }, 0.46);',
        'tl.from(".ref", { autoAlpha: 0, duration: 0.24 }, 0.34);',
        'tl.from(".kpa", { autoAlpha: 0, duration: 0.24 }, 0.66);',
        'tl.from("#root", { scale: 1.025, duration: 2.00, ease: "sine.inOut" }, 0.00);',
    ],
)

# ---------------------------------------------------------------- 5. world
GLOBE = scene(
    "s-globe", "PROOF 2 · 3.5 circuits, on a true azimuthal map", 6.45, 1.75, "ash",
    f"""
    .map   {{ position:absolute; left:980px; top:194px; width:804px; height:804px; border-radius:50%;
              border:2px solid #7e7870; overflow:hidden; }}
    .land  {{ position:absolute; inset:0; background:url(../assets/map/aqed_land.png) center/100% 100% no-repeat;
              opacity:.16; }}
    .coast {{ position:absolute; inset:0; background:url(../assets/map/aqed_coast.png) center/100% 100% no-repeat;
              opacity:.70; }}
    .grat  {{ position:absolute; inset:0; background:url(../assets/map/aqed_graticule.png) center/100% 100% no-repeat;
              opacity:.22; }}
    .ring  {{ position:absolute; left:50%; top:50%; border-radius:50%; border:3px solid {EMBER};
              transform:translate(-50%,-50%); }}
    .src   {{ position:absolute; width:9px; height:9px; margin:-4.5px 0 0 -4.5px; border-radius:50%;
              background:{EMBER}; left:50%; top:50%; }}
    .rod   {{ position:absolute; width:7px; height:7px; margin:-3.5px 0 0 -3.5px; border-radius:50%;
              background:{BONE}; }}
    .h     {{ position:absolute; left:132px; top:262px; width:190px; height:5px; background:{EMBER};
              transform-origin:left center; }}
    .eb    {{ position:absolute; left:132px; top:290px; font-family:{MONO}; font-size:21px;
              letter-spacing:4.2px; color:{STEEL}; }}
    .l1,.l2 {{ position:absolute; left:128px; font-family:{DISPLAY}; font-size:104px; line-height:1;
              letter-spacing:-2.4px; color:{BONE}; }}
    .l1 {{ top:320px; }} .l2 {{ top:424px; }}
    .cnt   {{ position:absolute; left:126px; top:600px; font-family:{DISPLAY}; font-size:150px;
              letter-spacing:-4px; color:{BONE}; }}
    .cnt b {{ color:{EMBER}; font-weight:400; }}
    .s1    {{ position:absolute; left:130px; top:790px; font-family:{MONO}; font-size:18px;
              letter-spacing:3.4px; color:{STEEL}; }}
    .s2    {{ position:absolute; left:130px; top:822px; font-family:{MONO}; font-size:18px;
              letter-spacing:3.4px; color:{STEEL_DIM}; }}
    """,
    f"""
    <div class="map">
      <div class="land"></div>
      <div class="grat"></div>
      <div class="coast"></div>
      <div class="ring" style="width:1600px;height:1600px;"></div>
      <div class="ring" style="width:1100px;height:1100px;"></div>
      <div class="ring" style="width:620px;height:620px;"></div>
      <div class="rod" style="left:27%; top:42%;"></div>
      <div class="src"></div>
    </div>
    <div class="h"></div>
    <div class="eb">THE PRESSURE WAVE</div>
    <div class="l1">CIRCLED</div>
    <div class="l2">THE EARTH</div>
    <div class="cnt" data-count="3.5" data-decimals="1">3.5<b>×</b></div>
    <div class="s1">RECORDED ON 50+ BAROGRAPHS</div>
    <div class="s2">OVER FIVE DAYS</div>
    """,
    [
        'tl.from(".map", { autoAlpha: 0, scale: 0.92, duration: 0.34, ease: "power3.out" }, 0.00);',
        'tl.from(".ring", { scale: 0.04, autoAlpha: 0, duration: 0.9, stagger: 0.15, ease: "sine.out" }, 0.10);',
        'tl.from(".src", { scale: 0, duration: 0.14, ease: "power4.out" }, 0.00);',
        'tl.from(".rod", { autoAlpha: 0, duration: 0.24 }, 0.26);',
        'tl.from(".h", { scaleX: 0, duration: 0.24, ease: "power3.out" }, 0.00);',
        'tl.from(".eb", { autoAlpha: 0, duration: 0.20 }, 0.00);',
        'tl.from(".l1", { autoAlpha: 0, y: 22, duration: 0.26, ease: "power3.out" }, 0.02);',
        'tl.from(".l2", { autoAlpha: 0, y: 22, duration: 0.26, ease: "power3.out" }, 0.07);',
        'tl.fromTo(".cnt", { "--n": 0 }, { "--n": 3.5, duration: 0.34, ease: "expo.out" }, 0.50);',
        'tl.from(".s1, .s2", { autoAlpha: 0, duration: 0.22 }, 0.58);',
        'tl.from("#root", { scale: 1.03, duration: 1.75, ease: "sine.inOut" }, 0.00);',
    ],
)

# ---------------------------------------------------------------- 6. claim
CLAIM = scene(
    "s-claim", "CLAIM · the sentence, on the paper plate", 8.20, 0.80, "paper",
    f"""
    .l1 {{ position:absolute; left:0; right:0; top:350px; text-align:center; font-family:{DISPLAY};
           font-size:142px; letter-spacing:-6px; color:{INK}; }}
    .slab {{ position:absolute; left:0; top:508px; width:100%; height:162px; background:{EMBER}; }}
    .l2 {{ position:absolute; left:0; right:0; top:538px; text-align:center; font-family:{DISPLAY};
           font-size:142px; letter-spacing:-6px; color:{PAPER}; }}
    .r  {{ position:absolute; left:calc(50% - 330px); top:786px; width:660px; height:3px; background:{INK};
           transform-origin:center; opacity:.85; }}
    .k  {{ position:absolute; left:0; right:0; top:820px; text-align:center; font-family:{MONO};
           font-size:19px; letter-spacing:5px; color:{STEEL}; }}
    """,
    f"""
    <div class="l1">THE LOUDEST SOUND</div>
    <div class="slab"></div>
    <div class="l2">IN RECORDED HISTORY</div>
    <div class="r"></div>
    <div class="k">THE LARGEST ERUPTION IN MODERN HISTORY</div>
    """,
    [
        'tl.from(".l1", { autoAlpha: 0, scale: 1.12, filter: "blur(20px)", duration: 0.18, ease: "power4.out" }, 0.00);',
        'tl.from(".slab", { scaleY: 0, duration: 0.18, ease: "power4.out" }, 0.06);',
        'tl.from(".l2", { autoAlpha: 0, duration: 0.10 }, 0.10);',
        'tl.from(".r", { scaleX: 0, duration: 0.18, ease: "power3.out" }, 0.16);',
        'tl.from(".k", { autoAlpha: 0, duration: 0.20 }, 0.22);',
        'tl.from("#root", { scale: 1.05, duration: 0.80, ease: "sine.inOut" }, 0.00);',
    ],
)

# ---------------------------------------------------------------- 7. end
END = scene(
    "s-end", "END · the toll", 9.00, 1.00, "ash",
    f"""
    .wash {{ position:absolute; left:0; bottom:0; width:100%; height:320px;
             background:radial-gradient(ellipse at 50% 130%, rgba(124,24,9,.55), transparent 70%); }}
    .num  {{ position:absolute; left:120px; top:180px; font-family:{DISPLAY}; font-size:290px;
             line-height:.9; letter-spacing:-8px; color:{EMBER}; }}
    .lbl  {{ position:absolute; left:132px; top:452px; font-family:{MONO}; font-size:28px;
             letter-spacing:7px; color:{BONE}; }}
    .r    {{ position:absolute; left:132px; top:554px; width:1080px; height:2px; background:#605a52;
             transform-origin:left center; }}
    .w1   {{ position:absolute; left:130px; top:600px; font-family:{DISPLAY}; font-size:120px;
             letter-spacing:-5px; color:{BONE}; }}
    .w2   {{ position:absolute; left:0; top:600px; font-family:{DISPLAY}; font-size:120px;
             letter-spacing:-5px; color:{EMBER}; }}
    .src  {{ position:absolute; bottom:92px; font-family:{MONO}; font-size:18px; letter-spacing:3.2px;
             color:#766f65; }}
    """,
    f"""
    <div class="wash"></div>
    <div class="num" data-count="36417" data-decimals="0">36,417</div>
    <div class="lbl">PEOPLE KILLED</div>
    <div class="r"></div>
    <div class="w1">KRAKATOA</div>
    <div class="w2">1883</div>
    <div class="src" style="left:132px;">SOURCE · ROYAL SOCIETY, REPORT ON KRAKATOA, 1888</div>
    <div class="src" style="right:132px;">MADE WITH HYPERFRAMES</div>
    """,
    [
        'tl.from(".wash", { autoAlpha: 0, duration: 0.40 }, 0.00);',
        'tl.fromTo(".num", { "--n": 0 }, { "--n": 36417, duration: 0.28, ease: "expo.out" }, 0.02);',
        'tl.from(".lbl", { autoAlpha: 0, duration: 0.24 }, 0.12);',
        'tl.from(".r", { scaleX: 0, duration: 0.28, ease: "power3.out" }, 0.18);',
        'tl.from(".w1", { autoAlpha: 0, y: 18, duration: 0.30 }, 0.24);',
        'tl.from(".w2", { autoAlpha: 0, y: 18, duration: 0.30 }, 0.28);',
        'tl.from(".src", { autoAlpha: 0, duration: 0.30 }, 0.34);',
    ],
)


# ---------------------------------------------------------------- root
def root():
    hosts = "\n".join(
        f"""      <div
        id="{s['id']}"
        data-composition-id="{s['id']}"
        data-composition-src="compositions/{s['id']}.html"
        data-start="{s['start']:.2f}"
        data-duration="{s['dur']:.2f}"
        data-track-index="1"
        data-track-kind="graphics"
        data-width="1920"
        data-height="1080"
      ></div>"""
        for s in SCENES
    )
    sfx = "\n".join(
        f'      <audio id="sfx-{n.split(".")[0]}" data-start="{t:.2f}" data-duration="{d:.2f}" '
        f'data-track-index="{4 + i}" data-volume="{v:.2f}" src="assets/audio/{n}"></audio>'
        for i, (n, t, v, d) in enumerate(HITS)
    )
    return f"""<!doctype html>
<html
  lang="en"
  data-composition-variables='[
    {{"id":"place","type":"string","label":"Place","default":"KRAKATOA"}},
    {{"id":"year","type":"string","label":"Year","default":"1883"}},
    {{"id":"distance","type":"number","label":"Audible distance (km)","default":4800,"min":0,"max":20000,"step":100}},
    {{"id":"decibels","type":"number","label":"Measured loudness at 160 km (dB)","default":172,"min":0,"max":194,"step":1}},
    {{"id":"circuits","type":"number","label":"Times the wave circled the globe","default":3.5,"min":0,"max":10,"step":0.5}},
    {{"id":"deaths","type":"number","label":"Death toll","default":36417,"min":0,"max":200000,"step":1}},
    {{"id":"accent","type":"color","label":"Accent","default":"#FF3B1F"}}
  ]'
>
  <head>
    <meta charset="utf-8" />
    <title>Krakatoa — The Loudest Sound</title>
    <link rel="stylesheet" href="assets/css/type.css" />
    <link rel="stylesheet" href="assets/css/stage.css" />
    <script src="assets/js/gsap.min.js"></script>
  </head>
  <body>
    <!--
      HyperFrames contract:
        §1  every timed element -> class="clip" + data-start + data-duration
        §2  film length = the root's data-duration
        §3  one paused timeline per composition, registered on window.__timelines
        §4  deterministic: no Date.now, no unseeded random, no network, no repeat:-1
        §5  presence comes from the timeline, never from an animated display flag
        §12 scene files hold <template>; the root holds only hosts, media and audio
    -->
    <div
      id="root"
      data-composition-id="krakatoa"
      data-start="0"
      data-duration="10"
      data-width="1920"
      data-height="1080"
      data-fps="30"
    >
{hosts}

      <!-- the bed, already ducked under the blast -->
      <audio id="music" data-start="0" data-duration="10" data-track-index="3"
             data-volume="0.56" data-fade-in="0.02" data-fade-out="0.5" src="assets/audio/music.wav"></audio>

      <!-- every hit lands on a picture change, on its own lane -->
{sfx}
    </div>

    <script>
      // The root timeline is paused and never played: the renderer seeks it.
      // Scene timelines are owned by their hosts — never add() them here.
      window.__timelines = window.__timelines || {{}};
      window.__timelines["krakatoa"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""


# ---------------------------------------------------------------- sync guard
def check_sync():
    """fail the build if render.py and this file disagree about the edit"""
    src = open(os.path.join(HERE, "render.py")).read()
    block = src[src.index("SCENES = ["):src.index("]", src.index("SCENES = [")) + 1]
    starts = [float(m) for m in re.findall(r"\(\s*(\d+\.\d+),", block)]
    durs = [float(m) for m in re.findall(r",\s*(\d+\.\d+),\s*s_", block)]
    for s, st, du in zip(SCENES, starts, durs):
        if abs(s["start"] - st) > 1e-6 or abs(s["dur"] - du) > 1e-6:
            raise SystemExit(f"sync: {s['id']} is {s['start']:.2f}+{s['dur']:.2f} "
                             f"here but {st:.2f}+{du:.2f} in render.py")
    print(f"sync ok  {len(SCENES)} scenes  total {sum(s['dur'] for s in SCENES):.2f} s")


if __name__ == "__main__":
    os.makedirs(COMP, exist_ok=True)
    for name, html in (
        ("s-hook", HOOK), ("s-cannon", CANNON), ("s-title", TITLE),
        ("s-decibels", DECIBELS), ("s-globe", GLOBE), ("s-claim", CLAIM), ("s-end", END),
    ):
        with open(os.path.join(COMP, f"{name}.html"), "w") as fh:
            fh.write(html)
    with open(os.path.join(HERE, "index.html"), "w") as fh:
        fh.write(root())
    check_sync()
    print("wrote compositions/*.html + index.html")
