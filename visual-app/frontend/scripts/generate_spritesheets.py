#!/usr/bin/env python3
"""Generate 24-frame 4-direction 16-bit pixel-art spritesheets (128x192, 32x32/frame)
for all 10 WriterKit characters in both themes: 'office' and 'heroes'."""

from pathlib import Path
from PIL import Image, ImageDraw

OUTLINE = (24, 18, 16, 255)
EYE = (22, 18, 18, 255)
WHITE = (248, 245, 236, 255)


def rgba(hex_color: str, alpha: int = 255):
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def rect(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, color):
    if w <= 0 or h <= 0:
        return
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=color)


OFFICE_CHARS = {
    "boss": {
        "gender": "M", "hair_style": "short_part", "skin": "#f4c7a0", "skin_s": "#d69e74",
        "hair": "#cfd4da", "hair_s": "#9aa1ab", "shirt": "#253147", "shirt_s": "#171f2e",
        "inner": "#f5f5f5", "accent": "#c9963b", "pants": "#1d222e", "shoes": "#1b1716",
        "mustache": "#cfd4da", "prop": "briefcase",
    },
    "setup": {
        "gender": "M", "hair_style": "messy", "skin": "#f2c49b", "skin_s": "#d49a6f",
        "hair": "#5c3d28", "hair_s": "#3d2618", "shirt": "#356fa8", "shirt_s": "#224d78",
        "inner": "#f2f4f8", "accent": "#d9e2ec", "pants": "#2b3a4f", "shoes": "#4a3222",
        "badge": True, "prop": "blueprint",
    },
    "planning": {
        "gender": "F", "hair_style": "bun", "skin": "#e8b38b", "skin_s": "#c78c62",
        "hair": "#594235", "hair_s": "#3b2a21", "shirt": "#9c7a52", "shirt_s": "#755838",
        "inner": "#f7f0dc", "accent": "#d4a24c", "pants": "#2f313a", "shoes": "#261c17",
        "glasses": "#3b2c26", "skirt": True,
    },
    "drafting": {
        "gender": "M", "hair_style": "short_part", "skin": "#f7cfb0", "skin_s": "#dba582",
        "hair": "#5c3c24", "hair_s": "#3d2616", "shirt": "#946b3e", "shirt_s": "#6b4b28",
        "inner": "#e6d2b5", "accent": "#5c3a21", "pants": "#4a3626", "shoes": "#3b2314",
        "beard": "#5c3c24", "prop": "quill",
    },
    "code": {
        "gender": "F", "hair_style": "bun", "skin": "#f0c09a", "skin_s": "#cf976d",
        "hair": "#5c3d2e", "hair_s": "#3d261c", "shirt": "#323846", "shirt_s": "#1f232d",
        "inner": "#f5f5f5", "accent": "#4fd1c5", "pants": "#252934", "shoes": "#1b1817",
        "glasses": "#22242b", "skirt": True, "badge": True, "prop": "tablet",
    },
    "integration": {
        "gender": "F", "hair_style": "bob_bangs", "skin": "#f7cbb0", "skin_s": "#d9a180",
        "hair": "#b84a27", "hair_s": "#822e14", "shirt": "#d95b5b", "shirt_s": "#2e86ab",
        "inner": "#ffd43b", "accent": "#51cf66", "pants": "#3b5998", "shoes": "#6b4423",
        "glasses": "#384b6b", "patchwork": True,
    },
    "review": {
        "gender": "F", "hair_style": "wavy", "skin": "#f5c7a3", "skin_s": "#d49d74",
        "hair": "#6e4228", "hair_s": "#4a2a18", "shirt": "#238a55", "shirt_s": "#155e38",
        "inner": "#f8f9fa", "accent": "#c9a66b", "pants": "#282b36", "shoes": "#1e1b18",
    },
    "validation": {
        "gender": "M", "hair_style": "short_part", "skin": "#f4c8a4", "skin_s": "#d69e74",
        "hair": "#363840", "hair_s": "#222429", "shirt": "#505561", "shirt_s": "#353942",
        "inner": "#f2f4f8", "accent": "#22252c", "pants": "#363a42", "shoes": "#1c1918",
        "glasses": "#1e2026", "prop": "clipboard",
    },
    "revision": {
        "gender": "M", "hair_style": "messy", "skin": "#f2c399", "skin_s": "#d1986e",
        "hair": "#5c3c24", "hair_s": "#3b2415", "shirt": "#8a6845", "shirt_s": "#63482d",
        "inner": "#d9c3a3", "accent": "#2b7a4b", "pants": "#4a3f35", "shoes": "#362519",
        "glasses": "#2b2019", "scarf": "#2b7a4b",
    },
    "publication": {
        "gender": "F", "hair_style": "wavy", "skin": "#f5ccb0", "skin_s": "#d49f7d",
        "hair": "#593320", "hair_s": "#3b1f12", "shirt": "#a8243b", "shirt_s": "#751526",
        "inner": "#ffffff", "accent": "#f4c542", "pants": "#8c1d30", "shoes": "#5e111f",
    },
}

HERO_CHARS = {
    "boss": {
        "gender": "M", "hair_style": "short_part", "skin": "#f4c7a0", "skin_s": "#d69e74",
        "hair": "#cfd4da", "hair_s": "#9aa1ab", "shirt": "#c92a2a", "shirt_s": "#8c1616",
        "inner": "#f4c542", "accent": "#7df9ff", "pants": "#b52020", "shoes": "#d4a238",
        "mustache": "#cfd4da", "glasses": "#495057", "arc_reactor": True, "gold_trim": True,
    },
    "setup": {
        "gender": "M", "hair_style": "messy", "skin": "#f2c49b", "skin_s": "#d49a6f",
        "hair": "#5c3d28", "hair_s": "#3d2618", "shirt": "#2b2436", "shirt_s": "#1a1521",
        "inner": "#7c3aed", "accent": "#a855f7", "pants": "#221e2b", "shoes": "#3b2c4a",
        "quiver": True, "prop": "bow",
    },
    "planning": {
        "gender": "F", "hair_style": "bun", "skin": "#e8b38b", "skin_s": "#c78c62",
        "hair": "#594235", "hair_s": "#3b2a21", "shirt": "#242730", "shirt_s": "#15171d",
        "inner": "#3d4252", "accent": "#d92b2b", "pants": "#1d2028", "shoes": "#14161c",
        "glasses": "#3b2c26", "batons": True,
    },
    "drafting": {
        "gender": "M", "hair_style": "short_part", "skin": "#f7cfb0", "skin_s": "#dba582",
        "hair": "#5c3c24", "hair_s": "#3d2616", "shirt": "#495057", "shirt_s": "#2f343a",
        "inner": "#adb5bd", "accent": "#74c0fc", "pants": "#343a40", "shoes": "#5c3a21",
        "beard": "#5c3c24", "cape": "#c92a2a", "prop": "hammer",
    },
    "code": {
        "gender": "F", "hair_style": "bun", "skin": "#f0c09a", "skin_s": "#cf976d",
        "hair": "#5c3d2e", "hair_s": "#3d261c", "shirt": "#242938", "shirt_s": "#151924",
        "inner": "#f4c542", "accent": "#ffe066", "pants": "#1e2230", "shoes": "#d4a238",
        "glasses": "#22242b", "wings": "#a5f3fc",
    },
    "integration": {
        "gender": "F", "hair_style": "bob_bangs", "skin": "#f7cbb0", "skin_s": "#d9a180",
        "hair": "#b84a27", "hair_s": "#822e14", "shirt": "#9e1c34", "shirt_s": "#6e1022",
        "inner": "#5e1120", "accent": "#ff4d6d", "pants": "#4a1220", "shoes": "#2e0b14",
        "glasses": "#384b6b", "aura": "#ff5c8a",
    },
    "review": {
        "gender": "F", "hair_style": "wavy", "skin": "#f5c7a3", "skin_s": "#d49d74",
        "hair": "#6e4228", "hair_s": "#4a2a18", "shirt": "#2f9e44", "shirt_s": "#1f6e2f",
        "inner": "#7c3aed", "accent": "#69db7c", "pants": "#6741d9", "shoes": "#2b8a3e",
        "aura": "#51cf66",
    },
    "validation": {
        "gender": "M", "hair_style": "short_part", "skin": "#f4c8a4", "skin_s": "#d69e74",
        "hair": "#363840", "hair_s": "#222429", "shirt": "#1d4e89", "shirt_s": "#123259",
        "inner": "#ffffff", "accent": "#d92b2b", "pants": "#1b3f6e", "shoes": "#a82020",
        "glasses": "#1e2026", "star_chest": "#ffffff", "prop": "shield",
    },
    "revision": {
        "gender": "M", "hair_style": "messy", "skin": "#f2c399", "skin_s": "#d1986e",
        "hair": "#5c3c24", "hair_s": "#3b2415", "shirt": "#1d4e89", "shirt_s": "#13335c",
        "inner": "#2b6cb0", "accent": "#f4c542", "pants": "#1a365d", "shoes": "#3b2314",
        "glasses": "#2b2019", "cape": "#b82025", "mystic_amulet": True,
    },
    "publication": {
        "gender": "F", "hair_style": "wavy", "skin": "#f5ccb0", "skin_s": "#d49f7d",
        "hair": "#593320", "hair_s": "#3b1f12", "shirt": "#1d3d82", "shirt_s": "#122757",
        "inner": "#c92a2a", "accent": "#f4c542", "pants": "#18336e", "shoes": "#c92a2a",
        "star_chest": "#ffd43b", "aura": "#ffd43b",
    },
}


def draw_frame(draw: ImageDraw.ImageDraw, ox: int, oy: int, c: dict, direction: str, frame: int, mode: str):
    is_walk = mode == "walk"
    step = -1 if (is_walk and frame == 1) else (1 if (is_walk and frame == 3) else 0)
    bob = -1 if (is_walk and frame in (1, 3)) else (-1 if (mode == "working" and frame == 1) else 0)
    head_tilt = 1 if (mode == "waiting" and frame == 1) else 0

    skin = rgba(c["skin"])
    skin_s = rgba(c["skin_s"])
    hair = rgba(c["hair"])
    hair_s = rgba(c["hair_s"])
    shirt = rgba(c["shirt"])
    shirt_s = rgba(c["shirt_s"])
    inner = rgba(c["inner"])
    accent = rgba(c["accent"])
    pants = rgba(c["pants"])
    shoes = rgba(c["shoes"])

    # Shadow
    rect(draw, ox + 9, oy + 27, 14, 3, (12, 14, 22, 95))

    # Back-layer cape or wings (behind body when facing down/left/right)
    if c.get("wings") and direction != "up":
        wcol = rgba(c["wings"], 210)
        flap = -1 if (is_walk and frame in (1, 3)) or (mode == "working" and frame == 1) else 0
        if direction == "down":
            rect(draw, ox + 2, oy + 12 + flap, 7, 5, wcol)
            rect(draw, ox + 23, oy + 12 + flap, 7, 5, wcol)
            rect(draw, ox + 4, oy + 17 + flap, 5, 3, wcol)
            rect(draw, ox + 23, oy + 17 + flap, 5, 3, wcol)
        elif direction == "left":
            rect(draw, ox + 21, oy + 11 + flap, 8, 6, wcol)
        elif direction == "right":
            rect(draw, ox + 3, oy + 11 + flap, 8, 6, wcol)

    if c.get("cape") and direction != "up":
        ccol = rgba(c["cape"])
        sway = step
        if direction == "down":
            rect(draw, ox + 7 + sway, oy + 15 + bob, 18, 10, OUTLINE)
            rect(draw, ox + 8 + sway, oy + 16 + bob, 16, 8, ccol)
        elif direction == "left":
            rect(draw, ox + 17, oy + 15 + bob, 8 + abs(step), 10, OUTLINE)
            rect(draw, ox + 18, oy + 16 + bob, 6 + abs(step), 8, ccol)
        elif direction == "right":
            rect(draw, ox + 7 - abs(step), oy + 15 + bob, 8 + abs(step), 10, OUTLINE)
            rect(draw, ox + 8 - abs(step), oy + 16 + bob, 6 + abs(step), 8, ccol)

    # Legs / feet with real stride animation
    if mode == "working":
        rect(draw, ox + 10, oy + 22 + bob, 12, 4, OUTLINE)
        rect(draw, ox + 11, oy + 23 + bob, 10, 2, pants)
    elif direction in ("left", "right"):
        # Side stride: legs spread apart on frames 1 & 3
        stride = 2 if (is_walk and frame in (1, 3)) else 0
        back_x = ox + 14 - stride if direction == "right" else ox + 14 + stride
        front_x = ox + 14 + stride if direction == "right" else ox + 14 - stride
        # Back leg
        rect(draw, back_x - 2, oy + 22, 5, 6, OUTLINE)
        rect(draw, back_x - 1, oy + 22, 3, 4, pants)
        rect(draw, back_x - 1, oy + 26, 3, 2, shoes)
        # Front leg
        rect(draw, front_x - 2, oy + 22 - (1 if stride else 0), 5, 6, OUTLINE)
        rect(draw, front_x - 1, oy + 22 - (1 if stride else 0), 3, 4, pants)
        rect(draw, front_x - 1, oy + 26 - (1 if stride else 0), 3, 2, shoes)
    else:
        ly = oy + 22 + (-1 if step < 0 else 0)
        ry = oy + 22 + (-1 if step > 0 else 0)
        rect(draw, ox + 10, ly, 5, 6, OUTLINE)
        rect(draw, ox + 17, ry, 5, 6, OUTLINE)
        rect(draw, ox + 11, ly, 3, 4, pants)
        rect(draw, ox + 18, ry, 3, 4, pants)
        rect(draw, ox + 11, ly + 4, 3, 2, shoes)
        rect(draw, ox + 18, ry + 4, 3, 2, shoes)
        if c.get("skirt"):
            rect(draw, ox + 9, oy + 20 + bob, 14, 4, OUTLINE)
            rect(draw, ox + 10, oy + 21 + bob, 12, 2, pants)

    # Torso
    body_y = oy + 14 + bob
    if direction in ("left", "right"):
        rect(draw, ox + 10, body_y, 12, 9, OUTLINE)
        rect(draw, ox + 11, body_y + 1, 10, 7, shirt)
        rect(draw, ox + 11, body_y + 6, 10, 2, shirt_s)
        if c.get("patchwork"):
            rect(draw, ox + 12, body_y + 2, 4, 3, inner)
            rect(draw, ox + 16, body_y + 3, 4, 3, accent)
    else:
        rect(draw, ox + 9, body_y, 14, 9, OUTLINE)
        rect(draw, ox + 10, body_y + 1, 12, 7, shirt)
        rect(draw, ox + 10, body_y + 6, 12, 2, shirt_s)
        if direction == "down":
            if c.get("patchwork"):
                rect(draw, ox + 10, body_y + 1, 4, 3, inner)
                rect(draw, ox + 18, body_y + 1, 4, 3, shirt_s)
                rect(draw, ox + 14, body_y + 4, 4, 3, accent)
            elif c.get("arc_reactor"):
                rect(draw, ox + 11, body_y + 1, 10, 2, inner)
                rect(draw, ox + 14, body_y + 3, 4, 3, accent)
                rect(draw, ox + 15, body_y + 4, 2, 1, WHITE)
            elif c.get("star_chest"):
                rect(draw, ox + 14, body_y + 2, 4, 4, rgba(c["star_chest"]))
                rect(draw, ox + 11, body_y + 6, 10, 2, accent)
            else:
                # Inner shirt / tie / lapel
                rect(draw, ox + 14, body_y + 1, 4, 6, inner)
                rect(draw, ox + 15, body_y + 2, 2, 5, accent)
            if c.get("badge"):
                rect(draw, ox + 15, body_y + 4, 3, 3, WHITE)
            if c.get("scarf"):
                rect(draw, ox + 10, body_y + 1, 12, 3, rgba(c["scarf"]))
                rect(draw, ox + 17, body_y + 3, 3, 4, rgba(c["scarf"]))
            if c.get("mystic_amulet"):
                rect(draw, ox + 14, body_y + 2, 4, 3, accent)

    # Arms + Props with real animation
    if mode == "waving":
        # Left arm resting, right arm raised high waving left/right
        rect(draw, ox + 6, body_y + 1, 4, 6, OUTLINE)
        rect(draw, ox + 7, body_y + 2, 2, 3, shirt)
        rect(draw, ox + 7, body_y + 5, 2, 2, skin)
        wx = ox + 22 if frame == 0 else ox + 23
        wy = body_y - 5 if frame == 0 else body_y - 7
        rect(draw, wx, wy, 4, 9, OUTLINE)
        rect(draw, wx + 1, wy + 3, 2, 5, shirt)
        rect(draw, wx + 1, wy + 1, 2, 2, skin)
    elif mode == "working":
        # Alternating typing/writing arms + small spark
        hs = -1 if frame == 0 else 2
        rect(draw, ox + 6, body_y + 3 + hs, 4, 4, OUTLINE)
        rect(draw, ox + 7, body_y + 4 + hs, 2, 2, skin)
        rect(draw, ox + 22, body_y + 5 - hs, 4, 4, OUTLINE)
        rect(draw, ox + 23, body_y + 6 - hs, 2, 2, skin)
        spark_col = rgba(c.get("aura", "#ffe066"))
        if frame == 0:
            rect(draw, ox + 26, oy + 4, 2, 2, spark_col)
        else:
            rect(draw, ox + 4, oy + 5, 2, 2, spark_col)
    elif direction in ("left", "right"):
        # Side arm swinging opposite to front leg
        swing = 2 if (is_walk and frame == 1) else (-2 if (is_walk and frame == 3) else 0)
        ax = ox + 14 + swing
        rect(draw, ax - 1, body_y + 2, 4, 7, OUTLINE)
        rect(draw, ax, body_y + 3, 2, 4, shirt_s)
        rect(draw, ax, body_y + 7, 2, 2, skin)
        # Side prop (shield / hammer / briefcase)
        if c.get("prop") == "shield":
            sx = ox + 17 if direction == "right" else ox + 9
            rect(draw, sx, body_y + 1, 6, 8, rgba("#c92a2a"))
            rect(draw, sx + 1, body_y + 2, 4, 6, WHITE)
            rect(draw, sx + 2, body_y + 3, 2, 4, rgba("#1d4e89"))
        elif c.get("prop") == "hammer":
            hx = ox + 19 if direction == "right" else ox + 7
            rect(draw, hx, body_y + 2, 5, 4, rgba("#adb5bd"))
    else:
        al = step
        ar = -step
        rect(draw, ox + 6, body_y + 1 + al, 4, 7, OUTLINE)
        rect(draw, ox + 7, body_y + 2 + al, 2, 3, shirt_s)
        rect(draw, ox + 7, body_y + 5 + al, 2, 2, skin)

        rect(draw, ox + 22, body_y + 1 + ar, 4, 7, OUTLINE)
        rect(draw, ox + 23, body_y + 2 + ar, 2, 3, shirt_s)
        rect(draw, ox + 23, body_y + 5 + ar, 2, 2, skin)

        # Glowing magic aura on hands for Scarlet/Captain/She-Hulk
        if c.get("aura"):
            acol = rgba(c["aura"], 220)
            rect(draw, ox + 5, body_y + 5 + al, 3, 3, acol)
            rect(draw, ox + 24, body_y + 5 + ar, 3, 3, acol)
        elif c.get("prop") == "briefcase" and direction == "down":
            rect(draw, ox + 23, body_y + 7 + ar, 5, 4, rgba("#7a4b2a"))
        elif c.get("prop") == "shield" and direction == "down":
            rect(draw, ox + 22, body_y + 2 + ar, 7, 7, rgba("#c92a2a"))
            rect(draw, ox + 23, body_y + 3 + ar, 5, 5, WHITE)
            rect(draw, ox + 24, body_y + 4 + ar, 3, 3, rgba("#1d4e89"))
        elif c.get("prop") == "hammer" and direction == "down":
            rect(draw, ox + 23, body_y - 1 + ar, 6, 4, rgba("#adb5bd"))
            rect(draw, ox + 25, body_y + 3 + ar, 2, 4, rgba("#6b4423"))
        elif c.get("prop") == "bow" and direction == "down":
            rect(draw, ox + 24, body_y - 1 + ar, 2, 10, rgba("#7c3aed"))
        elif c.get("batons") and direction == "down":
            rect(draw, ox + 5, body_y + 6 + al, 2, 4, rgba("#495057"))
            rect(draw, ox + 25, body_y + 6 + ar, 2, 4, rgba("#495057"))

    # Back-facing cape, wings, or quiver ON TOP of torso when direction == 'up'
    if direction == "up":
        if c.get("cape"):
            sway = step
            rect(draw, ox + 7 + sway, body_y + 1, 18, 12, OUTLINE)
            rect(draw, ox + 8 + sway, body_y + 2, 16, 10, rgba(c["cape"]))
        if c.get("wings"):
            wcol = rgba(c["wings"], 220)
            flap = -1 if (is_walk and frame in (1, 3)) else 0
            rect(draw, ox + 2, body_y - 2 + flap, 11, 7, wcol)
            rect(draw, ox + 19, body_y - 2 + flap, 11, 7, wcol)
        if c.get("quiver"):
            rect(draw, ox + 12, body_y + 1, 5, 8, rgba("#3b2c4a"))
            rect(draw, ox + 12, body_y - 1, 5, 2, rgba("#a855f7"))

    # Head (16-bit chibi SNES style, slight bob/tilt)
    head_y = oy + 3 + bob
    hx = ox + 9 + head_tilt
    rect(draw, hx, head_y, 14, 11, OUTLINE)
    rect(draw, hx + 1, head_y + 1, 12, 9, skin)
    rect(draw, hx + 1, head_y + 8, 12, 2, skin_s)

    # Hair & face per direction
    hstyle = c.get("hair_style", "short_part")
    rect(draw, hx, head_y - 1, 14, 5, OUTLINE)
    rect(draw, hx + 1, head_y, 12, 4, hair)
    rect(draw, hx + 2, head_y, 5, 1, hair_s)

    if hstyle == "bun":
        rect(draw, hx + 4, head_y - 4, 6, 4, OUTLINE)
        rect(draw, hx + 5, head_y - 3, 4, 3, hair)

    if direction == "up":
        # Full back of head covered by hair
        back_h = 12 if c["gender"] == "F" and hstyle in ("wavy", "bob_bangs") else 9
        rect(draw, hx, head_y + 1, 14, back_h, OUTLINE)
        rect(draw, hx + 1, head_y + 1, 12, back_h - 1, hair)
        rect(draw, hx + 2, head_y + 3, 10, 2, hair_s)
    elif direction == "left":
        hair_w = 8 if c["gender"] == "F" else 7
        hair_h = 11 if c["gender"] == "F" and hstyle in ("wavy", "bob_bangs") else 6
        rect(draw, hx + 13 - hair_w, head_y + 1, hair_w, hair_h, hair)
        rect(draw, hx + 2, head_y + 5, 2, 2, EYE)
        if c.get("glasses"):
            rect(draw, hx + 1, head_y + 4, 4, 4, rgba(c["glasses"], 140))
            rect(draw, hx + 2, head_y + 5, 2, 2, EYE)
        if c.get("beard"):
            rect(draw, hx + 1, head_y + 7, 6, 4, rgba(c["beard"]))
        elif c.get("mustache"):
            rect(draw, hx + 1, head_y + 7, 4, 2, rgba(c["mustache"]))
    elif direction == "right":
        hair_w = 8 if c["gender"] == "F" else 7
        hair_h = 11 if c["gender"] == "F" and hstyle in ("wavy", "bob_bangs") else 6
        rect(draw, hx + 1, head_y + 1, hair_w, hair_h, hair)
        rect(draw, hx + 10, head_y + 5, 2, 2, EYE)
        if c.get("glasses"):
            rect(draw, hx + 9, head_y + 4, 4, 4, rgba(c["glasses"], 140))
            rect(draw, hx + 10, head_y + 5, 2, 2, EYE)
        if c.get("beard"):
            rect(draw, hx + 7, head_y + 7, 6, 4, rgba(c["beard"]))
        elif c.get("mustache"):
            rect(draw, hx + 9, head_y + 7, 4, 2, rgba(c["mustache"]))
    else:
        # Front (down)
        if hstyle in ("wavy", "bob_bangs"):
            rect(draw, hx - 1, head_y + 2, 3, 10, hair)
            rect(draw, hx + 12, head_y + 2, 3, 10, hair)
            if hstyle == "bob_bangs":
                rect(draw, hx + 1, head_y + 3, 12, 2, hair)
        else:
            rect(draw, hx + 1, head_y + 3, 2, 2, hair)
            rect(draw, hx + 11, head_y + 3, 2, 2, hair)

        # Eyes
        rect(draw, hx + 3, head_y + 5, 2, 2, EYE)
        rect(draw, hx + 9, head_y + 5, 2, 2, EYE)
        if c.get("glasses"):
            gcol = rgba(c["glasses"])
            rect(draw, hx + 2, head_y + 4, 4, 1, gcol)
            rect(draw, hx + 8, head_y + 4, 4, 1, gcol)
            rect(draw, hx + 2, head_y + 7, 4, 1, gcol)
            rect(draw, hx + 8, head_y + 7, 4, 1, gcol)
            rect(draw, hx + 6, head_y + 5, 2, 1, gcol)
        if c.get("beard"):
            rect(draw, hx + 2, head_y + 8, 10, 3, rgba(c["beard"]))
            rect(draw, hx + 4, head_y + 7, 6, 2, rgba(c["beard"]))
        elif c.get("mustache"):
            rect(draw, hx + 4, head_y + 7, 6, 2, rgba(c["mustache"]))


def generate_sheet(char_def: dict) -> Image.Image:
    im = Image.new("RGBA", (128, 192), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    # Row 0: walk-down
    for f in range(4):
        draw_frame(draw, f * 32, 0, char_def, "down", f, "walk")
    # Row 1: walk-up
    for f in range(4):
        draw_frame(draw, f * 32, 32, char_def, "up", f, "walk")
    # Row 2: walk-left
    for f in range(4):
        draw_frame(draw, f * 32, 64, char_def, "left", f, "walk")
    # Row 3: walk-right
    for f in range(4):
        draw_frame(draw, f * 32, 96, char_def, "right", f, "walk")
    # Row 4: working (0,1) + waiting (2,3)
    draw_frame(draw, 0, 128, char_def, "down", 0, "working")
    draw_frame(draw, 32, 128, char_def, "down", 1, "working")
    draw_frame(draw, 64, 128, char_def, "down", 0, "waiting")
    draw_frame(draw, 96, 128, char_def, "down", 1, "waiting")
    # Row 5: waving (0,1) + idle-down (2,3)
    draw_frame(draw, 0, 160, char_def, "down", 0, "waving")
    draw_frame(draw, 32, 160, char_def, "down", 1, "waving")
    draw_frame(draw, 64, 160, char_def, "down", 0, "idle")
    draw_frame(draw, 96, 160, char_def, "down", 1, "idle")
    return im


def main():
    base = Path(__file__).resolve().parents[1] / "public" / "sprites"
    for theme, chars in (("office", OFFICE_CHARS), ("heroes", HERO_CHARS)):
        tdir = base / theme
        tdir.mkdir(parents=True, exist_ok=True)
        for agent_id, cdef in chars.items():
            # Keep existing high-res portrait PNG as <id>_portrait.png if not yet saved
            orig = tdir / f"{agent_id}.png"
            portrait = tdir / f"{agent_id}_portrait.png"
            if orig.exists() and not portrait.exists():
                orig.rename(portrait)
            sheet = generate_sheet(cdef)
            sheet.save(tdir / f"{agent_id}_sheet.png")
        print(f"Generated 10 24-frame animated spritesheets for {theme} -> {tdir}")


if __name__ == "__main__":
    main()
