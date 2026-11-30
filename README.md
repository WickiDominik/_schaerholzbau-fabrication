# schaerholzbau Fabrication

Cadwork-3D-Plugin der schaerholzbau AG: setzt an Elementbau-Baugruppen (vorerst Rahmenwände) automatisch Masse als **echte Geometrie** und exportiert sie für den Webviewer (vorerst BIMteam, Reserve WebGL-HTML).

Warum Geometrie statt cadwork-Masse: Im Exporttest vom 30.11.2026 kamen cadwork-Masse und Textobjekte weder in WebGL noch GLB noch IFC an. Dünne Rundstäbe kamen in allen Formaten an. Deshalb bestehen Masslinie, Hilfslinien, Endmarken und Ziffern (7-Segment) aus Rundstäben.

Umsetzungsplan: https://claude.ai/artifact/WgVA4uzumCobZyXbeW4jNw

## Aufbau

```text
_schaerholzbau-fabrication.py   Einstieg für Cadwork
plugin_info.xml                 Name, Version
shb_fabrication/
  core/                         reines Python, ohne Cadwork, mit Unit-Tests
    layers.py                   Schichten (Elementbau-Layer zuerst, Name als Rückfall) und Bauschritte
    glyphs.py                   Ziffern als Striche
    dimension_geometry.py       Masskette -> Rundstäbe
    vec.py                      Vektorrechnung
  automation/                   Cadwork-Aufrufe
    reader.py                   Baugruppen, Hülle, lokales System, Container
    builder.py                  Rundstäbe erzeugen, stempeln (Name SHB_3D_MASS), löschen
  app/main.py                   Start aus Cadwork (Etappe 1: Analyse der aktiven Elemente)
  config/                       layers.json, building_steps.json
tests/unit/
```

## Stand (Etappe 1)

- Analyse: aktive Elemente -> Baugruppen (Gruppe), Hülle, Schichten, nicht zugeordnete Teile, Container. Ausgabe in der Cadwork-Konsole.
- Geometrie einer Masskette als Rundstäbe geplant und getestet, Erzeugung in Cadwork vorbereitet (`builder.create_rods`), noch nicht im Menü.

## Installation

Ordner `_schaerholzbau-fabrication` ins Cadwork-Plugin-Verzeichnis kopieren (z.B. `...\userprofil_2026\3d\API.x64\`) und Cadwork neu starten.

## Entwicklung

```powershell
python -m unittest discover -s tests/unit -p "test_*.py"
ruff check .
```
