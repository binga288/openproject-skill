#!/usr/bin/env python3
"""CLI entry script for OpenProject skill."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from openproject_skill.cli import cli

if __name__ == "__main__":
    cli()
