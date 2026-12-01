"""Baugruppen und Bauteile aus Cadwork lesen (Etappe 1).

- Baugruppe = Elemente mit gleicher Gruppe (wie Dfab "grouped by Gruppe").
- Hülle (Rahmenwand/-decke/-dach) liefert das lokale System.
- Container und Blöcke: Attribute vom Container, Geometrie vom Inhalt.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from shb_fabrication.core.layers import Part
from shb_fabrication.core.vec import Vec


@dataclass
class LocalSystem:
    origin: Vec
    xl: Vec   # Länge
    yl: Vec   # Höhe/Breite
    zl: Vec   # Blickrichtung Referenzseite


@dataclass
class Assembly:
    key: str
    envelope_id: int | None
    envelope_kind: str  # wall | floor | roof | none
    system: LocalSystem | None
    parts: list[Part] = field(default_factory=list)
    # Container-ID -> Inhalt-IDs (Inhalt wird dargestellt, Attribute kommen vom Container)
    containers: dict[int, list[int]] = field(default_factory=dict)


def _p(point) -> Vec:
    return (point.x, point.y, point.z)


def envelope_kind(element_id: int) -> str:
    import attribute_controller as ac

    if ac.is_framed_wall(element_id):
        return "wall"
    if ac.is_framed_floor(element_id):
        return "floor"
    if ac.is_framed_roof(element_id):
        return "roof"
    return "none"


def local_system(element_id: int) -> LocalSystem:
    import geometry_controller as gc

    return LocalSystem(_p(gc.get_p1(element_id)), _p(gc.get_xl(element_id)),
                       _p(gc.get_yl(element_id)), _p(gc.get_zl(element_id)))


def prefab_layer(element_id: int) -> int | None:
    """Elementbau-Layer aus Cadwork; None, wenn das Bauteil keinen hat."""
    try:
        import machine_controller as mc

        data = mc.get_panel_prefab_element_data(element_id)
        if data.has_layer():
            return int(data.get_layer())
    except Exception:  # ältere Cadwork-Versionen ohne panel_prefab_element_data
        pass
    try:
        import attribute_controller as ac

        text = (ac.get_prefab_layer(element_id) or "").strip()
        return int(text) if text else None
    except (ValueError, Exception):
        return None


def read_assemblies(element_ids: list[int]) -> list[Assembly]:
    import attribute_controller as ac
    import element_controller as ec

    assemblies: dict[str, Assembly] = {}
    for element_id in element_ids:
        key = (ac.get_group(element_id) or "").strip() or "(ohne Gruppe)"
        assembly = assemblies.setdefault(key, Assembly(key, None, "none", None))
        kind = envelope_kind(element_id)
        if kind != "none":
            if assembly.envelope_id is None:
                assembly.envelope_id = element_id
                assembly.envelope_kind = kind
                assembly.system = local_system(element_id)
            continue
        if ac.is_container(element_id):
            content = list(ec.get_container_content_elements(element_id))
            assembly.containers[element_id] = content
        assembly.parts.append(Part(element_id, ac.get_name(element_id), prefab_layer(element_id)))
    return sorted(assemblies.values(), key=lambda a: a.key)
