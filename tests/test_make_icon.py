"""The plugin icon: the shipped PNG and its generator (make_icon.py)."""

import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ICON = ROOT / "readingprogress" / "images" / "icon.png"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
RGBA = 6


def _header(path):
    """``(width, height, color_type)`` read from the IHDR chunk."""
    data = Path(path).read_bytes()
    assert data[:8] == PNG_MAGIC
    width, height, _depth, color_type = struct.unpack(">IIBB", data[16:26])
    return width, height, color_type


def test_the_shipped_icon_is_a_256_pixel_png_with_alpha():
    assert _header(ICON) == (256, 256, RGBA)


def test_the_generator_writes_the_same_kind_of_icon(tmp_path):
    pytest.importorskip("matplotlib")
    script = tmp_path / "make_icon.py"
    shutil.copy(ROOT / "make_icon.py", script)
    result = subprocess.run([sys.executable, str(script)], cwd=tmp_path,
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    output = tmp_path / "readingprogress" / "images" / "icon.png"
    assert _header(output) == (256, 256, RGBA)
    assert "Icon written" in result.stdout
    assert str(ROOT) not in result.stdout       # did not touch the real icon
