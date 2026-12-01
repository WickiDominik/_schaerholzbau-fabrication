"""schaerholzbau Fabrication: Einstiegspunkt für Cadwork."""

import os
import sys

script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

# Nur die eigenen Module neu laden, damit Cadwork Änderungen auf der Platte sieht.
for mod_name in list(sys.modules.keys()):
    if mod_name == "shb_fabrication" or mod_name.startswith("shb_fabrication."):
        del sys.modules[mod_name]

from shb_fabrication.app.main import cadwork_menu  # noqa: E402

cadwork_menu()
