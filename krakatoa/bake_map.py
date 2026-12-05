#!/usr/bin/env python3
"""
bake_map.py — the world, as scene 5 needs to draw it.

Projection: **azimuthal equidistant, centred on Krakatoa.** Radius from the
centre of the disc is great-circle distance from the volcano, so any circle
drawn on it is a true wavefront and any two points can be compared by eye.
It is the construction the Royal Society used for the pressure-wave plates in
their 1888 report, which is why it reads as a period instrument.

Outputs (all 1240x1240, 2x the on-screen disc, so the composite is supersampled):

  assets/map/aqed_land.png       soft landmass fill
  assets/map/aqed_coast.png      coastline strokes
  assets/map/aqed_graticule.png  meridians + parallels every 30 deg

Source: Natural Earth 1:110m land (public domain), checked in at
assets/map/ne_110m_land.geojson, so the bake needs no network.
"""

import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
GEO = os.path.join(HERE, "assets", "map", "ne_110m_land.geojson")
OUT = os.path.join(HERE, "assets", "map")

LAT0, LON0 = -6.102, 105.423   # Krakatoa, 1883
KM_PER_DEG = 111.195           # mean great-circle km per degree

S = 1240                       # disc diameter, px
EQ_W, EQ_H = 2880, 1440        # equirectangular source raster


# ---------------------------------------------------------------- projection
def forward(lat, lon):
    """degree (lat, lon) -> disc coords normalised so 180 deg == 1.0."""
    p1, l1 = math.radians(LAT0), math.radians(LON0)
    p, l = math.radians(lat), math.radians(lon)
    c = math.acos(max(-1.0, min(1.0,
        math.sin(p1) * math.sin(p) + math.cos(p1) * math.cos(p) * math.cos(l - l1))))
    if c < 1e-12:
        return 0.0, 0.0
    th = math.atan2(
        math.sin(l - l1) * math.cos(p),
        math.cos(p1) * math.sin(p) - math.sin(p1) * math.cos(p) * math.cos(l - l1),
    )
    r = c / math.pi
    return r * math.sin(th), -r * math.cos(th)


def km(lat, lon):
    p1, l1 = math.radians(LAT0), math.radians(LON0)
    p, l = math.radians(lat), math.radians(lon)
    return math.acos(max(-1.0, min(1.0,
        math.sin(p1) * math.sin(p) + math.cos(p1) * math.cos(p) * math.cos(l - l1)))) * 6371.0


# ---------------------------------------------------------------- land raster
def build_equirect():
    with open(GEO) as fh:
        gj = json.load(fh)

    im = Image.new("L", (EQ_W, EQ_H), 0)
    d = ImageDraw.Draw(im)

    def xy(lon, lat):
        return ((lon + 180.0) / 360.0 * EQ_W, (90.0 - lat) / 180.0 * EQ_H)

    def rings(geom):
        if geom["type"] == "Polygon":
            yield from geom["coordinates"]
        elif geom["type"] == "MultiPolygon":
            for poly in geom["coordinates"]:
                yield from poly

    for feat in gj["features"]:
        for ring in rings(feat["geometry"]):
            pts = [xy(lon, lat) for lon, lat in ring]
            if len(pts) > 2:
                d.polygon(pts, fill=255)

    return im.filter(ImageFilter.GaussianBlur(1.0))


def aqed(equi):
    """inverse-project every pixel of the disc, then sample the equirect."""
    n = S
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    c = (n - 1) / 2.0
    dx, dy = xx - c, yy - c
    rdeg = np.sqrt(dx * dx + dy * dy) / (n / 2.0) * 180.0
    # Taper to zero before the limb with a smooth ramp. A hard clip would leave
    # a step in the raster, and the coastline pass (which differences the
    # raster) would draw a false coastline along the cut.
    inside = np.clip((176.0 - rdeg) / 9.0, 0.0, 1.0) ** 1.5

    d = np.deg2rad(np.clip(rdeg, 0, 180))
    th = np.arctan2(dx, -dy)
    la1, lo1 = math.radians(LAT0), math.radians(LON0)

    la2 = np.arcsin(np.clip(np.sin(la1) * np.cos(d) + np.cos(la1) * np.sin(d) * np.cos(th), -1, 1))
    lo2 = lo1 + np.arctan2(
        np.sin(th) * np.sin(d) * np.cos(la1),
        np.cos(d) - np.sin(la1) * np.sin(la2),
    )
    lo2 = (np.degrees(lo2) + 540.0) % 360.0 - 180.0
    la2 = np.degrees(la2)

    u = np.clip((lo2 + 180.0) / 360.0 * (EQ_W - 1), 0, EQ_W - 1)
    v = np.clip((90.0 - la2) / 180.0 * (EQ_H - 1), 0, EQ_H - 1)

    src = np.asarray(equi, np.float32)
    u0, v0 = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    u1, v1 = np.minimum(u0 + 1, EQ_W - 1), np.minimum(v0 + 1, EQ_H - 1)
    fu, fv = u - u0, v - v0

    a, b = src[v0, u0], src[v0, u1]
    cc, e = src[v1, u0], src[v1, u1]
    out = (a * (1 - fu) + b * fu) * (1 - fv) + (cc * (1 - fu) + e * fu) * fv

    # limb: soften the rim and taper the last few degrees so the disc has an edge
    # instead of a clipped coastline
    return (out * inside).astype(np.uint8)


def coastline(land):
    a = np.asarray(land, np.float32) / 255.0
    gy, gx = np.gradient(a)
    g = np.clip(np.sqrt(gx * gx + gy * gy) * 11.0, 0, 1)
    im = Image.fromarray((g * 255).astype(np.uint8), "L")
    return im.filter(ImageFilter.GaussianBlur(0.55))


def graticule():
    """meridians + parallels, forward-projected, drawn analytically."""
    big = 4
    n = S * big
    im = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(im)
    c = (n - 1) / 2.0

    def pt(lat, lon):
        x, y = forward(lat, lon)
        return (c + x * c, c + y * c)

    def chain(pts, closed=False):
        # split on points pushed off the disc (they would draw chords across it)
        run = []
        for i, p in enumerate(pts):
            off = math.hypot(p[0] - c, p[1] - c) > c * 0.999
            if off:
                if len(run) > 1:
                    d.line(run, fill=110, width=big)
                run = []
            else:
                run.append(p)
        if len(run) > 1:
            d.line(run, fill=110, width=big)

    for lon in range(-180, 180, 30):
        chain([pt(lat, lon) for lat in np.arange(-89.0, 89.01, 1.0)])
    for lat in range(-60, 61, 30):
        chain([pt(lat, lon) for lon in np.arange(-180.0, 180.01, 1.0)])

    return im.resize((S, S), Image.LANCZOS)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    equi = build_equirect()
    land_im = Image.fromarray(aqed(equi), "L")
    coast_im = coastline(land_im)
    grat_im = graticule()

    land_im.save(os.path.join(OUT, "aqed_land.png"), optimize=True)
    coast_im.save(os.path.join(OUT, "aqed_coast.png"), optimize=True)
    grat_im.save(os.path.join(OUT, "aqed_graticule.png"), optimize=True)

    # proof sheet, so the bake can be eyeballed without rendering the film
    proof = Image.new("RGB", (S, S), (16, 16, 19))
    proof.paste(Image.new("RGB", (S, S), (52, 50, 46)), (0, 0), land_im)
    proof.paste(Image.new("RGB", (S, S), (70, 66, 60)), (0, 0), grat_im)
    proof.paste(Image.new("RGB", (S, S), (232, 223, 206)), (0, 0), coast_im)
    proof.save("/tmp/map-proof.png")

    print(f"land     {100.0 * (np.asarray(land_im) > 8).mean():.1f}% of disc")
    for f in ("aqed_land.png", "aqed_coast.png", "aqed_graticule.png"):
        print("wrote", os.path.join(OUT, f), os.path.getsize(os.path.join(OUT, f)), "B")
    print(f"perth   {km(-31.95, 115.86):7.0f} km")
    print(f"rodrig  {km(-19.72, 63.42):7.0f} km")
    print(f"batavia {km(-6.21, 106.85):7.0f} km")
