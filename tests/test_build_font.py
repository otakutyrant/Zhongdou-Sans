# pyright: basic, reportAttributeAccessIssue=false
"""Regression coverage for the final Zhongdou font surface."""

from pathlib import Path

import pytest
from fontTools.ttLib import TTFont

from tools import build_font as font_builder
from tools.build_font import CORE_LAYOUT_FEATURES, REMOVED_CODEPOINTS


def test_built_font_keeps_only_the_intended_surface(built_font_path: Path) -> None:
    """Verify names, characters, metrics, and OpenType features together."""
    font = TTFont(built_font_path)
    encoded = {
        codepoint for table in font["cmap"].tables if table.isUnicode() for codepoint in table.cmap
    }
    features = {record.FeatureTag for record in font["GSUB"].table.FeatureList.FeatureRecord}
    families = {record.toUnicode() for record in font["name"].names if record.nameID == 16}

    assert 0x22EF in encoded
    assert encoded.isdisjoint(REMOVED_CODEPOINTS)
    assert features == set(CORE_LAYOUT_FEATURES)
    assert "GPOS" not in font
    assert families == {"Zhongdou Sans"}
    assert font["OS/2"].sTypoAscender == 965
    assert font["OS/2"].sTypoDescender == -285
    assert font["hhea"].lineGap == 70


def test_removed_characters_leave_no_glyph_outlines(built_font_path: Path) -> None:
    """Reject residual outlines of removed characters, including variation glyphs."""
    source_path = Path(__file__).resolve().parents[1] / "fonts/variable/ZhudouSansVF.ttf"
    with TTFont(source_path) as source, TTFont(built_font_path) as built:
        source_cmap = source.getBestCmap()
        assert source_cmap is not None
        removed_glyphs = {source_cmap[codepoint] for codepoint in REMOVED_CODEPOINTS}
        removed_glyphs.update(
            glyph
            for table in source["cmap"].tables
            if table.format == 14
            for records in table.uvsDict.values()
            for codepoint, glyph in records
            if codepoint in REMOVED_CODEPOINTS and glyph is not None
        )

        residual_glyphs = removed_glyphs.intersection(built.getGlyphOrder())
        assert not residual_glyphs, sorted(residual_glyphs)


def test_float_iup_deltas_preserve_the_serialized_font(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, built_font_path: Path
) -> None:
    """Keep identical font bytes when the IUP backend returns float coordinates."""
    native_iup = font_builder.iup_delta

    def _float_deltas(*arguments):
        return [(float(x), float(y)) for x, y in native_iup(*arguments)]

    monkeypatch.setattr(font_builder, "iup_delta", _float_deltas)
    source = Path(__file__).resolve().parents[1] / "fonts/variable/ZhudouSansVF.ttf"
    output = tmp_path / "float-deltas.ttf"
    font_builder.build_font(source, output)
    assert output.read_bytes() == built_font_path.read_bytes()
