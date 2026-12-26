"""codex_figure.py: prompt building, the transparent copy, and finding a Python (no Codex is run)."""
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import codex_figure as cf  # noqa: E402

BRIEF = {"purpose": "Explain X.", "facts": "- 86M parameters", "layout": "a. one panel"}


def test_default_model_is_gpt_63_astra_high():
    assert cf.CODEX_MODEL == "gpt-6.3-astra" or "CODEX_FIGURE_MODEL" in cf.os.environ
    assert cf.CODEX_EFFORT == "high" or "CODEX_FIGURE_EFFORT" in cf.os.environ


def test_prompt_carries_theme_canvas_python_and_checks():
    p = cf.build_prompt("fig", BRIEF, "bone", 3690, 1620, python="/x/python")
    assert "#F6F4EE" in p                       # the bone canvas
    assert "/x/python has" in p
    assert "makes physical sense" in p          # look at every rendering before using it
    assert "Illustration, not patient data" in p
    assert "- 86M parameters" in p and "a. one panel" in p
    assert "ALSO write" not in p


def test_also_adds_a_second_theme_with_identical_layout():
    p = cf.build_prompt("fig", BRIEF, "paper", 3300, 1500, also=("midnight",), python="/x/python")
    assert "fig-midnight.png" in p and "#14141C" in p
    assert "nothing moves by a pixel" in p


def test_parse_brief_requires_three_sections():
    with pytest.raises(SystemExit):
        cf.parse_brief("## Purpose\nx\n## Facts\n- y\n")
    b = cf.parse_brief("## Purpose\nx\n## Facts\n- y\n## Layout\na. z\n")
    assert b == {"purpose": "x", "facts": "- y", "layout": "a. z"}


@pytest.mark.parametrize("bg", ["#FFFFFF", "#F6F4EE", "#14141C"])
def test_transparent_copy_reproduces_the_figure_over_its_background(bg):
    rgb = tuple(int(bg[i:i + 2], 16) for i in (1, 3, 5))
    im = Image.new("RGB", (40, 30), rgb)
    px = im.load()
    ink = (22, 21, 14) if sum(rgb) > 380 else (241, 245, 249)     # dark ink on light, light ink on dark
    for x in range(5, 15):
        for y in range(5, 15):
            px[x, y] = ink
    for x in range(20, 35):
        for y in range(10, 25):
            px[x, y] = (64, 224, 208)           # a brand tint
    px[38, 28] = (128, 128, 128)
    t = cf.to_transparent(im, bg)
    a = np.asarray(t).astype(float)
    assert t.mode == "RGBA"
    assert a[0, 0, 3] == 0                       # background fully clear
    assert a[10, 10, 3] > 200                    # ink close to solid
    back = a[..., :3] * (a[..., 3:] / 255.0) + np.array(rgb) * (1 - a[..., 3:] / 255.0)
    assert np.abs(back - np.asarray(im).astype(float)).max() <= 2.0   # laid back over the canvas, it is the original


def test_transparent_command_writes_a_t_copy(tmp_path, monkeypatch):
    src = tmp_path / "fig.png"
    Image.new("RGB", (8, 8), (255, 255, 255)).save(src)
    monkeypatch.setattr(sys, "argv", ["codex_figure.py", "transparent", str(src)])
    cf.main()
    out = Image.open(tmp_path / "fig_t.png")
    assert out.mode == "RGBA" and out.getpixel((1, 1))[3] == 0


def test_check_writes_transparent_copies_and_flags_a_wrong_background(tmp_path, capsys):
    out = tmp_path / "f"
    out.mkdir()
    (out / ".stem").write_text("fig"); (out / ".size").write_text("20x10"); (out / ".themes").write_text("bone midnight")
    Image.new("RGB", (20, 10), (246, 244, 238)).save(out / "fig.png")
    Image.new("RGB", (20, 10), (246, 244, 238)).save(out / "fig_q.png")
    Image.new("RGB", (20, 10), (255, 255, 255)).save(out / "fig-midnight.png")     # wrong: should be #14141C
    bad = cf.check(out)
    assert (out / "fig_t.png").exists() and (out / "fig-midnight_t.png").exists()
    assert bad == 1 and "background does not match" in capsys.readouterr().out


def test_find_python_honours_the_override(monkeypatch):
    monkeypatch.setenv("CODEX_FIGURE_PYTHON", "/some/python")
    assert cf.find_python() == "/some/python"
    monkeypatch.delenv("CODEX_FIGURE_PYTHON")
    assert Path(cf.find_python()).exists()       # this interpreter, or a known environment
