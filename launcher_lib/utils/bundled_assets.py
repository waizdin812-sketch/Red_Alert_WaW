"""Resolve artwork from image/ beside the EXE, independent of working directory."""
from pathlib import Path
import sys


def artwork_path(*parts):
    if getattr(sys, 'frozen', False):
        root = Path(sys.executable).resolve().parent / 'image'
        return root.joinpath(*parts)
    return (Path(__file__).resolve().parents[2] / 'image').joinpath(*parts)
