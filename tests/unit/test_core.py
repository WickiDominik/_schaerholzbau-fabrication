"""Tests für die Cadwork-freien Teile: Schichten, Strich-Ziffern, Massketten-Geometrie."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shb_fabrication.core import vec  # noqa: E402
from shb_fabrication.core.dimension_geometry import (  # noqa: E402
    DimensionChain,
    build_rods,
    reading_direction,
    segment_values,
    stations,
)
from shb_fabrication.core.glyphs import GlyphStyle, strokes_for_text, text_width  # noqa: E402
from shb_fabrication.core.layers import BuildingStep, Part, assign_layers, load_config  # noqa: E402

CONFIG = ROOT / "shb_fabrication" / "config"


class LayerTest(unittest.TestCase):
    def setUp(self):
        self.config = load_config(CONFIG / "layers.json", CONFIG / "building_steps.json")

    def test_prefab_layer_wins_over_name(self):
        # Beplankungen heissen bei schaerholzbau alle gleich -> Elementbau-Layer entscheidet
        parts = [Part(1, "BEPLANKUNG", 1), Part(2, "BEPLANKUNG", 2), Part(3, "BEPLANKUNG", -1)]
        result = assign_layers(parts, self.config)
        self.assertEqual({k: [p.element_id for p in v] for k, v in result.by_layer.items()},
                         {1: [1], 2: [2], -1: [3]})
        self.assertEqual(set(result.source_by_id.values()), {"prefab"})

    def test_name_fallback_ignores_case(self):
        parts = [Part(1, "Schwelle"), Part(2, "rähm"), Part(3, "Unbekannt")]
        result = assign_layers(parts, self.config)
        self.assertEqual([p.element_id for p in result.by_layer[0]], [1, 2])
        self.assertEqual([p.element_id for p in result.unassigned], [3])

    def test_display_layer_is_outermost_without_core(self):
        self.assertEqual(BuildingStep(0, (0,)).display_layer, 0)
        self.assertEqual(BuildingStep(2, (0, 1, 2)).display_layer, 2)
        self.assertEqual(BuildingStep(-2, (0, -1, -2)).display_layer, -2)

    def test_config_steps_are_cumulative(self):
        self.assertEqual([s.layers for s in self.config.steps], [(0,), (0, 1), (0, 1, 2)])


class GlyphTest(unittest.TestCase):
    def test_eight_uses_seven_strokes_and_one_uses_two(self):
        style = GlyphStyle(60)
        self.assertEqual(len(strokes_for_text("8", style)), 7)
        self.assertEqual(len(strokes_for_text("1", style)), 2)

    def test_cells_are_spaced(self):
        style = GlyphStyle(60)
        self.assertAlmostEqual(text_width("625", style), 3 * 33 + 2 * 15)
        second_cell_u = min(u for (u, _), _ in strokes_for_text("11", style)[2:])
        self.assertAlmostEqual(second_cell_u, 33 + 15 + 33)  # "1" sitzt rechts in der Zelle

    def test_unknown_char_raises(self):
        with self.assertRaises(ValueError):
            strokes_for_text("A", GlyphStyle())


class DimensionGeometryTest(unittest.TestCase):
    # Wand in XZ-Ebene, Betrachter schaut entlang +Y (normal = -Y zeigt zum Betrachter)
    CHAIN = DimensionChain(
        points=((0, 0, 0), (625, 0, 0), (625.3, 0, 0), (1250, 0, 2500), (3000, 0, 0)),
        direction=(1, 0, 0), normal=(0, -1, 0), offset=(0, 0, -200))

    def test_stations_merge_close_points(self):
        self.assertEqual(stations(self.CHAIN), [0, 625, 1250, 3000])
        self.assertEqual(segment_values(self.CHAIN), [625, 625, 1750])

    def test_dimension_line_lies_below_geometry(self):
        rods = build_rods(self.CHAIN)
        line = [r for r in rods if r.role == "line"]
        self.assertEqual(len(line), 1)
        self.assertTrue(vec.close(line[0].start, (0, 0, -200)))
        self.assertTrue(vec.close(line[0].end, (3000, 0, -200)))

    def test_extension_lines_run_from_point_past_line(self):
        rods = [r for r in build_rods(self.CHAIN) if r.role == "extension"]
        top = [r for r in rods if vec.close(r.start, (1250, 0, 2500))][0]
        self.assertTrue(vec.close(top.end, (1250, 0, -220)))

    def test_digits_are_readable_and_below_line(self):
        rods = [r for r in build_rods(self.CHAIN) if r.role == "digit"]
        self.assertTrue(rods)
        # Text liegt auf der von der Geometrie abgewandten Seite (unterhalb von z = -200)
        self.assertTrue(all(max(r.start[2], r.end[2]) <= -200 - 20 + 1e-6 for r in rods))
        # alle Ziffern in der Massebene y = 0
        self.assertTrue(all(abs(r.start[1]) < 1e-9 and abs(r.end[1]) < 1e-9 for r in rods))
        # Leserichtung: d × oben zeigt zum Betrachter (-Y)
        up = vec.cross((0, -1, 0), (1, 0, 0))
        self.assertTrue(vec.close(up, (0, 0, 1)))

    def test_ticks_one_per_station(self):
        rods = [r for r in build_rods(self.CHAIN) if r.role == "tick"]
        self.assertEqual(len(rods), 4)

    def test_offset_parallel_to_direction_is_rejected(self):
        bad = DimensionChain(((0, 0, 0), (1, 0, 0)), (1, 0, 0), (0, -1, 0), (100, 0, 0))
        with self.assertRaises(ValueError):
            build_rods(bad)

    def test_reading_direction_flips_for_viewer(self):
        # Betrachter vor der Wand (normal -Y): +X ist rechts
        self.assertEqual(reading_direction((-1, 0, 0), (0, -1, 0)), (1, 0, 0))
        # Betrachter hinter der Wand (normal +Y): -X ist rechts
        self.assertEqual(reading_direction((1, 0, 0), (0, 1, 0)), (-1, 0, 0))
        # senkrechte Kette liest von unten nach oben
        self.assertEqual(reading_direction((0, 0, -1), (0, -1, 0)), (0, 0, 1))


if __name__ == "__main__":
    unittest.main()
