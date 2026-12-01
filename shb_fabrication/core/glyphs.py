"""Ziffern als Striche (7-Segment), damit Masszahlen als echte Geometrie exportiert werden.

Der Exporttest vom 30.11.2026 hat gezeigt: cadwork-Masse und Textobjekte kommen in WebGL
und GLB nicht an, dünne Rundstäbe schon. Deshalb wird jede Ziffer aus Stäben gebaut.

Koordinaten einer Zelle: u nach rechts (0 .. Breite), v nach oben (0 .. Höhe).
"""

from __future__ import annotations

from dataclasses import dataclass

Stroke2D = tuple[tuple[float, float], tuple[float, float]]

# Segmente:  a oben, b rechts oben, c rechts unten, d unten, e links unten, f links oben, g Mitte
SEGMENTS_BY_CHAR: dict[str, str] = {
    "0": "abcdef",
    "1": "bc",
    "2": "abged",
    "3": "abgcd",
    "4": "fgbc",
    "5": "afgcd",
    "6": "afgedc",
    "7": "abc",
    "8": "abcdefg",
    "9": "abcdfg",
    "-": "g",
}

WIDTH_RATIO = 0.55   # Zellbreite / Zellhöhe
GAP_RATIO = 0.25     # Abstand zwischen Zellen / Zellhöhe


@dataclass(frozen=True)
class GlyphStyle:
    height: float = 60.0   # mm

    @property
    def width(self) -> float:
        return self.height * WIDTH_RATIO

    @property
    def gap(self) -> float:
        return self.height * GAP_RATIO


def _segment(name: str, w: float, h: float) -> Stroke2D:
    m = h / 2.0
    return {
        "a": ((0.0, h), (w, h)),
        "b": ((w, m), (w, h)),
        "c": ((w, 0.0), (w, m)),
        "d": ((0.0, 0.0), (w, 0.0)),
        "e": ((0.0, 0.0), (0.0, m)),
        "f": ((0.0, m), (0.0, h)),
        "g": ((0.0, m), (w, m)),
    }[name]


def text_width(text: str, style: GlyphStyle) -> float:
    if not text:
        return 0.0
    return len(text) * style.width + (len(text) - 1) * style.gap


def strokes_for_text(text: str, style: GlyphStyle) -> list[Stroke2D]:
    """Striche für einen Text, linke untere Ecke der ersten Zelle bei (0, 0)."""
    strokes: list[Stroke2D] = []
    for index, char in enumerate(text):
        if char not in SEGMENTS_BY_CHAR:
            raise ValueError(f"Zeichen {char!r} kann nicht als Strich-Ziffer dargestellt werden")
        offset = index * (style.width + style.gap)
        for name in SEGMENTS_BY_CHAR[char]:
            (u0, v0), (u1, v1) = _segment(name, style.width, style.height)
            strokes.append(((u0 + offset, v0), (u1 + offset, v1)))
    return strokes
