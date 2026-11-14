"""Compose completed RGB/mask pairs into lossless alpha WebM videos."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cv2
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / '.temp/kbn-rematte'
OUTPUT = WORK / 'transparent'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compose(name, metadata):
    hero, animation = name.split('/', 1)
    folder = ROOT / 'image/kbn' / hero
    rgb, mask = folder / f'{animation}_rgb.mp4', folder / f'{animation}_mask.mp4'
    if digest(rgb) != metadata['rgb'] or digest(mask) != metadata['mask']:
        return False
    cap_rgb, cap_mask = cv2.VideoCapture(str(rgb)), cv2.VideoCapture(str(mask))
    try:
        width, height = int(cap_rgb.get(3)), int(cap_rgb.get(4))
        fps, count = cap_rgb.get(5), int(cap_rgb.get(7))
        if ((int(cap_mask.get(3)), int(cap_mask.get(4)), int(cap_mask.get(7))) !=
                (width, height, count) or abs(cap_mask.get(5) - fps) > .01):
            raise ValueError(f'RGB/mask format mismatch: {name}')
        out = OUTPUT / hero / f'{animation}.webm'
        out.parent.mkdir(parents=True, exist_ok=True)
        part = out.with_name(out.stem + '.part.webm')
        cmd = [imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-y',
               '-i', str(rgb), '-i', str(mask), '-filter_complex', '[0:v][1:v]alphamerge[out]',
               '-map', '[out]', '-an', '-c:v', 'libvpx-vp9', '-lossless', '1',
               '-pix_fmt', 'yuva420p', '-auto-alt-ref', '0', str(part)]
        result = subprocess.run(cmd, capture_output=True)
        if result.returncode:
            raise RuntimeError(result.stderr.decode(errors='replace'))
        os.replace(part, out)
        cap = cv2.VideoCapture(str(out))
        try:
            if (not cap.isOpened() or int(cap.get(7)) != count or
                    (int(cap.get(3)), int(cap.get(4))) != (width, height)):
                raise ValueError(f'Generated WebM failed video validation: {name}')
        finally:
            cap.release()
        return True
    finally:
        cap_rgb.release()
        cap_mask.release()


def main():
    done = set()
    print('Transparent outputs: .temp/kbn-rematte/transparent/<hero>/<animation>.webm', flush=True)
    while True:
        state_path = WORK / 'progress.json'
        try:
            state = json.loads(state_path.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError):
            time.sleep(10)
            continue
        for name, metadata in state.get('completed', {}).items():
            if name.startswith('yuripr/') or name in done:
                continue
            try:
                if compose(name, metadata):
                    done.add(name)
                    print(f'{len(done)}/16 COMPOSED {name}', flush=True)
            except Exception as error:
                print(f'COMPOSE FAILED {name}: {error}', flush=True)
        if state.get('status') == 'complete' and len(done) >= sum(not name.startswith('yuripr/') for name in state.get('completed', {})):
            summary = {'total': len(done), 'outputs': sorted(done)}
            (OUTPUT / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
            print('ALL TRANSPARENT VIDEOS COMPLETE', flush=True)
            return
        time.sleep(10)


if __name__ == '__main__':
    main()
