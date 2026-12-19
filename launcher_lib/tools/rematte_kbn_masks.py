"""Replace all character masks using InSPyReNet; never modify source RGB."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cv2
import numpy as np
from PIL import Image
import imageio_ffmpeg
import torch
from transparent_background import Remover
from tools.build_kbn_catalog import build

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / '.temp/kbn-rematte'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(path, width, height, count, fps):
    cap = cv2.VideoCapture(str(path))
    try:
        assert cap.isOpened(), path
        assert (int(cap.get(3)), int(cap.get(4))) == (width, height), path
        assert abs(cap.get(5) - fps) < .01, path
        decoded = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            decoded += 1
        assert decoded == count, (path, decoded, count)
    finally:
        cap.release()


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    state_path = WORK / 'progress.json'
    state = json.loads(state_path.read_text()) if state_path.exists() else {'completed': {}}
    def save():
        part = state_path.with_suffix('.part')
        part.write_text(json.dumps(state, indent=2), encoding='utf-8')
        os.replace(part, state_path)
    torch.set_num_threads(4)
    remover = None
    sources = sorted((ROOT / 'image/kbn').glob('*/*_rgb.mp4'),
                     key=lambda p: (p.parent.name != 'tany', p.stem != 'idle_breath_rgb', str(p)))
    sources = [source for source in sources if source.parent.name != 'yuripr']
    state['total'] = len(sources)
    for index, rgb in enumerate(sources, 1):
        key = rgb.name[:-8]
        hero = rgb.parent.name
        target = rgb.with_name(key + '_mask.mp4')
        name = f'{hero}/{key}'
        rgb_hash = digest(rgb)
        previous = state['completed'].get(name, {})
        if previous.get('rgb') == rgb_hash and target.exists() and previous.get('mask') == digest(target):
            continue
        cap = cv2.VideoCapture(str(rgb))
        w, h = int(cap.get(3)), int(cap.get(4))
        count, fps = int(cap.get(7)), cap.get(5)
        assert count > 0 and fps > 0
        candidate = WORK / f'{hero}-{key}.mp4'
        backup = WORK / 'original-masks' / hero / target.name
        backup.parent.mkdir(parents=True, exist_ok=True)
        if not backup.exists():
            shutil.copy2(target, backup)
        state.update(current=name, frame=0, frames=count, status='running')
        save()
        # Reuse the exact sample already inspected and approved by the user.
        approved = ROOT / '.temp/kbn-matting-qa/final-tany-idle/idle_breath_mask.mp4'
        if name == 'tany/idle_breath' and approved.exists():
            shutil.copy2(approved, candidate)
            cap.release()
        else:
            if remover is None:
                remover = Remover(device='cpu')
            frames = WORK / 'frames' / hero / key
            frames.mkdir(parents=True, exist_ok=True)
            signature_path = frames / 'source.sha256'
            if signature_path.exists() and signature_path.read_text() != rgb_hash:
                raise ValueError(f'Source changed during processing: {name}')
            signature_path.write_text(rgb_hash)
            command = [imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error',
                       '-y', '-f', 'rawvideo', '-s', f'{w}x{h}', '-r', str(fps),
                       '-pix_fmt', 'gray', '-i', '-', '-an', '-c:v', 'libx264',
                       '-crf', '10', '-pix_fmt', 'yuv420p', str(candidate)]
            process = subprocess.Popen(command, stdin=subprocess.PIPE)
            try:
                for frame_index in range(count):
                    ok, bgr = cap.read()
                    assert ok
                    cached = frames / f'{frame_index:05d}.png'
                    if cached.exists():
                        alpha = np.asarray(Image.open(cached))
                    else:
                        image = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
                        alpha = np.asarray(remover.process(image, type='map'))[:, :, 0].copy()
                        Image.fromarray(alpha).save(cached)
                    process.stdin.write(alpha.tobytes())
                    state['frame'] = frame_index + 1
                    save()
                    print(f'{index}/{len(sources)} {name} {frame_index+1}/{count}', flush=True)
                process.stdin.close()
                assert process.wait() == 0
            finally:
                cap.release()
                if process.poll() is None:
                    process.kill()
                    process.wait()
        verify(candidate, w, h, count, fps)
        assert digest(rgb) == rgb_hash, 'RGB source changed'
        os.replace(candidate, target)
        state['completed'][name] = {'rgb': rgb_hash, 'mask': digest(target), 'frames': count}
        save()
        build(ROOT / 'image/kbn')
        print('REPLACED', name, flush=True)
    state.update(status='complete', current=None)
    save()
    print('ALL MASKS COMPLETE', flush=True)


if __name__ == '__main__':
    main()
