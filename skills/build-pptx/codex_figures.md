# Codex textbook figures for intro and methods slides

**Default for research decks (Jinchi, 2026-12-10):** every intro or methods slide that explains *how something works*
gets a textbook-style technical figure generated with Codex. Examples: the pipeline, a model or architecture, a
training objective, the evaluation protocol, or a proposed system. Results slides still use matplotlib data figures
built from saved raw data (see `results_figures.md`); Codex never draws data.

## What "textbook style" means

These rules come from Jinchi's feedback on 2026-12-07 and 2026-12-09. Figures that followed them were well received
(the NeuroNetwork grant figures for Andreas); figures that broke them were rejected as "random visualizations".
- **Style:** a Nature Methods / NeurIPS figure-1 schematic. Labelled blocks, annotated arrows, equations, small
  plotted curves with axes, and panel letters a, b, c.
- **Image tool:** used only for concrete renderings, such as a 3D brain volume, MRI-like slices or a volume cut into
  cubes. It is always asked for **no text**.
- **Labels:** every label, box and arrow is drawn by matplotlib, so the spelling is correct.
- **Not allowed:** icons, metaphors (shields, roads, stations), clip-art, glow or gloss.
- **Canvas:** exact theme canvas colour edge to edge, the brand palette, and Geist / Geist Mono.
- **Facts:** only the facts given in the brief. Mark proposed parts with dashed outlines and a legend
  ("solid = built and tested, dashed = proposed").
- **Privacy:** prompts go to OpenAI, so they are conceptual only. No PHI, patient images or report text. Every
  figure carries "Illustration, not patient data".

## How to make one

Write a brief with three headed sections:

```markdown
## Purpose
How masked-autoencoder pretraining works on 3D brain MRI, for clinicians and imaging scientists.
## Facts
- Each series is resampled to 1.5 mm voxels and cut into 15 mm cubes (10 x 10 x 10 voxels).
- 75% of cubes are hidden; the ViT-B encoder (86M parameters) sees the visible 25%.
## Layout
a. "Tokenise": rendered volume cut into cubes; inset of one cube.
b. "Mask 75%": ...
```

Then run:

```bash
PY=/tmp/jiwei/cv_env/bin/python
$PY ~/arcadia/superstack/skills/build-pptx/codex_figure.py new figures/codex_mae \
    --stem mae_mechanism --brief brief.md --theme paper --size slide --run      # add --wait to block
$PY ~/arcadia/superstack/skills/build-pptx/codex_figure.py check figures/codex_mae
```

- `--theme` must be the deck's theme (`paper`, `bone`, `slate`, `midnight`, `forest`), so the background matches the
  slide exactly.
- `--size`:
  - `slide` = 3690x1620, a 12.3 x 5.4 in full-width slide figure;
  - `grant` = 3300x1500;
  - `grant_tall` = 3300x2100;
  - or `WxH`.
- Output: `STEM.png` (full resolution), `STEM_q.png` (256 colours, under 1 MB: commit this one), `raw/STEM.csv`
  (every label), `PROMPT.md` (regenerates it), and the generated art.
- Each figure takes about 4–8 min. Two or three can run in parallel; give each its own folder.
- Codex keeps polishing for about a minute after `STEM_q.png` first appears. Wait for `check` to pass, or for the
  log to show "tokens used", before using the file.
- Always open the result and look at it. Fix overlaps by editing the brief and re-running, not by hand.

## Gotchas

- Run Codex from a folder under home with the default `~/.codex`. With its working directory under `/tmp`, the
  sandbox fails to start. The script handles this.
- `/tmp/jiwei/cv_env` disappears on reboot. Rebuild it with:
  `UV_CACHE_DIR=/tmp/jiwei/uvcache UV_LINK_MODE=copy uv venv /tmp/jiwei/cv_env` plus
  `uv pip install matplotlib pillow numpy pandas python-pptx scipy lxml pyarrow`.
- If you watch the run with `pgrep -f "codex exec"`, the pattern also matches the watcher's own shell, so the count
  never reaches zero. Watch the log file instead.
- The sandbox leaves empty `.agents/ .aws/ .codex/ .git/` folders in the output folder. `check` removes them, so they
  never confuse git.

Reference examples (prompts plus outputs): the neuronetwork repo folders `results/20261209_grant_figures/codex_*/`
and `results/20261210_pedro_fm/codex_*/`.
