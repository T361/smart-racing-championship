"""Shared UI toolkit: theme, widgets, procedural graphics.  NO algorithm logic lives here."""
import math
import pygame

W, H = 1280, 720
BG = (24, 26, 31)
ASPHALT = (38, 41, 48)
PANEL = (32, 35, 42)
PANEL2 = (44, 48, 57)
LINE = (70, 76, 90)
TEXT = (230, 232, 238)
DIM = (150, 156, 170)
ACCENT = (255, 196, 40)
GOOD = (90, 210, 120)
BAD = (235, 80, 80)
INFO = (90, 170, 255)
DIFF_COL = {1: (80, 200, 120), 2: (165, 212, 80), 3: (240, 200, 60), 4: (240, 140, 50), 5: (232, 72, 72)}
PRESET_COL = {"Balanced": (230, 230, 230), "Speed": (255, 90, 90), "Economy": (90, 220, 120),
              "Safety": (90, 170, 255), "Custom": (255, 200, 60)}

_fonts = {}


def font(size=22, bold=False):
    k = (size, bold)
    if k not in _fonts:
        f = pygame.font.Font(None, size)
        f.set_bold(bold)
        _fonts[k] = f
    return _fonts[k]


def text(surf, s, pos, size=22, color=TEXT, bold=False, anchor="tl"):
    img = font(size, bold).render(str(s), True, color)
    r = img.get_rect()
    setattr(r, {"tl": "topleft", "tr": "topright", "tc": "midtop", "c": "center", "ml": "midleft", "mr": "midright"}[anchor], pos)
    surf.blit(img, r)
    return r


def wrap(s, width, size=22):
    f = font(size)
    lines = []
    for para in str(s).split("\n"):
        cur = ""
        for w in para.split(" "):
            t = (cur + " " + w).strip()
            if f.size(t)[0] <= width:
                cur = t
            else:
                if cur:
                    lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def text_block(surf, s, rect, size=20, color=TEXT, line_h=None, max_lines=None):
    y = rect.y
    lh = line_h or size - 2
    lines = wrap(s, rect.w, size)
    if max_lines:
        lines = lines[-max_lines:] if max_lines < 0 else lines[:max_lines]
    for ln in lines:
        if y + lh > rect.bottom:
            break
        text(surf, ln, (rect.x, y), size, color)
        y += lh
    return y


class Button:
    def __init__(self, rect, label, cb, tip="", toggle=False, color=PANEL2):
        self.rect, self.label, self.cb, self.tip = pygame.Rect(rect), label, cb, tip
        self.toggle, self.on, self.color, self.enabled = toggle, False, color, True

    def draw(self, surf, mouse):
        hov = self.rect.collidepoint(mouse) and self.enabled
        col = self.color
        if self.on:
            col = (80, 110, 60)
        if hov:
            col = tuple(min(255, c + 22) for c in col)
        pygame.draw.rect(surf, col, self.rect, border_radius=6)
        pygame.draw.rect(surf, ACCENT if hov else LINE, self.rect, 2, border_radius=6)
        text(surf, self.label, self.rect.center, 21, TEXT if self.enabled else DIM, anchor="c")

    def click(self, pos):
        if self.enabled and self.rect.collidepoint(pos):
            self.cb()
            return True
        return False


def draw_tooltip(surf, buttons, mouse):
    for b in buttons:
        if b.tip and b.rect.collidepoint(mouse):
            lines = wrap(b.tip, 300, 20)
            h = len(lines) * 18 + 10
            x = min(mouse[0] + 12, W - 320)
            y = min(mouse[1] + 18, H - h - 4)
            pygame.draw.rect(surf, (15, 15, 20), (x, y, 312, h), border_radius=5)
            pygame.draw.rect(surf, ACCENT, (x, y, 312, h), 1, border_radius=5)
            for i, ln in enumerate(lines):
                text(surf, ln, (x + 6, y + 5 + i * 18), 20)
            return


class Transform:
    """World (map) coordinates -> canvas rect, preserving aspect ratio."""
    def __init__(self, graph, rect, pad=34):
        xs = [v.x for v in graph.vertices.values()]
        ys = [v.y for v in graph.vertices.values()]
        self.x0, self.y0 = min(xs), min(ys)
        sw, sh = max(1.0, max(xs) - self.x0), max(1.0, max(ys) - self.y0)
        self.s = min((rect.w - 2 * pad) / sw, (rect.h - 2 * pad) / sh)
        self.ox = rect.x + (rect.w - sw * self.s) / 2
        self.oy = rect.y + (rect.h - sh * self.s) / 2
        self.rect = rect

    def __call__(self, x, y):
        return (int(self.ox + (x - self.x0) * self.s), int(self.oy + (y - self.y0) * self.s))

    def v(self, graph, vid):
        vx = graph.vertices[vid]
        return self(vx.x, vx.y)


def dashed(surf, col, a, b, width=3, dash=9):
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    if d < 1:
        return
    n = int(d // dash)
    for i in range(0, n, 2):
        p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
        q = (a[0] + (b[0] - a[0]) * min(i + 1, n) / n, a[1] + (b[1] - a[1]) * min(i + 1, n) / n)
        pygame.draw.line(surf, col, p, q, width)


def arrow(surf, col, a, b, size=9):
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    pts = [(m[0] + math.cos(ang) * size, m[1] + math.sin(ang) * size),
           (m[0] + math.cos(ang + 2.5) * size, m[1] + math.sin(ang + 2.5) * size),
           (m[0] + math.cos(ang - 2.5) * size, m[1] + math.sin(ang - 2.5) * size)]
    pygame.draw.polygon(surf, col, pts)


def draw_edges(surf, g, T, width=5):
    for e in g.edges.values():
        a, b = T.v(g, e.src), T.v(g, e.dst)
        col = DIFF_COL[e.difficulty]
        if e.eff_blocked:
            pygame.draw.line(surf, (110, 30, 30), a, b, width)
            m = ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)
            pygame.draw.line(surf, BAD, (m[0] - 7, m[1] - 7), (m[0] + 7, m[1] + 7), 4)
            pygame.draw.line(surf, BAD, (m[0] - 7, m[1] + 7), (m[0] + 7, m[1] - 7), 4)
            continue
        if e.is_shortcut:
            dashed(surf, col, a, b, width)
        else:
            pygame.draw.line(surf, col, a, b, width)
        if e.eff_oil > 0 or e.eff_cap < 1.0:
            dashed(surf, (255, 140, 0), a, b, 2, 5)
            m = ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)
            text(surf, "oil" if e.eff_oil > 0 else "slow", (m[0], m[1] - 14), 18, (255, 150, 30), anchor="c")
        if e.directed:
            arrow(surf, (240, 240, 240), a, b)


def draw_vertices(surf, g, T, labels=True, mark=None):
    mark = mark or {}
    for v in g.vertices.values():
        p = T(v.x, v.y)
        t = v.type
        dim = (t in ("FuelStation", "NitroPickup")) and not v.active
        if t == "Checkpoint":
            pygame.draw.circle(surf, (50, 110, 220), p, 12)
            pygame.draw.circle(surf, TEXT, p, 12, 2)
            if labels:
                text(surf, v.checkpoint_order, p, 18, TEXT, True, "c")
        elif t == "Finish":
            r = pygame.Rect(0, 0, 22, 22); r.center = p
            for i in range(4):
                for j in range(4):
                    c = (240, 240, 240) if (i + j) % 2 == 0 else (20, 20, 20)
                    pygame.draw.rect(surf, c, (r.x + i * 5.5, r.y + j * 5.5, 5.5, 5.5))
            pygame.draw.rect(surf, TEXT, r, 2)
        elif t == "Start":
            pygame.draw.polygon(surf, (255, 255, 255), [(p[0] - 9, p[1] - 11), (p[0] + 11, p[1]), (p[0] - 9, p[1] + 11)])
            text(surf, "S", (p[0] - 3, p[1]), 17, (20, 20, 20), True, "c")
        elif t == "FuelStation":
            c = (60, 150, 80) if not dim else (70, 80, 72)
            pygame.draw.rect(surf, c, (p[0] - 10, p[1] - 10, 20, 20), border_radius=4)
            pygame.draw.rect(surf, TEXT if not dim else DIM, (p[0] - 10, p[1] - 10, 20, 20), 2, border_radius=4)
            text(surf, "F", p, 18, TEXT, True, "c")
        elif t == "NitroPickup":
            c = (30, 190, 220) if not dim else (50, 70, 80)
            pygame.draw.polygon(surf, c, [(p[0], p[1] - 12), (p[0] + 12, p[1]), (p[0], p[1] + 12), (p[0] - 12, p[1])])
            text(surf, "N", p, 17, (10, 20, 30), True, "c")
        elif t == "DeadEnd":
            pygame.draw.circle(surf, (90, 60, 60), p, 8)
            pygame.draw.line(surf, BAD, (p[0] - 5, p[1] - 5), (p[0] + 5, p[1] + 5), 2)
            pygame.draw.line(surf, BAD, (p[0] - 5, p[1] + 5), (p[0] + 5, p[1] - 5), 2)
        else:
            pygame.draw.circle(surf, (160, 165, 178), p, 6)
        if v.id in mark:
            pygame.draw.circle(surf, mark[v.id], p, 17, 3)


def draw_path(surf, g, T, vertices, col, width=8):
    pts = [T.v(g, v) for v in vertices]
    if len(pts) > 1:
        pygame.draw.lines(surf, col, False, pts, width)


def draw_car(surf, pos, ang, col, name=None, size=11, human=False):
    c, s = math.cos(ang), math.sin(ang)
    pts = [(-size, -size * 0.55), (size, -size * 0.55), (size * 1.35, 0), (size, size * 0.55), (-size, size * 0.55)]
    poly = [(pos[0] + x * c - y * s, pos[1] + x * s + y * c) for x, y in pts]
    pygame.draw.polygon(surf, col, poly)
    pygame.draw.polygon(surf, (15, 15, 15), poly, 2)
    w = [(pos[0] + (size * 0.2) * c - (-size * 0.35) * s, pos[1] + (size * 0.2) * s + (-size * 0.35) * c),
         (pos[0] + (size * 0.2) * c - (size * 0.35) * s, pos[1] + (size * 0.2) * s + (size * 0.35) * c)]
    pygame.draw.line(surf, (20, 20, 25), w[0], w[1], 4)
    if name:
        text(surf, name, (pos[0], pos[1] - 20), 18, ACCENT if human else TEXT, True, "c")


def bar(surf, rect, frac, col, bg=(50, 54, 62), label=None):
    r = pygame.Rect(rect)
    pygame.draw.rect(surf, bg, r, border_radius=4)
    f = pygame.Rect(r.x, r.y, int(r.w * max(0.0, min(1.0, frac))), r.h)
    pygame.draw.rect(surf, col, f, border_radius=4)
    pygame.draw.rect(surf, LINE, r, 2, border_radius=4)
    if label:
        text(surf, label, r.center, 19, TEXT, anchor="c")


def panel(surf, rect, title=None):
    pygame.draw.rect(surf, PANEL, rect, border_radius=8)
    pygame.draw.rect(surf, LINE, rect, 2, border_radius=8)
    if title:
        text(surf, title, (rect.x + 10, rect.y + 6), 24, ACCENT, True)


def fmt_t(t):
    if t is None or t == float("inf"):
        return "--"
    return f"{int(t // 60)}:{t % 60:05.2f}"
