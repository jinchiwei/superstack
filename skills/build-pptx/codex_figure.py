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
  codex_figure.py new  OUT_DIR --stem NAME --brief brief.md [--theme paper] [--size slide|grant|WxH] [--run] [--wait]
  codex_figure.py run  OUT_DIR [--wait]
  codex_figure.py check OUT_DIR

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

CODEX_MODEL = os.environ.get("CODEX_FIGURE_MODEL", "gpt-6.2-astra")
CODEX_EFFORT = os.environ.get("CODEX_FIGURE_EFFORT", "high")
PYTHON = os.environ.get("CODEX_FIGURE_PYTHON", "/tmp/jiwei/cv_env/bin/python")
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
not patient data, no faces. Then assemble the final figure with Python ({python} has matplotlib + PIL) and add all
labels yourself so text is spelled correctly.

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


def build_prompt(stem: str, brief: dict[str, str], theme: str, w: int, h: int) -> str:
    T = theme_colors(theme)
    style = STYLE.format(bg=T.canvas, bg_word="dark" if T.on_dark else "light", ink=T.ink_text,
                         muted=T.muted_text, w=w, h=h, win=w / 300, hin=h / 300, theme=T.name, stem=stem,
                         python=PYTHON, shared=str(HERE.parent / "_shared"))
    return (f"Make ONE polished technical figure. Output file: {stem}.png in this folder.\n\n"
            f"Purpose: {brief['purpose']}\n\n{style}\n"
            f"Facts you may use (do not add other numbers or claims):\n{brief['facts']}\n\n"
            f"Layout:\n{brief['layout']}\n")


def launch(out: Path) -> subprocess.Popen:
    log = Path(os.environ.get("CODEX_FIGURE_LOGDIR", "/tmp/jiwei/codexlogs"))
    log.mkdir(parents=True, exist_ok=True)
    logf = open(log / f"{out.name}.log", "w")
    cmd = ["codex", "exec", "-m", CODEX_MODEL, "-c", f"model_reasoning_effort={CODEX_EFFORT}",
           "--skip-git-repo-check", "--sandbox", "workspace-write", "-C", str(out),
           "Read PROMPT.md in this folder and do exactly what it says."]
    # Run from $HOME: codex's sandbox fails to start with cwd under /tmp (2026-12-07).
    p = subprocess.Popen(cmd, cwd=Path.home(), stdout=logf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         start_new_session=True)
    print(f"launched codex pid {p.pid}; log {logf.name}")
    return p


def check(out: Path) -> int:
    from PIL import Image
    stem = (out / ".stem").read_text().strip()
    w, h = map(int, (out / ".size").read_text().split("x"))
    bad = 0
    for name in (f"{stem}.png", f"{stem}_q.png"):
        f = out / name
        if not f.exists():
            print(f"MISSING {name}"); bad += 1; continue
        im = Image.open(f)
        ok = im.size == (w, h)
        print(f"{name}: {im.size[0]}x{im.size[1]} {'ok' if ok else f'WANT {w}x{h}'}; {f.stat().st_size / 1e6:.2f} MB")
        bad += not ok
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
    n.add_argument("--size", default="slide"); n.add_argument("--run", action="store_true")
    n.add_argument("--wait", action="store_true")
    r = sub.add_parser("run"); r.add_argument("out"); r.add_argument("--wait", action="store_true")
    c = sub.add_parser("check"); c.add_argument("out")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if a.cmd == "new":
        out.mkdir(parents=True, exist_ok=True)
        w, h = size_of(a.size)
        (out / "PROMPT.md").write_text(build_prompt(a.stem, parse_brief(Path(a.brief).read_text()), a.theme, w, h))
        (out / ".stem").write_text(a.stem); (out / ".size").write_text(f"{w}x{h}")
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
