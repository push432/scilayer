"""Tests for inline scientific rich-text parsing."""

from scilayer.rich_text import parse_rich_text, parse_rich_text_line, strip_markup


def test_sub_and_super_braced_and_short():
    spans = parse_rich_text_line("H^{+} + F_{0}–F_{1} → CO_2")
    assert [(s.text, s.script) for s in spans] == [
        ("H", "normal"),
        ("+", "super"),
        (" + F", "normal"),
        ("0", "sub"),
        ("–F", "normal"),
        ("1", "sub"),
        (" → CO", "normal"),
        ("2", "sub"),
    ]


def test_bold_italic_and_escape():
    spans = parse_rich_text_line("**ATP** *in vitro* \\*ok\\*")
    assert any(s.text == "ATP" and s.bold for s in spans)
    assert any(s.text == "in vitro" and s.italic for s in spans)
    assert strip_markup("**H^{+}** + CO_{2}") == "H+ + CO2"
    assert len(parse_rich_text("Line 1\nLine 2")) == 2
