"""Build the profile banner and project covers in the style of the Midnight Study
(https://midnight-study-five.vercel.app): same room, palette, type and cat.

The study is always at night, so there is one version for light and dark mode.
Text is turned into outlines, because GitHub does not load web fonts in images.

Run from the repo root:
    pip install fonttools uharfbuzz
    python3 tools/make_art.py
"""
import base64
from functools import lru_cache
from pathlib import Path

import uharfbuzz as hb

HERE = Path(__file__).resolve().parent
SRC = HERE / "source"
OUT = HERE.parent / "assets"

N950, N900, N800, N700, N600 = "#070B16", "#0D1326", "#151E38", "#202D50", "#31426E"
CREAM50, CREAM, CREAM200, CREAM300 = "#F7F1E3", "#EFE6D2", "#E2D5BA", "#CFC0A0"
INK, INK400 = "#1E1813", "#7A6E5F"
MIST3, MIST4 = "#C7D0E4", "#8E9BB8"
AMBER, BRASS, COPPER = "#F2C15A", "#D9A13B", "#C9803A"
W800, W700, W500 = "#2A1E19", "#4A3426", "#6B4A33"
SQ_D, SQ_L = "#75543E", "#E2D5BA"
GOOD, BAD = "#7FC79A", "#F08C78"
OX, TEAL = "#4A2E2A", "#2F4A47"

FONTS = dict(serif="Fraunces-SemiBold", italic="Fraunces-Italic",
             sans="InstrumentSans-Medium", mono="IBMPlexMono-Medium", hand="Kalam-Regular")
PEN = f'stroke="{INK}" stroke-linejoin="round" stroke-linecap="round"'

# Chess figurines from the site (24px grid)
BASE = "M6.5 21v-1.4c0-.9.7-1.6 1.6-1.6h7.8c.9 0 1.6.7 1.6 1.6V21z"
PIECES = {
    "p": f'<circle cx="12" cy="7.2" r="3.1"/><path d="M9.6 11.2h4.8l1.4 6.8H8.2z"/><path d="{BASE}"/>',
    "r": f'<path d="M7 4h2.2v2h1.7V4h2.2v2h1.7V4H17v4.2l-1.6 1.4V18H8.6V9.6L7 8.2z"/><path d="M8.6 9.6h6.8"/><path d="{BASE}"/>',
    "b": f'<circle cx="12" cy="3.6" r="1.3"/><path d="M12 5.2c2.9 1.8 4.2 4.6 2.6 7.3H9.4C7.8 9.8 9.1 7 12 5.2z"/><path d="M13.3 7.4l-2 2.4"/><path d="M9.9 12.5h4.2l1.2 5.5H8.7z"/><path d="{BASE}"/>',
    "n": f'<path d="M8.2 18c0-3.3 2.2-5.1 2.9-6.9-1.5.6-2.9 1.4-4.1 1.1-1-.3-1.3-1.4-.6-2.3 1.3-1.5 2.8-3.4 3.6-5.2l.5-1.4 1.4 1.3c3.2.3 5.8 2.9 5.8 7.3 0 2.6-.9 4.6-1.4 6.1z"/><circle cx="11.2" cy="7.8" r=".55"/><path d="{BASE}"/>',
    "q": f'<path d="M5.6 8.4L8.2 15h7.6l2.6-6.6-3.3 3.2L12 6.4l-3.1 5.2z"/><circle cx="5.4" cy="7.2" r="1.25"/><circle cx="12" cy="5" r="1.25"/><circle cx="18.6" cy="7.2" r="1.25"/><path d="M8.2 15l.6 3h6.4l.6-3"/><path d="{BASE}"/>',
    "k": f'<path d="M12 2.4v4.2M10.1 4.4h3.8"/><path d="M7.2 9.6c0-1.8 1.6-2.8 4.8-2.8s4.8 1 4.8 2.8L15.4 15H8.6z"/><path d="M8.6 15l.4 3h6l.4-3"/><path d="{BASE}"/>',
}

STYLE = """
.caret{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}
.breathe{transform-box:fill-box;transform-origin:50% 100%;animation:breathe 4.5s ease-in-out infinite}
@keyframes breathe{50%{transform:scale(1.008,1.025)}}
.steam{animation:steam 3.6s ease-in-out infinite}@keyframes steam{0%,100%{transform:translateY(3px);opacity:.5}50%{transform:translateY(-4px);opacity:1}}
.star{animation:star 4s ease-in-out infinite}.star.b{animation-delay:-2s}@keyframes star{50%{opacity:.25}}
.bob{animation:bob 2.6s ease-in-out infinite}@keyframes bob{50%{transform:translateY(5px)}}
.scan{animation:scan 5s ease-in-out infinite}@keyframes scan{50%{transform:translateY(var(--d))}}
.pulse{animation:pulse 2.6s ease-in-out infinite}@keyframes pulse{50%{opacity:.35}}
.fly{animation:fly 5s ease-in-out infinite}.fly.b{animation-delay:-1.7s}.fly.c{animation-delay:-3.2s}@keyframes fly{50%{transform:translateY(-6px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


@lru_cache
def font(name):
    return hb.Font(hb.Face(hb.Blob.from_file_path(str(SRC / "fonts" / (FONTS[name] + ".ttf")))))


def text(s, x, y, size, face="sans", fill=CREAM, track=0, anchor="start", extra=""):
    """One line of text as a single outlined path (track = letter spacing in em)."""
    f = font(face)
    buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties(); hb.shape(f, buf)
    k = size / f.face.upem
    infos, pos = buf.glyph_infos, buf.glyph_positions
    width = sum(p.x_advance for p in pos) * k + track * size * (len(pos) - 1)
    pen = x - {"start": 0, "middle": width / 2, "end": width}[anchor]
    d = []
    for g, p in zip(infos, pos):
        if g.codepoint == 0:
            raise ValueError(f"{face} has no glyph for a character in {s!r}")
        ox, oy = pen + p.x_offset * k, y - p.y_offset * k

        def pt(a, b):
            return f"{ox + a * k:.1f} {oy - b * k:.1f}"
        funcs = hb.DrawFuncs()
        funcs.set_move_to_func(lambda a, b, _: d.append("M" + pt(a, b)))
        funcs.set_line_to_func(lambda a, b, _: d.append("L" + pt(a, b)))
        funcs.set_quadratic_to_func(lambda a, b, c, e, _: d.append("Q" + pt(a, b) + " " + pt(c, e)))
        funcs.set_cubic_to_func(lambda a, b, c, e, h, i, _: d.append("C" + pt(a, b) + " " + pt(c, e) + " " + pt(h, i)))
        funcs.set_close_path_func(lambda _: d.append("Z"))
        f.draw_glyph(g.codepoint, funcs, None)
        pen += p.x_advance * k + track * size
    return f'<path d="{"".join(d)}" fill="{fill}"{" " + extra if extra else ""}/>'


def frag(name):
    return (SRC / f"{name}.svgfrag").read_text()


def mero(pose):
    return "data:image/webp;base64," + base64.b64encode((SRC / "mero" / f"{pose}.webp").read_bytes()).decode()


def piece(c, x, y, size, dark=False):
    fill, line = (INK, CREAM300) if dark else (CREAM50, INK)
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 24:.3f})" fill="{fill}" stroke="{line}" '
            f'stroke-width="{1 if dark else 1.4}" stroke-linejoin="round" stroke-linecap="round">{PIECES[c.lower()]}</g>')


def save(name, w, h, label, body, defs="", r=16):
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">
<style>{STYLE}</style>
<defs><clipPath id="card"><rect width="{w}" height="{h}" rx="{r}"/></clipPath>
<pattern id="wall" width="44" height="{h}" patternUnits="userSpaceOnUse"><path d="M.75 0V{h}" stroke="{CREAM}" stroke-opacity=".06" stroke-width="1.5"/><path d="M5.5 0V{h}" stroke="{CREAM}" stroke-opacity=".04"/></pattern>{defs}</defs>
<g clip-path="url(#card)"><rect width="{w}" height="{h}" fill="{N900}"/><rect width="{w}" height="{h}" fill="url(#wall)"/>
{body}</g>
<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="{r}" fill="none" stroke="{N600}" stroke-width="1.5"/>
</svg>
"""
    (OUT / name).write_text(svg)
    print(f"{name:22} {len(svg) / 1024:6.0f} KB")


def glow(cx, cy, rx, ry, op=1):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#lamp)" opacity="{op}"/>'


LAMP = ('<radialGradient id="lamp"><stop offset="0" stop-color="#F6C566" stop-opacity=".5"/><stop offset=".4" stop-color="#F2B84B" '
        'stop-opacity=".2"/><stop offset=".7" stop-color="#C9803A" stop-opacity=".07"/><stop offset="1" stop-color="#0E1424" stop-opacity="0"/></radialGradient>')


# ---------------------------------------------------------------- banner
def banner():
    k, tx, ty = .8, 1200 - 1476 * .8, -222 * .8
    cat_w = 204
    cat = (f'<ellipse cx="944" cy="722" rx="96" ry="9" fill="{N950}" opacity=".45"/>'
           f'<image class="breathe" href="{mero("sleeping")}" x="{944 - cat_w / 2 + 4}" y="{730 - cat_w * 412 / 498}" width="{cat_w}" height="{cat_w * 412 / 498:.1f}"/>')
    body = f"""<g transform="translate({tx:.1f} {ty:.1f}) scale({k})"><use href="#rm-frame"/>{cat}</g>
{text("CSE STUDENT  ·  INDIA", 56, 98, 15, "mono", MIST4, .1)}
{text("Abhishek Kushwah", 53, 166, 64, "serif", CREAM, -.02)}
{text("full-stack developer,", 98, 230, 54, "italic", MIST4, -.02)}
{text("design-first.", 98, 288, 54, "italic", MIST4, -.02)}
{text("I build web apps with a designer’s eye.", 56, 346, 21, "sans", MIST3)}
<g transform="rotate(2 460 400)">{text("Mero, the actual boss", 402, 398, 24, "hand", CREAM)}</g>
<path d="M630 393q28-24 62-17m-10-8l11 8-9 10" fill="none" stroke="{CREAM}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>"""
    save("banner.svg", 1200, 440, "Abhishek Kushwah, full-stack developer, design-first. A lamp-lit desk at night with a black cat, Mero, asleep on the keyboard.", body, frag("room"), 20)


# ---------------------------------------------------------------- covers
def heading(kicker, title, sub, x=36):
    return (text(kicker, x, 44, 11.5, "mono", AMBER, .12) + text(title, x - 1, 86, 38, "serif", CREAM, -.02)
            + text(sub, x, 114, 19, "italic", MIST4, -.005))


def desk(w, y, h):
    return (f'<rect x="-4" y="{y}" width="{w + 8}" height="{h - y + 4}" fill="{W700}" {PEN} stroke-width="3"/>'
            f'<path d="M0 {y + 3}H{w}" stroke="{BRASS}" stroke-opacity=".6" stroke-width="1.5"/>'
            f'<path d="M40 {y + 16}h180M{w - 260} {y + 22}h190" stroke="{W800}" stroke-width="1.5" stroke-linecap="round"/>')


def squares(x, y, s):
    return "".join(f'<rect x="{x + f * s:.1f}" y="{y + r * s:.1f}" width="{s + .3:.1f}" height="{s + .3:.1f}" fill="{SQ_L if (r + f) % 2 == 0 else SQ_D}"/>'
                   for r in range(8) for f in range(8))


def midnight():
    s = 72
    men = [("q", 3, 7), ("r", 0, 7), ("n", 5, 5), ("b", 2, 4)]  # the four projects on the site's board
    board = (f'<g transform="translate(610 104) scale(.52)"><rect x="-14" y="16" width="606" height="596" rx="8" fill="{N950}" opacity=".45"/>{frag("board")}'
             + squares(12, 12, s) + "".join(piece(c, 12 + f * s + 1, 12 + r * s - 1, 70) for c, f, r in men) + "</g>")
    body = f"""{glow(820, 230, 520, 360, .8)}
<g transform="translate(806 -262) scale(.62)"><use href="#sc-shelf"/></g>
<image class="breathe" href="{mero("peek")}" x="690" y="16" width="146" height="98"/>
{board}
{text("PORTFOLIO  ·  NEXT.JS + TYPESCRIPT", 56, 104, 14, "mono", AMBER, .12)}
{text("The Midnight Study", 53, 172, 56, "serif", CREAM, -.02)}
{text("a lamp-lit room", 92, 228, 44, "italic", MIST4, -.02)}
{text("you scroll through.", 92, 276, 44, "italic", MIST4, -.02)}
<g transform="rotate(-2 200 350)">{text("pick a piece, open a project", 230, 356, 24, "hand", CREAM)}</g>
<path d="M526 340q34 6 62-14m-12-3l13 2-3 13" fill="none" stroke="{CREAM}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>"""
    save("midnight-study.svg", 1280, 440, "The Midnight Study: a portfolio drawn as a lamp-lit room, with a chessboard of projects, a bookshelf and a cat.", body, LAMP + frag("shelf"), 20)


def window_(x, y, w, h, tag, changed):
    head, btn = (OX, TEAL) if changed else (N700, COPPER)
    bx, bw = (x + 18, 62) if not changed else (x + 18, 96)
    lines = "".join(f'<path d="M{x + 18} {y + 78 + i * 12}h{l}" stroke="{CREAM300}" stroke-width="5" stroke-linecap="round"/>' for i, l in enumerate((104, 92, 98)))
    out = (f'<rect x="{x - 7}" y="{y + 7}" width="{w}" height="{h}" rx="7" fill="{N950}" opacity=".5"/><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{CREAM50}" {PEN} stroke-width="2.5"/>'
           f'<path d="M{x} {y + 22}h{w}" stroke="{INK}" stroke-width="2"/>' + "".join(f'<circle cx="{x + 13 + i * 11}" cy="{y + 11.5}" r="3.2" fill="{c}" stroke="{INK}"/>' for i, c in enumerate((COPPER, AMBER, TEAL)))
           + text(tag, x + w - 10, y + 15.5, 9.5, "mono", INK, .04, "end")
           + f'<rect x="{x + 18}" y="{y + 38}" width="{w - 86}" height="16" rx="3" fill="{head}"/><path d="M{x + 18} {y + 64}h70" stroke="{INK400}" stroke-width="4" stroke-linecap="round"/>' + lines
           + f'<rect x="{x + w - 58}" y="{y + 38}" width="42" height="64" rx="4" fill="{CREAM200}" stroke="{INK}" stroke-width="1.5"/><rect x="{bx}" y="{y + 116}" width="{bw}" height="20" rx="10" fill="{btn}" stroke="{INK}" stroke-width="1.5"/>')
    if changed:
        out += (f'<g class="pulse" fill="none" stroke="#9E2F24" stroke-width="2" stroke-dasharray="5 4"><rect x="{x + 12}" y="{y + 32}" width="{w - 74}" height="28" rx="4"/>'
                f'<rect x="{x + 12}" y="{y + 110}" width="{bw + 12}" height="32" rx="4"/></g>')
    return out


def visual_ci():
    y = 150
    body = f"""{glow(320, 240, 420, 260, .8)}{heading("OPEN SOURCE  ·  JAVASCRIPT + PLAYWRIGHT", "Visual CI", "catches layouts that broke, before users do")}
{desk(640, 316, 360)}
{window_(60, y, 224, 158, "approved", False)}{window_(356, y, 224, 158, "new", True)}
<g class="scan" style="--d:118px"><path d="M350 {y + 30}h236" stroke="{AMBER}" stroke-width="2.5"/></g>
<path d="M298 {y + 80}h38m-9-8l9 8-9 8" fill="none" stroke="{AMBER}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
<g transform="rotate(-3 510 130)">{text("2 changes. ship it?", 430, 136, 20, "hand", CREAM)}</g>
{text("375", 60, 345, 12, "mono", CREAM300, .06)}{text("768", 104, 345, 12, "mono", CREAM300, .06)}{text("1440 px", 148, 345, 12, "mono", CREAM300, .06)}"""
    save("visual-ci.svg", 640, 360, "Visual CI: an approved page next to a new one, with the two changes outlined.", body, LAMP)


BOARD = ["rnbqkbnr", "pppp.ppp", "........", "....p...", "....P...", ".....N..", "PPPP.PPP", "RNBQKB.R"]  # 1.e4 e5 2.Nf3


def boardscan():
    FL, FR, NR, NL = (92, 164), (232, 164), (270, 314), (40, 314)

    def pt(u, v):
        lx, ly = FL[0] + (NL[0] - FL[0]) * v, FL[1] + (NL[1] - FL[1]) * v
        rx, ry = FR[0] + (NR[0] - FR[0]) * v, FR[1] + (NR[1] - FR[1]) * v
        return lx + (rx - lx) * u, ly + (ry - ly) * u

    cells, men, flat = [], [], []
    ox, oy, s = 400, 146, 21
    for r in range(8):
        for f in range(8):
            q = [pt(f / 8, r / 8), pt((f + 1) / 8, r / 8), pt((f + 1) / 8, (r + 1) / 8), pt(f / 8, (r + 1) / 8)]
            cells.append(f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in q)}" fill="{SQ_L if (r + f) % 2 == 0 else SQ_D}"/>')
            c = BOARD[r][f]
            if c != ".":
                a, b = pt((f + .5) / 8, (r + .85) / 8); z = 21 + 10 * r / 7
                men.append(piece(c, a - z / 2, b - z * .875, z, c.islower()))
                flat.append(piece(c, ox + f * s + 1, oy + r * s + .5, s - 2, c.islower()))
    quad = " ".join(f"{a},{b}" for a, b in (FL, FR, NR, NL))
    body = f"""{glow(330, 240, 420, 260, .8)}{heading("COMPUTER VISION  ·  PYTHON + OPENCV", "BoardScan", "a picture of a chess game in, who’s winning out")}
<polygon points="{quad}" transform="translate(-8 9)" fill="{N950}" opacity=".5"/><polygon points="{quad}" fill="{W700}" {PEN} stroke-width="10"/>{"".join(cells)}{"".join(men)}
<polygon points="{quad}" fill="none" stroke="{AMBER}" stroke-width="2" stroke-dasharray="6 4"/>{"".join(f'<circle cx="{a}" cy="{b}" r="4.5" fill="{AMBER}" stroke="{INK}" stroke-width="1.5"/>' for a, b in (FL, FR, NR, NL))}
<g class="scan" style="--d:134px"><path d="M44 172h222" stroke="{AMBER}" stroke-width="2.5"/></g>
<path d="M300 236h64m-10-9l10 9-10 9" fill="none" stroke="{AMBER}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
{text("find", 331, 222, 12, "mono", MIST3, .04, "middle")}{text("+ read", 331, 264, 12, "mono", MIST3, .04, "middle")}
<rect x="{ox - 14}" y="{oy + 2}" width="{8 * s + 12}" height="{8 * s + 12}" rx="4" fill="{N950}" opacity=".5"/><rect x="{ox - 6}" y="{oy - 6}" width="{8 * s + 12}" height="{8 * s + 12}" rx="4" fill="{W700}" {PEN} stroke-width="2.5"/>{squares(ox, oy, s)}{"".join(flat)}
<rect x="586" y="{oy}" width="14" height="{8 * s}" rx="3" fill="{INK}" stroke="{CREAM300}" stroke-width="1.5"/><rect x="587" y="{oy + 78}" width="12" height="{8 * s - 79}" rx="2" fill="{CREAM}"/>
{text("rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq", 36, 345, 11.5, "mono", MIST4)}"""
    save("boardscan.svg", 640, 360, "BoardScan: a tilted chessboard is found, flattened and read into a position.", body, LAMP)


def bird(x, y, s, cls, flip=1):
    return (f'<g transform="translate({x} {y}) scale({s * flip} {s})"><g class="fly {cls}" {PEN} stroke-width="1.8"><path d="M0 0L-30 -10L-10 8Z" fill="{CREAM200}"/><path d="M0 0L-8 -30L-18 -4Z" fill="{CREAM50}"/>'
            f'<path d="M-10 8L14 -8L4 12Z" fill="{CREAM}"/><path d="M14 -8L26 -6L11 -1Z" fill="{AMBER}"/></g></g>')


def miniblogs():
    post = "".join(f'<path d="M372 {238 + i * 14}h{w}" stroke="{CREAM300}" stroke-width="5" stroke-linecap="round"/>' for i, w in enumerate((186, 170, 180, 120)))
    body = f"""{glow(230, 230, 380, 260, .9)}{heading("WEB APP  ·  NODE.JS + SUPABASE", "miniblogs", "a cozy, retro place to write")}
{desk(640, 306, 360)}
<path d="M168 262C120 226 236 214 196 176S300 164 296 134S346 98 402 92" fill="none" stroke="{COPPER}" stroke-width="13" stroke-linecap="round" opacity=".35"/><path d="M168 262C120 226 236 214 196 176S300 164 296 134S346 98 402 92" fill="none" stroke="{AMBER}" stroke-width="4" stroke-linecap="round"/>
<path d="M106 330q-2-46 28-52v-14h66v14q30 6 28 52z" transform="translate(-9 5)" fill="{N950}" opacity=".45"/>
<path d="M108 330q-2-46 28-52v-16h64v16q30 6 28 52z" fill="{N700}" {PEN} stroke-width="3"/><path d="M115 326q0-26 14-34h78q14 8 14 34z" fill="{N950}"/><rect x="130" y="254" width="76" height="12" rx="4" fill="{COPPER}" {PEN} stroke-width="2.5"/>
<path d="M218 290q8 14 7 34" fill="none" stroke="{BRASS}" stroke-width="2" stroke-linecap="round"/><rect x="142" y="298" width="52" height="20" rx="3" fill="{CREAM}" {PEN} stroke-width="1.5"/>{text("ink", 168, 312, 13, "hand", INK, 0, "middle")}
{bird(250, 232, .8, "")}{bird(322, 196, .8, "b")}{bird(440, 100, 1.1, "c")}{bird(530, 72, .8, "")}
<g transform="rotate(2 466 240)"><rect x="340" y="152" width="250" height="180" rx="4" fill="{N950}" opacity=".45"/><rect x="348" y="144" width="250" height="180" rx="4" fill="{CREAM50}" {PEN} stroke-width="2.5"/>
{text("TODAY  ·  2 MIN READ", 370, 172, 10, "mono", INK400, .08)}{text("Notes from a", 369, 198, 22, "serif", INK, -.01)}{text("quiet evening", 369, 222, 22, "italic", INK, -.01)}{post}
<rect x="370" y="294" width="66" height="19" rx="9.5" fill="{AMBER}" {PEN} stroke-width="1.8"/>{text("publish", 403, 307, 11, "sans", INK, 0, "middle")}<rect class="caret" x="496" y="273" width="2.5" height="14" fill="{COPPER}"/></g>"""
    save("miniblogs.svg", 640, 360, "miniblogs: paper birds rise from an ink bottle beside a blog post.", body, LAMP)


def osdag():
    arrows = "".join(f'<path d="M{x} 172v24m-5-7l5 7 5-7" fill="none" stroke="{AMBER}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>' for x in range(78, 580, 44))
    pier = "".join(f'<path d="M{x} 232h22l4 82h-30z" fill="{CREAM300}" {PEN} stroke-width="2.5"/><path d="M{x + 19} 236l3 74" stroke="{BRASS}" stroke-width="2"/>' for x in (218, 400))
    ribs = "".join(f'<path d="M{x} 219v14" stroke="{INK}" stroke-width="1.5"/>' for x in range(84, 566, 24))
    spans = "".join(text(f"span {i}", x, 292, 12, "mono", MIST3, .02, "middle") for i, x in ((1, 150), (2, 320), (3, 490)))
    body = f"""<circle cx="546" cy="78" r="27" fill="{AMBER}"/><circle cx="557" cy="69" r="23" fill="{N900}"/>{glow(546, 84, 190, 150, .7)}
<g fill="{CREAM}"><path class="star" d="M470 52l2 5 5 2-5 2-2 5-2-5-5-2 5-2z"/><circle class="star b" cx="598" cy="126" r="1.8"/><circle class="star" cx="500" cy="122" r="1.6"/></g>
{heading("ENGINEERING  ·  PYTHON + OPENSEES", "OsdagBridge", "bridge analysis and design, in one place")}
<rect x="-4" y="314" width="648" height="50" fill="{N800}" {PEN} stroke-width="2.5"/><path d="M60 332h70M250 338h90M450 330h80M150 350h60M380 351h50M560 347h40" stroke="{BRASS}" stroke-opacity=".5" stroke-width="2" stroke-linecap="round"/>
{pier}<path d="M-4 224H78l20 90H-4zM644 224H562l-20 90h102z" fill="{W700}" {PEN} stroke-width="2.5"/>
<rect x="-4" y="216" width="648" height="18" fill="{W500}" {PEN} stroke-width="2.5"/>{ribs}<rect x="-4" y="204" width="648" height="13" fill="{CREAM200}" {PEN} stroke-width="2.5"/>
<g class="bob">{arrows}</g>
<path class="pulse" d="M88 236Q158 292 229 236Q320 298 411 236Q482 292 552 236" fill="none" stroke="{AMBER}" stroke-width="3" stroke-linecap="round" stroke-dasharray="7 6"/>{spans}"""
    save("osdagbridge.svg", 640, 360, "OsdagBridge: a three-span bridge at night under load, with its bending shape.", body, LAMP)


if __name__ == "__main__":
    for draw in (banner, midnight, visual_ci, boardscan, miniblogs, osdag):
        draw()
