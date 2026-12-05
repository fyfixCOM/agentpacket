"""Generate the README artwork (banner, workflow diagram, terminal shot, logo).

Run:  python3 tools/generate_readme_assets.py
Requires Pillow. Output goes to assets/.
"""

import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.join(os.path.dirname(__file__), "..")
ASSETS = os.path.join(ROOT, "assets")
os.makedirs(ASSETS, exist_ok=True)

FD = "/usr/share/fonts/truetype/dejavu/"
BOLD = FD + "DejaVuSans-Bold.ttf"
REG = FD + "DejaVuSans.ttf"
MONO = FD + "DejaVuSansMono.ttf"
MONO_B = FD + "DejaVuSansMono-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(w, h, c1, c2, c3):
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        for x in range(0, w, 4):
            t = (x / w * 0.65) + (y / h * 0.35)
            col = lerp(c1, c2, t / 0.5) if t < 0.5 else lerp(c2, c3, (t - 0.5) / 0.5)
            for dx in range(4):
                if x + dx < w:
                    px[x + dx, y] = col
    return img


def glow(img, cx, cy, r, color, blur=90, alpha=110):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(layer)


def wrap_px(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def rr(draw, box, radius, **kw):
    draw.rounded_rectangle(box, radius=radius, **kw)


# --------------------------------------------------------------------------- #
# BANNER 1600x640
# --------------------------------------------------------------------------- #
def banner():
    import math

    W, H = 1600, 640
    img = gradient(W, H, (11, 16, 38), (67, 56, 202), (147, 51, 234)).convert("RGBA")
    glow(img, 1350, 90, 260, (34, 211, 238), alpha=90)
    glow(img, 250, 600, 240, (244, 114, 182), alpha=70)
    d = ImageDraw.Draw(img)

    for i in range(9):
        x = 1080 + int(230 * math.cos(i * 0.7))
        y = 320 + int(190 * math.sin(i * 0.7))
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(255, 255, 255, 160))

    f_title = font(BOLD, 104)
    f_tag = font(BOLD, 44)
    f_sub = font(REG, 30)
    f_chip = font(MONO_B, 24)
    d.text((90, 118), "AgentPacket", font=f_title, fill=(255, 255, 255, 255))
    d.text((94, 246), "Sneakernet for AI agents", font=f_tag, fill=(165, 243, 252, 255))
    sub = "Carry resumable work between Hermes, Antigravity, Claude Code, Cursor & OpenRouter — by USB, WhatsApp, QR or SMS. No server. No cloud."
    y = 322
    for line in wrap_px(d, sub, f_sub, 760):
        d.text((94, y), line, font=f_sub, fill=(226, 232, 255, 235))
        y += 42
    chips = ["Hermes", "Antigravity", "Claude Code", "Cursor", "OpenCode", "OpenRouter"]
    x = 94
    cy = y + 26
    for chip in chips:
        tw = d.textlength(chip, font=f_chip) + 36
        if x + tw > 880:
            x = 94
            cy += 56
        rr(d, [x, cy, x + tw, cy + 44], 22, fill=(24, 20, 64, 255), outline=(255, 255, 255, 170), width=2)
        d.text((x + 18, cy + 9), chip, font=f_chip, fill=(255, 255, 255, 255))
        x += tw + 14

    cx, cy0 = 1215, 320
    card = [cx - 150, cy0 - 165, cx + 150, cy0 + 165]
    rr(d, [card[0] + 10, card[1] + 12, card[2] + 10, card[3] + 12], 28, fill=(0, 0, 0, 90))
    rr(d, card, 28, fill=(255, 255, 255, 242))
    d.polygon([(card[2] - 42, card[1]), (card[2], card[1] + 42), (card[2] - 42, card[1] + 42)],
              fill=(203, 213, 225, 255))
    f_card_t = font(BOLD, 27)
    f_card_s = font(MONO, 21)
    d.text((card[0] + 26, card[1] + 26), "work.packet", font=f_card_t, fill=(30, 41, 82, 255))
    d.text((card[0] + 26, card[1] + 66), "encrypted + verified", font=f_card_s, fill=(100, 116, 139, 255))
    ly = card[1] + 126
    for label, col in [("goal", (79, 70, 229)), ("done [ok]", (22, 163, 74)), ("next ->", (234, 88, 12))]:
        d.ellipse([card[0] + 28, ly + 4, card[0] + 44, ly + 20], fill=col + (255,))
        d.text((card[0] + 58, ly), label, font=f_card_s, fill=(51, 65, 85, 255))
        ly += 44
    d.text((card[0] + 28, ly + 6), "#a3f9c1e0…", font=f_card_s, fill=(148, 163, 184, 255))

    nodes = [("Hermes", 950, 120, (56, 189, 248)), ("Antigravity", 1330, 92, (244, 114, 182)),
             ("OpenRouter", 1395, 470, (251, 191, 36)), ("Claude Code", 980, 500, (52, 211, 153))]
    f_node = font(BOLD, 25)
    for name, nx, ny, col in nodes:
        d.line([cx, cy0, nx, ny], fill=(255, 255, 255, 120), width=3)
    for name, nx, ny, col in nodes:
        tw = d.textlength(name, font=f_node) + 44
        rr(d, [nx - tw / 2, ny - 24, nx + tw / 2, ny + 24], 24, fill=(15, 23, 42, 220), outline=col + (255,), width=3)
        d.ellipse([nx - tw / 2 + 12, ny - 7, nx - tw / 2 + 26, ny + 7], fill=col + (255,))
        d.text((nx - tw / 2 + 34, ny - 17), name, font=f_node, fill=(255, 255, 255, 255))

    img.convert("RGB").save(os.path.join(ASSETS, "banner.png"))
    print("banner.png")


# --------------------------------------------------------------------------- #
# WORKFLOW 1600x610
# --------------------------------------------------------------------------- #
def workflow():
    W, H = 1600, 610
    img = Image.new("RGB", (W, H), (13, 17, 23))
    d = ImageDraw.Draw(img)
    f_title = font(BOLD, 40)
    f_box_t = font(BOLD, 27)
    f_box_s = font(REG, 21)
    f_num = font(BOLD, 30)
    d.text((60, 36), "How AgentPacket works", font=f_title, fill=(255, 255, 255))
    d.text((60, 92), "One file carries the work itself — across agents, machines and dead zones.", font=font(REG, 24), fill=(148, 163, 184))

    steps = [
        ("1", "Create + checkpoint", "Agent records goal, progress & next steps as it works", "Hermes", (37, 99, 235)),
        ("2", "Pack + encrypt", "Seal with hash chain; optional passphrase encryption", "CLI / MCP", (124, 58, 237)),
        ("3", "Split + travel", "Chunks for WhatsApp · SMS · QR · USB · email", "Any channel", (219, 39, 119)),
        ("4", "Join + verify", "Reassemble in any order; integrity & chain checked", "Any machine", (13, 148, 136)),
        ("5", "Resume + continue", "Compact prompt; next agent continues, no rework", "Next agent", (22, 163, 74)),
    ]
    bw, bh, gap, x0, y0 = 272, 330, 36, 60, 165
    for i, (num, title, desc, who, col) in enumerate(steps):
        x = x0 + i * (bw + gap)
        rr(d, [x, y0, x + bw, y0 + bh], 22, fill=(22, 27, 34), outline=col, width=3)
        d.ellipse([x + 20, y0 + 20, x + 76, y0 + 76], fill=col)
        tw = d.textlength(num, font=f_num)
        d.text((x + 48 - tw / 2, y0 + 32), num, font=f_num, fill=(255, 255, 255))
        yy = y0 + 96
        for line in wrap_px(d, title, f_box_t, bw - 40):
            d.text((x + 20, yy), line, font=f_box_t, fill=(255, 255, 255))
            yy += 36
        yy += 6
        for line in wrap_px(d, desc, f_box_s, bw - 40):
            d.text((x + 20, yy), line, font=f_box_s, fill=(163, 176, 199))
            yy += 29
        f_who = font(MONO_B, 18)
        ww = d.textlength(who, font=f_who) + 28
        rr(d, [x + 20, y0 + bh - 52, x + 20 + ww, y0 + bh - 14], 19, fill=col)
        d.text((x + 34, y0 + bh - 44), who, font=f_who, fill=(255, 255, 255))
        if i < len(steps) - 1:
            ax = x + bw + 4
            ay = y0 + bh // 2
            d.line([ax, ay, ax + gap - 8, ay], fill=(148, 163, 184), width=5)
            d.polygon([(ax + gap - 8, ay - 11), (ax + gap - 8, ay + 11), (ax + gap + 4, ay)], fill=(148, 163, 184))
    d.text((60, 545), "Offline branches?  agentpacket merge  de-duplicates checkpoints and reports conflicts — nothing is silently dropped.", font=font(REG, 23), fill=(148, 163, 184))
    img.save(os.path.join(ASSETS, "workflow.png"))
    print("workflow.png")


# --------------------------------------------------------------------------- #
# TERMINAL 1600x1080
# --------------------------------------------------------------------------- #
def terminal():
    W, H = 1600, 1080
    img = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    rr(d, [30, 30, W - 30, H - 30], 24, fill=(13, 17, 23), outline=(48, 54, 61), width=3)
    d.rectangle([30, 30, W - 30, 96], fill=(22, 27, 34))
    for i, col in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx = 80 + i * 44
        d.ellipse([cx - 13, 50, cx + 13, 76], fill=col)
    f_tt = font(MONO_B, 25)
    d.text((230, 50), "agentpacket — hermes → whatsapp → antigravity", font=f_tt, fill=(201, 209, 217))

    f_cmd = font(MONO_B, 27)
    f_out = font(MONO, 26)
    f_dim = font(MONO, 25)
    GREEN = (63, 185, 80)
    CYAN = (121, 192, 255)
    GREY = (139, 148, 158)
    WHITE = (230, 237, 243)
    YELLOW = (210, 153, 34)

    lines = [
        ("cmd", 'agentpacket create --title "Ship billing v2" --goal "Ship v2 of the billing API" \\'),
        ("cmd2", '  --author hermes --out work.packet.json'),
        ("out", "created work.packet.json (id=9f2c…)"),
        ("cmd", 'agentpacket add --packet work.packet.json --author hermes \\'),
        ("cmd2", '  --summary "API drafted" --done "routes added" --next "write tests"'),
        ("out", "checkpoint added (1 total)"),
        ("cmd", "AGENTPACKET_PASSPHRASE='…' agentpacket pack --in work.packet.json --out work.packet"),
        ("out", "packed work.packet.json -> work.packet (encrypted)"),
        ("cmd", "agentpacket split --in work.packet --out chunks.txt --size 800"),
        ("out", "split into 4 part(s) -> chunks.txt   # paste into WhatsApp / SMS / Telegram"),
        ("dim", "        …later, on another machine…"),
        ("cmd", "agentpacket join --in chunks.txt --out work.packet"),
        ("out", "reassembled chunks.txt -> work.packet (integrity verified)"),
        ("cmd", "agentpacket verify --in work.packet"),
        ("ok", "OK: packet 9f2c… — hash chain valid (1 checkpoints)"),
        ("cmd", "agentpacket resume --in work.packet --agent antigravity"),
        ("out", "# Resume: Ship billing v2"),
        ("out", "**Goal:** Ship v2 of the billing API"),
        ("out", "## Already done (do NOT redo)"),
        ("out", "- [x] routes added"),
        ("out", "## Next steps (start here)"),
        ("out", "1. write tests"),
        ("ok", "→ Antigravity (or any OpenRouter model) continues. No rework."),
    ]
    y = 140
    for kind, text in lines:
        if kind == "cmd":
            d.text((70, y), "$ ", font=f_cmd, fill=GREEN)
            d.text((118, y), text, font=f_cmd, fill=WHITE)
        elif kind == "cmd2":
            d.text((118, y), text, font=f_cmd, fill=WHITE)
        elif kind == "out":
            col = CYAN if text.startswith(("#", "*", "-", "1.")) else GREY
            d.text((118, y), text, font=f_out, fill=col)
        elif kind == "ok":
            d.text((118, y), text, font=f_cmd, fill=GREEN)
        elif kind == "dim":
            d.text((118, y), text, font=f_dim, fill=YELLOW)
        y += 37
    img.save(os.path.join(ASSETS, "terminal.png"))
    print("terminal.png")


# --------------------------------------------------------------------------- #
# LOGO 512x512
# --------------------------------------------------------------------------- #
def logo():
    S = 512
    img = gradient(S, S, (67, 56, 202), (124, 58, 237), (34, 211, 238)).convert("RGBA")
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 146, 120, 366, 392
    rr(d, [x0 + 8, y0 + 10, x1 + 8, y1 + 10], 26, fill=(0, 0, 0, 90))
    rr(d, [x0, y0, x1, y1], 26, fill=(255, 255, 255, 255))
    d.polygon([(x1 - 70, y0), (x1, y0 + 70), (x1 - 70, y0 + 70)], fill=(203, 213, 225, 255))
    for i, col in enumerate([(79, 70, 229), (22, 163, 74), (234, 88, 12)]):
        ly = y0 + 62 + i * 52
        d.ellipse([x0 + 34, ly, x0 + 58, ly + 24], fill=col + (255,))
        rr(d, [x0 + 74, ly + 6, x1 - 40 - (i * 22), ly + 18], 6, fill=(203, 213, 225, 255))
    lx, ly = x1 - 6, y1 - 6
    d.ellipse([lx - 52, ly - 52, lx + 52, ly + 52], fill=(251, 191, 36, 255), outline=(255, 255, 255, 255), width=8)
    d.rounded_rectangle([lx - 22, ly - 4, lx + 22, ly + 30], radius=8, fill=(30, 41, 82, 255))
    d.arc([lx - 16, ly - 34, lx + 16, ly + 6], start=180, end=360, fill=(30, 41, 82, 255), width=9)
    d.ellipse([lx - 6, ly + 8, lx + 6, ly + 20], fill=(251, 191, 36, 255))
    img.convert("RGB").save(os.path.join(ASSETS, "logo.png"))
    print("logo.png")


if __name__ == "__main__":
    banner()
    workflow()
    terminal()
    logo()
    print("done ->", ASSETS)
