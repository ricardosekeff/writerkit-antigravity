#!/usr/bin/env python3
"""Extract pixel-faithful spritesheets (turnaround + walking + 3-frame working + custom desk)
directly from the user's 2688x1512 reference sheets for both 'office' and 'heroes' themes."""

from collections import deque
from pathlib import Path
from PIL import Image, ImageOps

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_BASE = Path(__file__).resolve().parents[1] / "public" / "sprites"

# Exact mapping of the 10 characters (rows 0..4 on left block = 01..05, right block = 06..10)
CHAR_GRID = [
    # (block 0=left 1=right, row 0..4, agent_id)
    (0, 0, "boss"),        # 01. Diretor Executivo / Armadura de Ferro
    (0, 1, "planning"),    # 02. Diretora Editorial / Espiã da Noite
    (0, 2, "drafting"),    # 03. Diretor de Aquisições / Guerreiro do Trovão
    (0, 3, "integration"), # 04. Diretora de Arte / Maga Escarlate
    (0, 4, "publication"), # 05. Diretora de Marketing / Capitã Estrela
    (1, 0, "validation"),  # 06. Diretor Financeiro / Capitão Escudeiro
    (1, 1, "review"),      # 07. Diretora de Direitos / Defensora Esmeralda
    (1, 2, "setup"),       # 08. Diretor de Produção / Arqueiro da Mira
    (1, 3, "code"),        # 09. Diretora Digital / Agente Tecnológica
    (1, 4, "revision"),    # 10. Editor Literário / Doutor Místico
]

# X ranges for the 3 frames in left block (0) and right block (1) in 2688x1512 sheets
TURN_X = {
    0: [(435, 705), (710, 975), (990, 1280)],
    1: [(1730, 2015), (2025, 2295), (2310, 2595)],
}
WORK_X = {
    0: [(430, 710), (715, 995), (1000, 1290)],
    1: [(1730, 2015), (2020, 2305), (2310, 2600)],
}
# Y ranges for the 5 character rows (excluding dashed divider lines)
ROW_Y = [
    (325, 540),
    (560, 775),
    (790, 1005),
    (1025, 1240),
    (1255, 1480),
]


def is_bg_pixel(r: int, g: int, b: int) -> bool:
    mx, mn = max(r, g, b), min(r, g, b)
    # Warm cream background ~(250,243,224), light grid lines ~(215,208,188), and dashed lines ~(178,168,150)
    return mx > 168 and (mx - mn) < 44 and r >= b - 3 and g >= b - 3


def is_beige_shadow(r: int, g: int, b: int) -> bool:
    return (
        160 <= r <= 235
        and 150 <= g <= 225
        and 130 <= b <= 208
        and (max(r, g, b) - min(r, g, b)) < 44
    )


def remove_cream_bg(crop: Image.Image, strip_floor_shadow: bool = True) -> Image.Image:
    rgba = crop.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()

    # Clear stray dashed divider pixels at extreme top/bottom 4px
    for y in list(range(0, 4)) + list(range(max(0, h - 5), h)):
        for x in range(w):
            r, g, b, _ = px[x, y]
            if is_bg_pixel(r, g, b) or is_beige_shadow(r, g, b):
                px[x, y] = (0, 0, 0, 0)

    visited = [[False] * w for _ in range(h)]
    q = deque()

    def try_seed(x: int, y: int) -> None:
        if 0 <= x < w and 0 <= y < h and not visited[y][x]:
            r, g, b, a = px[x, y]
            if a == 0 or is_bg_pixel(r, g, b):
                visited[y][x] = True
                q.append((x, y))

    for x in range(w):
        for y in (0, 1, 2, h - 1, h - 2, h - 3):
            try_seed(x, y)
    for y in range(h):
        for x in (0, 1, 2, w - 1, w - 2, w - 3):
            try_seed(x, y)

    while q:
        cx, cy = q.popleft()
        px[cx, cy] = (0, 0, 0, 0)
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx]:
                r, g, b, a = px[nx, ny]
                if a == 0 or is_bg_pixel(r, g, b):
                    visited[ny][nx] = True
                    q.append((nx, ny))

    # Remove trapped cream background pockets and optional beige shadow oval under feet
    for y in range(0, h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            if strip_floor_shadow and y > int(h * 0.84) and is_beige_shadow(r, g, b):
                px[x, y] = (0, 0, 0, 0)
            elif 228 <= r <= 255 and 220 <= g <= 250 and 198 <= b <= 232 and (r - b) >= 8:
                px[x, y] = (0, 0, 0, 0)

    # Clean 1px cream/grid anti-alias halo next to transparency (2 passes)
    for _ in range(2):
        to_clear = []
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                if r > 172 and g > 162 and b > 142 and (max(r, g, b) - min(r, g, b)) < 46:
                    if any(px[nx, ny][3] == 0 for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
                        to_clear.append((x, y))
        for x, y in to_clear:
            px[x, y] = (0, 0, 0, 0)

    # Remove tiny isolated stray specks (<= 35px, e.g. stray grid/dashed-line dots)
    seen = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if seen[y][x] or px[x, y][3] == 0:
                continue
            comp = []
            cq = deque([(x, y)])
            seen[y][x] = True
            while cq:
                cx, cy = cq.popleft()
                comp.append((cx, cy))
                for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and px[nx, ny][3] > 0:
                        seen[ny][nx] = True
                        cq.append((nx, ny))
            if len(comp) <= 35:
                for cx, cy in comp:
                    px[cx, cy] = (0, 0, 0, 0)

    return rgba


def fit_to_cell(
    im: Image.Image,
    cell_w: int,
    cell_h: int,
    pad: int = 2,
    fixed_scale: float | None = None,
) -> Image.Image:
    bbox = im.getbbox()
    if not bbox:
        return Image.new("RGBA", (cell_w, cell_h), (0, 0, 0, 0))
    trimmed = im.crop(bbox)
    tw, th = trimmed.size
    max_scale = min((cell_w - pad * 2) / tw, (cell_h - pad * 2) / th)
    scale = min(fixed_scale, max_scale) if fixed_scale is not None else max_scale
    nw = max(1, int(round(tw * scale)))
    nh = max(1, int(round(th * scale)))
    resized = trimmed.resize((nw, nh), Image.Resampling.LANCZOS)

    # Center horizontally using the upper-body/head centroid (top 45%) so asymmetric props
    # (briefcase, hammer, shield) never cause the character to jump sideways between frames!
    rpx = resized.load()
    sum_x = 0
    cnt = 0
    for y in range(0, max(1, int(nh * 0.45))):
        for x in range(nw):
            if rpx[x, y][3] > 32:
                sum_x += x
                cnt += 1
    head_cx = (sum_x / cnt) if cnt > 0 else (nw / 2.0)

    canvas = Image.new("RGBA", (cell_w, cell_h), (0, 0, 0, 0))
    ox = int(round(cell_w / 2.0 - head_cx))
    ox = max(0, min(cell_w - nw, ox))
    oy = cell_h - nh - pad
    canvas.paste(resized, (ox, oy), resized)
    return canvas


def extract_desk_only(work_frame: Image.Image, cell_w: int = 96, cell_h: int = 72) -> Image.Image:
    """Keep the lower desk + props section of QUADRO 1 so the exact custom desk remains when the agent stands up."""
    bbox = work_frame.getbbox()
    if not bbox:
        return Image.new("RGBA", (cell_w, cell_h), (0, 0, 0, 0))
    x0, y0, x1, y1 = bbox
    h = y1 - y0
    # Cut cleanly right along the desk surface (~64% down)
    desk_cut_y = y0 + int(h * 0.64)
    desk_crop = work_frame.crop((x0, desk_cut_y, x1, y1))

    tw, th = x1 - x0, y1 - y0
    pad = 2
    scale = min((cell_w - pad * 2) / tw, (cell_h - pad * 2) / th)
    nw = max(1, int(round(tw * scale)))
    nh = max(1, int(round(th * scale)))
    ox = (cell_w - nw) // 2
    oy = cell_h - nh - pad

    desk_h_scaled = max(1, int(round((y1 - desk_cut_y) * scale)))
    desk_resized = desk_crop.resize((nw, desk_h_scaled), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (cell_w, cell_h), (0, 0, 0, 0))
    canvas.paste(desk_resized, (ox, oy + (nh - desk_h_scaled)), desk_resized)
    return canvas


def process_theme(theme: str, turn_file: str, walk_file: str, work_file: str):
    turn_im = Image.open(REPO_ROOT / turn_file)
    work_im = Image.open(REPO_ROOT / work_file)
    walk_path = REPO_ROOT / walk_file
    walk_im = Image.open(walk_path)

    # Detect if walk_file is actually a duplicate of work_file (e.g. same pixels at top header)
    has_distinct_walk = walk_im.tobytes()[:50000] != work_im.tobytes()[:50000]
    print(f"[{theme}] distinct walking sheet: {has_distinct_walk}")

    out_dir = OUT_BASE / theme
    out_dir.mkdir(parents=True, exist_ok=True)

    preview_turn = Image.new("RGBA", (64 * 4, 64 * 10), (32, 46, 68, 255))
    preview_work = Image.new("RGBA", (96 * 4, 72 * 10), (32, 46, 68, 255))

    for idx, (block, row, agent_id) in enumerate(CHAR_GRID):
        y0, y1 = ROW_Y[row]
        tx = TURN_X[block]
        wx = WORK_X[block]

        # Extract raw FRENTE, PERFIL (facing right), COSTAS from turnaround & walking
        raw_t = [remove_cream_bg(turn_im.crop((tx[k][0], y0, tx[k][1], y1))) for k in range(3)]
        raw_w = (
            [remove_cream_bg(walk_im.crop((tx[k][0], y0, tx[k][1], y1))) for k in range(3)]
            if has_distinct_walk
            else []
        )
        # Compute a uniform scale across all frames of this character so height never jumps!
        all_boxes = [im.getbbox() for im in (raw_t + raw_w) if im.getbbox()]
        max_dim = max(max(b[2] - b[0], b[3] - b[1]) for b in all_boxes) if all_boxes else 160
        uniform_scale = 60.0 / max_dim

        t_front, t_side, t_back = [
            fit_to_cell(im, 64, 64, fixed_scale=uniform_scale) for im in raw_t
        ]
        if has_distinct_walk:
            w_front, w_side, w_back = [
                fit_to_cell(im, 64, 64, fixed_scale=uniform_scale) for im in raw_w
            ]
        else:
            w_front = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            w_front.paste(t_front, (0, -2), t_front)
            w_side = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            w_side.paste(t_side, (1, -2), t_side)
            w_back = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            w_back.paste(t_back, (0, -2), t_back)

        # Build 4x4 (256x256, 64x64/frame) spritesheet:
        # Row 0: walk-down  (t_front, w_front, t_front, mirrored w_front)
        # Row 1: walk-up    (t_back,  w_back,  t_back,  mirrored w_back)
        # Row 2: walk-right (t_side,  w_side,  t_side,  w_side)
        # Row 3: walk-left  (mirrored Row 2)
        sheet = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        down_frames = [t_front, w_front, t_front, ImageOps.mirror(w_front)]
        up_frames = [t_back, w_back, t_back, ImageOps.mirror(w_back)]
        right_frames = [t_side, w_side, t_side, w_side]
        left_frames = [ImageOps.mirror(f) for f in right_frames]

        for col_i, fr in enumerate(down_frames):
            sheet.paste(fr, (col_i * 64, 0), fr)
        for col_i, fr in enumerate(up_frames):
            sheet.paste(fr, (col_i * 64, 64), fr)
        for col_i, fr in enumerate(right_frames):
            sheet.paste(fr, (col_i * 64, 128), fr)
        for col_i, fr in enumerate(left_frames):
            sheet.paste(fr, (col_i * 64, 192), fr)

        sheet.save(out_dir / f"{agent_id}_sheet.png")
        t_front.save(out_dir / f"{agent_id}_portrait.png")

        # Preview row: front, side, back, walk-side
        for ci, fr in enumerate((t_front, t_side, t_back, w_side)):
            preview_turn.paste(fr, (ci * 64, idx * 64), fr)

        # Extract 3-frame working sheet (QUADRO 1, QUADRO 2, QUADRO 3 -> 288x72, 96x72/frame)
        q_raws = [
            remove_cream_bg(work_im.crop((wx[k][0], y0, wx[k][1], y1)), strip_floor_shadow=False)
            for k in range(3)
        ]
        q_cells = [fit_to_cell(qr, 96, 72) for qr in q_raws]
        work_sheet = Image.new("RGBA", (96 * 3, 72), (0, 0, 0, 0))
        for k, qc in enumerate(q_cells):
            work_sheet.paste(qc, (k * 96, 0), qc)
        work_sheet.save(out_dir / f"{agent_id}_work.png")

        # Extract exact custom empty desk from QUADRO 1
        desk_only = extract_desk_only(q_raws[0], 96, 72)
        desk_only.save(out_dir / f"{agent_id}_desk.png")

        for k, qc in enumerate(q_cells):
            preview_work.paste(qc, (k * 96, idx * 72), qc)
        preview_work.paste(desk_only, (3 * 96, idx * 72), desk_only)

    preview_turn.save(f"/tmp/extracted_{theme}_turn.png")
    preview_work.save(f"/tmp/extracted_{theme}_work.png")
    print(f"[{theme}] Saved 10x (_sheet.png, _work.png, _desk.png, _portrait.png) to {out_dir}")


if __name__ == "__main__":
    process_theme(
        "office",
        "personagens_escritorio_turnaround.jpeg",
        "personagens_escritorio_walking.jpeg",
        "personagens_escritorio_working.jpeg",
    )
    process_theme(
        "heroes",
        "personagens_herois_turnaround.jpeg",
        "personagens_herois_walking.jpeg",
        "personagens_herois_working.jpeg",
    )
