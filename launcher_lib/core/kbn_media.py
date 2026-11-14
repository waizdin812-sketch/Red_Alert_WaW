"""CPU-only character media decoding, with a bounded resident frame set."""
import math
import random
import tempfile
import zlib
from pathlib import Path


def _video_paths(path):
    """Resolve the current <animation>_rgb/mask.mp4 layout only."""
    base = Path(path)
    return Path(str(base) + '_rgb.mp4'), Path(str(base) + '_mask.mp4')


def media_fps(path):
    import cv2
    rgb_path, _ = _video_paths(path)
    cap = cv2.VideoCapture(str(rgb_path))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        return fps if math.isfinite(fps) and 0 < fps <= 240 else 6.25
    finally:
        cap.release()


def animation_frame(elapsed_ms, fps, count):
    return int(max(0, elapsed_ms) * fps / 1000) % count


def weighted_animation_key(entries, rng=None):
    """Choose one eligible animation key using its positive weight."""
    rng = rng or random
    eligible = [(key, max(0.0, float(info.get('weight', 1))))
                for key, info in entries.items() if info.get('_eligible', True)]
    eligible = [(key, weight) for key, weight in eligible if math.isfinite(weight) and weight > 0]
    if not eligible:
        return None
    return rng.choices([key for key, _ in eligible],
                       weights=[weight for _, weight in eligible], k=1)[0]


class PackedFrames:
    """Lossless frame spool: bounded RAM without sacrificing spatial detail."""
    def __init__(self, memory_bytes):
        self.file = tempfile.SpooledTemporaryFile(max_size=max(1, memory_bytes))
        self.entries = []

    def append(self, frame):
        packed = zlib.compress(frame.tobytes(), 1)
        self.entries.append((self.file.tell(), len(packed), frame.shape))
        self.file.write(packed)

    def __len__(self):
        return len(self.entries)

    def __getitem__(self, index):
        import numpy as np
        if isinstance(index, slice):
            return [self[i] for i in range(*index.indices(len(self)))]
        offset, length, shape = self.entries[index]
        self.file.seek(offset)
        return np.frombuffer(zlib.decompress(self.file.read(length)), dtype=np.uint8).reshape(shape)

    def close(self):
        self.file.close()

    def __del__(self):
        self.close()


def load_rgba_frames(path, budget_bytes=96 * 1024 * 1024, target_height=None):
    """Use display pixels when supplied; spool losslessly within bounded RAM."""
    import cv2
    import numpy as np
    rgb_path, mask_path = _video_paths(path)
    rgb = cv2.VideoCapture(str(rgb_path))
    mask = cv2.VideoCapture(str(mask_path))
    try:
        if not rgb.isOpened() or not mask.isOpened():
            raise ValueError('角色彩色或透明度视频无法打开')
        count = int(rgb.get(cv2.CAP_PROP_FRAME_COUNT))
        if count <= 0 or count != int(mask.get(cv2.CAP_PROP_FRAME_COUNT)):
            raise ValueError('角色视频帧数不匹配')
        rf, mf = rgb.get(cv2.CAP_PROP_FPS), mask.get(cv2.CAP_PROP_FPS)
        if not math.isfinite(rf) or not math.isfinite(mf) or abs(rf - mf) > .01:
            raise ValueError('角色视频帧率不匹配')
        w, h = int(rgb.get(3)), int(rgb.get(4))
        if w <= 0 or h <= 0 or (w, h) != (int(mask.get(3)), int(mask.get(4))):
            raise ValueError('角色视频尺寸不匹配')
        scale = (min(1, max(1, target_height) / h) if target_height is not None else
                 min(1, 720 / h, math.sqrt(budget_bytes / (count * w * h * 4))))
        size = (max(1, int(w * scale)), max(1, int(h * scale)))
        frames = PackedFrames(min(budget_bytes, 16 * 1024 * 1024)) if target_height is not None else []
        used = 0
        while True:
            ok1, color = rgb.read()
            ok2, alpha = mask.read()
            if not ok1 or not ok2:
                if ok1 != ok2 or len(frames) != count:
                    raise ValueError('角色视频解码不完整')
                break
            if size != (w, h):
                color = cv2.resize(color, size, interpolation=cv2.INTER_AREA)
                alpha = cv2.resize(alpha, size, interpolation=cv2.INTER_AREA)
            frame = np.dstack((cv2.cvtColor(color, cv2.COLOR_BGR2RGB), alpha[:, :, 0]))
            used += frame.nbytes
            if target_height is None and used > budget_bytes:
                raise ValueError('角色动画超出缓存预算')
            frames.append(frame)
        return frames
    finally:
        rgb.release()
        mask.release()
