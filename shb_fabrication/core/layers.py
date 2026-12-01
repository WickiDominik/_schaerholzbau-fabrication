"""Schichten und Bauschritte (Logik wie im cadwork-Plugin Dfab, angepasst an schaerholzbau).

- Schicht 0 = Core (Rahmen), +1, +2 ... Referenzseite, -1, -2 ... Gegenseite.
- Zuordnung zuerst über den Elementbau-Layer (Prefab-Schicht) aus Cadwork, weil bei
  schaerholzbau alle Beplankungen gleich heissen. Der Elementname ist nur der Rückfall,
  ohne Gross-/Kleinschreibung.
- Bauschritte sind kumulativ; bemasst wird je Schritt die äusserste Schicht ohne Core,
  bei einem reinen Core-Schritt der Core selbst.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Part:
    element_id: int
    name: str
    prefab_layer: int | None = None


@dataclass(frozen=True)
class BuildingStep:
    step_id: int
    layers: tuple[int, ...]
    name: str = ""

    @property
    def display_layer(self) -> int:
        outer = [layer for layer in self.layers if layer != 0]
        if not outer:
            return 0
        # äusserste Schicht in Richtung des Schritts (positiv: grösste, negativ: kleinste)
        return max(outer) if self.step_id >= 0 else min(outer)


@dataclass
class LayerConfig:
    names_by_layer: dict[int, tuple[str, ...]] = field(default_factory=dict)
    steps: tuple[BuildingStep, ...] = ()
    prefer_prefab_layer: bool = True

    def layer_for_name(self, name: str) -> int | None:
        key = (name or "").strip().casefold()
        for layer, names in self.names_by_layer.items():
            if key in {n.strip().casefold() for n in names}:
                return layer
        return None


@dataclass
class LayerAssignment:
    by_layer: dict[int, list[Part]] = field(default_factory=dict)
    unassigned: list[Part] = field(default_factory=list)
    source_by_id: dict[int, str] = field(default_factory=dict)  # "prefab" | "name"


def assign_layers(parts: list[Part], config: LayerConfig) -> LayerAssignment:
    result = LayerAssignment()
    for part in parts:
        layer: int | None = None
        source = ""
        if config.prefer_prefab_layer and part.prefab_layer is not None:
            layer, source = part.prefab_layer, "prefab"
        if layer is None:
            layer = config.layer_for_name(part.name)
            source = "name" if layer is not None else ""
        if layer is None:
            result.unassigned.append(part)
            continue
        result.by_layer.setdefault(layer, []).append(part)
        result.source_by_id[part.element_id] = source
    return result


def load_config(layers_path: Path, steps_path: Path) -> LayerConfig:
    layers_raw = json.loads(Path(layers_path).read_text(encoding="utf-8"))
    steps_raw = json.loads(Path(steps_path).read_text(encoding="utf-8"))
    names = {int(k): tuple(v) for k, v in layers_raw.get("names_by_layer", {}).items()}
    steps = tuple(
        BuildingStep(int(s["id"]), tuple(int(x) for x in s["layers"]), s.get("name", ""))
        for s in steps_raw.get("steps", [])
    )
    return LayerConfig(names, steps, bool(layers_raw.get("prefer_prefab_layer", True)))
