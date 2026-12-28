#!/usr/bin/env python3
"""Bake extra wrestling-move frames from the existing side-view sprite.

The side-view idle frame (row 3, facing right) is cut into body parts — head,
torso (with trunks), near arm, back leg, front leg — which are then re-posed
around their joints and composited into new 96x96 frames. Rotation is done at
4x resolution with nearest-neighbour sampling and then sampled back down, so the
output stays crisp pixel art in the original palette.

Usage:  python3 tools/build_move_frames.py
Writes: player_moves_spritesheet.png, opponent_moves_spritesheet.png

Every frame faces right; the game mirrors them for facing left. The ground
contact point of each 96x96 cell is (48, 88).
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CELL = 96
UP = 4  # supersampling factor for rotations

# Joint positions in the 64x64 source frame
NECK = (32, 32)
SHOULDER = (25, 37)
HIP = (32, 52)
HIP_B = (28, 53)
HIP_F = (36, 53)

# Skin shades darkened one step, used for the far arm so it reads as "behind"
SKIN_DARKER = {
    (250, 236, 231): (249, 213, 186),
    (249, 213, 186): (228, 164, 124),
    (228, 164, 124): (204, 134, 101),
    (204, 134, 101): (153, 66, 60),
}


def side_frame(sheet_path):
    sheet = Image.open(sheet_path).convert('RGBA')
    f = sheet.crop((0, 192, 64, 256))
    # drop the baked-in drop shadow (semi-transparent pixels)
    px = f.load()
    for y in range(64):
        for x in range(64):
            if px[x, y][3] < 255:
                px[x, y] = (0, 0, 0, 0)
    return f


def cut(frame, test):
    out = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    s, d = frame.load(), out.load()
    for y in range(64):
        for x in range(64):
            if s[x, y][3] and test(x, y):
                d[x, y] = s[x, y]
    return out


def parts(frame):
    is_arm = lambda x, y: x <= 27 and 35 <= y <= 49
    p = {
        'head': cut(frame, lambda x, y: y <= 32),
        'arm': cut(frame, is_arm),
        'torso': cut(frame, lambda x, y: 33 <= y <= 53 and not is_arm(x, y)),
        'legB': cut(frame, lambda x, y: y >= 54 and x <= 31),
        'legF': cut(frame, lambda x, y: y >= 54 and x >= 32),
    }
    far = p['arm'].copy()
    px = far.load()
    for y in range(64):
        for x in range(64):
            c = px[x, y]
            if c[3] and c[:3] in SKIN_DARKER:
                px[x, y] = SKIN_DARKER[c[:3]] + (255,)
    p['armFar'] = far
    return p


def rot_point(pt, pivot, deg):
    """Rotate pt about pivot by deg degrees clockwise (screen coords, y down)."""
    import math
    a = math.radians(deg)
    dx, dy = pt[0] - pivot[0], pt[1] - pivot[1]
    return (pivot[0] + dx * math.cos(a) - dy * math.sin(a),
            pivot[1] + dx * math.sin(a) + dy * math.cos(a))


def stamp(canvas, part, pivot, deg, dest):
    """Paste `part` rotated `deg` clockwise about `pivot` so the pivot lands on `dest`."""
    pw, ph = part.size
    big = part.resize((pw * UP, ph * UP), Image.NEAREST)
    pad = Image.new('RGBA', (64 * UP * 3, 64 * UP * 3), (0, 0, 0, 0))
    pad.paste(big, (64 * UP, 64 * UP))
    c = ((pivot[0] + 64 + .5) * UP, (pivot[1] + 64 + .5) * UP)
    r = pad.rotate(-deg, resample=Image.NEAREST, center=c)
    # sample the centre of each UPxUP block back down to 1x
    small = Image.new('RGBA', (192, 192), (0, 0, 0, 0))
    rs, sp = r.load(), small.load()
    for y in range(192):
        for x in range(192):
            sp[x, y] = rs[x * UP + UP // 2, y * UP + UP // 2]
    ox = round(dest[0] - (pivot[0] + 64))
    oy = round(dest[1] - (pivot[1] + 64))
    canvas.paste(small, (ox, oy), small)


def stretch(part, pivot, k):
    """Lengthen a limb by k along its own (vertical) axis, keeping the joint end fixed."""
    if k == 1:
        return part
    H = 96  # taller canvas so the lengthened limb isn't clipped
    out = Image.new('RGBA', (64, H), (0, 0, 0, 0))
    s, d = part.load(), out.load()
    for y in range(H):
        sy = int(pivot[1] + (y - pivot[1]) / k)
        if 0 <= sy < 64:
            for x in range(64):
                if s[x, sy][3]:
                    d[x, y] = s[x, sy]
    return out


def pose(p, root=(48, 78), torso=0, head=0, armN=0, armF=0, legB=0, legF=0, legs_first=True, legFLen=1):
    """Compose one frame. torso/head: lean, + = forward. Limbs are absolute, 0 = hanging down,
    negative swings forward (toward +x)."""
    cv = Image.new('RGBA', (CELL, CELL), (0, 0, 0, 0))
    to_world = lambda pt: rot_point((pt[0] - HIP[0] + root[0], pt[1] - HIP[1] + root[1]), root, torso)
    neck, shoulder, hb, hf = (to_world(q) for q in (NECK, SHOULDER, HIP_B, HIP_F))
    stamp(cv, p['armFar'], SHOULDER, armF, (shoulder[0] + 3, shoulder[1]))
    stamp(cv, p['legB'], HIP_B, legB, hb)
    if legFLen > 1:
        # the source leg is mostly boot, so draw a proper thigh/shin from hip to boot first
        from PIL import ImageDraw
        d = ImageDraw.Draw(cv)
        end = rot_point((hf[0], hf[1] + 10 * legFLen - 4), hf, legF)
        d.line([hf, end], fill=(120, 52, 46, 255), width=8)
        d.line([hf, end], fill=(228, 164, 124, 255), width=6)
        d.line([(hf[0], hf[1] - 1), (end[0], end[1] - 1)], fill=(249, 213, 186, 255), width=3)
    stamp(cv, stretch(p['legF'], HIP_F, legFLen), HIP_F, legF, hf)
    stamp(cv, p['torso'], HIP, torso, root)
    stamp(cv, p['head'], NECK, torso + head, neck)
    stamp(cv, p['arm'], SHOULDER, armN, shoulder)
    return cv


# name -> pose parameters. Order matters: the game indexes frames by this list.
POSES = [
    ('lie',        dict(root=(54, 82), torso=-90, head=-8, armN=-60, armF=-115, legB=-88, legF=-95)),
    ('lie2',       dict(root=(54, 82), torso=-90, head=-14, armN=-115, armF=-70, legB=-60, legF=-98)),
    ('kickout',    dict(root=(54, 82), torso=-90, head=-20, armN=-150, armF=-120, legB=-145, legF=-120)),
    ('sit',        dict(root=(44, 84), torso=-40, head=8, armN=25, armF=35, legB=-88, legF=-82)),
    ('kneel',      dict(root=(46, 80), torso=12, head=-4, armN=-30, armF=-10, legB=70, legF=-40)),
    ('hurt',       dict(torso=-20, head=-16, armN=-45, armF=-70, legB=12, legF=-10)),
    ('stagger',    dict(torso=-34, head=-22, armN=-95, armF=-120, legB=22, legF=-6)),
    ('flyback',    dict(root=(48, 72), torso=-62, head=-24, armN=-140, armF=-165, legB=-60, legF=-35)),
    ('falling',    dict(root=(50, 76), torso=-75, head=-10, armN=-150, armF=-110, legB=-80, legF=-55)),
    ('lockup',     dict(torso=16, head=6, armN=-78, armF=-88, legB=18, legF=-18)),
    ('grab',       dict(torso=22, head=4, armN=-88, armF=-100, legB=24, legF=-22)),
    ('lift',       dict(torso=-6, head=-12, armN=-172, armF=-160, legB=20, legF=-20)),
    ('slam',       dict(root=(48, 81), torso=38, head=10, armN=-48, armF=-36, legB=30, legF=-38)),
    ('bridge',     dict(root=(50, 80), torso=-72, head=-30, armN=-205, armF=-195, legB=-22, legF=-38)),
    ('lariat',     dict(torso=12, head=2, armN=-92, armF=25, legB=26, legF=-26)),
    ('guard',      dict(torso=-6, head=4, armN=-150, armF=-128, legB=10, legF=-8)),
    ('stompUp',    dict(torso=-8, head=0, armN=-25, armF=18, legB=2, legF=-72)),
    ('stompDown',  dict(root=(48, 79), torso=10, head=6, armN=10, armF=-15, legB=6, legF=-14)),
    ('cover',      dict(root=(46, 80), torso=78, head=4, armN=-10, armF=-30, legB=85, legF=55)),
    ('dive',       dict(root=(48, 66), torso=90, head=-10, armN=-100, armF=-78, legB=95, legF=82)),
    ('lieFront',   dict(root=(44, 82), torso=88, head=-6, armN=-30, armF=-150, legB=92, legF=86)),
    ('crouch',     dict(root=(48, 81), torso=14, head=-4, armN=-130, armF=-150, legB=32, legF=-32)),
    ('flex',       dict(torso=-8, head=-8, armN=-178, armF=-25, legB=14, legF=-14)),
    ('flex2',      dict(torso=-4, head=-4, armN=-160, armF=-175, legB=16, legF=-16)),
    ('climb',      dict(torso=-4, head=-6, armN=-170, armF=-150, legB=10, legF=-60)),
    ('shove',      dict(torso=-12, head=-10, armN=-60, armF=-75, legB=-8, legF=10)),
    # kick: knee chambered, then leg snapped out high; head-butt; leaning back into the ropes
    ('kneeUp',     dict(torso=-10, head=-2, armN=-55, armF=-30, legB=6, legF=-88, legFLen=1.15)),
    ('kickOut',    dict(root=(44, 78), torso=-34, head=-10, armN=55, armF=80, legB=14, legF=-98, legFLen=2.1)),
    ('headbutt',   dict(torso=34, head=18, armN=-70, armF=-85, legB=22, legF=-20)),
    ('ropeLean',   dict(torso=-26, head=-14, armN=45, armF=60, legB=-14, legF=-26)),
]


def build(base):
    p = parts(side_frame(ROOT / f'{base}_spritesheet.png'))
    sheet = Image.new('RGBA', (CELL * len(POSES), CELL), (0, 0, 0, 0))
    for i, (_, kw) in enumerate(POSES):
        sheet.alpha_composite(pose(p, **kw), (i * CELL, 0))
    out = ROOT / f'{base}_moves_spritesheet.png'
    sheet.save(out)
    print('wrote', out.name, sheet.size)


if __name__ == '__main__':
    for b in ('player', 'opponent'):
        build(b)
    print('frames:', ', '.join(n for n, _ in POSES))
