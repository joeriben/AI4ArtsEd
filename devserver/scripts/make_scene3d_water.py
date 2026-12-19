#!/usr/bin/env python3
"""The water among the grounds of the flow's 3D window (services/scene3d.py): the
pictures of a surface with small waves, computed here and not taken from
anywhere. They lie in devserver/config/scene3d_grounds/ground_water/ and
download_scene3d_library.sh puts them beside the grounds it fetches.

    venv/bin/python devserver/scripts/make_scene3d_water.py

The waves run in whole numbers across the picture, so that it closes at its
edges. Every run gives the same.
"""
from pathlib import Path

import numpy as np
from PIL import Image

PIXELS, WAVES = 512, 90
#: How steep the water is on the average.
SLOPE = 0.085
PLACE = Path(__file__).resolve().parents[1] / "config" / "scene3d_grounds" / "ground_water"

rng = np.random.default_rng(7)
across, up = np.meshgrid((np.arange(PIXELS) + 0.5) / PIXELS, 1 - (np.arange(PIXELS) + 0.5) / PIXELS)
slopes = np.zeros((2, PIXELS, PIXELS))
for _ in range(WAVES):
    # Most of them run along with the wind, the short ones are the flat ones.
    count = 3 * 16 ** rng.random()
    way = rng.normal(0.5, 0.75)
    k = np.round(count * np.array([np.cos(way), np.sin(way)]))
    if not k.any():
        continue
    steep = np.hypot(*k) ** -0.45
    wave = np.cos(2 * np.pi * (k[0] * across + k[1] * up + rng.random()))
    slopes += steep * wave * (k / np.hypot(*k))[:, None, None]
slopes *= SLOPE / np.sqrt((slopes ** 2).sum(0).mean())
normal = np.stack([-slopes[0], -slopes[1], np.ones_like(across)], -1)
normal /= np.linalg.norm(normal, axis=-1, keepdims=True)

PLACE.mkdir(parents=True, exist_ok=True)
Image.fromarray(np.round(normal * 127.5 + 127.5).astype(np.uint8)).save(PLACE / "normal.jpg", quality=92, subsampling=0)
Image.new("RGB", (16, 16), "#17343a").save(PLACE / "color.jpg", quality=95)
Image.new("RGB", (16, 16), "#101010").save(PLACE / "rough.jpg", quality=95)
