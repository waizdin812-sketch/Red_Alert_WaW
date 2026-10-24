"""Explicit process roles for source and PyInstaller entry points."""
import sys

SCORE_OVERLAY_ARGUMENT = '--waw-score-overlay'


def score_overlay_command():
    if getattr(sys, 'frozen', False):
        # A frozen executable is not a Python interpreter. Route to a helper
        # before launcher imports, logging initialization, UAC and UI creation.
        return [sys.executable, SCORE_OVERLAY_ARGUMENT]
    return [sys.executable, '-m', 'launcher_lib.utils.score_breakdown_overlayc']


def run_helper_mode(argv=None):
    argv = sys.argv if argv is None else argv
    if len(argv) < 2 or argv[1] != SCORE_OVERLAY_ARGUMENT:
        return None
    from launcher_lib.utils.score_breakdown_overlayc import main
    return main()
