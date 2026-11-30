"""Eine Masskette als Liste von Rundstäben planen (Masslinie, Hilfslinien, Endmarken, Ziffern).

Reines Python ohne Cadwork. automation/builder.py setzt die Stäbe danach in Cadwork um.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from shb_fabrication.core import vec
from shb_fabrication.core.glyphs import GlyphStyle, strokes_for_text, text_width
from shb_fabrication.core.vec import Vec

MERGE_TOLERANCE = 0.5  # mm: Punkte näher als das gelten als derselbe Messpunkt


@dataclass(frozen=True)
class DimensionStyle:
    line_diameter: float = 4.0
    extension_diameter: float = 2.0
    tick_diameter: float = 4.0
    digit_diameter: float = 4.0
    tick_length: float = 30.0
    extension_overshoot: float = 20.0
    text_gap: float = 20.0            # Abstand Masslinie -> Unterkante Ziffern
    glyphs: GlyphStyle = field(default_factory=GlyphStyle)


@dataclass(frozen=True)
class DimensionChain:
    """Masskette: Punkte werden entlang `direction` gemessen.

    `offset` verschiebt die Masslinie vom ersten Punkt weg (senkrecht zu `direction`).
    `normal` ist die Blickrichtung zum Betrachter; die Ziffern liegen in der Ebene ⟂ normal
    und sind lesbar, wenn `direction` für den Betrachter nach rechts zeigt.
    """

    points: tuple[Vec, ...]
    direction: Vec
    normal: Vec
    offset: Vec
    rule: str = ""


@dataclass(frozen=True)
class Rod:
    start: Vec
    end: Vec
    diameter: float
    role: str  # line | extension | tick | digit

    @property
    def length(self) -> float:
        return vec.length(vec.sub(self.end, self.start))


def stations(chain: DimensionChain) -> list[float]:
    """Sortierte, zusammengelegte Positionen der Punkte entlang der Messrichtung."""
    d = vec.unit(chain.direction)
    base = chain.points[0]
    values = sorted(vec.dot(vec.sub(p, base), d) for p in chain.points)
    merged: list[float] = []
    for value in values:
        if not merged or value - merged[-1] > MERGE_TOLERANCE:
            merged.append(value)
    return merged


def segment_values(chain: DimensionChain) -> list[int]:
    s = stations(chain)
    return [round(b - a) for a, b in zip(s, s[1:])]


def build_rods(chain: DimensionChain, style: DimensionStyle | None = None) -> list[Rod]:
    style = style or DimensionStyle()
    if len(chain.points) < 2:
        return []
    d = vec.unit(chain.direction)
    n = vec.unit(vec.reject(chain.normal, d))
    offset = vec.reject(chain.offset, d)
    offset = vec.reject(offset, n)
    if vec.length(offset) < 1e-6:
        raise ValueError("offset muss einen Anteil senkrecht zur Messrichtung in der Ebene haben")
    s_dir = vec.unit(offset)  # zeigt von der Geometrie zur Masslinie
    base_point = chain.points[0]
    line_origin = vec.add(base_point, offset)

    positions = stations(chain)
    if len(positions) < 2:
        return []

    def on_line(t: float) -> Vec:
        return vec.add(line_origin, vec.scale(d, t))

    rods: list[Rod] = [Rod(on_line(positions[0]), on_line(positions[-1]), style.line_diameter, "line")]

    # Hilfslinien: vom Messpunkt (in die Massebene geschoben) bis kurz über die Masslinie
    for point in chain.points:
        t = vec.dot(vec.sub(point, base_point), d)
        foot = vec.sub(point, vec.scale(n, vec.dot(vec.sub(point, line_origin), n)))
        target = on_line(t)
        span = vec.sub(target, foot)
        if vec.length(span) < 1e-6:
            continue
        end = vec.add(target, vec.scale(vec.unit(span), style.extension_overshoot))
        rods.append(Rod(foot, end, style.extension_diameter, "extension"))

    # Endmarken: Schrägstrich 45° an jeder Station
    tick_dir = vec.unit(vec.add(d, s_dir))
    half = style.tick_length / 2.0
    for t in positions:
        center = on_line(t)
        rods.append(Rod(vec.sub(center, vec.scale(tick_dir, half)),
                        vec.add(center, vec.scale(tick_dir, half)), style.tick_diameter, "tick"))

    # Ziffern: mittig an jedem Abschnitt auf der Seite weg von der Geometrie.
    # Leserichtung d, "oben" der Schrift = n × d, damit d × oben = n (zum Betrachter).
    text_up = vec.cross(n, d)
    away = 1.0 if vec.dot(s_dir, text_up) >= 0 else -1.0
    for a, b in zip(positions, positions[1:]):
        text = str(round(b - a))
        width = text_width(text, style.glyphs)
        u_start = (a + b) / 2.0 - width / 2.0
        lift = style.text_gap if away > 0 else -(style.text_gap + style.glyphs.height)
        origin = vec.add(on_line(u_start), vec.scale(text_up, lift))
        for (u0, v0), (u1, v1) in strokes_for_text(text, style.glyphs):
            p0 = vec.add(origin, vec.add(vec.scale(d, u0), vec.scale(text_up, v0)))
            p1 = vec.add(origin, vec.add(vec.scale(d, u1), vec.scale(text_up, v1)))
            rods.append(Rod(p0, p1, style.digit_diameter, "digit"))

    return rods


def reading_direction(direction: Vec, normal: Vec, up_hint: Vec = (0.0, 0.0, 1.0)) -> Vec:
    """Messrichtung so umdrehen, dass die Ziffern für einen Betrachter entlang -normal lesbar sind.

    Lesbar heisst: (direction × up_in_plane) zeigt zum Betrachter (= +normal) und bei
    senkrechter Messrichtung zeigt die Leserichtung nach oben.
    """
    d = vec.unit(direction)
    n = vec.unit(normal)
    right = vec.cross(up_hint, n)
    if vec.length(right) < 1e-6:  # Draufsicht: Welt-Y als oben
        right = vec.cross((0.0, 1.0, 0.0), n)
    right = vec.unit(right)
    value = vec.dot(d, right)
    if abs(value) < 1e-6:
        return d if vec.dot(d, up_hint) >= 0 else vec.scale(d, -1.0)
    return d if value > 0 else vec.scale(d, -1.0)


def angle_between(a: Vec, b: Vec) -> float:
    return math.degrees(math.acos(max(-1.0, min(1.0, vec.dot(vec.unit(a), vec.unit(b))))))
