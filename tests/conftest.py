"""Global pytest configuration for V91 Core System."""
import os
import sys

# Ensure repository root is on sys.path so both 'controller.*' and 'v99.*' resolve cleanly
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

CONTROLLER_DIR = os.path.join(ROOT_DIR, "controller")
if CONTROLLER_DIR not in sys.path:
    sys.path.insert(0, CONTROLLER_DIR)
