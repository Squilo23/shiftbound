import subprocess
import sys


def test_simulation_does_not_import_pygame():
    """The simulation must stay usable without pygame (headless tests, tools).

    Runs in a fresh interpreter because other tests import pygame in this one.
    """
    code = (
        "import sys, shiftbound.simulation, shiftbound.world, shiftbound.player; "
        "print('pygame' in sys.modules)"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "False"
