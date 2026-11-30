"""Geplante Rundstäbe in Cadwork erzeugen, stempeln und wieder löschen.

Stempel: Name = MARK_NAME, Gruppe = Baugruppe, Untergruppe = Bauschritt.
Gelöscht werden nur Elemente mit genau diesem Namen (wie Dfab: nur eigene Auto-Masse).
"""

from __future__ import annotations

from shb_fabrication.core import vec
from shb_fabrication.core.dimension_geometry import Rod

MARK_NAME = "SHB_3D_MASS"
MIN_ROD_LENGTH = 0.5  # mm


def _orientation_point(start, end):
    """Dritter Punkt für create_circular_beam_points (beliebig ⟂ zur Achse)."""
    axis = vec.unit(vec.sub(end, start))
    helper = (0.0, 0.0, 1.0) if abs(axis[2]) < 0.9 else (1.0, 0.0, 0.0)
    return vec.add(start, vec.unit(vec.cross(axis, helper)))


def create_rods(rods: list[Rod], assembly_key: str, step_name: str) -> list[int]:
    import attribute_controller as ac
    import cadwork
    import element_controller as ec

    def pt(v):
        return cadwork.point_3d(*v)

    ids: list[int] = []
    for rod in rods:
        if rod.length < MIN_ROD_LENGTH:
            continue
        ids.append(ec.create_circular_beam_points(
            rod.diameter, pt(rod.start), pt(rod.end), pt(_orientation_point(rod.start, rod.end))))
    if ids:
        ac.set_name(ids, MARK_NAME)
        ac.set_group(ids, assembly_key)
        ac.set_subgroup(ids, step_name)
    return ids


def find_marked(assembly_key: str | None = None) -> list[int]:
    import attribute_controller as ac
    import element_controller as ec

    result = []
    for element_id in ec.get_all_identifiable_element_ids():
        if ac.get_name(element_id) != MARK_NAME:
            continue
        if assembly_key is not None and ac.get_group(element_id) != assembly_key:
            continue
        result.append(element_id)
    return result


def delete_marked(assembly_key: str | None = None) -> int:
    import element_controller as ec

    ids = find_marked(assembly_key)
    if ids:
        ec.delete_elements(ids)
    return len(ids)
