"""Kleine Vektorrechnung auf Tupeln (x, y, z) in mm, ohne Cadwork."""

from __future__ import annotations

import math

Vec = tuple[float, float, float]


def add(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def scale(a: Vec, f: float) -> Vec:
    return (a[0] * f, a[1] * f, a[2] * f)


def dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Vec, b: Vec) -> Vec:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def length(a: Vec) -> float:
    return math.sqrt(dot(a, a))


def unit(a: Vec) -> Vec:
    n = length(a)
    if n < 1e-9:
        raise ValueError("Nullvektor kann nicht normiert werden")
    return scale(a, 1.0 / n)


def reject(a: Vec, axis: Vec) -> Vec:
    """Anteil von a senkrecht zur (normierten) Achse."""
    return sub(a, scale(axis, dot(a, axis)))


def close(a: Vec, b: Vec, tol: float = 1e-6) -> bool:
    return length(sub(a, b)) <= tol
