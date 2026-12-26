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

Then run it with any Python that has matplotlib and Pillow (teal: `~/miniconda3/envs/build-pptx/bin/python`;
scs and larson: `/tmp/jiwei/cv_env/bin/python`; jkw-m4: `~/miniconda3/envs/deepdream/bin/python`):

```bash
TOOL=~/.claude/skills/build-pptx/codex_figure.py     # or the superstack checkout
$PY $TOOL new figures/codex_mae --stem mae_mechanism --brief brief.md --theme paper --size slide --run   # add --wait to block
$PY $TOOL check figures/codex_mae
```

- **Where it runs:** on the machine you are on. It needs `codex` installed and signed in there
  (`codex login status`); teal, scs and jkw-m4 all are. The tool finds a Python with matplotlib and Pillow
  and writes its path into the prompt; set `CODEX_FIGURE_PYTHON` to choose one.
- **Model:** GPT-6.3-Astra at high effort. Change it per figure with `--model` / `--effort`, or for a
  session with `CODEX_FIGURE_MODEL` / `CODEX_FIGURE_EFFORT`.

- `--theme` must be the deck's theme (`paper`, `bone`, `slate`, `midnight`, `forest`), so the background matches the
  slide exactly.
- `--size`:
  - `slide` = 3690x1620, a 12.3 x 5.4 in full-width slide figure;
  - `grant` = 3300x1500;
  - `grant_tall` = 3300x2100;
  - or `WxH`.
- `--also THEME` (repeatable) adds `STEM-THEME.png`: the same figure in another theme, from the same art and
  layout, so the two line up exactly. Use it for a light and dark pair, for example a blog figure that
  follows the site theme (`--theme paper --also midnight`).
- Output: `STEM.png` (full resolution, on the theme canvas), `STEM_t.png` (the same with the canvas made
  transparent, written by `check`), `STEM_q.png` (256 colours, under 1 MB: commit this one), `raw/STEM.csv`
  (every label), `PROMPT.md` (regenerates it), and the generated art.
- **On a slide, place `STEM_t.png`.** With no background of its own, the figure sits on the slide's canvas
  and nothing can mismatch. `STEM.png` matches the canvas hex exactly, but a PDF export or a viewer's
  rescaling can shift a flat background by a shade, which shows as a faint box (see `bespoke_design.md`).
  In a document on a white page, use `STEM.png`.
- `codex_figure.py transparent FILE.png [--theme THEME | --bg HEX]` makes the same transparent copy of any
  existing figure. It is how a white-background figure moves onto a bone or paper deck without redrawing.
- Each figure takes about 4–8 min. Two or three can run in parallel; give each its own folder.
- Codex keeps polishing for about a minute after `STEM_q.png` first appears. Wait for `check` to pass, or for the
  log to show "tokens used", before using the file.
- Always open the result and look at it. Fix overlaps by editing the brief and re-running, not by hand.
- **Check the drawings, not only the text.** The labels are typeset, so they are right; the art is generated,
  so it can be wrong in ways a spell-check never finds. A kayak figure showed the paddler holding the paddle
  behind his back (2026-12-17). Ask of every rendering: is the object held and oriented the way it really is,
  is left left, is the thing in front actually in front? The prompt tells Codex to check this too.
- **Facts must say what each number counts.** One figure said "pretrained on 418,000 exams"; that was the
  archive size, and training used 21,000.

## When a different build fits better

The tool has Codex draw labels with matplotlib on the theme canvas. Two variations have worked when a
figure needed them; both keep the rule that the image tool never writes text:
- **Typeset with Pillow instead** when the figure is mostly text in fixed positions (the "Finishing the
  rotation" blog figure): give Codex exact strings, sizes in pixels and font files, and ask for a
  `compose.py` it can re-run. Editing a caption later is then a one-line change and a re-run, with no
  image generation.
- **Draw the result charts yourself.** Codex is for the schematic; numbers come from saved data through
  matplotlib (`results_figures.md`).

## Gotchas

- `codex exec` takes its prompt before any `-i image` arguments: `-i` swallows what follows it.
- Text the fonts lack: Geist has no Greek letters, so "ε" or "κ" falls back to another face. Write "APOE4"
  and "kappa", or accept the fallback knowingly.

- Run Codex from a folder under home with the default `~/.codex`. With its working directory under `/tmp`, the
  sandbox fails to start. The script handles this.
- `/tmp/jiwei/cv_env` disappears on reboot. Rebuild it with:
  `UV_CACHE_DIR=/tmp/jiwei/uvcache UV_LINK_MODE=copy uv venv /tmp/jiwei/cv_env` plus
  `uv pip install matplotlib pillow numpy pandas python-pptx scipy lxml pyarrow`.
- If you watch the run with `pgrep -f "codex exec"`, the pattern also matches the watcher's own shell, so the count
  never reaches zero. Watch the log file instead.
- The sandbox leaves empty `.agents/ .aws/ .codex/ .git/` folders in the output folder. `check` removes them, so they
  never confuse git.

Reference examples (prompts plus outputs): the neuronetwork repo folders `results/20261209_grant_figures/codex_*/`,
`results/20261210_pedro_fm/codex_*/` and `results/20261223_yokoyama_eoy_update/` (two background figures on a
bone deck, placed transparent; briefs in `codex/`).
