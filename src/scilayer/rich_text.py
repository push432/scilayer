"""Inline scientific rich-text parser -> structured runs for preview and live PPTX OOXML."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ScriptKind = Literal["normal", "sub", "super"]


@dataclass(frozen=True)
class TextSpan:
    text: str
    bold: bool = False
    italic: bool = False
    script: ScriptKind = "normal"


def parse_rich_text_line(
    line: str,
    base_bold: bool = False,
    base_italic: bool = False,
) -> list[TextSpan]:
    """Parse lightweight scientific markup into editable rich-text spans.

    Supported syntax:
      - `**bold**`
      - `*italic*`
      - `^{super}` or `^x` (single token like `+`, `-`, `2`)
      - `_{sub}` or `_x` (single digit/char like `2`, `0`)
      - `\\` escapes the next special char
    """
    spans: list[TextSpan] = []
    buf: list[str] = []
    bold = base_bold
    italic = base_italic
    n = len(line)
    i = 0

    def flush(script: ScriptKind = "normal") -> None:
        if buf:
            spans.append(TextSpan("".join(buf), bold=bold, italic=italic, script=script))
            buf.clear()

    while i < n:
        ch = line[i]
        if ch == "\\" and i + 1 < n:
            buf.append(line[i + 1])
            i += 2
            continue
        if ch == "*" and i + 1 < n and line[i + 1] == "*":
            flush()
            bold = not bold
            i += 2
            continue
        if ch == "*":
            flush()
            italic = not italic
            i += 1
            continue
        if ch in ("^", "_") and i + 1 < n:
            script_kind: ScriptKind = "super" if ch == "^" else "sub"
            next_ch = line[i + 1]
            if next_ch == "{":
                end = line.find("}", i + 2)
                if end != -1:
                    flush()
                    spans.append(
                        TextSpan(
                            line[i + 2 : end],
                            bold=bold,
                            italic=italic,
                            script=script_kind,
                        )
                    )
                    i = end + 1
                    continue
            elif next_ch.isalnum() or next_ch in ("+", "-", "−"):
                flush()
                spans.append(
                    TextSpan(next_ch, bold=bold, italic=italic, script=script_kind)
                )
                i += 2
                continue
        buf.append(ch)
        i += 1

    flush()
    return spans or [TextSpan("", bold=base_bold, italic=base_italic)]


def parse_rich_text(
    text: str,
    base_bold: bool = False,
    base_italic: bool = False,
) -> list[list[TextSpan]]:
    """Parse multi-line text into paragraphs of TextSpans."""
    return [
        parse_rich_text_line(line, base_bold=base_bold, base_italic=base_italic)
        for line in text.split("\n")
    ]


def strip_markup(text: str) -> str:
    """Return plain flattened string without markup tokens."""
    lines = parse_rich_text(text)
    return "\n".join("".join(span.text for span in line) for line in lines)
