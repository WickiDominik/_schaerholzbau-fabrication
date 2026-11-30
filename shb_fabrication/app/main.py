"""Start aus Cadwork: Etappe 1 zeigt Baugruppen, Schichten und nicht zugeordnete Bauteile.

Der Export (BIMteam/WebGL) folgt in Etappe 3; hier nur Analyse und ein Probemass.
"""

from __future__ import annotations

from pathlib import Path

from shb_fabrication.core.layers import assign_layers, load_config

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"


def analyse(element_ids: list[int]) -> str:
    from shb_fabrication.automation.reader import read_assemblies

    config = load_config(CONFIG_DIR / "layers.json", CONFIG_DIR / "building_steps.json")
    lines: list[str] = []
    for assembly in read_assemblies(element_ids):
        result = assign_layers(assembly.parts, config)
        lines.append(f"Baugruppe {assembly.key} ({assembly.envelope_kind}, "
                     f"Hülle {assembly.envelope_id or 'fehlt'}): {len(assembly.parts)} Bauteile")
        for layer in sorted(result.by_layer):
            parts = result.by_layer[layer]
            via_prefab = sum(1 for p in parts if result.source_by_id[p.element_id] == "prefab")
            lines.append(f"  Schicht {layer:+d}: {len(parts)} (Elementbau-Layer {via_prefab}, Name {len(parts) - via_prefab})")
        if result.unassigned:
            names = sorted({p.name or '(ohne Name)' for p in result.unassigned})
            lines.append(f"  Nicht zugeordnet: {len(result.unassigned)} – {', '.join(names[:10])}")
        if assembly.containers:
            lines.append(f"  Container/Blöcke: {len(assembly.containers)} (Inhalt wird dargestellt)")
    return "\n".join(lines) or "Keine Elemente ausgewählt."


def cadwork_menu():
    import element_controller as ec
    import utility_controller as uc

    ids = list(ec.get_active_identifiable_element_ids())
    if not ids:
        uc.print_error("Bitte zuerst Elemente einer Wand aktivieren.")
        return
    report = analyse(ids)
    uc.print_to_console(report)
    uc.print_message(report.splitlines()[0], 1, 1)
