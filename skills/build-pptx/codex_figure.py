#!/usr/bin/env python3
"""Codex textbook-style figure generator for decks and documents.

Writes a PROMPT.md that asks Codex for ONE professional technical figure:
the image tool draws only concrete renderings (brains, volumes, slices);
every box, arrow, equation and label is drawn with matplotlib so text is
spelled correctly. Canvas size and colours match the deck theme exactly.
Then launches `codex exec`, optionally waits, and checks the output.
See codex_figures.md for when to use it and how to write a brief.

Usage
-----
  codex_figure.py new  OUT_DIR --stem NAME --brief brief.md [--theme paper] [--also THEME ...]
                       [--size slide|grant|WxH] [--model M] [--effort E] [--run] [--wait]
  codex_figure.py run  OUT_DIR [--wait]
  codex_figure.py check OUT_DIR
  codex_figure.py transparent FILE.png [--bg HEX | --theme THEME] [--out FILE]

Outputs in OUT_DIR: STEM.png on the theme canvas, STEM_t.png with the canvas made transparent (the
one to place on a slide: the slide's own background shows through, so no box can appear around the
figure in PowerPoint or in an exported PDF), STEM_q.png quantized for git, raw/STEM.csv, PROMPT.md.
`--also THEME` adds STEM-THEME.png (and its _t copy) with the identical layout in another theme,
for a light and dark pair. `transparent` does the same conversion for any existing figure.

brief.md is free markdown with three sections (headings exactly as shown):
  ## Purpose   one or two sentences: what the figure explains and for whom
  ## Facts     bullet list of the ONLY numbers / claims allowed
  ## Layout    panels a, b, c ... with what each shows

Rules baked into the prompt (from Jinchi's feedback, 2026-12-07/09):
  - professional technical schematic (Nature Methods / NeurIPS fig. 1), not
    decorative art: no icons, metaphors, clip-art, glow or 3D gloss
  - image tool for renderings only, asked for NO TEXT; labels by matplotlib
  - exact canvas, theme background edge to edge, brand palette, Geist fonts
  - "Illustration, not patient data" note; raw/STEM.csv lists every label
  - conceptual prompts only: never PHI, patient images or report text
  - 256-colour quantized copy STEM_q.png under 1 MB for git
Added 2026-12-26 (blog figure, Yokoyama end-of-year deck):
  - GPT-6.3-Astra at high effort by default (--model / --effort, or the CODEX_FIGURE_* variables)
  - runs on any of his machines: the Python with matplotlib and PIL is found, not assumed
  - each rendering is checked for physical sense before it is used (a kayaker was drawn holding
    the paddle behind his back)
  - a transparent copy, because recolouring a figure to the canvas hex still shows a faint box
    once a PDF export recompresses it
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "_shared"))
from mpl_style import theme_colors  # noqa: E402

CODEX_MODEL = os.environ.get("CODEX_FIGURE_MODEL", "gpt-6.3-astra")
CODEX_EFFORT = os.environ.get("CODEX_FIGURE_EFFORT", "high")
# Interpreters that have matplotlib + PIL on Jinchi's machines, in order of preference. The first that
# exists and imports both is written into the prompt; CODEX_FIGURE_PYTHON overrides.
PYTHON_CANDIDATES = [
    "~/miniconda3/envs/build-pptx/bin/python",      # teal
    "/tmp/jiwei/cv_env/bin/python",                 # scs, larson (wiped on reboot: see codex_figures.md)
    "~/miniconda3/envs/deepdream/bin/python",       # jkw-m4
]


def find_python() -> str:
    """The interpreter Codex is told to compose with: one that has matplotlib and PIL."""
    env = os.environ.get("CODEX_FIGURE_PYTHON")
    if env:
        return env
    for cand in [*PYTHON_CANDIDATES, sys.executable]:
        path = os.path.expanduser(cand)
        if not os.path.exists(path):
            continue
        try:
            ok = subprocess.run([path, "-c", "import matplotlib, PIL"], capture_output=True, timeout=60).returncode == 0
        except (OSError, subprocess.SubprocessError):
            ok = False
        if ok:
            return path
    sys.exit("no Python with matplotlib and PIL found; set CODEX_FIGURE_PYTHON (see codex_figures.md)")


def log_dir() -> Path:
    env = os.environ.get("CODEX_FIGURE_LOGDIR")
    if env:
        return Path(env)
    scs = Path("/tmp/jiwei/codexlogs")              # where the scs sessions have always written
    return scs if scs.parent.is_dir() else Path.home() / ".cache" / "codex-figure" / "logs"


SIZES = {"slide": (3690, 1620), "grant": (3300, 1500), "grant_tall": (3300, 2100)}

STYLE = """\
STYLE REQUIREMENT (most important): a professional technical schematic in the style of a Nature Methods / Nature
Reviews methods figure or a NeurIPS paper figure 1: clean, flat, precise, textbook-like. Labelled blocks, annotated
arrows, consistent line weights, generous white space, aligned grid. NO decorative icons, metaphors, clip-art, glow
effects or 3D gloss. The image generation tool is used ONLY for concrete technical renderings (e.g. a clean
3D-rendered brain volume, MRI-like slices, a volume cut into a cube grid); everything else (boxes, arrows, network
blocks, equations, plots, labels) is drawn with matplotlib.

USE YOUR IMAGE GENERATION TOOL for those renderings (call it; do not draw them with matplotlib shapes). Ask the image
tool for NO TEXT, letters or numbers, on a plain {bg_word} background ({bg}). Anatomy must be stylised illustration,
not patient data, no faces. LOOK at every rendering before you use it and check that it makes physical sense: how a
tool or object is held, which way a body faces, left and right, what is in front of what. Regenerate any that is
wrong; a labelled figure built on a wrong drawing is wrong. Then assemble the final figure with Python ({python} has
matplotlib + PIL) and add all labels yourself so text is spelled correctly.

Output canvas: exactly {w} x {h} px ({win:.1f} x {hin:.1f} in at 300 dpi), background exactly {bg} edge to edge (no
rectangles of a different shade around the generated art; blend or crop so none shows). Text {ink} main, {muted}
muted. Accent colours in this priority: turquoise #40E0D0, deeppink #FF1493, amber #F0C840 (matplotlib "gold" for
solid fills), blueviolet #8A2BE2. Fonts: Geist Mono for panel headings and labels, Geist for body text:
`import sys; sys.path.insert(0, "{shared}"); from mpl_style import apply_style; apply_style("{theme}")`.
No overall figure title (the slide or caption has one). Panel letters a, b, c ... bold, top-left of each panel.
Smallest text at least 9 pt at {win:.1f} in width. About 2% margin. Plain words; define any term at first use.
Small muted note bottom right: "Illustration, not patient data".

Also write raw/{stem}.csv listing every text label you placed (columns: panel, text). Keep generated art files in
this folder. Do not modify anything outside this folder. Open and check the final PNG before finishing (size,
background colour edge to edge, no overlapping or clipped text, no garbled text in the art, arrows land on their
targets). Then save a copy quantized to 256 colours (PIL, Floyd-Steinberg dither) as {stem}_q.png and check it is
under 1 MB. Reply with only the saved file paths.
"""

ALSO = """ALSO write the same figure in {n} more theme(s), from the SAME art and the SAME layout code, so that only colours
differ and nothing moves by a pixel:
{lines}
For each one remove the art's own background, map ink and tints to that theme's colours, and check that no halo of
the other theme's background is left around the lines. Call `apply_style("<theme>")` for each.
"""


def parse_brief(text: str) -> dict[str, str]:
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^##\s+(Purpose|Facts|Layout)\s*$", line.strip(), re.I)
        if m:
            cur = m.group(1).lower()
            out[cur] = ""
        elif cur:
            out[cur] += line + "\n"
    missing = {"purpose", "facts", "layout"} - out.keys()
    if missing:
        sys.exit(f"brief is missing sections: {sorted(missing)} (need ## Purpose / ## Facts / ## Layout)")
    return {k: v.strip() for k, v in out.items()}


def size_of(s: str) -> tuple[int, int]:
    if s in SIZES:
        return SIZES[s]
    m = re.fullmatch(r"(\d+)x(\d+)", s)
    if not m:
        sys.exit(f"--size must be one of {list(SIZES)} or WxH")
    return int(m.group(1)), int(m.group(2))


def build_prompt(stem: str, brief: dict[str, str], theme: str, w: int, h: int,
                 also: tuple[str, ...] = (), python: str | None = None) -> str:
    T = theme_colors(theme)
    style = STYLE.format(bg=T.canvas, bg_word="dark" if T.on_dark else "light", ink=T.ink_text,
                         muted=T.muted_text, w=w, h=h, win=w / 300, hin=h / 300, theme=T.name, stem=stem,
                         python=python or find_python(), shared=str(HERE.parent / "_shared"))
    extra = ""
    if also:
        lines = []
        for name in also:
            A = theme_colors(name)
            lines.append(f"- {stem}-{A.name}.png: background exactly {A.canvas}, text {A.ink_text} main, "
                         f"{A.muted_text} muted")
        extra = "\n" + ALSO.format(n=len(also), lines="\n".join(lines))
    return (f"Make ONE polished technical figure. Output file: {stem}.png in this folder.\n\n"
            f"Purpose: {brief['purpose']}\n\n{style}{extra}\n"
            f"Facts you may use (do not add other numbers or claims):\n{brief['facts']}\n\n"
            f"Layout:\n{brief['layout']}\n")


def to_transparent(img, bg_hex: str):
    """Return *img* with the background colour *bg_hex* made transparent ("colour to alpha").

    Every pixel gets the opacity its distance from the background needs, and the colour that, laid
    back over that background, reproduces the original. Background pixels become fully clear, ink
    stays solid and tints become thin washes, so on a slide the canvas itself is the figure's
    background and nothing can mismatch after an export. Works for light and dark backgrounds.
    """
    import numpy as np
    from PIL import Image
    c = np.asarray(img.convert("RGB"), dtype=np.float64) / 255.0
    b = np.array([int(bg_hex.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255.0
    with np.errstate(divide="ignore", invalid="ignore"):
        darker = np.where(b > 0, (b - c) / np.where(b > 0, b, 1), 0.0)          # how far below the background
        lighter = np.where(b < 1, (c - b) / np.where(b < 1, 1 - b, 1), 0.0)     # how far above it
    alpha = np.clip(np.maximum(darker, lighter).max(axis=2), 0.0, 1.0)
    safe = np.where(alpha > 0, alpha, 1.0)[..., None]
    colour = np.clip((c - (1.0 - alpha[..., None]) * b) / safe, 0.0, 1.0)
    out = np.dstack([colour, alpha])
    return Image.fromarray(np.rint(out * 255).astype("uint8"), "RGBA")


def launch(out: Path) -> subprocess.Popen:
    log = log_dir()
    log.mkdir(parents=True, exist_ok=True)
    logf = open(log / f"{out.name}.log", "w")
    model = (out / ".model").read_text().strip() if (out / ".model").exists() else CODEX_MODEL
    effort = (out / ".effort").read_text().strip() if (out / ".effort").exists() else CODEX_EFFORT
    cmd = ["codex", "exec", "-m", model, "-c", f"model_reasoning_effort={effort}",
           "--skip-git-repo-check", "--sandbox", "workspace-write", "-C", str(out),
           "Read PROMPT.md in this folder and do exactly what it says."]
    # Run from $HOME: codex's sandbox fails to start with cwd under /tmp (2026-12-07).
    p = subprocess.Popen(cmd, cwd=Path.home(), stdout=logf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         start_new_session=True)
    print(f"launched codex ({model}, {effort}) pid {p.pid}; log {logf.name}")
    return p


def check(out: Path) -> int:
    from PIL import Image
    stem = (out / ".stem").read_text().strip()
    w, h = map(int, (out / ".size").read_text().split("x"))
    themes = (out / ".themes").read_text().split() if (out / ".themes").exists() else []
    mains = [(f"{stem}.png", themes[0] if themes else None)] + [(f"{stem}-{t}.png", t) for t in themes[1:]]
    bad = 0
    for name in [m[0] for m in mains] + [f"{stem}_q.png"]:
        f = out / name
        if not f.exists():
            print(f"MISSING {name}"); bad += 1; continue
        im = Image.open(f)
        ok = im.size == (w, h)
        print(f"{name}: {im.size[0]}x{im.size[1]} {'ok' if ok else f'WANT {w}x{h}'}; {f.stat().st_size / 1e6:.2f} MB")
        bad += not ok
    # transparent copies: the ones to place on slides (see to_transparent)
    for name, theme in mains:
        f = out / name
        if not f.exists():
            continue
        im = Image.open(f).convert("RGB")
        corner = "#%02X%02X%02X" % im.getpixel((2, 2))
        canvas = theme_colors(theme).canvas if theme else corner      # folders made before .themes existed
        if corner.lower() != canvas.lower():
            print(f"{name}: corner is {corner}, theme canvas is {canvas}: background does not match"); bad += 1
        t = f.with_name(f.stem + "_t.png")
        to_transparent(im, canvas).save(t, optimize=True)
        print(f"{t.name}: transparent copy written ({t.stat().st_size / 1e6:.2f} MB)")
    q = out / f"{stem}_q.png"
    if q.exists() and q.stat().st_size >= 1_000_000:
        print("quantized copy >= 1 MB (repo hook limit)"); bad += 1
    for d in (".agents", ".aws", ".codex", ".git"):  # empty dirs the codex sandbox leaves behind
        try:
            (out / d).rmdir()
        except OSError:
            pass
    return bad


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new"); n.add_argument("out"); n.add_argument("--stem", required=True)
    n.add_argument("--brief", required=True); n.add_argument("--theme", default="paper")
    n.add_argument("--also", action="append", default=[], metavar="THEME",
                   help="also write STEM-THEME.png with the identical layout (repeatable), e.g. a dark twin")
    n.add_argument("--size", default="slide"); n.add_argument("--run", action="store_true")
    n.add_argument("--model", default=CODEX_MODEL); n.add_argument("--effort", default=CODEX_EFFORT)
    n.add_argument("--wait", action="store_true")
    r = sub.add_parser("run"); r.add_argument("out"); r.add_argument("--wait", action="store_true")
    c = sub.add_parser("check"); c.add_argument("out")
    t = sub.add_parser("transparent", help="make an existing figure's background transparent")
    t.add_argument("file"); t.add_argument("--bg"); t.add_argument("--theme"); t.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "transparent":
        from PIL import Image
        src = Path(a.file)
        im = Image.open(src).convert("RGB")
        bg = a.bg or (theme_colors(a.theme).canvas if a.theme else "#%02X%02X%02X" % im.getpixel((2, 2)))
        dst = Path(a.out) if a.out else src.with_name(src.stem + "_t.png")
        to_transparent(im, bg).save(dst, optimize=True)
        print(f"{dst}: background {bg} made transparent")
        return
    out = Path(a.out).resolve()
    if a.cmd == "new":
        out.mkdir(parents=True, exist_ok=True)
        w, h = size_of(a.size)
        (out / "PROMPT.md").write_text(build_prompt(a.stem, parse_brief(Path(a.brief).read_text()), a.theme, w, h,
                                                    also=tuple(a.also)))
        (out / ".stem").write_text(a.stem); (out / ".size").write_text(f"{w}x{h}")
        (out / ".themes").write_text(" ".join([theme_colors(a.theme).name, *[theme_colors(x).name for x in a.also]]))
        (out / ".model").write_text(a.model); (out / ".effort").write_text(a.effort)
        print(f"wrote {out / 'PROMPT.md'}")
        if not a.run:
            return
    if a.cmd in ("new", "run"):
        p = launch(out)
        if a.wait:
            p.wait()
            time.sleep(2)
            sys.exit(check(out))
        return
    sys.exit(check(out))


if __name__ == "__main__":
    main()
