"""Explicit process roles for source and PyInstaller entry points."""
import sys

SCORE_OVERLAY_ARGUMENT = '--waw-score-overlay'
RE_DIAGNOSIS_ARGUMENT = '--waw-re-diagnose'


class LauncherWatchdog:
    """Watch a specific launcher process, including protection against PID reuse."""

    def __init__(self, pid):
        import psutil
        self.process = psutil.Process(pid)
        self.created_at = self.process.create_time()

    def is_alive(self):
        import psutil
        try:
            return (self.process.is_running()
                    and self.process.create_time() == self.created_at
                    and self.process.status() != psutil.STATUS_ZOMBIE)
        except psutil.NoSuchProcess:
            return False
        except psutil.AccessDenied:
            return True


def re_diagnosis_command():
    if getattr(sys,'frozen',False):
        return [sys.executable,RE_DIAGNOSIS_ARGUMENT]
    return [sys.executable,'-m','launcher_lib.ui.re_diagnosis']


def score_overlay_command():
    if getattr(sys, 'frozen', False):
        # A frozen executable is not a Python interpreter. Route to a helper
        # before launcher imports, logging initialization, UAC and UI creation.
        return [sys.executable, SCORE_OVERLAY_ARGUMENT]
    return [sys.executable, '-m', 'launcher_lib.utils.score_breakdown_overlayc']


def run_helper_mode(argv=None):
    argv = sys.argv if argv is None else argv
    if len(argv)>=2 and argv[1]==RE_DIAGNOSIS_ARGUMENT:
        from launcher_lib.ui.re_diagnosis import main
        return main()
    if len(argv) < 2 or argv[1] != SCORE_OVERLAY_ARGUMENT:
        return None
    from launcher_lib.utils.score_breakdown_overlayc import main
    return main()
