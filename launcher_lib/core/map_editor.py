"""On-demand map editor inputs; importing this module never starts a process."""
from pathlib import Path
import re
import subprocess


# Set to True to restore both launcher entry points.
MAP_EDITOR_ENABLED = False

LOCAL_FA2SP_DIR = Path(r'D:\GAME\redalert_tools\newdibian')


def launch_local_fa2sp():
    """Start the user's installed FA2sp with its own resources and settings."""
    editor = LOCAL_FA2SP_DIR / 'FinalAlert2YR.dat'
    runner = LOCAL_FA2SP_DIR / 'Syringe.exe'
    if not all(path.is_file() for path in (
        editor, runner, LOCAL_FA2SP_DIR / 'FA2sp.dll',
    )):
        return None
    # Syringe parses its target from a quoted segment, even without spaces.
    command = f'{subprocess.list2cmdline([str(runner)])} "{editor.name}"'
    return subprocess.Popen(command, executable=str(runner), cwd=LOCAL_FA2SP_DIR)


def export_map(root, entry, data):
    """Edit local maps in place; export packaged maps without replacing edits."""
    if entry.get('is_local'):
        path = Path(entry['local_path']).resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        return path
    if not data:
        raise ValueError('无法读取该地图的数据')
    folder = Path(root) / 'maps' / 'Custom'
    folder.mkdir(parents=True, exist_ok=True)
    name = re.sub(r'[^\w\-\u4e00-\u9fff]', '_', str(entry.get('section') or 'map'))[:100]
    extension = entry.get('map_ext', '.yrm')
    if extension not in ('.map', '.yrm', '.mpr'):
        extension = '.yrm'
    for index in range(10000):
        suffix = '' if index == 0 else f'_{index}'
        path = folder / f'{name}_edit{suffix}{extension}'
        try:
            with path.open('xb') as stream:
                stream.write(data)
            return path
        except FileExistsError:
            continue
    raise OSError('地图编辑副本过多，请先整理 maps/Custom 目录')
